#!/bin/sh
# MESL 观察面板 — OpenWrt 一键卸载脚本
#
# 在路由器 SSH（root）执行完全卸载：
#   wget -O /tmp/mesl-dash-uninstall.sh https://raw.githubusercontent.com/Y2zz/mesl-dash/main/uninstall.sh && sh /tmp/mesl-dash-uninstall.sh
# 或：
#   uclient-fetch -O /tmp/mesl-dash-uninstall.sh https://raw.githubusercontent.com/Y2zz/mesl-dash/main/uninstall.sh && sh /tmp/mesl-dash-uninstall.sh
#
# 保留 90 天历史统计数据（/etc/mesl-dash/data）：
#   sh /tmp/mesl-dash-uninstall.sh --keep-data

set -e

KEEP_DATA=0
for arg in "$@"; do
	case "$arg" in
		--keep-data) KEEP_DATA=1 ;;
		-h|--help)
			echo "用法: sh uninstall.sh [--keep-data]"
			echo "  --keep-data  卸载面板与后台服务，但保留 /etc/mesl-dash/data 历史统计数据"
			exit 0
			;;
	esac
done

uid=$(id -u 2>/dev/null || echo 1)
[ "$uid" = "0" ] || {
	echo "请用 root 在 OpenWrt 上运行。" >&2
	exit 1
}

echo "正在卸载 MESL 观察面板…"

# 1. 停止并禁用后台采集服务
if [ -x /etc/init.d/mesl-dash ]; then
	/etc/init.d/mesl-dash stop 2>/dev/null || true
	/etc/init.d/mesl-dash disable 2>/dev/null || true
fi

# 确保无残留采集进程
if [ -r /tmp/mesl-dash/collector.pid ]; then
	pid=$(cat /tmp/mesl-dash/collector.pid 2>/dev/null || true)
	[ -n "$pid" ] && kill "$pid" 2>/dev/null || true
fi

# 2. 删除面板、CGI、采集服务、LuCI 菜单及运行时缓存
rm -rf \
	/www/mesl-dash \
	/www/cgi-bin/mesl-dash \
	/usr/bin/mesl-dash-collector \
	/etc/init.d/mesl-dash \
	/usr/lib/lua/luci/controller/mesldash.lua \
	/usr/share/luci/menu.d/luci-app-mesl-dash.json \
	/www/luci-static/resources/view/mesldash \
	/tmp/mesl-dash \
	/tmp/mesl-dash.ifstate \
	/tmp/mesl-dash.ifstate.new \
	/tmp/mesl-dash.ns.* \
	/tmp/luci-indexcache \
	/tmp/luci-modulecache 2>/dev/null || true

# 3. 清理历史数据与 sysupgrade 配置（除非指定 --keep-data）
if [ "$KEEP_DATA" = "0" ]; then
	rm -rf /etc/mesl-dash 2>/dev/null || true
	if [ -f /etc/sysupgrade.conf ]; then
		grep -v '^/etc/mesl-dash/data$' /etc/sysupgrade.conf > /etc/sysupgrade.conf.tmp 2>/dev/null \
			&& mv /etc/sysupgrade.conf.tmp /etc/sysupgrade.conf 2>/dev/null \
			|| rm -f /etc/sysupgrade.conf.tmp 2>/dev/null
	fi
	echo "卸载完成（已清理 90 天历史统计数据 /etc/mesl-dash）。"
else
	echo "卸载完成（已保留历史统计数据 /etc/mesl-dash/data）。"
fi
