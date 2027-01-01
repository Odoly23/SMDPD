import datetime
from django.urls import reverse
from config import roles
from config.tests import BaseData
from membro.models import Alokasaun


class NomeasaunTests(BaseData):
	"""Despacho (PDF), xavi, terminasaun no login opsionál iha pozisaun."""
	PDF = b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF'

	def setUp(self):
		super().setUp()
		import tempfile
		from django.test import override_settings
		self._tmp = tempfile.mkdtemp()
		self._ov = override_settings(PRIVATE_MEDIA_ROOT=self._tmp)
		self._ov.enable()
		self.addCleanup(self._ov.disable)
		self.addCleanup(__import__('shutil').rmtree, self._tmp, True)

	def pdf(self, nama='d.pdf', isi=None):
		from django.core.files.uploadedfile import SimpleUploadedFile
		return SimpleUploadedFile(nama, isi or self.PDF, content_type='application/pdf')

	def dados(self, **extra):
		d = {'membro': self.m1.pk, 'nivel': 'Nasional', 'pozisaun': 'Vice 1', 'data_hahu': '2026-01-01', 'ativu': 'Sim',
			'disp_number': 'DSP-01/2026'}
		d.update(extra)
		return d

	def kria(self, **extra):
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(file=self.pdf(), **extra))
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context['form'].errors)
		return Alokasaun.objects.get(nivel='Nasional', pozisaun='Vice 1')

	def test_despacho_rai_no_hare(self):
		a = self.kria()
		self.assertEqual(a.disp_number, 'DSP-01/2026')
		r = self.client.get(reverse('alokasaun-pdf', args=[a.pk]))
		self.assertEqual(r.status_code, 200)
		self.assertEqual(r['Content-Type'], 'application/pdf')
		self.assertIn('no-store', r['Cache-Control'])
		self.assertEqual(self.client.get(reverse('alokasaun-detail', args=[a.pk])).status_code, 200)

	def test_file_la_pdf_tolak(self):
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(file=self.pdf('x.pdf', b'MZ\x90 bukan pdf')))
		self.assertEqual(r.status_code, 200)
		self.assertIn('file', r.context['form'].errors)
		self.assertFalse(Alokasaun.objects.exists())

	def test_pdf_la_publiku_no_presiza_login(self):
		a = self.kria()
		self.client.logout()
		self.assertEqual(self.client.get(reverse('alokasaun-pdf', args=[a.pk])).status_code, 302)

	def test_xavi_bloku_edita_no_hamoos(self):
		a = self.kria()
		self.client.post(reverse('alokasaun-xavi', args=[a.pk]))
		a.refresh_from_db()
		self.assertTrue(a.is_confirm)
		self.client.post(reverse('alokasaun-del', args=[a.pk]))
		self.assertTrue(Alokasaun.objects.filter(pk=a.pk).exists())
		r = self.client.get(reverse('alokasaun-update', args=[a.pk]))
		self.assertEqual(r.status_code, 302)
		self.client.post(reverse('alokasaun-xavi', args=[a.pk]))        # loke fali
		self.client.post(reverse('alokasaun-del', args=[a.pk]))
		self.assertFalse(Alokasaun.objects.filter(pk=a.pk).exists())

	def test_termina_ho_razaun(self):
		a = self.kria()
		r = self.client.post(reverse('alokasaun-termina', args=[a.pk]), {'data_termina': '2026-06-01', 'reason': 'Renuncia'})
		self.assertEqual(r.status_code, 302)
		a.refresh_from_db()
		self.assertEqual((a.ativu, a.reason, str(a.data_termina)), ('Lae', 'Renuncia', '2026-06-01'))
		r = self.client.post(reverse('alokasaun-termina', args=[a.pk]), {'data_termina': '2025-01-01', 'reason': 'x'})
		self.assertEqual(r.status_code, 302)        # termina ona: la altera fali

	def test_termina_data_molok_hahu_tolak(self):
		a = self.kria()
		r = self.client.post(reverse('alokasaun-termina', args=[a.pk]), {'data_termina': '2025-01-01', 'reason': 'x'})
		self.assertEqual(r.status_code, 200)
		self.assertIn('data_termina', r.context['form'].errors)

	def test_login_opsionál_departamentu(self):
		from user.models import UserScope
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(nivel='Departamentu', pozisaun='Koordenador',
			departamentu=self.dep.pk, kria_login='on'))
		self.assertEqual(r.status_code, 200)
		self.assertIn('Password', r.content.decode())
		self.assertTrue(UserScope.objects.filter(membro=self.m1).exists())

	def test_la_kria_login_se_la_hili(self):
		from user.models import UserScope
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(nivel='Departamentu', pozisaun='Koordenador', departamentu=self.dep.pk))
		self.assertEqual(r.status_code, 302)
		self.assertFalse(UserScope.objects.filter(membro=self.m1).exists())

	def test_login_nasionál_la_kria_husi_pozisaun(self):
		from user.models import UserScope
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(pozisaun='Presidente', kria_login='on'))
		self.assertEqual(r.status_code, 302)
		self.assertFalse(UserScope.objects.filter(membro=self.m1).exists())

	def test_pres_dep_la_bele_xavi_departamentu_seluk(self):
		a = Alokasaun.objects.create(membro=self.m1, nivel='Departamentu', pozisaun='Membru', departamentu=self.dep2, data_hahu=datetime.date(2026, 1, 1))
		self.login(roles.PRES_DEP)
		self.assertEqual(self.client.post(reverse('alokasaun-xavi', args=[a.pk])).status_code, 403)
		self.assertEqual(self.client.get(reverse('alokasaun-termina', args=[a.pk])).status_code, 403)


class TerminaTombolTests(BaseData):
	def test_tombol_termina_depois_xavi_no_antes(self):
		self.login(roles.SEKRETARIA)
		a = Alokasaun.objects.create(membro=self.m1, nivel='Nasional', pozisaun='Vice 1', data_hahu=datetime.date(2026, 1, 1), is_confirm=True)
		html = self.client.get(reverse('struktura-list', args=['nasional'])).content.decode()
		self.assertIn(reverse('alokasaun-termina', args=[a.pk]), html)
		self.assertIn(reverse('alokasaun-detail', args=[a.pk]), html)
		b = Alokasaun.objects.create(membro=self.m2, nivel='Nasional', pozisaun='Vice 2', data_hahu=datetime.date(2026, 1, 1))
		html = self.client.get(reverse('struktura-list', args=['nasional'])).content.decode()
		self.assertIn(reverse('alokasaun-termina', args=[b.pk]), html)          # Termina mós bele antes xavi
