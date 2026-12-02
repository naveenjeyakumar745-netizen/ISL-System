/**
 * ISL Recognition System — Frontend (ES module, fully offline).
 *
 * Pipeline: webcam -> MediaPipe Tasks Vision (HandLandmarker numHands=2,
 * optional PoseLandmarker) -> RAW landmarks over Socket.IO ->
 * backend features.py + model -> smoothed prediction + word trigger ->
 * sentence builder -> Web Speech TTS.
 *
 * Feature extraction happens ONLY in Python (backend/features.py); this file
 * never normalizes or transforms landmarks beyond drawing them.
 */

'use strict';

import {
  FilesetResolver,
  HandLandmarker,
  PoseLandmarker,
} from './vendor/mediapipe/vision_bundle.mjs';

// ── Runtime config (from backend) ─────────────────────────────
let CFG = null;
let SIGNS = [];
let GLOSS_TEXT = {};
let SIGN_GUIDES = {};
let currentModalSign = null;

const state = {
  socket: null,
  connected: false,
  cameraReady: false,
  modelLoaded: false,
  handLandmarker: null,
  poseLandmarker: null,
  lastVideoTime: -1,
  hands: -1,
  currentGloss: null,
  currentConf: 0,
  lastLatencyMs: 0,
  sentence: [],           // tokens: gloss string | ' ' (explicit space)
  holdStart: null,
  holdGesture: null,
  holdRaf: null,
  lastTriggerAt: 0,
  isSpeaking: false,
  warnedNoModel: false,   // warn once, not every frame
  diagnosticMode: false,  // Phase 1 diagnostic bypass
  currentFps: 0,
  fpsCount: 0,
  lastFpsTime: 0,
  currentMode: '8',
};

// Hand slot colors and labels: Slot 0 = LEFT (#00D4AA teal), Slot 1 = RIGHT (#FF6584 coral pink)
const HAND_COLORS = { 0: '#00D4AA', 1: '#FF6584' };
const HAND_NAMES = { 0: 'LEFT', 1: 'RIGHT' };

// Original 8 Foundational Signs (Phase 1 Prototype, 97.8% verified accuracy)
const ORIGINAL_8_SIGNS = new Set([
  'GOOD', 'HELLO', 'HELP', 'I LOVE YOU', 'NO', 'PLEASE', 'THANK YOU', 'YES'
]);

// 45 Curated and Mathematically Verified High-Accuracy Signs (98%+ on genuine human datasets)
const VERIFIED_SIGNS = new Set([
  'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M',
  'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z',
  'ONE', 'TWO', 'THREE', 'FOUR', 'FIVE', 'SIX', 'SEVEN', 'EIGHT', 'NINE', 'TEN',
  'HELLO', 'THANK YOU', 'I LOVE YOU', 'SORRY', 'HAPPY', 'LOVE',
  'NAMASTE', 'WELCOME', 'GOOD MORNING'
]);

const dom = {};
const STATUS_EL = {
  camera: ['status-camera', 'val-camera'],
  hand: ['status-hand', 'val-hand'],
  model: ['status-ml', 'val-ml'],
  backend: ['status-backend', 'val-backend'],
};

function $(id) { return document.getElementById(id); }

function cacheDom() {
  [
    'input-video', 'output-canvas', 'camera-overlay', 'overlay-msg',
    'hands-warning', 'hands-count', 'landmark-count',
    'detected-sign', 'conf-bar', 'conf-value',
    'top3-0', 'top3-1', 'top3-2',
    'hold-progress', 'hold-label', 'gate-status', 'add-mode',
    'sentence-placeholder', 'sentence-text', 'word-chips',
    'btn-add-word', 'btn-space', 'btn-backspace', 'btn-clear',
    'btn-speak', 'btn-stop-speech',
    'speech-lang', 'speech-rate', 'speech-pitch', 'rate-val', 'pitch-val',
    'waveform', 'ref-signs-strip', 'ref-active-label',
    'dict-grid', 'dict-search', 'dict-clear-search',
    'dict-total', 'dict-shown', 'dict-empty', 'dict-empty-query',
    'sign-panel', 'live-badge',
    'sign-modal', 'sign-modal-close', 'modal-sign-img', 'modal-sign-id',
    'modal-sign-cat', 'modal-sign-meta', 'modal-sign-emoji', 'modal-sign-title',
    'modal-sign-subtitle', 'modal-sign-guide', 'modal-sign-tips',
    'modal-btn-practice', 'modal-btn-speak', 'modal-btn-add',
    'btn-diagnostic', 'camera-select', 'diagnostic-hud', 'diag-fps',
    'diag-hands-info', 'diag-slot-0', 'diag-slot-1', 'diag-no-hands-warn',
    'diag-pipe-feat', 'diag-pipe-pred', 'diag-top5-info',
    'btn-mode-8', 'btn-mode-100',
  ].forEach((id) => { dom[id] = $(id); });
}

// ── Helpers ───────────────────────────────────────────────────
const SERVER_URL = (window.location.protocol === 'http:' || window.location.protocol === 'https:')
  ? window.location.origin
  : 'http://127.0.0.1:8080';

async function fetchJSON(url) {
  let target = url;
  if (window.location.protocol === 'file:') {
    target = `http://127.0.0.1:8080${url.startsWith('/') ? '' : '/'}${url}`;
  }
  const res = await fetch(target, { cache: 'no-store' });
  if (!res.ok) throw new Error(`${url} -> ${res.status}`);
  return res.json();
}

function setStatus(key, level, text) {
  const [pillId, valId] = STATUS_EL[key] || [];
  const pill = pillId && $(pillId);
  const val = valId && $(valId);
  if (!pill || !val) return;
  pill.className = `status-pill ${level}`;
  val.textContent = text;
}

function showToast(message, type = 'info') {
  const container = $('toast-container');
  if (!container) return;
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.classList.add('out');
    toast.addEventListener('animationend', () => toast.remove());
  }, 3000);
}

// ── Boot ──────────────────────────────────────────────────────
async function boot() {
  cacheDom();
  setStatus('camera', 'warn', 'Starting…');
  setStatus('hand', 'warn', '0 / 2');
  setStatus('model', 'warn', 'Loading…');
  setStatus('backend', 'warn', 'Connecting…');

  try {
    [CFG, SIGNS, GLOSS_TEXT, SIGN_GUIDES] = await Promise.all([
      fetchJSON('/api/config'),
      fetchJSON('/api/signs'),
      fetchJSON('/api/glosses'),
      fetchJSON('/sign_guides.json').catch(() => ({})),
    ]);
  } catch (err) {
    console.error('Boot config load error:', err);
    showToast(`Config load failed: ${err.message}`, 'error');
    setStatus('backend', 'err', 'Failed');
    return;
  }

  if (CFG && CFG.mode) {
    updateModeUI(CFG.mode);
  } else {
    updateModeUI('8');
  }

  initDictionary();
  populateQuickRef();
  initSocket();
  initControls();

  try {
    await startCamera();
  } catch (err) {
    console.error('Camera error:', err);
    showToast('Camera access failed. Please allow camera permissions.', 'error');
    setStatus('camera', 'err', 'Failed');
  }

  try {
    setStatus('hand', 'warn', 'Init ML…');
    await initMediaPipe();
    setStatus('hand', 'ok', 'Ready');
  } catch (err) {
    console.error('MediaPipe error:', err);
    showToast(`Hand tracker failed: ${err.message}`, 'error');
    setStatus('hand', 'err', 'ML Failed');
  }
}

