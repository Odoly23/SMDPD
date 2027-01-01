from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count
from django.db.models.functions import ExtractYear
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from config import roles
from config.decorators import allowed_users
from config.user_utils import c_user_group, alokasaun_scope, can_aloka, membro_scope
from custom.models import Organizasaun
from user.models import UserScope
from membro.forms import AlokasaunForm, AlokasaunTerminaForm
from membro.models import Alokasaun, NIVEL, NIVEL_SLUG, POZISAUN_POR_NIVEL
from membro.akun import pode_kria_login, peran_login, sinkroniza_login
from membro.utils import log_historia


def _tinan_pilih(request):
	"""Periodu ne'ebé hili: 'hotu' (default), 'laiha' (laiha data hakbit) ka tinan (int)."""
	t = (request.GET.get('tinan') or 'hotu').lower()
	if t in ('hotu', 'laiha'):
		return t
	return int(t) if t.isdigit() and 1950 <= int(t) <= timezone.now().year + 1 else 'hotu'


def _periodu(qs, pilih):
	"""Lista periodu (tinan tama PLP) ho total membru; 'Hotu' iha leten, 'Laiha data' iha kraik se iha."""
	agora = timezone.now().year
	por_tinan = {r['tinan']: r['n'] for r in qs.exclude(data_hakbit__isnull=True).order_by()
		.values(tinan=ExtractYear('data_hakbit')).annotate(n=Count('id', distinct=True))}
	laiha = qs.filter(data_hakbit__isnull=True).count()
	inisiu = min([agora - 6] + [t for t in por_tinan if t])
	rows = [{'key': 'hotu', 'label': 'Hotu', 'total': qs.count()}]
	rows += [{'key': t, 'label': str(t), 'total': por_tinan.get(t, 0)} for t in range(agora, max(inisiu, agora - 14) - 1, -1)]
	if laiha:
		rows.append({'key': 'laiha', 'label': 'Laiha data', 'total': laiha})
	for r in rows:
		r['ativu'] = (r['key'] == pilih)
	return rows


@login_required
@allowed_users(allowed_roles=roles.VIEW_ROLES)
def StrukturaPainel(request):
	"""Painel Struktura PLP: periodu (tinan tama PLP) -> entidade (PLP Nasionál/Orgaun) ho grafik, no total ba nivel struktura."""
	from main.views import entitas_ba           # import lokál: evita siklu ho main.views
	group = c_user_group(request.user)
	membros = membro_scope(request.user)
	pilih = _tinan_pilih(request)
	periodu = _periodu(membros, pilih)
	periodu_qs = membros
	if pilih == 'laiha':
		periodu_qs = membros.filter(data_hakbit__isnull=True)
	elif pilih != 'hotu':
		periodu_qs = membros.filter(data_hakbit__year=pilih)
	por_org = {r['organizasaun_id']: r['n'] for r in periodu_qs.filter(organizasaun__isnull=False).order_by().values('organizasaun_id').annotate(n=Count('id', distinct=True))}
	entidade = []
	for kode, org in entitas_ba(request.user, group):
		if kode == 'nasional':
			entidade.append({'naran': 'PLP Nasionál', 'total': periodu_qs.count(), 'url': reverse('entidade-nasional')})
		else:
			entidade.append({'naran': org.name, 'total': por_org.get(org.pk, 0), 'url': reverse('entidade-orgaun', args=[org.hashed])})
	aloks = alokasaun_scope(request.user).filter(ativu='Sim')
	total_org = membros.filter(organizasaun__isnull=False).distinct().count()
	total_str = aloks.exclude(nivel='Organizasaun').values('membro_id').distinct().count()
	por_nivel = {r['nivel']: r['n'] for r in aloks.order_by().values('nivel').annotate(n=Count('membro_id', distinct=True))}
	struktura = [{'slug': n.lower(), 'name': label, 'total': por_nivel.get(n, 0)} for n, label in NIVEL if n != 'Organizasaun']
	context = {
		'group': group, 'struktura': struktura, 'total_org': total_org, 'total_str': total_str,
		'total_struktura': total_str, 'total_entidade': total_org + total_str, 'total_membru': membros.count(),
		'periodu': periodu, 'tinan_pilih': pilih, 'entidade': entidade, 'total_periodu': periodu_qs.count(),
		'grafik_label': [e['naran'] for e in entidade], 'grafik_data': [e['total'] for e in entidade],
		'can_add': group in roles.INPUT_ROLES,
		'title': 'Painel Struktura', 'legend': 'Painel Struktura'
	}
	return render(request, 'membro/struktura_painel.html', context)


