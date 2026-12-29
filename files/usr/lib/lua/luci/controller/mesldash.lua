module("luci.controller.mesldash", package.seeall)

function index()
	entry({"admin", "services", "mesldash"}, call("open_page"), _("MESL 观察"), 90)
end

function open_page()
	luci.http.prepare_content("text/html; charset=utf-8")
	luci.http.write([[<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8" /><title>MESL 观察</title></head>
<body style="font-family:sans-serif;padding:24px;line-height:1.6">
  <h2>MESL 观察面板</h2>
  <p id="msg">正在新窗口打开 MESL 观察面板…</p>
  <p><a href="/mesl-dash/" target="_blank" rel="noopener">在新窗口打开 MESL 观察面板</a> · <a href="javascript:history.back()">返回 LuCI</a></p>
  <script>
    var w = window.open("/mesl-dash/", "_blank");
    if (w) { try { w.opener = null; } catch (_) {} }
    document.getElementById("msg").textContent = w
      ? "已在新窗口打开 MESL 观察面板。"
      : "浏览器拦截了自动新开窗口，请点击下方链接打开。";
  </script>
</body>
</html>]])
end
