"""
Import/esporta wilayah (Munisipiu, Postu, Suku, Aldeia) husi CSV (pasta) ka Excel (.xlsx).

Excel: workbook ho folha 'Munisipiu', 'Postu', 'Suku', 'Aldeia'; koluna hanesan CSV SMKRE (DM 31/2026):
	Munisipiu: code, name            Postu: munisipiu, code, name
	Suku: suku_code, suku, postu_code (+ munisipiu, postu opsionál)     Aldeia: suku_code, aldeia_code, aldeia
Seguru atu la'o dala barak (update_or_create tuir kódigu).
"""
import csv
import io
import re
import unicodedata
import zipfile
from pathlib import Path
from django.db import transaction
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from custom.models import Municipality, AdministrativePost, Village, Aldeia

# Xave mapa Highcharts (countries/tl/tl-all) tuir kódigu munisipiu. Ataúro seidauk iha iha mapa.
HCKEY = {
	'AIL': 'tl-al', 'AIN': 'tl-an', 'BAU': 'tl-bc', 'BOB': 'tl-bb', 'COV': 'tl-cl', 'DIL': 'tl-dl', 'ERM': 'tl-er',
	'LAU': 'tl-bt', 'LIQ': 'tl-lq', 'MAN': 'tl-mt', 'MNF': 'tl-mf', 'OEC': 'tl-am', 'VIQ': 'tl-vq', 'ATA': '',
}

FOLHA = {
	'munisipiu': ('Munisipiu', ['code', 'name']),
	'postu': ('Postu', ['munisipiu', 'code', 'name']),
	'suku': ('Suku', ['munisipiu', 'suku_code', 'suku', 'postu_code', 'postu']),
	'aldeia': ('Aldeia', ['suku_code', 'aldeia_code', 'aldeia']),
}
OBRIGATORIU = {
	'munisipiu': ['code', 'name'], 'postu': ['munisipiu', 'code', 'name'],
	'suku': ['suku_code', 'suku', 'postu_code'], 'aldeia': ['suku_code', 'aldeia_code', 'aldeia'],
}
MAX_XLSX_BYTES = 5 * 1024 * 1024
MAX_XLSX_UNCOMPRESSED = 60 * 1024 * 1024
MAX_LINHA = 20000


class FileLaLoos(ValueError):
	"""File la bele lee ka la tuir formatu."""


def norma(naran):
	"""Naran sem asentu, espasu no parêntese, atu kompara naran wilayah (la sensível ba letra boot/ki'ik)."""
	s = unicodedata.normalize('NFKD', str(naran or '')).encode('ascii', 'ignore').decode().lower()
	s = re.sub(r'\(.*?\)', '', s)
	s = re.sub(r'[^a-z0-9]', '', s)
	return 'oecusse' if s.startswith('oecusse') else s


def lee_csv(path):
	with open(path, encoding='utf-8-sig') as f:
		return list(csv.DictReader(f))


def lee_pasta_csv(base):
	"""Lee munisipiu.csv no wilayah/*.csv husi pasta `base` (Path)."""
	wil = base / 'wilayah'
	try:
		return {
			'munisipiu': lee_csv(base / 'munisipiu.csv'),
			'postu': lee_csv(next(wil.glob('postu_*.csv'))),
			'suku': lee_csv(next(wil.glob('suku_*.csv'))),
			'aldeia': lee_csv(next(wil.glob('aldeia_*.csv'))),
		}
	except (FileNotFoundError, StopIteration) as e:
		raise FileLaLoos(f'File CSV la hetan iha {base}: {e}')


def _teks(v):
	if v is None:
		return ''
	if isinstance(v, float) and v.is_integer():
		v = int(v)
	return str(v).strip()


def verifika_zip(dados):
	"""Proteje husi file ZIP/XLSX aat: boot demais ka ho makro."""
	try:
		zf = zipfile.ZipFile(io.BytesIO(dados))
	except zipfile.BadZipFile:
		raise FileLaLoos("File la'ós Excel (.xlsx) ne'ebé validu.")
	nomes = [i.filename.lower() for i in zf.infolist()]
	if any(n.endswith('vbaproject.bin') for n in nomes):
		raise FileLaLoos('File ho makro la simu. Rai nu\'udar .xlsx (sem makro).')
	if sum(i.file_size for i in zf.infolist()) > MAX_XLSX_UNCOMPRESSED:
		raise FileLaLoos('File Excel boot demais.')


def lee_xlsx(arkivu):
	"""Lee workbook wilayah (file upload ka path) -> dict tuir folha. Tolak file aat; la lee formula (data_only)."""
	dados = arkivu.read() if hasattr(arkivu, 'read') else Path(arkivu).read_bytes()
	if len(dados) > MAX_XLSX_BYTES:
		raise FileLaLoos('File boot liu 5 MB.')
	verifika_zip(dados)
	try:
		wb = load_workbook(io.BytesIO(dados), read_only=True, data_only=True)
	except Exception:
		raise FileLaLoos("File la bele loke ho Excel (.xlsx).")
	nomes = {n.strip().lower(): n for n in wb.sheetnames}
	hasil = {}
	for chave, (folha, _) in FOLHA.items():
		if folha.lower() not in nomes:
			raise FileLaLoos(f'Folha "{folha}" la iha. Folha tenke: Munisipiu, Postu, Suku, Aldeia.')
		linhas = wb[nomes[folha.lower()]].iter_rows(values_only=True)
		kab = None
		rows = []
		for l in linhas:
			if kab is None:
				if any(c not in (None, '') for c in l):
					kab = [_teks(c).lower() for c in l]
				continue
			if not any(c not in (None, '') for c in l):
				continue
			rows.append({k: _teks(v) for k, v in zip(kab, l) if k})
			if len(rows) > MAX_LINHA:
				raise FileLaLoos(f'Folha "{folha}" ho linha barak liu ({MAX_LINHA}).')
		if kab is None:
			raise FileLaLoos(f'Folha "{folha}" mamuk.')
		falta = [k for k in OBRIGATORIU[chave] if k not in kab]
		if falta:
			raise FileLaLoos(f'Folha "{folha}": koluna la iha: {", ".join(falta)}.')
		hasil[chave] = rows
	wb.close()
	return hasil


