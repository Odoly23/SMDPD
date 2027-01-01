from django.contrib.auth.models import User
from django.test import override_settings
from django.urls import reverse
from config import roles
from config.tests import BaseData


class UserTests(BaseData):
	def dados(self, **extra):
		d = {'username': 'baru', 'first_name': 'Baru', 'email': '', 'is_active': 'on', 'group': roles.KOORD_SUKU,
			'password': 'Senha-Forte-987', 'village': self.vil1.pk}
		d.update(extra)
		return d

	def test_admin_kria_koord_suku(self):
		self.login(roles.ADMIN)
		r = self.client.post(reverse('user-add'), self.dados())
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context['form'].errors)
		u = User.objects.get(username='baru')
		self.assertEqual(u.groups.first().name, roles.KOORD_SUKU)
		self.assertEqual(u.scope.village, self.vil1)

	def test_peran_area_tenke_hili(self):
		self.login(roles.ADMIN)
		for role, keep in [(roles.KOORD_SUKU, 'village'), (roles.KOORD_MUN, 'municipality'), (roles.KOORD_POSTU, 'post'), (roles.KOORD_ALDEIA, 'aldeia'),
				(roles.KOORD_ORG, 'organizasaun'), (roles.PRES_DEP, 'departamentu'), (roles.KOORD_DEP, 'departamentu')]:
			r = self.client.post(reverse('user-add'), self.dados(group=role, village='', username=f'x{role}'))
			self.assertEqual(r.status_code, 200, role)
			self.assertIn(keep, r.context['form'].errors, role)

	def test_peran_nasional_la_presiza_area(self):
		self.login(roles.ADMIN)
		r = self.client.post(reverse('user-add'), self.dados(group=roles.PRESIDENTE, username='pres2'))
		self.assertEqual(r.status_code, 302)
		self.assertIsNone(User.objects.get(username='pres2').scope.village)

	def test_la_bele_desativa_an_rasik(self):
		self.login(roles.ADMIN)
		u = self.users[roles.ADMIN]
		r = self.client.post(reverse('user-update', args=[u.pk]), {'username': u.username, 'first_name': 'A', 'email': '',
			'group': roles.ADMIN, 'password': ''})
		self.assertEqual(r.status_code, 200)
		u.refresh_from_db()
		self.assertTrue(u.is_active)


import io
import shutil
import tempfile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from custom.models import Organizasaun


def gambar(nome='logo.png'):
	buf = io.BytesIO()
	Image.new('RGB', (40, 40), (200, 30, 30)).save(buf, 'PNG')
	return SimpleUploadedFile(nome, buf.getvalue(), content_type='image/png')


class LogoNavbarTests(BaseData):
	@classmethod
	def setUpClass(cls):
		cls._media = tempfile.mkdtemp()
		cls._override = override_settings(MEDIA_ROOT=cls._media)
		cls._override.enable()
		super().setUpClass()

	@classmethod
	def tearDownClass(cls):
		super().tearDownClass()
		cls._override.disable()
		shutil.rmtree(cls._media, ignore_errors=True)

	def test_orgaun_ho_logo_hatudu_logo_rasik(self):
		self.org.logo = gambar()
		self.org.save()
		self.login(roles.KOORD_ORG)
		r = self.client.get(reverse('home'))
		self.assertContains(r, self.org.logo.url)
		self.assertContains(r, self.org.name)
		self.assertNotContains(r, 'logo_plp.png"')  # la hatudu logo PLP iha navbar

	def test_orgaun_sein_logo_fila_ba_plp(self):
		self.login(roles.KOORD_ORG)
		r = self.client.get(reverse('home'))
		self.assertContains(r, 'logo_plp.png')

	def test_struktura_nasionál_hatudu_logo_plp(self):
		self.org.logo = gambar()
		self.org.save()
		for role in (roles.PRESIDENTE, roles.SEKRETARIA, roles.KOORD_MUN, roles.KOORD_DEP, roles.ADMIN):
			self.login(role)
			r = self.client.get(reverse('home'))
			self.assertContains(r, 'logo_plp.png', msg_prefix=role)
			html = r.content.decode('utf-8')
			brand = html[html.index('class="brand"'):html.index('</a>', html.index('class="brand"'))]   # logo navbar deit
			self.assertIn('logo_plp.png', brand, role)
			self.assertNotIn(self.org.logo.url, brand, role)

	def test_admin_upload_logo_orgaun(self):
		self.login(roles.ADMIN)
		r = self.client.post(reverse('master-update', args=['organizasaun', self.org.pk]),
			{'code': self.org.code, 'name': self.org.name, 'is_active': 'on', 'logo': gambar()})
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context['form'].errors)
		self.org.refresh_from_db()
		self.assertTrue(self.org.logo.name.startswith('logo_orgaun/'))


@override_settings(PASSWORD_INISIAL='Inisial-Teste-1')  # nosec B105
class UserDefaultTests(BaseData):
	def dados(self, **extra):
		d = {'first_name': 'Joao Silva Costa', 'email': '', 'is_active': 'on', 'group': roles.PRESIDENTE}
		d.update(extra)
		return d

	def test_username_naran_dahuluk_no_password_inisiál(self):
		self.login(roles.ADMIN)
		r = self.client.post(reverse('user-add'), self.dados(username='', password=''))
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context['form'].errors)
		u = User.objects.get(username='joao')
		self.assertTrue(u.check_password('Inisial-Teste-1'))
		self.assertTrue(u.scope.troka_password)

	def test_username_sama_aumenta_númeru(self):
		self.login(roles.ADMIN)
		for _ in range(2):
			self.client.post(reverse('user-add'), self.dados(username='', password=''))
		self.assertTrue(User.objects.filter(username='joao').exists())
		self.assertTrue(User.objects.filter(username='joao2').exists())

	def test_username_no_password_manual_sei_uza(self):
		self.login(roles.ADMIN)
		r = self.client.post(reverse('user-add'), self.dados(username='xpto', password='Senha-Forte-987'))
		self.assertEqual(r.status_code, 302)
		self.assertTrue(User.objects.get(username='xpto').check_password('Senha-Forte-987'))

	def test_edita_password_mamuk_la_troka(self):
		self.login(roles.ADMIN)
		self.client.post(reverse('user-add'), self.dados(username='', password=''))
		u = User.objects.get(username='joao')
		r = self.client.post(reverse('user-update', args=[u.pk]), self.dados(username='joao', password='', first_name='Joao Silva'))
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context['form'].errors)
		u.refresh_from_db()
		self.assertTrue(u.check_password('Inisial-Teste-1'))


class UserSemPasswordInisialTests(BaseData):
	@override_settings(PASSWORD_INISIAL='')
	def test_password_mamuk_tolak_se_laiha_inisial(self):
		self.login(roles.ADMIN)
		r = self.client.post(reverse('user-add'), {'first_name': 'Ana Lima', 'username': '', 'password': '', 'is_active': 'on', 'group': roles.PRESIDENTE})
		self.assertEqual(r.status_code, 200)
		self.assertIn('password', r.context['form'].errors)