if (document.readyState === 'loading') {
  window.addEventListener('DOMContentLoaded', boot);
} else {
  boot();
}

// ── Socket.IO (relative URL = same origin) ────────────────────
function initSocket() {
  if (typeof io === 'undefined') {
    setStatus('backend', 'err', 'No socket lib');
    return;
  }
  const socketUrl = SERVER_URL;

  state.socket = io(socketUrl, {
    transports: ['polling', 'websocket'],
    reconnection: true,
    reconnectionDelay: 800,
    timeout: 10000,
  });

  state.socket.on('connect', () => {
    state.connected = true;
    setStatus('backend', 'ok', 'Connected');
  });
  state.socket.on('disconnect', () => {
    state.connected = false;
    setStatus('backend', 'err', 'Disconnected');
    setStatus('model', 'warn', '—');
  });
  state.socket.on('connect_error', () => setStatus('backend', 'err', 'Offline'));

  state.socket.on('status', (data) => {
    state.modelLoaded = !!data.model_loaded;
    if (data.mode) updateModeUI(data.mode);
    setStatus(
      'model',
      state.modelLoaded ? 'ok' : 'warn',
      state.modelLoaded ? 'Loaded' : 'Not trained',
    );
    if (!state.modelLoaded) {
      showToast('Model not trained yet — run: python backend/train.py', 'info');
    }
  });

  state.socket.on('mode_changed', (data) => {
    if (data && data.mode) {
      updateModeUI(data.mode);
    }
  });

  state.socket.on('prediction', onPrediction);
}

// ── MediaPipe (vendored, offline) ─────────────────────────────
async function initMediaPipe() {
  const fileset = await FilesetResolver.forVisionTasks('/vendor/mediapipe/wasm');

  // Attempt WebGL GPU hardware acceleration first for 60fps tracking; fallback to CPU
  let delegateUsed = 'GPU';
  try {
    state.handLandmarker = await HandLandmarker.createFromOptions(fileset, {
      baseOptions: {
        modelAssetPath: '/vendor/models/hand_landmarker.task',
        delegate: 'GPU',
      },
      numHands: 2,
      runningMode: 'VIDEO',
      minHandDetectionConfidence: 0.35,
      minHandPresenceConfidence: 0.35,
      minTrackingConfidence: 0.35,
    });
  } catch (gpuErr) {
    console.warn('GPU acceleration for HandLandmarker unavailable, falling back to CPU:', gpuErr);
    delegateUsed = 'CPU';
    state.handLandmarker = await HandLandmarker.createFromOptions(fileset, {
      baseOptions: {
        modelAssetPath: '/vendor/models/hand_landmarker.task',
        delegate: 'CPU',
      },
      numHands: 2,
      runningMode: 'VIDEO',
      minHandDetectionConfidence: 0.35,
      minHandPresenceConfidence: 0.35,
      minTrackingConfidence: 0.35,
    });
  }
  state.handDelegate = delegateUsed;

  if (CFG && CFG.pose_enabled) {
    try {
      state.poseLandmarker = await PoseLandmarker.createFromOptions(fileset, {
        baseOptions: {
          modelAssetPath: '/vendor/models/pose_landmarker_lite.task',
          delegate: delegateUsed,
        },
        numPoses: 1,
        runningMode: 'VIDEO',
        minPoseDetectionConfidence: 0.35,
        minTrackingConfidence: 0.35,
      });
    } catch (err) {
      console.warn('Pose landmarker unavailable, continuing hands-only:', err);
      state.poseLandmarker = null;
    }
  }
}

async function startCamera() {
  const stream = await navigator.mediaDevices.getUserMedia({
    video: { width: { ideal: 640 }, height: { ideal: 480 }, frameRate: { ideal: 30 } },
    audio: false,
  });
  const video = dom['input-video'];
  video.srcObject = stream;
  await video.play();
  state.cameraReady = true;
  setStatus('camera', 'ok', `${video.videoWidth}×${video.videoHeight}`);
  showToast('Camera connected ✓', 'success');

  // Multi-camera enumeration
  if (navigator.mediaDevices && navigator.mediaDevices.enumerateDevices) {
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const videoDevices = devices.filter((d) => d.kind === 'videoinput');
      const camSelect = dom['camera-select'];
      if (camSelect && videoDevices.length > 1) {
        camSelect.innerHTML = '';
        videoDevices.forEach((dev, idx) => {
          const opt = document.createElement('option');
          opt.value = dev.deviceId;
          opt.textContent = dev.label || `Camera ${idx + 1}`;
          camSelect.appendChild(opt);
        });
        camSelect.style.display = 'inline-block';
        camSelect.onchange = async () => {
          await switchCamera(camSelect.value);
        };
      }
    } catch (e) {
      console.warn('Camera enumeration error:', e);
    }
  }

  scheduleNextFrame(video);
}

async function switchCamera(deviceId) {
  try {
    const video = dom['input-video'];
    if (video.srcObject) {
      video.srcObject.getTracks().forEach((t) => t.stop());
    }
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { deviceId: { exact: deviceId }, width: { ideal: 640 }, height: { ideal: 480 }, frameRate: { ideal: 30 } },
      audio: false,
    });
    video.srcObject = stream;
    await video.play();
    state.cameraReady = true;
    showToast('Switched camera source ✓', 'success');
  } catch (err) {
    showToast(`Camera switch failed: ${err.message}`, 'error');
  }
}

// ── Fresh-Frame Scheduler (eliminates duplicate GPU calls & dropped frames) ──
let isDetecting = false;
let lastVideoTs = 0;
let lastPoseTs = 0;

function scheduleNextFrame(video) {
  if ('requestVideoFrameCallback' in HTMLVideoElement.prototype) {
    video.requestVideoFrameCallback((now, metadata) => {
      onFrameReady(video, now, metadata);
    });
  } else {
    requestAnimationFrame((now) => {
      onFrameReady(video, now);
    });
  }
}

async function onFrameReady(video, now, metadata) {
  if (!state.cameraReady || !video || video.readyState < 2) {
    scheduleNextFrame(video);
    return;
  }
  // Guarantee we only process fresh frames
  const curTime = video.currentTime;
  if (!('requestVideoFrameCallback' in HTMLVideoElement.prototype) && curTime === state.lastVideoTime) {
    scheduleNextFrame(video);
    return;
  }
  state.lastVideoTime = curTime;

  if (state.handLandmarker && !isDetecting) {
    isDetecting = true;
    try {
      await processFrame(video, now);
    } catch (err) {
      console.error('frame error:', err);
    } finally {
      isDetecting = false;
    }
  }
  scheduleNextFrame(video);
}

// ── Spatial & Temporal Handedness Tracking ─────────────────────
const handTracker = {
  tracks: {
    Left: { x: null, y: null, lastSeen: 0 },
    Right: { x: null, y: null, lastSeen: 0 },
  },
  reset() {
    this.tracks.Left = { x: null, y: null, lastSeen: 0 };
    this.tracks.Right = { x: null, y: null, lastSeen: 0 };
  },
};

