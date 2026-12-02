"""
ISL Gesture Model Training Script — 100 Signs Edition
======================================================
Generates synthetic but mathematically realistic hand landmark data
for each of the 100 ISL gestures, then trains a RandomForest classifier.

Run this ONCE before starting app.py:
    python train_model.py
"""

import sys
import io
import numpy as np

# Force UTF-8 output on Windows to avoid cp1252 UnicodeEncodeError
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import pickle
import os
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

# ──────────────────────────────────────────────────────────────────────────────
# 100 Gesture definitions
# Each gesture has:
#   fingers: [thumb, index, middle, ring, pinky]  1=extended, 0=curled
#   special: string tag for additional landmark tweaks
#   wrist_rot: (dx, dy) small wrist offset to help differentiate similar shapes
# ──────────────────────────────────────────────────────────────────────────────
GESTURES = {
    # ── ALPHABET (A-Z) ─────────────────────────────────────────────────────
    "A": {"fingers": [0, 0, 0, 0, 0], "special": "fist_thumb_side",   "wrist_rot": (0.00,  0.00)},
    "B": {"fingers": [0, 1, 1, 1, 1], "special": "four_up_thumb_in",  "wrist_rot": (0.00,  0.01)},
    "C": {"fingers": [1, 1, 1, 1, 1], "special": "claw_curve",        "wrist_rot": (0.02,  0.00)},
    "D": {"fingers": [0, 1, 0, 0, 0], "special": "d_shape",           "wrist_rot": (0.01,  0.01)},
    "E": {"fingers": [0, 0, 0, 0, 0], "special": "e_curl_tight",      "wrist_rot": (-0.01, 0.00)},
    "F": {"fingers": [1, 0, 1, 1, 1], "special": "f_ok_mid",          "wrist_rot": (0.00, -0.01)},
    "G": {"fingers": [1, 1, 0, 0, 0], "special": "g_point_side",      "wrist_rot": (0.03,  0.00)},
    "H": {"fingers": [0, 1, 1, 0, 0], "special": "h_two_side",        "wrist_rot": (0.02, -0.01)},
    "I": {"fingers": [0, 0, 0, 0, 1], "special": "pinky_up",          "wrist_rot": (0.00,  0.02)},
    "J": {"fingers": [0, 0, 0, 0, 1], "special": "j_pinky_hook",      "wrist_rot": (-0.01, 0.02)},
    "K": {"fingers": [1, 1, 1, 0, 0], "special": "k_three_up",        "wrist_rot": (0.01,  0.01)},
    "L": {"fingers": [1, 1, 0, 0, 0], "special": "l_shape",           "wrist_rot": (0.04,  0.00)},
    "M": {"fingers": [0, 0, 0, 0, 0], "special": "m_three_over",      "wrist_rot": (0.00, -0.02)},
    "N": {"fingers": [0, 0, 0, 0, 0], "special": "n_two_over",        "wrist_rot": (-0.02, 0.00)},
    "O": {"fingers": [1, 1, 1, 1, 1], "special": "o_pinch",           "wrist_rot": (0.00,  0.03)},
    "P": {"fingers": [1, 1, 0, 0, 0], "special": "p_point_down",      "wrist_rot": (0.00, -0.03)},
    "Q": {"fingers": [1, 1, 0, 0, 0], "special": "q_point_down2",     "wrist_rot": (-0.02,-0.03)},
    "R": {"fingers": [0, 1, 1, 0, 0], "special": "r_crossed",         "wrist_rot": (0.01,  0.02)},
    "S": {"fingers": [0, 0, 0, 0, 0], "special": "s_fist_thumb_front","wrist_rot": (0.02,  0.00)},
    "T": {"fingers": [0, 0, 0, 0, 0], "special": "t_thumb_between",   "wrist_rot": (0.03, -0.01)},
    "U": {"fingers": [0, 1, 1, 0, 0], "special": "u_two_up",          "wrist_rot": (-0.01,-0.01)},
    "V": {"fingers": [0, 1, 1, 0, 0], "special": "v_peace",           "wrist_rot": (0.00,  0.00)},
    "W": {"fingers": [0, 1, 1, 1, 0], "special": "w_three_up",        "wrist_rot": (0.00,  0.01)},
    "X": {"fingers": [0, 1, 0, 0, 0], "special": "x_hook",            "wrist_rot": (-0.01, 0.00)},
    "Y": {"fingers": [1, 0, 0, 0, 1], "special": "y_thumb_pinky",     "wrist_rot": (0.01, -0.01)},
    "Z": {"fingers": [0, 1, 0, 0, 0], "special": "z_draw",            "wrist_rot": (0.02,  0.02)},

    # ── NUMBERS ────────────────────────────────────────────────────────────
    "ONE":   {"fingers": [0, 1, 0, 0, 0], "special": "one_index",      "wrist_rot": (0.00,  0.04)},
    "TWO":   {"fingers": [0, 1, 1, 0, 0], "special": "two_up_spread",  "wrist_rot": (0.00,  0.05)},
    "THREE": {"fingers": [1, 1, 1, 0, 0], "special": "three_up",       "wrist_rot": (0.00,  0.06)},
    "FOUR":  {"fingers": [0, 1, 1, 1, 1], "special": "four_up",        "wrist_rot": (0.00,  0.07)},
    "FIVE":  {"fingers": [1, 1, 1, 1, 1], "special": "five_open",      "wrist_rot": (0.00,  0.08)},
    "SIX":   {"fingers": [1, 0, 0, 0, 1], "special": "six_thumb_pinky","wrist_rot": (0.01,  0.07)},
    "SEVEN": {"fingers": [1, 0, 0, 1, 0], "special": "seven_ring",     "wrist_rot": (0.01,  0.06)},
    "EIGHT": {"fingers": [1, 0, 1, 0, 0], "special": "eight_mid",      "wrist_rot": (0.01,  0.05)},
    "NINE":  {"fingers": [1, 1, 0, 0, 0], "special": "nine_idx_curl",  "wrist_rot": (0.01,  0.04)},
    "TEN":   {"fingers": [1, 0, 0, 0, 0], "special": "ten_thumb_shake","wrist_rot": (0.02,  0.04)},

    # ── GREETINGS ─────────────────────────────────────────────────────────
    "HELLO":        {"fingers": [1, 1, 1, 1, 1], "special": "open_wave",      "wrist_rot": (0.00, 0.00)},
    "GOODBYE":      {"fingers": [1, 1, 1, 1, 1], "special": "goodbye_wave",   "wrist_rot": (0.05, 0.00)},
    "THANK YOU":    {"fingers": [0, 1, 1, 1, 1], "special": "chin_sweep",     "wrist_rot": (0.00, 0.00)},
    "PLEASE":       {"fingers": [1, 0, 0, 0, 0], "special": "thumb_up",       "wrist_rot": (0.00, 0.00)},
    "SORRY":        {"fingers": [0, 0, 0, 0, 0], "special": "sorry_rub",      "wrist_rot": (0.01, 0.01)},
    "WELCOME":      {"fingers": [1, 1, 1, 1, 1], "special": "welcome_open",   "wrist_rot": (0.06, 0.01)},
    "GOOD MORNING": {"fingers": [1, 1, 1, 1, 1], "special": "good_morning",   "wrist_rot": (0.00,-0.05)},
    "GOOD NIGHT":   {"fingers": [0, 0, 0, 0, 0], "special": "good_night",     "wrist_rot": (0.00,-0.06)},
    "HOW ARE YOU":  {"fingers": [1, 1, 0, 0, 1], "special": "how_are_you",    "wrist_rot": (0.02, 0.02)},
    "NICE TO MEET": {"fingers": [0, 1, 1, 0, 0], "special": "nice_meet",      "wrist_rot": (0.03, 0.03)},
    "NAMASTE":      {"fingers": [0, 1, 1, 1, 1], "special": "namaste_bow",    "wrist_rot": (-0.02,0.01)},
    "FINE":         {"fingers": [1, 1, 0, 0, 0], "special": "fine_gesture",   "wrist_rot": (0.04, 0.04)},

    # ── EMOTIONS ──────────────────────────────────────────────────────────
    "HAPPY":     {"fingers": [1, 1, 1, 1, 1], "special": "happy_chest",   "wrist_rot": (0.00, 0.09)},
    "SAD":       {"fingers": [0, 0, 0, 0, 0], "special": "sad_down",      "wrist_rot": (0.00,-0.09)},
    "ANGRY":     {"fingers": [0, 0, 0, 0, 0], "special": "angry_fist",    "wrist_rot": (0.00, 0.10)},
    "AFRAID":    {"fingers": [1, 1, 1, 1, 1], "special": "afraid_open",   "wrist_rot": (-0.03,0.09)},
    "LOVE":      {"fingers": [0, 0, 0, 0, 0], "special": "love_heart",    "wrist_rot": (0.00, 0.11)},
    "I LOVE YOU":{"fingers": [1, 1, 0, 0, 1], "special": "ily",           "wrist_rot": (0.00, 0.00)},
    "TIRED":     {"fingers": [0, 0, 0, 0, 0], "special": "tired_droop",   "wrist_rot": (0.00,-0.10)},
    "EXCITED":   {"fingers": [1, 1, 1, 1, 1], "special": "excited_both",  "wrist_rot": (0.07, 0.09)},
    "CONFUSED":  {"fingers": [1, 0, 1, 0, 0], "special": "confused_tilt", "wrist_rot": (-0.02,0.05)},
    "BORED":     {"fingers": [0, 1, 0, 0, 0], "special": "bored_tap",     "wrist_rot": (0.00,-0.04)},
    "SURPRISED": {"fingers": [1, 1, 1, 1, 1], "special": "surprised_chin","wrist_rot": (0.08, 0.08)},
    "PAIN":      {"fingers": [0, 0, 0, 0, 0], "special": "pain_grip",     "wrist_rot": (-0.03,0.03)},

    # ── FAMILY ────────────────────────────────────────────────────────────
    "MOTHER":   {"fingers": [1, 1, 1, 1, 1], "special": "mother_chin",  "wrist_rot": (0.00, 0.12)},
    "FATHER":   {"fingers": [1, 1, 1, 1, 1], "special": "father_fore",  "wrist_rot": (0.00, 0.13)},
    "SISTER":   {"fingers": [1, 0, 0, 0, 0], "special": "sister_a",     "wrist_rot": (0.01, 0.12)},
    "BROTHER":  {"fingers": [1, 0, 0, 0, 0], "special": "brother_b",    "wrist_rot": (-0.01,0.12)},
    "FAMILY":   {"fingers": [1, 1, 1, 1, 1], "special": "family_circle","wrist_rot": (0.00, 0.14)},
    "FRIEND":   {"fingers": [0, 1, 1, 0, 0], "special": "friend_lock",  "wrist_rot": (0.04, 0.04)},
    "TEACHER":  {"fingers": [1, 1, 0, 0, 0], "special": "teacher_point","wrist_rot": (0.05, 0.05)},
    "DOCTOR":   {"fingers": [0, 1, 1, 1, 0], "special": "doctor_pulse", "wrist_rot": (0.06, 0.06)},
    "BABY":     {"fingers": [0, 0, 0, 0, 0], "special": "baby_rock",    "wrist_rot": (0.07, 0.07)},
    "GRANDMA":  {"fingers": [1, 1, 1, 1, 1], "special": "grandma_wave", "wrist_rot": (0.08, 0.08)},

    # ── ACTIONS ───────────────────────────────────────────────────────────
    "EAT":     {"fingers": [1, 1, 1, 1, 1], "special": "eat_mouth",    "wrist_rot": (0.00, 0.15)},
    "DRINK":   {"fingers": [1, 0, 0, 0, 0], "special": "drink_cup",    "wrist_rot": (0.00, 0.16)},
    "SLEEP":   {"fingers": [0, 0, 0, 0, 0], "special": "sleep_tilt",   "wrist_rot": (0.00, 0.17)},
    "WALK":    {"fingers": [0, 1, 1, 0, 0], "special": "walk_two",     "wrist_rot": (0.00, 0.18)},
    "RUN":     {"fingers": [0, 1, 1, 0, 0], "special": "run_fast",     "wrist_rot": (0.05, 0.18)},
    "HELP":    {"fingers": [0, 0, 0, 0, 0], "special": "fist_raised",  "wrist_rot": (0.00, 0.00)},
    "STOP":    {"fingers": [1, 1, 1, 1, 1], "special": "stop_flat",    "wrist_rot": (0.00, 0.19)},
    "GO":      {"fingers": [1, 1, 0, 0, 0], "special": "go_point",     "wrist_rot": (0.06, 0.05)},
    "COME":    {"fingers": [1, 1, 1, 1, 1], "special": "come_beckon",  "wrist_rot": (0.00, 0.20)},
    "SIT":     {"fingers": [0, 1, 1, 0, 0], "special": "sit_bend",     "wrist_rot": (-0.04,0.05)},
    "STAND":   {"fingers": [0, 1, 1, 0, 0], "special": "stand_two",    "wrist_rot": (-0.05,0.05)},
    "LISTEN":  {"fingers": [0, 0, 0, 0, 0], "special": "listen_ear",   "wrist_rot": (0.00, 0.21)},
    "LOOK":    {"fingers": [0, 1, 1, 0, 0], "special": "look_eyes",    "wrist_rot": (0.00, 0.22)},
    "WRITE":   {"fingers": [1, 1, 0, 0, 0], "special": "write_pen",    "wrist_rot": (0.09, 0.05)},
    "READ":    {"fingers": [0, 1, 1, 1, 1], "special": "read_book",    "wrist_rot": (-0.05,0.06)},

    # ── OBJECTS ───────────────────────────────────────────────────────────
    "WATER":    {"fingers": [0, 1, 1, 1, 0], "special": "water_w",       "wrist_rot": (0.00, 0.23)},
    "FOOD":     {"fingers": [1, 1, 1, 1, 1], "special": "food_pinch",    "wrist_rot": (0.00, 0.24)},
    "BOOK":     {"fingers": [0, 0, 0, 0, 0], "special": "book_open",     "wrist_rot": (0.00, 0.25)},
    "PHONE":    {"fingers": [1, 0, 0, 0, 1], "special": "phone_call",    "wrist_rot": (0.00, 0.26)},
    "HOUSE":    {"fingers": [1, 1, 1, 1, 1], "special": "house_roof",    "wrist_rot": (0.00, 0.27)},
    "SCHOOL":   {"fingers": [0, 1, 1, 1, 0], "special": "school_sign",   "wrist_rot": (0.00, 0.28)},
    "CAR":      {"fingers": [0, 0, 0, 0, 0], "special": "car_steer",     "wrist_rot": (0.00, 0.29)},
    "MONEY":    {"fingers": [1, 1, 1, 1, 0], "special": "money_rub",     "wrist_rot": (0.00, 0.30)},
    "MEDICINE": {"fingers": [1, 0, 1, 0, 0], "special": "medicine_tap",  "wrist_rot": (0.00, 0.31)},
    "TOILET":   {"fingers": [1, 0, 0, 0, 0], "special": "toilet_t",      "wrist_rot": (0.00, 0.32)},

    # ── QUESTIONS / CORE ──────────────────────────────────────────────────
    "YES":   {"fingers": [0, 0, 0, 0, 0], "special": "closed_fist",  "wrist_rot": (0.00, 0.00)},
    "NO":    {"fingers": [0, 1, 0, 0, 0], "special": "index_point",  "wrist_rot": (0.00, 0.00)},
    "WHAT":  {"fingers": [1, 1, 1, 1, 1], "special": "what_wiggle",  "wrist_rot": (0.00, 0.33)},
    "WHERE": {"fingers": [0, 1, 0, 0, 0], "special": "where_point",  "wrist_rot": (0.01, 0.33)},
    "GOOD":  {"fingers": [1, 0, 0, 0, 0], "special": "good_thumb",   "wrist_rot": (0.00, 0.00)},
}

