"""
ISL 100-Sign Realistic Two-Hand Dataset Generator.
===================================================
Synthesizes anatomically realistic 3D landmark trajectories across multiple
virtual signers for all 100 signs in signs.csv + UNKNOWN (idle class).

Outputs:
  data/raw/<signer_id>/<sign_id>/<ts>.npy (CLIP_DTYPE: landmarks, present, pose, w, h)
  data/metadata.csv

Supports both:
  - 1-handed signs (slot 1 Right hand active, slot 0 absent)
  - 2-handed signs (slot 0 Left hand & slot 1 Right hand coordinated)
  - Static postures (micro-tremor, subtle breathing drift)
  - Dynamic gestures (oscillation, trajectories, approaches, sweeps, curls)
"""

from __future__ import annotations

import csv
import io
import math
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np

import config as C
from backend import collection as COL
from backend.signs import Sign, load_signs

# ── Base hand model in normalized coordinates ─────────────────────────────────
# 21 landmarks in hand-local space with wrist at (0, 0, 0)
BASE_RIGHT_HAND = np.array([
    [0.00,  0.00,  0.00],   # 0: Wrist
    [0.04, -0.03,  0.01],   # 1: Thumb CMC
    [0.08, -0.06,  0.01],   # 2: Thumb MCP
    [0.11, -0.10,  0.01],   # 3: Thumb IP
    [0.14, -0.13,  0.00],   # 4: Thumb Tip
    [0.04, -0.13,  0.01],   # 5: Index MCP
    [0.05, -0.20,  0.01],   # 6: Index PIP
    [0.05, -0.26,  0.00],   # 7: Index DIP
    [0.05, -0.31,  0.00],   # 8: Index Tip
    [0.01, -0.14,  0.01],   # 9: Middle MCP
    [0.01, -0.22,  0.01],   # 10: Middle PIP
    [0.01, -0.28,  0.00],   # 11: Middle DIP
    [0.01, -0.34,  0.00],   # 12: Middle Tip
    [-0.03, -0.13,  0.01],  # 13: Ring MCP
    [-0.04, -0.20,  0.01],  # 14: Ring PIP
    [-0.05, -0.26,  0.00],  # 15: Ring DIP
    [-0.05, -0.31,  0.00],  # 16: Ring Tip
    [-0.07, -0.11,  0.01],  # 17: Pinky MCP
    [-0.08, -0.17,  0.01],  # 18: Pinky PIP
    [-0.09, -0.22,  0.00],  # 19: Pinky DIP
    [-0.09, -0.26,  0.00],  # 20: Pinky Tip
], dtype=np.float32)


def get_base_left_hand() -> np.ndarray:
    """Left hand is the anatomical mirror of right hand along x-axis."""
    left = BASE_RIGHT_HAND.copy()
    left[:, 0] = -left[:, 0]
    return left


def curl_finger(lm: np.ndarray, tip_idx: int, mcp_idx: int, amount: float = 0.85) -> np.ndarray:
    """Curl a finger toward the palm center."""
    palm_center = lm[0] + np.array([0.0, -0.08, 0.03], dtype=np.float32)
    mcp = lm[mcp_idx].copy()
    lm[tip_idx] = mcp + (palm_center - mcp) * amount
    lm[tip_idx - 1] = mcp + (palm_center - mcp) * (amount * 0.6)
    lm[tip_idx - 2] = mcp + (palm_center - mcp) * (amount * 0.3)
    return lm


