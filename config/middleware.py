from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect

LIBRE = ('/static/', '/media/', '/password/', '/logout/', '/seguransa/', '/login/')

PERMISSIONS_POLICY = ('accelerometer=(), autoplay=(), camera=(), display-capture=(), geolocation=(), gyroscope=(), '
	'magnetometer=(), microphone=(), payment=(), usb=(), interest-cohort=()')
# CSP: script deit husi sistema rasik (la iha inline/eval); style inline permite (atributu style); la iha framing/form externu
CSP_BASE = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; "
	"connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'; manifest-src 'self'")
CSP_ADMIN = CSP_BASE.replace("script-src 'self'", "script-src 'self' 'unsafe-inline'")        # Django admin uza script inline


def csp_header(request):
	"""(naran header, valór) ba CSP tuir mode (enforce | report-only | off) ka None."""
	mode = getattr(settings, 'CSP_MODE', 'enforce')
	if mode not in ('enforce', 'report-only'):
		return None
	valor = CSP_ADMIN if request.path.startswith('/' + getattr(settings, 'ADMIN_URL', 'admin/')) else CSP_BASE
	if not settings.DEBUG:
		valor += '; upgrade-insecure-requests'
	return ('Content-Security-Policy' if mode == 'enforce' else 'Content-Security-Policy-Report-Only'), valor


class SeguransaMiddleware:
	"""1) Password foun tenke troka uluk. 2) Peran sensitivu tenke iha 2FA (se DJANGO_2FA_WAJIBA). 3) Header seguransa no la cache pájina privadu."""

	def __init__(self, get_response):
		self.get_response = get_response

	def __call__(self, request):
		user = getattr(request, 'user', None)
		autentikadu = user is not None and user.is_authenticated
		if autentikadu and not request.path.startswith(LIBRE):
			scope = self._scope(user)
			if scope and scope.troka_password:
				messages.warning(request, 'Favór troka password uluk molok kontinua.')
				return redirect('change-password')
			if scope and self._password_remata(user, scope):
				messages.warning(request, 'Ita-nia password to\'o tempu atu troka (remata ona). Favór troka password foun.')
				return redirect('change-password')
			if getattr(settings, 'SPBD_2FA_AKTIVU', False) and getattr(settings, 'SPBD_2FA_WAJIBA', False) and self._wajiba(user):
				messages.warning(request, 'Peran ida-ne\'e tenke aktiva autentikasaun rua faktór (2FA) molok kontinua.')
				return redirect('seguransa-2fa')
		response = self.get_response(request)
		if not request.path.startswith(('/static/', '/media/')):
			response['Permissions-Policy'] = PERMISSIONS_POLICY
			response['Cross-Origin-Resource-Policy'] = 'same-origin'
			response['X-Permitted-Cross-Domain-Policies'] = 'none'
			csp = csp_header(request)
			if csp:
				response[csp[0]] = csp[1]
			if autentikadu or request.path.startswith(('/login/', '/seguransa/', '/password/')):
				response['Cache-Control'] = 'no-store, private'      # la rai pájina privadu iha cache browser
				response['Pragma'] = 'no-cache'
		return response

	@staticmethod
	def _scope(user):
		from user.models import UserScope
		return UserScope.objects.filter(user=user).only('troka_password', 'password_troka_iha').first()

	@staticmethod
	def _password_remata(user, scope):
		"""Password liu tempu maksimu (180 loron; sensitivu 90 loron). Data baze = bainhira uzuáriu hetan fiar primeira vez."""
		from datetime import timedelta
		from django.utils import timezone
		from config.sesaun import sensitivu
		maks = settings.PASSWORD_MAX_SENSITIVU_LORON if sensitivu(user) else settings.PASSWORD_MAX_LORON
		if not maks:
			return False
		if scope.password_troka_iha is None:
			scope.password_troka_iha = timezone.now()
			scope.save(update_fields=['password_troka_iha'])
			return False
		return timezone.now() - scope.password_troka_iha > timedelta(days=maks)

	@staticmethod
	def _wajiba(user):
		from config import roles
		from config.models import Totp
		from config.user_utils import c_user_group
		if c_user_group(user) not in (roles.ADMIN, roles.PRESIDENTE, roles.SEKRETARIA):
			return False
		return not Totp.objects.filter(user=user, aktivu=True).exists()