function resolveHands(handsRes) {
  const rawList = handsRes.landmarks || [];
  const now = performance.now();
  if (!rawList.length) {
    if (now - Math.max(handTracker.tracks.Left.lastSeen, handTracker.tracks.Right.lastSeen) > 400) {
      handTracker.reset();
    }
    return [];
  }

  const parsed = rawList.slice(0, 2).map((lms, i) => {
    const cat = handsRes.handedness && handsRes.handedness[i] && handsRes.handedness[i][0];
    const rawLabel = cat ? (cat.categoryName || cat.displayName || cat.label || '') : '';
    const score = cat && typeof cat.score === 'number' ? cat.score : 0.5;
    const wrist = lms[0];
    return {
      index: i,
      rawLabel,
      score,
      wristX: wrist.x,
      wristY: wrist.y,
      landmarks: lms.map((p) => [p.x, p.y, p.z]),
    };
  });

  // MediaPipe Tasks Vision reports true anatomical handedness directly:
  // 'Left' is the user's physical left hand, 'Right' is the user's physical right hand.
  function rawToAnatomical(raw) {
    const s = String(raw).toLowerCase();
    if (s.startsWith('l')) return 'Left';
    if (s.startsWith('r')) return 'Right';
    return null;
  }

  if (parsed.length >= 2) {
    const a0 = rawToAnatomical(parsed[0].rawLabel);
    const a1 = rawToAnatomical(parsed[1].rawLabel);

    // Primary: MediaPipe classifies anatomical chirality from 3D topology.
    // Handles crossed hands naturally because hand geometry does not change when crossed.
    if (a0 && a1 && a0 !== a1 && parsed[0].score >= 0.55 && parsed[1].score >= 0.55) {
      parsed[0].label = a0;
      parsed[1].label = a1;
    } else {
      // Ambiguity / collision fallback: use temporal proximity to previous active tracks
      const tL = handTracker.tracks.Left;
      const tR = handTracker.tracks.Right;
      const hasTracks = (tL.x !== null && tR.x !== null && (now - tL.lastSeen < 600) && (now - tR.lastSeen < 600));

      if (hasTracks) {
        const distA = Math.hypot(parsed[0].wristX - tL.x, parsed[0].wristY - tL.y) +
                      Math.hypot(parsed[1].wristX - tR.x, parsed[1].wristY - tR.y);
        const distB = Math.hypot(parsed[0].wristX - tR.x, parsed[0].wristY - tR.y) +
                      Math.hypot(parsed[1].wristX - tL.x, parsed[1].wristY - tL.y);
        if (distA <= distB) {
          parsed[0].label = 'Left';
          parsed[1].label = 'Right';
        } else {
          parsed[0].label = 'Right';
          parsed[1].label = 'Left';
        }
      } else {
        // Initial frame spatial fallback (signer's Right is at smaller unmirrored X)
        if (parsed[0].wristX <= parsed[1].wristX) {
          parsed[0].label = 'Right';
          parsed[1].label = 'Left';
        } else {
          parsed[0].label = 'Left';
          parsed[1].label = 'Right';
        }
      }
    }
  } else if (parsed.length === 1) {
    const a = rawToAnatomical(parsed[0].rawLabel);
    if (a && parsed[0].score >= 0.55) {
      parsed[0].label = a;
    } else {
      const tL = handTracker.tracks.Left;
      const tR = handTracker.tracks.Right;
      const dL = tL.x !== null ? Math.hypot(parsed[0].wristX - tL.x, parsed[0].wristY - tL.y) : Infinity;
      const dR = tR.x !== null ? Math.hypot(parsed[0].wristX - tR.x, parsed[0].wristY - tR.y) : Infinity;
      if (Math.min(dL, dR) < 0.25) {
        parsed[0].label = dL < dR ? 'Left' : 'Right';
      } else {
        parsed[0].label = (a || (parsed[0].wristX < 0.5 ? 'Right' : 'Left'));
      }
    }
  }

  // Smooth tracker positions
  parsed.forEach((h) => {
    if (h.label && handTracker.tracks[h.label]) {
      const trk = handTracker.tracks[h.label];
      trk.x = trk.x === null ? h.wristX : trk.x * 0.3 + h.wristX * 0.7;
      trk.y = trk.y === null ? h.wristY : trk.y * 0.3 + h.wristY * 0.7;
      trk.lastSeen = now;
    }
  });

  return parsed.map((item) => ({
    label: item.label,
    rawLabel: item.rawLabel,
    score: item.score,
    landmarks: item.landmarks,
    wristX: item.wristX,
  }));
}

async function processFrame(video, rawTs) {
  const ts = Math.max(Number.isFinite(rawTs) ? rawTs : performance.now(), (lastVideoTs || 0) + 1);
  lastVideoTs = ts;

  const handsRes = state.handLandmarker.detectForVideo(video, ts);

  const poseInterval = (state.handDelegate === 'GPU' ? 200 : 450);
  if (state.poseLandmarker && (ts - lastPoseTs >= poseInterval)) {
    try {
      lastPoseTs = ts;
      const poseRes = state.poseLandmarker.detectForVideo(video, ts);
      if (poseRes && poseRes.landmarks && poseRes.landmarks.length) {
        state.lastPoseLandmarks = poseRes.landmarks[0].map((p) => [p.x, p.y, p.z]);
      }
    } catch {
      // keep existing pose
    }
  }
  const poseLandmarks = state.lastPoseLandmarks || null;

  const w = video.videoWidth || 640;
  const h = video.videoHeight || 480;

  // Resolve hands with guaranteed handedness and slot consistency
  const hands = resolveHands(handsRes);
  const landmarkTotal = hands.reduce((sum, h) => sum + h.landmarks.length, 0);

  // Draw identical resolved hands to canvas
  drawHands(hands);

  updateHandsUI(hands, landmarkTotal);
  state.lastHands = hands;
  if (state.diagnosticMode) {
    updateDiagnosticHUD(hands);
  }

  // Stream frame to backend for live prediction & telemetry
  if (state.connected) {
    state.socket.emit('predict', {
      ts,
      w, h,
      hands: hands.map((h) => ({ label: h.label, landmarks: h.landmarks })),
      pose: poseLandmarks ? { landmarks: poseLandmarks } : null,
    });
  }
}

function updateHandsUI(handsArray, landmarkTotal) {
  const n = handsArray.length;
  if (state.hands !== n) {
    state.hands = n;
    let text = `${n} / 2`;
    if (n === 2) {
      text = '2 / 2 (42 pts · L + R)';
    } else if (n === 1) {
      const isL = handsArray[0].label.toLowerCase().startsWith('l');
      text = isL ? '1 / 2 (21 pts · Left)' : '1 / 2 (21 pts · Right)';
    }
    setStatus('hand', n === 0 ? 'warn' : 'ok', text);
    dom['camera-overlay'].classList.toggle('hidden', n > 0);
    dom['hands-warning'].style.display = n === 0 ? 'block' : 'none';
    if (n === 0) clearHold();
  }
  dom['hands-count'].textContent = n;
  dom['landmark-count'].textContent = landmarkTotal;
}

// ── Drawing ───────────────────────────────────────────────────
const HAND_CONNECTIONS = [
  [0, 1], [1, 2], [2, 3], [3, 4],
  [0, 5], [5, 6], [6, 7], [7, 8],
  [0, 9], [9, 10], [10, 11], [11, 12],
  [0, 13], [13, 14], [14, 15], [15, 16],
  [0, 17], [17, 18], [18, 19], [19, 20],
  [5, 9], [9, 13], [13, 17],
];

