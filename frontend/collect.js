/**
 * ISL Data Collection — frontend logic.
 *
 * Records RAW MediaPipe landmarks (2 hand slots + optional pose) for T frames
 * and POSTs them to /api/collect. Nothing visual is ever stored.
 */

'use strict';

import {
  FilesetResolver,
  HandLandmarker,
  PoseLandmarker,
} from './vendor/mediapipe/vision_bundle.mjs';

const $ = (id) => document.getElementById(id);

const state = {
  cfg: null,
  signs: [],
  selectedSign: null,     // sign object or {id:'_unknown', gloss:'UNKNOWN', ...}
  handLandmarker: null,
  poseLandmarker: null,
  cameraReady: false,
  lastVideoTime: -1,
  recording: false,
  frames: [],             // captured raw frame payloads
  // rolling quality stats (preview)
  seen: 0,
  seenRequiredOk: 0,
  fpsSeen: 0,
  fpsAt: 0,
  lastClip: null,
};

function setStatus(id, level, text) {
  const pill = $(`status-${id}`);
  const val = $(`val-${id}`);
  if (!pill || !val) return;
  pill.className = `status-pill ${level}`;
  val.textContent = text;
}

function toast(msg, type = 'info') {
  const box = $('toast-container');
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.textContent = msg;
  box.appendChild(el);
  setTimeout(() => {
    el.classList.add('out');
    el.addEventListener('animationend', () => el.remove());
  }, 3200);
}

function msg(text, bad = false) {
  const el = $('collect-msg');
  el.textContent = text;
  el.style.color = bad ? 'var(--accent-danger)' : 'var(--text-muted)';
}

async function fetchJSON(url) {
  let target = url;
  if (window.location.protocol === 'file:') {
    target = `http://127.0.0.1:8080${url.startsWith('/') ? '' : '/'}${url}`;
  }
  const r = await fetch(target, { cache: 'no-store' });
  if (!r.ok) throw new Error(`${url} -> ${r.status}`);
  return r.json();
}

// ── Boot ──────────────────────────────────────────────────────
async function boot() {
  try {
    const [cfg, signs, progress] = await Promise.all([
      fetchJSON('/api/config'),
      fetchJSON('/api/signs'),
      fetchJSON('/api/progress'),
    ]);
    state.cfg = cfg;
    state.signs = signs;
    $('clip-frames').value = cfg.clip_frames;
    $('tip-target').textContent =
      `≥ ${cfg.target_clips_per_sign} clips / sign across ≥ ${cfg.target_signers_per_sign} signers`;
    renderSignPicker();
    renderProgress(progress);
    setStatus('progress', 'ok',
      `${progress.signs_complete}/${progress.signs_total} signs complete`);
  } catch (e) {
    toast(`Backend not reachable: ${e.message}`, 'error');
    setStatus('backend', 'err', 'Offline');
    return;
  }

  checkBackend();
  setInterval(checkBackend, 5000);
  initControls();

  try {
    await initMediaPipe();
    await startCamera();
  } catch (e) {
    console.error(e);
    toast(`Camera failed: ${e.message}`, 'error');
    setStatus('camera', 'err', 'Failed');
  }
}

if (document.readyState === 'loading') {
  window.addEventListener('DOMContentLoaded', boot);
} else {
  boot();
}

async function checkBackend() {
  try {
    const h = await fetchJSON('/api/health');
    setStatus('backend', h.ok ? 'ok' : 'err', h.ok ? 'Connected' : 'Error');
  } catch {
    setStatus('backend', 'err', 'Offline');
  }
}

// ── MediaPipe ─────────────────────────────────────────────────
async function initMediaPipe() {
  const fileset = await FilesetResolver.forVisionTasks('/vendor/mediapipe/wasm');
  state.handLandmarker = await HandLandmarker.createFromOptions(fileset, {
    baseOptions: { modelAssetPath: '/vendor/models/hand_landmarker.task' },
    numHands: 2,
    runningMode: 'VIDEO',
    minHandDetectionConfidence: 0.3,
    minHandPresenceConfidence: 0.3,
    minTrackingConfidence: 0.3,
  });
  if (state.cfg.pose_enabled) {
    try {
      state.poseLandmarker = await PoseLandmarker.createFromOptions(fileset, {
        baseOptions: { modelAssetPath: '/vendor/models/pose_landmarker_lite.task' },
        numPoses: 1,
        runningMode: 'VIDEO',
        minPoseDetectionConfidence: 0.3,
        minTrackingConfidence: 0.3,
      });
    } catch (e) {
      console.warn('pose unavailable', e);
      state.poseLandmarker = null;
    }
  }
}

