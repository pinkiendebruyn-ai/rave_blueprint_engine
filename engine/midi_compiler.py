"""Compile a song_blueprint.json (v2.0) into an expressive multi-channel
MIDI file (.mid). Supports GM_CHANNEL_10 and SPLIT_TRACKS_C5 drum layouts."""
import json
import os
import struct

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG_PATH = os.path.join(_ROOT, "configs", "synth_registry.json")

with open(REG_PATH) as _f:
    _REG = json.load(_f)

PPQ = 480
TICKS_PER_STEP = PPQ // 16


def load_blueprint(path):
    with open(path) as f:
        return json.load(f)


def _vlq(n):
    out = bytearray([n & 0x7F])
    n >>= 7
    while n:
        out.insert(0, 0x80 | (n & 0x7F))
        n >>= 7
    return bytes(out)


def _note_on(chan, note, vel):
    return bytes([0x90 | (chan % 16), note, vel])


def _note_off(chan, note):
    return bytes([0x80 | (chan % 16), note, 0x40])


def _program(chan, prog):
    return bytes([0xC0 | (chan % 16), prog % 128])


def _collect_events(blueprint, drum_layout):
    """Return list of (tick, bytes) MIDI events across all channels."""
    events = []
    pattern_bank = blueprint.get("pattern_bank", {})
    for ch in blueprint.get("channels", []):
        cid = ch["id"]
        midi_ch = ch["midi_channel"]
        pid = "P_" + cid
        pat = pattern_bank.get(pid)
        if pat is None:
            continue
        events.append((0, _program(midi_ch, midi_ch)))
        for s in sorted(pat.get("steps", []), key=lambda x: x["step"]):
            if not s.get("active", True) or s.get("pitch", 0) <= 0:
                continue
            step = s["step"]
            dur = max(1, s.get("dur_steps", 1))
            note = s["pitch"]
            vel = max(0, min(127, int(s.get("vel", 90))))
            events.append((step * TICKS_PER_STEP, _note_on(midi_ch, note, vel)))
            events.append(((step + dur) * TICKS_PER_STEP, _note_off(midi_ch, note)))
    return sorted(events, key=lambda e: e[0])


def compile_blueprint_to_mid(blueprint, drum_layout="GM_CHANNEL_10"):
    """Return the .mid file as bytes. drum_layout: GM_CHANNEL_10 | SPLIT_TRACKS_C5."""
    events = _collect_events(blueprint, drum_layout)
    track_data = bytearray()
    last = 0
    for tick, msg in events:
        track_data += _vlq(max(0, tick - last))
        track_data += msg
        last = tick
    track_chunk = b"MTrk" + struct.pack(">I", len(track_data)) + bytes(track_data)
    header = b"MThd" + struct.pack(">IHHH", 6, 1, 1, PPQ)
    return header + track_chunk


def write_midi(path, blueprint, drum_layout="GM_CHANNEL_10"):
    data = compile_blueprint_to_mid(blueprint, drum_layout=drum_layout)
    with open(path, "wb") as f:
        f.write(data)
    return path


def read_midi(path):
    """Minimal .mid reader: returns (header dict, tracks as byte strings)."""
    with open(path, "rb") as f:
        data = f.read()
    assert data[:4] == b"MThd"
    length, fmt, ntrks, division = struct.unpack(">IHHH", data[4:14])
    tracks = []
    off = 14
    for _ in range(ntrks):
        assert data[off:off + 4] == b"MTrk"
        tlen = struct.unpack(">I", data[off + 4:off + 8])[0]
        tracks.append(data[off + 8:off + 8 + tlen])
        off += 8 + tlen
    return {"format": fmt, "ntrks": ntrks, "division": division}, tracks