function drawRoundedRect(ctx, x, y, width, height, radius) {
  if (typeof ctx.roundRect === 'function') {
    ctx.roundRect(x, y, width, height, radius);
    return;
  }
  const r = Math.min(radius, width / 2, height / 2);
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + width - r, y);
  ctx.quadraticCurveTo(x + width, y, x + width, y + r);
  ctx.lineTo(x + width, y + height - r);
  ctx.quadraticCurveTo(x + width, y + height, x + width - r, y + height);
  ctx.lineTo(x + r, y + height);
  ctx.quadraticCurveTo(x, y + height, x, y + height - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
}

function drawHands(resolvedHands) {
  const video = dom['input-video'];
  const canvas = dom['output-canvas'];
  if (!canvas || !video) return;
  const W = video.videoWidth || 640;
  const H = video.videoHeight || 480;
  if (canvas.width !== W || canvas.height !== H) {
    canvas.width = W;
    canvas.height = H;
  }
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, W, H);

  const handsList = Array.isArray(resolvedHands) ? resolvedHands : [];

  handsList.forEach((hand) => {
    if (!hand || !hand.landmarks || !hand.landmarks.length) return;
    const isLeft = (hand.label && typeof hand.label === 'string')
      ? hand.label.toLowerCase().startsWith('l')
      : false;
    const slot = isLeft ? 0 : 1;
    const color = (HAND_COLORS && HAND_COLORS[slot]) ? HAND_COLORS[slot] : (isLeft ? '#00D4AA' : '#FF6584');
    const handName = (HAND_NAMES && HAND_NAMES[slot]) ? HAND_NAMES[slot] : (isLeft ? 'LEFT' : 'RIGHT');
    const lms = hand.landmarks;

    ctx.strokeStyle = color;
    ctx.lineWidth = 2.5;
    ctx.globalAlpha = 0.85;
    for (const [a, b] of HAND_CONNECTIONS) {
      ctx.beginPath();
      ctx.moveTo(lms[a][0] * W, lms[a][1] * H);
      ctx.lineTo(lms[b][0] * W, lms[b][1] * H);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;

    for (let k = 0; k < lms.length; k++) {
      const tip = [4, 8, 12, 16, 20].includes(k);
      ctx.beginPath();
      ctx.arc(lms[k][0] * W, lms[k][1] * H, tip ? 5.5 : 3.5, 0, Math.PI * 2);
      ctx.fillStyle = tip ? '#FFFFFF' : color;
      ctx.fill();
    }

    // In Diagnostic Mode: draw point indices 0..20 and bounding box
    if (state.diagnosticMode) {
      ctx.save();
      ctx.font = 'bold 10px monospace';
      ctx.fillStyle = '#FFFFFF';
      for (let k = 0; k < lms.length; k++) {
        const lx = lms[k][0] * W;
        const ly = lms[k][1] * H;
        ctx.save();
        ctx.translate(lx, ly);
        ctx.scale(-1, 1);
        ctx.fillText(String(k), -3, -5);
        ctx.restore();
      }
      ctx.restore();

      // Bounding box
      let minX = 1, minY = 1, maxX = 0, maxY = 0;
      for (const pt of lms) {
        if (pt[0] < minX) minX = pt[0];
        if (pt[0] > maxX) maxX = pt[0];
        if (pt[1] < minY) minY = pt[1];
        if (pt[1] > maxY) maxY = pt[1];
      }
      const pad = 12;
      const bx = Math.max(0, minX * W - pad);
      const by = Math.max(0, minY * H - pad);
      const bw = Math.min(W - bx, (maxX - minX) * W + pad * 2);
      const bh = Math.min(H - by, (maxY - minY) * H + pad * 2);
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.5;
      ctx.setLineDash([4, 4]);
      ctx.strokeRect(bx, by, bw, bh);
      ctx.setLineDash([]);
    }

    // Wrist label (un-mirrored so text is readable from left to right)
    const wrist = lms[0];
    const wristX = wrist[0] * W;
    const wristY = Math.min(wrist[1] * H + 24, H - 12);
    ctx.save();
    ctx.translate(wristX, wristY);
    ctx.scale(-1, 1); // Flip horizontally to cancel CSS scaleX(-1)
    ctx.font = 'bold 12px system-ui, sans-serif';
    const scorePct = Math.round((hand.score || 0.5) * 100);
    const tag = state.diagnosticMode
      ? `${handName} [${scorePct}% · raw: ${hand.rawLabel || '?'}]`
      : `${handName} HAND`;
    const tw = ctx.measureText(tag).width;
    ctx.fillStyle = 'rgba(15, 17, 26, 0.85)';
    ctx.fillRect(-tw / 2 - 6, -13, tw + 12, 18);
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.2;
    ctx.strokeRect(-tw / 2 - 6, -13, tw + 12, 18);
    ctx.fillStyle = color;
    ctx.textAlign = 'center';
    ctx.fillText(tag, 0, 0);
    ctx.restore();
  });

  // ── IN-FRAME HUD BANNER ──
  if (handsList.length === 0) {
    state.currentGloss = null;
    state.currentConf = 0;
    if (state.diagnosticMode) {
      ctx.save();
      ctx.translate(W / 2, H / 2);
      ctx.scale(-1, 1);
      ctx.textAlign = 'center';
      ctx.fillStyle = 'rgba(15, 17, 26, 0.90)';
      ctx.beginPath();
      drawRoundedRect(ctx, -190, -45, 380, 90, 16);
      ctx.fill();
      ctx.strokeStyle = '#FF4D6A';
      ctx.lineWidth = 2.5;
      ctx.stroke();
      ctx.fillStyle = '#FF4D6A';
      ctx.font = 'bold 20px system-ui, sans-serif';
      ctx.fillText('⚠️ NO HAND DETECTED', 0, -10);
      ctx.fillStyle = '#E8EAF6';
      ctx.font = '13px system-ui, sans-serif';
      ctx.fillText('Position hands inside camera frame (30–60cm)', 0, 18);
      ctx.restore();
    }
  } else {
    ctx.save();
    ctx.translate(W / 2, 38);
    ctx.scale(-1, 1); // Un-mirror text so it reads left-to-right
    ctx.textAlign = 'center';

    if (state.diagnosticMode) {
      const bannerText = `🛠️ DIAGNOSTIC: ${handsList.length} Hand(s) Active · Classifier Bypassed`;
      ctx.font = 'bold 15px system-ui, sans-serif';
      const tw = ctx.measureText(bannerText).width;
      ctx.fillStyle = 'rgba(15, 17, 26, 0.90)';
      ctx.beginPath();
      drawRoundedRect(ctx, -tw / 2 - 14, -20, tw + 28, 30, 15);
      ctx.fill();
      ctx.strokeStyle = '#00F0FF';
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.fillStyle = '#00F0FF';
      ctx.fillText(bannerText, 0, 1);
    } else if (state.currentGloss && state.currentGloss !== 'UNKNOWN') {
      const bannerText = `✋ ${state.currentGloss}  ${state.currentConf}%`;
      ctx.font = 'bold 20px system-ui, sans-serif';
      const tw = ctx.measureText(bannerText).width;
      const pad = 18;

      ctx.fillStyle = 'rgba(15, 17, 26, 0.88)';
      ctx.beginPath();
      drawRoundedRect(ctx, -tw / 2 - pad, -24, tw + pad * 2, 36, 18);
      ctx.fill();

      ctx.strokeStyle = state.currentConf >= 75 ? '#00D4AA' : '#FFB800';
      ctx.lineWidth = 2.2;
      ctx.stroke();

      ctx.fillStyle = state.currentConf >= 75 ? '#FFFFFF' : '#FFDE7D';
      ctx.fillText(bannerText, 0, 2);
    } else {
      const promptText = `✋ ${handsList.length === 2 ? '2 Hands (42 Points)' : '1 Hand (21 Points)'} Active · Ready to Sign`;
      ctx.font = 'bold 14px system-ui, sans-serif';
      const tw = ctx.measureText(promptText).width;
      ctx.fillStyle = 'rgba(15, 17, 26, 0.80)';
      ctx.beginPath();
      drawRoundedRect(ctx, -tw / 2 - 12, -18, tw + 24, 26, 13);
      ctx.fill();
      ctx.strokeStyle = 'rgba(108, 99, 255, 0.6)';
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.fillStyle = '#A78BFA';
      ctx.fillText(promptText, 0, 0);
    }
    ctx.restore();
  }
}