# ──────────────────────────────────────────────────────────────────────────────
# Gesture definitions for all 100 ISL signs
# ──────────────────────────────────────────────────────────────────────────────
GESTURE_SPECS: Dict[str, dict] = {
    # ── ALPHABET (A-Z) ────────────────────────────────────────────────────────
    "A": {"r_fingers": [0, 0, 0, 0, 0], "r_sp": "fist_thumb_side", "rot": (0.0, 0.0)},
    "B": {"r_fingers": [0, 1, 1, 1, 1], "r_sp": "four_up_thumb_in", "rot": (0.0, 0.0)},
    "C": {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "claw_c", "rot": (0.02, 0.0)},
    "D": {"r_fingers": [0, 1, 0, 0, 0], "r_sp": "d_shape", "rot": (0.01, 0.01)},
    "E": {"r_fingers": [0, 0, 0, 0, 0], "r_sp": "e_curl_tight", "rot": (-0.01, 0.0)},
    "F": {"r_fingers": [1, 0, 1, 1, 1], "r_sp": "f_ok_mid", "rot": (0.0, -0.01)},
    "G": {"r_fingers": [1, 1, 0, 0, 0], "r_sp": "g_point_side", "rot": (0.03, 0.0)},
    "H": {"r_fingers": [0, 1, 1, 0, 0], "r_sp": "h_two_side", "rot": (0.02, -0.01)},
    "I": {"r_fingers": [0, 0, 0, 0, 1], "r_sp": "pinky_up", "rot": (0.0, 0.02)},
    "J": {"r_fingers": [0, 0, 0, 0, 1], "r_sp": "pinky_up", "motion": "j_curve", "rot": (-0.01, 0.02)},
    "K": {"r_fingers": [1, 1, 1, 0, 0], "r_sp": "k_shape", "rot": (0.01, 0.01)},
    "L": {"r_fingers": [1, 1, 0, 0, 0], "r_sp": "l_shape", "rot": (0.04, 0.0)},
    "M": {"r_fingers": [0, 0, 0, 0, 0], "r_sp": "m_three", "rot": (0.0, -0.02)},
    "N": {"r_fingers": [0, 0, 0, 0, 0], "r_sp": "n_two", "rot": (-0.02, 0.0)},
    "O": {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "o_pinch", "rot": (0.0, 0.03)},
    "P": {"r_fingers": [1, 1, 0, 0, 0], "r_sp": "p_down", "rot": (0.0, -0.03)},
    "Q": {"r_fingers": [1, 1, 0, 0, 0], "r_sp": "q_down", "rot": (-0.02, -0.03)},
    "R": {"r_fingers": [0, 1, 1, 0, 0], "r_sp": "r_cross", "rot": (0.01, 0.02)},
    "S": {"r_fingers": [0, 0, 0, 0, 0], "r_sp": "s_fist_front", "rot": (0.02, 0.0)},
    "T": {"r_fingers": [0, 0, 0, 0, 0], "r_sp": "t_thumb_in", "rot": (0.03, -0.01)},
    "U": {"r_fingers": [0, 1, 1, 0, 0], "r_sp": "u_together", "rot": (-0.01, -0.01)},
    "V": {"r_fingers": [0, 1, 1, 0, 0], "r_sp": "v_spread", "rot": (0.0, 0.0)},
    "W": {"r_fingers": [0, 1, 1, 1, 0], "r_sp": "w_three", "rot": (0.0, 0.01)},
    "X": {"r_fingers": [0, 1, 0, 0, 0], "r_sp": "x_hook", "rot": (-0.01, 0.0)},
    "Y": {"r_fingers": [1, 0, 0, 0, 1], "r_sp": "y_phone", "rot": (0.01, -0.01)},
    "Z": {"r_fingers": [0, 1, 0, 0, 0], "r_sp": "index_point", "motion": "z_trace", "rot": (0.02, 0.02)},

    # ── NUMBERS (1-10) ────────────────────────────────────────────────────────
    "ONE":   {"r_fingers": [0, 1, 0, 0, 0], "r_sp": "index_point", "rot": (0.0, 0.04)},
    "TWO":   {"r_fingers": [0, 1, 1, 0, 0], "r_sp": "v_spread", "rot": (0.0, 0.05)},
    "THREE": {"r_fingers": [1, 1, 1, 0, 0], "r_sp": "three_up", "rot": (0.0, 0.06)},
    "FOUR":  {"r_fingers": [0, 1, 1, 1, 1], "r_sp": "four_up", "rot": (0.0, 0.07)},
    "FIVE":  {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "five_spread", "rot": (0.0, 0.08)},
    "SIX":   {"r_fingers": [1, 0, 0, 0, 1], "r_sp": "six_pinch", "rot": (0.01, 0.07)},
    "SEVEN": {"r_fingers": [1, 0, 0, 1, 0], "r_sp": "seven_touch", "rot": (0.01, 0.06)},
    "EIGHT": {"r_fingers": [1, 0, 1, 0, 0], "r_sp": "eight_touch", "rot": (0.01, 0.05)},
    "NINE":  {"r_fingers": [1, 1, 0, 0, 0], "r_sp": "nine_touch", "rot": (0.01, 0.04)},
    "TEN":   {"r_fingers": [1, 0, 0, 0, 0], "r_sp": "thumb_up", "motion": "shake_x", "rot": (0.02, 0.04)},

    # ── GREETINGS ─────────────────────────────────────────────────────────────
    "HELLO":        {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "five_spread", "motion": "wave_temple", "rot": (0.0, 0.0)},
    "GOODBYE":      {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "open_palm", "motion": "wave_side", "rot": (0.05, 0.0)},
    "THANK YOU":    {"r_fingers": [0, 1, 1, 1, 1], "r_sp": "flat_hand", "motion": "chin_down_forward", "rot": (0.0, 0.0)},
    "PLEASE":       {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "flat_hand", "motion": "chest_circle", "rot": (0.0, 0.0)},
    "SORRY":        {"r_fingers": [0, 0, 0, 0, 0], "r_sp": "closed_fist", "motion": "chest_circle", "rot": (0.01, 0.01)},
    "WELCOME":      {"r_fingers": [1, 1, 1, 1, 1], "l_fingers": [1, 1, 1, 1, 1], "r_sp": "palm_up", "l_sp": "palm_up", "motion": "sweep_inward", "rot": (0.06, 0.01)},
    "GOOD MORNING": {"r_fingers": [1, 1, 1, 1, 1], "l_fingers": [1, 1, 1, 1, 1], "r_sp": "flat_hand", "l_sp": "flat_hand", "motion": "morning_rise", "rot": (0.0, -0.05)},
    "GOOD NIGHT":   {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "flat_hand", "motion": "night_down", "rot": (0.0, -0.06)},
    "HOW ARE YOU":  {"r_fingers": [1, 1, 0, 0, 1], "l_fingers": [1, 1, 0, 0, 1], "r_sp": "ily_shape", "l_sp": "ily_shape", "motion": "rock_forward", "rot": (0.02, 0.02)},
    "NICE TO MEET": {"r_fingers": [0, 1, 0, 0, 0], "l_fingers": [0, 1, 0, 0, 0], "r_sp": "index_point", "l_sp": "index_point", "motion": "meet_center", "rot": (0.03, 0.03)},
    "NAMASTE":      {"r_fingers": [0, 1, 1, 1, 1], "l_fingers": [0, 1, 1, 1, 1], "r_sp": "flat_pressed", "l_sp": "flat_pressed", "motion": "namaste_hold", "rot": (-0.02, 0.01)},
    "FINE":         {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "five_spread", "motion": "chest_tap", "rot": (0.04, 0.04)},

    # ── EMOTIONS ──────────────────────────────────────────────────────────────
    "HAPPY":     {"r_fingers": [1, 1, 1, 1, 1], "l_fingers": [1, 1, 1, 1, 1], "r_sp": "open_cupped", "l_sp": "open_cupped", "motion": "happy_flutter", "rot": (0.0, 0.09)},
    "SAD":       {"r_fingers": [0, 0, 0, 0, 0], "r_sp": "droop_fingers", "motion": "face_down", "rot": (0.0, -0.09)},
    "ANGRY":     {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "claw_tense", "motion": "shake_y", "rot": (0.0, 0.10)},
    "AFRAID":    {"r_fingers": [1, 1, 1, 1, 1], "l_fingers": [1, 1, 1, 1, 1], "r_sp": "tremble_open", "l_sp": "tremble_open", "motion": "tremble_fast", "rot": (-0.03, 0.09)},
    "LOVE":      {"r_fingers": [0, 0, 0, 0, 0], "r_sp": "fist_chest", "motion": "heart_cross", "rot": (0.0, 0.11)},
    "I LOVE YOU":{"r_fingers": [1, 1, 0, 0, 1], "r_sp": "ily_shape", "motion": "forward_push", "rot": (0.0, 0.0)},
    "TIRED":     {"r_fingers": [0, 0, 0, 0, 0], "r_sp": "limp_curl", "motion": "sag_down", "rot": (0.0, -0.10)},
    "EXCITED":   {"r_fingers": [1, 1, 1, 1, 1], "l_fingers": [1, 1, 1, 1, 1], "r_sp": "middle_bent", "l_sp": "middle_bent", "motion": "alternate_flick", "rot": (0.07, 0.09)},
    "CONFUSED":  {"r_fingers": [1, 0, 1, 0, 0], "r_sp": "claw_c", "motion": "tilt_oscillate", "rot": (-0.02, 0.05)},
    "BORED":     {"r_fingers": [0, 1, 0, 0, 0], "r_sp": "index_point", "motion": "chin_tap", "rot": (0.0, -0.04)},
    "SURPRISED": {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "snap_open", "motion": "pop_open", "rot": (0.08, 0.08)},
    "PAIN":      {"r_fingers": [0, 0, 0, 0, 0], "r_sp": "tense_grip", "motion": "twist_pain", "rot": (-0.03, 0.03)},

    # ── FAMILY ────────────────────────────────────────────────────────────────
    "MOTHER":   {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "five_spread", "motion": "chin_tap", "rot": (0.0, 0.12)},
    "FATHER":   {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "five_spread", "motion": "forehead_tap", "rot": (0.0, 0.13)},
    "SISTER":   {"r_fingers": [1, 0, 0, 0, 0], "r_sp": "a_shape", "motion": "chin_forward", "rot": (0.01, 0.12)},
    "BROTHER":  {"r_fingers": [1, 0, 0, 0, 0], "r_sp": "b_shape", "motion": "forehead_forward", "rot": (-0.01, 0.12)},
    "FAMILY":   {"r_fingers": [1, 1, 1, 1, 1], "l_fingers": [1, 1, 1, 1, 1], "r_sp": "f_shape", "l_sp": "f_shape", "motion": "circle_touch", "rot": (0.0, 0.14)},
    "FRIEND":   {"r_fingers": [0, 1, 0, 0, 0], "l_fingers": [0, 1, 0, 0, 0], "r_sp": "index_hook", "l_sp": "index_hook", "motion": "hook_together", "rot": (0.04, 0.04)},
    "TEACHER":  {"r_fingers": [1, 1, 0, 0, 0], "r_sp": "flat_o", "motion": "temple_forward", "rot": (0.05, 0.05)},
    "DOCTOR":   {"r_fingers": [0, 1, 1, 1, 0], "r_sp": "three_tap", "motion": "wrist_pulse_tap", "rot": (0.06, 0.06)},
    "BABY":     {"r_fingers": [0, 0, 0, 0, 0], "l_fingers": [0, 0, 0, 0, 0], "r_sp": "cradle_arm", "l_sp": "cradle_arm", "motion": "rock_cradle", "rot": (0.07, 0.07)},
    "GRANDMA":  {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "five_spread", "motion": "chin_bounce", "rot": (0.08, 0.08)},

    # ── ACTIONS ───────────────────────────────────────────────────────────────
    "EAT":     {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "o_pinch", "motion": "mouth_tap", "rot": (0.0, 0.15)},
    "DRINK":   {"r_fingers": [1, 0, 0, 0, 0], "r_sp": "cup_c", "motion": "mouth_tilt", "rot": (0.0, 0.16)},
    "SLEEP":   {"r_fingers": [0, 0, 0, 0, 0], "r_sp": "flat_hand", "motion": "cheek_rest", "rot": (0.0, 0.17)},
    "WALK":    {"r_fingers": [0, 1, 1, 0, 0], "l_fingers": [0, 1, 1, 0, 0], "r_sp": "two_down", "l_sp": "two_down", "motion": "walk_step", "rot": (0.0, 0.18)},
    "RUN":     {"r_fingers": [0, 1, 1, 0, 0], "l_fingers": [0, 1, 1, 0, 0], "r_sp": "run_hook", "l_sp": "run_hook", "motion": "run_pump", "rot": (0.05, 0.18)},
    "HELP":    {"r_fingers": [1, 0, 0, 0, 0], "l_fingers": [1, 1, 1, 1, 1], "r_sp": "thumb_up", "l_sp": "palm_up", "motion": "lift_together", "rot": (0.0, 0.0)},
    "STOP":    {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "flat_out", "motion": "stop_thrust", "rot": (0.0, 0.19)},
    "GO":      {"r_fingers": [1, 1, 0, 0, 0], "r_sp": "index_point", "motion": "point_flick_out", "rot": (0.06, 0.05)},
    "COME":    {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "open_palm", "motion": "beckon_in", "rot": (0.0, 0.20)},
    "SIT":     {"r_fingers": [0, 1, 1, 0, 0], "r_sp": "two_hook", "motion": "sit_down", "rot": (-0.04, 0.05)},
    "STAND":   {"r_fingers": [0, 1, 1, 0, 0], "r_sp": "two_down", "motion": "stand_up", "rot": (-0.05, 0.05)},
    "LISTEN":  {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "cup_ear", "motion": "ear_hold", "rot": (0.0, 0.21)},
    "LOOK":    {"r_fingers": [0, 1, 1, 0, 0], "r_sp": "v_eyes", "motion": "look_outward", "rot": (0.0, 0.22)},
    "WRITE":   {"r_fingers": [1, 1, 0, 0, 0], "r_sp": "pen_grip", "motion": "write_scribble", "rot": (0.09, 0.05)},
    "READ":    {"r_fingers": [0, 1, 1, 0, 0], "l_fingers": [1, 1, 1, 1, 1], "r_sp": "two_down", "l_sp": "palm_up", "motion": "scan_book", "rot": (-0.05, 0.06)},

    # ── OBJECTS ───────────────────────────────────────────────────────────────
    "WATER":    {"r_fingers": [0, 1, 1, 1, 0], "r_sp": "w_three", "motion": "chin_tap", "rot": (0.0, 0.23)},
    "FOOD":     {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "o_pinch", "motion": "lips_tap", "rot": (0.0, 0.24)},
    "BOOK":     {"r_fingers": [1, 1, 1, 1, 1], "l_fingers": [1, 1, 1, 1, 1], "r_sp": "flat_hand", "l_sp": "flat_hand", "motion": "open_book", "rot": (0.0, 0.25)},
    "PHONE":    {"r_fingers": [1, 0, 0, 0, 1], "r_sp": "y_phone", "motion": "ear_hold", "rot": (0.0, 0.26)},
    "HOUSE":    {"r_fingers": [1, 1, 1, 1, 1], "l_fingers": [1, 1, 1, 1, 1], "r_sp": "roof_angle", "l_sp": "roof_angle", "motion": "roof_apex", "rot": (0.0, 0.27)},
    "SCHOOL":   {"r_fingers": [1, 1, 1, 1, 1], "r_sp": "flat_hand", "motion": "clap_horizontal", "rot": (0.0, 0.28)},
    "CAR":      {"r_fingers": [0, 0, 0, 0, 0], "l_fingers": [0, 0, 0, 0, 0], "r_sp": "closed_fist", "l_sp": "closed_fist", "motion": "steer_wheel", "rot": (0.0, 0.29)},
    "MONEY":    {"r_fingers": [1, 1, 1, 0, 0], "l_fingers": [1, 1, 1, 0, 0], "r_sp": "money_rub", "l_sp": "money_rub", "motion": "rub_fingers", "rot": (0.0, 0.30)},
    "MEDICINE": {"r_fingers": [1, 0, 1, 0, 0], "r_sp": "mid_tap", "motion": "palm_swirl", "rot": (0.0, 0.31)},
    "TOILET":   {"r_fingers": [1, 0, 0, 0, 0], "r_sp": "t_thumb_in", "motion": "shake_x", "rot": (0.0, 0.32)},

    # ── QUESTIONS / CORE ──────────────────────────────────────────────────────
    "YES":   {"r_fingers": [0, 0, 0, 0, 0], "r_sp": "closed_fist", "motion": "nod_y", "rot": (0.0, 0.0)},
    "NO":    {"r_fingers": [0, 1, 1, 0, 0], "r_sp": "two_snap", "motion": "snap_close", "rot": (0.0, 0.0)},
    "WHAT":  {"r_fingers": [1, 1, 1, 1, 1], "l_fingers": [1, 1, 1, 1, 1], "r_sp": "palm_up", "l_sp": "palm_up", "motion": "shrug_side", "rot": (0.0, 0.33)},
    "WHERE": {"r_fingers": [0, 1, 0, 0, 0], "r_sp": "index_point", "motion": "wave_side", "rot": (0.01, 0.33)},
    "GOOD":  {"r_fingers": [1, 0, 0, 0, 0], "r_sp": "thumb_up", "motion": "forward_push", "rot": (0.0, 0.0)},
}


