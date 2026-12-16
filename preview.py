#!/usr/bin/env python3
"""Local preview of the MESL observation dashboard with mock OpenWrt data."""
from __future__ import annotations

import json
import re
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
HTML = ROOT / "files/www/mesl-dash/index.html"
START = time.time()


def mock_status() -> dict:
    t = time.time() - START
    tun_rx = int(120_000 + 220_000 * abs((t % 14) - 7) / 7 + 80_000 * abs((t % 5) - 2.5) / 2.5)
    tun_tx = int(18_000 + 90_000 * abs((t % 11) - 5.5) / 5.5 + 12_000 * abs((t % 3) - 1.5) / 1.5)
    lan_rx = tun_rx + 90_000
    lan_tx = tun_tx + 12_000
    return {
        "ok": True,
        "time": int(time.time()),
        "ifaces": [
            {"name": "br-lan", "role": "lan", "rx": 9_001_000, "tx": 2_200_000, "rx_bps": lan_rx, "tx_bps": lan_tx},
            {"name": "eth1", "role": "wan", "rx": 8_800_000, "tx": 2_100_000, "rx_bps": lan_tx, "tx_bps": lan_rx},
            {"name": "tun0", "role": "proxy", "rx": 3_300_000, "tx": 410_000, "rx_bps": tun_rx, "tx_bps": tun_tx},
        ],
        "dns_hijack": {
            "detected": True,
            "source": "nft",
            "packets": 1284,
            "bytes": 96_000,
            "detail": "udp dport 53 counter packets 1284 bytes 96000 redirect to :1053",
        },
        "clash_api": {"found": False, "url": "", "version": ""},
        "processes": [
            " 1234 root  mesld --config /etc/mesl/client.conf",
        ],
        "conn_total": 5,
        "fakeip": 3,
    }


def mock_connections() -> dict:
    rows = [
        {"proto": "tcp", "state": "ESTABLISHED", "src": "192.168.1.32", "sport": "53101", "dst": "198.18.0.24", "dport": "443", "fake_ip": True, "bytes": 120_000, "packets": 80},
        {"proto": "tcp", "state": "ESTABLISHED", "src": "192.168.1.32", "sport": "53108", "dst": "198.18.1.4", "dport": "443", "fake_ip": True, "bytes": 8_000, "packets": 12},
        {"proto": "udp", "state": "", "src": "192.168.1.18", "sport": "5353", "dst": "198.18.0.9", "dport": "443", "fake_ip": True, "bytes": 2_200, "packets": 6},
        {"proto": "tcp", "state": "ESTABLISHED", "src": "192.168.1.32", "sport": "49811", "dst": "223.5.5.5", "dport": "443", "fake_ip": False, "bytes": 4_100, "packets": 20},
        {"proto": "tcp", "state": "ESTABLISHED", "src": "192.168.1.10", "sport": "44321", "dst": "1.1.1.1", "dport": "443", "fake_ip": False, "bytes": 900, "packets": 8},
    ]
    return {"total": len(rows), "fakeip": 3, "connections": rows}


def mock_lookup(domain: str) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,253}", domain or ""):
        return {"ok": False, "error": "域名不合法"}
    fake = any(x in domain for x in ("google", "youtube", "github", "openai", "x.com", "twitter"))
    if fake:
        return {
            "ok": True,
            "domain": domain,
            "local": {"server": "127.0.0.1", "addrs": ["198.18.0.24"], "fake_ip": True},
            "public": {"server": "223.5.5.5", "addrs": ["142.250.157.100"], "fake_ip": False},
            "verdict": "fake-ip",
            "explain": "路由器 DNS 返回 Fake-IP（198.18/198.19），域名已被代理接管。",
        }
    return {
        "ok": True,
        "domain": domain,
        "local": {"server": "127.0.0.1", "addrs": ["1.2.3.4"], "fake_ip": False},
        "public": {"server": "223.5.5.5", "addrs": ["1.2.3.4"], "fake_ip": False},
        "verdict": "real-ip",
        "explain": "返回真实公网 IP。若用 Redir-Host，流量仍可能被透明代理拐走，请对照连接表。",
    }


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/mesl-dash", "/mesl-dash/"):
            body = HTML.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if parsed.path == "/cgi-bin/mesl-dash":
            qs = parse_qs(parsed.query)
            action = (qs.get("action") or ["status"])[0]
            if action == "connections":
                payload = mock_connections()
            elif action == "lookup":
                payload = mock_lookup((qs.get("domain") or [""])[0])
            else:
                payload = mock_status()
            body = json.dumps(payload, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)


def main() -> None:
    httpd = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    print("Preview: http://127.0.0.1:8765/mesl-dash/")
    httpd.serve_forever()


if __name__ == "__main__":
    main()
