from django.db import connection
from django.test import Client, override_settings
from django.urls import reverse
from unittest import mock
from config.tests import BaseData


class OpsTests(BaseData):
	def test_healthz_públiku_no_minimu(self):
		r = Client().get(reverse('healthz'))
		self.assertEqual((r.status_code, r.json()), (200, {'status': 'ok'}))
		self.assertNotIn('Set-Cookie', r.headers if hasattr(r, 'headers') else {})

	def test_healthz_503_se_database_aat(self):
		with mock.patch.object(connection, 'cursor', side_effect=RuntimeError('db mate')):
			r = Client().get(reverse('healthz'))
		self.assertEqual((r.status_code, r.json()), (503, {'status': 'erru'}))
		self.assertNotIn('db mate', r.content.decode())            # la hatudu detallu internu

	def test_security_txt_aktiva_se_kontaktu_iha(self):
		self.assertEqual(Client().get('/.well-known/security.txt').status_code, 404)
		with override_settings(SECURITY_CONTACT='seguransa@ezemplu.tl'):
			r = Client().get('/.well-known/security.txt')
		self.assertEqual(r.status_code, 200)
		txt = r.content.decode()
		self.assertIn('Contact: mailto:seguransa@ezemplu.tl', txt)
		self.assertIn('Expires: ', txt)
		self.assertTrue(r['Content-Type'].startswith('text/plain'))
		with override_settings(SECURITY_CONTACT='https://ezemplu.tl/seguransa'):
			self.assertIn('Contact: https://ezemplu.tl/seguransa', Client().get('/.well-known/security.txt').content.decode())
