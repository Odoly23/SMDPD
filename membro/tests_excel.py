import datetime
import io
import zipfile
from io import BytesIO, StringIO
from unittest import mock
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.urls import reverse
from openpyxl import Workbook, load_workbook
from config import roles
from config.tests import BaseData
from custom.models import Aldeia, Municipality, AdministrativePost, Village
from membro import importa
from membro.models import Membro

HEAD = ['nome', 'sex', 'date_of_birth', 'nu_eleitoral', 'aldeia_code']


def xlsx_bytes(rows, header=HEAD, sheet='Membru', extra=None, org=True):
	wb = Workbook()
	ws = wb.active
	ws.title = sheet
	pad = org and bool(header) and 'organizasaun_code' not in header
	if pad:
		header = list(header) + ['organizasaun_code']
	if header:
		ws.append(header)
	for r in rows:
		ws.append(list(r) + ['OJP'] if pad and any(c is not None for c in r) else r)
	for nome, dados in (extra or {}).items():
		w = wb.create_sheet(nome)
		for r in dados:
			w.append(r)
	b = BytesIO()
	wb.save(b)
	return b.getvalue()


def xlsx_file(rows, nome='membru.xlsx', **kw):
	return SimpleUploadedFile(nome, xlsx_bytes(rows, **kw), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


class ExcelMembruTests(BaseData):
	def setUp(self):
		self.ald1.code, self.ald2.code = 'DIL-A1', 'BAU-A1'
		self.ald1.save(); self.ald2.save()

	def post(self, arkivu, verifika=False):
		d = {'arkivu': arkivu}
		if verifika:
			d['verifika'] = 'on'
		return self.client.post(reverse('membro-import'), d)

	def test_susesu_ho_kódigu_data_no_numeru_excel(self):
		self.login(roles.SEKRETARIA)
		r = self.post(xlsx_file([
			['Ana Maria', 'feto', datetime.date(1992, 3, 15), 'EL-5001', 'DIL-A1'],
			['Pedro', 'Mane', datetime.datetime(1980, 1, 2, 0, 0), 5002, 'BAU-A1'],         # nu. eleitoral numeriku
		]))
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context.get('erru'))
		a = Membro.objects.get(nu_eleitoral='EL-5001')
		self.assertEqual((a.nome, a.sex, str(a.date_of_birth), a.aprovasaun, a.aldeia), ('Ana Maria', 'Feto', '1992-03-15', 'Pendente', self.ald1))
		p = Membro.objects.get(nu_eleitoral='5002')
		self.assertEqual((str(p.date_of_birth), p.municipality), ('1980-01-02', self.mun2))
		self.assertEqual(self.users[roles.PRES_ORG].notifikasaun.count(), 1)

	def test_data_tekstu_dd_mm_yyyy(self):
		self.login(roles.SEKRETARIA)
		r = self.post(xlsx_file([['Ana', 'Feto', '15/03/1992', 'EL-5001', 'DIL-A1']]))
		self.assertEqual(r.status_code, 302)
		self.assertEqual(str(Membro.objects.get(nu_eleitoral='EL-5001').date_of_birth), '1992-03-15')

	def test_hetan_aldeia_husi_naran_sem_asentu_no_letra(self):
		self.login(roles.SEKRETARIA)
		h = ['nome', 'sex', 'date_of_birth', 'nu_eleitoral', 'munisipiu', 'postu', 'suku', 'aldeia']
		r = self.post(xlsx_file([['Ana', 'Feto', '1992-03-15', 'EL-5001', 'DILI', 'dom aleixo', 'COMORO', 'aldeia  a']], header=h))
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context.get('erru'))
		m = Membro.objects.get(nu_eleitoral='EL-5001')
		self.assertEqual((m.municipality, m.post, m.village, m.aldeia), (self.mun1, self.post1, self.vil1, self.ald1))

	def test_naran_aldeia_deit_se_úniku(self):
		self.login(roles.SEKRETARIA)
		h = ['nome', 'sex', 'date_of_birth', 'nu_eleitoral', 'aldeia']
		self.assertEqual(self.post(xlsx_file([['Ana', 'Feto', '1992-03-15', 'EL-5001', 'Aldeia A']], header=h)).status_code, 302)
		# aldeia naran hanesan iha suku rua: ambígu
		v3 = Village.objects.create(administrativepost=self.post1, name='Becora')
		Aldeia.objects.create(village=v3, name='Aldeia A')
		r = self.post(xlsx_file([['Rui', 'Mane', '1990-01-01', 'EL-5002', 'Aldeia A']], header=h))
		self.assertEqual(r.status_code, 200)
		self.assertIn('iha 2', r.context['erru'][0]['erru'][0])
		# suku hamenus ambiguidade
		h2 = h + ['suku']
		self.assertEqual(self.post(xlsx_file([['Rui', 'Mane', '1990-01-01', 'EL-5002', 'Aldeia A', 'Becora']], header=h2)).status_code, 302)
		self.assertEqual(Membro.objects.get(nu_eleitoral='EL-5002').village, v3)

	def test_aldeia_la_hetan(self):
		self.login(roles.SEKRETARIA)
		h = ['nome', 'sex', 'date_of_birth', 'nu_eleitoral', 'munisipiu', 'aldeia']
		r = self.post(xlsx_file([['Ana', 'Feto', '1992-03-15', 'EL-5001', 'Dili', 'Laiha']], header=h))
		self.assertEqual(r.status_code, 200)
		self.assertIn('la hetan', r.context['erru'][0]['erru'][0])
		r = self.post(xlsx_file([['Ana', 'Feto', '1992-03-15', 'EL-5001', 'Baucau', 'Aldeia A']], header=h))   # aldeia A la iha iha Baucau
		self.assertEqual(r.status_code, 200)

	def test_numeru_liña_excel_iha_erru(self):
		self.login(roles.SEKRETARIA)
		r = self.post(xlsx_file([
			['Ana', 'Feto', '1992-03-15', 'EL-5001', 'DIL-A1'],
			['Ruim', 'Mane', '2999-01-01', 'EL-5002', 'DIL-A1'],
			[None, None, None, None, None],                    # liña mamuk la konta
			['Sein', 'Mane', '1990-01-01', 'EL-5003', 'XXX'],
		]))
		self.assertEqual({e['linha'] for e in r.context['erru']}, {3, 5})
		self.assertFalse(Membro.objects.filter(nu_eleitoral__startswith='EL-50').exists())

	def test_verifika_la_rai(self):
		self.login(roles.SEKRETARIA)
		r = self.post(xlsx_file([['Ana', 'Feto', '1992-03-15', 'EL-5001', 'DIL-A1']]), verifika=True)
		self.assertEqual(r.status_code, 200)
		self.assertFalse(Membro.objects.filter(nu_eleitoral='EL-5001').exists())

	def test_koluna_opsionál_no_folha_ezemplu_la_importa(self):
		self.login(roles.SEKRETARIA)
		h = HEAD + ['email', 'nivel_edukasaun', 'area_estudu', 'servisu_fatin']
		r = self.post(xlsx_file([['Ana', 'Feto', '1992-03-15', 'EL-5001', 'DIL-A1', 'ana@ezemplu.tl', 'S1', 'Ekonomia', 'Funsionáriu']], header=h,
			extra={'Ezemplu': [HEAD, ['Joao Ezemplu', 'Mane', '1990-01-01', 'EL-0001', 'DIL-A1']]}))
		self.assertEqual(r.status_code, 302)
		m = Membro.objects.get(nu_eleitoral='EL-5001')
		self.assertEqual((m.email, m.nivel_edukasaun, m.area_estudu, m.servisu_fatin), ('ana@ezemplu.tl', 'S1', 'Ekonomia', 'Funsionáriu'))
		self.assertFalse(Membro.objects.filter(nome='Joao Ezemplu').exists())

	def test_uza_folha_primeiru_se_laiha_folha_membru(self):
		self.login(roles.SEKRETARIA)
		self.assertEqual(self.post(xlsx_file([['Ana', 'Feto', '1992-03-15', 'EL-5001', 'DIL-A1']], sheet='Sheet1')).status_code, 302)

	def test_koluna_la_iha(self):
		self.login(roles.SEKRETARIA)
		r = self.post(xlsx_file([['Ana', 'Feto']], header=['nome', 'sex']))
		self.assertEqual(r.status_code, 200)
		self.assertContains(r, 'Koluna obrigatóriu la iha')

	def test_file_la_validu(self):
		self.login(roles.SEKRETARIA)
		for arkivu, parte in (
			(SimpleUploadedFile('x.xlsx', b'bukan zip', content_type='application/octet-stream'), 'ós Excel'),
			(SimpleUploadedFile('x.xls', b'x'), 'Formatu la simu'),
			(SimpleUploadedFile('x.txt', b'x'), 'Formatu la simu'),
		):
			r = self.post(arkivu)
			self.assertContains(r, parte)
		self.assertEqual(Membro.objects.count(), 2)

	def test_makro_la_simu(self):
		self.login(roles.SEKRETARIA)
		bb = BytesIO(xlsx_bytes([['Ana', 'Feto', '1992-03-15', 'EL-5001', 'DIL-A1']]))
		with zipfile.ZipFile(bb, 'a') as z:
			z.writestr('xl/vbaProject.bin', b'makro')
		r = self.post(SimpleUploadedFile('x.xlsx', bb.getvalue()))
		self.assertContains(r, 'makro')
		self.assertFalse(Membro.objects.filter(nu_eleitoral='EL-5001').exists())

	def test_limite_boot_no_linha(self):
		self.login(roles.SEKRETARIA)
		with mock.patch.object(importa, 'MAX_BYTES_XLSX', 100):
			self.assertContains(self.post(xlsx_file([['Ana', 'Feto', '1992-03-15', 'EL-5001', 'DIL-A1']])), 'boot liu 5 MB')
		rows = [['N%d' % i, 'Mane', '1990-01-01', 'EL-6%03d' % i, 'DIL-A1'] for i in range(5)]
		with mock.patch.object(importa, 'MAX_ROWS', 3), mock.patch('membro.views.import_v.MAX_ROWS', 3):
			self.assertContains(self.post(xlsx_file(rows)), 'Linha barak liu')
		self.assertFalse(Membro.objects.filter(nu_eleitoral__startswith='EL-6').exists())

	def test_peran_ho_área_limitada(self):
		self.login(roles.KOORD_SUKU)
		h = ['nome', 'sex', 'date_of_birth', 'nu_eleitoral', 'munisipiu', 'aldeia']
		r = self.post(xlsx_file([['Ana', 'Feto', '1992-03-15', 'EL-5001', 'Baucau', 'Aldeia B']], header=h))
		self.assertEqual(r.status_code, 200)
		self.assertEqual(len(r.context['erru']), 1)
		self.client.logout()
		self.assertEqual(self.client.post(reverse('membro-import'), {}).status_code, 302)
		self.login(roles.ADMIN)
		self.assertEqual(self.client.get(reverse('membro-import-template-xlsx')).status_code, 403)

	# ---- modelu Excel ----
	def test_modelu_xlsx(self):
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('membro-import-template-xlsx'))
		self.assertEqual(r.status_code, 200)
		self.assertIn('spreadsheetml', r['Content-Type'])
		wb = load_workbook(BytesIO(r.content))
		self.assertEqual(wb.sheetnames, ['Membru', 'Ezemplu', 'Referénsia', 'Aldeia'])
		kab = [c.value for c in wb['Membru'][1]]
		for k in importa.KOLUNA + importa.KOLUNA_NARAN:
			self.assertIn(k, kab)
		self.assertEqual(wb['Membru'].max_row >= 1 and sum(1 for r in wb['Membru'].iter_rows(min_row=2, values_only=True) if any(r)), 0)   # mamuk
		self.assertGreaterEqual(len(wb['Membru'].data_validations.dataValidation), 4)
		self.assertEqual(wb['Aldeia'].max_row, Aldeia.objects.count() + 1)
		self.assertIn('OJP', [r[0] for r in wb['Referénsia'].iter_rows(values_only=True)])
		self.assertEqual(wb['Membru'].cell(row=2, column=kab.index('nu_eleitoral') + 1).number_format, '@')

	def test_modelu_xlsx_prenxe_no_importa(self):
		"""Modelu ne'ebé download: prenxe liña iha folha Membru no importa fila ho susesu."""
		self.login(roles.SEKRETARIA)
		wb = load_workbook(BytesIO(self.client.get(reverse('membro-import-template-xlsx')).content))
		ws = wb['Membru']
		kab = [c.value for c in ws[1]]
		linha = {'nome': 'Ricardo Gomes', 'sex': 'Mane', 'date_of_birth': '1976-05-24', 'nu_eleitoral': '000484000', 'aldeia_code': 'DIL-A1', 'organizasaun_code': 'OJP'}
		ws.append([linha.get(k, '') for k in kab])
		b = BytesIO(); wb.save(b)
		r = self.post(SimpleUploadedFile('modelu.xlsx', b.getvalue()))
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context.get('erru'))
		self.assertEqual(Membro.objects.get(nome='Ricardo Gomes').nu_eleitoral, '000484000')     # sero iha oin la lakon (teks)

	# ---- komandu ----
	def test_komandu_import_membru(self):
		import tempfile, os
		path = os.path.join(tempfile.mkdtemp(), 'm.xlsx')
		with open(path, 'wb') as f:
			f.write(xlsx_bytes([['Ana', 'Feto', '1992-03-15', 'EL-5001', 'DIL-A1'], ['Pedro', 'Mane', '1980-01-02', 'EL-5002', 'BAU-A1']]))
		admin = self.users[roles.ADMIN]
		out = StringIO()
		call_command('import_membru', path, '--dry-run', '--user', admin.username, stdout=out)
		self.assertIn('DRY-RUN', out.getvalue())
		self.assertFalse(Membro.objects.filter(nu_eleitoral='EL-5001').exists())
		call_command('import_membru', path, '--user', admin.username, stdout=StringIO())
		self.assertEqual(Membro.objects.get(nu_eleitoral='EL-5001').aprovasaun, 'Pendente')
		Membro.objects.filter(nu_eleitoral__in=['EL-5001', 'EL-5002']).delete()
		call_command('import_membru', path, '--aprova', '--user', admin.username, stdout=StringIO())
		self.assertEqual(Membro.objects.get(nu_eleitoral='EL-5002').aprovasaun, 'Aprovadu')

	def test_komandu_erru_la_rai_buat_ida(self):
		import tempfile, os
		path = os.path.join(tempfile.mkdtemp(), 'm.xlsx')
		with open(path, 'wb') as f:
			f.write(xlsx_bytes([['Ana', 'Feto', '1992-03-15', 'EL-5001', 'DIL-A1'], ['Sein', 'Mane', '1990-01-01', 'EL-5003', 'XXX']]))
		with self.assertRaises(CommandError):
			call_command('import_membru', path, '--user', self.users[roles.ADMIN].username, stdout=StringIO(), stderr=StringIO())
		self.assertFalse(Membro.objects.filter(nu_eleitoral='EL-5001').exists())
		with self.assertRaises(CommandError):
			call_command('import_membru', '/la/iha.xlsx')
		with self.assertRaises(CommandError):
			call_command('import_membru', path, '--user', 'laiha')

	def test_komandu_la_iha_limite_linha(self):
		import tempfile, os
		path = os.path.join(tempfile.mkdtemp(), 'm.xlsx')
		rows = [['N%d' % i, 'Mane', '1990-01-01', 'EL-7%03d' % i, 'DIL-A1'] for i in range(6)]
		with open(path, 'wb') as f:
			f.write(xlsx_bytes(rows))
		with mock.patch.object(importa, 'MAX_ROWS', 3):
			call_command('import_membru', path, '--user', self.users[roles.ADMIN].username, stdout=StringIO())
		self.assertEqual(Membro.objects.filter(nu_eleitoral__startswith='EL-7').count(), 6)