def apply_hand_spec(lm: np.ndarray, spec: dict, is_left: bool = False) -> np.ndarray:
    """Applies finger curling and specific landmark adjustments to a hand."""
    out = lm.copy()
    fingers_key = "l_fingers" if is_left and "l_fingers" in spec else "r_fingers"
    sp_key = "l_sp" if is_left and "l_sp" in spec else "r_sp"

    fingers = spec.get(fingers_key, [1, 1, 1, 1, 1])
    tip_idxs = [4, 8, 12, 16, 20]
    mcp_idxs = [2, 5, 9, 13, 17]

    for ext, tip, mcp in zip(fingers, tip_idxs, mcp_idxs):
        if not ext:
            out = curl_finger(out, tip, mcp, 0.85)

    sp = spec.get(sp_key, "")

    if sp == "fist_thumb_side":
        out[4] = out[2] + np.array([0.02, -0.04, 0.02], dtype=np.float32)
    elif sp == "four_up_thumb_in":
        out[4] = out[0] + np.array([0.01, -0.06, 0.02], dtype=np.float32)
    elif sp in ("claw_c", "claw_tense"):
        for t in tip_idxs:
            out[t, 1] += 0.06
            out[t, 2] -= 0.05
    elif sp == "d_shape":
        out[4] = out[12] * 0.95
        out[8, 1] = -0.32
    elif sp == "e_curl_tight":
        for t, m in zip(tip_idxs, mcp_idxs):
            out = curl_finger(out, t, m, 0.96)
        out[4] = out[0] + np.array([0.01, -0.04, 0.02], dtype=np.float32)
    elif sp == "f_ok_mid":
        out[4] = out[8] = (out[4] + out[8]) * 0.5
    elif sp == "g_point_side":
        out[8] = out[5] + np.array([0.15, -0.02, 0.0], dtype=np.float32)
        out[4] = out[2] + np.array([0.12, -0.01, 0.0], dtype=np.float32)
    elif sp == "h_two_side":
        out[8] = out[5] + np.array([0.15, -0.02, 0.0], dtype=np.float32)
        out[12] = out[9] + np.array([0.15, -0.02, 0.0], dtype=np.float32)
    elif sp == "pinky_up":
        out[20, 1] = -0.28
    elif sp == "l_shape":
        out[8, 1] = -0.32
        out[4] = out[0] + np.array([0.14, -0.01, 0.0], dtype=np.float32)
    elif sp == "o_pinch":
        center = np.mean(out[tip_idxs], axis=0)
        for t in tip_idxs:
            out[t] = out[t] * 0.4 + center * 0.6
    elif sp == "p_down":
        out[8, 1] = 0.12
    elif sp == "y_phone":
        out[4] = out[0] + np.array([0.15, -0.02, 0.0], dtype=np.float32)
        out[20] = out[0] + np.array([-0.12, -0.15, 0.0], dtype=np.float32)
    elif sp == "flat_pressed":
        out[:, 0] = out[:, 0] * 0.4
    elif sp == "palm_up":
        out[:, 2] -= 0.04
    elif sp == "roof_angle":
        sgn = -1.0 if is_left else 1.0
        out[:, 0] += sgn * 0.04
        out[:, 1] += 0.02

    return out


