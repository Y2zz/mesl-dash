'use strict';
'require view';

return view.extend({
	handleSave: null,
	handleSaveApply: null,
	handleReset: null,

	render: function() {
		var url = '/mesl-dash/';
		var opened = false;
		try {
			var w = window.open(url, '_blank');
			if (w) {
				try { w.opener = null; } catch (_) {}
				opened = true;
			}
		} catch (e) {
			opened = false;
		}

		return E('div', { 'class': 'cbi-map' }, [
			E('h2', {}, 'MESL 观察面板'),
			E('div', { 'class': 'cbi-map-descr' },
				opened
					? '已在新窗口打开 MESL 观察面板。如果未自动切换过去，可点击下方按钮重新打开。'
					: '浏览器可能拦截了自动新开窗口，请点击下方按钮在新窗口打开 MESL 观察面板。'
			),
			E('div', { 'class': 'cbi-section' }, [
				E('div', { 'class': 'cbi-section-node', 'style': 'padding: 16px;' }, [
					E('a', {
						'class': 'btn cbi-button cbi-button-action',
						'href': url,
						'target': '_blank',
						'rel': 'noopener'
					}, '在新窗口打开 MESL 观察面板'),
					E('span', { 'style': 'margin-left: 12px; opacity: 0.75;' }, url)
				])
			])
		]);
	}
});
