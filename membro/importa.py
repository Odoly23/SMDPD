"""
Importa membru husi CSV ka Excel (.xlsx). Linha hotu tenke loos; se iha erru ida, laiha buat ida mak rai.

Wilayah bele hatudu ho kódigu (`aldeia_code`) ka ho naran (`munisipiu`, `postu`, `suku`, `aldeia`).
"""
import csv
import datetime
import io
from django.db import transaction
from django.utils import timezone
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from custom.models import Aldeia, Organizasaun
from custom.wilayah_import import FileLaLoos, norma, verifika_zip
from membro.forms import MembroForm
from membro.models import SEXU, MARITAL, STATUS, EDUKASAUN
from membro.utils import log_historia
from notif.utils import notif_aprovador

MAX_BYTES_CSV = 1024 * 1024
MAX_BYTES_XLSX = 5 * 1024 * 1024
MAX_ROWS = 5000          # ba upload iha web; ba file boot liu uza `manage.py import_membru`
KOLUNA = ['nome', 'sex', 'date_of_birth', 'nu_eleitoral', 'aldeia_code', 'place_of_birth', 'marital', 'nu_bi', 'telefone',
	'address', 'organizasaun_code', 'data_hakbit', 'status', 'email', 'nivel_edukasaun', 'area_estudu', 'servisu_fatin']
KOLUNA_NARAN = ['munisipiu', 'postu', 'suku', 'aldeia']        # alternativa ba aldeia_code
OBRIGATORIU = ['nome', 'sex', 'date_of_birth', 'nu_eleitoral', 'aldeia_code']   # + aldeia_code ka naran aldeia
KOLUNA_TEKS = ('nu_eleitoral', 'nu_bi', 'telefone', 'aldeia_code')               # formatu teks iha Excel (la lakon sero iha oin)


def _teks(v):
	"""Nilai sela Excel -> string (data -> ISO, nùmeru buat-bulat -> sem '.0')."""
	if v is None:
		return ''
	if isinstance(v, datetime.datetime):
		return v.date().isoformat()
	if isinstance(v, datetime.date):
		return v.isoformat()
	if isinstance(v, float) and v.is_integer():
		v = int(v)
	return str(v).strip()


def _data(valor):
	"""Aseita YYYY-MM-DD ka DD/MM/YYYY; fila string ISO (ka string original se la loos)."""
	v = (valor or '').strip()
	for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y'):
		try:
			return datetime.datetime.strptime(v, fmt).date().isoformat()
		except ValueError:
			continue
	return v


def baca_csv(arkivu):
	teks = arkivu.read().decode('utf-8-sig')
	try:
		dialek = csv.Sniffer().sniff(teks[:2000], delimiters=',;\t')
	except csv.Error:
		dialek = csv.excel
	leitor = csv.DictReader(io.StringIO(teks), dialect=dialek)
	kab = [(k or '').strip().lower() for k in (leitor.fieldnames or [])]
	leitor.fieldnames = kab
	return kab, [(n, {k: (v or '') for k, v in l.items() if k}) for n, l in enumerate(leitor, start=2)]


def baca_xlsx(arkivu, kontrola=True):
	"""Folha 'Membru' (ka folha primeiru). Hatene nu. liña iha Excel. Formula la ekzekuta (data_only)."""
	dados = arkivu.read()
	if kontrola and len(dados) > MAX_BYTES_XLSX:
		raise FileLaLoos('File boot liu 5 MB.')
	verifika_zip(dados)
	try:
		wb = load_workbook(io.BytesIO(dados), read_only=True, data_only=True)
	except Exception:
		raise FileLaLoos("File la bele loke ho Excel (.xlsx).")
	nomes = {n.strip().lower(): n for n in wb.sheetnames}
	ws = wb[nomes['membru']] if 'membru' in nomes else wb[wb.sheetnames[0]]
	kab, linhas = None, []
	for n, l in enumerate(ws.iter_rows(values_only=True), start=1):
		if kab is None:
			if any(c not in (None, '') for c in l):
				kab = [_teks(c).lower() for c in l]
			continue
		if not any(c not in (None, '') for c in l):
			continue
		linhas.append((n, {k: _teks(v) for k, v in zip(kab, l) if k}))
		if kontrola and len(linhas) > MAX_ROWS + 1:
			break
	wb.close()
	if kab is None:
		raise FileLaLoos('File mamuk.')
	return kab, linhas


