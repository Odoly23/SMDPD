/* Form pozisaun: hatudu unidade no pozisaun tuir nivel (lista pozisaun husi servidór: membro.models.POZISAUN_POR_NIVEL). */
$(function () {
	var el = document.getElementById('pozisaun-nivel');
	var POZISAUN = el ? JSON.parse(el.textContent) : {};
	function toggleUnit() {
		var n = ($('#id_nivel').val() || '').toLowerCase();
		$('.unit-departamentu, .unit-munisipiu, .unit-postu, .unit-suku, .unit-aldeia, .unit-organizasaun').hide();
		if (n) { $('.unit-' + n).show(); }
	}
	function filtraPozisaun() {
		var ok = POZISAUN[$('#id_nivel').val()] || [];
		$('#id_pozisaun option').each(function () {
			var v = $(this).val();
			$(this).prop('hidden', v !== '' && ok.indexOf(v) < 0).prop('disabled', v !== '' && ok.indexOf(v) < 0);
		});
		if (ok.indexOf($('#id_pozisaun').val()) < 0) { $('#id_pozisaun').val(''); }
	}
	$('#id_nivel').on('change', toggleUnit).on('change', filtraPozisaun);
	toggleUnit();
	filtraPozisaun();
});