async function startCamera() {
  const stream = await navigator.mediaDevices.getUserMedia({
    video: { width: { ideal: 640 }, height: { ideal: 480 }, frameRate: { ideal: 30 } },
    audio: false,
  });
  const video = $('input-video');
  video.srcObject = stream;
  await video.play();
  state.cameraReady = true;
  setStatus('camera', 'ok', `${video.videoWidth}×${video.videoHeight}`);
  requestAnimationFrame(loop);
}

// ── Frame loop ────────────────────────────────────────────────
let isCollecting = false;
let lastCollectTs = 0;
let lastPoseCollectTs = 0;

async function loop() {
  const video = $('input-video');
  if (!state.cameraReady || video.readyState < 2) {
    requestAnimationFrame(loop);
    return;
  }
  if (state.handLandmarker && !isCollecting) {
    isCollecting = true;
    try { await processFrame(video, performance.now()); }
    catch (e) { console.error('collect frame error:', e); }
    finally { isCollecting = false; }
  }
  requestAnimationFrame(loop);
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

function resolveHands(res) {
  const rawList = res.landmarks || [];
  const now = performance.now();
  if (!rawList.length) {
    if (now - Math.max(handTracker.tracks.Left.lastSeen, handTracker.tracks.Right.lastSeen) > 400) {
      handTracker.reset();
    }
    return [];
  }

  const parsed = rawList.slice(0, 2).map((lms, i) => {
    const cat = res.handedness && res.handedness[i] && res.handedness[i][0];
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

    // Case 1: MediaPipe is confident and predicts distinct hands (preserves crossed hands)
    if (a0 && a1 && a0 !== a1 && parsed[0].score >= 0.55 && parsed[1].score >= 0.55) {
      parsed[0].label = a0;
      parsed[1].label = a1;
    } else {
      // Ambiguous collision fallback: temporal distance to previous active tracks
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
    landmarks: item.landmarks,
    wristX: item.wristX,
  }));
}

async function processFrame(video, rawTs) {
  const ts = Math.max(rawTs, lastCollectTs + 1);
  lastCollectTs = ts;

  const res = state.handLandmarker.detectForVideo(video, ts);
  let pose = null;
  if (state.poseLandmarker && (ts - lastPoseCollectTs >= 200)) {
    try {
      lastPoseCollectTs = ts;
      const pr = state.poseLandmarker.detectForVideo(video, ts);
      if (pr && pr.landmarks && pr.landmarks.length) {
        pose = { landmarks: pr.landmarks[0].map((p) => [p.x, p.y, p.z]) };
      }
    } catch { pose = null; }
  }

  const hands = resolveHands(res);

  draw(hands);
  updateQuality(hands);

  if (state.recording) {
    state.frames.push({
      ts,
      w: video.videoWidth,
      h: video.videoHeight,
      hands,
      pose,
    });
    $('q-frames').innerHTML = `frames: <b>${state.frames.length}/${$('clip-frames').value}</b>`;
    if (state.frames.length >= clampFrames()) finishRecording(true);
  }

  // fps
  state.fpsSeen++;
  const now = performance.now();
  if (now - state.fpsAt > 1000) {
    $('q-fps').innerHTML = `fps: <b>${state.fpsSeen}</b>`;
    state.fpsSeen = 0;
    state.fpsAt = now;
  }
}

function clampFrames() {
  const v = parseInt($('clip-frames').value, 10) || state.cfg.clip_frames;
  return Math.min(Math.max(v, state.cfg.clip_min_frames), state.cfg.clip_max_frames);
}

function requiredHands() {
  return state.selectedSign ? (state.selectedSign.hands || 1) : 1;
}

function updateQuality(hands) {
  const slots = new Set(hands.map((h) => (h.label.startsWith('L') ? 0 : 1)));
  const okNow = requiredHands() === 2 ? slots.size >= 2 : slots.size >= 1;
  if (!state.recording) {
    state.seen++;
    if (okNow) state.seenRequiredOk++;
    if (state.seen > 300) { state.seen = 150; state.seenRequiredOk = Math.round(state.seenRequiredOk / 2); }
  }
  const frac = state.seen ? state.seenRequiredOk / state.seen : 0;
  const vis = $('q-vis');
  vis.innerHTML = `required visible: <b>${Math.round(frac * 100)}%</b>`;
  vis.className = `quality-chip ${frac >= state.cfg.min_hand_visibility ? 'good' : 'bad'}`;
  $('q-hands').innerHTML = `hands/frame: <b>${slots.size}</b>`;
}

function draw(res) {
  const video = $('input-video');
  const canvas = $('output-canvas');
  const W = video.videoWidth || 640;
  const H = video.videoHeight || 480;
  if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, W, H);
  const CONN = [
    [0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8],
    [0, 9], [9, 10], [10, 11], [11, 12], [0, 13], [13, 14], [14, 15], [15, 16],
    [0, 17], [17, 18], [18, 19], [19, 20], [5, 9], [9, 13], [13, 17],
  ];
  hands.forEach((hand) => {
    const isLeft = hand.label.toLowerCase().startsWith('l');
    const color = isLeft ? '#00D4AA' : '#FF6584';
    const lms = hand.landmarks;
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    for (const [a, b] of CONN) {
      ctx.beginPath();
      ctx.moveTo(lms[a][0] * W, lms[a][1] * H);
      ctx.lineTo(lms[b][0] * W, lms[b][1] * H);
      ctx.stroke();
    }
    ctx.fillStyle = color;
    for (const p of lms) {
      ctx.beginPath();
      ctx.arc(p[0] * W, p[1] * H, 3, 0, Math.PI * 2);
      ctx.fill();
    }
    const tag = isLeft ? 'LEFT HAND' : 'RIGHT HAND';
    const wrist = lms[0];
    ctx.save();
    ctx.translate(wrist[0] * W, Math.min(wrist[1] * H + 22, H - 10));
    ctx.scale(-1, 1); // Flip horizontally to cancel CSS scaleX(-1)
    ctx.font = 'bold 12px system-ui, sans-serif';
    ctx.textAlign = 'center';
    const tw = ctx.measureText(tag).width;
    ctx.fillStyle = 'rgba(15, 17, 26, 0.85)';
    ctx.fillRect(-tw / 2 - 6, -13, tw + 12, 18);
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.2;
    ctx.strokeRect(-tw / 2 - 6, -13, tw + 12, 18);
    ctx.fillStyle = color;
    ctx.fillText(tag, 0, 0);
    ctx.restore();
  });
}