def baca(arkivu, naran, kontrola=True):
	"""Escolhe pembaca tuir extensaun file. Retorna (kabesalhu, [(nu_linha, dict)])."""
	ext = naran.rsplit('.', 1)[-1].lower() if '.' in naran else ''
	if ext == 'xlsx':
		return baca_xlsx(arkivu, kontrola)
	if ext == 'csv':
		if kontrola and arkivu.size > MAX_BYTES_CSV:
			raise FileLaLoos('File CSV boot liu 1 MB (uza Excel .xlsx ka bahagi file).')
		try:
			return baca_csv(arkivu)
		except UnicodeDecodeError:
			raise FileLaLoos('File tenke UTF-8 (Save as CSV UTF-8).')
	raise FileLaLoos('Formatu la simu. Uza Excel (.xlsx) ka CSV (.csv).')


def verifika_kabesalhu(kab):
	"""Mensajen erru se koluna obrigatóriu la iha (''=OK)."""
	falta = [k for k in OBRIGATORIU if k not in kab and k != 'aldeia_code']
	if 'aldeia_code' not in kab and 'aldeia' not in kab:
		falta.append('aldeia_code (ka naran: munisipiu, postu, suku, aldeia)')
	return f'Koluna obrigatóriu la iha: {", ".join(falta)}.' if falta else ''


class Wilayah:
	"""Hetan aldeia husi kódigu ka husi naran (munisipiu/postu/suku opsionál, sem asentu no letra boot/ki'ik)."""

	def __init__(self):
		self.por_code, self.por_naran = {}, {}
		for a in Aldeia.objects.select_related('village__administrativepost__municipality'):
			if a.code:
				self.por_code[a.code.strip().upper()] = a
			v = a.village
			self.por_naran.setdefault(norma(a.name), []).append(
				(a, norma(v.name), norma(v.administrativepost.name), norma(v.administrativepost.municipality.name)))

	def hetan(self, l):
		"""Retorna (aldeia | None, erru | '')."""
		code = (l.get('aldeia_code') or '').strip()
		if code:
			a = self.por_code.get(code.upper())
			return (a, '') if a else (None, f'aldeia_code "{code}" la iha')
		nar = (l.get('aldeia') or '').strip()
		if not nar:
			return None, 'aldeia_code ka naran aldeia mamuk'
		cand = self.por_naran.get(norma(nar), [])
		for pos, nome in ((1, 'suku'), (2, 'postu'), (3, 'munisipiu')):
			val = norma(l.get(nome))
			if val:
				cand = [c for c in cand if c[pos] == val]
		if len(cand) == 1:
			return cand[0][0], ''
		dica = ', '.join(x for x in (l.get('munisipiu'), l.get('postu'), l.get('suku')) if x)
		if not cand:
			return None, f'aldeia "{nar}" la hetan{" iha " + dica if dica else ""}'
		return None, f'aldeia "{nar}" iha {len(cand)} (hatudu mós suku, postu no munisipiu)'


def _org_peran(user):
	"""Orgaun/movimentu rasik ba peran orgaun (form kunci ba orgaun ne'e); None ba peran seluk."""
	from config import roles
	from config.user_utils import c_user_group, c_user_scope
	if user is None or c_user_group(user) not in roles.ORG_ROLES:
		return None
	scope = c_user_scope(user)
	return scope.organizasaun if scope and scope.organizasaun_id else None


