import csv
import io
from config.utils import CsvAman
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render, redirect
from config import roles
from config.decorators import allowed_users
from config.user_utils import c_user_group
from custom.wilayah_import import FileLaLoos
from config.audit import rai_audit
from membro import importa
from membro.importa import KOLUNA, OBRIGATORIU, MAX_ROWS

XLSX = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


@login_required
@allowed_users(allowed_roles=roles.INPUT_ROLES)
def MembroImportTemplate(request):
	response = HttpResponse(content_type='text/csv; charset=utf-8')
	response['Content-Disposition'] = 'attachment; filename="modelu_importa_membru.csv"'
	response.write('\ufeff')
	w = CsvAman(response)
	w.writerow(KOLUNA)
	w.writerow(['Joao da Silva', 'Mane', '1990-05-20', 'EL-000123', 'AIL-A0001', 'Aileu', 'Casado/a', '', '77123456', 'Rua A', '', '2020-01-15', 'Ativu',
		'', 'S1', '', ''])
	return response


@login_required
@allowed_users(allowed_roles=roles.INPUT_ROLES)
def MembroImportTemplateXlsx(request):
	"""Modelu Excel: folha Membru (mamuk), Ezemplu, Referénsia no Aldeia (kódigu no naran wilayah)."""
	response = HttpResponse(content_type=XLSX)
	response['Content-Disposition'] = 'attachment; filename="modelu_importa_membru.xlsx"'
	importa.modelu_xlsx().save(response)
	return response


@login_required
@allowed_users(allowed_roles=roles.INPUT_ROLES)
def MembroImport(request):
	"""Importa membru barak husi Excel (.xlsx) ka CSV. Linha hotu tenke loos; se iha erru, laiha buat ida mak rai."""
	group = c_user_group(request.user)
	context = {'group': group, 'koluna': KOLUNA, 'obrigatoriu': OBRIGATORIU, 'koluna_naran': importa.KOLUNA_NARAN, 'max_rows': MAX_ROWS,
		'title': 'Importa Membru', 'legend': 'Importa Membru'}
	if request.method == 'POST':
		arkivu = request.FILES.get('arkivu')
		verifika = request.POST.get('verifika') == 'on'
		if not arkivu:
			messages.error(request, 'Hili file Excel (.xlsx) ka CSV uluk.')
			return render(request, 'membro/import.html', context)
		try:
			kab, linhas = importa.baca(arkivu, arkivu.name)
		except FileLaLoos as e:
			messages.error(request, str(e))
			return render(request, 'membro/import.html', context)
		erru_kab = importa.verifika_kabesalhu(kab)
		if erru_kab:
			messages.error(request, erru_kab)
			return render(request, 'membro/import.html', context)
		if not linhas:
			messages.error(request, 'File mamuk.')
			return render(request, 'membro/import.html', context)
		if len(linhas) > MAX_ROWS:
			messages.error(request, f'Linha barak liu (> {MAX_ROWS}). Maximu {MAX_ROWS} ba dala ida; bahagi file ka uza komandu import_membru.')
			return render(request, 'membro/import.html', context)

		forms, erru = importa.proses(linhas, request.user)
		fonte = 'Excel' if arkivu.name.lower().endswith('.xlsx') else 'CSV'
		context.update({'total': len(linhas), 'erru': erru, 'verifika': verifika, 'selesaun': True})
		if erru:
			messages.error(request, f'Import la rai: iha {len(erru)} linha ho erru husi {len(linhas)}. Hadia no tau fali.')
		elif verifika:
			messages.success(request, f'Verifikasaun OK: {len(linhas)} linha loos. Hasai tanda "Verifika deit" atu rai.')
		else:
			total = importa.simpan(forms, request.user, fonte)
			rai_audit(request, 'Importa Membru', f'{fonte}: {arkivu.name[:80]}', total)
			messages.success(request, f'{total} membru importa ho susesu. Hein aprovasaun.')
			return redirect('membro-list')
	return render(request, 'membro/import.html', context)
