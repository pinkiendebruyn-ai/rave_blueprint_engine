"""Rave genre generators, Euclidean rotation, Target_Syncopation, Orca
Trigger_Prob, Renoise Step_FX and Sting Auto_Slide_Accent_Coupling."""
import random

from . import harmony

DENSITY = {"proto_trance": 0.9, "jungle": 0.75, "gabber": 0.95, "electro": 0.6}


def euclid_e(k, n, rot=0):
    """Toussaint Euclidean E(k, n, rot): n-length rotation of an E(k,n) pattern."""
    if not (0 < k <= n):
        raise ValueError("need 0 < k <= n")
    e = [0] * n
    x = 0
    for i in range(k):
        e[x] = 1
        x = (x + ((i + rot) % max(1, n - k + 1)) + 1) % n
    return [e[(i + rot) % n] for i in range(n)]


def target_syncopation(onsets, n_steps=None):
    """Witek/Longuet-Higgins Target_Syncopation: fraction of onsets off the 4-beat grid."""
    onsets = [float(o) for o in onsets]
    if not onsets:
        return 0.0
    off = sum(1 for o in onsets if abs((o % 4.0)) > 1e-6)
    return round(off / len(onsets), 3)


def orc_trigger_prob(prob, density=1.0):
    """Orca trigger probability scaled by groove density."""
    return round(min(1.0, max(0.0, prob * density)), 4)


def apply_step_fx(step, fx):
    """Apply a Renoise Step_FX to a single step dict (in place copy)."""
    s = dict(step)
    if fx == "GLIDE_UP_12":
        s["pitch"] = s.get("pitch", 0) + 12
    elif fx == "TAPE_BRAKE":
        s["dur_steps"] = max(1, int(round(s.get("dur_steps", 1) * 0.5)))
    elif fx == "STUTTER_4X":
        s["stutter"] = True
    elif fx == "REVERSE_SLICE":
        s["reverse"] = True
    elif fx is None or fx == "NONE":
        pass
    else:
        raise ValueError("unknown Step_FX: %s" % fx)
    return s


STEP_FX = ["NONE", "GLIDE_UP_12", "TAPE_BRAKE", "STUTTER_4X", "REVERSE_SLICE"]


def sting_auto_slide(steps, coupling=True):
    """Sting Auto_Slide_Accent_Coupling: accent steps get slide=True."""
    out = [dict(s) for s in steps]
    if coupling:
        for s in out:
            if s.get("vel", 0) >= 100:
                s["slide"] = True
    return out


def _base_step(step, pitch, vel=90, dur=1, active=True):
    return {"step": step, "pitch": pitch, "dur_steps": dur, "vel": vel,
            "slide": False, "sub_divisions": 1, "active": active}


def proto_trance(seed=42, bars=16):
    rng = random.Random(seed)
    root = "F"
    scale = "Minor_Pentatonic"
    notes = harmony.scale_notes(root, scale)
    steps = []
    for i in range(16):
        steps.append(_base_step(i, notes[i % len(notes)], vel=rng.randint(60, 127)))
    return {"pattern_id": "P_proto_trance", "length_steps": 16, "steps": steps}


def jungle(seed=7):
    rng = random.Random(seed)
    root = "D"
    scale = "Dorian"
    notes = harmony.scale_notes(root, scale)
    steps = []
    for i in range(16):
        steps.append(_base_step(i, notes[(i + 1) % len(notes)], vel=rng.randint(60, 127)))
    return {"pattern_id": "P_jungle", "length_steps": 16, "steps": steps}


def gabber(seed=99):
    root = "F"
    notes = harmony.scale_notes(root, "Minor_Pentatonic")
    steps = [_base_step(i, notes[i % len(notes)], vel=127, dur=1 if i % 2 else 1) for i in range(16)]
    return {"pattern_id": "P_gabber", "length_steps": 16, "steps": steps}


def electro(seed=5):
    rng = random.Random(seed)
    root = "A"
    notes = harmony.scale_notes(root, "Lydian")
    steps = [_base_step(i, notes[i % len(notes)], vel=rng.randint(60, 127)) for i in range(16)]
    return {"pattern_id": "P_electro", "length_steps": 16, "steps": steps}


def acid_303(seed=3, mode="ROOT_LOCK"):
    root = "C"
    chord = [60, 64, 67]
    from . import harmony as h
    bass = h.bass_follow(chord, mode)
    steps = [_base_step(i, bass + 12 * (i % 2), vel=100) for i in range(16)]
    return {"pattern_id": "P_acid_303", "length_steps": 16, "steps": steps}


def euclidean_pattern(k=5, n=16, rot=0, seed=1):
    pat = euclid_e(k, n, rot)
    steps = []
    for i in range(n):
        steps.append(_base_step(i, (i * 3) % 12 + 48 if pat[i] else 0,
                                vel=90 if pat[i] else 0,
                                dur=1 if pat[i] else 0,
                                active=bool(pat[i])))
    return {"pattern_id": "P_euclidean", "length_steps": n, "steps": steps}


def target_syncopation_onsets(pattern):
    """Compute onset beat positions from a pattern's step positions."""
    return [i for i, s in enumerate(pattern["steps"]) if s.get("active") and s.get("vel", 0) > 0]
