#!/usr/bin/env python3
"""Ekran yayınından kare (FRAME) — protokol ve görüntü çözümü. Gerçek
PipeWire/portal gerektirmez; sahte servis ve sahte yakalayıcı kullanır."""
import json
import os
import sys
import tempfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "core"))

from computer_use_linux import portal_input as pi  # noqa: E402

results: list[tuple[str, bool]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok))
    print(("  ✓ " if ok else "  ✗ ") + name + (f" — {detail}" if detail else ""))


W, H, STRIDE = 4, 2, 20          # satır sonunda 4 bayt dolgu
# BGRx: piksel (0,0) kırmızı, (1,0) yeşil, (0,1) mavi
frame = bytearray(STRIDE * H)
frame[0:4] = bytes([0, 0, 255, 0])
frame[4:8] = bytes([0, 255, 0, 0])
frame[STRIDE:STRIDE + 4] = bytes([255, 0, 0, 0])


class FakeGrab:
    def frame(self, path, crop=None, stream=None):
        data, w, h, stride = bytes(frame), W, H, STRIDE
        cx = cy = 0
        if crop is not None:
            data, w, h, stride, cx, cy = pi.crop_raw(data, W, H, STRIDE, crop, stream)
        with open(path, "wb") as f:
            f.write(data)
        if crop is not None:
            return w, h, stride, "BGRA", cx, cy, W, H
        return w, h, stride, "BGRA"

    def stop(self):
        pass


class FakePortal:
    streams = [{"node": 1, "x": 100, "y": 0, "w": 2, "h": 1}]   # HiDPI: 2x
    devices = 3


with tempfile.TemporaryDirectory() as tmp:
    d = pi.Daemon.__new__(pi.Daemon)
    d.p, d.last, d.grab = FakePortal(), (0.0, 0.0), FakeGrab()
    raw = os.path.join(tmp, "f.raw")
    reply = d.handle("FRAME " + json.dumps(raw))
    check("FRAME yanıtı boyut + adım + mod + ekran", reply == f"OK {W} {H} {STRIDE} BGRA 100 0 2 1", reply)
    try:
        d.handle("FRAME " + json.dumps("göreli.raw"))
        check("göreli yol reddedilir", False)
    except ValueError:
        check("göreli yol reddedilir", True)

    with mock.patch.object(pi, "RUNTIME", tmp), \
            mock.patch.object(pi, "running", lambda: True), \
            mock.patch.object(pi, "send", lambda line: d.handle(line)):
        img, origin, scale = pi.frame_image()
    px = [img.getpixel((0, 0)), img.getpixel((1, 0)), img.getpixel((0, 1))]
    check("renkler doğru (BGRx → RGB, dolgu atlanır)",
          px == [(255, 0, 0), (0, 255, 0), (0, 0, 255)] and img.size == (W, H), str(px))
    check("ekran orijini ve HiDPI ölçeği", origin == (100, 0) and scale == 2.0, f"{origin} {scale}")
    check("ham dosya silinir", not [f for f in os.listdir(tmp) if f.startswith("computer-use-linux-frame")],
          str(os.listdir(tmp)))
    paths = []
    real = d.handle
    with mock.patch.object(pi, "RUNTIME", tmp), \
            mock.patch.object(pi, "running", lambda: True), \
            mock.patch.object(pi, "send", lambda line: (paths.append(line), real(line))[1]):
        pi.frame_image()
        pi.frame_image()
    check("her kare isteği ayrı dosya (paralel ajanlar karışmaz)",
          len({json.JSONDecoder().raw_decode(line[6:])[0] for line in paths
               if line.startswith("FRAME ")}) == 2, str(paths))

    def _down(line):
        raise FileNotFoundError(pi.SOCK)

    with mock.patch.object(pi, "running", lambda: False), \
            mock.patch.object(pi, "send", _down), \
            mock.patch.object(pi, "_load_token", lambda: None), \
            mock.patch.object(pi, "ensure", lambda **k: (_ for _ in ()).throw(AssertionError)):
        try:
            pi.frame_image()
            check("servis+izin yoksa diyalog açmaz", False)
        except RuntimeError:
            check("servis+izin yoksa diyalog açmaz", True)

