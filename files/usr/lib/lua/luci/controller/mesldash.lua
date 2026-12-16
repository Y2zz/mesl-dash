module("luci.controller.mesldash", package.seeall)

function index()
	entry({"admin", "services", "mesldash"}, call("redir"), _("MESL 观察"), 90)
end

function redir()
	luci.http.redirect("/mesl-dash/")
end
