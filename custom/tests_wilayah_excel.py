import os
import tempfile
import zipfile
from io import BytesIO, StringIO
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.urls import reverse
from openpyxl import Workbook, load_workbook
from config import roles
from config.tests import BaseData
from custom import wilayah_import as wi
from custom.models import Municipality, AdministrativePost, Village, Aldeia

MUN = [['code', 'name'], ['TST', 'Tesilandia']]
POSTU = [['munisipiu', 'code', 'name'], ['TST', 'TST-01', 'Tes Vila']]
SUKU = [['suku_code', 'suku', 'postu_code'], ['TST-S001', 'Tes Suku', 'TST-01'], ['TST-S002', 'Suku Sein Postu', '']]
ALDEIA = [['suku_code', 'aldeia_code', 'aldeia'], ['TST-S001', 'TST-A0001', 'Tes Aldeia'], ['TST-S002', 'TST-A0002', 'Aldeia Sein Postu']]


def wb_bytes(mun=MUN, postu=POSTU, suku=SUKU, aldeia=ALDEIA, nomes=('Munisipiu', 'Postu', 'Suku', 'Aldeia')):
	wb = Workbook()
	wb.remove(wb.active)
	for nome, dados in zip(nomes, (mun, postu, suku, aldeia)):
		ws = wb.create_sheet(nome)
		for r in dados:
			ws.append(r)
	b = BytesIO()
	wb.save(b)
	return b.getvalue()


def file(dados=None, nome='wilayah.xlsx'):
	return SimpleUploadedFile(nome, dados if dados is not None else wb_bytes(), content_type='application/octet-stream')