def _label(alokasaun):
	return f'{alokasaun.pozisaun} {alokasaun.nivel} {alokasaun.unit() or ""}'.strip()


@login_required
@allowed_users(allowed_roles=roles.MEMBRO_ROLES)
def StrukturaList(request, nivel):
	"""Lista pozisaun iha struktura ida (Nasionál, Departamentu, Munisipiu, Suku, Aldeia, Organizasaun)."""
	if nivel not in NIVEL_SLUG:
		raise Http404
	nama = NIVEL_SLUG[nivel]
	group = c_user_group(request.user)
	objects = sorted(
		alokasaun_scope(request.user).filter(nivel=nama).select_related(
			'membro', 'departamentu__organizasaun', 'municipality', 'post', 'village', 'aldeia', 'organizasaun'),
		key=lambda a: (a.ativu != 'Sim', str(a.unit() or ''), a.rank()))
	logins = {s.membro_id for s in UserScope.objects.filter(membro_id__in=[a.membro_id for a in objects])}
	for a in objects:
		a.pode = can_aloka(request.user, a.nivel, a.departamentu_id, a.organizasaun_id)
		a.pode_login = bool(peran_login(a)) and pode_kria_login(request.user, a)
		a.ada_login = a.membro_id in logins
	label = dict(NIVEL)[nama]
	context = {
		'group': group, 'objects': objects, 'nivel': nivel, 'nivel_label': label, 'can_aloka': group in roles.ALOKA_ROLES,
		'title': f'Struktura {label}', 'legend': f'Struktura {label}'
	}
	return render(request, 'membro/alokasaun_list.html', context)


def _form_context(form, group, nivel, legend):
	return {
		'form': form, 'group': group, 'cancel_url': f'/membro/struktura/{nivel}/',
		'back_url': 'struktura-list', 'back_args': [nivel], 'back_label': 'Struktura',
		'pozisaun_por_nivel': POZISAUN_POR_NIVEL,
		'title': legend, 'legend': legend
	}


@login_required
@allowed_users(allowed_roles=roles.ALOKA_ROLES)
def AlokasaunAdd(request):
	group = c_user_group(request.user)
	nivel = (request.GET.get('nivel') or 'nasional').lower()
	if nivel not in NIVEL_SLUG:
		nivel = 'nasional'
	if request.method == 'POST':
		form = AlokasaunForm(request.POST, request.FILES, user=request.user)
		if form.is_valid():
			instance = form.save(commit=False)
			instance.datetime = timezone.now()
			instance.user = request.user
			instance.save()
			log_historia(request.user, instance.membro, 'Aloka', _label(instance))
			sinkroniza_login(instance.membro)
			messages.success(request, 'Pozisaun aloka ona.')
			if form.cleaned_data.get('kria_login'):
				resposta = _kria_login_depois_aloka(request, instance)
				if resposta:
					return resposta
			return redirect('struktura-list', instance.nivel.lower())
	else:
		form = AlokasaunForm(user=request.user, initial={'nivel': NIVEL_SLUG[nivel]} if group != roles.PRES_ORG else {})
	return render(request, 'membro/alokasaun_form.html', _form_context(form, group, nivel, 'Aloka Pozisaun'))


@login_required
@allowed_users(allowed_roles=roles.ALOKA_ROLES)
def AlokasaunUpdate(request, pk):
	group = c_user_group(request.user)
	obj = get_object_or_404(Alokasaun, pk=pk)
	if not can_aloka(request.user, obj.nivel, obj.departamentu_id, obj.organizasaun_id):
		return render(request, 'home/403.html', status=403)
	if obj.is_confirm:
		messages.error(request, 'Pozisaun ne\'e xavi ona. Loke uluk atu altera.')
		return redirect('struktura-list', obj.nivel.lower())
	file_antigu = obj.file.name if obj.file else ''
	if request.method == 'POST':
		form = AlokasaunForm(request.POST, request.FILES, instance=obj, user=request.user)
		if form.is_valid():
			instance = form.save(commit=False)
			instance.datetime = timezone.now()
			instance.user = request.user
			instance.save()
			if file_antigu and file_antigu != (instance.file.name if instance.file else ''):
				instance.file.storage.delete(file_antigu)          # la husik PDF antigu iha disku
			log_historia(request.user, instance.membro, 'Edita Pozisaun', f'{_label(instance)}, ativu: {instance.ativu}')
			sinkroniza_login(instance.membro)
			messages.success(request, 'Pozisaun atualiza ona.')
			return redirect('struktura-list', instance.nivel.lower())
	else:
		form = AlokasaunForm(instance=obj, user=request.user)
	return render(request, 'membro/alokasaun_form.html', _form_context(form, group, obj.nivel.lower(), 'Edita Pozisaun'))