def esporta_xlsx():
	"""Workbook ho wilayah ne'ebé iha database agora (bele edita no importa fali)."""
	wb = Workbook()
	wb.remove(wb.active)
	kab_fill = PatternFill('solid', fgColor='04A815')
	data = {
		'munisipiu': [(m.code or '', m.name) for m in Municipality.objects.order_by('code', 'name')],
		'postu': [(p.municipality.code or '', p.code or '', p.name)
			for p in AdministrativePost.objects.select_related('municipality').order_by('municipality__code', 'code', 'name')],
		'suku': [(v.administrativepost.municipality.code or '', v.code or '', v.name, v.administrativepost.code or '', v.administrativepost.name)
			for v in Village.objects.select_related('administrativepost__municipality').order_by('code', 'name')],
		'aldeia': [(a.village.code or '', a.code or '', a.name) for a in Aldeia.objects.select_related('village').order_by('code', 'name')],
	}
	for chave, (folha, koluna) in FOLHA.items():
		ws = wb.create_sheet(folha)
		ws.append(koluna)
		for c in ws[1]:
			c.font, c.fill = Font(bold=True, color='FFFFFF'), kab_fill
		for linha in data[chave]:
			ws.append(list(linha))
		ws.freeze_panes = 'A2'
		for i, k in enumerate(koluna, start=1):
			ws.column_dimensions[chr(64 + i)].width = 34 if k in ('name', 'suku', 'aldeia', 'postu') else 16
		ws.auto_filter.ref = ws.dimensions
	return wb


def importa(d):
	"""Rai wilayah husi dict {'munisipiu','postu','suku','aldeia'} (lista dict). Retorna relatóriu."""
	r = {'mun': 0, 'postu': 0, 'suku': 0, 'aldeia': 0, 'verifika': [], 'erru': []}
	existe = {norma(m.name): m for m in Municipality.objects.all()}
	mun = {}
	for m in d['munisipiu']:
		code = (m.get('code') or '').strip()
		if not code or not (m.get('name') or '').strip():
			r['erru'].append(f'Munisipiu ho kódigu/naran mamuk: {m}')
			continue
		obj = Municipality.objects.filter(code=code).first() or existe.get(norma(m['name']))
		if obj is None:
			obj = Municipality(code=code)
			r['mun'] += 1
		obj.code, obj.name, obj.hckey = code, m['name'].strip(), HCKEY.get(code, obj.hckey if obj.pk else '')
		obj.save()
		mun[code] = obj

	postu = {}
	for p in d['postu']:
		if not (p.get('code') or '').strip() or not (p.get('name') or '').strip():
			r['erru'].append(f'Postu ho kódigu/naran mamuk: {p}')
			continue
		m = mun.get(p.get('munisipiu', ''))
		if not m:
			r['erru'].append(f'Postu {p.get("code")}: munisipiu {p.get("munisipiu")} la iha')
			continue
		obj, foun = AdministrativePost.objects.update_or_create(code=p['code'], defaults={'name': p['name'].strip(), 'municipality': m})
		r['postu'] += int(foun)
		postu[p['code']] = obj

	suku, sen_postu = {}, set()
	for s in d['suku']:
		code = s.get('suku_code', '')
		if not code or not (s.get('suku') or '').strip():
			r['erru'].append(f'Suku ho kódigu/naran mamuk: {s}')
			continue
		if not s.get('postu_code'):
			r['verifika'].append(f"{code} {s.get('suku', '')}")
			sen_postu.add(code)
			continue
		p = postu.get(s['postu_code'])
		if not p:
			r['erru'].append(f'{code} {s.get("suku")}: postu_code "{s["postu_code"]}" la iha')
			continue
		obj, foun = Village.objects.update_or_create(code=code, defaults={'name': s['suku'].strip(), 'administrativepost': p})
		r['suku'] += int(foun)
		suku[code] = obj

	for a in d['aldeia']:
		if not (a.get('aldeia_code') or '').strip() or not (a.get('aldeia') or '').strip():
			r['erru'].append(f'Aldeia ho kódigu/naran mamuk: {a}')
			continue
		if a.get('suku_code', '') in sen_postu:
			continue                                   # suku seidauk iha postu (VERIFIKA): aldeia mós la tama
		v = suku.get(a.get('suku_code', ''))
		if not v:
			r['erru'].append(f'Aldeia {a.get("aldeia_code")}: suku_code "{a.get("suku_code")}" la iha')
			continue
		_, foun = Aldeia.objects.update_or_create(code=a['aldeia_code'], defaults={'name': a['aldeia'].strip(), 'village': v})
		r['aldeia'] += int(foun)
	r['total'] = (Municipality.objects.count(), AdministrativePost.objects.count(), Village.objects.count(), Aldeia.objects.count())
	return r


def importa_atomiku(d, verifika=False):
	"""Importa iha transasaun ida; se `verifika` ka iha erru, la rai buat ida (rollback)."""
	with transaction.atomic():
		r = importa(d)
		if verifika or r['erru']:
			transaction.set_rollback(True)
	return r