def proses(linhas, user):
	"""Valida linha hotu. Retorna (forms, erru). `linhas` = [(nu_linha, dict)]."""
	wilayah = Wilayah()
	orgs = {o.code.upper(): o for o in Organizasaun.objects.filter(is_active=True)}
	org_rasik = _org_peran(user)
	erru, forms, eleitoral = [], [], set()
	for n, l in linhas:
		l = {k: (v or '').strip() for k, v in l.items() if k}
		ald, e = wilayah.hetan(l)
		errs = [e] if e else []
		org = orgs.get((l.get('organizasaun_code') or '').upper()) if l.get('organizasaun_code') else None
		if l.get('organizasaun_code') and not org:
			errs.append(f'organizasaun_code "{l["organizasaun_code"]}" la iha')
		elif not org and not org_rasik:
			errs.append('organizasaun_code obrigatóriu (membru tenke iha orgaun/movimentu)')
		ele = (l.get('nu_eleitoral') or '').upper()
		if ele and ele in eleitoral:
			errs.append(f'nu. eleitoral {ele} repete iha file')
		eleitoral.add(ele)
		dados = {
			'nome': l.get('nome', ''), 'sex': (l.get('sex') or '').capitalize(), 'date_of_birth': _data(l.get('date_of_birth')),
			'nu_eleitoral': l.get('nu_eleitoral', ''), 'place_of_birth': l.get('place_of_birth', ''), 'marital': l.get('marital', ''),
			'nu_bi': l.get('nu_bi', ''), 'telefone': l.get('telefone', ''), 'address': l.get('address', ''),
			'data_hakbit': _data(l.get('data_hakbit')) if l.get('data_hakbit') else '', 'status': l.get('status') or 'Ativu',
			'organizasaun': org.pk if org else '',
			'email': l.get('email', ''), 'nivel_edukasaun': l.get('nivel_edukasaun', ''),
			'area_estudu': l.get('area_estudu', ''), 'servisu_fatin': l.get('servisu_fatin', ''),
		}
		if ald:
			v = ald.village
			dados.update({'municipality': v.administrativepost.municipality_id, 'post': v.administrativepost_id,
				'village': v.pk, 'aldeia': ald.pk})
		form = MembroForm(dados, user=user)
		if not form.is_valid():
			for campo, lista in form.errors.items():
				errs.append(f'{campo}: {"; ".join(lista)}')
		if errs:
			erru.append({'linha': n, 'nome': l.get('nome', ''), 'erru': errs})
		else:
			forms.append(form)
	return forms, erru


def simpan(forms, user, fonte='CSV', aprovasaun='Pendente'):
	"""Rai membru hotu iha transasaun ida. Retorna total."""
	por_org = {}
	with transaction.atomic():
		for f in forms:
			m = f.save(commit=False)
			m.aprovasaun = aprovasaun
			m.datetime = timezone.now()
			m.user = user
			m.save()
			log_historia(user, m, 'Importa', f'Importa {fonte}: {m}')
			por_org[m.organizasaun_id] = por_org.get(m.organizasaun_id, 0) + 1
	if aprovasaun == 'Pendente':
		for org_id, n in por_org.items():          # kada Presidente orgaun hetan notifikasaun ba membru orgaun rasik
			notif_aprovador(f'{n} membru foun husi import {fonte} hein aprovasaun.', '/membro/aprovasaun/', org_id)
	return len(forms)


