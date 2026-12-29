#!/bin/sh
# MESL 观察面板 — OpenWrt 一键安装 / 更新 / 卸载
#
# 在路由器 SSH（root）执行安装或更新：
#   wget -O /tmp/mesl-dash-install.sh https://raw.githubusercontent.com/Y2zz/mesl-dash/main/install.sh && sh /tmp/mesl-dash-install.sh
# 或：
#   uclient-fetch -O /tmp/mesl-dash-install.sh https://raw.githubusercontent.com/Y2zz/mesl-dash/main/install.sh && sh /tmp/mesl-dash-install.sh
#
# 卸载：
#   sh /tmp/mesl-dash-install.sh --uninstall
#
# 本地已有仓库时：
#   sh install.sh
#   sh install.sh /path/to/files

set -e

REPO_RAW="https://raw.githubusercontent.com/Y2zz/mesl-dash/main"
JSDELIVR="https://cdn.jsdelivr.net/gh/Y2zz/mesl-dash@main"
GHPROXY="https://ghproxy.net/https://raw.githubusercontent.com/Y2zz/mesl-dash/main"
CODELOAD="https://codeload.github.com/Y2zz/mesl-dash/tar.gz/refs/heads/main"
ARCHIVE="https://github.com/Y2zz/mesl-dash/archive/refs/heads/main.tar.gz"
INSECURE_WARNED=0

need_root() {
	uid=$(id -u 2>/dev/null || echo 1)
	[ "$uid" = "0" ] || {
		echo "请用 root 在 OpenWrt 上运行。" >&2
		exit 1
	}
}

warn_insecure() {
	if [ "$INSECURE_WARNED" = "0" ]; then
		INSECURE_WARNED=1
		echo "警告：路由器缺少 CA 证书，当前已回退跳过 TLS 证书校验（建议后续执行 opkg install ca-bundle）。" >&2
	fi
}

uninstall_all() {
	echo "正在卸载 MESL 观察面板…"
	if [ -x /etc/init.d/mesl-dash ]; then
		/etc/init.d/mesl-dash stop 2>/dev/null || true
		/etc/init.d/mesl-dash disable 2>/dev/null || true
	fi
	rm -rf /www/mesl-dash \
		/www/cgi-bin/mesl-dash \
		/usr/bin/mesl-dash-collector \
		/etc/init.d/mesl-dash \
		/etc/mesl-dash \
		/usr/lib/lua/luci/controller/mesldash.lua \
		/usr/share/luci/menu.d/luci-app-mesl-dash.json \
		/www/luci-static/resources/view/mesldash \
		/tmp/mesl-dash \
		/tmp/mesl-dash.ifstate \
		/tmp/mesl-dash.ns.* \
		/tmp/luci-indexcache /tmp/luci-modulecache 2>/dev/null || true
	if [ -f /etc/sysupgrade.conf ]; then
		grep -v '^/etc/mesl-dash/data$' /etc/sysupgrade.conf > /etc/sysupgrade.conf.tmp 2>/dev/null \
			&& mv /etc/sysupgrade.conf.tmp /etc/sysupgrade.conf 2>/dev/null || rm -f /etc/sysupgrade.conf.tmp 2>/dev/null
	fi
	echo "卸载完成（含 90 天历史统计目录 /etc/mesl-dash）。"
}

download() {
	url=$1
	out=$2
	rm -f "$out"
	if command -v wget >/dev/null 2>&1; then
		wget -q -T 20 -O "$out" "$url" 2>/dev/null && [ -s "$out" ] && return 0
		if wget -q -T 20 --no-check-certificate -O "$out" "$url" 2>/dev/null && [ -s "$out" ]; then
			warn_insecure
			return 0
		fi
	fi
	if command -v uclient-fetch >/dev/null 2>&1; then
		uclient-fetch -q -T 20 -O "$out" "$url" 2>/dev/null && [ -s "$out" ] && return 0
		if uclient-fetch -q -T 20 --no-check-certificate -O "$out" "$url" 2>/dev/null && [ -s "$out" ]; then
			warn_insecure
			return 0
		fi
	fi
	if command -v curl >/dev/null 2>&1; then
		curl -fsSL --connect-timeout 20 -o "$out" "$url" 2>/dev/null && [ -s "$out" ] && return 0
		if curl -fsSL -k --connect-timeout 20 -o "$out" "$url" 2>/dev/null && [ -s "$out" ]; then
			warn_insecure
			return 0
		fi
	fi
	return 1
}

ensure_https() {
	if command -v opkg >/dev/null 2>&1; then
		echo "正在安装 ca-bundle 以便访问 GitHub…" >&2
		opkg update >/dev/null 2>&1 || true
		opkg install ca-bundle >/dev/null 2>&1 || true
	fi
}

