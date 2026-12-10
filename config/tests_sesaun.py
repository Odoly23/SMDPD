import time
from unittest import mock
from django.conf import settings
from django.contrib.auth.models import User
from django.test import Client, override_settings
from django.urls import reverse
from config import roles
from config.models import LoginLog, LoginTentativa
from config.sesaun import browser_hash, limite_sesaun
from config.tests import BaseData

UA_CHROME = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
UA_CHROME_BARU = UA_CHROME.replace('120.0.0.0', '131.0.6778.86')
UA_FIREFOX = 'Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0'


class SesaunTests(BaseData):
	def entra(self, role, ua=UA_CHROME):
		c = Client(HTTP_USER_AGENT=ua)
		self.assertEqual(c.post(reverse('login'), {'username': role, 'password': 'x-Senha-123'}).status_code, 302)
		return c

	def sesaun(self, c, **kw):
		s = c.session
		for k, v in kw.items():
			s[k] = v
		s.save()

	def test_login_tau_tempu_komesa_no_browser(self):
		c = self.entra(roles.KOORD_SUKU)
		s = c.session
		self.assertAlmostEqual(s['_login_ts'], time.time(), delta=10)
		self.assertEqual(s['_ua'], browser_hash(type('R', (), {'META': {'HTTP_USER_AGENT': UA_CHROME}})()))

	def test_limite_tuir_peran(self):
		for role, esperadu in ((roles.ADMIN, (20 * 60, 8 * 3600)), (roles.PRESIDENTE, (20 * 60, 8 * 3600)), (roles.SEKRETARIA, (20 * 60, 8 * 3600)),
				(roles.KOORD_SUKU, (60 * 60, 12 * 3600)), (roles.PRES_ORG, (60 * 60, 12 * 3600))):
			self.assertEqual(limite_sesaun(self.users[role]), esperadu, role)

	def test_idle_sensitivu_sai_lalais(self):
		c = self.entra(roles.PRESIDENTE)
		self.assertEqual(c.get(reverse('home')).status_code, 200)
		self.sesaun(c, _last=time.time() - 21 * 60)                   # 21 minutu la uza > 20
		r = c.get(reverse('home'))
		self.assertEqual(r.status_code, 302)
		self.assertTrue(r['Location'].startswith('/login/'))
		self.assertEqual(c.get(reverse('home')).status_code, 302)       # sesaun mate
		self.assertTrue(LoginLog.objects.filter(hasil='Sesaun idle', username=roles.PRESIDENTE).exists())

	def test_peran_ordináriu_idle_60_minutu(self):
		c = self.entra(roles.KOORD_SUKU)
		self.sesaun(c, _last=time.time() - 30 * 60)                   # 30 minutu: sei OK ba peran ordináriu
		self.assertEqual(c.get(reverse('home')).status_code, 200)
		self.sesaun(c, _last=time.time() - 61 * 60)
		self.assertEqual(c.get(reverse('home')).status_code, 302)

	def test_uza_kontinua_renova_idle_maibé_absolutu_la(self):
		c = self.entra(roles.KOORD_SUKU)
		self.sesaun(c, _login_ts=time.time() - 12 * 3600 - 5, _last=time.time())     # aktivu agora, maibé liu 12 oras
		r = c.get(reverse('home'))
		self.assertEqual(r.status_code, 302)
		self.assertTrue(LoginLog.objects.filter(hasil='Sesaun limite').exists())
		c2 = self.entra(roles.PRESIDENTE)
		self.sesaun(c2, _login_ts=time.time() - 9 * 3600, _last=time.time())          # sensitivu: 8 oras
		self.assertEqual(c2.get(reverse('home')).status_code, 302)

	def test_uza_normál_la_sai(self):
		c = self.entra(roles.PRESIDENTE)
		for _ in range(3):
			self.assertEqual(c.get(reverse('home')).status_code, 200)

	def test_ikatan_browser(self):
		c = self.entra(roles.KOORD_SUKU)
		c.defaults['HTTP_USER_AGENT'] = UA_CHROME_BARU                    # Chrome versaun foun: la sai
		self.assertEqual(c.get(reverse('home')).status_code, 200)
		c.defaults['HTTP_USER_AGENT'] = UA_FIREFOX                        # browser seluk ho cookie hanesan: sai
		r = c.get(reverse('home'))
		self.assertEqual(r.status_code, 302)
		self.assertTrue(LoginLog.objects.filter(hasil='Sesaun browser').exists())

	@override_settings(SESSION_IKATAN_BROWSER=False)
	def test_ikatan_browser_bele_taka(self):
		c = self.entra(roles.KOORD_SUKU)
		c.defaults['HTTP_USER_AGENT'] = UA_FIREFOX
		self.assertEqual(c.get(reverse('home')).status_code, 200)

	def test_sesaun_antigu_la_sai_hotu(self):
		"""Sesaun sein _login_ts (molok fitur ne'e): komesa konta husi agora, la sai."""
		c = self.entra(roles.KOORD_SUKU)
		s = c.session
		for k in ('_login_ts', '_last', '_ua'):
			s.pop(k, None)
		s.save()
		self.assertEqual(c.get(reverse('home')).status_code, 200)
		self.assertIn('_login_ts', c.session)

	def test_mensajen_wainhira_sai(self):
		c = self.entra(roles.PRESIDENTE)
		self.sesaun(c, _last=time.time() - 25 * 60)
		r = c.get(reverse('home'), follow=True)
		self.assertContains(r, 'la uza')

	def test_cookie_iha_umur(self):
		c = Client(HTTP_USER_AGENT=UA_CHROME)
		r = c.post(reverse('login'), {'username': roles.KOORD_SUKU, 'password': 'x-Senha-123'})
		ck = r.cookies[settings.SESSION_COOKIE_NAME]
		self.assertEqual(ck['max-age'], settings.SESSION_COOKIE_AGE)           # Max-Age eksplísitu (la deit cookie sesaun)
		self.assertTrue(ck['expires'])
		self.assertTrue(ck['httponly'] and ck['samesite'] == 'Lax')
		r = Client().get(reverse('login'))
		ck = r.cookies[settings.CSRF_COOKIE_NAME]
		self.assertEqual(ck['max-age'], settings.CSRF_COOKIE_AGE)
		self.assertTrue(ck['httponly'])

	def test_komputadór_públiku_sai_bainhira_taka_browser(self):
		c = Client(HTTP_USER_AGENT=UA_CHROME)
		r = c.post(reverse('login'), {'username': roles.KOORD_SUKU, 'password': 'x-Senha-123', 'publiku': 'on'})
		self.assertEqual(r.status_code, 302)
		self.assertEqual(r.cookies[settings.SESSION_COOKIE_NAME]['max-age'], '')           # cookie sesaun deit (sein Max-Age)
		self.assertTrue(c.session.get_expire_at_browser_close())
		self.assertEqual(c.get(reverse('home')).status_code, 200)

	def test_prefiksu_host_iha_produksaun(self):
		"""Iha produksaun (DEBUG=False) cookie hetan prefiksu __Host- (Secure, Path=/, laiha Domain)."""
		import importlib, os
		from unittest import mock as m
		with m.patch.dict(os.environ, {'DJANGO_DEBUG': 'False', 'DJANGO_SECRET_KEY': 'k' * 60}):
			import Core.settings as S
			dados = importlib.reload(S)
			try:
				self.assertEqual((dados.SESSION_COOKIE_NAME, dados.CSRF_COOKIE_NAME), ('__Host-spbd_sid', '__Host-spbd_csrf'))
				self.assertTrue(dados.SESSION_COOKIE_SECURE and dados.CSRF_COOKIE_SECURE)
				self.assertFalse(hasattr(dados, 'SESSION_COOKIE_DOMAIN'))        # laiha Domain: syarat __Host-
			finally:
				importlib.reload(S)

	# ---- limite IP ----
	def test_limite_ip_hotu_username(self):
		c = Client(REMOTE_ADDR='10.9.9.9')
		with override_settings(LOGIN_MAKSIMU_IP=6):
			for i in range(6):
				c.post(reverse('login'), {'username': f'laiha{i}', 'password': 'sala'})      # username diferente hotu
			r = c.post(reverse('login'), {'username': roles.KOORD_SUKU, 'password': 'x-Senha-123'})
		self.assertEqual(r.status_code, 429)                                                     # IP bloku maske password loos
		outro = Client(REMOTE_ADDR='10.9.9.10')
		self.assertEqual(outro.post(reverse('login'), {'username': roles.KOORD_SUKU, 'password': 'x-Senha-123'}).status_code, 302)

	def test_login_susesu_la_hamoos_kontador_ip(self):
		c = Client(REMOTE_ADDR='10.9.9.8')
		with override_settings(LOGIN_MAKSIMU_IP=4):
			for i in range(3):
				c.post(reverse('login'), {'username': f'laiha{i}', 'password': 'sala'})
			self.assertEqual(c.post(reverse('login'), {'username': roles.KOORD_SUKU, 'password': 'x-Senha-123'}).status_code, 302)   # login loos
			c.logout()
			c.post(reverse('login'), {'username': 'laiha9', 'password': 'sala'})                  # tentativa 4 -> bloku IP
			self.assertEqual(c.post(reverse('login'), {'username': roles.KOORD_SUKU, 'password': 'x-Senha-123'}).status_code, 429)


