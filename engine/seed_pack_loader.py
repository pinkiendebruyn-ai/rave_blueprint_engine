"""Seed pack loader: CSV seed pack -> registry defaults & dropdown lists.

Reads configs/seed_pack/headers.csv (parent presets) and
configs/seed_pack/details.csv (per-preset layer rows), joins them on the
shared id column, merges the result into a deep copy of
configs/synth_registry.json, and writes a compiled JSON output.
Never overwrites configs/synth_registry.json.
"""
import argparse
import copy
import csv
import json
import os
from pathlib import Path

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SEED_DIR = Path(_ROOT) / "configs" / "seed_pack"
DEFAULT_REGISTRY = Path(_ROOT) / "configs" / "synth_registry.json"
DEFAULT_OUTPUT = Path("configs") / "seed_pack_compiled.json"

HEADER_COLUMNS = ["id", "bpm", "swing", "bars", "sec", "scale", "grid"]
DETAIL_COLUMNS = ["id", "chapter", "role", "channel", "synth_or_fx",
                   "midi_ch", "freq_zone", "cc_defaults", "ref_id"]


def parse_kv(raw: str) -> dict:
    """Parse semicolon-separated key:value pairs.

    Digit-only values become int; anything else stays a string.
    """
    out = {}
    for pair in raw.split(";"):
        if not pair:
            continue
        if ":" not in pair:
            continue
        key, val = pair.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val.isdigit():
            out[key] = int(val)
        else:
            out[key] = val
    return out


def _read_csv(path, required_columns):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in required_columns if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path}: missing columns {missing}")
        return list(reader)


def _load_headers(headers_csv):
    presets = {}
    for row in _read_csv(headers_csv, HEADER_COLUMNS):
        pid = row["id"].strip()
        if pid in presets:
            raise ValueError(f"duplicate preset id: {pid}")
        presets[pid] = {
            "bpm": int(row["bpm"]),
            "swing": float(row["swing"]),
            "bars": int(row["bars"]),
            "sec": float(row["sec"]),
            "scale": row["scale"].strip(),
            "grid": row["grid"].strip(),
            "layers": [],
        }
    return presets


def _load_details_row(row):
    return {
        "chapter": int(row["chapter"]),
        "role": row["role"].strip(),
        "channel": row["channel"].strip(),
        "synth_or_fx": row["synth_or_fx"].strip(),
        "midi_ch": int(row["midi_ch"]),
        "freq_zone": row["freq_zone"].strip(),
        "params": parse_kv(row["cc_defaults"]),
        "ref_id": row["ref_id"].strip(),
    }


def load_seed_pack(headers_csv, details_csv, registry_json, strict: bool = True):
    """Load the seed pack CSVs and merge into a copy of the registry dict."""
    registry_path = Path(registry_json)
    with open(registry_path, encoding="utf-8") as fh:
        registry = json.load(fh)
    registry = copy.deepcopy(registry)

    presets = _load_headers(headers_csv)

    for row in _read_csv(details_csv, DETAIL_COLUMNS):
        pid = row["id"].strip()
        if pid not in presets:
            if strict:
                raise ValueError(f"detail row references unknown preset id: {pid}")
            continue
        presets[pid]["layers"].append(_load_details_row(row))

    merged = registry
    merged["seed_presets"] = presets
    merged["dropdown_scales"] = sorted({p["scale"] for p in presets.values()})
    merged["dropdown_grids"] = sorted({p["grid"] for p in presets.values()})
    return merged


def compile_seed_pack(output_json: Path = DEFAULT_OUTPUT) -> Path:
    """Compile the seed pack into output_json (never the registry file)."""
    merged = load_seed_pack(DEFAULT_SEED_DIR / "headers.csv",
                            DEFAULT_SEED_DIR / "details.csv",
                            DEFAULT_REGISTRY)
    with open(output_json, "w", encoding="utf-8") as fh:
        json.dump(merged, fh, indent=2, sort_keys=False)
        fh.write("\n")
    return Path(output_json)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compile the rave seed pack CSVs.")
    parser.add_argument("--headers", default=str(DEFAULT_SEED_DIR / "headers.csv"))
    parser.add_argument("--details", default=str(DEFAULT_SEED_DIR / "details.csv"))
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY))
    parser.add_argument("--out", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args(argv)
    merged = load_seed_pack(args.headers, args.details, args.registry)
    out = Path(args.out)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(merged, fh, indent=2, sort_keys=False)
        fh.write("\n")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
