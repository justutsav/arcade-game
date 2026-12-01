#!/usr/bin/env python3
"""LAN play end to end (CONTRACT.md 8): real server, real browser pages, the computer riding every bike.

Run:  python3 server/test_lan_play.py
Starts server/server.js on a free port, opens pages of demo/index.html?lan=1&autoplay=1 in one headless Chromium,
and checks the lobby, a full 3-player race (remote and AI positions, finish, results, back to the lobby), a late
joiner, and players leaving mid-race. Prints the measured numbers. Exit code 0 when every check passes.
Needs playwright for python with chromium. Takes about 3 minutes.
"""
import bisect
import json
import os
import statistics
import sys
import time

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_server import Server  # noqa: E402  (same start/stop helper as the server tests)

RIDERS = [("Ada", "r2"), ("Bo", "r4"), ("Cy", "player")]  # (name, skin); the first one hosts
COURSE = "aurora-pass"  # the shortest course (6445 m, computed with Track.expand)
SAMPLE_MS = 100

# Every page logs its riders every SAMPLE_MS against the shared wall clock, so pages can be compared afterwards.
SAMPLER = """ms => { window.__log = []; setInterval(() => {
  const g = window.game;
  window.__log.push({ t: Date.now(), mode: g.mode, riders: g.riders.map(r => ({ kind: r.kind, name: r.name || null,
    ai: r.ai === undefined ? null : r.ai, z: r.z })) });
}, ms); }"""

failures = []


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what)
    if not ok:
        failures.append(what)


def stats(errs):
    return "n=%d min=%.2f median=%.2f max=%.2f m" % (len(errs), min(errs), statistics.median(errs), max(errs))


def series(log, pick):
    """[(t, z)] of the rider chosen by pick(rider) in samples where the page is racing."""
    out = []
    for s in log:
        if s["mode"] != "race":
            continue
        for r in s["riders"]:
            if pick(r):
                out.append((s["t"], r["z"]))
                break
    return out


def at(ser, t):
    """z interpolated at time t, or None outside the series or across a jump (AI riders re-enter ahead)."""
    ts = [p[0] for p in ser]
    i = bisect.bisect_left(ts, t)
    if i == 0 or i >= len(ser):
        return None
    (t0, z0), (t1, z1) = ser[i - 1], ser[i]
    if t1 - t0 > 3 * SAMPLE_MS or abs(z1 - z0) > 50:
        return None
    return z0 + (z1 - z0) * (t - t0) / (t1 - t0)


def compare(guest_log, true_ser, pick, settle_ms=500):
    """Errors between a rider as seen on a guest page and its true z, skipping samples near a jump."""
    errs = []
    jumps = [b[0] for a, b in zip(true_ser, true_ser[1:]) if abs(b[1] - a[1]) > 50]
    for t, z in series(guest_log, pick):
        if any(abs(t - j) < settle_ms for j in jumps):
            continue
        tz = at(true_ser, t)
        if tz is not None:
            errs.append(abs(z - tz))
    return errs


class Page:
    def __init__(self, browser, base, name, skin, init=None):
        self.name, self.skin, self.errors, self.frames = name, skin, [], []
        self.page = browser.new_page(viewport={"width": 640, "height": 480})
        if init:
            self.page.add_init_script(init)
        self.page.on("console", lambda m: m.type == "error" and self.errors.append("console: " + m.text))
        self.page.on("pageerror", lambda e: self.errors.append("pageerror: %s" % e))
        self.page.on("websocket", self._ws)
        self.page.goto(base + "/demo/index.html?lan=1&autoplay=1")
        self.page.wait_for_function("window.demo && window.demo.ready")

    def _ws(self, ws):
        ws.on("framesent", lambda p: self.frames.append((time.time(), "sent", len(p))))
        ws.on("framereceived", lambda p: self.frames.append((time.time(), "recv", len(p))))

    def join(self):
        self.page.click("#lan-name")
        self.page.keyboard.type(self.name)  # real key presses: the game's keys (P pauses) must not eat them
        self.page.click('#lan-skins button[data-skin="%s"]' % self.skin)
        self.page.click("#lan-join")

    def js(self, expr, arg=None):
        return self.page.evaluate(expr, arg)

    def riders(self, kind):
        return self.js("k => game.riders.filter(r => r.kind === k).map(r => ({name: r.name || null, skin: r.skin, "
                       "ai: r.ai === undefined ? null : r.ai, z: r.z}))", kind)

    def wait(self, expr, timeout=10):
        self.page.wait_for_function(expr, timeout=timeout * 1000)

    def results(self):
        return self.js("[...document.querySelectorAll('#lan-order tr')].map(tr => [...tr.cells].map(c => c.textContent))")


