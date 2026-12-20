#!/usr/bin/env python3
"""Portal mutlak hareketi ve KWin kenar bariyeri — saf mantık.

KWin (Plasma 6) monitörler arasında kenar bariyeri uygular (varsayılan 100 px):
portalın mutlak hareketi bir yol gibi işlenir, monitör sınırını geçerken bariyer
kadar mesafe yutulur. Gerçek ölçüm (DP-4 → DP-1): hedef 98 px sola düştü; kenara
38 px uzaklıktaki hedefe hiç geçilemedi. Bu test bariyeri taklit eden sahte bir
compositor kullanır; gerçek giriş göndermez."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "core"))

from computer_use_linux import portal_input as pi  # noqa: E402

results: list[tuple[str, bool]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok))
    print(("  ✓ " if ok else "  ✗ ") + name + (f" — {detail}" if detail else ""))


# Ömer'in düzeni: dikey HDMI solda, iki 1920x1080 yan yana
OUTPUTS = [
    {"node": 204, "x": 0, "y": 0, "w": 1080, "h": 1920},
    {"node": 98, "x": 1080, "y": 420, "w": 1920, "h": 1080},
    {"node": 206, "x": 3000, "y": 420, "w": 1920, "h": 1080},
]
BARRIER = 100


class FakeKWin:
    """Bariyerli compositor: yatay monitör geçişinde BARRIER px yutar; hedef
    kenara BARRIER'dan yakınsa imleç eski monitörün kenarında kalır."""

    def __init__(self, pos):
        self.pos = pos

    @staticmethod
    def out_at(x, y):
        return next((o for o in OUTPUTS if o["x"] <= x < o["x"] + o["w"]
                     and o["y"] <= y < o["y"] + o["h"]), None)

    def motion_abs(self, node, lx, ly):
        o = next(o for o in OUTPUTS if o["node"] == node)
        tx, ty = o["x"] + lx, o["y"] + ly
        cur = self.out_at(*self.pos)
        if cur is None or cur is o:
            self.pos = (tx, ty)
            return
        if tx >= self.pos[0]:                     # sağa geçiş: kenar = hedef monitörün solu
            edge = o["x"]
            past = tx - edge
            self.pos = (edge + past - BARRIER, ty) if past > BARRIER else (edge - 1, ty)
        else:                                     # sola geçiş: kenar = hedef monitörün sağı
            edge = o["x"] + o["w"]
            past = edge - tx
            self.pos = (edge - past + BARRIER, ty) if past > BARRIER else (edge, ty)


class FakeRD:
    def __init__(self, kwin):
        self.kwin = kwin
        self.calls = []

    def NotifyPointerMotionAbsolute(self, _sess, _opts, node, lx, ly):
        self.calls.append((int(node), float(lx), float(ly)))
        self.kwin.motion_abs(int(node), float(lx), float(ly))

    def NotifyPointerButton(self, _sess, _opts, _btn, state):
        if int(state):
            self.calls.append(("press", self.kwin.pos))


class FakeDBus:
    ObjectPath = staticmethod(lambda p: p)
    UInt32 = staticmethod(int)
    Int32 = staticmethod(int)


def session(start):
    s = object.__new__(pi.PortalSession)
    s.dbus = FakeDBus
    s.session = "/s"
    s.streams = [dict(o, sx=1.0, sy=1.0) for o in OUTPUTS]
    s._pos = None
    s._held = set()
    kw = FakeKWin(start)
    s.rd = FakeRD(kw)
    return s, kw


# --- düzeltme öncesi davranışın yeniden üretimi (tek gönderim)
s, kw = session((2000, 800))
o, lx, ly = s._stream_for(3410, 759)
s._motion(o, lx, ly)
check("bariyer taklidi: tek gönderim 100 px kısa düşer (gerçek ölçüm 98 px)",
      kw.pos == (3310, 759), str(kw.pos))

# --- DP-4 → DP-1, kenardan uzak hedef
s, kw = session((2000, 800))
s.move(3410, 759, origin=(2000, 800))
check("monitör geçişi: uzak hedefe tam isabet", kw.pos == (3410, 759), str(kw.pos))

# --- DP-4 → DP-1, kenara 30 px (eskiden monitör hiç değişmiyordu)
s, kw = session((2000, 800))
s.move(3030, 900, origin=(2000, 800))
check("monitör geçişi: kenara yakın hedefe tam isabet", kw.pos == (3030, 900), str(kw.pos))

# --- DP-1 → DP-4, sola geçiş
s, kw = session((4500, 800))
s.move(2950, 1100, origin=(4500, 800))
check("sola monitör geçişi: kenara yakın hedefe tam isabet", kw.pos == (2950, 1100), str(kw.pos))

# --- DP-4 → dikey HDMI
s, kw = session((2000, 800))
s.move(500, 900, origin=(2000, 800))
check("yatay → dikey monitör: tam isabet", kw.pos == (500, 900), str(kw.pos))

# --- aynı monitör içinde ara durak yok
s, kw = session((3200, 800))
s.move(4010, 960, origin=(3200, 800))
check("aynı monitör: tek gönderim, ara durak yok", len(s.rd.calls) == 1 and kw.pos == (4010, 960),
      f"calls={s.rd.calls} pos={kw.pos}")

