#!/bin/sh
# Run on the OpenWrt router after copying this repo (or the files/ tree) over.
#   scp -r mesl-dash root@192.168.1.1:/tmp/
#   ssh root@192.168.1.1 sh /tmp/mesl-dash/install.sh

set -e
ROOT=${1:-}
if [ -z "$ROOT" ]; then
	HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
	ROOT=$HERE/files
fi

mkdir -p /www/mesl-dash /www/cgi-bin
cp "$ROOT/www/mesl-dash/index.html" /www/mesl-dash/index.html
cp "$ROOT/cgi-bin/mesl-dash" /www/cgi-bin/mesl-dash
chmod 0755 /www/cgi-bin/mesl-dash

if [ -d /usr/lib/lua/luci/controller ]; then
	mkdir -p /usr/lib/lua/luci/controller
	cp "$ROOT/usr/lib/lua/luci/controller/mesldash.lua" /usr/lib/lua/luci/controller/mesldash.lua
	rm -rf /tmp/luci-indexcache /tmp/luci-modulecache 2>/dev/null || true
fi

echo "Installed. Open: http://$(uci -q get network.lan.ipaddr 2>/dev/null || echo 路由器IP)/mesl-dash/"
echo "LuCI: 服务 → MESL 观察"
