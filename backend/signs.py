"""
signs.csv loader — the sign list drives everything (training, UI, collection).

CSV columns (extra columns are tolerated):
    id,gloss,type(static|dynamic),hands(1|2),category,mirror_ok,notes

`signs.csv` is loaded by the collection tool, the reference panel and train.py;
adding a sign must never require a code change.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

VALID_TYPES = ("static", "dynamic")
VALID_HANDS = ("1", "2")


@dataclass(frozen=True)
class Sign:
    id: str
    gloss: str
    type: str          # static | dynamic
    hands: int         # 1 | 2
    category: str
    mirror_ok: bool    # safe for hand-swap + mirror augmentation?
    notes: str

    @property
    def sign_id(self) -> str:
        """Filesystem-safe directory name for this sign."""
        return self.id


class SignListError(ValueError):
    pass


def load_signs(path: Path) -> List[Sign]:
    path = Path(path)
    if not path.exists():
        raise SignListError(
            f"sign list not found: {path}. Provide signs.csv "
            "(columns: id,gloss,type,hands,category,mirror_ok,notes)."
        )
    signs: List[Sign] = []
    seen_ids, seen_glosses = set(), set()
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        required = {"id", "gloss", "type", "hands"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise SignListError(
                f"{path}: missing required columns {sorted(required)}; "
                f"got {reader.fieldnames}"
            )
        for row_no, row in enumerate(reader, start=2):
            sid = (row.get("id") or "").strip()
            gloss = (row.get("gloss") or "").strip()
            stype = (row.get("type") or "").strip().lower()
            hands = (row.get("hands") or "").strip()
            if not sid or not gloss:
                raise SignListError(f"{path}:{row_no}: empty id/gloss")
            if sid in seen_ids:
                raise SignListError(f"{path}:{row_no}: duplicate id {sid!r}")
            if gloss in seen_glosses:
                raise SignListError(f"{path}:{row_no}: duplicate gloss {gloss!r}")
            if stype not in VALID_TYPES:
                raise SignListError(
                    f"{path}:{row_no}: type must be one of {VALID_TYPES}, got {stype!r}"
                )
            if hands not in VALID_HANDS:
                raise SignListError(
                    f"{path}:{row_no}: hands must be 1 or 2, got {hands!r}"
                )
            seen_ids.add(sid)
            seen_glosses.add(gloss)
            signs.append(
                Sign(
                    id=sid,
                    gloss=gloss,
                    type=stype,
                    hands=int(hands),
                    category=(row.get("category") or "other").strip().lower(),
                    mirror_ok=(row.get("mirror_ok") or "no").strip().lower()
                    in ("yes", "y", "true", "1"),
                    notes=(row.get("notes") or "").strip(),
                )
            )
    if not signs:
        raise SignListError(f"{path}: no signs listed")
    return signs


def signs_by_id(signs: List[Sign]) -> Dict[str, Sign]:
    return {s.id: s for s in signs}


def load_gloss_text(path: Path, signs: List[Sign]) -> Dict[str, Dict[str, str]]:
    """glosses_to_text.json: gloss -> {"en": ..., "ta": ..., "hi": ...}.

    Falls back to the gloss itself when the file or an entry is missing, so
    TTS always has something to say.
    """
    mapping: Dict[str, Dict[str, str]] = {}
    path = Path(path)
    if path.exists():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            raw = {}
        if isinstance(raw, dict):
            for gloss, val in raw.items():
                if isinstance(val, str):
                    mapping[gloss] = {"en": val, "ta": "", "hi": ""}
                elif isinstance(val, dict):
                    mapping[gloss] = {
                        "en": str(val.get("en") or ""),
                        "ta": str(val.get("ta") or ""),
                        "hi": str(val.get("hi") or ""),
                    }
    for s in signs:
        mapping.setdefault(s.gloss, {"en": s.gloss.lower(), "ta": "", "hi": ""})
        entry = mapping[s.gloss]
        if not entry.get("en"):
            entry["en"] = s.gloss.lower()
    return mapping
