"""Length-adaptive 1/2/3-Act arrangement templates, Energy_Arc conditioning,
Solberg Buildup_Convergence, Pre_Drop_Breath, Butler FAKEOUT_DROP and
Cross-Act Trajectory_Evolution."""
import json
import math
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LIB_PATH = os.path.join(_ROOT, "configs", "modal_rave_library.json")
with open(_LIB_PATH) as _f:
    _LIB = json.load(_f)

ACT_TEMPLATES = {
    "1-Act": ["intro", "buildup", "drop", "outro"],
    "2-Act": ["intro", "buildup", "breakdown", "drop", "outro"],
    "3-Act": ["intro", "buildup", "drop", "fakeout_drop", "breakdown",
              "buildup", "drop", "outro"],
}

SECTION_PROFILE = {
    "intro": 0.20,
    "buildup": None,      # ramp 0.20 -> 0.90
    "breakdown": 0.40,
    "drop": 1.00,
    "fakeout_drop": 0.85,
    "outro": 0.10,
}


def auto_by_length(total_bars):
    """AUTO_BY_LENGTH: <104 bars -> 1-Act; 104-248 -> 2-Act; >=256 -> 3-Act."""
    if total_bars < 104:
        return "1-Act"
    if total_bars < 256:
        return "2-Act"
    return "3-Act"


def act_for_length(total_bars):
    return auto_by_length(total_bars)


def fit_bars_to_target(total_sec, bpm, max_bars=512):
    """Convert a target duration (mm:ss or seconds) into snapped bar count."""
    raw_bars = (total_sec * bpm) / 240.0
    snapped = max(32, min(max_bars, round(raw_bars / 8) * 8))
    return snapped


def parse_mmss(s):
    parts = str(s).strip().split(":")
    return int(parts[0]) * 60 + int(parts[1])


def bar_timestamp(bar, bpm):
    """Seconds elapsed at bar start (bar 1 -> 0.0)."""
    return round((bar - 1) * 4 * 60.0 / bpm, 3)