looks_like_html() { grep -q '<title>MESL</title>' "$1" 2>/dev/null; }
looks_like_cgi() { head -n 1 "$1" 2>/dev/null | grep -q '^#!' && grep -q 'mesl-dash' "$1" 2>/dev/null; }
looks_like_collector() { head -n 1 "$1" 2>/dev/null | grep -q '^#!' && grep -q 'MESL_DASH_DIR' "$1" 2>/dev/null; }
looks_like_init() { head -n 1 "$1" 2>/dev/null | grep -q 'rc.common' && grep -q 'mesl-dash-collector' "$1" 2>/dev/null; }
looks_like_lua() { grep -q 'luci.controller.mesldash' "$1" 2>/dev/null; }
looks_like_menu() { grep -q 'admin/services/mesldash' "$1" 2>/dev/null; }
looks_like_view() { grep -q '/mesl-dash/' "$1" 2>/dev/null; }

fetch_file() {
	rel=$1
	dest=$2
	check=$3
	for base in "$REPO_RAW" "$JSDELIVR" "$GHPROXY"; do
		if download "$base/$rel" "$dest"; then
			if [ -n "$check" ]; then
				"$check" "$dest" && return 0
			else
				return 0
			fi
		fi
	done
	return 1
}

extract_archive() {
	tgz=$1
	dest=$2
	mkdir -p "$dest"
	if tar -tzf "$tgz" >/dev/null 2>&1; then
		tar -xzf "$tgz" -C "$dest"
		return 0
	fi
	return 1
}

find_files_root() {
	base=$1
	if [ -f "$base/www/mesl-dash/index.html" ]; then
		echo "$base"
		return 0
	fi
	found=$(find "$base" -type f -path '*/files/www/mesl-dash/index.html' 2>/dev/null | head -n 1)
	if [ -n "$found" ]; then
		echo "${found%/www/mesl-dash/index.html}"
		return 0
	fi
	return 1
}

download_tree() {
	tmp=$1
	echo "正在下载 MESL 观察面板…" >&2
	mkdir -p \
		"$tmp/www/mesl-dash" \
		"$tmp/www/luci-static/resources/view/mesldash" \
		"$tmp/cgi-bin" \
		"$tmp/usr/bin" \
		"$tmp/etc/init.d" \
		"$tmp/usr/lib/lua/luci/controller" \
		"$tmp/usr/share/luci/menu.d"

	if fetch_file files/www/mesl-dash/index.html "$tmp/www/mesl-dash/index.html" looks_like_html \
		&& fetch_file files/cgi-bin/mesl-dash "$tmp/cgi-bin/mesl-dash" looks_like_cgi \
		&& fetch_file files/usr/bin/mesl-dash-collector "$tmp/usr/bin/mesl-dash-collector" looks_like_collector \
		&& fetch_file files/etc/init.d/mesl-dash "$tmp/etc/init.d/mesl-dash" looks_like_init \
		&& fetch_file files/usr/lib/lua/luci/controller/mesldash.lua "$tmp/usr/lib/lua/luci/controller/mesldash.lua" looks_like_lua \
		&& fetch_file files/usr/share/luci/menu.d/luci-app-mesl-dash.json "$tmp/usr/share/luci/menu.d/luci-app-mesl-dash.json" looks_like_menu \
		&& fetch_file files/www/luci-static/resources/view/mesldash/index.js "$tmp/www/luci-static/resources/view/mesldash/index.js" looks_like_view; then
		echo "$tmp"
		return 0
	fi

	echo "单文件下载失败，改用源码包…" >&2
	ensure_https
	pkg=$tmp/src.tgz
	ok=
	for url in "$CODELOAD" "$ARCHIVE" "https://ghproxy.net/$ARCHIVE"; do
		if download "$url" "$pkg" && extract_archive "$pkg" "$tmp/src"; then
			ok=1
			break
		fi
	done
	[ -n "$ok" ] || {
		echo "下载失败。请检查路由器能否访问 GitHub，或执行：opkg update && opkg install ca-bundle" >&2
		return 1
	}
	find_files_root "$tmp/src"
}

