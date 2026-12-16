# MESL 观察面板

给 **MESL 官方 OpenWrt 插件** 用的只读面板。官方客户端没有 OpenClash 那种连接列表，本面板从路由器本机读取网卡、conntrack 和 DNS 劫持规则，用来判断某个域名有没有被代理接管。

它**不是** OpenClash / Yacd：看不到规则命中，也看不到走了哪个节点。

## 能看什么

- 查域名：本地 `127.0.0.1` vs `223.5.5.5`，Fake-IP（`198.18/198.19`）即接管
- 连接表：局域网到外网 / Fake-IP 的 conntrack
- 代理网卡（`tun*` / `mesl*` / `clash*` 等）和 LAN 实时速率
- nft/iptables 是否劫持 53
- 若本机其实开了 Clash API（9090 等），会提示可以改用完整 Dashboard

## 安装到路由器

在电脑上（把 IP 换成网关）：

```sh
scp -r /Users/y2zz/mesl-dash root@192.168.1.1:/tmp/mesl-dash
ssh root@192.168.1.1 sh /tmp/mesl-dash/install.sh
```

浏览器打开：

```
http://192.168.1.1/mesl-dash/
```

LuCI 里会出现 **服务 → MESL 观察**。

本机预览（模拟数据，不连路由器）：

```sh
python3 preview.py
```

打开 http://127.0.0.1:8765/mesl-dash/

## 判定

| 查询结果 | 含义 |
| --- | --- |
| Fake-IP 接管 | 代理 DNS 已接管该域名 |
| 防火墙劫持了全部 DNS | 连对照用的 223.5.5.5:53 也被 redirect |
| 返回真实 IP | 可能是 Redir-Host，对照连接表是否仍被转发 |
| 未发现 DNS 劫持 | 客户端可能走了 DoH / 私人 DNS，面板会漏 |

不要和 OpenClash 同时开透明代理。