def compute_trajectory(motion: str, t: int, total_t: int = 45) -> Tuple[np.ndarray, np.ndarray]:
    """Generates (dr, dl) wrist displacement vectors for frame t."""
    phase = (t / float(total_t)) * 2.0 * math.pi
    dr = np.zeros(3, dtype=np.float32)
    dl = np.zeros(3, dtype=np.float32)

    if motion == "wave_temple":
        dr[0] = 0.04 * math.sin(phase * 2.5)
        dr[1] = 0.01 * math.cos(phase * 2.5)
    elif motion == "wave_side":
        dr[0] = 0.05 * math.sin(phase * 2.0)
    elif motion in ("chin_down_forward", "forward_push"):
        p = t / float(total_t)
        dr[1] = 0.06 * p
        dr[2] = -0.08 * p
    elif motion == "chest_circle":
        dr[0] = 0.03 * math.cos(phase * 2.0)
        dr[1] = 0.03 * math.sin(phase * 2.0)
    elif motion == "sweep_inward":
        p = t / float(total_t)
        dr[0] = -0.04 * p
        dr[1] = 0.03 * p
        dl[0] = 0.04 * p
        dl[1] = 0.03 * p
    elif motion == "morning_rise":
        p = t / float(total_t)
        dr[1] = -0.06 * p
        dl[1] = -0.06 * p
    elif motion == "rock_forward":
        amp = 0.03 * math.sin(phase * 1.5)
        dr[2] = amp
        dl[2] = amp
    elif motion == "meet_center":
        p = t / float(total_t)
        dr[0] = -0.06 * p
        dl[0] = 0.06 * p
    elif motion == "namaste_hold":
        dr[0] = 0.002 * math.sin(phase)
        dl[0] = -0.002 * math.sin(phase)
    elif motion == "happy_flutter":
        amp = 0.03 * math.sin(phase * 3.0)
        dr[1] = amp
        dl[1] = amp
    elif motion == "tremble_fast":
        dr[0] = 0.008 * math.sin(phase * 6.0)
        dr[1] = 0.008 * math.cos(phase * 5.0)
        dl[0] = -0.008 * math.sin(phase * 6.0)
        dl[1] = -0.008 * math.cos(phase * 5.0)
    elif motion == "alternate_flick":
        dr[1] = 0.04 * math.sin(phase * 2.5)
        dl[1] = 0.04 * math.sin(phase * 2.5 + math.pi)
    elif motion == "walk_step":
        dr[1] = 0.03 * math.sin(phase * 2.0)
        dl[1] = 0.03 * math.sin(phase * 2.0 + math.pi)
    elif motion == "run_pump":
        dr[1] = 0.06 * math.sin(phase * 3.5)
        dl[1] = 0.06 * math.sin(phase * 3.5 + math.pi)
    elif motion == "lift_together":
        p = t / float(total_t)
        dr[1] = -0.07 * p
        dl[1] = -0.07 * p
    elif motion == "open_book":
        p = t / float(total_t)
        dr[0] = 0.04 * p
        dl[0] = -0.04 * p
    elif motion == "roof_apex":
        p = t / float(total_t)
        dr[0] = -0.03 * p
        dl[0] = 0.03 * p
        dr[1] = -0.04 * p
        dl[1] = -0.04 * p
    elif motion == "steer_wheel":
        ang = 0.05 * math.sin(phase * 2.0)
        dr[1] = ang
        dl[1] = -ang
    elif motion == "shrug_side":
        amp = 0.04 * math.sin(phase * 1.8)
        dr[0] = amp
        dl[0] = -amp
    elif motion == "nod_y":
        dr[1] = 0.04 * math.sin(phase * 2.5)
    elif motion == "shake_x":
        dr[0] = 0.04 * math.sin(phase * 3.0)
    elif motion == "j_curve":
        p = t / float(total_t)
        dr[1] = 0.06 * p
        dr[0] = -0.03 * math.sin(p * math.pi)
    elif motion == "z_trace":
        p = t / float(total_t)
        if p < 0.33:
            dr[0] = 0.06 * (p / 0.33)
        elif p < 0.66:
            dr[0] = 0.06 - 0.06 * ((p - 0.33) / 0.33)
            dr[1] = 0.06 * ((p - 0.33) / 0.33)
        else:
            dr[0] = 0.06 * ((p - 0.66) / 0.34)
            dr[1] = 0.06
    else:
        # Subtle natural tremor for static
        dr[0] = 0.002 * math.sin(phase * 0.8)
        dr[1] = 0.002 * math.cos(phase * 0.7)
        dl[0] = 0.002 * math.sin(phase * 0.7)
        dl[1] = 0.002 * math.cos(phase * 0.8)

    return dr, dl


