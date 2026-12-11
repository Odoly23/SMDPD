from config import roles
from config.tests import BaseData
from django.core.management import call_command
from django.test import TestCase
from custom.models import Municipality, AdministrativePost, Village, Aldeia


class ImportWilayahTests(TestCase):
	def jalan(self, *args):
		call_command('import_wilayah', *args, stdout=open('/dev/null', 'w'))

	def test_import_kompletu(self):
		self.jalan()
		self.assertEqual(Municipality.objects.count(), 14)
		self.assertEqual(AdministrativePost.objects.count(), 71)
		self.assertEqual(Village.objects.count(), 472)
		self.assertEqual(Aldeia.objects.count(), 2250)
		self.assertEqual(Municipality.objects.get(code='DIL').hckey, 'tl-dl')
		self.assertEqual(Municipality.objects.get(code='ATA').hckey, '')
		# ierarkia loos: aldeia -> suku -> postu -> munisipiu
		a = Aldeia.objects.select_related('village__administrativepost__municipality').get(code='AIL-A0001')
		self.assertEqual((a.name, a.village.code, a.village.administrativepost.code, a.village.administrativepost.municipality.code),
			('Aituhularan', 'AIL-S001', 'AIL-01', 'AIL'))

	def test_la_duplika_bainhira_la_o_dala_barak(self):
		self.jalan()
		self.jalan()
		self.assertEqual((Municipality.objects.count(), AdministrativePost.objects.count(), Village.objects.count(), Aldeia.objects.count()),
			(14, 71, 472, 2250))

	def test_munisipiu_antigu_uza_fali(self):
		antigu = Municipality.objects.create(name='Cova Lima', code='CL')
		oe = Municipality.objects.create(name='Oecusse', code='OE')
		self.jalan()
		self.assertEqual(Municipality.objects.count(), 14)
		antigu.refresh_from_db(); oe.refresh_from_db()
		self.assertEqual((antigu.code, antigu.name, antigu.hckey), ('COV', 'Covalima', 'tl-cl'))
		self.assertEqual((oe.code, oe.hckey), ('OEC', 'tl-am'))

	def test_dry_run_la_rai(self):
		self.jalan('--dry-run')
		self.assertEqual(Aldeia.objects.count(), 0)


class MasterImportTests(BaseData):
	def xlsx(self, org, dep):
		from io import BytesIO
		from django.core.files.uploadedfile import SimpleUploadedFile
		from openpyxl import Workbook
		wb = Workbook()
		ws = wb.active; ws.title = 'Orgaun'
		ws.append(['code', 'name', 'titulu', 'sede'])
		for r in org: ws.append(r)
		wd = wb.create_sheet('Departamentu'); wd.append(['orgaun_code', 'code', 'name'])
		for r in dep: wd.append(r)
		b = BytesIO(); wb.save(b)
		return SimpleUploadedFile('m.xlsx', b.getvalue())

	def test_admin_deit(self):
		from django.urls import reverse
		for role in (roles.SEKRETARIA, roles.PRESIDENTE, roles.PRES_ORG, roles.SEKR_ORG):
			self.login(role)
			self.assertEqual(self.client.get(reverse('master-import')).status_code, 403, role)
			self.assertEqual(self.client.get(reverse('master-export')).status_code, 403, role)
		self.login(roles.ADMIN)
		self.assertEqual(self.client.get(reverse('master-import')).status_code, 200)
		self.assertEqual(self.client.get(reverse('master-export')).status_code, 200)

	def test_verifika_la_rai_no_importa_atomiku(self):
		from django.urls import reverse
		from custom.models import Organizasaun, Departamentu
		self.login(roles.ADMIN)
		f = lambda: self.xlsx([['NEW', 'Orgaun Foun', '', ''], ['OJP', 'Juventude Foun', '', '']], [['', 'ICT', 'Informatika'], ['NEW', 'FIN', 'Finansas Foun']])
		self.client.post(reverse('master-import'), {'arkivu': f(), 'verifika': 'on'})
		self.assertFalse(Organizasaun.objects.filter(code='NEW').exists())          # verifika deit
		r = self.client.post(reverse('master-import'), {'arkivu': f()})
		self.assertTrue(Organizasaun.objects.filter(code='NEW').exists())
		self.assertEqual(Organizasaun.objects.get(code='OJP').name, 'Juventude Foun')   # atualiza tuir kódigu
		self.assertTrue(Departamentu.objects.filter(organizasaun__isnull=True, code='ICT').exists())
		self.assertTrue(Departamentu.objects.filter(organizasaun__code='NEW', code='FIN').exists())
		# erru: tudu la rai
		bad = self.xlsx([['ZZZ', 'Sei la rai', '', '']], [['LAIHA', 'X1', 'Sala']])
		self.client.post(reverse('master-import'), {'arkivu': bad})
		self.assertFalse(Organizasaun.objects.filter(code='ZZZ').exists())