def rates(p, t0, t1):
    """Messages and bytes per second sent and received by one page between t0 and t1."""
    out = {}
    for d in ("sent", "recv"):
        f = [n for t, dd, n in p.frames if dd == d and t0 <= t < t1]
        out[d] = (len(f) / (t1 - t0), sum(f) / (t1 - t0))
    return out


def main():
    srv = Server({"TC_RESULTS_HOLD_MS": "4000"})
    base = "http://127.0.0.1:%d" % srv.port
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                fake_server(browser, base)
                if "--fake-only" not in sys.argv:
                    run(browser, base)
            finally:
                browser.close()
    finally:
        srv.stop()
    print("\n%d failure(s)" % len(failures))
    return 1 if failures else 0


# A stand-in for the server inside one page: the test plays the server's side message by message.
FAKE_WS = """(() => {
  window.__socks = [];
  window.WebSocket = class {
    constructor(url) { this.url = url; this.sent = []; this.readyState = 0; __socks.push(this);
      setTimeout(() => { if (this.readyState === 0) { this.readyState = 1; this.onopen && this.onopen(); } }, 0); }
    send(d) { this.sent.push(JSON.parse(d)); }
    close() { if (this.readyState !== 3) { this.readyState = 3; setTimeout(() => this.onclose && this.onclose({}), 0); } }
  };
  window.__ws = () => __socks[__socks.length - 1];
  window.__srv = m => __ws().onmessage({ data: JSON.stringify(m) });
})()"""

STATUS = "document.getElementById('lan-status').textContent"
COUNT = "k => game.riders.filter(r => r.kind === k && r.ai !== undefined).length"


def pl(i, name, skin, host=False):
    return {"id": i, "name": name, "skin": skin, "ready": False, "host": host}


