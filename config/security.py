"""Seguransa login: lokdaun tentativa sala (database), log login no helper IP.

Lokdaun: 5 tentativa sala iha 10 minutu ba kombinasaun username + IP -> bloku 10 minutu.
Hotu rai iha database (la depende ba cache/prosesu ida) no hetan log ba auditoria.
"""
import ipaddress
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.db import transaction
from django.dispatch import receiver
from django.utils import timezone

MAXIMU = 5
LAIRAN = timedelta(minutes=10)


def _ip_loos(valor):
	try:
		ipaddress.ip_address(valor)
		return valor
	except ValueError:
		return None


def ip_husi(request):
	if not request:
		return None
	if getattr(settings, 'TRUST_PROXY', False):
		xff = request.META.get('HTTP_X_FORWARDED_FOR', '')
		ip = _ip_loos(xff.split(',')[0].strip()) if xff else None
		if ip:
			return ip
	return _ip_loos(request.META.get('REMOTE_ADDR') or '')


def xave(username, ip):
	return f'{(username or "").strip().lower()[:150]}|{ip or "-"}'


def rai_log(request, username, hasil, user=None):
	from config.models import LoginLog
	LoginLog.objects.create(user=user, username=(username or '')[:150], ip=ip_husi(request) if ip_husi(request) else None,
		user_agent=((request.META.get('HTTP_USER_AGENT', '') if request else '') or '')[:200], hasil=hasil)


def xave_ip(ip):
	return f'ip:{ip or "-"}'


def _aktivu(xave):
	from config.models import LoginTentativa
	t = LoginTentativa.objects.filter(xave=xave).first()
	return bool(t and t.bloku_to and t.bloku_to > timezone.now())


def bloku(username, request):
	"""Bloku se kombinasaun username+IP ka IP rasik (hotu username) to'o limite tentativa sala."""
	ip = ip_husi(request)
	return _aktivu(xave(username, ip)) or _aktivu(xave_ip(ip))


def _soma(chave, maksimu):
	from config.models import LoginTentativa
	agora = timezone.now()
	with transaction.atomic():
		t, _ = LoginTentativa.objects.select_for_update().get_or_create(xave=chave, defaults={'ikus': agora})
		if agora - t.ikus > LAIRAN or (t.bloku_to and t.bloku_to <= agora):
			t.gagal, t.bloku_to = 0, None
		t.gagal += 1
		t.ikus = agora
		if t.gagal >= maksimu:
			t.bloku_to = agora + LAIRAN
		t.save()
	return t.gagal >= maksimu


def hatama_gagal(username, request):
	"""Soma tentativa sala ba username+IP (5) no ba IP (LOGIN_MAKSIMU_IP, defeitu 30); retorna se agora bloku."""
	ip = ip_husi(request)
	bloku_user = _soma(xave(username, ip), MAXIMU)
	bloku_ip = _soma(xave_ip(ip), getattr(settings, 'LOGIN_MAKSIMU_IP', 30)) if ip else False
	return bloku_user or bloku_ip


def hamoos_gagal(username, request):
	from config.models import LoginTentativa
	LoginTentativa.objects.filter(xave=xave(username, ip_husi(request))).delete()


@receiver(user_login_failed)
def _gagal(sender, credentials=None, request=None, **kw):
	username = (credentials or {}).get('username')
	hatama_gagal(username, request)
	rai_log(request, username, 'Sala')


@receiver(user_logged_in)
def _susesu(sender, request=None, user=None, **kw):
	if request is not None and hasattr(request, 'session'):
		from config.sesaun import komesa_sesaun
		komesa_sesaun(request)
	hamoos_gagal(getattr(user, 'username', ''), request)
	rai_log(request, getattr(user, 'username', ''), 'Susesu', user=user)


@receiver(user_logged_out)
def _sai(sender, request=None, user=None, **kw):
	if user is not None:
		rai_log(request, user.username, 'Sai', user=user)
