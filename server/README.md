# Tarmac Comet LAN server

Serves the game to friends on your local network and runs the race room (lobby, countdown, results) over a
WebSocket. Node.js standard library only: nothing to install besides Node (tested with v20).

## Run it (host)

```sh
./run.sh            # port 8080
./run.sh 9000       # another port
# same thing: node server/server.js [port]
```

It prints one ready-to-open URL per network address of this machine, for example:

```
Tarmac Comet LAN server, port 8080. Friends on the same network open:
  http://192.168.1.50:8080/
  http://127.0.0.1:8080/   (this machine)
```

Stop it with Ctrl+C.

## How friends connect

1. Be on the same Wi-Fi / LAN as the host.
2. Open the printed `http://<host ip>:<port>/` address in a browser (use the IP address, not a host name).
   It redirects to `/demo/index.html?lan=1`, which shows the lobby.
3. If the page does not load, the host's firewall may block the port: allow incoming TCP on that port for the
   local network only (for example `sudo ufw allow from 192.168.1.0/24 to any port 8080 proto tcp`).

Up to 7 players per race; AI riders fill the rest. The first player in the room is the host: they pick the course
and start the countdown. If the host leaves, the player who has been in the room longest becomes host. A host
whose laptop sleeps or loses Wi-Fi counts as gone after 30 s of silence (browsers answer the server's pings every
10 s, so an open tab is never dropped).

Race times are measured by the server from the end of the countdown, not taken from the browsers. A finish
faster than the course length at 120 m/s (about 52 s on the current courses) is refused. A race that nobody
finishes ends at the course time limit plus every checkpoint bonus plus 60 s (at most 3600 s).

## Security limits

**Trusted local network only. Do not port-forward this server or expose it to the internet.**
It has no login and no encryption (plain HTTP and WebSocket); anyone who can reach the port can join the room.

What it does to stay safe on a home network:

- Serves only the game's folders `demo/`, `assets/`, `design/` and `video/` (symlinks are resolved and refused if
  they lead anywhere else), only these types: html, js, json, png, gif, css, mp4, md, txt. Notes, `CONTRACT.md`,
  `reference/`, `tools/` and `server/` are not served, in any upper/lower-case spelling. No directory listings,
  no dot-files. GET and HEAD only. Every response says `Cache-Control: no-store` and forbids framing by other sites
  (`X-Frame-Options: DENY`, `frame-ancestors 'none'`) and embedding by other sites
  (`Cross-Origin-Resource-Policy: same-origin`).
- Answers only requests whose `Host` is an IP address or this machine's own name, and accepts a WebSocket only
  from a page served by itself (the `Origin` must equal `http://` + `Host` exactly). A web page on another site
  cannot use your browser to talk to it (this also blocks DNS-rebinding tricks).
- WebSocket at `/ws` only, at most 16 connections. Per other device (by IP address): at most 4 open connections
  and 10 new ones per 10 s. The host machine itself (127.x / ::1) is exempt. A connection that has not joined
  within 10 s, or has sent nothing (not even a pong) for 30 s, is closed; TCP keepalive is on. Text messages of at most 1024 bytes, masked, not fragmented;
  anything else closes the connection. Messages are parsed as JSON and only the documented fields are read and
  range-checked (CONTRACT.md section 8.2); invalid ones are dropped. More than 80 messages per second are dropped,
  and more than 20 dropped messages within one second close the connection.
- An error on one connection closes that connection only.

It listens on all network interfaces (0.0.0.0), so it is also reachable over VPN or virtual-machine interfaces
the host has (the printed list shows them).

## Tests

```sh
python3 server/test_server.py
```

Starts a server per test on a free port and stops it afterwards. Covers HTTP (redirect, files, traversal tricks,
the `wip-spike` symlink, dot-files, methods), the WebSocket handshake and framing (origin, size, masking, binary,
fragments, reserved bits and opcodes, the close handshake, flood, idle and per-device limits) and the room protocol (join, skins, room full, host migration, start, countdown,
state/ai relay, range checks, finish, results and the 20 s rule), plus one real-browser test with Playwright.

Some tests connect from this machine's LAN address (taken from the banner) to check the per-device limits; they
are skipped when there is none. One test briefly creates `Server/`, `SERVER/`, `server./` and `server /` folders in
the project root and removes them.

Environment variables used by the tests (defaults in brackets): `TC_RESULTS_DELAY_MS` (20000), time from the
first finisher to the results; `TC_RESULTS_HOLD_MS` (10000), how long the results phase lasts before the lobby;
`TC_HELLO_MS` (10000), `TC_IDLE_MS` (30000), `TC_PING_MS` (10000), the join deadline, idle limit and ping
interval; `TC_MIN_RACE_MS` (from the course), the fastest accepted finish; `TC_RACE_MAX_MS` (from the course),
the longest race.
