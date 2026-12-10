/* Form anunsiu: hatudu deit kampu alvu tuir audiéntsia ne'ebé hili. */
$(function () {
	function alvu() {
		var a = ($('#id_audiens').val() || '').toLowerCase();
		$('.alvu-munisipiu, .alvu-organizasaun, .alvu-departamentu').hide();
		if (a !== 'hotu') { $('.alvu-' + a).show(); }
	}
	$('#id_audiens').on('change', alvu);
	alvu();
});