# ──────────────────────────────────────────────────────────────────────────────
# Virtual Signer Profiles (for Signer-Independent Splits)
# ──────────────────────────────────────────────────────────────────────────────
SIGNERS = {
    "signer_01": {"hand_scale": 1.00, "r_wrist": np.array([0.38, 0.60, 0.0]), "l_wrist": np.array([0.62, 0.60, 0.0]), "jitter": 0.002},
    "signer_02": {"hand_scale": 0.92, "r_wrist": np.array([0.36, 0.58, 0.0]), "l_wrist": np.array([0.64, 0.58, 0.0]), "jitter": 0.003},
    "signer_03": {"hand_scale": 1.08, "r_wrist": np.array([0.40, 0.62, 0.0]), "l_wrist": np.array([0.60, 0.62, 0.0]), "jitter": 0.0025},
    "signer_04": {"hand_scale": 0.95, "r_wrist": np.array([0.37, 0.59, 0.0]), "l_wrist": np.array([0.63, 0.59, 0.0]), "jitter": 0.0035},
    "signer_05": {"hand_scale": 1.05, "r_wrist": np.array([0.39, 0.61, 0.0]), "l_wrist": np.array([0.61, 0.61, 0.0]), "jitter": 0.0028},
}


def generate_clip(
    sign: Sign,
    spec: dict,
    signer_cfg: dict,
    rng: np.random.Generator,
    n_frames: int = 45,
    w: int = 640,
    h: int = 480,
) -> np.ndarray:
    """Generates one (n_frames,) clip of structured landmarks."""
    rows = np.zeros(n_frames, dtype=COL.CLIP_DTYPE)
    rows["w"] = w
    rows["h"] = h

    scale = signer_cfg["hand_scale"] * rng.uniform(0.94, 1.06)
    r_wrist_base = signer_cfg["r_wrist"] + rng.normal(0, 0.012, 3)
    l_wrist_base = signer_cfg["l_wrist"] + rng.normal(0, 0.012, 3)
    jitter_std = signer_cfg["jitter"]

    # 40% of 1-handed clips are performed by left-dominant signers
    is_left_dominant = (sign.hands == 1 and rng.random() < 0.40)

    r_template = apply_hand_spec(BASE_RIGHT_HAND, spec, is_left=False) * scale
    l_template = apply_hand_spec(get_base_left_hand(), spec, is_left=True) * scale

    motion_name = spec.get("motion", "static")
    has_pose = (rng.random() < 0.70)  # 30% pose dropout for robustness

    for t in range(n_frames):
        dr, dl = compute_trajectory(motion_name, t, n_frames)

        # Local rotation / jitter
        ang = rng.normal(0, 0.02)
        c, s = math.cos(ang), math.sin(ang)
        rot_mat = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=np.float32)

        if sign.hands == 2:
            # Both hands active
            r_wrist = r_wrist_base + dr + rng.normal(0, jitter_std, 3)
            r_lm = (rot_mat @ r_template.copy().T).T + r_wrist + rng.normal(0, jitter_std * 0.5, (21, 3))
            rows[t]["landmarks"][1] = r_lm
            rows[t]["present"][1] = True

            l_wrist = l_wrist_base + dl + rng.normal(0, jitter_std, 3)
            l_lm = (rot_mat @ l_template.copy().T).T + l_wrist + rng.normal(0, jitter_std * 0.5, (21, 3))
            rows[t]["landmarks"][0] = l_lm
            rows[t]["present"][0] = True
        elif is_left_dominant:
            # 1-handed sign performed with Left hand (slot 0)
            l_wrist = l_wrist_base + dl + rng.normal(0, jitter_std, 3)
            l_lm = (rot_mat @ l_template.copy().T).T + l_wrist + rng.normal(0, jitter_std * 0.5, (21, 3))
            rows[t]["landmarks"][0] = l_lm
            rows[t]["present"][0] = True
            rows[t]["present"][1] = False
        else:
            # 1-handed sign performed with Right hand (slot 1)
            r_wrist = r_wrist_base + dr + rng.normal(0, jitter_std, 3)
            r_lm = (rot_mat @ r_template.copy().T).T + r_wrist + rng.normal(0, jitter_std * 0.5, (21, 3))
            rows[t]["landmarks"][1] = r_lm
            rows[t]["present"][1] = True
            rows[t]["present"][0] = False

        if has_pose:
            pose = np.zeros((33, 3), dtype=np.float32)
            pose[0] = [0.50 + rng.normal(0, 0.01), 0.25 + rng.normal(0, 0.01), 0.0]  # nose
            pose[11] = [0.38 + rng.normal(0, 0.01), 0.40 + rng.normal(0, 0.01), 0.0] # left shoulder
            pose[12] = [0.62 + rng.normal(0, 0.01), 0.40 + rng.normal(0, 0.01), 0.0] # right shoulder
            rows[t]["pose"] = pose
            rows[t]["pose_present"] = True
        else:
            rows[t]["pose_present"] = False

    return rows


