/* Grafik bara Painel Struktura: bara kinza, ida ne'ebé hili/hover sai azul; hover iha lista <-> grafik sinkroniza. */
(function () {
	var kanvas = document.getElementById('srt_grafik');
	var lab = document.getElementById('srt-label'), dad = document.getElementById('srt-data');
	if (!kanvas || !lab || !dad || typeof Chart === 'undefined') { return; }
	var label = JSON.parse(lab.textContent), data = JSON.parse(dad.textContent);
	var KINZA = '#e9edf3', AZUL = '#02b0ed', AZUL_MATA = '#0a5f8a';
	document.getElementById('srt_isi').style.minWidth = Math.max(0, label.length * 34) + 'px';
	var items = document.querySelectorAll('#srt_lista .srt-item');
	var ativu = -1;
	function warna() { return data.map(function (_, i) { return i === ativu ? AZUL : KINZA; }); }
	Chart.plugins.register({
		afterDatasetsDraw: function (c) {
			if (c.canvas.id !== 'srt_grafik') { return; }
			var ctx = c.ctx; ctx.save(); ctx.font = '10px Arial'; ctx.fillStyle = '#34495e'; ctx.textAlign = 'center';
			c.getDatasetMeta(0).data.forEach(function (bar, i) { if (data[i] > 0) { ctx.fillText(data[i], bar._model.x, bar._model.y - 4); } });
			ctx.restore();
		}
	});
	var grafik = new Chart(kanvas, {
		type: 'bar',
		data: { labels: label, datasets: [{ label: 'Membru', data: data, backgroundColor: warna(), hoverBackgroundColor: AZUL_MATA, borderWidth: 0 }] },
		options: {
			responsive: true, maintainAspectRatio: false, legend: { display: false }, layout: { padding: { top: 16 } },
			scales: {
				yAxes: [{ ticks: { beginAtZero: true, precision: 0, fontSize: 9 }, gridLines: { color: '#f0f2f5' } }],
				xAxes: [{ ticks: { autoSkip: false, maxRotation: 45, minRotation: 0, fontSize: 9 }, gridLines: { display: false } }]
			},
			tooltips: { callbacks: { label: function (t) { return t.yLabel + ' membru'; } } },
			onHover: function (e, els) { pilih(els.length ? els[0]._index : -1, false); },
			onClick: function (e, els) { if (els.length && items[els[0]._index]) { window.location = items[els[0]._index].href; } }
		}
	});
	function pilih(i, dariLista) {
		if (i === ativu) { return; }
		ativu = i;
		grafik.data.datasets[0].backgroundColor = warna();
		grafik.update(0);
		items.forEach(function (el, k) { el.classList.toggle('hover', k === i); });
		kanvas.style.cursor = (!dariLista && i >= 0) ? 'pointer' : 'default';
	}
	items.forEach(function (el, k) {
		el.addEventListener('mouseenter', function () { pilih(k, true); });
		el.addEventListener('focus', function () { pilih(k, true); });
		el.addEventListener('mouseleave', function () { pilih(-1, true); });
		el.addEventListener('blur', function () { pilih(-1, true); });
	});
})();
