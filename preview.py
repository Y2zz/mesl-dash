#!/usr/bin/env python3
"""Local preview of the MESL observation dashboard with dynamic mock OpenWrt & collector data."""
from __future__ import annotations

import json
import math
import re
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
HTML = ROOT / "files/www/mesl-dash/index.html"
START = time.time()
RESET_AT = START
IFACE_BASE = {"lan_rx": 90_000_000, "lan_tx": 14_000_000, "tun_rx": 48_000_000, "tun_tx": 6_200_000}


def elapsed() -> float:
    return max(1.0, time.time() - RESET_AT)


def mock_status() -> dict:
    t = time.time() - START
    now = time.time()
    # Cumulative byte counters so frontend computes real diff rates
    tun_rx = int(IFACE_BASE["tun_rx"] + t * 380_000 + 95_000 * math.sin(t / 3.0))
    tun_tx = int(IFACE_BASE["tun_tx"] + t * 48_000 + 18_000 * math.cos(t / 4.0))
    lan_rx = int(IFACE_BASE["lan_rx"] + t * 510_000 + 110_000 * math.sin(t / 3.0))
    lan_tx = int(IFACE_BASE["lan_tx"] + t * 72_000 + 22_000 * math.cos(t / 4.0))
    return {
        "ok": True,
        "time": int(now),
        "ts_ms": int(now * 1000),
        "ifaces": [
            {"name": "br-lan", "role": "lan", "rx": lan_tx, "tx": lan_rx},
            {"name": "eth1", "role": "wan", "rx": lan_rx, "tx": lan_tx},
            {"name": "tun0", "role": "proxy", "rx": tun_rx, "tx": tun_tx},
        ],
        "dns_hijack": {
            "detected": True,
            "source": "nft",
            "packets": 1284 + int(t * 2.4),
            "bytes": 96_000 + int(t * 180),
            "detail": "udp dport 53 counter packets 1284 bytes 96000 redirect to :1053;tcp dport 53 counter packets 14 bytes 840 redirect to :1053",
        },
        "clash_api": {"found": True, "url": "http://127.0.0.1:9688", "version": '{"meta":true,"version":"v1.18.10"}', "local_only": True},
        "processes": [
            " 1234 root  /usr/bin/mesl-cli daemon",
            " 1288 root  /tmp/mesl-core/mihomo -d /dev/shm/mesl-0",
            " 1920 root  ucode /tmp/mesl-dash/collector.uc",
        ],
        "collector": {"running": True, "pid": 1920, "has_stats": True},
    }


