"""Enkripsaun field iha database (Fernet = AES-128-CBC + HMAC-SHA256). Uza ba segredu 2FA (TOTP).

Xave: `DJANGO_FIELD_KEY` (bele barak, separa ho vírgula; primeiru uza atu enkripta, hotu bele dekripta = rotasaun xave).
Se la define, xave dérivadu husi `DJANGO_SECRET_KEY` — produksaun tenke define xave rasik (ho `manage.py check --deploy` fo avizu).
Gera xave foun: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
Valór antigu sein prefiksu (plaintext) sei lee ho normál no enkripta bainhira rai fali.
"""
import base64
import hashlib
import logging
from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from django.conf import settings
from django.db import models

PREFIXU = 'enc1:'
log = logging.getLogger(__name__)


def _xave_derivadu():
	return base64.urlsafe_b64encode(hashlib.sha256(('spbd-field-key:' + settings.SECRET_KEY).encode()).digest())


def _fernet():
	xaves = [k.strip().encode() for k in (getattr(settings, 'FIELD_KEY', '') or '').split(',') if k.strip()]
	if not xaves:
		xaves = [_xave_derivadu()]
	return MultiFernet([Fernet(k) for k in xaves])


def enkripta(klaru):
	return PREFIXU + _fernet().encrypt(klaru.encode('utf-8')).decode('ascii')


def dekripta(valor):
	"""Return testu klaru; valór antigu sein prefiksu fila hanesan; la bele dekripta (xave sala/dadus aat) -> ''."""
	if not valor or not valor.startswith(PREFIXU):
		return valor
	try:
		return _fernet().decrypt(valor[len(PREFIXU):].encode('ascii')).decode('utf-8')
	except (InvalidToken, ValueError):
		log.error('Segredu la bele dekripta: xave DJANGO_FIELD_KEY sala ka dadus aat.')
		return ''


class SegredoField(models.CharField):
	"""CharField ne'ebé rai enkriptadu iha database no lee fila testu klaru."""

	def from_db_value(self, value, expression, connection):
		return dekripta(value) if value else value

	def get_prep_value(self, value):
		value = super().get_prep_value(value)
		if value and not str(value).startswith(PREFIXU):
			return enkripta(str(value))
		return value