@login_required
@allowed_users(allowed_roles=roles.ALOKA_ROLES)
@require_POST
def AlokasaunDel(request, pk):
	obj = get_object_or_404(Alokasaun, pk=pk)
	if not can_aloka(request.user, obj.nivel, obj.departamentu_id, obj.organizasaun_id):
		return render(request, 'home/403.html', status=403)
	nivel = obj.nivel.lower()
	if obj.is_confirm:
		messages.error(request, 'Pozisaun ne\'e xavi ona. Loke uluk atu hamoos.')
		return redirect('struktura-list', nivel)
	log_historia(request.user, obj.membro, 'Hamoos Pozisaun', _label(obj))
	membro = obj.membro
	if obj.file:
		obj.file.storage.delete(obj.file.name)
	obj.delete()
	sinkroniza_login(membro)
	messages.warning(request, 'Hamoos ho Susesu!.')
	return redirect('struktura-list', nivel)


@login_required
@allowed_users(allowed_roles=roles.ALOKA_ROLES)
@require_POST
def LoginKria(request, pk):
	"""Kria ka reset konta login ba membru ne'ebé iha pozisaun ne'ebé bele login. Password hatudu dala ida deit."""
	from membro.akun import kria_login
	a = get_object_or_404(Alokasaun.objects.select_related('membro', 'departamentu__organizasaun'), pk=pk)
	if not pode_kria_login(request.user, a):
		return render(request, 'home/403.html', status=403)
	if a.membro.aprovasaun != 'Aprovadu' or a.membro.status != 'Ativu':
		messages.error(request, 'Membru tenke aprovadu no ativu atu hetan login.')
		return redirect('struktura-list', a.nivel.lower())
	user, password = kria_login(a.membro, a)
	log_historia(request.user, a.membro, 'Kria Login', f'Konta {user.username} ({peran_login(a)}) iha {_label(a)}')
	context = {
		'group': c_user_group(request.user), 'membro': a.membro, 'alokasaun': a, 'akun': user, 'password': password,
		'peran': dict(roles.ROLE_LABELS).get(peran_login(a)), 'back_url': f'/membro/struktura/{a.nivel.lower()}/',
		'title': 'Konta Login', 'legend': 'Konta Login'
	}
	return render(request, 'membro/login_kria.html', context)


def _kria_login_depois_aloka(request, a):
	"""Opsionál: kria konta login hamutuk ho pozisaun foun. Retorna response (password dala ida) ka None (la kria; mensajen hatudu)."""
	from membro.akun import kria_login
	membro = a.membro
	if not peran_login(a):
		messages.warning(request, "Pozisaun ne'e la bele iha login (deit pozisaun lideransa ne'ebé iha peran).")
		return None
	if not pode_kria_login(request.user, a):
		messages.warning(request, "Ita la iha direitu atu kria login ba pozisaun ne'e (konta nasionál kria husi Admin).")
		return None
	if UserScope.objects.filter(membro=membro).exists():
		messages.info(request, f'{membro.nome} iha konta login ona; peran atualiza tuir pozisaun. Uza botaun Reset se presiza password foun.')
		return None
	user, password = kria_login(membro, a)
	log_historia(request.user, membro, 'Kria Login', f'Konta {user.username} ({peran_login(a)}) iha {_label(a)}')
	context = {
		'group': c_user_group(request.user), 'membro': membro, 'alokasaun': a, 'akun': user, 'password': password,
		'peran': dict(roles.ROLE_LABELS).get(peran_login(a)), 'back_url': f'/membro/struktura/{a.nivel.lower()}/',
		'title': 'Konta Login', 'legend': 'Konta Login'
	}
	return render(request, 'membro/login_kria.html', context)


def _hetan_alokasaun(request, pk):
	"""Alokasaun iha área ne'ebé uzuáriu bele hare (404 se la)."""
	return get_object_or_404(alokasaun_scope(request.user).select_related(
		'membro', 'departamentu__organizasaun', 'municipality', 'post', 'village', 'aldeia', 'organizasaun'), pk=pk)