class PasswordRemataTests(BaseData):
	def entra(self, role):
		c = Client()
		self.assertEqual(c.post(reverse('login'), {'username': role, 'password': 'x-Senha-123'}).status_code, 302)
		return c

	def scope(self, role):
		return self.users[role].scope

	def test_baze_tempu_komesa_bainhira_uza_primeiru(self):
		c = self.entra(roles.KOORD_SUKU)
		self.assertIsNone(self.scope(roles.KOORD_SUKU).password_troka_iha)
		self.assertEqual(c.get(reverse('home')).status_code, 200)
		self.scope(roles.KOORD_SUKU).refresh_from_db()
		self.assertIsNotNone(User.objects.get(username=roles.KOORD_SUKU).scope.password_troka_iha)

	def test_password_liu_180_loron_tenke_troka(self):
		from datetime import timedelta
		from django.utils import timezone
		c = self.entra(roles.KOORD_SUKU)
		sc = self.scope(roles.KOORD_SUKU)
		sc.password_troka_iha = timezone.now() - timedelta(days=179)
		sc.save()
		self.assertEqual(c.get(reverse('home')).status_code, 200)
		sc.password_troka_iha = timezone.now() - timedelta(days=181)
		sc.save()
		r = c.get(reverse('home'))
		self.assertRedirects(r, reverse('change-password'), fetch_redirect_response=False)
		self.assertEqual(c.get(reverse('change-password')).status_code, 200)        # pájina troka password la blokeia

	def test_sensitivu_90_loron(self):
		from datetime import timedelta
		from django.utils import timezone
		c = self.entra(roles.SEKRETARIA)
		sc = self.scope(roles.SEKRETARIA)
		sc.password_troka_iha = timezone.now() - timedelta(days=91)
		sc.save()
		self.assertRedirects(c.get(reverse('home')), reverse('change-password'), fetch_redirect_response=False)

	def test_troka_password_hamoos_remata(self):
		from datetime import timedelta
		from django.utils import timezone
		c = self.entra(roles.KOORD_SUKU)
		sc = self.scope(roles.KOORD_SUKU)
		sc.password_troka_iha = timezone.now() - timedelta(days=400)
		sc.save()
		r = c.post(reverse('change-password'), {'old_password': 'x-Senha-123', 'new_password1': 'Foun-Seguru-2026!x', 'new_password2': 'Foun-Seguru-2026!x'})
		self.assertEqual(r.status_code, 302)
		sc.refresh_from_db()
		self.assertLess(timezone.now() - sc.password_troka_iha, timedelta(minutes=1))
		self.assertEqual(c.get(reverse('home')).status_code, 200)

	@override_settings(PASSWORD_MAX_LORON=0, PASSWORD_MAX_SENSITIVU_LORON=0)
	def test_bele_taka(self):
		from datetime import timedelta
		from django.utils import timezone
		c = self.entra(roles.KOORD_SUKU)
		sc = self.scope(roles.KOORD_SUKU)
		sc.password_troka_iha = timezone.now() - timedelta(days=999)
		sc.save()
		self.assertEqual(c.get(reverse('home')).status_code, 200)
