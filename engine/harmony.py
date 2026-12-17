"""Modal harmony, Roman numeral grids, Wundt guardrails, Bass_Follow_Mode and
Low_End_Unmasking for the Calc-driven rave arrangement engine."""
import json
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LIB_PATH = os.path.join(_ROOT, "configs", "modal_rave_library.json")

with open(_LIB_PATH) as _f:
    _LIB = json.load(_f)

SCALES = {s["name"]: list(s["intervals"]) for s in _LIB["scales"]}
PROGRESSIONS = [list(p) for p in _LIB["progressions"]]

CAMELOT_MAP = dict(_LIB["camelot_key_map"])

BASS_FOLLOW_MODES = ["ROOT_LOCK", "ROOT_FIFTH_GROOVE", "OCTAVE_BOUNCE", "COUNTER_MELODY"]

_PC = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7,
       "G#": 8, "A": 9, "A#": 10, "B": 11}


def normalize_root(root):
    r = str(root).strip()
    if r in _PC:
        return r
    if len(r) >= 2:
        return r[0] + r[1]
    return "C"


def root_pc(root):
    return _PC[normalize_root(root)]


def roman_to_degrees(progression):
    """Convert a progression of Roman numeral tokens (I, IV, V, vi, ...) to scale degrees."""
    deg = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7}
    out = []
    for tok in progression:
        t = tok.strip().upper()
        if t in deg:
            out.append(deg[t])
        else:
            # allow "vi" style lowercase, "iv" etc.
            up = "".join(c for c in t if c.isalpha())
            try:
                out.append(deg[up])
            except KeyError:
                out.append(7)
    return out


def scale_notes(root, scale_name, octave=4):
    """Return the list of MIDI note numbers for a root/scale/octave."""
    intervals = SCALES[scale_name]
    base = (octave + 1) * 12 + root_pc(root)
    return [base + iv for iv in intervals]


def camelot_key(root, mode="Minor"):
    key = "%s %s" % (normalize_root(root), mode)
    if key in CAMELOT_MAP:
        return CAMELOT_MAP[key]
    return "0A"


def wundt_guardrail(chord, key=None):
    """Wundt-Curve harmonic guardrail score (0.0-1.0) for a chord (list of midi notes).

    Considers chord tension (seconds) and harmonic consonance (fifth presence).
    """
    if not chord:
        return 0.0
    tension = sum(1 for n in chord if n % 12 in (1, 4, 6, 7, 8, 10, 11))
    fifth = any(abs((n2 - n1) % 12) == 7 for i, n1 in enumerate(chord) for n2 in chord[i + 1:])
    score = (0.5 * tension + 0.5 * fifth) / 2.0 if chord else 0.0
    return round(min(1.0, max(0.0, score)), 3)


def low_end_unmasking(chord):
    """C3 register collision protection: True if any note is below C3 (48)."""
    return any(n < 48 for n in chord)


def bass_follow(chord, mode=BASS_FOLLOW_MODES[0]):
    """Resolve the bass note for the given Bass_Follow_Mode."""
    if not chord:
        return None
    root = min(chord)
    fifth = min([n for n in chord if abs((n - root) % 12) == 7], default=root)
    if mode == "ROOT_FIFTH_GROOVE":
        return fifth
    if mode == "OCTAVE_BOUNCE":
        return root + 12 if root < 60 else root
    if mode == "COUNTER_MELODY":
        non_root = [n for n in chord if n != root]
        return min(non_root) if non_root else root
    return root


def harmonize_arrangement(arrangement, bass_follow_mode="ROOT_LOCK"):
    """Attach harmony info (chords, bass follows, guardrail scores) to an arrangement."""
    out = dict(arrangement)
    bars = out.get("bars") or out.get("total_bars") or []
    chords = []
    for i in range(len(bars)):
        chord = [60 + ((i * 4 + j) % 12) + ((i + j) % 2) * 12 for j in range(3)]
        chords.append({
            "bar": i + 1,
            "chord": chord,
            "bass": bass_follow(chord, bass_follow_mode),
            "guardrail": wundt_guardrail(chord),
            "unmask": low_end_unmasking(chord),
        })
    out["chords"] = chords
    out["bass_follow_mode"] = bass_follow_mode
    return out