# ── Landmark helpers ──────────────────────────────────────────────────────────
N_LANDMARKS = 21
N_FEATURES  = N_LANDMARKS * 3
FINGERTIPS  = [4, 8, 12, 16, 20]
FINGER_MCPS = [2, 5,  9, 13, 17]


def generate_base_landmarks():
    """Generate a neutral open-palm hand in 3-D space (wrist at origin)."""
    lm = np.zeros((N_LANDMARKS, 3))
    lm[0]  = [ 0.00,  0.00,  0.00]
    lm[1]  = [ 0.10, -0.05,  0.01]
    lm[2]  = [ 0.18, -0.10,  0.01]
    lm[3]  = [ 0.24, -0.14,  0.00]
    lm[4]  = [ 0.30, -0.18,  0.00]
    lm[5]  = [ 0.08, -0.25,  0.01]
    lm[6]  = [ 0.09, -0.40,  0.00]
    lm[7]  = [ 0.10, -0.52,  0.00]
    lm[8]  = [ 0.10, -0.62,  0.00]
    lm[9]  = [ 0.01, -0.27,  0.01]
    lm[10] = [ 0.01, -0.43,  0.00]
    lm[11] = [ 0.01, -0.55,  0.00]
    lm[12] = [ 0.01, -0.65,  0.00]
    lm[13] = [-0.07, -0.26,  0.01]
    lm[14] = [-0.08, -0.40,  0.00]
    lm[15] = [-0.09, -0.51,  0.00]
    lm[16] = [-0.09, -0.61,  0.00]
    lm[17] = [-0.14, -0.23,  0.01]
    lm[18] = [-0.16, -0.34,  0.00]
    lm[19] = [-0.17, -0.44,  0.00]
    lm[20] = [-0.17, -0.52,  0.00]
    return lm