# --- origin verilmezse son gönderilen konum kullanılır
s, kw = session((2000, 800))
s.move(2500, 800)                     # konum bilinmiyor: ara durakla gider
s.rd.calls.clear()
s.move(2600, 900)                     # şimdi aynı monitör: tek gönderim
check("origin yoksa son gönderilen konumla monitör geçişi sezilir",
      len(s.rd.calls) == 1 and kw.pos == (2600, 900), f"calls={s.rd.calls} pos={kw.pos}")

# --- tuş basılıyken (sürükleme) ara durak yok: yol bozulmaz
s, kw = session((2000, 800))
s._held.add("left")
s.move(3410, 759, origin=(2000, 800))
mid = [c for c in s.rd.calls if (c[1], c[2]) == (960.0, 540.0)]
check("sürüklemede monitör ortasına ara durak yapılmaz", not mid, str(s.rd.calls))
check("sürüklemede hedef ikinci kez gönderilir (uzak hedef tam isabet)", kw.pos == (3410, 759), str(kw.pos))

# --- button() basılı tuşları izler
s, kw = session((2000, 800))
s.button("left", True)
held_after_down = set(s._held)
s.button("left", False)
check("button() basılı tuş kümesini günceller", held_after_down == {"left"} and not s._held,
      f"{held_after_down} → {s._held}")

# --- daemon CLICK kullanıcının imlecini origin olarak geçirir
s, kw = session((2000, 800))
d = object.__new__(pi.Daemon)
d.p = s
d.last = (0.0, 0.0)
pi.Daemon.GAP = 0.0
reply = d.handle("CLICK 3030 900 left 1 2000 800")
check("daemon CLICK: monitör geçişi + geri koyma", reply == "OK" and kw.pos == (2000, 800),
      f"reply={reply} pos={kw.pos}")
check("daemon CLICK: tuş tam hedefte basıldı", ("press", (3030, 900)) in s.rd.calls, str(s.rd.calls))


# ------------------------------------------------ çoklu ekran kalibrasyonu
import types  # noqa: E402

def calib_session(cursor_seq):
    """KDE portalı konum göndermez: üç yayın +0+0. cursor_seq: kalibrasyonda
    kwin.cursor_pos() dönüşleri (oyun imleci kilitliyse hep aynı nokta)."""
    s = object.__new__(pi.PortalSession)
    s.dbus = FakeDBus
    s.session = "/s"
    s.streams = [{"node": o["node"], "x": 0, "y": 0, "w": o["w"], "h": o["h"], "sx": 1.0, "sy": 1.0}
                 for o in OUTPUTS]
    s._pos = None
    s._held = set()
    s.rd = FakeRD(FakeKWin((500, 900)))
    seq = list(cursor_seq)
    fake = types.SimpleNamespace(
        screens=lambda: [dict(o, name=n) for o, n in zip(OUTPUTS, ("HDMI-A-2", "DP-4", "DP-1"))],
        cursor_pos=lambda: seq.pop(0) if len(seq) > 1 else seq[0])
    return s, fake


def run_calib(s, fake):
    real = sys.modules.get("computer_use_linux.kwin")
    sys.modules["computer_use_linux.kwin"] = fake
    pkg = sys.modules["computer_use_linux"]
    old = getattr(pkg, "kwin", None)
    pkg.kwin = fake
    try:
        s._place_streams()
    finally:
        if real is not None:
            sys.modules["computer_use_linux.kwin"] = real
        if old is not None:
            pkg.kwin = old
    return {st["node"]: (st.get("output"), st["x"], st["y"]) for st in s.streams}


# imleç kilitli (odakta oyun): ölçüm hep aynı yeri gösterir — ilk yayın
# eşlenir, ikincisi eskiden +0+0'da kalırdı; artık elemeyle tamamlanır
s, fake = calib_session([(1500, 900)])
got = run_calib(s, fake)
check("kalibrasyon: imleç kilitliyken kalan yayın elemeyle eşlenir",
      got.get(206) == ("DP-1", 3000, 420) and got.get(98) == ("DP-4", 1080, 420)
      and got.get(204) == ("HDMI-A-2", 0, 0), str(got))

# ilk ölçüm boşa düşer, yeniden denemede tutar
s, fake = calib_session([(500, 900), (-5, -5), (-5, -5), (2000, 900), (4000, 900)])  # ilki ev konumu
got = run_calib(s, fake)
check("kalibrasyon: boşa düşen ölçüm yeniden denenir",
      got.get(98) == ("DP-4", 1080, 420) and got.get(206) == ("DP-1", 3000, 420), str(got))

