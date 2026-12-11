import io
import json
import os
import shutil
import sqlite3
import tempfile
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from config import backup, roles
from config.models import AuditLog
from config.tests import BaseData
from membro.models import Membro

PW = 'x-Senha-123'


class BackupTests(BaseData):
	@classmethod
	def setUpClass(cls):
		cls._priv = tempfile.mkdtemp()
		cls._ov = override_settings(PRIVATE_MEDIA_ROOT=cls._priv)
		cls._ov.enable()
		super().setUpClass()

	@classmethod
	def tearDownClass(cls):
		super().tearDownClass()
		cls._ov.disable()
		shutil.rmtree(cls._priv, ignore_errors=True)

	def baixa(self, formatu, pw=PW):
		self.login(roles.ADMIN)
		return self.client.post(reverse('backup-descarga'), {'formatu': formatu, 'password': pw})

	def test_admin_deit(self):
		for role in (roles.PRESIDENTE, roles.SEKRETARIA, roles.PRES_ORG, roles.SEKR_ORG, roles.KOORD_MUN):
			self.login(role)
			self.assertEqual(self.client.get(reverse('backup-index')).status_code, 403, role)
			self.assertEqual(self.client.post(reverse('backup-descarga'), {'formatu': 'json', 'password': PW}).status_code, 403, role)
			self.assertEqual(self.client.post(reverse('backup-restaura'), {}).status_code, 403, role)
		self.client.logout()
		self.assertEqual(self.client.get(reverse('backup-index')).status_code, 302)
		self.login(roles.ADMIN)
		self.assertEqual(self.client.get(reverse('backup-index')).status_code, 200)

	def test_descarga_nesesita_password_loos(self):
		r = self.baixa('json', pw='sala')
		self.assertEqual(r.status_code, 302)
		self.assertTrue(AuditLog.objects.filter(aksaun='Backup sala').exists())
		self.assertEqual(self.client.get(reverse('backup-descarga')).status_code, 405)

	def test_descarga_json_no_sql(self):
		r = self.baixa('json')
		self.assertEqual(r.status_code, 200)
		self.assertIn('attachment', r['Content-Disposition'])
		self.assertIn('no-store', r['Cache-Control'])
		dados = json.loads(b''.join(r.streaming_content).decode('utf-8'))
		self.assertTrue(any(d['model'] == 'membro.membro' for d in dados))
		self.assertFalse(any(d['model'] in ('sessions.session', 'auth.permission') for d in dados))
		r = self.baixa('sql')
		sql = b''.join(r.streaming_content).decode('utf-8')
		self.assertIn('CREATE TABLE "membro_membro"', sql)
		self.assertIn('Joao Silva', sql)
		self.assertTrue(AuditLog.objects.filter(aksaun='Backup Descarga').count() >= 2)
		self.assertEqual(self.client.post(reverse('backup-descarga'), {'formatu': 'exe', 'password': PW}).status_code, 302)

	def test_restaura_json_roundtrip(self):
		r = self.baixa('json')
		conteudu = b''.join(r.streaming_content)
		Membro.objects.all().delete()
		self.buat('Foun Depois', 'E-9999', self.mun1, self.post1, self.vil1, self.ald1)
		antes = Membro.objects.count()
		r = self.client.post(reverse('backup-restaura'), {'arkivu': SimpleUploadedFile('b.json', conteudu), 'konfirma': 'RESTAURA', 'password': PW})
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None))
		self.assertEqual(set(Membro.objects.values_list('nome', flat=True)), {'Joao Silva', 'Maria Costa'})
		self.assertNotEqual(antes, 0)
		self.assertTrue(User.objects.filter(username=roles.ADMIN).exists())
		self.assertTrue(list(backup.pasta_seguransa().glob('antes-restaura_*')))          # kopia seguransa
		self.assertTrue(AuditLog.objects.filter(aksaun='Backup Restaura').exists())

	def test_restaura_tolak_konfirma_password_no_file_sala(self):
		self.login(roles.ADMIN)
		bom = SimpleUploadedFile('b.json', b'[]')
		for dados in ({'konfirma': 'lae', 'password': PW}, {'konfirma': 'RESTAURA', 'password': 'sala'}):
			self.client.post(reverse('backup-restaura'), {'arkivu': SimpleUploadedFile('b.json', b'[]'), **dados})
			self.assertEqual(Membro.objects.count(), 2)
		self.client.post(reverse('backup-restaura'), {'arkivu': SimpleUploadedFile('b.exe', b'x'), 'konfirma': 'RESTAURA', 'password': PW})
		self.assertEqual(Membro.objects.count(), 2)

	def test_json_la_loos_la_muda_database(self):
		self.login(roles.ADMIN)
		for isi in (b'bukan json', b'[]', b'{"a": 1}', b'[{"model": "laiha.laiha", "fields": {}}]',
				b'[{"model": "membro.membro", "fields": {"nome": "X"}}]'):                 # laiha Admin iha backup
			r = self.client.post(reverse('backup-restaura'), {'arkivu': SimpleUploadedFile('b.json', isi), 'konfirma': 'RESTAURA', 'password': PW})
			self.assertEqual(r.status_code, 302)
			self.assertEqual(Membro.objects.count(), 2, isi)
			self.assertTrue(User.objects.filter(username=roles.ADMIN).exists())

	def test_sql_authorizer_blokeia_attach_no_trigger(self):
		for ruim in ("ATTACH DATABASE '/tmp/spbd_x.db' AS x;", "CREATE TRIGGER t AFTER INSERT ON a BEGIN SELECT 1; END;",
				"PRAGMA writable_schema=ON;", "CREATE VIEW v AS SELECT 1;"):
			p = backup.tmp_file('.sql')
			with open(p, 'w') as f:
				f.write('CREATE TABLE a (id integer);\n' + ruim + '\n')
			with self.assertRaises(backup.BackupErru):
				backup.le_sql_ba_temporariu(p)
			os.unlink(p)
		self.assertFalse(os.path.exists('/tmp/spbd_x.db'))

	def test_sql_restaura_ba_destinu_temporáriu(self):
		p = backup.tmp_file('.sql')
		backup.dump_sql(p)
		src = backup.le_sql_ba_temporariu(p)                           # validu: iha tabela báziku no Admin
		self.assertEqual(src.execute('select count(*) from membro_membro').fetchone()[0], 2)
		dest = sqlite3.connect(':memory:')
		src.backup(dest)
		self.assertEqual(dest.execute("select nome from membro_membro order by nome").fetchall(), [('Joao Silva',), ('Maria Costa',)])
		os.unlink(p)
		# sql sein Admin ka tabela báziku: tolak
		p2 = backup.tmp_file('.sql')
		with open(p2, 'w') as f:
			f.write('CREATE TABLE django_migrations (id integer); CREATE TABLE auth_user (id integer); CREATE TABLE membro_membro (id integer);')
		with self.assertRaises(backup.BackupErru):
			backup.le_sql_ba_temporariu(p2)
		os.unlink(p2)