def fake_server(browser, base):
    """Play-test defects D1-D9, each driven through a fake server so it runs in seconds."""
    p = Page(browser, base, "Ben", "player", FAKE_WS)
    srv = lambda m: p.js("m => __srv(m)", m)  # noqa: E731

    # D7: characters the server would strip are refused before connecting.
    p.page.click("#lan-name")
    p.page.keyboard.type("<b>x</b>")
    p.page.click("#lan-join")
    check(p.js(STATUS) == "Letters, digits, spaces, - and _ only." and p.js("__socks.length") == 0,
          "D7 name '<b>x</b>' refused with a message: %r" % p.js(STATUS))
    p.page.fill("#lan-name", "Ben")

    # D6: the rider asked for was taken in the meantime; the server gave another one and the page says so.
    p.page.click('#lan-skins button[data-skin="r3"]')
    p.page.click("#lan-join")
    p.wait("__socks.length > 0 && __ws().sent.length === 1")
    srv({"t": "welcome", "id": 2, "host": False})
    three = [pl(1, "Ann", "r3", True), pl(2, "Ben", "player"), pl(3, "Cy", "r1")]
    srv({"t": "lobby", "phase": "lobby", "course": None, "players": three})
    check(p.js(STATUS).startswith("That rider was taken: you ride "), "D6 told the rider was taken: %r" % p.js(STATUS))

    # D8: with 7 players the host sees Ready and Start without scrolling a 640x480 window.
    seven = [pl(2, "Ben", "player", True)] + [pl(i, "WWWWWWWWWWWW", s) for i, s in zip(range(3, 9), ["r1", "r2", "r3", "r4", "r5", "r6"])]
    srv({"t": "lobby", "phase": "lobby", "course": None, "players": seven})
    fold = p.js("['lan-ready', 'lan-start'].map(id => Math.round(document.getElementById(id).getBoundingClientRect().bottom))")
    check(max(fold) <= 480, "D8 Ready and Start above the fold of 480 px: bottoms %s" % fold)
    srv({"t": "lobby", "phase": "lobby", "course": None, "players": three})

    # D2: the host leaves during the countdown; the new host still has the AI traffic.
    srv({"t": "countdown", "course": COURSE, "seed": 4242, "start_in_ms": 3000})
    srv({"t": "lobby", "phase": "countdown", "course": COURSE, "players": three})
    n_ai = p.js(COUNT, "remote")
    check(n_ai > 0 and p.js(COUNT, "ai") == 0, "D2 guest holds %d AI riders from the seed at the countdown" % n_ai)
    srv({"t": "left", "id": 1})
    srv({"t": "host", "id": 2})
    check(n_ai > 0 and p.js(COUNT, "ai") == n_ai, "D2 new host simulates them: %d ai" % p.js(COUNT, "ai"))
    p.wait("game.mode === 'race'", 6)
    z0 = p.js("game.riders.filter(r => r.kind === 'ai').reduce((a, r) => a + r.z, 0)")
    time.sleep(1)
    z1 = p.js("game.riders.filter(r => r.kind === 'ai').reduce((a, r) => a + r.z, 0)")
    check(z1 - z0 > 50 * n_ai, "D2 the AI ride: %.0f m in 1 s over %d riders" % (z1 - z0, n_ai))

    # D9: a player whose messages stop is not moved on for ever.
    srv({"t": "state", "id": 3, "z": p.js("game.local.z"), "x": 1, "v": 30, "lean": 0, "brake": 0})
    cy = "game.riders.find(r => r.name === 'Cy').z"
    time.sleep(1)
    za = p.js(cy)
    time.sleep(0.5)
    zb = p.js(cy)
    check(zb - za < 0.5, "D9 silent rider stops: moved %.2f m between 1.0 and 1.5 s without messages" % (zb - za))

    # D4: name tags only near, and never on top of each other. The riders keep the local rider's speed: running into a
    # standing rider at 80 km/h or more is a crash now (CONTRACT.md 7), which would carry the camera past them.
    p.js("""() => { const L = game.local;
      const add = (dz, x, name) => game.riders.push({ skin: 'r2', kind: 'remote', z: L.z + dz, x, v: L.v, lean: 0,
        brake: false, name, tz: L.z + dz, tx: x });
      [-2.1, -0.7, 0.7, 2.1].forEach((x, k) => add(4, x, 'GRID' + k + 'XX'));
      [80, 120, 200].forEach(dz => add(dz, 0, 'FAR' + dz)); }""")
    time.sleep(0.3)
    tags = p.js("window.Render.tags ? Render.tags.slice() : null")
    ok = bool(tags) and all(t["depth"] <= 60 for t in tags) and not any(
        a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]
        for k, a in enumerate(tags) for b in tags[k + 1:])
    check(ok, "D4 name tags near only and not overlapping: %s" % (tags and [(t["name"], round(t["depth"])) for t in tags]))

    # D3: time up sends a finish without a time, so the server can end the race.
    p.js("game.timer = 0.05")
    p.wait("game.mode === 'timeup'", 3)
    p.wait("__ws().sent.some(m => m.t === 'finish')", 2)
    fin = p.js("__ws().sent.filter(m => m.t === 'finish')")
    check(fin == [{"t": "finish", "time": None}], "D3 time up sends %s" % fin)

    # D5: a rider who did not finish gets no place number.
    srv({"t": "results", "order": [{"id": 3, "name": "Cy", "time": 90.5}, {"id": 2, "name": "Ben", "time": None}]})
    rows = p.results()
    check([r[0] for r in rows] == ["1", "-"], "D5 places %s" % rows)

    # D1: the 8th player who waited through a race and then finds the room full can retry.
    h = Page(browser, base, "Hal", "r1", FAKE_WS)
    h.page.fill("#lan-name", "Hal")
    h.page.click("#lan-join")
    h.wait("__socks.length === 1 && __ws().sent.length === 1")
    h.js("() => __srv({ t: 'error', msg: 'race in progress: join after the results' })")
    h.wait(STATUS + ".startsWith('A race is on')")
    h.wait("__socks.length === 2 && __ws().sent.length === 1", 5)  # knocks again by itself
    h.js("() => __srv({ t: 'error', msg: 'room full' })")
    st = h.js("[document.getElementById('lan-joinrow').hidden, document.getElementById('lan-name').disabled, "
              + STATUS + "]")
    check(st[:2] == [False, False], "D1 after 'room full' the Retry row is back: hidden/disabled %s, %r" % (st[:2], st[2]))

    for q in (p, h):
        check(not q.errors, "%s (fake server): no page errors %s" % (q.name, q.errors))
        q.page.close()


