"""Kontrolu sesaun: idle (la uza), absolutu (tempu maksimu) no ikatan ba tipu browser.

- Idle: Admin/Presidente/Sekretaria 20 minutu, seluk 60 minutu (bele muda iha .env).
- Absolutu: 8 oras (sensitivu) ka 12 oras; liu ne'e tenke login fali maske uza kontinua.
- Ikatan browser: sesaun ligadu ba 'família' browser (sem númeru versaun); se cookie sesaun uza iha browser seluk -> sai.
Hotu-hotu rai iha sesaun server (database), la bele troka husi cliente.
"""
import hashlib
import re
import time
from urllib.parse import quote
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect

HASIL_LOG = {'idle': 'Sesaun idle', 'absolutu': 'Sesaun limite', 'browser': 'Sesaun browser'}
MENSAJEN = {
	'idle': 'Sesaun remata tanba la uza ba tempu naruk. Tama fali.',
	'absolutu': 'Sesaun remata tanba tempu maksimu to\'o ona. Tama fali.',
	'browser': 'Sesaun la loos ba browser ida-ne\'e. Tama fali.',
}
SENSITIVU = ('admin', 'presidente', 'sekretaria')


def sensitivu(user):
	from config.user_utils import c_user_group
	return c_user_group(user) in SENSITIVU


def limite_sesaun(user):
	"""(idle, absolutu) iha segundu tuir peran."""
	if sensitivu(user):
		return settings.SESSION_IDLE_SENSITIVU_MINUTES * 60, settings.SESSION_ABSOLUTU_SENSITIVU_ORA * 3600
	return settings.SESSION_IDLE_MINUTES * 60, settings.SESSION_ABSOLUTU_ORA * 3600


def browser_hash(request):
	"""Família browser: User-Agent sem digit (versaun muda dala ruma) -> hash badak."""
	ua = re.sub(r'[0-9._]+', '', request.META.get('HTTP_USER_AGENT', ''))[:300]
	return hashlib.sha256(ua.encode('utf-8', 'ignore')).hexdigest()[:16]


def komesa_sesaun(request):
	"""Bainhira login susesu: tau tempu komesa, uzu ikus no browser iha sesaun."""
	agora = time.time()
	request.session['_login_ts'] = agora
	request.session['_last'] = agora
	request.session['_ua'] = browser_hash(request)


class SesaunMiddleware:
	def __init__(self, get_response):
		self.get_response = get_response

	def __call__(self, request):
		user = getattr(request, 'user', None)
		if user is not None and user.is_authenticated:
			sebab = self._verifika(request, user)
			if sebab:
				from config.security import rai_log
				rai_log(request, user.username, HASIL_LOG[sebab], user=user)
				logout(request)
				messages.warning(request, MENSAJEN[sebab])
				destinu = request.get_full_path() if request.method == 'GET' else '/'
				return redirect(f"/login/?next={quote(destinu)}")
		return self.get_response(request)

	@staticmethod
	def _verifika(request, user):
		s = request.session
		agora = time.time()
		login_ts = s.setdefault('_login_ts', agora)       # sesaun antigu (molok fitur ne'e): komesa konta husi agora
		ikus = s.get('_last', agora)
		idle, absolutu = limite_sesaun(user)
		if agora - ikus > idle:
			return 'idle'
		if agora - login_ts > absolutu:
			return 'absolutu'
		if getattr(settings, 'SESSION_IKATAN_BROWSER', True) and s.setdefault('_ua', browser_hash(request)) != browser_hash(request):
			return 'browser'
		s['_last'] = agora
		return None
