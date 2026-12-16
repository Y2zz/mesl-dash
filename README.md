# MESL 观察面板

给 **MESL 官方 OpenWrt 插件** 用的只读面板。官方客户端没有 OpenClash 那种连接列表，本面板从路由器本机读取网卡、conntrack、Mihomo API 和 DNS 劫持规则，用来判断某个域名有没有被代理接管。

它**不是** OpenClash / Yacd：不会切换节点。Mihomo 密钥只留在路由器 CGI，不会进浏览器。

## 能看什么

- 概览：上下行速率、3 分钟流量走势、网卡
- 连接表：主机 / 规则 / 出站，表头分组、分组折叠
- 规则搜索、代理组只读、域名 Fake-IP 查询
- nft/iptables 是否劫持 53

## 在 OpenWrt 上一键安装

用 SSH 登录路由器（root），执行：

```sh
wget -O /tmp/mesl-dash-install.sh https://raw.githubusercontent.com/Y2zz/mesl-dash/main/install.sh && sh /tmp/mesl-dash-install.sh
```

没有 `wget` 时：

```sh
uclient-fetch -O /tmp/mesl-dash-install.sh https://raw.githubusercontent.com/Y2zz/mesl-dash/main/install.sh && sh /tmp/mesl-dash-install.sh
```

访问 GitHub 报证书错误时，先装证书再装面板：

```sh
opkg update && opkg install ca-bundle
wget -qO- https://raw.githubusercontent.com/Y2zz/mesl-dash/main/install.sh | sh
```

装好后打开：

```
http://<路由器LAN地址>/mesl-dash/
```

LAN 地址不是固定的 `192.168.10.1`，用你的网关即可。LuCI 里会出现 **服务 → MESL 观察**。同一条命令再跑一遍就是更新。

## 从电脑拷上去装

把 IP 换成网关：

```sh
scp -O -r . root@192.168.1.1:/tmp/mesl-dash
ssh root@192.168.1.1 sh /tmp/mesl-dash/install.sh
```

## 本机预览

模拟数据，不连路由器：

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
