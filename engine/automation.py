"""4-layer modulation engine: sectional curves, asymmetric LFOs (32-step
sine cutoff, 24-step cosine resonance), sidechain ducking and live
performance macro overlays, mapped via configs/synth_registry.json."""
import json
import math
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG_PATH = os.path.join(_ROOT, "configs", "synth_registry.json")

with open(REG_PATH) as _f:
    _REG = json.load(_f)

DEFAULT_LFO = {
    "cutoff": {"wave": "sine", "length": 32},
    "res": {"wave": "cosine", "length": 24},
}

MACROS = {
    "CHAOS": {
        "params": {
            "GlitchTape.mix": 100.0,
            "AcidShaper.wavefold": 1.0,
            "res": 1.0,
            "AcidShaper.res_peak": 2.0,
            "AcidShaper.drive": 5.0,
        },
        "muting": ["ch_sub"],
    },
    "WASH_OUT": {
        "params": {
            "CosmicHall.mix": 85.0,
            "CosmicHall.freeze": 1.0,
            "StereoImager.high_width": 2.0,
            "cutoff": 20000.0,
        },
        "muting": [],
    },
    "ACID_SCREAM": {
        "params": {
            "res": 1.0,
            "AcidShaper.res_peak": 2.0,
            "AcidShaper.drive": 5.0,
        },
        "muting": [],
    },
    "BREAK_FREEZE": {
        "params": {
            "GlitchTape.rate": 1,
            "GlitchTape.brake": 1.0,
            "GlitchTape.crush": 1.0,
        },
        "muting": [],
    },
}


def _build_param_specs():
    specs = {}
    for name, p in _REG["shared_instrument_params"].items():
        specs[name] = {"cc": p["cc"], "min": p["min"], "max": p["max"],
                        "default": p["default"], "kind": "cc"}
    for eff, edef in _REG["effects"].items():
        for name, p in edef["params"].items():
            specs["%s.%s" % (eff, name)] = {"cc": p["cc"], "min": p["min"],
                                              "max": p["max"], "default": p["default"],
                                              "kind": "cc"}
    return specs


PARAM_SPECS = _build_param_specs()


def param_spec(param):
    if param in PARAM_SPECS:
        return PARAM_SPECS[param]
    for k, v in PARAM_SPECS.items():
        if k.endswith("." + param):
            return v
    return None


class AutomationEngine:
    def __init__(self, total_bars=64, registry=None):
        self.total_bars = total_bars
        self.section_curves = []
        self.sidechains = []
        self.lfos = []
        self._macro_values = {}
        self._muted = []
        if registry is None:
            self.registry = _REG
        else:
            self.registry = registry

    # layer registration -------------------------------------------------
    def add_section_curve(self, section, param, from_, to):
        self.section_curves.append({"section": section, "param": param,
                                     "from": float(from_), "to": float(to)})

    def add_sidechain(self, param, from_, to):
        self.sidechains.append({"param": param, "from": float(from_), "to": float(to)})

    def add_lfo(self, param, wave=None, length=None):
        spec = DEFAULT_LFO.get(param)
        if spec is None:
            base_spec = param_spec(param)
            if base_spec is None:
                raise ValueError("unknown param: %s" % param)
            return self.add_lfo(param, spec["wave"] if spec else "sine",
                                spec["length"] if spec else 32)
        w = wave or spec["wave"]
        l = length or spec["length"]
        self.lfos.append({"param": param, "wave": w, "length": l})

    def apply_macro(self, name):
        if name not in MACROS:
            raise ValueError("unknown macro: %s" % name)
        self._macro_values.update(MACROS[name]["params"])
        self._muted.extend(MACROS[name].get("muting", []))
        return self

    # evaluation ---------------------------------------------------------
    def _section_span(self, section):
        start, end = None, None
        for s in getattr(self, "_sections", []) or []:
            if s["name"] == section:
                start, end = s["bar_start"], s["bar_end"]
        return start, end

    def set_arrangement_sections(self, sections):
        self._sections = sections

    def evaluate(self, param, total_bars=None):
        """Sum all 4 layers for a param; return a list of MIDI CC ints (0-127)."""
        total = total_bars or self.total_bars
        spec = param_spec(param)
        if spec is None:
            raise ValueError("unknown param: %s" % param)
        base = float(spec["default"])
        out = []
        for i in range(total):
            t = i / max(1, total - 1) if total > 1 else 0.0
            v = base
            # layer 1: base
            # layer 2: sectional curve
            for c in self.section_curves:
                if c["param"] != param:
                    continue
                s, e = self._section_span(c["section"])
                if s is not None and s <= i + 1 <= e:
                    f = (i + 1 - s) / max(1, e - s + 1)
                    v = c["from"] + (c["to"] - c["from"]) * f
            # layer 3: asymmetric LFO
            for l in self.lfos:
                if l["param"] != param:
                    continue
                f = math.sin(2 * math.pi * t * (i + 1) / l["length"])
                if l["wave"] == "cosine":
                    f = math.cos(2 * math.pi * t * (i + 1) / l["length"])
                v += 10.0 * f
            # layer 4: sidechain dip
            for sc in self.sidechains:
                if sc["param"] != param:
                    continue
                dip = 0.5 - 0.5 * abs(math.cos(math.pi * t))
                v -= abs(sc["to"] - sc["from"]) * dip
            # macro overlay (replaces value)
            if param in self._macro_values:
                v = self._macro_values[param]
            v = max(0.0, min(127.0, v))
            out.append(int(round(v)))
        return out

    def all_param_values(self, params=None, total_bars=None):
        if params is None:
            params = list(PARAM_SPECS.keys())
        return {p: self.evaluate(p, total_bars) for p in params}


def section_span_for(sections, name):
    for s in sections:
        if s["name"] == name:
            return s["bar_start"], s["bar_end"]
    return None, None