# ------------------------------------------------- servis tarafında kırpma
with tempfile.TemporaryDirectory() as tmp:
    d = pi.Daemon.__new__(pi.Daemon)
    d.p, d.last, d.grab = FakePortal(), (0.0, 0.0), FakeGrab()
    raw = os.path.join(tmp, "f.raw")
    # mantıksal (100.5, 0) 0.5x1 → yayın pikseli: x 1, y 0..2 (HiDPI 2x)
    reply = d.handle("FRAME " + json.dumps(raw) + " 100.5 0 0.5 1")
    check("FRAME kırpma: yalnızca dikdörtgen yazılır, yanıtta kırpma orijini + tam boyut",
          reply == "OK 1 2 4 BGRA 100 0 2 1 1 0 4 2", reply)
    check("kırpılmış dosya yalnızca pencerenin baytları", os.path.getsize(raw) == 8)
    with mock.patch.object(pi, "RUNTIME", tmp), \
            mock.patch.object(pi, "send", lambda line: d.handle(line)):
        img, origin, scale = pi.frame_image(crop=(100.5, 0, 0.5, 1))
    check("kırpılmış kare: piksel + orijin + ölçek",
          img.size == (1, 2) and img.getpixel((0, 0)) == (0, 255, 0) and origin == (100.5, 0.0)
          and scale == 2.0, f"{img.size} {img.getpixel((0, 0))} {origin} {scale}")
    try:
        pi.crop_raw(bytes(frame), W, H, STRIDE, (500, 500, 10, 10), FakePortal.streams[0])
        check("ekran dışı kırpma → ValueError", False)
    except ValueError:
        check("ekran dışı kırpma → ValueError", True)
    # eski servis kırpmayı bilmez: 8 alanlı yanıt → tam kare, çağıran kırpar
    old = lambda line: d.handle(line.split(" 100")[0]) if " 100" in line else d.handle(line)  # noqa: E731
    with mock.patch.object(pi, "RUNTIME", tmp), mock.patch.object(pi, "send", old):
        img, origin, scale = pi.frame_image(crop=(100.5, 0, 0.5, 1))
    check("eski servis: tam kare döner (geriye uyum)", img.size == (W, H) and origin == (100, 0))

# ------------------------------------------------- çoklu ekran (her ekran ayrı yayın)
# Sol ekran 2x1 mantıksal, sağdaki 3x2 (dikey hizasız). Her ekranın karesi tek
# renk: sol kırmızı, sağ yeşil. Ölçek 1.
class MultiPortal:
    streams = [{"node": 10, "x": 0, "y": 0, "w": 2, "h": 1},
               {"node": 11, "x": 2, "y": 0, "w": 3, "h": 2}]
    devices = 3


class MultiGrab:
    COLORS = {10: bytes([0, 0, 255, 0]), 11: bytes([0, 255, 0, 0])}
    calls: list = []

    def frame(self, path, crop=None, stream=None):
        st = stream or MultiPortal.streams[0]
        self.calls.append(st["node"])
        w, h = st["w"], st["h"]
        data = self.COLORS[st["node"]] * (w * h)
        stride = w * 4
        cx = cy = 0
        if crop is not None:
            data, w2, h2, stride, cx, cy = pi.crop_raw(data, w, h, stride, crop, st)
            with open(path, "wb") as f:
                f.write(data)
            return w2, h2, stride, "BGRA", cx, cy, w, h
        with open(path, "wb") as f:
            f.write(data)
        return w, h, stride, "BGRA"

    def stop(self):
        pass