def mmss(seconds):
    s = int(round(seconds))
    return "%02d:%02d" % (s // 60, s % 60)


def energy_at_bar(bar, total_bars, section_type=None):
    """Energy_Arc conditioning: 0.10-1.00 with section profiles."""
    n = max(1, total_bars)
    t = bar / n
    if section_type is None:
        v = 0.10 + 0.90 * (0.5 + 0.5 * (math.sin(6.2832 * t)))
    elif section_type == "intro":
        v = 0.20
    elif section_type == "outro":
        v = 0.10
    elif section_type == "drop":
        v = 1.00
    elif section_type == "breakdown":
        v = 0.40
    elif section_type == "fakeout_drop":
        v = 0.85
    else:  # buildup
        v = 0.20 + (0.90 - 0.20) * t
    return round(min(1.0, max(0.1, v)), 3)


def build_arrangement(total_bars, bpm=170, seed=42):
    """Build a length-adaptive arrangement with acts, sections and energy arcs."""
    total_bars = int(total_bars)
    act = auto_by_length(total_bars)
    template = ACT_TEMPLATES[act]
    # allocate bars across sections
    n = len(template)
    base = total_bars // n
    rem = total_bars % n
    sections = []
    start = 1
    for i, name in enumerate(template):
        cnt = base + (1 if i < rem else 0)
        end = start + cnt - 1
        secs = []
        for b in range(start, end + 1):
            st = name
            if name == "buildup":
                frac = (b - start + 1) / max(1, cnt)
                st = "buildup"
            elif name == "fakeout_drop":
                st = "fakeout_drop"
            secs.append(energy_at_bar(b, total_bars, name if name not in ("buildup",) else None))
        sections.append({
            "name": name,
            "type": name,
            "bar_start": start,
            "bar_end": end,
            "bars": cnt,
            "energy": secs,
            "buildup_convergence": name == "buildup",
            "pre_drop_breath": False,
            "fakeout": name == "fakeout_drop",
        })
        start = end + 1
    # Pre_Drop_Breath: the section immediately before a drop
    for idx, s in enumerate(sections):
        if idx + 1 < len(sections) and sections[idx + 1]["name"] == "drop":
            s["pre_drop_breath"] = True
    arrangement = {
        "bpm": bpm,
        "total_bars": total_bars,
        "act": act,
        "sections": sections,
        "meta": {"bpm": bpm, "total_bars": total_bars, "act": act},
    }
    return arrangement


def build_blueprint(total_bars, bpm=170, seed=42, root_key="F Minor",
                    default_scale="Minor_Pentatonic", era=None):
    """Export the arrangement as a song_blueprint.json (v2.0) structure."""
    from . import harmony as h
    arrangement = build_arrangement(total_bars, bpm=bpm, seed=seed)
    registry = json.load(open(os.path.join(_ROOT, "configs", "synth_registry.json")))
    # channels
    channels = []
    for cid, info in registry["channel_routing"].items():
        ch = {"id": cid, "plugin": info["plugin"], "midi_channel": info["midi_channel"],
              "init_patch": {}, "fx_chain": []}
        channels.append(ch)
    # pattern bank: one pattern per channel (16 steps), drums use GM map
    pattern_bank = {}
    if era is not None:
        preset = get_preset(era)
        for key, patch in preset.get("init_patches", {}).items():
            for ch in channels:
                if ch["id"] == key:
                    ch["init_patch"].update(patch)
    for ch in channels:
        cid = ch["id"]
        pid = "P_" + cid
        steps = []
        if cid == "ch_drums":
            drum_ids = list(registry["drum_gm_map"].keys())
            for i in range(16):
                did = drum_ids[i % len(drum_ids)]
                steps.append({"step": i, "pitch": registry["drum_gm_map"][did],
                              "dur_steps": 1, "vel": 90 if i % 2 == 0 else 70,
                              "slide": False, "sub_divisions": 1, "active": True})
        else:
            try:
                notes = h.scale_notes(root_key.split()[0], default_scale)
            except Exception:
                notes = list(range(48, 48 + 12))
            for i in range(16):
                steps.append({"step": i, "pitch": notes[i % len(notes)],
                              "dur_steps": 1, "vel": 100 - (i % 5) * 10,
                              "slide": False, "sub_divisions": 1, "active": True})
        pattern_bank[pid] = {"length_steps": 16, "steps": steps}
    # timeline
    timeline = []
    for s in arrangement["sections"]:
        for b in range(s["bar_start"], s["bar_end"] + 1):
            entry_channels = {}
            for ch in channels:
                entry_channels[ch["id"]] = "P_" + ch["id"]
            timeline.append({"bar": b, "section": s["name"], "key_shift": 0,
                              "channels": entry_channels,
                              "automation": []})
    blueprint = {
        "meta": {"bpm": bpm, "root_key": root_key, "default_scale": default_scale,
                 "total_bars": total_bars},
        "channels": channels,
        "pattern_bank": pattern_bank,
        "timeline": timeline,
    }
    return blueprint


def playhead_advance(bar, action="NEXT", total_bars=None):
    """Resolve a Playhead_Action jump from a bar."""
    if action == "NEXT":
        return bar + 1
    if action == "SKIP_TO_NEXT_DROP":
        target = bar + 1
        if total_bars is not None:
            for sec in ACT_TEMPLATES and build_arrangement(total_bars)["sections"]:
                if sec["name"] == "drop" and sec["bar_start"] > bar:
                    target = sec["bar_start"]
                    break
        return max(target, bar + 1)
    if action == "LOOP_4_BARS":
        return ((bar - 1) // 4 + 1) * 4
    return bar + 1


def rhythm_grid_filter(step, grid_filter):
    """Gray-out rules for Rhythm_Grid_Filter."""
    if grid_filter == "ALL_HITS":
        return False
    if grid_filter == "STRICT_4X4":
        return step % 4 != 0
    if grid_filter == "STRICT_2STEP_BREAK":
        return step % 2 != 0
    if grid_filter == "NO_TRIPLETS":
        return step % 4 == 0
    raise ValueError("unknown Rhythm_Grid_Filter: %s" % grid_filter)


def load_presets():
    """Load era presets from configs/modal_rave_library.json."""
    import os as _os
    path = _os.path.join(_ROOT, "configs", "modal_rave_library.json")
    with open(path) as f:
        return json.load(f)["era_presets"]


def get_preset(era):
    """Return the preset for an era name (with or without the 'preset_' prefix)."""
    presets = load_presets()
    if era in presets:
        return presets[era]
    for k, v in presets.items():
        if k == "preset_" + era:
            return v
    raise KeyError("unknown era preset: %s" % era)


def resolve_progressions(era, seed=0, harmonic_complexity=None):
    """Select the opening progression from the era's preferred_progression_pool
    using the seed; switch to a secondary progression in Act II / Breakdowns
    when harmonic_complexity is WUNDT_SWEET_SPOT or PROGRESSIVE_SHIFT."""
    preset = get_preset(era)
    pool = preset["preferred_progression_pool"]
    import random
    rng = random.Random(seed)
    opening = rng.choice(pool)
    if harmonic_complexity in ("WUNDT_SWEET_SPOT", "PROGRESSIVE_SHIFT"):
        secondary = random.Random(seed + 1).choice(pool)
        return opening, secondary
    return opening, None


def cross_act_trajectory(arrangement):
    """Cross-Act Trajectory_Evolution: energy arcs evolve across acts."""
    import copy
    out = copy.deepcopy(arrangement)
    total = out["total_bars"]
    for s in out["sections"]:
        s["energy"] = [energy_at_bar(b, total) for b in range(s["bar_start"], s["bar_end"] + 1)]
    return out


def channel_ref(pattern_id, mod=None):
    """Resolve a timeline channel reference: pattern_id or a modifier
    (ALIAS:, CLONE:, :half, :double_speed, :invert, :retrograde, CONT)."""
    if mod is None or mod == "CONT":
        return pattern_id
    if mod.startswith("ALIAS:") or mod.startswith("CLONE:"):
        return pattern_id
    if isinstance(mod, str) and mod.startswith(pattern_id + ":"):
        return mod
    return pattern_id


def build_dj_cue_sheet(arrangement, bpm=None):
    """Automated DJ cue sheet with accurate mm:ss timestamps and Camelot keys."""
    from . import harmony as h
    bpm = bpm or arrangement["bpm"]
    cues = []
    for s in arrangement["sections"]:
        for b in range(s["bar_start"], s["bar_end"] + 1):
            cues.append({
                "bar": b,
                "timestamp": mmss(bar_timestamp(b, bpm)),
                "camelot_key": h.camelot_key(str(arrangement.get("root_key", "F Minor")).split()[0], "Minor"),
                "section_name": s["name"],
                "energy": energy_at_bar(b, arrangement["total_bars"], s["type"] if s["type"] != "buildup" else None),
                "notes": "section %s" % s["name"],
            })
    return cues