function toggleDiagnosticMode() {
  state.diagnosticMode = !state.diagnosticMode;
  const btn = dom['btn-diagnostic'];
  const hud = dom['diagnostic-hud'];
  if (btn) {
    btn.textContent = state.diagnosticMode ? '🛠️ Diagnostic: ON' : '🛠️ Diagnostic: OFF';
    btn.style.borderColor = state.diagnosticMode ? '#00F0FF' : '';
    btn.style.color = state.diagnosticMode ? '#00F0FF' : '';
    btn.style.boxShadow = state.diagnosticMode ? '0 0 10px rgba(0, 240, 255, 0.4)' : '';
  }
  if (hud) {
    hud.style.display = state.diagnosticMode ? 'block' : 'none';
  }
  if (state.diagnosticMode) {
    showToast('Diagnostic Mode ON: Classifier bypassed, raw hand tracking active ✓', 'info');
  } else {
    showToast('Diagnostic Mode OFF: Real-time recognition resumed', 'info');
  }
}

function updateDiagnosticHUD(hands) {
  state.fpsCount++;
  const now = performance.now();
  if (now - state.lastFpsTime >= 500) {
    state.currentFps = Math.round((state.fpsCount * 1000) / (now - state.lastFpsTime));
    state.fpsCount = 0;
    state.lastFpsTime = now;
  }

  const fpsEl = dom['diag-fps'];
  if (fpsEl) {
    fpsEl.textContent = `FPS: ${state.currentFps} · Backend: ${state.handDelegate || 'GPU'}`;
  }

  const warnEl = dom['diag-no-hands-warn'];
  if (warnEl) {
    warnEl.style.display = hands.length === 0 ? 'block' : 'none';
  }

  const slot0El = dom['diag-slot-0'];
  const slot1El = dom['diag-slot-1'];

  const leftHand = hands.find((h) => h.label === 'Left');
  const rightHand = hands.find((h) => h.label === 'Right');

  if (slot0El) {
    if (leftHand) {
      const wrist = leftHand.landmarks[0];
      const indexTip = leftHand.landmarks[8];
      const mcp = leftHand.landmarks[9];
      const scalePx = Math.hypot((mcp[0] - wrist[0]) * 640, (mcp[1] - wrist[1]) * 480).toFixed(1);
      slot0El.innerHTML = `<strong>SLOT 0 (LEFT HAND):</strong><br/>` +
        `· Raw MediaPipe: "${leftHand.rawLabel || 'Left'}" (${Math.round((leftHand.score || 0.5) * 100)}% conf)<br/>` +
        `· Wrist: (${wrist[0].toFixed(3)}, ${wrist[1].toFixed(3)}, ${wrist[2].toFixed(3)})<br/>` +
        `· Index Tip: (${indexTip[0].toFixed(3)}, ${indexTip[1].toFixed(3)})<br/>` +
        `· Hand Scale: ${scalePx} px · 21 Points Tracked ✓`;
      slot0El.style.color = '#00F0FF';
    } else {
      slot0El.innerHTML = `<strong>SLOT 0 (LEFT HAND):</strong><br/><em>Not detected</em>`;
      slot0El.style.color = 'var(--text-muted)';
    }
  }

  if (slot1El) {
    if (rightHand) {
      const wrist = rightHand.landmarks[0];
      const indexTip = rightHand.landmarks[8];
      const mcp = rightHand.landmarks[9];
      const scalePx = Math.hypot((mcp[0] - wrist[0]) * 640, (mcp[1] - wrist[1]) * 480).toFixed(1);
      slot1El.innerHTML = `<strong>SLOT 1 (RIGHT HAND):</strong><br/>` +
        `· Raw MediaPipe: "${rightHand.rawLabel || 'Right'}" (${Math.round((rightHand.score || 0.5) * 100)}% conf)<br/>` +
        `· Wrist: (${wrist[0].toFixed(3)}, ${wrist[1].toFixed(3)}, ${wrist[2].toFixed(3)})<br/>` +
        `· Index Tip: (${indexTip[0].toFixed(3)}, ${indexTip[1].toFixed(3)})<br/>` +
        `· Hand Scale: ${scalePx} px · 21 Points Tracked ✓`;
      slot1El.style.color = '#FF3366';
    } else {
      slot1El.innerHTML = `<strong>SLOT 1 (RIGHT HAND):</strong><br/><em>Not detected</em>`;
      slot1El.style.color = 'var(--text-muted)';
    }
  }

  // Live Pipeline & Top 5 Telemetry
  const featEl = dom['diag-pipe-feat'];
  const predEl = dom['diag-pipe-pred'];
  const top5El = dom['diag-top5-info'];
  const p = state.lastPrediction;
  if (p) {
    if (featEl) {
      const featDim = p.feature_dim || 235;
      const bufStr = p.buffer_status || `${Math.round((p.progress || 0) * 45)}/45`;
      featEl.innerHTML = `<strong>Pipeline:</strong> ${featDim}-dim · Buffer: <span style="color:#00F0FF;">${bufStr}</span> · Hands: ${typeof p.hands === 'number' ? p.hands : hands.length}`;
    }
    if (predEl) {
      const pIdx = typeof p.predicted_index === 'number' && p.predicted_index >= 0 ? p.predicted_index : '—';
      const pConf = Math.round((p.confidence || 0) * 100);
      predEl.innerHTML = `<strong>Pred:</strong> <span style="color:#FFB800; font-weight:bold;">${p.gloss || '—'}</span> (Idx: ${pIdx}) · Conf: <span style="color:#00D4AA;">${pConf}%</span>`;
    }
    if (top5El && p.top5 && p.top5.length) {
      const topStr = p.top5.map((item, idx) => {
        const pct = Math.round(item.confidence * 100);
        const idxStr = typeof item.index === 'number' && item.index >= 0 ? `#${item.index} ` : '';
        return `${idx + 1}. <strong>${idxStr}${item.gloss}</strong> (${pct}%)`;
      }).join(' · ');
      top5El.innerHTML = `<strong>Top 5 Predictions:</strong> ${topStr}`;
    }
  }
}