def curl_finger(lm, tip_idx, mcp_idx, amount=0.85):
    """Move a fingertip toward the palm."""
    palm_center = lm[0] + np.array([0.0, -0.15, 0.05])
    mcp = lm[mcp_idx].copy()
    lm[tip_idx]     = mcp + (palm_center - mcp) * amount
    lm[tip_idx - 1] = mcp + (palm_center - mcp) * (amount * 0.5)
    lm[tip_idx - 2] = mcp + (palm_center - mcp) * (amount * 0.25)
    return lm


def apply_gesture(name, base):
    """Apply finger states + special tweaks for each gesture."""
    lm  = base.copy()
    cfg = GESTURES[name]
    tip_i = [4,  8, 12, 16, 20]
    mcp_i = [2,  5,  9, 13, 17]

    for ext, tip, mcp in zip(cfg["fingers"], tip_i, mcp_i):
        if not ext:
            lm = curl_finger(lm, tip, mcp, 0.85)

    dx, dy = cfg.get("wrist_rot", (0, 0))
    lm[0] += np.array([dx, dy, 0.0])

    sp = cfg.get("special", "")

    # ── Shared specials ──────────────────────────────────────────────────────
    if sp == "closed_fist":
        for tip, mcp in zip(tip_i, mcp_i): lm = curl_finger(lm, tip, mcp, 0.95)
    elif sp == "index_point":
        lm[8][1] = -0.62; lm[6][1] = -0.43
    elif sp == "thumb_up":
        lm[4] = [0.10, -0.45, 0.00]; lm[3] = [0.12, -0.35, 0.00]
    elif sp == "good_thumb":
        lm[1] = [-0.02, -0.10, 0.01]; lm[2] = [-0.08, -0.22, 0.00]
        lm[3] = [-0.14, -0.34, 0.00]; lm[4] = [-0.20, -0.46, 0.00]
    elif sp == "ily":
        lm[8][1] = -0.62; lm[20][1] = -0.52; lm[4] = [0.30, -0.18, 0.00]
    elif sp == "fist_raised":
        lm[4] = [0.08, -0.28, 0.02]
    elif sp == "chin_sweep":
        lm[8]  = [ 0.08, -0.55, -0.18]; lm[12] = [ 0.00, -0.58, -0.20]
        lm[16] = [-0.08, -0.54, -0.18]; lm[20] = [-0.15, -0.48, -0.15]
        lm[7]  = [ 0.08, -0.44, -0.10]; lm[11] = [ 0.00, -0.46, -0.12]
        lm[15] = [-0.07, -0.42, -0.10]; lm[19] = [-0.13, -0.38, -0.08]
    elif sp == "open_wave":
        lm *= 1.05

    # ── Alphabet specials ────────────────────────────────────────────────────
    elif sp == "fist_thumb_side":     lm[4] = [0.22, -0.14, 0.02]
    elif sp == "four_up_thumb_in":    lm[4] = [0.06, -0.15, 0.01]
    elif sp == "claw_curve":          lm[8][2] = -0.08; lm[12][2] = -0.07
    elif sp == "d_shape":             lm[4] = [0.15, -0.30, 0.01]
    elif sp == "e_curl_tight":
        for tip, mcp in zip(tip_i, mcp_i): lm = curl_finger(lm, tip, mcp, 0.98)
        lm[4] = [0.05, -0.10, 0.02]
    elif sp == "f_ok_mid":            lm[8] = [0.10, -0.30, 0.02]
    elif sp == "g_point_side":        lm[8] = [0.30, -0.30, 0.00]
    elif sp == "h_two_side":          lm[8] = [0.25, -0.35, 0.00]; lm[12] = [0.25, -0.32, 0.00]
    elif sp == "pinky_up":            lm[20] = [-0.17, -0.55, 0.00]
    elif sp == "j_pinky_hook":        lm[20] = [-0.22, -0.50, -0.05]
    elif sp == "k_three_up":          lm[4] = [0.22, -0.28, 0.00]
    elif sp == "l_shape":             lm[4] = [0.30, -0.05, 0.00]; lm[8] = [0.10, -0.60, 0.00]
    elif sp == "m_three_over":        lm[4] = [0.05, -0.05, 0.02]; lm[6][2] = 0.03
    elif sp == "n_two_over":          lm[4] = [0.07, -0.05, 0.02]; lm[10][2] = 0.03
    elif sp == "o_pinch":
        for i in [4, 8, 12, 16, 20]: lm[i] = lm[i] * 0.55
    elif sp == "p_point_down":        lm[8] = [0.10, 0.20, 0.00]
    elif sp == "q_point_down2":       lm[8] = [0.05, 0.22, 0.00]
    elif sp == "r_crossed":           lm[8][0] = 0.14
    elif sp == "s_fist_thumb_front":  lm[4] = [0.12, -0.22, -0.02]
    elif sp == "t_thumb_between":     lm[4] = [0.08, -0.18, 0.04]
    elif sp == "u_two_up":            pass
    elif sp == "v_peace":             lm[8][0] = 0.14; lm[12][0] = -0.02
    elif sp == "w_three_up":          lm[8][0] = 0.14; lm[12][0] = 0.02; lm[16][0] = -0.09
    elif sp == "x_hook":              lm[8][1] = -0.42; lm[8][2] = 0.05
    elif sp == "y_thumb_pinky":       lm[4] = [0.30, -0.15, 0.00]; lm[20] = [-0.17, -0.52, 0.00]
    elif sp == "z_draw":              lm[8] = [0.10, -0.60, 0.00]; lm[7][0] = 0.18

    # ── Number specials ──────────────────────────────────────────────────────
    elif sp == "one_index":           lm[8] = [0.10, -0.65, 0.00]
    elif sp == "two_up_spread":       lm[8][0] = 0.15; lm[12][0] = -0.05
    elif sp == "three_up":            lm[4] = [0.28, -0.10, 0.00]
    elif sp == "four_up":             pass
    elif sp == "five_open":           lm *= 1.08
    elif sp == "six_thumb_pinky":     lm[4][1] = -0.25; lm[20][1] = -0.55
    elif sp == "seven_ring":          lm[16][1] = -0.58; lm[4][1] = -0.20
    elif sp == "eight_mid":           lm[12][1] = -0.62; lm[4][1] = -0.18
    elif sp == "nine_idx_curl":       lm[8] = lm[5] + np.array([0.02, -0.10, 0.01])
    elif sp == "ten_thumb_shake":     lm[4] = [0.10, -0.42, 0.00]

    # ── Greeting specials ────────────────────────────────────────────────────
    elif sp == "goodbye_wave":        lm[:, 0] += 0.05
    elif sp == "sorry_rub":           lm[0] += np.array([0.01, 0.01, 0.03])
    elif sp == "welcome_open":        lm[:, 0] += 0.06
    elif sp == "good_morning":        lm[:, 1] -= 0.05
    elif sp == "good_night":          lm[:, 1] += 0.06
    elif sp == "how_are_you":         lm[4] = [0.30, -0.15, 0.00]; lm[20] = [-0.17, -0.52, 0.00]
    elif sp == "nice_meet":           lm[8][0] = 0.09; lm[12][0] = 0.01
    elif sp == "namaste_bow":         lm[:, 1] -= 0.02; lm[:, 2] += 0.04
    elif sp == "fine_gesture":        lm[4] = [0.28, -0.08, 0.00]

    # ── Emotion specials ─────────────────────────────────────────────────────
    elif sp == "happy_chest":         lm[:, 1] += 0.09
    elif sp == "sad_down":            lm[:, 1] += 0.09; lm[:, 0] -= 0.01
    elif sp == "angry_fist":
        for tip, mcp in zip(tip_i, mcp_i): lm = curl_finger(lm, tip, mcp, 0.97)
        lm[0] += np.array([0.0, 0.10, 0.0])
    elif sp == "afraid_open":         lm[:, 0] -= 0.03; lm[:, 1] += 0.09
    elif sp == "love_heart":          lm[0] += np.array([0.0, 0.11, 0.0])
    elif sp == "tired_droop":         lm[:, 1] += 0.10; lm[:, 0] += 0.01
    elif sp == "excited_both":        lm[:, 0] += 0.07; lm[:, 1] += 0.09
    elif sp == "confused_tilt":       lm[:, 0] -= 0.02; lm[4][1] = -0.25
    elif sp == "bored_tap":           lm[8] = [0.10, -0.55, -0.04]
    elif sp == "surprised_chin":      lm[:, 0] += 0.08; lm[:, 1] += 0.08
    elif sp == "pain_grip":           lm[0] += np.array([-0.03, 0.03, 0.0])

    # ── Family specials ──────────────────────────────────────────────────────
    elif sp == "mother_chin":         lm[:, 1] += 0.12
    elif sp == "father_fore":         lm[:, 1] += 0.13; lm[:, 0] += 0.01
    elif sp == "sister_a":
        lm[4] = [0.22, -0.14, 0.02]; lm[0] += np.array([0.01, 0.12, 0.0])
    elif sp == "brother_b":
        lm[4] = [0.06, -0.15, 0.01]; lm[0] += np.array([-0.01, 0.12, 0.0])
    elif sp == "family_circle":       lm[:, 1] += 0.14
    elif sp == "friend_lock":
        lm[8][0] = 0.09; lm[12][0] = 0.01; lm[0] += np.array([0.04, 0.04, 0.0])
    elif sp == "teacher_point":
        lm[4] = [0.28, -0.08, 0.00]; lm[0] += np.array([0.05, 0.05, 0.0])
    elif sp == "doctor_pulse":
        lm[16][1] = -0.58; lm[0] += np.array([0.06, 0.06, 0.0])
    elif sp == "baby_rock":           lm[0] += np.array([0.07, 0.07, 0.0])
    elif sp == "grandma_wave":        lm[:, 0] += 0.08; lm[:, 1] += 0.08

    # ── Action specials ──────────────────────────────────────────────────────
    elif sp == "eat_mouth":           lm[:, 1] += 0.15
    elif sp == "drink_cup":
        lm[4] = [0.10, -0.42, 0.00]; lm[0] += np.array([0.0, 0.16, 0.0])
    elif sp == "sleep_tilt":          lm[:, 0] += 0.04; lm[:, 1] += 0.17
    elif sp == "walk_two":
        lm[8][0] = 0.10; lm[12][0] = 0.02; lm[0] += np.array([0.0, 0.18, 0.0])
    elif sp == "run_fast":
        lm[8][0] = 0.12; lm[12][0] = 0.04; lm[0] += np.array([0.05, 0.18, 0.0])
    elif sp == "stop_flat":           lm *= 1.06; lm[0] += np.array([0.0, 0.19, 0.0])
    elif sp == "go_point":
        lm[8] = [0.25, -0.50, 0.00]; lm[0] += np.array([0.06, 0.05, 0.0])
    elif sp == "come_beckon":         lm[:, 0] -= 0.04; lm[0] += np.array([0.0, 0.20, 0.0])
    elif sp == "sit_bend":
        lm[8][1] = -0.35; lm[12][1] = -0.33; lm[0] += np.array([-0.04, 0.05, 0.0])
    elif sp == "stand_two":
        lm[8][1] = -0.62; lm[12][1] = -0.60; lm[0] += np.array([-0.05, 0.05, 0.0])
    elif sp == "listen_ear":          lm[0] += np.array([0.0, 0.21, 0.0])
    elif sp == "look_eyes":
        lm[8][2] = -0.06; lm[12][2] = -0.06; lm[0] += np.array([0.0, 0.22, 0.0])
    elif sp == "write_pen":
        lm[4] = [0.20, -0.22, 0.00]; lm[0] += np.array([0.09, 0.05, 0.0])
    elif sp == "read_book":           lm[0] += np.array([-0.05, 0.06, 0.0])

    # ── Object specials ──────────────────────────────────────────────────────
    elif sp == "water_w":             lm[8][0] = 0.14; lm[12][0] = 0.01; lm[16][0] = -0.09
    elif sp == "food_pinch":
        lm[4][1] = -0.35; lm[8][1] = -0.35; lm[0] += np.array([0.0, 0.24, 0.0])
    elif sp == "book_open":           lm[0] += np.array([0.0, 0.25, 0.0])
    elif sp == "phone_call":
        lm[4] = [0.30, -0.15, 0.00]; lm[20] = [-0.17, -0.52, 0.00]
        lm[0] += np.array([0.0, 0.26, 0.0])
    elif sp == "house_roof":          lm[:, 1] += 0.27
    elif sp == "school_sign":
        lm[8][0] = 0.12; lm[12][0] = 0.02; lm[0] += np.array([0.0, 0.28, 0.0])
    elif sp == "car_steer":           lm[0] += np.array([0.0, 0.29, 0.0])
    elif sp == "money_rub":
        lm[8][1] = -0.40; lm[12][1] = -0.38; lm[0] += np.array([0.0, 0.30, 0.0])
    elif sp == "medicine_tap":
        lm[4][1] = -0.25; lm[12][1] = -0.55; lm[0] += np.array([0.0, 0.31, 0.0])
    elif sp == "toilet_t":
        lm[4] = [0.10, -0.42, 0.00]; lm[0] += np.array([0.0, 0.32, 0.0])

    # ── Question/core specials ────────────────────────────────────────────────
    elif sp == "what_wiggle":         lm[:, 0] += 0.02; lm[0] += np.array([0.0, 0.33, 0.0])
    elif sp == "where_point":
        lm[8] = [0.10, -0.63, 0.00]; lm[0] += np.array([0.01, 0.33, 0.0])

    return lm