@login_required
@allowed_users(allowed_roles=roles.MEMBRO_ROLES)
def AlokasaunDetail(request, pk):
	a = _hetan_alokasaun(request, pk)
	pode = request.user.is_authenticated and c_user_group(request.user) in roles.ALOKA_ROLES and can_aloka(request.user, a.nivel, a.departamentu_id, a.organizasaun_id)
	context = {
		'group': c_user_group(request.user), 'a': a, 'emp': a.membro, 'pode': pode,
		'ada_login': UserScope.objects.filter(membro=a.membro).exists(), 'peran': dict(roles.ROLE_LABELS).get(peran_login(a)) if peran_login(a) else None,
		'back_nivel': a.nivel.lower(), 'title': 'Detallu Nomeasaun', 'legend': f'{a.pozisaun} {a.nivel}'
	}
	return render(request, 'membro/alokasaun_detail.html', context)


@login_required
@allowed_users(allowed_roles=roles.MEMBRO_ROLES)
def AlokasaunPDF(request, pk):
	"""Anexu despacho (PDF, storage privadu): deit ba ema ne'ebé bele hare pozisaun ne'e."""
	from django.http import FileResponse
	a = _hetan_alokasaun(request, pk)
	if not a.file:
		raise Http404
	try:
		arkivu = a.file.open('rb')
	except (FileNotFoundError, ValueError):
		raise Http404
	response = FileResponse(arkivu, content_type='application/pdf')
	response['Content-Disposition'] = 'inline; filename="despacho.pdf"'
	response['Cache-Control'] = 'private, no-store'
	return response


def _alokasaun_bele(request, pk):
	"""Alokasaun ba aksaun (xavi/termina): ALOKA_ROLES no área loos; retorna (obj, None) ka (None, response)."""
	obj = get_object_or_404(Alokasaun.objects.select_related('membro'), pk=pk)
	if not can_aloka(request.user, obj.nivel, obj.departamentu_id, obj.organizasaun_id):
		return None, render(request, 'home/403.html', status=403)
	return obj, None


@login_required
@allowed_users(allowed_roles=roles.ALOKA_ROLES)
@require_POST
def AlokasaunXavi(request, pk):
	"""Xavi (konfirma) ka loke fali pozisaun. Xavi = la bele edita/hamoos."""
	obj, erru = _alokasaun_bele(request, pk)
	if erru:
		return erru
	obj.is_confirm = not obj.is_confirm
	obj.save(update_fields=['is_confirm'])
	log_historia(request.user, obj.membro, 'Xavi Pozisaun' if obj.is_confirm else 'Loke Pozisaun', _label(obj))
	messages.success(request, 'Pozisaun xavi.' if obj.is_confirm else 'Pozisaun loke.')
	return redirect('struktura-list', obj.nivel.lower())


@login_required
@allowed_users(allowed_roles=roles.ALOKA_ROLES)
def AlokasaunTermina(request, pk):
	"""Termina pozisaun ho data no razaun (la hamoos; historia mantein). Konta login sinkroniza."""
	obj, erru = _alokasaun_bele(request, pk)
	if erru:
		return erru
	if obj.ativu != 'Sim':
		messages.info(request, 'Pozisaun ne\'e termina ona.')
		return redirect('struktura-list', obj.nivel.lower())
	if request.method == 'POST':
		form = AlokasaunTerminaForm(request.POST, instance=obj)
		if form.is_valid():
			instance = form.save(commit=False)
			instance.ativu = 'Lae'
			instance.datetime = timezone.now()
			instance.user = request.user
			instance.save()
			log_historia(request.user, instance.membro, 'Termina Pozisaun', f'{_label(instance)}: {instance.reason}')
			sinkroniza_login(instance.membro)
			messages.success(request, 'Pozisaun termina ona.')
			return redirect('struktura-list', instance.nivel.lower())
	else:
		form = AlokasaunTerminaForm(instance=obj, initial={'data_termina': timezone.localdate()})
	context = {
		'form': form, 'group': c_user_group(request.user), 'cancel_url': f'/membro/struktura/{obj.nivel.lower()}/',
		'back_url': 'struktura-list', 'back_args': [obj.nivel.lower()], 'back_label': 'Struktura',
		'title': 'Terminasaun', 'legend': f'Termina {obj.pozisaun}: {obj.membro.nome}'
	}
	return render(request, 'main/form.html', context)