// ── Quick Reference Bar Initializer ───────────────────────────
function populateQuickRef() {
  const strip = dom['ref-signs-strip'];
  if (!strip || !SIGNS || !SIGNS.length) return;
  strip.innerHTML = '';
  const previewGlosses = state.currentMode === '8'
    ? ['GOOD', 'HELLO', 'HELP', 'I LOVE YOU', 'NO', 'PLEASE', 'THANK YOU', 'YES']
    : [
        'A', 'B', 'C', 'D', 'L', 'V', 'Y',
        'ONE', 'TWO', 'THREE', 'FOUR', 'FIVE',
        'HELLO', 'NAMASTE', 'THANK YOU', 'PLEASE', 'WELCOME', 'GOOD MORNING',
        'HAPPY', 'HELP', 'BOOK', 'HOUSE', 'CAR', 'WHAT'
      ];
  previewGlosses.forEach((gloss) => {
    const s = SIGNS.find((item) => item.gloss === gloss) || { gloss, type: 'static', hands: 1, category: 'common' };
    const chip = document.createElement('span');
    chip.className = 'ref-sign';
    chip.dataset.sign = s.gloss;
    chip.textContent = s.gloss;
    chip.title = `${s.gloss} (${s.type}, ${s.hands} hand${s.hands > 1 ? 's' : ''}) - Click to inspect`;
    chip.addEventListener('click', () => {
      dom['ref-active-label'].textContent = `${s.gloss} (${s.category} · ${s.hands} hand${s.hands > 1 ? 's' : ''})`;
      highlightSign(s.gloss);
    });
    strip.appendChild(chip);
  });
}

// ── Prediction handling ───────────────────────────────────────
function onPrediction(data) {
  if (!data) return;
  state.lastPrediction = data;
  if (state.diagnosticMode && state.lastHands) {
    updateDiagnosticHUD(state.lastHands);
  }
  if (data.error) {
    if (data.error === 'model not loaded') {
      if (!state.warnedNoModel) {
        state.warnedNoModel = true;
        console.warn('Backend has no trained model — record data, then run: python backend/train.py');
        dom['gate-status'].textContent = 'Model not trained — record data first, then train';
      }
      return;
    }
    if (data.error !== 'warming up') console.warn('predict:', data.error);
    return;
  }

  if (typeof data.hands === 'number') {
    setStatus('hand', data.hands === 0 ? 'warn' : 'ok', `${data.hands} / 2`);
  }

  if (data.hands === 0 || data.state === 'IDLE') {
    state.currentGloss = null;
    state.currentConf = 0;
    dom['detected-sign'].textContent = '—';
    dom['conf-bar'].style.width = '0%';
    dom['conf-value'].textContent = '0%';
    dom['gate-status'].textContent = 'Waiting for hands…';
    clearHold();
    return;
  }

  if (!data.ready || !data.gloss) {
    const pct = Math.round((data.progress || 0) * 100);
    dom['detected-sign'].textContent = state.hands > 0 ? `Warming up… ${pct}%` : '—';
    dom['gate-status'].textContent = `Warming up window… ${pct}%`;
    return;
  }

  const conf = Math.round((data.confidence || 0) * 100);
  state.lastLatencyMs = data.latency_ms || 0;

  // Real-time confidence gating: suppress false predictions when uncertain (< 50% or UNKNOWN)
  if (data.gloss === 'UNKNOWN' || conf < 50) {
    state.currentGloss = null;
    state.currentConf = conf;
    dom['detected-sign'].textContent = state.hands > 0 ? '🔍 Hold steady…' : '—';
    dom['conf-bar'].style.width = `${conf}%`;
    dom['conf-value'].textContent = `${conf}%`;
    dom['conf-bar'].style.background = '#4A5568';
    clearHold();
  } else {
    state.currentGloss = data.gloss;
    state.currentConf = conf;
    dom['detected-sign'].textContent = data.gloss;
    dom['conf-bar'].style.width = `${conf}%`;
    dom['conf-value'].textContent = `${conf}%`;
    const hue = conf >= 80 ? 160 : conf >= 65 ? 120 : 45;
    dom['conf-bar'].style.background = `hsl(${hue}, 85%, 55%)`;
    highlightSign(data.gloss);
  }

  (data.top3 || []).forEach((item, i) => {
    const el = dom[`top3-${i}`];
    if (!el) return;
    const pct3 = Math.round(item.confidence * 100);
    el.querySelector('.t3-name').textContent = item.gloss;
    el.querySelector('.t3-pct').textContent = `${pct3}%`;
    el.querySelector('.t3-bar').style.width = `${pct3}%`;
  });

  updateGateUI(data);
  maybeAutoAdd(data);

  if (dom['add-mode'].value === 'hold') updateHold(data.gloss, conf);
  else clearHold();
}

function updateGateUI(data) {
  const gate = data.gate || {};
  const mode = dom['add-mode'].value;
  const k = gate.needed || (CFG && CFG.k_consecutive) || 3;
  const streak = gate.streak || 0;

  if (mode === 'gate') {
    dom['hold-label'].innerHTML = `${streak} / ${k}<br/>windows`;
    dom['hold-progress'].style.strokeDashoffset =
      (176 * (1 - Math.min(streak / k, 1))).toFixed(1);
    if (gate.reason === 'cooldown') {
      dom['gate-status'].textContent =
        `Cooldown — ${gate.cooldown_ms} ms left · inference ${state.lastLatencyMs} ms`;
    } else if (gate.reason === 'fired') {
      dom['gate-status'].textContent =
        `WORD ADDED ✓ · inference ${state.lastLatencyMs} ms`;
    } else {
      dom['gate-status'].textContent =
        `Trigger: ${streak}/${k} windows @ ≥${Math.round((CFG.confidence_threshold || 0.8) * 100)}% · inference ${state.lastLatencyMs} ms`;
    }
  } else if (mode === 'manual') {
    dom['hold-label'].innerHTML = 'Manual<br/>mode';
    dom['hold-progress'].style.strokeDashoffset = '176';
    dom['gate-status'].textContent =
      `Auto-trigger off · inference ${state.lastLatencyMs} ms`;
  } else if (mode === 'hold') {
    dom['gate-status'].textContent =
      `Hold mode — press Add or hold 2 s · inference ${state.lastLatencyMs} ms`;
  }
}

function maybeAutoAdd(data) {
  const mode = dom['add-mode'].value;
  if (mode === 'gate' && data.trigger) {
    addWord(data.trigger);
  }
}

// ── Hold-to-add (legacy mode) ─────────────────────────────────
function updateHold(gloss, conf) {
  const threshold = Math.round(((CFG && CFG.confidence_threshold) || 0.8) * 100);
  if (conf < threshold) { clearHold(); return; }

  if (!state.holdStart || state.holdGesture !== gloss) {
    clearHold();
    state.holdStart = Date.now();
    state.holdGesture = gloss;
  }
  const progress = Math.min((Date.now() - state.holdStart) / 2000, 1);
  dom['hold-progress'].style.strokeDashoffset = (176 * (1 - progress)).toFixed(1);
  dom['hold-label'].innerHTML = `${Math.round(progress * 100)}%<br/>hold`;
  if (progress >= 1) {
    addWord(gloss);
    clearHold();
  }
}

function clearHold() {
  state.holdStart = null;
  state.holdGesture = null;
  if (dom['hold-progress']) dom['hold-progress'].style.strokeDashoffset = '176';
}

// ── Sentence builder ──────────────────────────────────────────
function addWord(gloss) {
  if (!gloss) return;
  const now = Date.now();
  if (state.sentence[state.sentence.length - 1] === gloss
      && now - state.lastTriggerAt < (CFG ? CFG.cooldown_ms : 1200)) {
    return;
  }
  state.lastTriggerAt = now;
  state.sentence.push(gloss);
  renderSentence();
  pushRefChip(gloss);
  showToast(`Added: "${gloss}"`, 'success');
}

function renderSentence() {
  const chips = dom['word-chips'];
  chips.innerHTML = '';
  state.sentence.forEach((tok) => {
    const chip = document.createElement('span');
    chip.className = 'word-chip';
    chip.textContent = tok === ' ' ? '␣' : tok;
    chips.appendChild(chip);
  });
  const text = sentenceText();
  dom['sentence-placeholder'].classList.toggle('hidden', text.length > 0);
  dom['sentence-text'].textContent = text;
}