with tempfile.TemporaryDirectory() as tmp:
    d = pi.Daemon.__new__(pi.Daemon)
    d.p, d.last, d.grab = MultiPortal(), (0.0, 0.0), MultiGrab()
    with mock.patch.object(pi, "RUNTIME", tmp), \
            mock.patch.object(pi, "running", lambda: True), \
            mock.patch.object(pi, "send", lambda line: d.handle(line)):
        MultiGrab.calls = []
        img, origin, scale = pi.frame_image()
        check("çoklu ekran: tüm masaüstü birleştirilir",
              img.size == (5, 2) and origin == (0, 0) and scale == 1.0
              and img.getpixel((0, 0)) == (255, 0, 0) and img.getpixel((4, 1)) == (0, 255, 0)
              and img.getpixel((0, 1)) == (0, 0, 0) and sorted(MultiGrab.calls) == [10, 11],
              f"{img.size} {origin} {img.getpixel((0, 0))} {img.getpixel((4, 1))} {MultiGrab.calls}")
        MultiGrab.calls = []
        img, origin, scale = pi.frame_image(crop=(3, 1, 2, 1))
        check("çoklu ekran: tek ekrandaki bölge tek istekle gelir",
              img.size == (2, 1) and origin == (3, 1) and MultiGrab.calls == [11]
              and img.getpixel((0, 0)) == (0, 255, 0), f"{img.size} {origin} {MultiGrab.calls}")
        MultiGrab.calls = []
        img, origin, scale = pi.frame_image(crop=(1, 0, 2, 1))
        check("çoklu ekran: iki ekrana yayılan bölge birleştirilir",
              img.size == (2, 1) and origin == (1, 0)
              and img.getpixel((0, 0)) == (255, 0, 0) and img.getpixel((1, 0)) == (0, 255, 0),
              f"{img.size} {origin} {[img.getpixel((i, 0)) for i in range(img.width)]}")
        try:
            pi.frame_image(crop=(50, 50, 1, 1))
            check("çoklu ekran: ekran dışı bölge → ValueError", False)
        except ValueError:
            check("çoklu ekran: ekran dışı bölge → ValueError", True)
    try:
        pi.pick_stream(MultiPortal.streams, None)
        check("pick_stream: çoklu ekranda kırpmasız istek reddedilir", False)
    except ValueError:
        check("pick_stream: çoklu ekranda kırpmasız istek reddedilir", True)

# ---------------------------------------------- uzun metin + pano + servis çıkışı
sent = []
with mock.patch.object(pi, "call", lambda line: sent.append(line) or ""):
    pi.type_text("a" * (pi.TYPE_CHUNK * 2 + 5))
check("uzun metin parçalara bölünür (istemci zaman aşımı yok)",
      [len(json.loads(x[5:])) for x in sent] == [pi.TYPE_CHUNK, pi.TYPE_CHUNK, 5], str(len(sent)))

cleared = []
with mock.patch.object(pi, "call", lambda line: ""), \
        mock.patch.object(pi, "_clipboard_get", lambda: None), \
        mock.patch.object(pi, "_clipboard_set", lambda data: True), \
        mock.patch.object(pi, "_clipboard_clear", lambda: cleared.append(1)), \
        mock.patch.object(pi.time, "sleep", lambda s: None):
    pi.type_text("şifre€")
check("pano boştuysa yapıştırılan metin panoda bırakılmaz", cleared == [1])


class _DeadProc:
    def poll(self):
        return 2


with tempfile.TemporaryDirectory() as tmp, \
        mock.patch.object(pi, "RUNTIME", tmp), \
        mock.patch.object(pi, "SOCK", os.path.join(tmp, "s.sock")), \
        mock.patch.object(pi, "running", lambda: False), \
        mock.patch("subprocess.Popen", lambda *a, **k: _DeadProc()):
    import time as _t
    t0 = _t.monotonic()
    try:
        pi.ensure(wait=30)
        check("servis çökerse ensure hemen hata verir", False)
    except RuntimeError:
        check("servis çökerse ensure hemen hata verir (30 sn beklemez)", _t.monotonic() - t0 < 2,
              f"{_t.monotonic() - t0:.1f}s")

