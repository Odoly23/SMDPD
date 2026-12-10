from django.test import Client, override_settings
from django.urls import reverse
from django.conf import settings
from config import roles
from config.middleware import CSP_BASE, csp_header
from config.tests import BaseData


class CspHeaderTests(BaseData):
	def hdr(self, url, role=None, **kw):
		c = Client()
		if role:
			c.force_login(self.users[role])
		return c.get(url, **kw)

	def test_csp_iha_pájina_login_no_privadu(self):
		for r in (self.hdr(reverse('login')), self.hdr(reverse('home'), roles.PRESIDENTE)):
			csp = r['Content-Security-Policy']
			for parte in ("default-src 'self'", "script-src 'self';", "object-src 'none'", "frame-ancestors 'none'", "base-uri 'self'", "form-action 'self'"):
				self.assertIn(parte, csp)
			self.assertNotIn("'unsafe-eval'", csp)
			self.assertNotIn("script-src 'self' 'unsafe-inline'", csp)

	def test_header_seluk(self):
		r = self.hdr(reverse('login'))
		self.assertEqual(r['Cross-Origin-Resource-Policy'], 'same-origin')
		self.assertEqual(r['Cross-Origin-Opener-Policy'], 'same-origin')
		self.assertEqual(r['X-Content-Type-Options'], 'nosniff')
		self.assertEqual(r['X-Frame-Options'], 'DENY')
		self.assertEqual(r['X-Permitted-Cross-Domain-Policies'], 'none')
		self.assertIn('geolocation=()', r['Permissions-Policy'])
		self.assertIn('Referrer-Policy', r)

	@override_settings(CSP_MODE='report-only')
	def test_mode_report_only(self):
		r = self.hdr(reverse('login'))
		self.assertNotIn('Content-Security-Policy', r)
		self.assertIn("default-src 'self'", r['Content-Security-Policy-Report-Only'])

	@override_settings(CSP_MODE='off')
	def test_mode_off(self):
		r = self.hdr(reverse('login'))
		self.assertNotIn('Content-Security-Policy', r)
		self.assertNotIn('Content-Security-Policy-Report-Only', r)

	@override_settings(DEBUG=False)
	def test_upgrade_insecure_requests_iha_produksaun(self):
		self.assertIn('upgrade-insecure-requests', self.hdr(reverse('login'))['Content-Security-Policy'])

	@override_settings(DEBUG=True)
	def test_dezenvolvimentu_sein_upgrade(self):
		self.assertNotIn('upgrade-insecure-requests', self.hdr(reverse('login'))['Content-Security-Policy'])

	def test_admin_django_script_inline_deit_iha_admin(self):
		r = self.hdr('/' + settings.ADMIN_URL)
		self.assertEqual(r.status_code, 302)
		req = type('R', (), {'path': '/' + settings.ADMIN_URL + 'auth/user/'})()
		self.assertIn("script-src 'self' 'unsafe-inline'", csp_header(req)[1])
		req = type('R', (), {'path': '/membro/'})()
		self.assertNotIn("'unsafe-inline'", csp_header(req)[1].split('style-src')[0])

	def test_la_iha_script_inline_iha_template(self):
		"""Template la bele iha <script> inline ka handler on*= (CSP la permite)."""
		import pathlib, re
		for f in pathlib.Path(settings.BASE_DIR).rglob('*.html'):
			if 'staticfiles' in f.parts or 'node_modules' in f.parts:
				continue
			txt = f.read_text(encoding='utf-8')
			self.assertFalse(re.search(r'<script(?![^>]*\bsrc=)(?![^>]*type=["\']application/json["\'])[^>]*>', txt), f'script inline iha {f}')
			self.assertFalse(re.search(r'\s on(click|change|submit|load|error|focus|blur|input|mouse\w+)\s*=', txt), f'handler inline iha {f}')
			self.assertNotIn('javascript:', txt, f)


class AdminLoginTests(BaseData):
	def test_login_admin_django_redirect_ba_login_sistema(self):
		c = Client()
		r = c.get('/' + settings.ADMIN_URL + 'login/?next=/' + settings.ADMIN_URL)
		self.assertEqual(r.status_code, 302)
		self.assertTrue(r['Location'].startswith(settings.LOGIN_URL.replace('login', '/login/') if False else '/login/'))
		r = c.post('/' + settings.ADMIN_URL + 'login/', {'username': roles.ADMIN, 'password': 'x-Senha-123', 'next': '/' + settings.ADMIN_URL})
		self.assertEqual(r.status_code, 302)
		self.assertTrue(r['Location'].startswith('/login/'))
		self.assertEqual(c.get(reverse('home')).status_code, 302)               # POST ba login admin la autentika

	def test_pájina_admin_la_iha_aksesu_sein_login_sistema(self):
		r = Client().get('/' + settings.ADMIN_URL)
		self.assertTrue(r['Location'].startswith('/' + settings.ADMIN_URL + 'login/') or r['Location'].startswith('/login/'))
		r = Client().get('/' + settings.ADMIN_URL, follow=True)
		self.assertEqual(r.redirect_chain[-1][0].split('?')[0], '/login/')