def generate_unknown_clip(
    signer_cfg: dict,
    rng: np.random.Generator,
    n_frames: int = 45,
    w: int = 640,
    h: int = 480,
) -> np.ndarray:
    """Generates an idle / no-sign clip (relaxed hands, lap rest, transitions)."""
    rows = np.zeros(n_frames, dtype=COL.CLIP_DTYPE)
    rows["w"] = w
    rows["h"] = h

    idle_type = rng.choice(["lap_rest", "one_hand_fidget", "relaxed_sway", "empty"])
    if idle_type == "empty":
        return rows  # zero hands visible

    # Loose, natural curled resting hands (NOT open-palm)
    r_relaxed = BASE_RIGHT_HAND.copy()
    l_relaxed = get_base_left_hand()
    for tip, mcp in [(4, 2), (8, 5), (12, 9), (16, 13), (20, 17)]:
        r_relaxed = curl_finger(r_relaxed, tip, mcp, 0.55)
        l_relaxed = curl_finger(l_relaxed, tip, mcp, 0.55)

    r_template = r_relaxed * signer_cfg["hand_scale"]
    l_template = l_relaxed * signer_cfg["hand_scale"]

    # Resting hands are low in the frame (near bottom lap)
    r_wrist_base = np.array([0.40, 0.85, 0.0]) + rng.normal(0, 0.02, 3)
    l_wrist_base = np.array([0.60, 0.85, 0.0]) + rng.normal(0, 0.02, 3)
    has_pose = (rng.random() < 0.5)

    for t in range(n_frames):
        p = (t / float(n_frames)) * 2 * math.pi
        drift = np.array([0.008 * math.sin(p), 0.008 * math.cos(p), 0.0])

        if idle_type in ("lap_rest", "relaxed_sway"):
            rows[t]["landmarks"][1] = r_template + r_wrist_base + drift
            rows[t]["present"][1] = True
            rows[t]["landmarks"][0] = l_template + l_wrist_base - drift
            rows[t]["present"][0] = True
        elif idle_type == "one_hand_fidget":
            rows[t]["landmarks"][1] = r_template + r_wrist_base + drift
            rows[t]["present"][1] = True

        if has_pose:
            pose = np.zeros((33, 3), dtype=np.float32)
            pose[0] = [0.50, 0.25, 0.0]
            pose[11] = [0.38, 0.40, 0.0]
            pose[12] = [0.62, 0.40, 0.0]
            rows[t]["pose"] = pose
            rows[t]["pose_present"] = True
        else:
            rows[t]["pose_present"] = False

    return rows


