import io
import shutil
import tempfile
from datetime import timedelta
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from config import roles
from config.audit import liu_limite
from config.models import AuditLog
from config.tests import BaseData
from membro.models import Membro


def jpeg_ho_gps(w=3000, h=2000, orientasaun=None):
	exif = Image.Exif()
	exif[0x010F] = 'MarkaTelemovel'
	exif[0x8825] = {1: 'S', 2: (8.0, 33.0, 0.0), 3: 'E', 4: (125.0, 34.0, 0.0)}      # koordenada GPS
	if orientasaun:
		exif[0x0112] = orientasaun
	b = io.BytesIO()
	Image.new('RGB', (w, h), (30, 90, 160)).save(b, 'JPEG', exif=exif)
	return b.getvalue()


class AuditEsportaTests(BaseData):
	def get(self, role, url, **params):
		self.login(role)
		return self.client.get(url, params)

	def test_esporta_csv_rai_audit(self):
		r = self.get(roles.SEKRETARIA, reverse('membro-list'), export='csv', sex='Mane')
		self.assertEqual(r.status_code, 200)
		self.assertIn('text/csv', r['Content-Type'])
		a = AuditLog.objects.get(aksaun='Esporta CSV')
		self.assertEqual((a.username, a.total, a.user), (roles.SEKRETARIA, 2, self.users[roles.SEKRETARIA]))
		self.assertIn('sex=Mane', a.detallu)

	def test_lista_normál_la_rai_audit(self):
		self.get(roles.SEKRETARIA, reverse('membro-list'))
		self.assertFalse(AuditLog.objects.exists())

	@override_settings(ESPORTA_MAKSIMU_ORA=2)
	def test_limite_esporta_kada_oras(self):
		for _ in range(2):
			self.assertEqual(self.get(roles.SEKRETARIA, reverse('membro-list'), export='csv').status_code, 200)
		r = self.get(roles.SEKRETARIA, reverse('membro-list'), export='csv')
		self.assertEqual(r.status_code, 302)                                    # la fo dadus
		self.assertNotIn('text/csv', r.get('Content-Type', ''))
		self.assertTrue(AuditLog.objects.filter(aksaun='Esporta bloku').exists())
		self.assertContains(self.client.get(reverse('membro-list')), 'limite')
		self.assertEqual(self.get(roles.SEKR_ORG, reverse('membro-list'), export='csv').status_code, 200)       # uzuáriu seluk la afeta

	@override_settings(ESPORTA_MAKSIMU_ORA=2)
	def test_entrada_antigu_la_konta(self):
		for _ in range(2):
			AuditLog.objects.create(user=self.users[roles.SEKRETARIA], username='x', aksaun='Esporta CSV')
		AuditLog.objects.update(datetime=timezone.now() - timedelta(hours=2))
		self.assertFalse(liu_limite(self.users[roles.SEKRETARIA]))
		self.assertEqual(self.get(roles.SEKRETARIA, reverse('membro-list'), export='csv').status_code, 200)

	@override_settings(ESPORTA_MAKSIMU_ORA=0)
	def test_limite_bele_taka(self):
		for _ in range(5):
			self.assertEqual(self.get(roles.SEKRETARIA, reverse('membro-list'), export='csv').status_code, 200)

	@override_settings(ESPORTA_MAKSIMU_ORA=2)
	def test_imprime_kartaun_konta_ba_limite(self):
		self.login(roles.SEKRETARIA)
		self.client.get(reverse('membro-kartaun', args=[self.m1.hashed]))                               # hare deit: la konta
		self.assertFalse(AuditLog.objects.exists())
		self.client.get(reverse('membro-kartaun', args=[self.m1.hashed]), {'cetak': 1})
		self.client.get(reverse('membro-kartaun-hotu'), {'cetak': 1})
		self.assertEqual(AuditLog.objects.filter(aksaun='Imprime Kartaun').count(), 2)
		self.assertEqual(AuditLog.objects.get(detallu__startswith='Hotu').total, 2)
		r = self.client.get(reverse('membro-kartaun-hotu'), {'cetak': 1})
		self.assertEqual(r.status_code, 302)
		self.assertEqual(self.client.get(reverse('membro-kartaun-hotu')).status_code, 200)            # pájina previa la blokeia

	def test_kuota_no_rekursu_no_prezensa_rai_audit(self):
		self.get(roles.SEKRETARIA, reverse('report-rekursu'), export='csv')
		self.get(roles.SEKRETARIA, reverse('kuota-list'), export='csv')
		self.assertEqual(AuditLog.objects.filter(aksaun='Esporta CSV').count(), 2)

	@override_settings(SPBD_2FA_AKTIVU=True)
	def test_asaun_seluk_rai_audit(self):
		self.login(roles.ADMIN)
		self.client.post(reverse('user-reset', args=[self.users[roles.KOORD_SUKU].pk]))
		self.client.post(reverse('user-reset-2fa', args=[self.users[roles.KOORD_SUKU].pk]))
		self.assertEqual(set(AuditLog.objects.values_list('aksaun', flat=True)), {'Reset Password', 'Reset 2FA'})
		self.client.post(reverse('master-add', args=['munisipiu']), {'code': 'XYZ', 'name': 'Munisipiu Foun'})
		self.assertTrue(AuditLog.objects.filter(aksaun='Master munisipiu', detallu__contains='Munisipiu Foun').exists())


