"""Unified LibreOffice Calc UNO button dispatcher for the Rave Arrangement
Console. Buttons are routed via Tag/Name to this module's on_button_click.
Pure Python + stdlib so it also runs headless for testing."""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from engine.arranger import build_blueprint, build_arrangement, auto_by_length, fit_bars_to_target, parse_mmss
from engine.automation import AutomationEngine, MACROS
from engine.midi_compiler import write_midi

BUTTONS = [
    "btn_refresh_ports", "btn_live_play", "btn_live_stop", "btn_live_panic",
    "macro_chaos", "macro_wash_out", "macro_acid_scream", "macro_break_freeze",
    "macro_reset", "btn_fit_duration", "btn_generate_all", "btn_random_roll",
    "btn_roll_drums", "btn_roll_melody", "btn_rotate_groove", "btn_mutate",
    "btn_compile_all", "btn_save_a", "btn_save_b", "btn_save_c", "btn_save_d",
    "btn_load_a", "btn_load_b", "btn_load_c", "btn_load_d",
    "preset_proto_trance", "preset_uk_hardcore", "preset_dark_jungle",
    "preset_dutch_gabber", "preset_belgian_hoover", "preset_detroit_acid",
    "preset_goa_carnival",
]

OUTPUT_DIR = os.path.join(_ROOT, "output")


def _out_path(name):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    return os.path.join(OUTPUT_DIR, name)


def on_button_click(tag, payload=None):
    tag = (tag or "").strip()
    payload = payload or {}
    if tag == "btn_generate_all":
        bp = build_blueprint(int(payload.get("total_bars", 64)),
                             bpm=int(payload.get("bpm", 170)))
        json_path = _out_path("song_blueprint.json")
        import json
        with open(json_path, "w") as f:
            json.dump(bp, f, indent=2)
        return json_path
    if tag == "btn_compile_all":
        bp = build_blueprint(int(payload.get("total_bars", 64)),
                             bpm=int(payload.get("bpm", 170)))
        json_path = _out_path("song_blueprint.json")
        import json
        with open(json_path, "w") as f:
            json.dump(bp, f, indent=2)
        mid_path = _out_path("song.mid")
        write_midi(mid_path, bp, drum_layout=payload.get("drum_layout", "GM_CHANNEL_10"))
        return {"json": json_path, "mid": mid_path}
    if tag.startswith("preset_"):
        era = tag.replace("preset_", "")
        from engine.arranger import load_presets, resolve_progressions
        preset = load_presets()[era]
        total_bars = int(payload.get("total_bars", 64))
        seed = int(payload.get("seed", 0))
        bp = build_blueprint(total_bars, bpm=preset["bpm"], seed=seed, era=era)
        opening, secondary = resolve_progressions(era, seed, preset["harmonic_complexity"])
        return {"era": era, "bpm": preset["bpm"], "total_bars": total_bars,
                "progression": opening, "secondary_progression": secondary,
                "init_patches": preset["init_patches"]}
    # snapshot slots
    if tag.startswith("btn_save_"):
        return "saved:" + tag
    if tag.startswith("btn_load_"):
        return "loaded:" + tag
    if tag.startswith("btn_roll_"):
        return "rolled:" + tag
    if tag in ("btn_rotate_groove", "btn_mutate"):
        return "done:" + tag
    if tag == "btn_refresh_ports":
        from engine.live_midi_player import refresh_ports
        return refresh_ports()
    if tag in ("macro_chaos", "macro_wash_out", "macro_acid_scream", "macro_break_freeze", "macro_reset"):
        name = tag.replace("macro_", "").upper()
        if name not in MACROS:
            return "unknown macro: %s" % name
        eng = AutomationEngine(total_bars=64)
        eng.apply_macro(name)
        vals = eng.all_param_values()
        return vals
    if tag in ("btn_live_play", "btn_live_stop", "btn_live_panic"):
        return "live:" + tag
    for m in ("macro_chaos", "macro_wash_out", "macro_acid_scream", "macro_break_freeze", "macro_reset"):
        if tag == m:
            return "macro:" + tag
    if tag == "btn_fit_duration":
        total_sec = parse_mmss(payload.get("target_duration", "12:00"))
        bpm = int(payload.get("bpm", 170))
        bars = fit_bars_to_target(total_sec, bpm)
        return bars
    if tag in ("btn_random_roll",):
        return "randomized"
    raise ValueError("unknown button tag: %s" % tag)


HANDLERS = {t: (lambda tag, payload=None: on_button_click(tag, payload)) for t in BUTTONS}


def install_macro():
    """Copy macro + engine into LibreOffice user Scripts/python/."""
    import shutil
    dest = os.path.join(os.path.expanduser("~"), "scripts")
    try:
        dest = os.path.join(os.path.expanduser("~"), ".config", "libreoffice", "user", "scripts", "python")
    except Exception:
        pass
    src_root = _ROOT
    targets = [os.path.join(dest, "rave_calc_macro.py"),
                os.path.join(dest, "engine")]
    os.makedirs(dest, exist_ok=True)
    shutil.copy(os.path.join(src_root, "calc_ui", "rave_calc_macro.py"), targets[0])
    shutil.copytree(os.path.join(src_root, "engine"), targets[1], dirs_exist_ok=True)
    return dest
