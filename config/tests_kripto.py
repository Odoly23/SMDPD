import os
from unittest import mock
from cryptography.fernet import Fernet
from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection
from django.test import Client, SimpleTestCase, override_settings
from django.urls import reverse
from config import kripto, roles, totp
from config.models import Totp
from config.tests import BaseData


def mentah(pk):
	with connection.cursor() as c:
		c.execute('SELECT secret FROM config_totp WHERE id=%s', [pk])
		return c.fetchone()[0]


@override_settings(SPBD_2FA_AKTIVU=True)
class KriptoTests(BaseData):
	def test_rai_enkriptadu_lee_klaru(self):
		secret = totp.gera_secret()
		t = Totp.objects.create(user=self.users[roles.PRESIDENTE], secret=secret)
		raw = mentah(t.pk)
		self.assertTrue(raw.startswith('enc1:'))
		self.assertNotIn(secret, raw)
		self.assertEqual(Totp.objects.get(pk=t.pk).secret, secret)

	def test_enkripta_la_hanesan_kada_dala(self):
		self.assertNotEqual(kripto.enkripta('ABC'), kripto.enkripta('ABC'))      # IV aleatóriu

	def test_valor_antigu_plaintext_lee_no_enkripta_bainhira_rai(self):
		t = Totp.objects.create(user=self.users[roles.PRESIDENTE], secret='X' * 32)
		with connection.cursor() as c:
			c.execute('UPDATE config_totp SET secret=%s WHERE id=%s', ['JBSWY3DPEHPK3PXP', t.pk])       # simula dadus antigu
		self.assertEqual(Totp.objects.get(pk=t.pk).secret, 'JBSWY3DPEHPK3PXP')
		obj = Totp.objects.get(pk=t.pk)
		obj.save(update_fields=['secret'])
		self.assertTrue(mentah(t.pk).startswith('enc1:'))
		self.assertEqual(Totp.objects.get(pk=t.pk).secret, 'JBSWY3DPEHPK3PXP')

	def test_dadus_aat_la_bele_dekripta(self):
		t = Totp.objects.create(user=self.users[roles.PRESIDENTE], secret='JBSWY3DPEHPK3PXP')
		with connection.cursor() as c:
			c.execute('UPDATE config_totp SET secret=%s WHERE id=%s', [mentah(t.pk)[:-4] + 'AAAA', t.pk])
		with self.assertLogs('config.kripto', level='ERROR'):
			self.assertEqual(Totp.objects.get(pk=t.pk).secret, '')
		self.assertIsNone(totp.verifika('', '123456'))      # 2FA la hetan segredu -> la valida (la crash)

	def test_xave_rasik_no_rotasaun(self):
		k1, k2 = Fernet.generate_key().decode(), Fernet.generate_key().decode()
		with override_settings(FIELD_KEY=k1):
			t = Totp.objects.create(user=self.users[roles.PRESIDENTE], secret='JBSWY3DPEHPK3PXP')
			self.assertEqual(Totp.objects.get(pk=t.pk).secret, 'JBSWY3DPEHPK3PXP')
		with override_settings(FIELD_KEY=k2):
			with self.assertLogs('config.kripto', level='ERROR'):
				self.assertEqual(Totp.objects.get(pk=t.pk).secret, '')                 # xave sala la bele
		with override_settings(FIELD_KEY=k2 + ',' + k1):                                  # rotasaun: xave foun uluk, antigu mantein
			self.assertEqual(Totp.objects.get(pk=t.pk).secret, 'JBSWY3DPEHPK3PXP')
			obj = Totp.objects.get(pk=t.pk); obj.save(update_fields=['secret'])

	def test_2fa_login_sei_la_o_ho_enkripsaun(self):
		u = self.users[roles.PRESIDENTE]
		secret = totp.gera_secret()
		Totp.objects.create(user=u, secret=secret, aktivu=True)
		c = Client()
		r = c.post(reverse('login'), {'username': roles.PRESIDENTE, 'password': 'x-Senha-123'})
		self.assertRedirects(r, reverse('login-2fa'), fetch_redirect_response=False)
		r = c.post(reverse('login-2fa'), {'kode': totp.kode_agora(secret)})
		self.assertEqual(r.status_code, 302)
		self.assertEqual(c.get(reverse('home')).status_code, 200)

	def test_pájina_2fa_hatudu_qr_no_aktiva(self):
		c = Client()
		c.post(reverse('login'), {'username': roles.PRESIDENTE, 'password': 'x-Senha-123'})
		r = c.get(reverse('seguransa-2fa'))
		self.assertContains(r, '<svg')
		self.assertContains(r, 'QR code')
		t = Totp.objects.get(user=self.users[roles.PRESIDENTE])
		self.assertTrue(mentah(t.pk).startswith('enc1:'))          # segredu foun mós enkriptadu
		r = c.post(reverse('seguransa-2fa'), {'asaun': 'aktiva', 'kode': totp.kode_agora(t.secret)})
		self.assertContains(r, 'kodes-rekupera')
		self.assertTrue(Totp.objects.get(pk=t.pk).aktivu)


class CheckDeployTests(SimpleTestCase):
	def test_avizu_se_xave_la_define(self):
		from config.checks import verifika_seguransa_spbd
		with override_settings(FIELD_KEY='', SPBD_2FA_AKTIVU=True, SPBD_2FA_WAJIBA=False, CSP_MODE='report-only'):
			ids = {a.id for a in verifika_seguransa_spbd(None)}
		self.assertEqual(ids, {'spbd.W001', 'spbd.W002', 'spbd.W003'})
		with override_settings(FIELD_KEY=Fernet.generate_key().decode(), SPBD_2FA_AKTIVU=True, SPBD_2FA_WAJIBA=True, CSP_MODE='enforce', ALLOWED_HOSTS=['a.b']):
			self.assertEqual(verifika_seguransa_spbd(None), [])
