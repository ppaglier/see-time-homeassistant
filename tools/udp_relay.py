#!/usr/bin/env python3
"""Forward the plug's UDP broadcasts into the Home Assistant container.

Why this exists
---------------
The See-Time plug announces its state with a UDP broadcast on port 20003, about
every 1.5 s. On a Linux host (or with ``network_mode: host``) the container sees
those broadcasts directly. But Docker Desktop (macOS/Windows) runs containers in
a NAT'd Linux VM that never receives the physical LAN's broadcasts, so the
config flow fails with "Aucun message reçu de la prise".

This relay runs on the *host* (the Mac), which does receive the broadcasts. It
listens on UDP 20003 and forwards every datagram, unchanged, to the port the
container publishes (18003 by default -> container 20003). The integration
matches the plug by the IP written *inside* the frame, not by the packet source,
so rewriting the source during forwarding is harmless.

Usage
-----
    python tools/udp_relay.py              # listen :20003 -> 127.0.0.1:18003
    python tools/udp_relay.py --target 127.0.0.1:18003 --listen-port 20003 -v

Stop it with Ctrl+C. Leave it running while you add or use the integration.
"""

from __future__ import annotations

import argparse
import os
import signal
import socket
import sys
from datetime import datetime

BUFFER_SIZE = 2048


def _log(msg: str) -> None:
    print(f"{datetime.now():%H:%M:%S} {msg}", flush=True)


def _parse_target(value: str) -> tuple[str, int]:
    host, _, port = value.rpartition(":")
    if not host or not port.isdigit():
        raise argparse.ArgumentTypeError("target must be HOST:PORT, e.g. 127.0.0.1:18003")
    return host, int(port)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--listen-port",
        type=int,
        default=int(os.environ.get("PLUG_RELAY_LISTEN_PORT", "20003")),
        help="UDP port to receive the plug broadcasts on (default: 20003)",
    )
    parser.add_argument(
        "--target",
        type=_parse_target,
        default=_parse_target(os.environ.get("PLUG_RELAY_TARGET", "127.0.0.1:18003")),
        help="HOST:PORT the container publishes (default: 127.0.0.1:18003)",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="log every forwarded datagram")
    args = parser.parse_args(argv)

    recv = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    recv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        recv.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    except OSError:
        pass
    try:
        recv.bind(("0.0.0.0", args.listen_port))
    except OSError as err:
        _log(f"ERREUR: impossible d'écouter sur UDP {args.listen_port}: {err}")
        _log("Un autre processus occupe ce port ? (ex. le port publié par Docker — mettez-le sur 18003)")
        return 1

    send = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    target_host, target_port = args.target

    _log(f"Relais UDP actif : écoute 0.0.0.0:{args.listen_port} -> {target_host}:{target_port}")
    _log("Laissez tourner pendant la configuration/l'usage. Ctrl+C pour arrêter.")

    signal.signal(signal.SIGINT, lambda *_: (_log("Arrêt."), sys.exit(0)))

    forwarded = 0
    while True:
        try:
            data, src = recv.recvfrom(BUFFER_SIZE)
        except OSError as err:
            _log(f"Erreur de réception: {err}")
            continue
        if not data:
            continue
        send.sendto(data, (target_host, target_port))
        forwarded += 1
        if args.verbose or forwarded == 1:
            _log(f"transmis {len(data)} octets depuis {src[0]}:{src[1]} (total: {forwarded})")


if __name__ == "__main__":
    raise SystemExit(main())
