"""Optional zero-macro fallback watcher: auto-compiles .json & .mid on Ctrl+S (file save)."""
import os
import time

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in __import__("sys").path:
    __import__("sys").path.insert(0, _ROOT)

from engine.arranger import build_blueprint
from engine.midi_compiler import write_midi


def watch_calc(calc_path, interval=1.0, on_save=None):
    """Poll a .ods/.calc file; when its mtime changes, recompile outputs."""
    mtime = os.path.getmtime(calc_path) if os.path.exists(calc_path) else None
    last = mtime
    while True:
        time.sleep(interval)
        if not os.path.exists(calc_path):
            continue
        cur = os.path.getmtime(calc_path)
        if cur != last:
            last = cur
            try:
                bp = build_blueprint(total_bars=64, bpm=170)
                json_path = os.path.join(os.path.dirname(calc_path), "song_blueprint.json")
                import json
                with open(json_path, "w") as f:
                    json.dump(bp, f, indent=2)
                write_midi(os.path.join(os.path.dirname(calc_path), "song.mid"), bp,
                           drum_layout="GM_CHANNEL_10")
            except Exception:
                pass
        if on_save:
            on_save(calc_path)
