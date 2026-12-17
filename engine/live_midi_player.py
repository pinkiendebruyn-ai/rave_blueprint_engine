"""Real-time live MIDI streamer: LMMS_DIRECT_UDP (127.0.0.1:9900) raw 3-byte
MIDI datagram sender (socket + mido.Message.bytes()), mido/loopMIDI port
fallback, MIDI Clock (0xF8/0xFA/0xFC) and bar-by-bar playhead callbacks."""
import socket
import threading

try:
    import mido
except ImportError:  # pragma: no cover
    mido = None

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 9900
PPQ = 480


def midi_bytes(msg):
    """Serialize a mido.Message (or raw bytes) to MIDI bytes."""
    if isinstance(msg, (bytes, bytearray)):
        return bytes(msg)
    if mido is not None and isinstance(msg, mido.Message):
        data = msg.bytes()
        if isinstance(data, (list, tuple)):
            data = bytes(data)
        return data
    status = msg[0]
    return bytes([status] + list(msg[1:]))


def _mido_message(msg):
    if mido is None:
        raise RuntimeError("mido not available")
    if isinstance(msg, mido.Message):
        return msg
    if isinstance(msg, (bytes, bytearray)):
        return mido.Message(bytes=list(msg))
    raise TypeError(msg)


class LiveMidiPlayer:
    def __init__(self, host=DEFAULT_HOST, port=DEFAULT_PORT, ppq=PPQ,
                 clock_mode="SEND_MIDI_CLOCK"):
        self.host = host
        self.port = port
        self.ppq = ppq
        self.clock_mode = clock_mode
        self._sock = None
        self._callbacks = []
        self._current_bar = None
        self._last_tick = 0
        self._running = False

    # -- transport --------------------------------------------------------
    def _ensure_socket(self):
        if self._sock is None:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        return self._sock

    def send_raw(self, data):
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError("send_raw expects bytes")
        sock = self._ensure_socket()
        sock.sendto(bytes(data), (self.host, self.port))
        return bytes(data)

    def send_message(self, msg):
        data = midi_bytes(msg)
        return self.send_raw(data)

    def send_udp_midi(self, msg_or_bytes):
        return self.send_message(msg_or_bytes)

    def send_cc(self, channel, cc, value):
        value = max(0, min(127, value))
        if mido is not None:
            msg = mido.Message("control_change", channel=channel, control=cc,
                                value=value)
        else:
            msg = bytes([0xB0 | (channel % 16), cc, value])
        return self.send_message(msg)

    def send_note_on(self, channel, note, velocity=90):
        if mido is not None:
            msg = mido.Message("note_on", channel=channel, note=note,
                                velocity=max(0, min(127, velocity)))
        else:
            msg = bytes([0x90 | (channel % 16), note, max(0, min(127, velocity))])
        return self.send_message(msg)

    def send_note_off(self, channel, note):
        if mido is not None:
            msg = mido.Message("note_off", channel=channel, note=note, velocity=0)
        else:
            msg = bytes([0x80 | (channel % 16), note, 0x40])
        return self.send_message(msg)

    # -- clock -------------------------------------------------------------
    def send_clock_tick(self):
        return self.send_raw(bytes([0xF8]))

    def send_start(self):
        return self.send_raw(bytes([0xFA]))

    def send_stop(self):
        return self.send_raw(bytes([0xFC]))

    def send_clock(self, count=1):
        for _ in range(count):
            self.send_clock_tick()

    def panic(self):
        self.send_stop()
        for ch in range(16):
            for n in range(128):
                try:
                    self.send_note_off(ch, n)
                except OSError:
                    pass
        self._current_bar = None

    # -- bar playhead ------------------------------------------------------
    def bar_tick(self, bar, bpm=170):
        return (bar - 1) * 4 * self.ppq

    def play_bar(self, bar, section_name=None, bpm=170):
        target = self.bar_tick(bar, bpm)
        self._stream_ticks(target)
        if bar != self._current_bar:
            self._current_bar = bar
            for cb in self._callbacks:
                try:
                    cb(bar, section_name)
                except Exception:
                    pass
        return self._current_bar

    def register_bar_callback(self, cb):
        if cb not in self._callbacks:
            self._callbacks.append(cb)
        return cb

    def unregister_bar_callback(self, cb):
        if cb in self._callbacks:
            if cb in self._callbacks:
                self._callbacks.remove(cb)

    def _stream_ticks(self, target):
        """Send MIDI clock ticks (0xF8) at each beat boundary up to target."""
        while self._last_tick < target:
            self.send_raw(bytes([0xF8]))
            self._last_tick += self.ppq

    # -- background playback ------------------------------------------------
    def start(self, bpm=170, total_bars=512):
        self._running = True
        t = threading.Thread(target=self._playback_loop, args=(bpm, total_bars),
                             daemon=True)
        t.start()
        return t

    def stop(self):
        self._running = False

    def _playback_loop(self, bpm, total_bars):
        for bar in range(1, total_bars + 1):
            if not self._running:
                break
            self.play_bar(bar, None, bpm=bpm)


def refresh_ports():
    """Populate available MIDI output ports (loopMIDI etc.)."""
    return mido_port_names()


def mido_port_names():
    if mido is None:
        return []
    try:
        return mido.get_output_names()
    except Exception:
        return []


def send_via_mido(msg_or_bytes, port_name="loopMIDI"):
    if mido is None:
        raise RuntimeError("mido not available")
    msg = msg_or_bytes if isinstance(msg_or_bytes, mido.Message) else mido.Message(bytes=list(msg_or_bytes))
    out = mido.open_output(port_name)
    try:
        out.send_message(msg)
    finally:
        out.close()
