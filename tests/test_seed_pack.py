import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from engine import seed_pack_loader as spl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEADERS = os.path.join(ROOT, "configs", "seed_pack", "headers.csv")
DETAILS = os.path.join(ROOT, "configs", "seed_pack", "details.csv")
REGISTRY = os.path.join(ROOT, "configs", "synth_registry.json")

EXPECTED_IDS = {"pt94", "bb150", "bel92", "ac89", "goa98", "jng94", "gab97"}


# ---------------------------------------------------------------- test 1
def test_load_seed_pack_loads_all_presets():
    merged = spl.load_seed_pack(HEADERS, DETAILS, REGISTRY)
    presets = merged["seed_presets"]
    assert set(presets) == EXPECTED_IDS
    for pid, preset in presets.items():
        assert preset["layers"], f"preset {pid} has no layer rows"
    assert merged["dropdown_scales"] == sorted({p["scale"] for p in presets.values()})
    assert merged["dropdown_grids"] == sorted({p["grid"] for p in presets.values()})


# ---------------------------------------------------------------- test 2
def test_duplicate_preset_id_raises(tmp_path):
    src = open(HEADERS, encoding="utf-8").read()
    dup = src + "pt94,138,0.50,128,222.6,Dorian,four_on_floor\n"
    p = tmp_path / "headers.csv"
    p.write_text(dup, encoding="utf-8")
    with pytest.raises(ValueError):
        spl.load_seed_pack(p, DETAILS, REGISTRY)


# ---------------------------------------------------------------- test 3
def test_orphan_detail_id_raises(tmp_path):
    src = open(DETAILS, encoding="utf-8").read()
    orphan = src + "ghost99,4,perc,ch_drums,DrumPadRack,10,1kHz-16kHz,42:88,REF_PHN92\n"
    p = tmp_path / "details.csv"
    p.write_text(orphan, encoding="utf-8")
    with pytest.raises(ValueError):
        spl.load_seed_pack(HEADERS, p, REGISTRY)


# ---------------------------------------------------------------- test 4
def test_runtime_formula_and_bounds():
    merged = spl.load_seed_pack(HEADERS, DETAILS, REGISTRY)
    for pid, preset in merged["seed_presets"].items():
        expected = (preset["bars"] * 4 * 60) / preset["bpm"]
        assert abs(expected - preset["sec"]) <= 0.1
        assert preset["sec"] < 240.0
    for pid, preset in merged["seed_presets"].items():
        for layer in preset["layers"]:
            ch = layer["chapter"]
            if ch == 4:
                assert layer["channel"] == "ch_drums"
                assert layer["midi_ch"] == 10
                for key, val in layer["params"].items():
                    assert 35 <= int(key) <= 51
                    assert 0 <= val <= 127
            elif ch in (5, 6):
                assert 1 <= layer["midi_ch"] <= 7
                for val in layer["params"].values():
                    assert 0 <= val <= 127
            elif ch == 7:
                assert layer["midi_ch"] == 0
                for val in layer["params"].values():
                    assert 0 <= val <= 127
            elif ch == 8:
                assert layer["midi_ch"] == 0
                assert isinstance(layer["params"]["year"], int)
                assert isinstance(layer["params"]["artist"], str)
                assert isinstance(layer["params"]["title"], str)


# ---------------------------------------------------------------- test 5
def test_compile_seed_pack_is_non_destructive(tmp_path):
    reg_path = os.path.join(ROOT, "configs", "synth_registry.json")
    before = open(reg_path, "rb").read()
    out = tmp_path / "seed_pack_compiled.json"
    spl.compile_seed_pack(out)
    after = open(reg_path, "rb").read()
    assert before == after
    data = json.loads(out.read_text(encoding="utf-8"))
    assert set(data["seed_presets"]) == EXPECTED_IDS


# ---------------------------------------------------------------- test 6
def test_parse_kv():
    assert spl.parse_kv("74:82;71:68;119:127;26:58") == {"74": 82, "71": 68, "119": 127, "26": 58}
    assert spl.parse_kv("year:1992;artist:Phenomania;title:Acid_Tracks") == {
        "year": 1992, "artist": "Phenomania", "title": "Acid_Tracks"}
    assert spl.parse_kv("") == {}
