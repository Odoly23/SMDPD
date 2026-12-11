"""Auditoria asaun sensitivu no limite esporta dadus (proteje dadus membru husi sai barak).

rai_audit(request, 'Esporta CSV', detallu, total) -> rejistu iha AuditLog.
bloku_esporta(request, ...) -> se uzuáriu liu limite oras (ESPORTA_MAKSIMU_ORA) retorna redirect ho avizu, la fo dadus.
"""
from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect
from django.utils import timezone
from config.security import ip_husi

AKSAUN_LIMITE = ('Esporta CSV', 'Imprime Kartaun')


def rai_audit(request, aksaun, detallu='', total=0):
	from config.models import AuditLog
	user = getattr(request, 'user', None)
	autentikadu = user is not None and user.is_authenticated
	AuditLog.objects.create(user=user if autentikadu else None, username=(user.username if autentikadu else '')[:150], aksaun=aksaun[:40],
		detallu=(detallu or '')[:250], total=max(int(total or 0), 0), ip=ip_husi(request))


def liu_limite(user):
	from config.models import AuditLog
	maks = getattr(settings, 'ESPORTA_MAKSIMU_ORA', 20)
	if not maks:
		return False
	desde = timezone.now() - timedelta(hours=1)
	return AuditLog.objects.filter(user=user, aksaun__in=AKSAUN_LIMITE, datetime__gte=desde).count() >= maks


def tolak_esporta(request):
	"""403 se peran la iha direitu esporta (deit EXPORT_ROLES = Sekretaria Nasionál no Sekretaria Orgaun/Movimentu); None se OK."""
	from django.shortcuts import render
	from config import roles
	from config.user_utils import c_user_group
	if c_user_group(request.user) not in roles.EXPORT_ROLES:
		return render(request, 'home/403.html', status=403)
	return None


def bloku_esporta(request):
	"""None se OK; se liu limite: rai audit 'Esporta bloku' no retorna redirect (la fo dadus)."""
	if not liu_limite(request.user):
		return None
	rai_audit(request, 'Esporta bloku', f'liu {settings.ESPORTA_MAKSIMU_ORA} iha oras 1: {request.path}')
	messages.error(request, f'Esporta/imprime to\'o limite ({settings.ESPORTA_MAKSIMU_ORA} dala kada oras). Hein oras balun no koko fali.')
	return redirect(request.path)