# ---------------------------------------------- SEQ, FRAME_AFTER ve Grabber teardown
import threading  # noqa: E402
import types  # noqa: E402


class _SeqGrab:
    def __init__(self, seq=3, changed=True):
        self.seq = seq
        self.changed = changed

    def current_seq(self, node):
        return self.seq if node == 1 else 0

    def frame(self, path, crop=None, stream=None):
        return FakeGrab().frame(path, crop=crop, stream=stream)

    def frame_after(self, path, after_seq=0, wait_ms=0, crop=None, stream=None):
        res = FakeGrab().frame(path, crop=crop, stream=stream)
        return res, self.seq, self.changed

    def stop(self):
        pass


with tempfile.TemporaryDirectory() as tmp:
    d = pi.Daemon.__new__(pi.Daemon)
    d.p, d.last, d.grab = FakePortal(), (0.0, 0.0), _SeqGrab(seq=7, changed=True)
    seq_reply = d.handle("SEQ")
    check("SEQ komutu düğüm→sıra haritası döndürür",
          seq_reply.startswith("OK ") and json.loads(seq_reply[3:])["seqs"] == {"1": 7}, seq_reply)
    with mock.patch.object(pi, "send", lambda line, timeout=2.0: d.handle(line)):
        check("current_seqs() int anahtarlı sözlük döner", pi.current_seqs() == {1: 7}, str(pi.current_seqs()))

    raw = os.path.join(tmp, "fa.raw")
    reply_uncrop = d.handle(f"FRAME_AFTER {json.dumps(raw)} 6 50")
    check("FRAME_AFTER kırpmasız yanıt biçimi",
          reply_uncrop == f"OK {W} {H} {STRIDE} BGRA 100 0 2 1 SEQ 7 CHANGED 1", reply_uncrop)
    reply_crop = d.handle(f"FRAME_AFTER {json.dumps(raw)} 6 50 100.5 0 0.5 1")
    check("FRAME_AFTER kırpmalı yanıt biçimi",
          reply_crop == "OK 1 2 4 BGRA 100 0 2 1 1 0 4 2 SEQ 7 CHANGED 1", reply_crop)

    with mock.patch.object(pi, "RUNTIME", tmp), \
            mock.patch.object(pi, "send", lambda line: d.handle(line)):
        ex = pi.frame_image_ex(after_seq=6, wait_ms=50)
        check("frame_image_ex taze kare (12 token kırpmasız ayrımı doğru)",
              ex["img"].size == (W, H) and ex["origin"] == (100, 0)
              and ex["scale_x"] == 2.0 and ex["scale_y"] == 2.0
              and ex["seq"] == 7 and ex["changed"] is True, str(ex))
        exc = pi.frame_image_ex(crop=(100.5, 0, 0.5, 1), after_seq=6, wait_ms=50)
        check("frame_image_ex kırpmalı kesirli orijin",
              exc["img"].size == (1, 2) and exc["origin"] == (100.5, 0.0)
              and exc["seq"] == 7 and exc["changed"] is True, str(exc))

    # durağan zaman aşımı → changed=False (hata değil)
    d.grab = _SeqGrab(seq=7, changed=False)
    with mock.patch.object(pi, "RUNTIME", tmp), \
            mock.patch.object(pi, "send", lambda line: d.handle(line)):
        ex_st = pi.frame_image_ex(after_seq=7, wait_ms=10)
        check("frame_image_ex durağan zaman aşımı changed=False döner",
              ex_st["img"].size == (W, H) and ex_st["seq"] == 7 and ex_st["changed"] is False, str(ex_st))

    # eski daemon FRAME_AFTER bilmez → FRAME'e şeffaf dönüş
    def _old_daemon(line):
        if line.startswith("FRAME_AFTER "):
            return "ERR bilinmeyen komut: FRAME_AFTER"
        return d.handle(line)

    with mock.patch.object(pi, "RUNTIME", tmp), \
            mock.patch.object(pi, "send", _old_daemon):
        ex_fb = pi.frame_image_ex(after_seq=1, wait_ms=20)
        check("eski daemon FRAME_AFTER fallback → FRAME",
              ex_fb["img"].size == (W, H) and ex_fb["origin"] == (100, 0)
              and ex_fb["seq"] == 0 and ex_fb["changed"] is False, str(ex_fb))

    # MutterSession için SEQ boş sözlük döner
    dm = pi.Daemon.__new__(pi.Daemon)
    mp = object.__new__(pi.MutterSession)
    mp.streams = [{"node": "DP-1", "x": 0, "y": 0, "w": 1920, "h": 1080}]
    dm.p, dm.last, dm.grab = mp, (0.0, 0.0), _SeqGrab(seq=9)
    mseq = dm.handle("SEQ")
    check("MutterSession SEQ boş seqs döner", json.loads(mseq[3:])["seqs"] == {}, mseq)

    # Grabber: boş (imleç-only) buffer atlanır, yeni kare + teardown kilitlenmez
    g = pi.Grabber(FakePortal())

    class _FakeBuf:
        def __init__(self, size, pts=1234):
            self._size = size
            self.pts = pts

        def get_size(self):
            return self._size

    class _FakeSample:
        def __init__(self, size, pts=1234):
            self._buf = _FakeBuf(size, pts)

        def get_buffer(self):
            return self._buf

    class _FakeSink:
        def __init__(self, sample):
            self._sample = sample

        def emit(self, _sig):
            return self._sample

        def get_property(self, _name):
            return None

    class _FakeBus:
        def pop_filtered(self, _mask):
            return None

    lock_free_in_set_state = []

    class _FakePipe:
        def get_bus(self):
            return _FakeBus()

        def set_state(self, _state):
            # _cond tutuluyorsa acquire(False) başarısız olur!
            got_lock = g._cond.acquire(blocking=False)
            lock_free_in_set_state.append(got_lock)
            if got_lock:
                g._cond.release()
            return 1

    import types as _types
    fake_gst = _types.SimpleNamespace(
        init=lambda _a: None,
        parse_launch=lambda _s: fake_pipe_restart,
        State=_types.SimpleNamespace(PLAYING=4, NULL=1),
        StateChangeReturn=_types.SimpleNamespace(FAILURE=0),
        FlowReturn=_types.SimpleNamespace(OK=0),
        MessageType=_types.SimpleNamespace(ERROR=2),
        CLOCK_TIME_NONE=-1,
    )
    fake_gi = _types.SimpleNamespace(require_version=lambda *_a: None)
    fake_gi_repo = _types.SimpleNamespace(Gst=fake_gst, GLib=_types.SimpleNamespace(timeout_add_seconds=lambda *_a: 1))

    with mock.patch.dict(sys.modules, {"gi": fake_gi, "gi.repository": fake_gi_repo}):
        g._on_new_sample(_FakeSink(_FakeSample(0)), 1)
        check("Grabber boş buffer (imleç-only) atlar", g.current_seq(1) == 0)
        g._on_new_sample(_FakeSink(_FakeSample(16, pts=55)), 1)
        check("Grabber geçerli kare sıra numarasını artırır", g.current_seq(1) == 1)

        saved_calls = []
        g._save = lambda sample, path, crop=None, stream=None: (saved_calls.append(sample), (W, H, STRIDE, "BGRA"))[1]
        g.pipes[1] = (_FakePipe(), _FakeSink(None))

        # taze kare wait_ms=0 ile hemen döner
        res_fresh = g.frame_after(os.path.join(tmp, "g1.raw"), after_seq=0, wait_ms=0, stream=FakePortal.streams[0])
        check("Grabber frame_after taze kareyi döner", res_fresh[1] == 1 and res_fresh[2] is True, str(res_fresh))

        # durağan zaman aşımı hata fırlatmaz, changed=False döner
        res_timeout = g.frame_after(os.path.join(tmp, "g2.raw"), after_seq=1, wait_ms=20, stream=FakePortal.streams[0])
        check("Grabber frame_after durağan timeout changed=False", res_timeout[1] == 1 and res_timeout[2] is False, str(res_timeout))

        # teardown bekleyen thread'i anında uyandırır ve set_state sırasında _cond tutulmaz
        wait_done = {}

        def _waiter():
            import time as _t
            t0 = _t.monotonic()
            try:
                r = g.frame_after(os.path.join(tmp, "g3.raw"), after_seq=1, wait_ms=5000, stream=FakePortal.streams[0])
                wait_done["res"] = r
            except Exception as e:
                wait_done["err"] = e
            wait_done["dt"] = _t.monotonic() - t0

        th = threading.Thread(target=_waiter)
        th.start()
        import time as _t
        _t.sleep(0.05)
        g.stop(1)
        th.join(timeout=2.0)
        check("Grabber teardown bekleyeni kilitlenmeden uyandırır",
              not th.is_alive() and wait_done.get("dt", 99) < 1.0 and lock_free_in_set_state == [True],
              f"alive={th.is_alive()} dt={wait_done.get('dt')} lock_free={lock_free_in_set_state}")

        # Grabber._start clears stale _latest[node] across pipe restart
        g2 = pi.Grabber(FakePortal())
        g2._latest[1] = (1, 99, 1000, 1.0, object())
        fake_sink_restart = _FakeSink(None)
        fake_sink_restart.connect = lambda *_a: None
        fake_pipe_restart = _FakePipe()
        fake_pipe_restart.get_by_name = lambda _n: fake_sink_restart
        g2.p.sc = _types.SimpleNamespace(OpenPipeWireRemote=lambda *_a: _types.SimpleNamespace(take=lambda: 7))
        g2.p.dbus = _types.SimpleNamespace(ObjectPath=lambda p: p)
        g2.p.session = "/s"
        g2._start(1)
        check("Grabber._start yeniden başlatmada eski _latest[node] kaydını temizler", 1 not in g2._latest)

    # frame_image_ex accepts per-node after_seq dict and returns seqs map
    sent_fa = []
    ms_screens = [
        {"node": 10, "x": 0, "y": 0, "w": 2, "h": 1},
        {"node": 11, "x": 2, "y": 0, "w": 3, "h": 2},
    ]

    def _multi_send(line):
        if line == "STATUS":
            return "OK " + json.dumps({"screens": ms_screens})
        sent_fa.append(line)
        parts = line.split()
        raw_path = json.loads(parts[1])
        node_seq = 501 if parts[4] == "0" else 21
        w, h = (2, 1) if parts[4] == "0" else (3, 2)
        with open(raw_path, "wb") as f:
            f.write(bytes([0, 0, 255, 0]) * (w * h))
        return f"OK {w} {h} {w * 4} BGRA {parts[4]} 0 {w} {h} 0 0 {w} {h} SEQ {node_seq} CHANGED 1"

    with mock.patch.object(pi, "RUNTIME", tmp), mock.patch.object(pi, "send", _multi_send):
        ex_dict = pi.frame_image_ex(after_seq={10: 500, 11: 20}, wait_ms=50)
    check("frame_image_ex düğüm başına after_seq sözlüğünü gönderir ve seqs döner",
          any(" 500 50 " in ln for ln in sent_fa)
          and any(" 20 50 " in ln for ln in sent_fa)
          and ex_dict.get("seqs") == {10: 501, 11: 21},
          f"sent={sent_fa} seqs={ex_dict.get('seqs')}")

ok = sum(1 for _, o in results if o)
print(f"KARE: {ok} geçti, {len(results) - ok} başarısız")
sys.exit(0 if ok == len(results) else 1)