// ── Sign picker ───────────────────────────────────────────────
function renderSignPicker() {
  const q = $('sign-search').value.trim().toLowerCase();
  const box = $('sign-picker');
  box.innerHTML = '';
  const items = state.signs.filter((s) =>
    !q || `${s.gloss} ${s.category} ${s.type}`.toLowerCase().includes(q));
  items.forEach((s) => {
    const b = document.createElement('button');
    b.className = 'sign-opt' + (state.selectedSign && state.selectedSign.id === s.id ? ' selected' : '');
    b.innerHTML = `${s.gloss}<small>${s.type} · ${s.hands}h · ${s.category}</small>`;
    b.addEventListener('click', () => {
      state.selectedSign = s;
      state.seen = 0; state.seenRequiredOk = 0;
      renderSignPicker();
      msg(`Selected: ${s.gloss} (${s.type}, ${s.hands} hand${s.hands > 1 ? 's' : ''}) — press Record.`);
      $('btn-save').disabled = true;
    });
    box.appendChild(b);
  });
}

// ── Recording flow ────────────────────────────────────────────
async function startRecording() {
  if (!state.cameraReady) { toast('Camera not ready', 'error'); return; }
  if (!state.selectedSign) { toast('Pick a sign first', 'error'); return; }
  const signer = $('signer-id').value.trim();
  if (!signer) { toast('Enter your signer ID first', 'error'); return; }

  $('btn-record').disabled = true;
  state.recording = false;
  state.frames = [];
  state.lastClip = null;

  const cd = $('countdown');
  cd.classList.add('show');
  for (const n of ['3', '2', '1']) {
    cd.textContent = n;
    await new Promise((r) => setTimeout(r, 700));
  }
  cd.classList.remove('show');

  state.recording = true;
  $('rec-badge').style.display = 'inline-block';
  $('btn-discard').disabled = false;
  $('btn-save').disabled = true;
  msg(`Recording ${state.selectedSign.gloss} — ${clampFrames()} frames…`);
}

function finishRecording(complete) {
  state.recording = false;
  $('rec-badge').style.display = 'none';
  $('btn-record').disabled = false;
  $('btn-discard').disabled = false;

  const frames = state.frames;
  const need = requiredHands();
  let okFrames = 0;
  for (const f of frames) {
    const slots = new Set(f.hands.map((h) => (h.label.startsWith('L') ? 0 : 1)));
    if (need === 2 ? slots.size >= 2 : slots.size >= 1) okFrames++;
  }
  const frac = frames.length ? okFrames / frames.length : 0;
  const minFramesOk = frames.length >= state.cfg.clip_min_frames;
  const visOk = frac >= state.cfg.min_hand_visibility;
  const ok = complete && minFramesOk && visOk;

  if (ok) {
    state.lastClip = frames;
    $('btn-save').disabled = false;
    msg(`Clip OK — ${frames.length} frames, required hand(s) visible in ${(frac * 100).toFixed(0)}%. Press Save.`, false);
    toast('Clip captured ✓', 'success');
  } else {
    state.lastClip = null;
    $('btn-save').disabled = true;
    const why = !complete ? 'recording interrupted'
      : !minFramesOk ? `too few frames (${frames.length})`
      : `hand(s) visible only ${(frac * 100).toFixed(0)}% (< ${Math.round(state.cfg.min_hand_visibility * 100)}%)`;
    msg(`Clip REJECTED: ${why}. Try again.`, true);
    toast('Quality check failed — re-record', 'error');
  }
}