class AuditHaree(BaseData):
	def test_deit_admin_no_presidente(self):
		AuditLog.objects.create(user=self.users[roles.SEKRETARIA], username='sekretaria', aksaun='Esporta CSV', detallu='Lista', total=5)
		for role in (roles.ADMIN, roles.PRESIDENTE):
			self.login(role)
			r = self.client.get(reverse('user-audit'))
			self.assertEqual(r.status_code, 200, role)
			self.assertContains(r, 'Esporta CSV')
		for role in (roles.SEKRETARIA, roles.KOORD_SUKU, roles.PRES_ORG, roles.PRES_DEP):
			self.login(role)
			self.assertEqual(self.client.get(reverse('user-audit')).status_code, 403, role)
		self.assertEqual(Client().get(reverse('user-audit')).status_code, 302)

	def test_filtru_no_menu(self):
		AuditLog.objects.create(username='a', aksaun='Esporta CSV', detallu='X1')
		AuditLog.objects.create(username='b', aksaun='Importa Membru', detallu='Y1')
		self.login(roles.ADMIN)
		r = self.client.get(reverse('user-audit'), {'aksaun': 'Importa Membru'})
		self.assertContains(r, 'Y1')
		self.assertNotContains(r, 'X1')
		r = self.client.get(reverse('user-audit'), {'q': 'a'})
		self.assertContains(r, 'X1')
		self.assertContains(r, reverse('user-audit'))                    # menu Auditoria
		self.login(roles.PRESIDENTE)
		self.assertContains(self.client.get(reverse('home')), reverse('user-audit'))
		self.login(roles.SEKRETARIA)
		self.assertNotContains(self.client.get(reverse('home')), reverse('user-audit'))

	def test_log_la_bele_hamoos_husi_pájina(self):
		self.login(roles.ADMIN)
		self.assertEqual(self.client.post(reverse('user-audit'), {'del': 1}).status_code, 200)       # pájina deit lee
		self.assertFalse(hasattr(AuditLog, 'delete_url'))


class ImajenLimpaTests(BaseData):
	@classmethod
	def setUpClass(cls):
		cls._media, cls._priv = tempfile.mkdtemp(), tempfile.mkdtemp()
		cls._ov = override_settings(MEDIA_ROOT=cls._media, PRIVATE_MEDIA_ROOT=cls._priv)
		cls._ov.enable()
		super().setUpClass()

	@classmethod
	def tearDownClass(cls):
		super().tearDownClass()
		cls._ov.disable()
		shutil.rmtree(cls._media, ignore_errors=True)
		shutil.rmtree(cls._priv, ignore_errors=True)

	def test_logo_hasai_gps_no_redús(self):
		data = jpeg_ho_gps()
		self.assertTrue(Image.open(io.BytesIO(data)).getexif())                     # antes iha EXIF
		self.login(roles.ADMIN)                                                     # logo: Admin deit (Data Master)
		self.client.post(reverse('master-update', args=['organizasaun', self.org.pk]), {'code': self.org.code, 'name': self.org.name, 'is_active': 'on',
			'logo': SimpleUploadedFile('f.jpg', data, content_type='image/jpeg')})
		self.org.refresh_from_db()
		self.assertTrue(self.org.logo)
		with Image.open(self.org.logo.path) as im:
			self.assertFalse(dict(im.getexif()))                                     # EXIF/GPS la iha tan
			self.assertNotIn(b'MarkaTelemovel', open(self.org.logo.path, 'rb').read())
			self.assertLessEqual(max(im.size), 800)
			self.assertEqual(im.format, 'JPEG')

	def test_fotu_membru_hasai_gps_no_orientasaun_loos(self):
		from membro.forms import MembroForm
		data = jpeg_ho_gps(2400, 1200, orientasaun=6)                                 # rotasaun 90°
		f = MembroForm({'nome': 'X'}, {'image': SimpleUploadedFile('f.jpg', data, content_type='image/jpeg')}, user=None)
		f.is_valid()
		img = f.cleaned_data['image']
		with Image.open(io.BytesIO(img.read())) as im:
			self.assertFalse(dict(im.getexif()))
			self.assertLessEqual(max(im.size), 1600)
			self.assertGreater(im.size[1], im.size[0])                                # orientasaun aplika: sai portrait

	def test_png_keta_formatu_no_transparénsia(self):
		b = io.BytesIO()
		Image.new('RGBA', (100, 100), (0, 0, 0, 0)).save(b, 'PNG')
		from config.upload_utils import proses_upload
		out = proses_upload(SimpleUploadedFile('a.png', b.getvalue()))
		with Image.open(io.BytesIO(out.read())) as im:
			self.assertEqual((im.format, im.mode), ('PNG', 'RGBA'))

	def test_formatu_aat_la_simu(self):
		from config.upload_utils import proses_upload
		from django.core.exceptions import ValidationError
		b = io.BytesIO()
		Image.new('RGB', (50, 50)).save(b, 'GIF')
		with self.assertRaises(ValidationError):
			proses_upload(SimpleUploadedFile('a.png', b.getvalue()))
		with self.assertRaises(ValidationError):
			proses_upload(SimpleUploadedFile('a.png', b'<?php echo 1; ?>'))
