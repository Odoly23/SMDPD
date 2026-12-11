"""Importa/esporta Orgaun/Movimentu no Departamentu husi Excel (Admin deit).

Folha `Orgaun`: code, name, [titulu], [sede]           (atualiza tuir `code`)
Folha `Departamentu`: orgaun_code (mamuk = PLP Nasionál), code, name   (atualiza tuir orgaun_code + code)
La hamoos buat ida. Logo troka iha Data Master (laiha iha Excel).
"""
from io import BytesIO
from django.db import transaction
from openpyxl import Workbook, load_workbook
from custom.models import Departamentu, Organizasaun

MAX_FILE = 5 * 1024 * 1024
MAX_LINHA = 5000


class FileLaLoos(ValueError):
	pass


def _teks(v):
	return str(v).strip() if v is not None else ''


def _lee_folha(wb, naran, obrigatoriu):
	ws = next((w for w in wb.worksheets if w.title.strip().lower() == naran.lower()), None)
	if ws is None:
		return []
	rows = ws.iter_rows(values_only=True)
	kab = [_teks(c).lower() for c in next(rows, [])]
	falta = [k for k in obrigatoriu if k not in kab]
	if falta:
		raise FileLaLoos(f'Folha {naran}: koluna falta: {", ".join(falta)}')
	out = []
	for n, r in enumerate(rows, start=2):
		if n > MAX_LINHA + 1:
			raise FileLaLoos(f'Folha {naran}: liu {MAX_LINHA} liña.')
		d = {k: _teks(v) for k, v in zip(kab, r) if k}
		if any(d.values()):
			d['_linha'] = n
			out.append(d)
	return out


def lee_xlsx(arkivu):
	if getattr(arkivu, 'size', 0) > MAX_FILE:
		raise FileLaLoos('File boot liu (maksimu 5 MB).')
	try:
		wb = load_workbook(arkivu, read_only=True, data_only=True)
	except Exception as e:                                    # noqa: BLE001  openpyxl/zip lanca tipu barak
		raise FileLaLoos(f'La bele loke file Excel: {e.__class__.__name__}') from e
	org = _lee_folha(wb, 'Orgaun', ['code', 'name'])
	dep = _lee_folha(wb, 'Departamentu', ['orgaun_code', 'code', 'name'])
	if not org and not dep:
		raise FileLaLoos('Laiha folha Orgaun ka Departamentu ho dadus.')
	return {'orgaun': org, 'departamentu': dep}


def importa(d):
	r = {'org_foun': 0, 'org_atualiza': 0, 'dep_foun': 0, 'dep_atualiza': 0, 'erru': []}

	def erru(folha, linha, msg):
		r['erru'].append({'folha': folha, 'linha': linha, 'erru': msg})

	orgs = {o.code.lower(): o for o in Organizasaun.objects.all()}
	for x in d['orgaun']:
		code, nome = x.get('code', ''), x.get('name', '')
		if not code or not nome:
			erru('Orgaun', x['_linha'], 'code no name obrigatóriu'); continue
		if len(code) > 10 or len(nome) > 100:
			erru('Orgaun', x['_linha'], 'code maksimu 10, name maksimu 100 karakter'); continue
		o = orgs.get(code.lower())
		campos = {'name': nome}
		if x.get('titulu'): campos['titulu'] = x['titulu'][:150]
		if x.get('sede'): campos['sede'] = x['sede'][:200]
		if o:
			for k, v in campos.items(): setattr(o, k, v)
			o.save(); r['org_atualiza'] += 1
		else:
			o = Organizasaun.objects.create(code=code, **campos); r['org_foun'] += 1
		orgs[code.lower()] = o
	for x in d['departamentu']:
		oc, code, nome = x.get('orgaun_code', ''), x.get('code', ''), x.get('name', '')
		if not code or not nome:
			erru('Departamentu', x['_linha'], 'code no name obrigatóriu'); continue
		if len(code) > 10 or len(nome) > 100:
			erru('Departamentu', x['_linha'], 'code maksimu 10, name maksimu 100 karakter'); continue
		org = None
		if oc:
			org = orgs.get(oc.lower())
			if not org:
				erru('Departamentu', x['_linha'], f'orgaun_code "{oc}" la hetan'); continue
		dep = Departamentu.objects.filter(organizasaun=org, code__iexact=code).first()
		if dep:
			dep.name = nome; dep.save(); r['dep_atualiza'] += 1
		else:
			Departamentu.objects.create(organizasaun=org, code=code, name=nome); r['dep_foun'] += 1
	return r


def importa_atomiku(d, verifika=False):
	with transaction.atomic():
		r = importa(d)
		if verifika or r['erru']:
			transaction.set_rollback(True)
	return r


def esporta_xlsx():
	wb = Workbook()
	ws = wb.active
	ws.title = 'Orgaun'
	ws.append(['code', 'name', 'titulu', 'sede'])
	for o in Organizasaun.objects.order_by('code'):
		ws.append([o.code, o.name, o.titulu, o.sede])
	wd = wb.create_sheet('Departamentu')
	wd.append(['orgaun_code', 'code', 'name'])
	for x in Departamentu.objects.select_related('organizasaun').order_by('organizasaun__code', 'code'):
		wd.append([x.organizasaun.code if x.organizasaun_id else '', x.code, x.name])
	return wb