def run(browser, base):
    pages = [Page(browser, base, n, s) for n, s in RIDERS]
    A, B, C = pages
    for p in pages:
        p.join()
        p.wait("!document.getElementById('lan-room').hidden")
    for p in pages:
        p.wait("document.querySelectorAll('#lan-players li').length === 3")

    # Lobby: everyone lists the others with their names and riders; skins held by others are disabled.
    names = {s: p.js("s => document.querySelector(`#lan-skins button[data-skin='${s}']`).textContent.split(' (')[0]", s)
             for p in pages[:1] for s in [x[1] for x in RIDERS]}
    for p in pages:
        items = p.js("[...document.querySelectorAll('#lan-players li')].map(li => li.textContent)")
        for q in pages:
            check(any(q.name in it and names[q.skin] in it for it in items),
                  "%s's lobby lists %s riding %s" % (p.name, q.name, names[q.skin]))
        taken = p.js("[...document.querySelectorAll('#lan-skins button:disabled')].map(b => b.dataset.skin)")
        check(sorted(taken) == sorted(q.skin for q in pages if q is not p), "%s: others' skins disabled %s" % (p.name, taken))
    check(A.js("!document.getElementById('lan-host').hidden") and B.js("document.getElementById('lan-host').hidden"),
          "only the host sees the course choice and Start")

    # Race 1.
    A.page.select_option("#lan-course", COURSE)
    A.page.click("#lan-start")
    for p in pages:
        p.wait("game.mode === 'countdown'")
        p.js(SAMPLER, SAMPLE_MS)
    for p in pages:
        p.wait("game.mode === 'race'", 6)
    t_race = time.time()
    check(all(p.js("game.course.track.id") == COURSE for p in pages), "every page rides " + COURSE)
    for p in pages:
        rem = p.riders("remote")
        want = sorted((q.name, q.skin) for q in pages if q is not p)
        got = sorted((r["name"], r["skin"]) for r in rem if r["name"])
        check(got == want, "%s shows the other two as remote riders %s" % (p.name, got))
        check(p.riders("local")[0]["skin"] == p.skin, "%s rides its own skin %s" % (p.name, p.skin))
    n_ai = len(A.riders("ai"))
    check(n_ai > 0 and all(len(p.riders("ai")) == 0 for p in (B, C)), "only the host simulates AI (%d riders)" % n_ai)

    # Crash (CONTRACT.md 8.2): C crashes; A and B see its crash value rise and draw its rider and bike as two sprites
    # (drawn once with the view moved to the crash, since the riders have spread out by then).
    time.sleep(1)
    C.js("demo.crash('thrown')")
    remote_c = "n => game.riders.find(o => o.kind === 'remote' && o.name === n)"
    crash_of = "n => ((%s)(n) || {}).crash || 0" % remote_c
    drawn = ("n => { const r = (%s)(n), v = Object.assign({}, game, { local: Object.assign({}, game.local, "
             "{ z: r.crash_z0 + 1, x: r.crash_x0 }) }); Render.draw(v); "
             "return Render.crashes.filter(c => c.skin === r.skin).map(c => c.part).sort(); }" % remote_c)
    for p in (A, B):
        p.page.wait_for_function("n => ((%s)(n) || {}).crash > 0" % remote_c, arg=C.name, timeout=3000)
        c0 = p.js(crash_of, C.name)
        time.sleep(0.5)
        c1 = p.js(crash_of, C.name)
        parts = p.js(drawn, C.name)
        check(0 < c0 < c1 and parts == ["bike", "rider"],
              "%s sees %s crash: crash %d -> %d in 0.5 s, sprites drawn %s" % (p.name, C.name, c0, c1, parts))

    # Late joiner: told to wait, joins by itself when the lobby returns.
    time.sleep(3)
    D = Page(browser, base, "Pip", "r1")
    D.join()
    D.wait("document.getElementById('lan-status').textContent.startsWith('A race is on')")
    check(True, "late joiner told that a race is on")

    for p in pages:
        p.wait("!document.getElementById('lan-results').hidden", 180)
    t_end = time.time()
    orders = [[row[1] for row in p.results()] for p in pages]
    times = [[row[2] for row in p.results()] for p in pages]
    print("results:", pages[0].results())
    check(all(o == orders[0] for o in orders) and sorted(orders[0]) == sorted(n for n, _ in RIDERS),
          "same results order on all pages: %s" % orders[0])
    check(all("did not finish" not in t for t in times[0]), "all three finished")

    logs = [p.js("window.__log") for p in pages]
    if os.environ.get("LAN_TEST_DUMP"):  # raw per-page logs for offline analysis
        with open(os.environ["LAN_TEST_DUMP"], "w") as f:
            json.dump({"logs": logs, "endZ": A.js("game.course.endZ"), "goalZ": A.js("game.course.goalZ")}, f)
    t_first_goal = min(s["t"] for log in logs for s in log if s["mode"] == "goal") / 1000

    # Remote riders vs. their own page.
    all_errs = []
    for gi, gp in enumerate(pages):
        for oi, op in enumerate(pages):
            if gi == oi:
                continue
            true = series(logs[oi], lambda r: r["kind"] == "local")
            errs = compare(logs[gi], true, lambda r, n=op.name: r["kind"] == "remote" and r["name"] == n)
            all_errs += errs
            check(len(errs) >= 20 and max(errs) <= 5, "%s seen on %s: %s" % (op.name, gp.name, stats(errs)))
    print("remote z error, all pairs:", stats(all_errs))

    # AI riders: same count, positions within 8 m of the host's.
    ai_errs, counts_ok = [], True
    for gi in (1, 2):
        for s in logs[gi]:
            if s["mode"] == "race" and s["t"] / 1000 > t_race + 1:
                counts_ok &= sum(1 for r in s["riders"] if r["kind"] == "remote" and r["ai"] is not None) == n_ai
        for i in range(n_ai):
            true = series(logs[0], lambda r, i=i: r["kind"] == "ai" and r["ai"] == i)
            ai_errs += compare(logs[gi], true, lambda r, i=i: r["kind"] == "remote" and r["ai"] == i)
    check(counts_ok, "guests show %d AI riders throughout the race" % n_ai)
    check(len(ai_errs) >= 20 and max(ai_errs) <= 8, "AI riders on guests vs host: " + stats(ai_errs))

    for p in pages:
        r = rates(p, t_race + 1, t_first_goal)
        print("%s traffic while racing: sent %.1f msg/s %.0f B/s, received %.1f msg/s %.0f B/s"
              % (p.name, r["sent"][0], r["sent"][1], r["recv"][0], r["recv"][1]))
        check(r["sent"][0] < 80, "%s stays under the server's 80 msg/s limit" % p.name)

    # Lobby returns; the late joiner is in it.
    for p in pages + [D]:
        p.wait("game.mode === 'title' && document.getElementById('lan-results').hidden && "
               "!document.getElementById('lan-room').hidden", 30)
    check(True, "lobby returns on all pages, late joiner joined (%.0f s race + results)" % (t_end - t_race))

    # Race 2 with four players: a guest leaves, then the host leaves.
    for p in pages + [D]:
        p.wait("document.querySelectorAll('#lan-players li').length === 4")
    check(any(li.startswith("Pip - ") for li in A.js("[...document.querySelectorAll('#lan-players li')]"
                                                    ".map(li => li.textContent)")), "name typed with P keys arrives: Pip")
    A.page.click("#lan-start")
    for p in pages + [D]:
        p.wait("game.mode === 'race'", 8)
    time.sleep(4)
    C.page.close()
    for p in (A, B, D):
        p.wait("!game.riders.some(r => r.name === 'Cy')", 5)
    check(True, "a guest closing mid-race disappears from the others")
    n_ai = len(A.riders("ai"))
    time.sleep(2)
    A.page.close()
    B.wait("game.riders.filter(r => r.kind === 'ai').length > 0", 5)
    for p in (B, D):
        p.wait("!game.riders.some(r => r.name === 'Ada')", 5)
        p.js(SAMPLER, SAMPLE_MS)
    check(len(B.riders("ai")) == n_ai, "new host B simulates the %d AI riders" % n_ai)
    z0 = [B.riders("local")[0]["z"], D.riders("local")[0]["z"]]
    time.sleep(5)
    z1 = [B.riders("local")[0]["z"], D.riders("local")[0]["z"]]
    check(all(b - a > 100 for a, b in zip(z0, z1)) and B.js("game.mode") == "race",
          "race goes on after the host left (moved %.0f m and %.0f m in 5 s)" % (z1[0] - z0[0], z1[1] - z0[1]))
    lb, ld = B.js("window.__log"), D.js("window.__log")
    errs, counts = [], []
    for i in range(n_ai):
        true = series(lb, lambda r, i=i: r["kind"] == "ai" and r["ai"] == i)
        errs += compare(ld, true, lambda r, i=i: r["kind"] == "remote" and r["ai"] == i)
    counts = {sum(1 for r in s["riders"] if r["kind"] == "remote" and r["ai"] is not None) for s in ld[10:]}
    check(counts == {n_ai} and errs and max(errs) <= 8,
          "D follows the new host's AI: counts %s, %s" % (counts, stats(errs) if errs else "no samples"))
    check(D.js("document.getElementById('lan-status').className") != "err", "D shows no error")

    for p in pages + [D]:
        for e in p.errors:
            print("  %s: %s" % (p.name, e))
        check(not p.errors, "%s: no page or console errors" % p.name)


if __name__ == "__main__":
    sys.exit(main())