# ---------------------------------- kısmi/çift position → _place_streams()
for label, raw_streams in (
    ("kısmi position", [(1, {"position": (0, 0), "size": (1080, 1920)}), (2, {"size": (1920, 1080)})]),
    ("çift position", [(1, {"position": (0, 0), "size": (1080, 1920)}), (2, {"position": (0, 0), "size": (1920, 1080)})]),
):
    sp = object.__new__(pi.PortalSession)
    sp.dbus = types.SimpleNamespace(
        ObjectPath=lambda p: p, UInt32=int, Int32=int, String=str, Boolean=bool
    )
    sp.props = types.SimpleNamespace(Get=lambda *_a: 2)
    sp.rd = types.SimpleNamespace(CreateSession=object(), SelectDevices=object(), Start=object())
    sp.sc = types.SimpleNamespace(SelectSources=object())
    sp.streams = []
    sp._last_refresh = 0.0
    placed = []
    sp._place_streams = lambda: placed.append(1)

    def _fake_req(call, *_a, _raw=raw_streams, **_kw):
        if call is sp.rd.CreateSession:
            return {"session_handle": "/s"}
        if call is sp.rd.Start:
            return {"devices": 3, "streams": _raw}
        return {}

    sp._request = _fake_req
    sp.start()
    check(f"start(): {label} → _place_streams() tetiklenir", placed == [1], str(placed))

# ---------------------------------- refresh_streams() + _stream_for() yeniden okuma
sr = object.__new__(pi.PortalSession)
sr.dbus = FakeDBus
sr.session = "/s"
sr._last_refresh = 0.0
sr.streams = [
    {"node": 204, "output": "HDMI-A-2", "x": 0, "y": 0, "w": 1080, "h": 1920, "sx": 1.0, "sy": 1.0},
    {"node": 98, "output": "DP-4", "x": 1080, "y": 420, "w": 1920, "h": 1080, "sx": 2.0, "sy": 2.0},
]
updated_outs = [
    {"name": "HDMI-A-2", "x": 0, "y": 0, "w": 1080, "h": 1920, "scale": 1.0},
    {"name": "DP-4", "x": 1080, "y": 0, "w": 2560, "h": 1440, "scale": 1.5},
]
fake_kw = types.SimpleNamespace(screens=lambda: list(updated_outs))
real_kw = sys.modules.get("computer_use_linux.kwin")
pkg = sys.modules["computer_use_linux"]
old_kw = getattr(pkg, "kwin", None)
sys.modules["computer_use_linux.kwin"] = fake_kw
pkg.kwin = fake_kw
try:
    changed = sr.refresh_streams(force=True)
    dp4 = sr.streams[1]
    check("refresh_streams() konumu, boyutu ve ölçeği günceller",
          changed and (dp4["x"], dp4["y"], dp4["w"], dp4["h"]) == (1080, 0, 2560, 1440)
          and abs(dp4["sx"] - 1.5) < 1e-6 and abs(dp4["sy"] - 1.5) < 1e-6, str(dp4))
    # throttle: 2.0s dolmadan force=False çağrı atlanır
    updated_outs[1] = {"name": "DP-4", "x": 2000, "y": 0, "w": 2560, "h": 1440, "scale": 1.5}
    check("refresh_streams(force=False) throttle uygular", sr.refresh_streams(force=False) is False)
    # _stream_for() nokta dışarıdaysa force=True ile bir kez yeniler ve bulur
    st, lx, ly = sr._stream_for(4000, 100)
    check("_stream_for() kaçırmada refresh_streams(force=True) ile toparlar",
          st["node"] == 98 and abs(lx - 3000.0) < 1e-6, f"{st['node']} {lx} {ly}")
finally:
    if real_kw is not None:
        sys.modules["computer_use_linux.kwin"] = real_kw
    if old_kw is not None:
        pkg.kwin = old_kw

# ---------------------------------- kesirli CLICK HDMI-A-2 sınırında kalır (1079.60 ≠ 1080)
s, kw = session((500, 500))
d = object.__new__(pi.Daemon)
d.p = s
d.last = (0.0, 0.0)
pi.Daemon.GAP = 0.0
reply = d.handle("CLICK 1079.60 100.00 left 1")
check("kesirli CLICK 1079.60 HDMI-A-2'de kalır (1080 ölü bölgeye yuvarlanmaz)",
      reply == "OK" and (204, 1079.6, 100.0) in s.rd.calls
      and ("press", (1079.6, 100.0)) in s.rd.calls
      and all(c[0] == 204 for c in s.rd.calls if c[0] != "press")
      and kw.pos == (1079.6, 100.0),
      f"reply={reply} calls={s.rd.calls} pos={kw.pos}")

from computer_use_linux.platforms.linux import LinuxDesktop  # noqa: E402
desk = object.__new__(LinuxDesktop)
sent_cmds = []
desk._mouse = lambda: "portal"
desk._portal = lambda line: sent_cmds.append(line) or ""
desk.click(1079.6, 100.0)
desk.click_and_return(1079.6, 100.0, back=(500.25, 200.5))
check("LinuxDesktop.click kesirli koordinatı korur",
      sent_cmds == ["CLICK 1079.60 100.00 left 1", "CLICK 1079.60 100.00 left 1 500.25 200.50"],
      str(sent_cmds))

ok = sum(1 for _, o in results if o)
print(f"PORTAL BARİYER: {ok} geçti, {len(results) - ok} başarısız")
sys.exit(0 if ok == len(results) else 1)
