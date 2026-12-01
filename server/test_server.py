#!/usr/bin/env python3
"""Tests for server/server.js (CONTRACT.md sections 8.1 and 8.2).

Run:  python3 server/test_server.py
Each test starts its own server on a free port (asked from the OS) and stops it afterwards.
Standard library only, plus playwright for the one real-browser smoke test.
"""
import base64
import hashlib
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SERVER = os.path.join(HERE, "server.js")
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def a_course_id():
    """The first course file in assets/maps/ right now (other agents are still creating them)."""
    names = sorted(n for n in os.listdir(os.path.join(ROOT, "assets", "maps"))
                   if n.endswith(".json") and not n.startswith("."))
    if not names:
        raise unittest.SkipTest("no course file in assets/maps/")
    return names[0][:-5]


def lan_ip(srv):
    """A non-loopback IPv4 address of this machine (from the banner): connections from it are not exempt."""
    for line in srv.banner:
        m = re.search(r"http://(\d+\.\d+\.\d+\.\d+):", line)
        if m and not m.group(1).startswith("127."):
            return m.group(1)
    raise unittest.SkipTest("no LAN IPv4 address on this machine")


class Server:
    def __init__(self, env=None):
        self.port = free_port()
        e = dict(os.environ)
        e.update(env or {})
        self.proc = subprocess.Popen(["node", SERVER, str(self.port)], cwd=ROOT, env=e,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.banner = []
        deadline = time.time() + 5
        while time.time() < deadline:
            line = self.proc.stdout.readline()
            if not line:
                break
            self.banner.append(line)
            if "http://" in line:
                break
        # wait until the port accepts connections
        while time.time() < deadline and self.proc.poll() is None:
            try:
                socket.create_connection(("127.0.0.1", self.port), timeout=0.2).close()
                return
            except OSError:
                time.sleep(0.05)
        self.stop()
        raise RuntimeError("server did not start: " + "".join(self.banner))

    def alive(self):
        return self.proc.poll() is None

    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        for f in (self.proc.stdout, self.proc.stderr):
            f.close()


def http(port, path, method="GET", headers=None, raw=None):
    """Raw HTTP/1.1 request; the path is sent byte for byte. Returns (status, headers, body)."""
    s = socket.create_connection(("127.0.0.1", port), timeout=5)
    if raw is None:
        h = {"Host": "127.0.0.1:%d" % port, "Connection": "close"}
        h.update(headers or {})
        raw = ("%s %s HTTP/1.1\r\n" % (method, path)).encode("latin-1")
        raw += "".join("%s: %s\r\n" % kv for kv in h.items()).encode() + b"\r\n"
    s.sendall(raw)
    data = b""
    while True:
        try:
            chunk = s.recv(65536)
        except (ConnectionResetError, socket.timeout):
            break
        if not chunk:
            break
        data += chunk
    s.close()
    head, _, body = data.partition(b"\r\n\r\n")
    lines = head.decode("latin-1").split("\r\n")
    status = int(lines[0].split()[1]) if lines and len(lines[0].split()) > 1 else 0
    hdrs = {}
    for ln in lines[1:]:
        k, _, v = ln.partition(":")
        hdrs[k.strip().lower()] = v.strip()
    return status, hdrs, body


class Closed(Exception):
    pass


class WS:
    """Minimal RFC 6455 client: masked text frames, raw access for the abuse tests."""

    def __init__(self, port, origin="default", path="/ws", host=None, ip="127.0.0.1"):
        self.sock = socket.create_connection((ip, port), timeout=5)
        self.buf = b""
        self.close_code = None
        key = base64.b64encode(os.urandom(16)).decode()
        host = host or "%s:%d" % (ip, port)
        if origin == "default":
            origin = "http://" + host
        req = ("GET %s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
               "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n" % (path, host, key))
        if origin is not None:
            req += "Origin: %s\r\n" % origin
        self.sock.sendall((req + "\r\n").encode())
        while b"\r\n\r\n" not in self.buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                break
            self.buf += chunk
        head, _, self.buf = self.buf.partition(b"\r\n\r\n")
        lines = head.decode("latin-1").split("\r\n")
        self.status = int(lines[0].split()[1]) if lines[0] else 0
        accept = base64.b64encode(hashlib.sha1((key + WS_GUID).encode()).digest()).decode()
        self.ok = self.status == 101 and ("sec-websocket-accept: " + accept).lower() in head.decode().lower()

    # sending
    def frame(self, opcode, payload, mask=True, fin=True, length=None):
        n = len(payload) if length is None else length
        b0 = (0x80 if fin else 0) | opcode
        if n < 126:
            hdr = struct.pack("!BB", b0, (0x80 if mask else 0) | n)
        elif n < 65536:
            hdr = struct.pack("!BBH", b0, (0x80 if mask else 0) | 126, n)
        else:
            hdr = struct.pack("!BBQ", b0, (0x80 if mask else 0) | 127, n)
        if mask:
            k = os.urandom(4)
            payload = bytes(c ^ k[i % 4] for i, c in enumerate(payload))
            hdr += k
        return hdr + payload

    def send_raw(self, data):
        self.sock.sendall(data)

    def send_text(self, text):
        self.sock.sendall(self.frame(1, text.encode() if isinstance(text, str) else text))

    def send(self, obj):
        self.send_text(json.dumps(obj))

    # receiving
    def _read(self, n, deadline):
        while len(self.buf) < n:
            left = deadline - time.time()
            if left <= 0:
                raise socket.timeout()
            self.sock.settimeout(left)
            try:
                chunk = self.sock.recv(65536)
            except ConnectionResetError:
                chunk = b""
            if not chunk:
                raise Closed()
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def recv_frame(self, timeout=2.0):
        deadline = time.time() + timeout
        b0, b1 = self._read(2, deadline)
        assert b1 & 0x80 == 0, "server frames must not be masked"
        n = b1 & 0x7F
        if n == 126:
            n = struct.unpack("!H", self._read(2, deadline))[0]
        elif n == 127:
            n = struct.unpack("!Q", self._read(8, deadline))[0]
        return b0 & 0x0F, self._read(n, deadline)

    def recv(self, t=None, timeout=2.0):
        """Next text message (of type t when given); fails on timeout."""
        deadline = time.time() + timeout
        while True:
            op, data = self.recv_frame(max(0.01, deadline - time.time()))
            if op == 8:
                self.close_code = struct.unpack("!H", data[:2])[0] if len(data) >= 2 else 1005
                raise Closed(self.close_code)
            if op != 1:
                continue
            msg = json.loads(data.decode())
            if t is None or msg.get("t") == t:
                return msg

    def drain(self, wait=0.3):
        """All text messages arriving within `wait` seconds."""
        out = []
        deadline = time.time() + wait
        while True:
            try:
                op, data = self.recv_frame(max(0.01, deadline - time.time()))
            except socket.timeout:
                return out
            if op == 1:
                out.append(json.loads(data.decode()))
            elif op == 8:
                self.close_code = struct.unpack("!H", data[:2])[0] if len(data) >= 2 else 1005
                raise Closed(self.close_code)

    def expect_closed(self, timeout=2.0):
        """Reads until the server closes; returns the close code (None if TCP closed without a close frame)."""
        deadline = time.time() + timeout
        try:
            while True:
                op, data = self.recv_frame(max(0.01, deadline - time.time()))
                if op == 8:
                    return struct.unpack("!H", data[:2])[0] if len(data) >= 2 else 1005
        except Closed:
            return self.close_code
        except socket.timeout:
            raise AssertionError("server did not close the connection")

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


class ServerTest(unittest.TestCase):
    env = {}

    def setUp(self):
        self.srv = Server(self.env)
        self.socks = []

    def tearDown(self):
        for w in self.socks:
            w.close()
        alive = self.srv.alive()
        self.srv.stop()
        self.assertTrue(alive, "server process died")

    def ws(self, **kw):
        w = WS(self.srv.port, **kw)
        self.socks.append(w)
        return w

    def join(self, name="P", skin="player"):
        w = self.ws()
        self.assertTrue(w.ok, "handshake failed: %s" % w.status)
        w.send({"t": "hello", "name": name, "skin": skin})
        w.welcome = w.recv("welcome")
        w.id = w.welcome["id"]
        w.lobby = w.recv("lobby")
        return w

    def to_race(self, *clients):
        host = clients[0]
        host.send({"t": "start", "course": a_course_id()})
        for c in clients:
            c.recv("countdown")
        for c in clients:
            while c.recv("lobby", timeout=5)["phase"] != "race":
                pass


class TestStartup(ServerTest):
    def test_prints_port_and_url(self):
        text = "".join(self.srv.banner)
        self.assertIn(str(self.srv.port), text)
        self.assertRegex(text, r"http://\d+\.\d+\.\d+\.\d+:%d/" % self.srv.port)


class TestHttp(ServerTest):
    def get(self, path, method="GET"):
        return http(self.srv.port, path, method)

    def test_root_redirects(self):
        st, h, _ = self.get("/")
        self.assertIn(st, (301, 302, 307, 308))
        self.assertEqual(h["location"], "/demo/index.html?lan=1")

    def test_normal_file(self):
        st, h, body = self.get("/design/palette.json")
        self.assertEqual(st, 200)
        self.assertTrue(h["content-type"].startswith("application/json"))
        self.assertEqual(h["cache-control"], "no-store")
        with open(os.path.join(ROOT, "design", "palette.json"), "rb") as f:
            self.assertEqual(body, f.read())

    def test_query_string_ignored(self):
        st, _, _ = self.get("/design/palette.json?x=1")
        self.assertEqual(st, 200)

    def test_head_has_no_body(self):
        st, h, body = self.get("/design/palette.json", "HEAD")
        self.assertEqual(st, 200)
        self.assertEqual(body, b"")

    def test_foreign_host_name_refused(self):
        st, _, _ = http(self.srv.port, "/design/palette.json", headers={"Host": "evil.example:%d" % self.srv.port})
        self.assertEqual(st, 403)
        st, _, _ = http(self.srv.port, "/design/palette.json", headers={"Host": "localhost:%d" % self.srv.port})
        self.assertEqual(st, 200)

    def test_missing_file(self):
        self.assertEqual(self.get("/design/nope.json")[0], 404)

    def test_directory_not_listed(self):
        for p in ("/demo/", "/demo", "/assets/maps/"):
            self.assertEqual(self.get(p)[0], 404, p)

    def test_extension_whitelist(self):
        self.assertEqual(self.get("/tools/build_data.py")[0], 404)
        self.assertEqual(self.get("/run.sh")[0], 404)

    def test_traversal_refused(self):
        for p in ("/../../../../etc/passwd", "/demo/../../etc/passwd",
                  "/%2e%2e/%2e%2e/%2e%2e/etc/passwd", "/demo/%2E%2E/%2E%2E/etc/passwd",
                  "/%252e%252e/%252e%252e/etc/passwd", "/..%2f..%2f..%2fetc%2fpasswd",
                  "/demo/..\\..\\..\\etc\\passwd", "/demo\\..\\server\\server.js",
                  "/design/palette.json%00.png", "/%2fetc%2fpasswd", "//etc/passwd",
                  "/demo/%c0%ae%c0%ae/server/server.js", "/%"):
            st, _, body = self.get(p)
            self.assertIn(st, (400, 404), p)
            self.assertNotIn(b"root:", body, p)

    def test_raw_null_byte(self):
        raw = b"GET /design/palette.json\x00.txt HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n"
        self.assertIn(http(self.srv.port, None, raw=raw)[0], (0, 400, 404))

    def test_absolute_form_refused(self):
        self.assertIn(self.get("http://127.0.0.1/etc/passwd")[0], (400, 404))

    def test_symlink_outside_refused(self):
        link = os.path.join(ROOT, "wip-spike")
        if not os.path.islink(link):
            self.skipTest("wip-spike symlink not present")
        target = os.path.realpath(link)
        files = [n for n in sorted(os.listdir(target)) if os.path.isfile(os.path.join(target, n))]
        self.assertEqual(self.get("/wip-spike")[0], 404)
        self.assertEqual(self.get("/wip-spike/")[0], 404)
        for n in files[:5]:
            self.assertEqual(self.get("/wip-spike/" + n)[0], 404, n)

    def test_server_folder_refused(self):
        for p in ("/server/server.js", "/server/README.md", "/server/test_server.py",
                  "/demo/../server/server.js", "/./server/server.js"):
            self.assertEqual(self.get(p)[0], 404, p)

    def test_dot_file_refused(self):
        name = ".tc_server_test_dotfile.txt"  # temporary, removed below
        path = os.path.join(ROOT, name)
        with open(path, "w") as f:
            f.write("secret")
        try:
            self.assertEqual(self.get("/" + name)[0], 404)
            self.assertEqual(self.get("/%2e" + name[1:])[0], 404)
        finally:
            os.remove(path)

    def test_post_refused(self):
        st, h, _ = self.get("/design/palette.json", "POST")
        self.assertEqual(st, 405)
        for m in ("PUT", "DELETE", "OPTIONS"):
            self.assertEqual(self.get("/design/palette.json", m)[0], 405, m)

    def test_garbage_request(self):
        http(self.srv.port, None, raw=b"\x16\x03\x01\x00garbage\r\n\r\n")
        self.assertEqual(self.get("/design/palette.json")[0], 200)


class TestHandshake(ServerTest):
    def test_ok(self):
        self.assertTrue(self.ws().ok)

    def test_wrong_origin_refused(self):
        for origin in ("http://evil.example", "http://127.0.0.1:1", None, "null"):
            w = self.ws(origin=origin)
            self.assertNotEqual(w.status, 101, origin)

    def test_dns_rebinding_host_refused(self):
        # a page on evil.example rebound to this machine: Origin and Host agree, but the host is a name
        w = self.ws(host="evil.example:%d" % self.srv.port)
        self.assertNotEqual(w.status, 101)

    def test_other_path_refused(self):
        self.assertNotEqual(self.ws(path="/wsx").status, 101)
        self.assertNotEqual(self.ws(path="/").status, 101)

    def test_connection_cap(self):
        ws = [self.ws() for _ in range(16)]
        self.assertTrue(all(w.ok for w in ws))
        self.assertNotEqual(self.ws().status, 101)
        ws[0].close()
        time.sleep(0.3)
        self.assertTrue(self.ws().ok)


class TestFrames(ServerTest):
    def test_oversized_frame_closes(self):
        w = self.join()
        w.send_text(json.dumps({"t": "ready", "ready": True, "pad": "x" * 1100}))
        self.assertEqual(w.expect_closed(), 1009)

    def test_oversized_header_closes_before_payload(self):
        w = self.join()
        w.send_raw(w.frame(1, b"", length=1000000))  # header only, payload never sent
        self.assertEqual(w.expect_closed(), 1009)

    def test_1024_bytes_accepted(self):
        a, b = self.join("A"), self.join("B", "r1")
        a.drain()
        base = {"t": "ready", "ready": True, "pad": ""}
        base["pad"] = "x" * (1024 - len(json.dumps(base)))
        text = json.dumps(base)
        self.assertEqual(len(text), 1024)
        b.send_text(text)
        lobby = a.recv("lobby")
        self.assertTrue([p for p in lobby["players"] if p["id"] == b.id][0]["ready"])

    def test_unmasked_closes(self):
        w = self.join()
        w.send_raw(w.frame(1, b'{"t":"ready","ready":true}', mask=False))
        self.assertEqual(w.expect_closed(), 1002)

    def test_binary_closes(self):
        w = self.join()
        w.send_raw(w.frame(2, b"\x00\x01"))
        self.assertEqual(w.expect_closed(), 1003)

    def test_fragmented_closes(self):
        w = self.join()
        w.send_raw(w.frame(1, b'{"t":"ready",', fin=False))
        self.assertEqual(w.expect_closed(), 1002)

    def test_invalid_utf8_closes(self):
        w = self.join()
        w.send_raw(w.frame(1, b'{"t":"\xff"}'))
        self.assertEqual(w.expect_closed(), 1007)

    def test_ping_pong(self):
        w = self.join()
        w.send_raw(w.frame(9, b"hi"))
        while True:
            op, data = w.recv_frame()
            if op == 10:
                break
        self.assertEqual(data, b"hi")

    def test_close_echoed(self):
        w = self.join()
        w.send_raw(w.frame(8, struct.pack("!H", 1000)))
        self.assertEqual(w.expect_closed(), 1000)

    def test_chunked_and_coalesced_frames(self):
        a, b = self.join("A"), self.join("B", "r1")
        a.drain()
        data = b.frame(1, b'{"t":"ready","ready":true}') + b.frame(1, b'{"t":"ready","ready":false}')
        for i in range(len(data)):  # one byte per TCP write
            b.send_raw(data[i:i + 1])
            time.sleep(0.002)
        flags = [[p["ready"] for p in m["players"] if p["id"] == b.id][0]
                 for m in a.drain(0.5) if m["t"] == "lobby"]
        self.assertEqual(flags, [True, False])

    def test_bad_json_dropped_connection_kept(self):
        w = self.ws()
        for bad in ("{nope", "NaN", "[1,2]", "null", '"hello"', "42", '{"t":5}', '{"t":"nosuch"}',
                    '{"t":"hello","__proto__":{"x":1}}x', '{"t":"state","z":NaN}'):
            w.send_text(bad)
        w.send({"t": "hello", "name": "ok", "skin": "player"})
        self.assertEqual(w.recv("welcome")["host"], True)

    def test_flood_closes(self):
        w = self.join()
        payload = b"".join(w.frame(1, b'{"t":"ready","ready":true}') for _ in range(1000))
        try:
            w.send_raw(payload)
        except OSError:
            pass
        self.assertEqual(w.expect_closed(5), 1008)
        self.assertTrue(self.join("again").ok)  # server still fine

    def test_errors_in_one_connection_do_not_hurt_others(self):
        a = self.join("A")
        bad = self.ws()
        bad.send_raw(b"\x81\xff" + b"\xff" * 20)  # 64-bit length with the top bit set
        bad.expect_closed()
        a.send({"t": "ready", "ready": True})
        self.assertTrue(a.recv("lobby")["players"][0]["ready"])


class TestRoom(ServerTest):
    def test_hello_welcome_lobby(self):
        a = self.join("Alice", "r2")
        self.assertEqual(a.welcome, {"t": "welcome", "id": a.id, "host": True})
        self.assertEqual(a.lobby, {"t": "lobby", "phase": "lobby", "course": None, "players": [
            {"id": a.id, "name": "Alice", "skin": "r2", "ready": False, "host": True}]})
        b = self.join("Bob", "r3")
        self.assertFalse(b.welcome["host"])
        self.assertEqual([p["name"] for p in a.recv("lobby")["players"]], ["Alice", "Bob"])

    def test_messages_before_hello_ignored(self):
        w = self.ws()
        w.send({"t": "ready", "ready": True})
        w.send({"t": "start", "course": "x"})
        self.assertEqual(w.drain(), [])

    def test_second_hello_ignored(self):
        a = self.join("A")
        a.send({"t": "hello", "name": "B", "skin": "r1"})
        self.assertEqual([m for m in a.drain() if m["t"] == "welcome"], [])

    def test_name_rules(self):
        cases = [("<b>Bob!</b>", "bBobb"), ("", "RIDER"), ("   ", "RIDER"), ("!!!", "RIDER"),
                 ("abcdefghijklmnop", "abcdefghijkl"), ("Ann-Marie_2 x", "Ann-Marie_2 "),
                 (12345, "RIDER"), (None, "RIDER"), ("Zoë", "Zo")]
        for i, (raw, want) in enumerate(cases):
            w = self.ws()
            w.send({"t": "hello", "name": raw, "skin": "player"})
            wid = w.recv("welcome")["id"]
            got = [p["name"] for p in w.recv("lobby")["players"] if p["id"] == wid][0]
            self.assertEqual(got, want.strip() if want.strip() else "RIDER", repr(raw))
            w.close()
            time.sleep(0.05)

    def test_skin_clash(self):
        a = self.join("A", "r1")
        b = self.join("B", "r1")
        self.assertEqual([p["skin"] for p in b.lobby["players"]], ["r1", "player"])
        c = self.join("C", "not-a-skin")
        self.assertEqual([p["skin"] for p in c.lobby["players"]], ["r1", "player", "r2"])
        c.send({"t": "skin", "skin": "r1"})
        self.assertEqual(c.recv("error")["t"], "error")
        c.send({"t": "skin", "skin": "r6"})
        self.assertEqual(c.recv("lobby")["players"][2]["skin"], "r6")
        c.send({"t": "skin", "skin": "zz"})
        self.assertEqual([m for m in c.drain() if m["t"] == "lobby"], [])

    def test_room_full(self):
        players = [self.join("P%d" % i, "player") for i in range(7)]
        skins = [p["skin"] for p in players[-1].lobby["players"]]
        self.assertEqual(sorted(skins), sorted(["player", "r1", "r2", "r3", "r4", "r5", "r6"]))
        w = self.ws()
        w.send({"t": "hello", "name": "eighth", "skin": "r1"})
        self.assertEqual(w.recv("error")["t"], "error")
        self.assertEqual([m for m in w.drain() if m["t"] == "welcome"], [])

    def test_host_migration(self):
        a, b, c = self.join("A"), self.join("B"), self.join("C")
        a.close()
        self.assertEqual(b.recv("left")["id"], a.id)
        self.assertEqual(b.recv("host")["id"], b.id)
        lobby = b.recv("lobby")
        self.assertEqual([(p["id"], p["host"]) for p in lobby["players"]], [(b.id, True), (c.id, False)])
        self.assertEqual(c.recv("host")["id"], b.id)
        # the new host can start; the old non-host still cannot
        c.send({"t": "start", "course": a_course_id()})
        self.assertEqual(c.recv("error")["t"], "error")
        b.send({"t": "start", "course": a_course_id()})
        self.assertEqual(c.recv("countdown")["course"], a_course_id())

    def test_non_host_leaving_keeps_host(self):
        a, b = self.join("A"), self.join("B")
        b.close()
        self.assertEqual(a.recv("left")["id"], b.id)
        self.assertEqual([m for m in a.drain() if m["t"] == "host"], [])

    def test_ready_flag(self):
        a = self.join("A")
        a.send({"t": "ready", "ready": True})
        self.assertTrue(a.recv("lobby")["players"][0]["ready"])
        a.send({"t": "ready", "ready": "yes"})  # not a bool: dropped
        self.assertEqual(a.drain(), [])

    def test_start_by_non_host_refused(self):
        a, b = self.join("A"), self.join("B")
        b.send({"t": "start", "course": a_course_id()})
        self.assertEqual(b.recv("error")["t"], "error")
        self.assertEqual([m for m in a.drain() if m["t"] == "countdown"], [])

    def test_start_bad_course_refused(self):
        a = self.join("A")
        for course in ("nosuch-course", "../../design/palette", "", 5, None, "_placeholder_map"):
            a.send({"t": "start", "course": course})
            self.assertEqual(a.recv("error")["t"], "error", repr(course))

    def test_countdown_then_race(self):
        a, b = self.join("A"), self.join("B")
        t0 = time.time()
        a.send({"t": "start", "course": a_course_id()})
        cd = b.recv("countdown")
        self.assertEqual(cd["course"], a_course_id())
        self.assertIsInstance(cd["seed"], int)
        self.assertEqual(cd["start_in_ms"], 3000)
        lobby = b.recv("lobby")
        self.assertEqual((lobby["phase"], lobby["course"]), ("countdown", a_course_id()))
        a.send({"t": "start", "course": a_course_id()})  # already counting down
        self.assertEqual(a.recv("error")["t"], "error")
        race = b.recv("lobby", timeout=5)
        self.assertEqual(race["phase"], "race")
        self.assertGreaterEqual(time.time() - t0, 2.9)


VALID = {"t": "state", "z": 10.5, "x": -2.25, "v": 50, "lean": -2, "brake": 1}


class TestRace(ServerTest):
    env = {"TC_RESULTS_HOLD_MS": "300", "TC_MIN_RACE_MS": "0"}

    def test_state_dropped_outside_race(self):
        a, b = self.join("A"), self.join("B")
        b.send(VALID)
        self.assertEqual([m for m in a.drain() if m["t"] == "state"], [])

    def test_state_relay_with_ids(self):
        a, b, c = self.join("A"), self.join("B"), self.join("C")
        self.to_race(a, b, c)
        b.send(VALID)
        want = dict(VALID, id=b.id)
        self.assertEqual(a.recv("state"), want)
        self.assertEqual(c.recv("state"), want)
        self.assertEqual([m for m in b.drain() if m["t"] == "state"], [])  # not echoed

    def test_bad_state_dropped(self):
        a, b = self.join("A"), self.join("B")
        self.to_race(a, b)
        bad = [dict(VALID, z=-1), dict(VALID, z=100000.5), dict(VALID, x=30.1), dict(VALID, x=-31),
               dict(VALID, v=-0.1), dict(VALID, v=121), dict(VALID, lean=1.5), dict(VALID, lean=4),
               dict(VALID, brake=2), dict(VALID, brake=True), dict(VALID, z="5"), dict(VALID, z=None),
               dict(VALID, z=[1])]
        for m in bad:
            b.send(m)
        missing = dict(VALID)
        del missing["lean"]
        b.send(missing)
        # NaN / Infinity: not valid JSON, and 1e999 parses to Infinity in JS
        for text in ('{"t":"state","z":NaN,"x":0,"v":0,"lean":0,"brake":0}',
                     '{"t":"state","z":Infinity,"x":0,"v":0,"lean":0,"brake":0}',
                     '{"t":"state","z":1e999,"x":0,"v":0,"lean":0,"brake":0}',
                     '{"t":"state","z":0,"x":-1e999,"v":0,"lean":0,"brake":0}'):
            b.send_text(text)
        b.send(dict(VALID, z=777, extra="ignored"))
        got = [m for m in a.drain(0.6) if m["t"] == "state"]
        self.assertEqual(got, [dict(VALID, z=777, id=b.id)])

    def test_state_crash_fields(self):
        a, b = self.join("A"), self.join("B")
        self.to_race(a, b)
        crash = dict(VALID, crash=12, ck=0, cv=64.2)
        b.send(crash)
        self.assertEqual(a.recv("state"), dict(crash, id=b.id))  # relayed unchanged
        bad = [dict(VALID, crash=0, ck=0, cv=60), dict(VALID, crash=601, ck=0, cv=60), dict(VALID, crash=1.5, ck=0, cv=60),
               dict(VALID, crash="3", ck=0, cv=60), dict(VALID, crash=True, ck=0, cv=60), dict(VALID, crash=3, ck=2, cv=60),
               dict(VALID, crash=3, ck=0.5, cv=60), dict(VALID, crash=3, ck=None, cv=60), dict(VALID, crash=3, ck=0, cv=-1),
               dict(VALID, crash=3, ck=0, cv=120.5), dict(VALID, crash=3, ck=0, cv="60"), dict(VALID, crash=3, ck=1),
               dict(VALID, crash=3, cv=60), dict(VALID, ck=0, cv=60), dict(VALID, cv=60), dict(VALID, crash=None, ck=0, cv=60)]
        for m in bad:
            b.send(m)
        b.send_text('{"t":"state","z":0,"x":0,"v":0,"lean":0,"brake":0,"crash":3,"ck":1,"cv":1e999}')
        b.send(dict(VALID, z=778, crash=600, ck=1, cv=0))
        got = [m for m in a.drain(0.6) if m["t"] == "state"]
        self.assertEqual(got, [dict(VALID, z=778, crash=600, ck=1, cv=0, id=b.id)])

    def test_ai_relay_host_only(self):
        a, b = self.join("A"), self.join("B")
        self.to_race(a, b)
        riders = [{"i": 0, "skin": "r2", "z": 5, "x": 1, "v": 30, "lean": 0},
                  {"i": 1, "skin": "r3", "z": 6.5, "x": -1, "v": 31, "lean": 3}]
        b.send({"t": "ai", "riders": riders})  # not host
        self.assertEqual([m for m in a.drain() if m["t"] == "ai"], [])
        a.send({"t": "ai", "riders": [dict(r, junk=1) for r in riders]})
        self.assertEqual(b.recv("ai"), {"t": "ai", "riders": riders})
        for bad in ([dict(riders[0], z=-5)], [dict(riders[0], skin="evil")], "x", None,
                    [riders[0]] * 9, [dict(riders[0], i=-1)], [5]):
            a.send({"t": "ai", "riders": bad})
        self.assertEqual([m for m in b.drain() if m["t"] == "ai"], [])

    def test_ai_up_to_16_riders_8_per_message(self):
        """CONTRACT 8.2: ai `i` 0..15, at most 8 riders per message."""
        a, b = self.join("A"), self.join("B")
        self.to_race(a, b)
        r = {"skin": "r1", "z": 12345.67, "x": -2.53, "v": 71.2, "lean": -3}
        first = [dict(r, i=i) for i in range(8)]
        second = [dict(r, i=i) for i in range(8, 16)]
        a.send({"t": "ai", "riders": first})
        a.send({"t": "ai", "riders": second})
        self.assertEqual(b.recv("ai")["riders"], first)
        self.assertEqual(b.recv("ai")["riders"], second)
        for bad in ([dict(r, i=i) for i in range(9)], [dict(r, i=16)], [dict(r, i=1.5)]):
            a.send({"t": "ai", "riders": bad})
        self.assertEqual([m for m in b.drain() if m["t"] == "ai"], [])

    def test_finish_and_results_order(self):
        a, b, c = self.join("A"), self.join("B"), self.join("C")
        self.to_race(a, b, c)
        # ranked by the server clock in arrival order; the client's own time is only range-checked
        b.send({"t": "finish", "time": 90.5})
        b.send({"t": "finish", "time": 1.0})  # second finish ignored
        c.send({"t": "finish", "time": -3})   # out of range: dropped
        c.send({"t": "finish", "time": 3601})
        self.assertEqual([m for m in a.drain() if m["t"] == "results"], [])
        c.send({"t": "finish", "time": 85})
        time.sleep(0.05)
        a.send({"t": "finish", "time": 80.25})
        res = a.recv("results")
        self.assertEqual([(r["id"], r["name"]) for r in res["order"]], [(b.id, "B"), (c.id, "C"), (a.id, "A")])
        times = [r["time"] for r in res["order"]]
        self.assertEqual(times, sorted(times))
        self.assertTrue(all(isinstance(t, (int, float)) and 0 <= t < 5 for t in times), times)
        self.assertEqual(b.recv("results"), res)
        self.assertEqual(a.recv("lobby")["phase"], "results")
        back = a.recv("lobby", timeout=3)
        self.assertEqual((back["phase"], back["course"]), ("lobby", None))
        self.assertFalse(any(p["ready"] for p in back["players"]))
        # a second race works
        self.to_race(a, b, c)

    def test_leaver_completes_results(self):
        a, b = self.join("A"), self.join("B")
        self.to_race(a, b)
        a.send({"t": "finish", "time": 70})
        b.close()
        order = a.recv("results")["order"]
        self.assertEqual([(r["id"], r["name"]) for r in order], [(a.id, "A")])

    def test_join_refused_during_race(self):
        a = self.join("A")
        self.to_race(a)
        w = self.ws()
        w.send({"t": "hello", "name": "late", "skin": "r1"})
        self.assertEqual(w.recv("error")["t"], "error")

    def test_everyone_leaves_resets_room(self):
        a = self.join("A")
        self.to_race(a)
        a.close()
        time.sleep(0.2)
        b = self.join("B")
        self.assertEqual(b.lobby["phase"], "lobby")
        self.assertTrue(b.welcome["host"])


class TestTwentySecondRule(ServerTest):
    env = {"TC_RESULTS_DELAY_MS": "800", "TC_RESULTS_HOLD_MS": "300", "TC_MIN_RACE_MS": "0"}

    def test_results_after_delay(self):
        a, b = self.join("A"), self.join("B")
        self.to_race(a, b)
        t0 = time.time()
        b.send({"t": "finish", "time": 61})
        res = a.recv("results", timeout=3)
        dt = time.time() - t0
        self.assertGreaterEqual(dt, 0.7)
        self.assertEqual([(r["id"], r["name"]) for r in res["order"]], [(b.id, "B"), (a.id, "A")])
        self.assertIsInstance(res["order"][0]["time"], (int, float))
        self.assertIsNone(res["order"][1]["time"])


class TestBrowser(ServerTest):
    def test_two_pages_relay_state(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("playwright not installed")
        base = "http://127.0.0.1:%d" % self.srv.port
        course = a_course_id()
        js = """async ([course, isHost]) => {
            const ws = new WebSocket(location.origin.replace('http', 'ws') + '/ws');
            window.got = [];
            ws.onmessage = e => window.got.push(JSON.parse(e.data));
            window.ws = ws;
            await new Promise((ok, bad) => { ws.onopen = ok; ws.onerror = bad; });
            ws.send(JSON.stringify({t: 'hello', name: isHost ? 'Host' : 'Guest', skin: 'player'}));
            return true;
        }"""
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                pa, pb = browser.new_page(), browser.new_page()
                pa.goto(base + "/design/palette.json")
                pb.goto(base + "/design/palette.json")
                pa.evaluate(js, [course, True])
                pa.wait_for_function("window.got.some(m => m.t === 'welcome')")
                pb.evaluate(js, [course, False])
                pb.wait_for_function("window.got.some(m => m.t === 'welcome')")
                pa.evaluate("c => ws.send(JSON.stringify({t: 'start', course: c}))", course)
                pb.wait_for_function("window.got.some(m => m.t === 'lobby' && m.phase === 'race')",
                                     timeout=6000)
                pa.evaluate("ws.send(JSON.stringify({t:'state', z:123, x:1, v:40, lean:1, brake:0}))")
                pb.wait_for_function("window.got.some(m => m.t === 'state')", timeout=3000)
                st = pb.evaluate("window.got.find(m => m.t === 'state')")
                welcome_a = pa.evaluate("window.got.find(m => m.t === 'welcome')")
                self.assertEqual(st, {"t": "state", "id": welcome_a["id"], "z": 123, "x": 1, "v": 40,
                                      "lean": 1, "brake": 0})
            finally:
                browser.close()


# ---------- Security review fixes (F1-F10); each test was red before its fix ----------


class TestIdleConnections(ServerTest):
    """F1: silent connections must not hold slots or the host role forever."""
    env = {"TC_HELLO_MS": "500", "TC_IDLE_MS": "800", "TC_PING_MS": "200"}

    def test_no_hello_closed(self):
        self.assertEqual(self.ws().expect_closed(3), 1008)

    def test_server_pings(self):
        a = self.join("A")
        deadline = time.time() + 2
        op = None
        while op != 9 and time.time() < deadline:
            op, _ = a.recv_frame(max(0.01, deadline - time.time()))
        self.assertEqual(op, 9)

    def test_silent_host_replaced(self):
        a, b = self.join("A"), self.join("B")
        got = []
        deadline = time.time() + 4
        while time.time() < deadline and not any(m["t"] == "host" for m in got):
            b.send_raw(b.frame(10, b""))  # b stays alive (any frame counts, an unsolicited pong too)
            got += b.drain(0.1)
        self.assertIn({"t": "left", "id": a.id}, got)
        self.assertIn({"t": "host", "id": b.id}, got)
        self.assertEqual(a.expect_closed(2), 1001)


class TestPerAddressLimits(ServerTest):
    """F1/F2: one LAN device cannot take every slot or storm the lobby. Loopback (the host machine) is exempt."""

    def test_open_connections_capped(self):
        ip = lan_ip(self.srv)
        ws = [self.ws(ip=ip) for _ in range(4)]
        self.assertTrue(all(w.ok for w in ws))
        self.assertEqual(self.ws(ip=ip).status, 503)
        self.assertTrue(self.ws().ok)

    def test_connect_rate_limited(self):
        ip = lan_ip(self.srv)
        statuses = []
        for _ in range(12):
            w = self.ws(ip=ip)
            statuses.append(w.status)
            w.close()
            time.sleep(0.1)
        self.assertEqual(statuses, [101] * 10 + [429] * 2)


class TestFinishFloor(ServerTest):
    """F3: a finish faster than the course allows (course length at 120 m/s) is refused."""

    def test_instant_finish_refused(self):
        a, b = self.join("A"), self.join("B")
        self.to_race(a, b)
        a.send({"t": "finish", "time": 0})
        b.send({"t": "finish", "time": 0})
        self.assertEqual([m for m in a.drain(0.5) if m["t"] == "results"], [])


class TestFinishServerClock(ServerTest):
    env = {"TC_MIN_RACE_MS": "500", "TC_RESULTS_HOLD_MS": "300"}

    def test_time_is_server_clock(self):
        a = self.join("A")
        self.to_race(a)
        a.send({"t": "finish", "time": 0})  # before the floor: refused
        self.assertEqual([m for m in a.drain(0.2) if m["t"] == "results"], [])
        time.sleep(0.4)
        a.send({"t": "finish", "time": 0})  # client claims 0 s; the server's clock is used
        t = a.recv("results")["order"][0]["time"]
        self.assertTrue(0.5 <= t < 2, t)


class TestRaceMax(ServerTest):
    """F4: a race nobody finishes still ends."""
    env = {"TC_RACE_MAX_MS": "800", "TC_RESULTS_HOLD_MS": "300"}

    def test_race_without_finishers_ends(self):
        a = self.join("A")
        self.to_race(a)
        res = a.recv("results", timeout=3)
        self.assertEqual(res["order"], [{"id": a.id, "name": "A", "time": None}])
        self.assertEqual(a.recv("lobby", timeout=3)["phase"], "results")


class TestTimeUp(ServerTest):
    """Play-test D3: {"t":"finish","time":null} = time ran out; when everyone is done the results come at once."""
    env = {"TC_MIN_RACE_MS": "60000", "TC_RESULTS_HOLD_MS": "300"}

    def test_time_up_for_all_ends_race(self):
        a, b = self.join("A"), self.join("B")
        self.to_race(a, b)
        a.send({"t": "finish", "time": None})  # accepted before the fastest possible finish: it is not a finish
        a.send({"t": "finish", "time": None})  # repeat ignored
        self.assertEqual([m for m in b.drain(0.3) if m["t"] == "results"], [])
        b.send({"t": "finish", "time": None})
        res = a.recv("results", timeout=1)
        self.assertEqual(res["order"], [{"id": a.id, "name": "A", "time": None}, {"id": b.id, "name": "B", "time": None}])
        self.assertEqual(a.recv("lobby")["phase"], "results")
        back = a.recv("lobby", timeout=3)
        self.assertEqual(back["phase"], "lobby")
        # the flag is cleared for the next race: one time-up alone does not end it
        self.to_race(a, b)
        a.send({"t": "finish", "time": None})
        self.assertEqual([m for m in b.drain(0.3) if m["t"] == "results"], [])


class TestTimeUpWithFinisher(ServerTest):
    env = {"TC_MIN_RACE_MS": "0", "TC_RESULTS_HOLD_MS": "300"}

    def test_finisher_then_time_up(self):
        a, b = self.join("A"), self.join("B")
        self.to_race(a, b)
        b.send({"t": "finish", "time": None})
        a.send({"t": "finish", "time": 50})
        order = a.recv("results", timeout=1)["order"]
        self.assertEqual([(r["id"], r["time"] is None) for r in order], [(a.id, False), (b.id, True)])


class TestServedDirs(ServerTest):
    """F5/F6/F7/F10: only the game's folders are served, with anti-framing headers."""

    def get(self, path):
        return http(self.srv.port, path)

    def test_only_game_folders(self):
        for p in ("/CONTRACT.md", "/reference/LINKS.md", "/progress.html", "/tools/README.md"):
            self.assertEqual(self.get(p)[0], 404, p)
        for p in ("/design/palette.json", "/demo/index.html", "/assets/maps/%s.json" % a_course_id()):
            self.assertEqual(self.get(p)[0], 200, p)

    def test_server_folder_case_and_trailing_dot(self):
        # what a case-insensitive (macOS) or dot-stripping (Windows) filesystem would map onto server/
        made = []
        try:
            for d in ("Server", "SERVER", "server.", "server "):
                p = os.path.join(ROOT, d)
                os.mkdir(p)
                made.append(p)
                with open(os.path.join(p, "README.md"), "w") as f:
                    f.write("x")
            for d in ("Server", "SERVER", "server.", "server%20"):
                self.assertEqual(self.get("/%s/README.md" % d)[0], 404, d)
        finally:
            for p in made:
                shutil.rmtree(p)

    def test_trailing_slash_on_file(self):
        self.assertEqual(self.get("/demo/index.html/")[0], 404)

    def test_anti_framing_headers(self):
        st, h, _ = self.get("/demo/index.html")
        self.assertEqual(st, 200)
        self.assertEqual(h.get("x-frame-options"), "DENY")
        self.assertEqual(h.get("content-security-policy"), "frame-ancestors 'none'")
        self.assertEqual(h.get("cross-origin-resource-policy"), "same-origin")


class TestHostForms(ServerTest):
    """F9/F10: IP literal Host forms allowed; userinfo tricks refused."""

    def test_ip_literal_forms_allowed(self):
        for host in ("[::1]:%d", "0x7f.1:%d", "127.0.0.1:%d"):
            st, _, _ = http(self.srv.port, "/design/palette.json", headers={"Host": host % self.srv.port})
            self.assertEqual(st, 200, host)

    def test_userinfo_host_refused(self):
        for host in ("evil.com@127.0.0.1:%d", "127.0.0.1:%d/x", "127.0.0.1:%d,evil.com"):
            st, _, _ = http(self.srv.port, "/design/palette.json", headers={"Host": host % self.srv.port})
            self.assertEqual(st, 403, host)

    def test_userinfo_origin_refused(self):
        w = self.ws(origin="http://evil.com@127.0.0.1:%d" % self.srv.port)
        self.assertNotEqual(w.status, 101)


class TestFrameRules(ServerTest):
    """F8/F9: reserved bits, reserved opcodes and the close handshake (RFC 6455 5.2, 5.5, 7.4)."""

    def closes(self, raw):
        w = self.join()
        w.send_raw(raw)
        return w.expect_closed()

    def test_rsv_bits_close(self):
        w = WS.__new__(WS)
        for rsv in (0x40, 0x20, 0x10):
            frame = WS.frame(w, 1, b'{"t":"ready","ready":true}')
            self.assertEqual(self.closes(bytes([frame[0] | rsv]) + frame[1:]), 1002, rsv)

    def test_reserved_opcodes_close(self):
        w = WS.__new__(WS)
        for op in (3, 7, 11, 15):
            self.assertEqual(self.closes(WS.frame(w, op, b"x")), 1002, op)

    def test_close_reserved_code(self):
        w = WS.__new__(WS)
        for code in (1005, 1006, 1015, 999, 2000):
            self.assertEqual(self.closes(WS.frame(w, 8, struct.pack("!H", code))), 1002, code)

    def test_close_one_byte(self):
        self.assertEqual(self.closes(WS.frame(WS.__new__(WS), 8, b"\x03")), 1002)

    def test_close_too_long(self):
        self.assertEqual(self.closes(WS.frame(WS.__new__(WS), 8, struct.pack("!H", 1000) + b"x" * 200)), 1002)

    def test_close_not_fin(self):
        self.assertEqual(self.closes(WS.frame(WS.__new__(WS), 8, struct.pack("!H", 1000), fin=False)), 1002)

    def test_close_bad_utf8_reason(self):
        self.assertEqual(self.closes(WS.frame(WS.__new__(WS), 8, struct.pack("!H", 1000) + b"\xff")), 1007)

    def test_close_app_code_echoed(self):
        self.assertEqual(self.closes(WS.frame(WS.__new__(WS), 8, struct.pack("!H", 4000))), 4000)

    def test_prototype_names_dropped(self):
        w = self.ws()
        for t in ("constructor", "__proto__", "toString", "hasOwnProperty", "valueOf"):
            w.send({"t": t})
        w.send({"t": "hello", "name": "ok", "skin": "player"})
        self.assertEqual(w.recv("welcome")["host"], True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