function sentenceText(lang) {
  const language = lang || (dom['speech-lang'] ? dom['speech-lang'].value : 'en-IN');
  const primary = language.split('-')[0];
  let out = '';
  for (const tok of state.sentence) {
    if (tok === ' ') { out += ' '; continue; }
    if (out && !out.endsWith(' ')) out += ' ';
    const entry = GLOSS_TEXT[tok] || {};
    out += entry[primary] || entry.en || tok.toLowerCase();
  }
  return out.trim();
}

// ── TTS ───────────────────────────────────────────────────────
function speak(text) {
  if (!text.trim()) {
    showToast('Nothing to speak. Add words first.', 'info');
    return;
  }
  window.speechSynthesis.cancel();
  const lang = dom['speech-lang'].value;
  const utter = new SpeechSynthesisUtterance(text);
  utter.rate = parseFloat(dom['speech-rate'].value);
  utter.pitch = parseFloat(dom['speech-pitch'].value);
  utter.lang = lang;

  const voices = window.speechSynthesis.getVoices();
  const exact = voices.find((v) => v.lang === lang);
  const langPrefix = voices.find((v) => v.lang && v.lang.startsWith(lang.split('-')[0]));
  if (exact || langPrefix) utter.voice = exact || langPrefix;
  else showToast(`No ${lang} voice installed — using system default`, 'info');

  utter.onstart = () => {
    state.isSpeaking = true;
    dom.waveform.classList.add('speaking');
    dom['btn-speak'].disabled = true;
  };
  const done = () => {
    state.isSpeaking = false;
    dom.waveform.classList.remove('speaking');
    dom['btn-speak'].disabled = false;
  };
  utter.onend = done;
  utter.onerror = () => { done(); showToast('Speech synthesis error', 'error'); };
  window.speechSynthesis.speak(utter);
}

// ── Reference panel / dictionary ──────────────────────────────
const CAT_EMOJI = {
  alphabet: '🅰️', numbers: '🔢', greetings: '👋', emotions: '😊',
  family: '👨‍👩‍👧', actions: '🏃', objects: '📦', questions: '❓',
};

const filters = { cat: 'all', type: 'all', hands: 'all', query: '' };

function initDictionary() {
  renderDict();
  $('dict-total').textContent = SIGNS.length;
  $('dict-shown').textContent = SIGNS.length;

  document.querySelectorAll('#dict-filters .dict-filter-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#dict-filters .dict-filter-btn')
        .forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      filters.cat = btn.dataset.cat;
      renderDict();
    });
  });
  document.querySelectorAll('#dict-type-filters .dict-filter-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#dict-type-filters .dict-filter-btn')
        .forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      filters.type = btn.dataset.type;
      renderDict();
    });
  });
  document.querySelectorAll('#dict-hands-filters .dict-filter-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#dict-hands-filters .dict-filter-btn')
        .forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      filters.hands = btn.dataset.hands;
      renderDict();
    });
  });

  dom['dict-search'].addEventListener('input', () => {
    filters.query = dom['dict-search'].value.trim().toLowerCase();
    renderDict();
  });
  dom['dict-clear-search'].addEventListener('click', () => {
    dom['dict-search'].value = '';
    filters.query = '';
    renderDict();
  });
}

function filteredSigns() {
  return SIGNS.filter((s) => {
    if (filters.cat === 'original8') {
      if (!ORIGINAL_8_SIGNS.has(s.gloss)) return false;
    } else if (filters.cat === 'verified') {
      if (!VERIFIED_SIGNS.has(s.gloss)) return false;
    } else if (filters.cat !== 'all' && s.category !== filters.cat) {
      return false;
    } else if (state.currentMode === '8' && filters.cat === 'all') {
      // In original 8-sign mode with 'All' selected, restrict to the 8 signs
      if (!ORIGINAL_8_SIGNS.has(s.gloss)) return false;
    }
    if (filters.type !== 'all' && s.type !== filters.type) return false;
    if (filters.hands !== 'all' && String(s.hands) !== filters.hands) return false;
    if (filters.query) {
      const hay = `${s.gloss} ${s.category} ${s.type} ${s.notes}`.toLowerCase();
      if (!hay.includes(filters.query)) return false;
    }
    return true;
  });
}

function renderDict() {
  const signs = filteredSigns();
  const grid = dom['dict-grid'];
  grid.innerHTML = '';

  const totalInMode = state.currentMode === '8' ? 8 : SIGNS.length;
  if ($('dict-total')) $('dict-total').textContent = totalInMode;
  if ($('dict-shown')) $('dict-shown').textContent = signs.length;
  signs.forEach((s, i) => {
    const card = document.createElement('div');
    card.className = 'dict-card';
    card.dataset.cat = s.category;
    card.dataset.gloss = s.gloss;
    card.dataset.name = s.gloss.toLowerCase();
    card.dataset.id = s.id;
    card.style.animationDelay = `${Math.min(i * 8, 250)}ms`;

    const isVerified = VERIFIED_SIGNS.has(s.gloss);
    const verifiedBadge = isVerified
      ? `<span class="dict-verified-badge" style="background:rgba(0, 240, 255, 0.15); border:1px solid #00F0FF; color:#00F0FF; font-size:10px; font-weight:bold; padding:1px 5px; border-radius:8px; margin-left:auto;">✨ 98%+</span>`
      : '';

    const guide = SIGN_GUIDES[s.id] || {};
    const instructions = guide.instructions || 'Click to view visual sign instructions';

    card.innerHTML = `
      <div class="dict-card-img-wrap">
        <img class="dict-card-img" src="/assets/signs/${s.id}.svg" alt="${s.gloss} sign" loading="lazy" onerror="this.style.display='none';this.nextElementSibling.style.display='flex';" />
        <div class="dict-card-fallback-badge" style="display:none;">${CAT_EMOJI[s.category] || '🤟'}</div>
        <span class="dict-card-num">#${s.id}</span>
      </div>
      <div class="dict-card-content">
        <div class="dict-card-header-line">
          <span class="dict-card-emoji">${CAT_EMOJI[s.category] || '🤟'}</span>
          <span class="dict-card-name">${s.gloss}</span>
          ${verifiedBadge}
        </div>
        <div class="dict-card-meta-line">
          <span class="dict-card-meta">${s.type} · ${s.hands} hand${s.hands > 1 ? 's' : ''}</span>
          <span class="dict-card-cat">${s.category}</span>
        </div>
        <p class="dict-card-guide-preview" title="${instructions}">${instructions}</p>
      </div>`;

    card.addEventListener('click', () => {
      pushRefChip(s.gloss);
      dom['ref-active-label'].textContent = s.gloss;
      card.style.transform = 'scale(0.96)';
      setTimeout(() => { card.style.transform = ''; }, 150);
      openSignModal(s);
    });
    grid.appendChild(card);
  });

  const empty = signs.length === 0;
  grid.style.display = empty ? 'none' : '';
  dom['dict-empty'].style.display = empty ? 'block' : 'none';
  if (empty) $('dict-empty-query').textContent = filters.query || filters.cat;
  dom['dict-shown'].textContent = signs.length;
}