def normalize_landmarks(lm_array):
    """Normalize: translate to wrist origin, scale by wrist→mid-MCP distance."""
    wrist   = lm_array[0].copy()
    shifted = lm_array - wrist
    scale   = np.linalg.norm(shifted[9])
    if scale < 1e-6:
        scale = 1.0
    return (shifted / scale).flatten()


def generate_samples(name, n_samples=300, noise_std=0.025, n_clean=50):
    """Generate n_samples landmark feature vectors for one gesture."""
    base     = generate_base_landmarks()
    template = apply_gesture(name, base)
    samples  = []

    for _ in range(n_clean):
        samples.append(normalize_landmarks(template))

    for _ in range(n_samples):
        lm = apply_gesture(name, generate_base_landmarks())
        lm += np.random.normal(0, noise_std, lm.shape)
        angle = np.random.uniform(-0.18, 0.18)
        c, s = np.cos(angle), np.sin(angle)
        rot = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        lm = (rot @ lm.T).T
        lm *= np.random.uniform(0.78, 1.22)
        samples.append(normalize_landmarks(lm))

    return np.array(samples)


def train():
    print("=" * 60)
    print("  ISL Gesture Model Training — 100 Signs Edition")
    print("=" * 60)

    X_all, y_all = [], []
    gesture_names = list(GESTURES.keys())

    print(f"\nGenerating synthetic landmark data for {len(gesture_names)} gestures...")
    for name in gesture_names:
        samples = generate_samples(name)
        X_all.extend(samples)
        y_all.extend([name] * len(samples))
        print(f"  [OK] {name:20s} -- {len(samples)} samples")

    X = np.array(X_all)
    y = np.array(y_all)

    print(f"\nTotal samples : {len(X)}")
    print(f"Feature vector: {X.shape[1]} dims")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print("\nTraining RandomForestClassifier (200 trees, 100-class)...")
    clf = RandomForestClassifier(
        n_estimators=200,
        max_depth=30,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"\nTest Accuracy: {acc * 100:.1f}%")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, zero_division=0))

    model_dir  = os.path.join(os.path.dirname(__file__), "model")
    os.makedirs(model_dir, exist_ok=True)
    model_path = os.path.join(model_dir, "isl_model.pkl")

    model_data = {
        "classifier":    clf,
        "gesture_names": gesture_names,
        "n_features":    N_FEATURES,
    }
    with open(model_path, "wb") as f:
        pickle.dump(model_data, f)

    print(f"\n[SAVED] Model saved to: {model_path}")
    print("=" * 60)
    print("  Run 'python app.py' to start the server.")
    print("=" * 60)


if __name__ == "__main__":
    np.random.seed(42)
    train()
