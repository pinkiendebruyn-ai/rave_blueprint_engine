import json
import os
import socket
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import arranger, automation, midi_compiler, snapshots, motif_vault, live_midi_player
from engine.generators import orc_trigger_prob, apply_step_fx
from engine.arranger import (auto_by_length, fit_bars_to_target, parse_mmss,
                              build_arrangement, build_blueprint, build_dj_cue_sheet,
                              playhead_advance, rhythm_grid_filter, mmss,
                              bar_timestamp)

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "tmp_out")
os.makedirs(TMP, exist_ok=True)


# ---------------------------------------------------------------- test 1
def test_auto_by_length_selects_acts():
    assert auto_by_length(64) == "1-Act"
    assert auto_by_length(160) == "2-Act"
    assert auto_by_length(512) == "3-Act"
    assert auto_by_length(104) == "2-Act"
    assert auto_by_length(256) == "3-Act"


def test_fit_duration_and_actual_duration():
    assert fit_bars_to_target(720, 170) == 512  # 12:00 @ 170 BPM -> 512 bars
    total_sec = 512 * 4 * 60.0 / 170
    assert mmss(total_sec) == "12:03"
    assert parse_mmss("12:00") == 720
    arr = build_arrangement(512, bpm=170)
    assert arr["act"] == "3-Act"
    cues = build_dj_cue_sheet(arr, bpm=170)
    assert cues[0]["timestamp"] == "00:00"
    for c in cues:
        assert c["timestamp"] == mmss(bar_timestamp(c["bar"], 170))
    assert cues[0]["camelot_key"]  # Camelot key present


# ---------------------------------------------------------------- test 2
def test_blueprint_export_v2_contract():
    bp = build_blueprint(64, bpm=170)
    assert set(bp.keys()) == {"meta", "channels", "pattern_bank", "timeline"}
    assert bp["meta"]["bpm"] == 170
    assert bp["meta"]["total_bars"] == 64
    assert isinstance(bp["meta"]["root_key"], str)
    assert isinstance(bp["meta"]["default_scale"], str)
    for ch in bp["channels"]:
        assert set(ch.keys()) == {"id", "plugin", "midi_channel", "init_patch", "fx_chain"}
    assert len(bp["pattern_bank"]) > 0
    for pid, pat in bp["pattern_bank"].items():
        assert pat["length_steps"] == 16
        for s in pat["steps"]:
            assert set(s.keys()) == {"step", "pitch", "dur_steps", "vel",
                                      "slide", "sub_divisions", "active"}
    for t in bp["timeline"]:
        assert set(t.keys()) == {"bar", "section", "key_shift", "channels", "automation"}
        assert isinstance(t["channels"], dict)
        assert t["automation"] == []
    # multi-bar patterns sliced into 16-step entries
    for pid, pat in bp["pattern_bank"].items():
        assert len(pat["steps"]) == 16


# ---------------------------------------------------------------- test 3
def test_automation_layers():
    arr = build_arrangement(64, bpm=170)
    eng = automation.AutomationEngine(total_bars=64)
    eng.set_arrangement_sections(arr["sections"])
    eng.add_section_curve("drop", "CosmicHall.mix", 30, 100)
    vals = eng.evaluate("CosmicHall.mix", 64)
    assert all(v == 30 for v in vals[:32])  # before drop
    assert all(30 <= v <= 100 for v in vals[32:48])  # ramp inside drop
    assert all(v == 30 for v in vals[48:])

    eng2 = automation.AutomationEngine(total_bars=64)
    eng2.add_sidechain("CosmicHall.mix", 100, 0)
    v2 = eng2.evaluate("CosmicHall.mix", 64)
    assert all(0 <= x <= 100 for x in v2)
    assert v2[32] < v2[0]

    eng3 = automation.AutomationEngine(total_bars=64)
    eng3.add_lfo("cutoff")
    v3 = eng3.evaluate("cutoff", 64)
    assert all(0 <= x <= 127 for x in v3)

    engm = automation.AutomationEngine(total_bars=64)
    engm.apply_macro("WASH_OUT")
    assert engm.evaluate("CosmicHall.mix", 64) == [85] * 64
    assert engm.evaluate("CosmicHall.freeze", 64) == [1] * 64
    assert engm.evaluate("StereoImager.high_width", 64) == [2] * 64

    engm2 = automation.AutomationEngine(total_bars=64)
    engm2.apply_macro("ACID_SCREAM")
    assert engm2.evaluate("res", 64) == [1] * 64
    assert engm2.evaluate("AcidShaper.res_peak", 64) == [2] * 64
    assert engm2.evaluate("AcidShaper.drive", 64) == [5] * 64

    engc = automation.AutomationEngine(total_bars=64)
    vc = engc.evaluate("cutoff", 64)
    assert all(0 <= x <= 127 for x in vc)