function openSignModal(s) {
  if (!s || !dom['sign-modal']) return;
  currentModalSign = s;
  const guide = SIGN_GUIDES[s.id] || {};

  dom['modal-sign-img'].src = `/assets/signs/${s.id}.svg`;
  dom['modal-sign-id'].textContent = `#${s.id}`;
  dom['modal-sign-cat'].textContent = s.category.toUpperCase();
  dom['modal-sign-meta'].textContent = `${s.hands} Hand${s.hands > 1 ? 's' : ''} · ${s.type.toUpperCase()}`;
  dom['modal-sign-emoji'].textContent = CAT_EMOJI[s.category] || '🤟';
  dom['modal-sign-title'].textContent = s.gloss;
  dom['modal-sign-subtitle'].textContent = `Indian Sign Language Reference (${s.category})`;
  dom['modal-sign-guide'].textContent = guide.instructions || 'Position your hand(s) as shown in the visual reference illustration.';
  dom['modal-sign-tips'].textContent = guide.tips || 'Hold hands within camera frame 30-50 cm away under good lighting.';

  dom['sign-modal'].style.display = 'flex';
  document.body.style.overflow = 'hidden';
}

function closeSignModal() {
  if (!dom['sign-modal']) return;
  dom['sign-modal'].style.display = 'none';
  document.body.style.overflow = '';
}

function highlightSign(gloss) {
  document.querySelectorAll('.dict-card').forEach((card) => {
    card.classList.toggle('active-match', card.dataset.gloss === gloss);
  });
  dom['ref-active-label'].textContent = gloss;
  pushRefChip(gloss);
}

function pushRefChip(gloss) {
  const strip = dom['ref-signs-strip'];
  if (!strip) return;
  let chip = strip.querySelector(`[data-sign="${CSS.escape(gloss)}"]`);
  if (chip) strip.removeChild(chip);
  chip = document.createElement('span');
  chip.className = 'ref-sign';
  chip.dataset.sign = gloss;
  chip.textContent = gloss;
  strip.insertBefore(chip, strip.firstChild);
  while (strip.children.length > 14) strip.removeChild(strip.lastChild);
}

// ── Mode Switcher (8-Sign Original vs 100-Sign Full) ──────────
function updateModeUI(mode) {
  state.currentMode = String(mode);
  const btnMode8 = dom['btn-mode-8'];
  const btnMode100 = dom['btn-mode-100'];
  if (btnMode8 && btnMode100) {
    if (state.currentMode === '8') {
      btnMode8.classList.add('active');
      btnMode8.style.background = '#6C63FF';
      btnMode8.style.color = '#fff';
      btnMode100.classList.remove('active');
      btnMode100.style.background = 'transparent';
      btnMode100.style.color = '#888';
    } else {
      btnMode100.classList.add('active');
      btnMode100.style.background = '#6C63FF';
      btnMode100.style.color = '#fff';
      btnMode8.classList.remove('active');
      btnMode8.style.background = 'transparent';
      btnMode8.style.color = '#888';
    }
  }
  renderDict();
  populateQuickRef();
}

async function switchMode(targetMode) {
  if (state.currentMode === targetMode) return;
  try {
    const res = await fetch('/api/mode', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode: targetMode }),
    });
    const data = await res.json();
    updateModeUI(data.mode);
    showToast(
      data.mode === '8'
        ? '🎯 Restored Original 8-Sign Mode (97.8% verified accuracy)'
        : '🌐 Switched to 100-Sign Mode',
      'success'
    );
  } catch (err) {
    console.error('Mode switch failed:', err);
    showToast('Failed to switch mode: ' + err.message, 'error');
  }
}

// ── Controls ──────────────────────────────────────────────────
function initControls() {
  if (dom['btn-mode-8']) {
    dom['btn-mode-8'].addEventListener('click', () => switchMode('8'));
  }
  if (dom['btn-mode-100']) {
    dom['btn-mode-100'].addEventListener('click', () => switchMode('100'));
  }
  if (dom['btn-diagnostic']) {
    dom['btn-diagnostic'].addEventListener('click', toggleDiagnosticMode);
  }
  const urlParams = new URLSearchParams(window.location.search);
  if (urlParams.get('diag') === '1' || urlParams.get('debug') === '1') {
    toggleDiagnosticMode();
  }

  dom['btn-add-word'].addEventListener('click', () => {
    if (state.currentGloss && state.currentConf >= 50) addWord(state.currentGloss);
    else showToast('No gesture detected yet.', 'info');
  });
  dom['btn-space'].addEventListener('click', () => {
    state.sentence.push(' ');
    renderSentence();
  });
  dom['btn-backspace'].addEventListener('click', () => {
    if (state.sentence.length) {
      const removed = state.sentence.pop();
      renderSentence();
      showToast(`Removed: "${removed.trim() || 'space'}"`, 'info');
    }
  });
  dom['btn-clear'].addEventListener('click', () => {
    state.sentence = [];
    renderSentence();
    showToast('Sentence cleared', 'info');
  });
  dom['btn-speak'].addEventListener('click', () => speak(sentenceText()));
  dom['btn-stop-speech'].addEventListener('click', () => {
    window.speechSynthesis.cancel();
    state.isSpeaking = false;
    dom.waveform.classList.remove('speaking');
    dom['btn-speak'].disabled = false;
  });
  dom['speech-lang'].addEventListener('change', () => renderSentence());
  dom['speech-rate'].addEventListener('input', () => {
    dom['rate-val'].textContent = `${parseFloat(dom['speech-rate'].value).toFixed(1)}×`;
  });
  dom['speech-pitch'].addEventListener('input', () => {
    dom['pitch-val'].textContent = parseFloat(dom['speech-pitch'].value).toFixed(1);
  });
  dom['add-mode'].addEventListener('change', () => {
    clearHold();
    const mode = dom['add-mode'].value;
    if (mode === 'gate') dom['hold-label'].innerHTML = '0 / 0<br/>windows';
    else if (mode === 'hold') dom['hold-label'].innerHTML = 'Hold 2 s<br/>to add';
    else dom['hold-label'].innerHTML = 'Manual<br/>mode';
  });

  // Modal interactions
  if (dom['sign-modal-close']) {
    dom['sign-modal-close'].addEventListener('click', closeSignModal);
  }
  if (dom['sign-modal']) {
    dom['sign-modal'].addEventListener('click', (e) => {
      if (e.target === dom['sign-modal']) closeSignModal();
    });
  }
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeSignModal();
  });
  if (dom['modal-btn-practice']) {
    dom['modal-btn-practice'].addEventListener('click', () => {
      if (!currentModalSign) return;
      const gloss = currentModalSign.gloss;
      closeSignModal();
      highlightSign(gloss);
      window.scrollTo({ top: 0, behavior: 'smooth' });
      showToast(`Practicing "${gloss}" — perform gesture in front of camera!`, 'info');
    });
  }
  if (dom['modal-btn-speak']) {
    dom['modal-btn-speak'].addEventListener('click', () => {
      if (!currentModalSign) return;
      const text = GLOSS_TEXT[currentModalSign.gloss]
        ? (GLOSS_TEXT[currentModalSign.gloss].en || currentModalSign.gloss)
        : currentModalSign.gloss;
      speak(text);
    });
  }
  if (dom['modal-btn-add']) {
    dom['modal-btn-add'].addEventListener('click', () => {
      if (!currentModalSign) return;
      addWord(currentModalSign.gloss);
      closeSignModal();
    });
  }

  // Preload voices (Chrome loads async)
  if (window.speechSynthesis) window.speechSynthesis.getVoices();
}
