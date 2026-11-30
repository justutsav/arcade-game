#!/bin/sh
# Start the Tarmac Comet LAN server (CONTRACT.md section 8.1). Usage: ./run.sh [port]   (default 8080)
# Trusted local network only: do not port-forward it.
cd "$(dirname "$0")" || exit 1
exec node server/server.js "$@"