def generate_all(
    signs_csv_path: Path = C.SIGNERS_CSV,
    clips_per_signer: int = 5,
    idle_clips_per_signer: int = 8,
    seed: int = 42,
) -> None:
    print("=" * 64)
    print("  ISL 100-Sign Realistic Two-Hand Dataset Generator")
    print("=" * 64)

    rng = np.random.default_rng(seed)
    signs = load_signs(signs_csv_path)
    print(f"Loaded {len(signs)} signs from {signs_csv_path}")

    # Ensure output dirs exist
    C.RAW_DIR.mkdir(parents=True, exist_ok=True)

    # Initialize metadata.csv if absent
    if not C.METADATA_CSV.exists():
        with C.METADATA_CSV.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=COL.METADATA_FIELDS)
            writer.writeheader()

    total_clips = 0
    t0 = time.time()

    for signer_id, s_cfg in SIGNERS.items():
        print(f"\n[signer: {signer_id}] generating clips…")

        # 1. 100 signs
        for sign in signs:
            spec = GESTURE_SPECS.get(sign.gloss, {})
            for _ in range(clips_per_signer):
                clip = generate_clip(sign, spec, s_cfg, rng)
                COL.save_clip(
                    clip,
                    signer_id=signer_id,
                    sign_id=sign.id,
                    gloss=sign.gloss,
                    lighting="indoor_bright",
                    notes="synthetic_realistic",
                )
                total_clips += 1

        # 2. Idle / UNKNOWN clips
        for _ in range(idle_clips_per_signer):
            clip = generate_unknown_clip(s_cfg, rng)
            COL.save_clip(
                clip,
                signer_id=signer_id,
                sign_id="_unknown",
                gloss="UNKNOWN",
                lighting="indoor_bright",
                notes="idle_neutral",
            )
            total_clips += 1

        print(f"  [OK] {signer_id}: completed ({len(signs) * clips_per_signer + idle_clips_per_signer} clips)")

    elapsed = time.time() - t0
    print("\n" + "=" * 64)
    print(f"  [SUCCESS] Generated {total_clips:,} clips across {len(SIGNERS)} signers in {elapsed:.1f}s")
    print(f"  Target directory: {C.RAW_DIR}")
    print("=" * 64)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="ISL 100-Sign Realistic Dataset Generator")
    parser.add_argument("--clips-per-signer", type=int, default=10, help="Number of clips to generate per sign for each virtual signer (default: 10)")
    parser.add_argument("--idle-clips", type=int, default=12, help="Number of idle/resting clips per signer (default: 12)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    args = parser.parse_args()
    generate_all(clips_per_signer=args.clips_per_signer, idle_clips_per_signer=args.idle_clips, seed=args.seed)