# ---------------------------------------------------------------- test 4
def test_snapshots_vault_trigger_prob_stepfx_playhead_rhythm():
    bp = build_blueprint(64)
    store = snapshots.SnapshotStore()
    store.save_a(bp)
    assert store.load_a() == bp
    store.save_b(bp)
    assert store.load_b() == bp

    vault = motif_vault.MotifVault()
    hook = {"id": "h1", "notes": [60, 64, 67]}
    vault.save_hook("h1", hook)
    assert vault.import_mashup("h1") == hook

    assert orc_trigger_prob(0.8, 0.5) == 0.4
    s = {"step": 0, "pitch": 60, "dur_steps": 4, "vel": 90}
    assert apply_step_fx(dict(s), "GLIDE_UP_12")["pitch"] == 72
    assert apply_step_fx(dict(s), "TAPE_BRAKE")["dur_steps"] == 2
    assert apply_step_fx(dict(s), "STUTTER_4X")["stutter"] is True
    assert apply_step_fx(dict(s), "REVERSE_SLICE")["reverse"] is True
    assert apply_step_fx(dict(s), "NONE")["pitch"] == 60
    assert playhead_advance(5, "NEXT") == 6
    assert playhead_advance(5, "LOOP_4_BARS") == 8
    assert rhythm_grid_filter(1, "STRICT_4X4") is True
    assert rhythm_grid_filter(0, "STRICT_4X4") is False
    assert rhythm_grid_filter(1, "ALL_HITS") is False


# ---------------------------------------------------------------- test 5
def test_udp_live_player_and_midi_compile():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 9900))
    sock.settimeout(2.0)
    p = live_midi_player.LiveMidiPlayer(port=9900)
    p.send_cc(0, 7, 64)
    data, _ = sock.recvfrom(1024)
    assert len(data) == 3 and data[0] & 0xF0 == 0xB0
    p.send_clock_tick()
    data, _ = sock.recvfrom(1024)
    assert data == b"\xf8"
    p.send_note_on(0, 36)
    data, _ = sock.recvfrom(1024)
    assert len(data) == 3

    calls = []
    p2 = live_midi_player.LiveMidiPlayer()
    p2.register_bar_callback(lambda bar, section: calls.append((bar, section)))
    p2.play_bar(1, "intro")
    p2.play_bar(1, "intro")
    p2.play_bar(2, "drop")
    assert calls == [(1, "intro"), (2, "drop")]

    bp = build_blueprint(64, bpm=170)
    path1 = os.path.join(TMP, "out_gm.mid")
    path2 = os.path.join(TMP, "out_split.mid")
    midi_compiler.write_midi(path1, bp, drum_layout="GM_CHANNEL_10")
    midi_compiler.write_midi(path2, bp, drum_layout="SPLIT_TRACKS_C5")
    hdr1, _ = midi_compiler.read_midi(path1)
    hdr2, _ = midi_compiler.read_midi(path2)
    assert hdr1["division"] == 480 and hdr1["ntrks"] >= 1
    assert hdr2["division"] == 480 and hdr2["ntrks"] >= 1


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__]))


# ---------------------------------------------------------------- test 6
def test_era_preset_progression_selection():
    from calc_ui.rave_calc_macro import on_button_click
    from engine.arranger import load_presets, resolve_progressions
    presets = load_presets()
    for era in presets:
        res = on_button_click(era, {"total_bars": 64, "seed": 0})
        assert res["era"] == era
        assert res["bpm"] == presets[era]["bpm"]
        assert res["progression"] in presets[era]["preferred_progression_pool"]
        assert res["init_patches"] == presets[era]["init_patches"]
    # seed variation selects varying progressions from the pool
    era = "preset_proto_trance"
    pool = presets[era]["preferred_progression_pool"]
    picks = {resolve_progressions(era, s)[0] for s in range(4)}
    assert picks <= set(pool)
    assert len(picks) > 1
    opening, secondary = resolve_progressions(era, 0, "WUNDT_SWEET_SPOT")
    assert opening in pool and secondary in pool


def test_preset_init_patches_applied_to_blueprint():
    from engine.arranger import build_blueprint
    bp = build_blueprint(64, era="uk_hardcore")
    ch = [c for c in bp["channels"] if c["id"] == "ch_sub"][0]
    assert ch["init_patch"]["cutoff"] == 180.0
    assert ch["init_patch"]["sustain"] == 0.90


def test_era_preset_definitions_valid():
    import json
    lib = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                       "..", "configs", "modal_rave_library.json")))
    registry = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                            "..", "configs", "synth_registry.json")))
    channel_ids = set(registry["channel_routing"].keys())
    effect_names = set(registry["effects"].keys())
    progressions = set(str(x) for x in lib["progressions"])
    required = {"label", "genre", "bpm", "default_scale", "preferred_progression_pool",
                "harmonic_complexity", "swing", "target_syncopation", "bass_follow_mode",
                "acid_density", "rhythm_grid_filter", "tricks", "init_patches"}
    assert set(lib["era_presets"].keys()) == {
        "preset_proto_trance", "preset_uk_hardcore", "preset_dark_jungle",
        "preset_dutch_gabber", "preset_belgian_hoover", "preset_detroit_acid",
        "preset_goa_carnival"}
    for era, preset in lib["era_presets"].items():
        assert required <= set(preset.keys()), era
        assert 3 <= len(preset["preferred_progression_pool"]) <= 4
        for pid in preset["preferred_progression_pool"]:
            assert pid in progressions, (era, pid)
        for key in preset["init_patches"]:
            assert key in channel_ids or key in effect_names, (era, key)
