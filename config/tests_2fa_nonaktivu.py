"""Versaun 1: 2FA la aktivu (fitur versaun 2). Login deit ho password; menu/pájina 2FA subar; kódigu mantein ba aktiva fali."""
import importlib
import os
from unittest import mock
from django.test import Client, SimpleTestCase, override_settings
from django.urls import reverse
from config import roles, totp
from config.models import Totp
from config.tests import BaseData


class DuaFaktorLaAktivuTests(BaseData):
	def test_defeitu_la_aktivu(self):
		from django.conf import settings
		self.assertFalse(settings.SPBD_2FA_AKTIVU)
		self.assertFalse(settings.SPBD_2FA_WAJIBA)

	def entra(self, role):
		c = Client()
		r = c.post(reverse('login'), {'username': role, 'password': 'x-Senha-123'})
		return c, r

	def test_login_deit_ho_password_maske_uzuariu_iha_totp_ativu(self):
		Totp.objects.create(user=self.users[roles.PRESIDENTE], secret=totp.gera_secret(), aktivu=True)
		c, r = self.entra(roles.PRESIDENTE)
		self.assertEqual(r.status_code, 302)
		self.assertNotEqual(r['Location'], reverse('login-2fa'))
		self.assertEqual(c.get(reverse('home')).status_code, 200)

	def test_pájina_login_2fa_la_iha(self):
		c = Client()
		self.assertEqual(c.get(reverse('login-2fa')).status_code, 404)
		s = c.session
		s['pre2fa'] = {'uid': self.users[roles.PRESIDENTE].pk, 'backend': 'django.contrib.auth.backends.ModelBackend', 'next': '/', 'ts': 9e12}
		s.save()
		self.assertEqual(c.post(reverse('login-2fa'), {'kode': '123456'}).status_code, 404)

	def test_pájina_seguransa_sein_2fa(self):
		c, _ = self.entra(roles.PRESIDENTE)
		r = c.get(reverse('seguransa-2fa'))
		self.assertEqual(r.status_code, 200)
		self.assertContains(r, 'Seguransa Konta')
		self.assertContains(r, reverse('change-password'))                 # troka password sei iha
		self.assertContains(r, reverse('sai-hotu'))                        # sai husi aparelhu hotu sei iha
		for la_iha in ('QR code', 'Aktiva 2FA', 'authenticator', '<svg'):
			self.assertNotContains(r, la_iha)
		self.assertFalse(Totp.objects.filter(user=self.users[roles.PRESIDENTE]).exists())      # la kria segredu
		r = c.post(reverse('seguransa-2fa'), {'asaun': 'aktiva', 'kode': '123456'})
		self.assertFalse(Totp.objects.filter(user=self.users[roles.PRESIDENTE]).exists())

	def test_menu_la_hatudu_2fa(self):
		c, _ = self.entra(roles.PRESIDENTE)
		html = c.get(reverse('home')).content.decode()
		self.assertNotIn('Seguransa (2FA)', html)
		self.assertNotIn('>2FA<', html)
		self.assertIn('Seguransa', html)

	def test_admin_la_hare_kolun_2fa_no_reset(self):
		Totp.objects.create(user=self.users[roles.KOORD_SUKU], secret=totp.gera_secret(), aktivu=True)
		c, _ = self.entra(roles.ADMIN)
		r = c.get(reverse('user-list'))
		self.assertNotContains(r, 'Reset 2FA')
		self.assertNotContains(r, '<th>2FA</th>')
		self.assertEqual(c.post(reverse('user-reset-2fa', args=[self.users[roles.KOORD_SUKU].pk])).status_code, 404)
		self.assertTrue(Totp.objects.filter(user=self.users[roles.KOORD_SUKU]).exists())

	@override_settings(SPBD_2FA_WAJIBA=True)
	def test_obrigatóriu_la_vale_se_fitur_la_aktivu(self):
		for role in (roles.ADMIN, roles.PRESIDENTE, roles.SEKRETARIA):
			c, _ = self.entra(role)
			self.assertEqual(c.get(reverse('home')).status_code, 200, role)

	def test_dadus_2fa_antigu_la_hamoos(self):
		t = Totp.objects.create(user=self.users[roles.PRESIDENTE], secret=totp.gera_secret(), aktivu=True)
		self.entra(roles.PRESIDENTE)
		self.assertTrue(Totp.objects.filter(pk=t.pk, aktivu=True).exists())      # mantein ba versaun 2

	@override_settings(SPBD_2FA_AKTIVU=True)
	def test_bele_aktiva_fali_ba_versaun_2(self):
		Totp.objects.create(user=self.users[roles.PRESIDENTE], secret=totp.gera_secret(), aktivu=True)
		c, r = self.entra(roles.PRESIDENTE)
		self.assertRedirects(r, reverse('login-2fa'), fetch_redirect_response=False)
		self.assertEqual(c.get(reverse('login-2fa')).status_code, 200)


class DuaFaktorKonfigTests(SimpleTestCase):
	def test_wajiba_la_vale_sein_aktivu(self):
		import Core.settings as S
		with mock.patch.dict(os.environ, {'DJANGO_DEBUG': 'True', 'DJANGO_2FA_WAJIBA': 'True', 'DJANGO_2FA_AKTIVU': 'False'}):
			d = importlib.reload(S)
			try:
				self.assertEqual((d.SPBD_2FA_AKTIVU, d.SPBD_2FA_WAJIBA), (False, False))
			finally:
				importlib.reload(S)
		with mock.patch.dict(os.environ, {'DJANGO_DEBUG': 'True', 'DJANGO_2FA_WAJIBA': 'True', 'DJANGO_2FA_AKTIVU': 'True'}):
			d = importlib.reload(S)
			try:
				self.assertEqual((d.SPBD_2FA_AKTIVU, d.SPBD_2FA_WAJIBA), (True, True))
			finally:
				importlib.reload(S)

	def test_avizu_2fa_la_mosu_se_la_aktivu(self):
		from config.checks import verifika_seguransa_spbd
		with override_settings(FIELD_KEY='', SPBD_2FA_AKTIVU=False, SPBD_2FA_WAJIBA=False, CSP_MODE='enforce', ALLOWED_HOSTS=['a.b']):
			self.assertEqual(verifika_seguransa_spbd(None), [])
