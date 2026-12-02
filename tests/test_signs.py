"""
Tests for the signs.csv loader and gloss text mapping (data contract).
"""

import config as C
from backend.signs import SignListError, load_gloss_text, load_signs, signs_by_id


def test_loads_100_signs_with_unique_ids():
    signs = load_signs(C.SIGNERS_CSV)
    assert len(signs) == 100
    ids = [s.id for s in signs]
    glosses = [s.gloss for s in signs]
    assert len(set(ids)) == 100
    assert len(set(glosses)) == 100


def test_valid_enums_and_mirror_flag_type():
    for s in load_signs(C.SIGNERS_CSV):
        assert s.type in ("static", "dynamic")
        assert s.hands in (1, 2)
        assert isinstance(s.mirror_ok, bool)
        assert s.category


def test_signs_by_id_indexes_by_id():
    signs = load_signs(C.SIGNERS_CSV)
    by = signs_by_id(signs)
    assert len(by) == 100
    assert by[signs[0].id] is signs[0]


def test_gloss_text_covers_every_sign():
    signs = load_signs(C.SIGNERS_CSV)
    mapping = load_gloss_text(C.GLOSS_TEXT_JSON, signs)
    for s in signs:
        assert s.gloss in mapping
        assert mapping[s.gloss].get("en"), f"missing en text for {s.gloss}"


def test_gloss_text_falls_back_to_gloss(tmp_path):
    signs = load_signs(C.SIGNERS_CSV)
    missing = tmp_path / "nope.json"
    mapping = load_gloss_text(missing, signs[:3])
    assert set(mapping) == {s.gloss for s in signs[:3]}
    assert mapping[signs[0].gloss]["en"] == signs[0].gloss.lower()


def test_bad_csv_raises(tmp_path):
    p = tmp_path / "signs.csv"
    p.write_text("id,gloss\n,a\n", encoding="utf-8")
    try:
        load_signs(p)
    except SignListError:
        pass
    else:
        # missing required columns path
        raise AssertionError("expected SignListError")


def test_duplicate_id_raises(tmp_path):
    p = tmp_path / "signs.csv"
    p.write_text(
        "id,gloss,type,hands\nX,x,static,1\nX,y,static,1\n", encoding="utf-8"
    )
    try:
        load_signs(p)
    except SignListError:
        pass
    else:
        raise AssertionError("expected SignListError for duplicate id")