# ------------------------------------------------------------------ modelu Excel
def modelu_xlsx():
	"""Modelu Excel: folha 'Membru' (mamuk, ho lista hili), 'Ezemplu', 'Referénsia' no 'Aldeia' (kódigu no naran)."""
	wb = Workbook()
	ws = wb.active
	ws.title = 'Membru'
	kab_fill, kab_font = PatternFill('solid', fgColor='04A815'), Font(bold=True, color='FFFFFF')
	ob_fill = PatternFill('solid', fgColor='C0392B')
	kolunas = KOLUNA_NARAN + KOLUNA
	ws.append(kolunas)
	for c in ws[1]:
		c.font = kab_font
		c.fill = ob_fill if c.value in OBRIGATORIU else kab_fill
		c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
	ws.freeze_panes = 'A2'
	LAST = 3000
	for i, k in enumerate(kolunas, start=1):
		col = ws.cell(row=1, column=i).column_letter
		ws.column_dimensions[col].width = 20 if k not in ('address', 'area_estudu', 'servisu_fatin', 'nome', 'email') else 28
		if k in KOLUNA_TEKS:
			for r in range(2, LAST + 1):
				ws.cell(row=r, column=i).number_format = '@'       # teks: sero iha oin la lakon
		elif k in ('date_of_birth', 'data_hakbit'):
			for r in range(2, LAST + 1):
				ws.cell(row=r, column=i).number_format = 'yyyy-mm-dd'

	def lista(koluna, opsaun):
		i = kolunas.index(koluna) + 1
		col = ws.cell(row=1, column=i).column_letter
		dv = DataValidation(type='list', formula1='"' + ','.join(opsaun) + '"', allow_blank=True, showErrorMessage=True,
			errorTitle='Nilai la loos', error='Hili husi lista.')
		ws.add_data_validation(dv)
		dv.add(f'{col}2:{col}{LAST}')
	lista('sex', [s for s, _ in SEXU])
	lista('marital', [s for s, _ in MARITAL])
	lista('status', [s for s, _ in STATUS])
	lista('nivel_edukasaun', [s for s, _ in EDUKASAUN])

	ez = wb.create_sheet('Ezemplu')
	ez.append(kolunas)
	for c in ez[1]:
		c.font, c.fill = kab_font, kab_fill
	ez.append(['Aileu', 'Aileu Vila', 'Aissirimou', 'Aituhularan', 'Joao da Silva', 'Mane', '1990-05-20', '000123456', '', 'Aileu', 'Casado/a',
		'', '77123456', 'Rua A', '', '2020-01-15', 'Ativu', 'joao@ezemplu.tl', 'S1', 'Ekonomia', 'Funsionáriu'])
	ez.append(['', '', '', '', 'Maria Gomes', 'Feto', '15/03/1992', '000654321', 'AIL-A0001', 'Dili', 'Solteiro/a',
		'', '', '', 'SEE', '2021-06-01', 'Ativu', '', 'SMA', '', ''])
	for i in range(1, len(kolunas) + 1):
		ez.column_dimensions[ez.cell(row=1, column=i).column_letter].width = 20

	ref = wb.create_sheet('Referénsia')
	ref.append(['Instrusaun'])
	ref['A1'].font = Font(bold=True, size=13)
	for t in ('1. Hatama dadus iha folha "Membru" (liña 1 = títulu koluna, la bele muda naran koluna). Folha "Ezemplu" la importa.',
			'2. Títulu koluna ho kór MEAN obrigatóriu: nome, sex, date_of_birth, nu_eleitoral + aldeia (kódigu iha aldeia_code, ka naran iha munisipiu/postu/suku/aldeia).',
			'3. Se uza naran, tau aldeia no dica suku/postu/munisipiu atu la konfunde (aldeia naran hanesan iha barak). Folha "Aldeia" ho lista kompletu.',
			'4. date_of_birth no data_hakbit: AAAA-MM-DD ka DD/MM/AAAA. nu_eleitoral, nu_bi, telefone: formatu TEKS (sero iha oin la lakon).',
			'5. organizasaun_code: OBRIGATÓRIU (membru tenke iha orgaun/movimentu; Sekretaria orgaun: otomátiku orgaun rasik). Kódigu husi tabela iha okos. Membru foun hetan estatutu Pendente (hein aprovasaun Presidente Orgaun).',
			'6. Maksimu 5000 linha ba upload ida; file boot liu uza komandu: python manage.py import_membru file.xlsx'):
		ref.append([t])
	ref.append([])
	ref.append(['Kódigu orgaun/movimentu', 'Naran'])
	for c in ref[ref.max_row]:
		c.font = Font(bold=True)
	for o in Organizasaun.objects.filter(is_active=True).order_by('code'):
		ref.append([o.code, o.name])
	ref.append([])
	ref.append(['Sexu', 'Estadu Sivil', 'Status', 'Nivel Estudu'])
	for c in ref[ref.max_row]:
		c.font = Font(bold=True)
	for i in range(max(len(SEXU), len(MARITAL), len(STATUS), len(EDUKASAUN))):
		ref.append([SEXU[i][0] if i < len(SEXU) else '', MARITAL[i][0] if i < len(MARITAL) else '',
			STATUS[i][0] if i < len(STATUS) else '', EDUKASAUN[i][0] if i < len(EDUKASAUN) else ''])
	ref.column_dimensions['A'].width = 120
	ref.column_dimensions['B'].width = 36
	ref.column_dimensions['C'].width = 14
	ref.column_dimensions['D'].width = 16

	al = wb.create_sheet('Aldeia')
	al.append(['aldeia_code', 'aldeia', 'suku', 'postu', 'munisipiu'])
	for c in al[1]:
		c.font, c.fill = kab_font, kab_fill
	for a in Aldeia.objects.select_related('village__administrativepost__municipality').order_by('code', 'name'):
		v = a.village
		al.append([a.code or '', a.name, v.name, v.administrativepost.name, v.administrativepost.municipality.name])
	al.freeze_panes = 'A2'
	al.auto_filter.ref = al.dimensions
	for col, w in zip('ABCDE', (14, 30, 28, 28, 22)):
		al.column_dimensions[col].width = w
	return wb