def mock_stats(q_range: str = "today", q_day: str = "") -> dict:
    dt = elapsed()
    now = int(time.time())
    today = time.strftime("%Y-%m-%d", time.localtime(now))
    days_mult = 1
    if q_day:
        days_mult = 1
    elif q_range == "7d":
        days_mult = 7
    elif q_range == "30d":
        days_mult = 30
    elif q_range == "90d":
        days_mult = 60
    scale = (1.0 + dt / 45.0) * days_mult
    yt1_d = int(142_000_000 * scale)
    yt2_d = int(86_500_000 * scale)
    gh_d = int(34_200_000 * scale)
    oai_d = int(19_800_000 * scale)
    ic_d = int(48_000_000 * scale)
    x_d = int(14_600_000 * scale)
    bili_d = int(95_000_000 * scale)
    wx_d = int(12_400_000 * scale)
    ip_d = int(7_200_000 * scale)

    domains = [
        {"host": "rr1---sn-o097znzk.googlevideo.com", "is_ip": False, "mode": "proxy", "down": yt1_d, "up": int(yt1_d * 0.03), "rx_bps": 245_000, "tx_bps": 8_400, "conns": 14, "active": 2, "rule": "GEOSITE(youtube)", "chain": "HK-IPLC-01", "src": "192.168.1.32", "last_seen": now},
        {"host": "rr4---sn-o097znz7.googlevideo.com", "is_ip": False, "mode": "proxy", "down": yt2_d, "up": int(yt2_d * 0.025), "rx_bps": 118_000, "tx_bps": 3_100, "conns": 9, "active": 1, "rule": "GEOSITE(youtube)", "chain": "HK-IPLC-01", "src": "192.168.1.45", "last_seen": now},
        {"host": "p62-content.icloud.com", "is_ip": False, "mode": "proxy", "down": ic_d, "up": int(ic_d * 0.42), "rx_bps": 42_000, "tx_bps": 36_000, "conns": 31, "active": 2, "rule": "DOMAIN-SUFFIX(icloud.com)", "chain": "SG-02", "src": "192.168.1.18", "last_seen": now},
        {"host": "objects.githubusercontent.com", "is_ip": False, "mode": "proxy", "down": gh_d, "up": int(gh_d * 0.04), "rx_bps": 0, "tx_bps": 0, "conns": 18, "active": 0, "rule": "GEOSITE(github)", "chain": "JP-01", "src": "192.168.1.32", "last_seen": now - 40},
        {"host": "api.openai.com", "is_ip": False, "mode": "proxy", "down": oai_d, "up": int(oai_d * 0.28), "rx_bps": 14_200, "tx_bps": 5_600, "conns": 42, "active": 1, "rule": "DOMAIN-SUFFIX(openai.com)", "chain": "US-AI-01", "src": "192.168.1.32", "last_seen": now},
        {"host": "video.twimg.com", "is_ip": False, "mode": "proxy", "down": x_d, "up": int(x_d * 0.03), "rx_bps": 0, "tx_bps": 0, "conns": 11, "active": 0, "rule": "GEOSITE(twitter)", "chain": "HK-IPLC-01", "src": "192.168.1.18", "last_seen": now - 110},
        {"host": "149.154.167.91", "is_ip": True, "mode": "proxy", "down": ip_d, "up": int(ip_d * 0.15), "rx_bps": 4_200, "tx_bps": 1_200, "conns": 6, "active": 1, "rule": "GEOIP(telegram)", "chain": "SG-02", "src": "192.168.1.18", "last_seen": now},
        {"host": "upos-sz-mirrorcos.bilivideo.com", "is_ip": False, "mode": "direct", "down": bili_d, "up": int(bili_d * 0.02), "rx_bps": 82_000, "tx_bps": 2_400, "conns": 22, "active": 1, "rule": "GEOSITE(cn)", "chain": "DIRECT", "src": "192.168.1.45", "last_seen": now},
        {"host": "szshort.weixin.qq.com", "is_ip": False, "mode": "direct", "down": wx_d, "up": int(wx_d * 0.12), "rx_bps": 6_400, "tx_bps": 1_800, "conns": 47, "active": 2, "rule": "GEOSITE(cn)", "chain": "DIRECT", "src": "192.168.1.18", "last_seen": now},
    ]

    p_down = sum(d["down"] for d in domains if d["mode"] == "proxy")
    p_up = sum(d["up"] for d in domains if d["mode"] == "proxy")
    d_down = sum(d["down"] for d in domains if d["mode"] == "direct")
    d_up = sum(d["up"] for d in domains if d["mode"] == "direct")

    # 30-minute historical timeline buckets
    cur_min = (now // 60) * 60
    timeline = []
    for i in range(29, -1, -1):
        ts = cur_min - i * 60
        wave = 0.55 + 0.45 * abs(math.sin((ts / 180.0)))
        timeline.append([ts, int(11_500_000 * wave), int(1_600_000 * wave), int(3_400_000 * (1.2 - wave * 0.4)), int(320_000 * wave)])

    clients = [
        {"ip": "192.168.1.32", "proxy_down": yt1_d + gh_d + oai_d, "proxy_up": int(yt1_d * 0.03 + gh_d * 0.04 + oai_d * 0.28), "direct_down": 8_200_000, "direct_up": 900_000, "rx_bps": 259_200, "tx_bps": 14_000, "conns": 74, "active": 3, "top_host": "rr1---sn-o097znzk.googlevideo.com"},
        {"ip": "192.168.1.45", "proxy_down": yt2_d, "proxy_up": int(yt2_d * 0.025), "direct_down": bili_d, "direct_up": int(bili_d * 0.02), "rx_bps": 118_000, "tx_bps": 3_100, "conns": 31, "active": 2, "top_host": "rr4---sn-o097znz7.googlevideo.com"},
        {"ip": "192.168.1.18", "proxy_down": ic_d + x_d + ip_d, "proxy_up": int(ic_d * 0.42 + x_d * 0.03 + ip_d * 0.15), "direct_down": wx_d, "direct_up": int(wx_d * 0.12), "rx_bps": 46_200, "tx_bps": 37_200, "conns": 95, "active": 5, "top_host": "p62-content.icloud.com"},
    ]

    chains = [
        {"name": "HK-IPLC-01", "mode": "proxy", "down": yt1_d + yt2_d + x_d, "up": int((yt1_d + yt2_d + x_d) * 0.028), "rx_bps": 363_000, "tx_bps": 11_500, "conns": 34, "active": 3},
        {"name": "SG-02", "mode": "proxy", "down": ic_d + ip_d, "up": int(ic_d * 0.42 + ip_d * 0.15), "rx_bps": 46_200, "tx_bps": 37_200, "conns": 37, "active": 3},
        {"name": "JP-01", "mode": "proxy", "down": gh_d, "up": int(gh_d * 0.04), "rx_bps": 0, "tx_bps": 0, "conns": 18, "active": 0},
        {"name": "US-AI-01", "mode": "proxy", "down": oai_d, "up": int(oai_d * 0.28), "rx_bps": 14_200, "tx_bps": 5_600, "conns": 42, "active": 1},
        {"name": "DIRECT", "mode": "direct", "down": d_down, "up": d_up, "rx_bps": 88_400, "tx_bps": 4_200, "conns": 69, "active": 3},
    ]

    # 30-day mock daily history (up to 90d retention)
    daily = []
    for i in range(29, -1, -1):
        dstr = time.strftime("%Y-%m-%d", time.localtime(now - i * 86400))
        w = 0.6 + 0.5 * abs(math.sin(i * 0.7))
        if i == 0:
            daily.append([dstr, int(p_down / days_mult), int(p_up / days_mult), int(d_down / days_mult), int(d_up / days_mult)])
        else:
            daily.append([dstr, int(290_000_000 * w), int(48_000_000 * w), int(120_000_000 * w), int(14_000_000 * w)])

    return {
        "ok": True,
        "version": 3,
        "engine": "ucode",
        "source": "mihomo",
        "running": True,
        "range": "day" if q_day else q_range,
        "date": q_day or today,
        "date_from": daily[max(0, len(daily) - days_mult)][0],
        "date_to": q_day or today,
        "days_count": min(days_mult, len(daily)) if not q_day else 1,
        "retention_days": 90,
        "interval": 5,
        "started_at": int(RESET_AT) - 1800,
        "updated_at": now,
        "persisted_at": now - 60,
        "samples": 360 + int(dt / 5),
        "totals": {
            "proxy_down": p_down,
            "proxy_up": p_up,
            "direct_down": d_down,
            "direct_up": d_up,
            "reject_down": 0,
            "reject_up": 0,
            "mihomo_down": int((p_down + d_down) * 1.035),
            "mihomo_up": int((p_up + d_up) * 1.025),
            "active_conns": 10,
            "seen_conns": 200 * days_mult + int(dt / 2),
            "proxy_rx_bps": 423_400,
            "proxy_tx_bps": 54_300,
            "direct_rx_bps": 88_400,
            "direct_tx_bps": 4_200,
            "memory": 48_760_000,
        },
        "domains": domains,
        "clients": clients,
        "chains": chains,
        "timeline": timeline,
        "daily": daily,
    }


def mock_connections() -> dict:
    dt = elapsed()
    rows = [
        {
            "id": "conn-yt-1",
            "metadata": {"network": "tcp", "sourceIP": "192.168.1.32", "sourcePort": "53101", "destinationIP": "198.18.0.24", "destinationPort": "443", "host": "rr1---sn-o097znzk.googlevideo.com"},
            "upload": int(140_000 + dt * 8_400),
            "download": int(4_800_000 + dt * 245_000),
            "chains": ["HK-IPLC-01", "Proxy"],
            "rule": "GEOSITE",
            "rulePayload": "youtube",
        },
        {
            "id": "conn-yt-2",
            "metadata": {"network": "udp", "sourceIP": "192.168.1.45", "sourcePort": "58912", "destinationIP": "198.18.0.25", "destinationPort": "443", "host": "rr4---sn-o097znz7.googlevideo.com"},
            "upload": int(90_000 + dt * 3_100),
            "download": int(2_100_000 + dt * 118_000),
            "chains": ["HK-IPLC-01", "Proxy"],
            "rule": "GEOSITE",
            "rulePayload": "youtube",
        },
        {
            "id": "conn-icloud-1",
            "metadata": {"network": "tcp", "sourceIP": "192.168.1.18", "sourcePort": "51204", "destinationIP": "198.18.1.12", "destinationPort": "443", "host": "p62-content.icloud.com"},
            "upload": int(920_000 + dt * 36_000),
            "download": int(1_300_000 + dt * 42_000),
            "chains": ["SG-02", "Apple"],
            "rule": "DOMAIN-SUFFIX",
            "rulePayload": "icloud.com",
        },
        {
            "id": "conn-oai-1",
            "metadata": {"network": "tcp", "sourceIP": "192.168.1.32", "sourcePort": "49811", "destinationIP": "198.18.0.88", "destinationPort": "443", "host": "api.openai.com"},
            "upload": int(85_000 + dt * 5_600),
            "download": int(240_000 + dt * 14_200),
            "chains": ["US-AI-01", "AI"],
            "rule": "DOMAIN-SUFFIX",
            "rulePayload": "openai.com",
        },
        {
            "id": "conn-bili-1",
            "metadata": {"network": "tcp", "sourceIP": "192.168.1.45", "sourcePort": "44321", "destinationIP": "119.29.29.29", "destinationPort": "443", "host": "upos-sz-mirrorcos.bilivideo.com"},
            "upload": int(45_000 + dt * 2_400),
            "download": int(1_800_000 + dt * 82_000),
            "chains": ["DIRECT"],
            "rule": "GEOSITE",
            "rulePayload": "cn",
        },
    ]
    return {
        "downloadTotal": sum(r["download"] for r in rows) + 320_000_000,
        "uploadTotal": sum(r["upload"] for r in rows) + 42_000_000,
        "memory": 48_760_000,
        "connections": rows,
    }


def mock_rules() -> dict:
    return {
        "rules": [
            {"type": "DOMAIN-SUFFIX", "payload": "openai.com", "proxy": "US-AI-01"},
            {"type": "DOMAIN-SUFFIX", "payload": "icloud.com", "proxy": "SG-02"},
            {"type": "GEOSITE", "payload": "youtube", "proxy": "HK-IPLC-01"},
            {"type": "GEOSITE", "payload": "github", "proxy": "JP-01"},
            {"type": "GEOSITE", "payload": "cn", "proxy": "DIRECT"},
            {"type": "GEOIP", "payload": "CN", "proxy": "DIRECT"},
            {"type": "MATCH", "payload": "", "proxy": "Proxy"},
        ]
    }


def mock_proxies() -> dict:
    return {
        "proxies": {
            "Proxy": {"name": "Proxy", "type": "Selector", "now": "HK-IPLC-01", "all": [f"Node-{i:02d}" for i in range(1, 28)] + ["HK-IPLC-01", "SG-02", "JP-01", "US-AI-01"]},
            "AI": {"name": "AI", "type": "Selector", "now": "US-AI-01", "all": ["US-AI-01", "JP-01", "SG-02"]},
            "Apple": {"name": "Apple", "type": "URLTest", "now": "SG-02", "all": ["DIRECT", "SG-02", "HK-IPLC-01"]},
        }
    }


def mock_lookup(domain: str) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,253}", domain or ""):
        return {"ok": False, "error": "域名不合法"}
    fake = any(x in domain for x in ("google", "youtube", "github", "openai", "x.com", "twitter", "icloud"))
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
        global RESET_AT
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
            if action == "stats":
                q_range = (qs.get("range") or ["today"])[0]
                q_day = (qs.get("day") or [""])[0]
                payload = mock_stats(q_range, q_day)
            elif action == "reset_stats":
                RESET_AT = time.time()
                payload = {"ok": True, "reset": True}
            elif action == "connections":
                payload = mock_connections()
            elif action == "rules":
                payload = mock_rules()
            elif action == "proxies":
                payload = mock_proxies()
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
