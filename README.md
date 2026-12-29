# MESL 观察面板

给 **MESL 官方 OpenWrt 插件** 用的轻量只读流量观察面板。核心目标是**调查 MESL 的流量到底被哪些域名、设备和出站节点消耗掉了**，同时兼顾路由器性能与零闪存磨损。

它**不是** OpenClash / Yacd：不修改 MESL 配置、不切换节点；Mihomo 密钥只留在路由器本地，不会进浏览器。

## 核心能力

- **后台采集与 90 天历史持久化**：新增 `mesl-dash-collector`（OpenWrt `procd` 服务），自动优先使用系统自带的 `ucode`（无 `ucode` 时回退纯 BusyBox `ash` + `awk`）。热路径每 2 秒在 `/tmp/mesl-dash` 内存中更新，每 5 分钟、跨天及重启前自动按天落盘到 `/etc/mesl-dash/data/days/YYYY-MM-DD.json`（保留最近 90 天并自动清理过期数据，重启自动续接当日统计，且写入 `/etc/sysupgrade.conf`）。
- **域名流量消耗分析**：
  - 支持 **今天 / 近 7 天 / 近 30 天 / 近 90 天** 汇总与 **指定单日** 明细查询
  - 按连接 ID 精确计算增量，**已关闭的短连接与断开的长连接流量不会丢失**
  - 默认区分 **仅代理（MESL 流量）** 与 **直连（DIRECT）**
  - 支持 **按根域名聚合**（如合并 CDN 子域，点击可展开子域名明细）、**按完整域名**、**按设备 IP**、**按出站节点** 四维排查
  - 对照 Mihomo 内核总流量展示 **归因覆盖率**，支持一键导出 CSV、重置今日或清空历史
- **低开销观测**：
  - `nft` / `iptables` / `ps` 等慢探测在 `/tmp/mesl-dash` 缓存 25 秒，网卡速率由浏览器端无锁差分计算
  - 浏览器切到后台标签页时自动暂停轮询，路由器 CPU 占用极低
  - 概览页支持 **近 3 分钟实时速率**、**近 1 小时分时消耗** 与 **近 90 天按日消耗** 切换，展示 Top 消耗域名、进程状态与 DNS 劫持明细
- **活跃连接 / 规则 / 代理组 / Fake-IP 查询**：连接表新增单连接实时速率、暂停刷新与一键查 DNS；兼容 OpenWrt 新版 ucode LuCI 菜单与老版 Lua 控制器。

## 在 OpenWrt 上一键安装 / 更新

用 SSH 登录路由器（root），执行：

```sh
wget -O /tmp/mesl-dash-install.sh https://raw.githubusercontent.com/Y2zz/mesl-dash/main/install.sh && sh /tmp/mesl-dash-install.sh
```

没有 `wget` 时：

```sh
uclient-fetch -O /tmp/mesl-dash-install.sh https://raw.githubusercontent.com/Y2zz/mesl-dash/main/install.sh && sh /tmp/mesl-dash-install.sh
```

卸载（停止后台采集器并清理所有文件）：

```sh
wget -O /tmp/mesl-dash-uninstall.sh https://raw.githubusercontent.com/Y2zz/mesl-dash/main/uninstall.sh && sh /tmp/mesl-dash-uninstall.sh
```

没有 `wget` 时：

```sh
uclient-fetch -O /tmp/mesl-dash-uninstall.sh https://raw.githubusercontent.com/Y2zz/mesl-dash/main/uninstall.sh && sh /tmp/mesl-dash-uninstall.sh
```

如需卸载但保留 90 天历史数据（`/etc/mesl-dash/data`），可追加 `--keep-data`：

```sh
sh /tmp/mesl-dash-uninstall.sh --keep-data
```

装好后打开：

```
http://<路由器LAN地址>/mesl-dash/
```

LuCI 菜单位于 **服务 → MESL 观察**。建议仅在内网使用，不要将路由器 `uhttpd` 直接暴露到公网。

## 从电脑拷上去装

```sh
scp -O -r . root@192.168.1.1:/tmp/mesl-dash
ssh root@192.168.1.1 sh /tmp/mesl-dash/install.sh
```

## 本机预览

使用动态模拟数据，不连路由器：

```sh
python3 preview.py
```

打开 http://127.0.0.1:8765/mesl-dash/

## 域名查询判定

| 查询结果 | 含义 |
| --- | --- |
| Fake-IP 接管 | 代理 DNS 已接管该域名 |
| 防火墙劫持了全部 DNS | 连对照用的 223.5.5.5:53 也被 redirect |
| 返回真实 IP | 可能是 Redir-Host，对照连接表是否仍被转发 |
| 未发现 DNS 劫持 | 客户端可能走了 DoH / 私人 DNS，面板会漏 |

不要和 OpenClash 同时开透明代理。