async function saveClip() {
  if (!state.lastClip) return;
  const payload = {
    signer_id: $('signer-id').value.trim(),
    sign_id: state.selectedSign.id,
    lighting: $('lighting').value,
    frames: state.lastClip,
    mirrored: false,
    notes: '',
  };
  $('btn-save').disabled = true;
  try {
    const res = await fetch('/api/collect', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      const detail = data.detail ? ` — ${data.detail.reason || data.error}` : '';
      msg(`Save failed${detail}`, true);
      toast(`Save failed${detail}`, 'error');
      $('btn-save').disabled = false;
      return;
    }
    toast(`Saved ${data.gloss} → ${data.path}`, 'success');
    msg(`Saved: ${data.path}. Ready for the next clip.`, false);
    state.frames = [];
    state.lastClip = null;
    $('btn-discard').disabled = true;
    refreshProgress();
  } catch (e) {
    msg(`Save failed: ${e.message}`, true);
    toast(`Save failed: ${e.message}`, 'error');
    $('btn-save').disabled = false;
  }
}

// ── Progress ──────────────────────────────────────────────────
async function refreshProgress() {
  try {
    const p = await fetchJSON('/api/progress');
    renderProgress(p);
    setStatus('progress', p.signs_complete === p.signs_total ? 'ok' : 'warn',
      `${p.signs_complete}/${p.signs_total} signs complete`);
  } catch (e) {
    toast(`Progress refresh failed: ${e.message}`, 'error');
  }
}

function renderProgress(p) {
  const body = $('progress-body');
  body.innerHTML = '';
  const byId = Object.fromEntries(p.per_sign.map((x) => [x.id, x]));
  const rows = [...state.signs].sort((a, b) => {
    const pa = byId[a.id] || { clips: 0, signers: 0 };
    const pb = byId[b.id] || { clips: 0, signers: 0 };
    return (pa.clips / p.target_clips) - (pb.clips / p.target_clips)
        || (pa.signers - pb.signers);
  });
  for (const s of rows) {
    const d = byId[s.id] || { clips: 0, signers: 0, per_signer: {} };
    const pct = Math.min(100, Math.round(
      100 * (0.7 * Math.min(d.clips / p.target_clips, 1)
           + 0.3 * Math.min(d.signers / p.target_signers, 1))));
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>${s.gloss}</td>
      <td>${s.type}</td>
      <td>${s.hands}</td>
      <td><b>${d.clips}</b> / ${p.target_clips}</td>
      <td><b>${d.signers}</b> / ${p.target_signers}</td>
      <td><div class="bar ${pct < 100 ? 'warn' : ''}"><i style="width:${pct}%"></i></div></td>
      <td class="${d.complete ? 'result-ok' : ''}">${d.complete ? 'READY' : 'pending'}</td>`;
    body.appendChild(tr);
  }
  const unknownCell = `idle/unknown clips: <b>${p.unknown_clips}</b>`;
  if (!$('unknown-row')) {
    const tr = document.createElement('tr');
    tr.id = 'unknown-row';
    tr.innerHTML = `<td colspan="7">${unknownCell} (needed for the no-false-trigger class)</td>`;
    body.appendChild(tr);
  } else {
    $('unknown-row').firstElementChild.innerHTML = unknownCell;
  }
}

// ── Controls ──────────────────────────────────────────────────
function initControls() {
  $('btn-record').addEventListener('click', startRecording);
  $('btn-save').addEventListener('click', saveClip);
  $('btn-discard').addEventListener('click', () => {
    state.recording = false;
    state.frames = [];
    state.lastClip = null;
    $('rec-badge').style.display = 'none';
    $('btn-record').disabled = false;
    $('btn-discard').disabled = true;
    $('btn-save').disabled = true;
    msg('Clip discarded.', false);
  });
  $('btn-unknown').addEventListener('click', () => {
    state.selectedSign = {
      id: '_unknown', gloss: 'UNKNOWN', type: 'dynamic', hands: 1, category: 'other',
    };
    renderSignPicker();
    msg('Recording IDLE / UNKNOWN clip — relax, move naturally, no sign. Press Record.', false);
  });
  $('sign-search').addEventListener('input', renderSignPicker);
  $('btn-refresh').addEventListener('click', refreshProgress);
}
