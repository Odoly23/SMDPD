"""Verifikasaun seguransa adisionál ba `manage.py check --deploy`."""
from django.conf import settings
from django.core.checks import Tags, Warning, register


@register(Tags.security, deploy=True)
def verifika_seguransa_spbd(app_configs, **kwargs):
	avizu = []
	if getattr(settings, 'SPBD_2FA_AKTIVU', False) and not getattr(settings, 'FIELD_KEY', ''):
		avizu.append(Warning('DJANGO_FIELD_KEY seidauk define: segredu 2FA enkriptadu ho xave dérivadu husi SECRET_KEY.',
			hint='Define DJANGO_FIELD_KEY (Fernet.generate_key()) iha .env; se la, troka SECRET_KEY sei halo 2FA la bele uza.', id='spbd.W001'))
	if getattr(settings, 'SPBD_2FA_AKTIVU', False) and not getattr(settings, 'SPBD_2FA_WAJIBA', False):
		avizu.append(Warning('2FA la obrigatóriu ba Admin/Presidente/Sekretaria.', hint='Define DJANGO_2FA_WAJIBA=True.', id='spbd.W002'))
	if getattr(settings, 'CSP_MODE', 'enforce') != 'enforce':
		avizu.append(Warning('Content-Security-Policy la enforce.', hint='Define DJANGO_CSP=enforce (ka hasai variavel).', id='spbd.W003'))
	if '*' in settings.ALLOWED_HOSTS:
		avizu.append(Warning("ALLOWED_HOSTS ho '*'.", hint='Hatudu domíniu loos deit.', id='spbd.W004'))
	return avizu