class WilayahExcelTests(BaseData):
	def post(self, arkivu, verifika=False):
		d = {'arkivu': arkivu}
		if verifika:
			d['verifika'] = 'on'
		return self.client.post(reverse('wilayah-import'), d)

	def contagem(self):
		return (Municipality.objects.count(), AdministrativePost.objects.count(), Village.objects.count(), Aldeia.objects.count())

	def test_importa_susesu_no_idempotente(self):
		self.login(roles.ADMIN)
		antes = self.contagem()
		r = self.post(file())
		self.assertEqual(r.status_code, 200)
		self.assertEqual({k: r.context['r'][k] for k in ('mun', 'postu', 'suku', 'aldeia')}, {'mun': 1, 'postu': 1, 'suku': 1, 'aldeia': 1})
		self.assertEqual(self.contagem(), (antes[0] + 1, antes[1] + 1, antes[2] + 1, antes[3] + 1))
		a = Aldeia.objects.get(code='TST-A0001')
		self.assertEqual((a.village.name, a.village.administrativepost.name, a.village.administrativepost.municipality.name), ('Tes Suku', 'Tes Vila', 'Tesilandia'))
		self.assertEqual(len(r.context['r']['verifika']), 1)                                    # suku sein postu la tama
		self.assertFalse(Aldeia.objects.filter(code='TST-A0002').exists())
		r2 = self.post(file())                                                                    # dala rua: laiha foun
		self.assertEqual({k: r2.context['r'][k] for k in ('mun', 'postu', 'suku', 'aldeia')}, {'mun': 0, 'postu': 0, 'suku': 0, 'aldeia': 0})
		self.assertEqual(self.contagem(), (antes[0] + 1, antes[1] + 1, antes[2] + 1, antes[3] + 1))

	def test_verifika_la_rai(self):
		self.login(roles.ADMIN)
		antes = self.contagem()
		r = self.post(file(), verifika=True)
		self.assertEqual(r.context['r']['mun'], 1)
		self.assertEqual(self.contagem(), antes)

	def test_erru_la_rai_buat_ida(self):
		self.login(roles.ADMIN)
		antes = self.contagem()
		r = self.post(file(wb_bytes(postu=POSTU + [['XXX', 'XXX-01', 'Postu Munisipiu La Iha']])))
		self.assertEqual(len(r.context['r']['erru']), 1)
		self.assertEqual(self.contagem(), antes)                      # munisipiu TST mós la rai (rollback hotu)

	def test_file_la_validu(self):
		self.login(roles.ADMIN)
		for arkivu, parte in (
			(file(b'bukan zip'), 'ós Excel'),
			(file(wb_bytes(nomes=('Munisipiu', 'Postu', 'Suku', 'Seluk'))), 'Aldeia'),
			(file(wb_bytes(mun=[['kode', 'nama'], ['A', 'B']])), 'koluna la iha'),
			(file(nome='x.csv'), 'Hili file Excel'),
		):
			self.assertContains(self.post(arkivu), parte)
		bb = BytesIO(wb_bytes())
		with zipfile.ZipFile(bb, 'a') as z:
			z.writestr('xl/vbaProject.bin', b'makro')
		self.assertContains(self.post(file(bb.getvalue())), 'makro')
		self.assertEqual(Municipality.objects.filter(code='TST').count(), 0)

	def test_deit_admin(self):
		for role in (roles.PRESIDENTE, roles.SEKRETARIA, roles.KOORD_MUN, roles.PRES_ORG):
			self.login(role)
			self.assertEqual(self.client.get(reverse('wilayah-import')).status_code, 403, role)
			self.assertEqual(self.post(file()).status_code, 403, role)
			self.assertEqual(self.client.get(reverse('wilayah-export')).status_code, 403, role)
		self.assertFalse(Municipality.objects.filter(code='TST').exists())
		self.client.logout()
		self.assertEqual(self.client.get(reverse('wilayah-import')).status_code, 302)

	def test_esporta_no_importa_fali(self):
		for obj, code in ((self.mun1, 'DIL'), (self.mun2, 'BAU'), (self.post1, 'DIL-01'), (self.post2, 'BAU-01'),
				(self.vil1, 'DIL-S001'), (self.vil2, 'BAU-S001'), (self.ald1, 'DIL-A0001'), (self.ald2, 'BAU-A0001')):
			obj.code = code
			obj.save()
		self.login(roles.ADMIN)
		r = self.client.get(reverse('wilayah-export'))
		self.assertEqual(r.status_code, 200)
		wb = load_workbook(BytesIO(r.content))
		self.assertEqual(wb.sheetnames, ['Munisipiu', 'Postu', 'Suku', 'Aldeia'])
		self.assertEqual(wb['Aldeia'].max_row, Aldeia.objects.count() + 1)
		linhas = list(wb['Aldeia'].iter_rows(values_only=True))
		self.assertIn(('DIL-S001', 'DIL-A0001', 'Aldeia A'), [tuple(x) for x in linhas])
		before = self.contagem()
		self.assertEqual(self.post(file(r.content)).status_code, 200)         # importa fali: la muda buat ida
		self.assertEqual(self.contagem(), before)
		self.assertEqual(Aldeia.objects.get(code='DIL-A0001').name, 'Aldeia A')

	def test_linha_sein_kódigu_hatudu_erru_no_la_rai(self):
		"""Esporta data ne'ebé balun seidauk iha kódigu: importa fali la rai ho erru klaru (la kria postu/suku ho kódigu mamuk)."""
		self.login(roles.ADMIN)
		antes = self.contagem()
		r = self.post(file(wb_bytes(postu=POSTU + [['TST', '', 'Postu Sein Kodigu']], suku=SUKU + [['', 'Suku Sein Kodigu', 'TST-01']],
			aldeia=ALDEIA + [['TST-S001', '', 'Aldeia Sein Kodigu']])))
		self.assertEqual(len(r.context['r']['erru']), 3)
		self.assertEqual(self.contagem(), antes)
		self.assertFalse(AdministrativePost.objects.filter(code='').exists())

	def test_buat_importa_la_halo_lakon_membru(self):
		from membro.models import Membro
		self.ald1.code = 'DIL-A0001'; self.ald1.save()
		self.vil1.code = 'DIL-S001'; self.vil1.save()
		self.post1.code = 'DIL-01'; self.post1.save()
		self.mun1.code = 'DIL'; self.mun1.save()
		self.login(roles.ADMIN)
		dados = wb_bytes(MUN + [['DIL', 'Dili']], POSTU + [['DIL', 'DIL-01', 'Dom Aleixo']], SUKU + [['DIL-S001', 'Comoro Foun', 'DIL-01']],
			ALDEIA + [['DIL-S001', 'DIL-A0001', 'Aldeia A Foun']])
		self.post(file(dados))
		self.assertEqual(Aldeia.objects.get(code='DIL-A0001').name, 'Aldeia A Foun')
		self.assertTrue(Membro.objects.filter(nu_eleitoral='E-0001', aldeia__code='DIL-A0001').exists())   # membru mantein

	def test_link_iha_master_list(self):
		self.login(roles.ADMIN)
		for tipu in ('munisipiu', 'postu', 'suku', 'aldeia'):
			self.assertContains(self.client.get(reverse('master-list', args=[tipu])), reverse('wilayah-import'))
		self.assertNotContains(self.client.get(reverse('master-list', args=['departamentu'])), reverse('wilayah-import'))

	# ---- komandu ----
	def test_komandu_xlsx(self):
		path = os.path.join(tempfile.mkdtemp(), 'w.xlsx')
		with open(path, 'wb') as f:
			f.write(wb_bytes())
		out = StringIO()
		call_command('import_wilayah', path, '--dry-run', stdout=out)
		self.assertIn('DRY-RUN', out.getvalue())
		self.assertFalse(Municipality.objects.filter(code='TST').exists())
		call_command('import_wilayah', path, stdout=StringIO())
		self.assertTrue(Aldeia.objects.filter(code='TST-A0001').exists())
		with self.assertRaises(CommandError):
			call_command('import_wilayah', '/la/iha.xlsx')
		bad = os.path.join(tempfile.mkdtemp(), 'b.xlsx')
		open(bad, 'wb').write(b'bukan zip')
		with self.assertRaises(CommandError):
			call_command('import_wilayah', bad)