install_from() {
	root=$1
	[ -f "$root/www/mesl-dash/index.html" ] || { echo "找不到面板文件：$root/www/mesl-dash/index.html" >&2; exit 1; }
	[ -f "$root/cgi-bin/mesl-dash" ] || { echo "找不到 CGI：$root/cgi-bin/mesl-dash" >&2; exit 1; }

	mkdir -p /www/mesl-dash /www/cgi-bin /usr/bin /etc/init.d
	cp "$root/www/mesl-dash/index.html" /www/mesl-dash/index.html
	cp "$root/cgi-bin/mesl-dash" /www/cgi-bin/mesl-dash
	chmod 0755 /www/cgi-bin/mesl-dash

	# Install background collector service (90-day daily persistence in /etc/mesl-dash/data)
	mkdir -p /etc/mesl-dash/data/days
	if [ -f /etc/sysupgrade.conf ] && ! grep -qx '/etc/mesl-dash/data' /etc/sysupgrade.conf 2>/dev/null; then
		printf '\n/etc/mesl-dash/data\n' >> /etc/sysupgrade.conf
	fi
	if [ -f "$root/usr/bin/mesl-dash-collector" ] && [ -f "$root/etc/init.d/mesl-dash" ]; then
		cp "$root/usr/bin/mesl-dash-collector" /usr/bin/mesl-dash-collector
		cp "$root/etc/init.d/mesl-dash" /etc/init.d/mesl-dash
		chmod 0755 /usr/bin/mesl-dash-collector /etc/init.d/mesl-dash
		/etc/init.d/mesl-dash enable 2>/dev/null || true
		/etc/init.d/mesl-dash restart 2>/dev/null || true
	fi

	# Prefer modern OpenWrt ucode/JSON LuCI menu when available; otherwise fall back to legacy Lua controller
	if [ -d /usr/share/luci/menu.d ] && [ -f "$root/usr/share/luci/menu.d/luci-app-mesl-dash.json" ]; then
		mkdir -p /www/luci-static/resources/view/mesldash
		cp "$root/usr/share/luci/menu.d/luci-app-mesl-dash.json" /usr/share/luci/menu.d/luci-app-mesl-dash.json
		cp "$root/www/luci-static/resources/view/mesldash/index.js" /www/luci-static/resources/view/mesldash/index.js
		rm -f /usr/lib/lua/luci/controller/mesldash.lua 2>/dev/null || true
		rm -rf /tmp/luci-indexcache /tmp/luci-modulecache 2>/dev/null || true
	elif [ -d /usr/lib/lua/luci/controller ] && [ -f "$root/usr/lib/lua/luci/controller/mesldash.lua" ]; then
		cp "$root/usr/lib/lua/luci/controller/mesldash.lua" /usr/lib/lua/luci/controller/mesldash.lua
		rm -rf /tmp/luci-indexcache /tmp/luci-modulecache 2>/dev/null || true
	fi

	# Clean legacy temp files from v1
	rm -f /tmp/mesl-dash.ifstate /tmp/mesl-dash.ifstate.new /tmp/mesl-dash.ns.* 2>/dev/null || true
}

need_root

if [ "${1:-}" = "--uninstall" ] || [ "${1:-}" = "uninstall" ]; then
	uninstall_all
	exit 0
fi

ROOT=${1:-}
CLEANUP=

if [ -z "$ROOT" ]; then
	HERE=
	if [ -n "$0" ] && [ "$0" != "sh" ] && [ "$0" != "-sh" ] && [ "$0" != "ash" ] && [ "$0" != "dash" ] && [ "$0" != "-" ]; then
		HERE=$(CDPATH= cd -- "$(dirname -- "$0")" 2>/dev/null && pwd)
	fi
	if [ -n "$HERE" ] && [ -f "$HERE/files/www/mesl-dash/index.html" ]; then
		ROOT=$HERE/files
	else
		CLEANUP=$(mktemp -d /tmp/mesl-dash.XXXXXX 2>/dev/null || true)
		if [ -z "$CLEANUP" ]; then
			CLEANUP=/tmp/mesl-dash-install
			rm -rf "$CLEANUP"
			mkdir -p "$CLEANUP"
		fi
		ROOT=$(download_tree "$CLEANUP") || exit 1
	fi
fi

install_from "$ROOT"

if [ -n "$CLEANUP" ] && [ -d "$CLEANUP" ]; then
	rm -rf "$CLEANUP"
fi

LAN=$(uci -q get network.lan.ipaddr 2>/dev/null || true)
LAN=${LAN%%/*}
[ -n "$LAN" ] || LAN=路由器IP

echo
echo "安装完成。"
echo "打开: http://$LAN/mesl-dash/"
if [ -f /usr/share/luci/menu.d/luci-app-mesl-dash.json ] || [ -f /usr/lib/lua/luci/controller/mesldash.lua ]; then
	echo "LuCI: 服务 → MESL 观察"
fi
if [ -x /etc/init.d/mesl-dash ]; then
	echo "后台流量采集器: 已启动（实时运行于 /tmp/mesl-dash，历史按天保留 90 天于 /etc/mesl-dash/data）"
fi
echo "提示：仅建议在内网访问。同一条命令可再次执行以更新；加 --uninstall 可卸载。"
