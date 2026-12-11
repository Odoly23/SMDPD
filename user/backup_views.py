"""Pájina Backup no Restaura (Admin deit)."""
import os
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import FileResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_POST
from config import backup, roles
from config.audit import rai_audit
from config.decorators import allowed_users
from config.user_utils import c_user_group

KONFIRMA = 'RESTAURA'


class _FileTemporariu:
	"""File ne'ebé hamoos an bainhira taka (backup iha dadus sensitivu: la husik iha disku)."""
	def __init__(self, path):
		self.path = path
		self.f = open(path, 'rb')            # noqa: SIM115

	def __getattr__(self, k):
		return getattr(self.f, k)

	def __iter__(self):
		return iter(self.f)

	def close(self):
		try:
			self.f.close()
		finally:
			try:
				os.unlink(self.path)
			except OSError:
				pass


def _password_loos(request):
	return request.user.check_password(request.POST.get('password', ''))


@login_required
@allowed_users(allowed_roles=[roles.ADMIN])
@require_http_methods(['GET'])
def BackupIndex(request):
	pasta = backup.pasta_seguransa()
	antigu = sorted(pasta.glob('antes-restaura_*'), key=lambda f: f.stat().st_mtime, reverse=True)
	context = {'group': c_user_group(request.user), 'title': 'Backup no Restaura', 'legend': 'Backup no Restaura Database',
		'sql_bele': backup.engine() in ('sqlite3', 'mysql'), 'restaura_sql_bele': backup.engine() == 'sqlite3',
		'kopia_seguransa': [f.name for f in antigu], 'konfirma': KONFIRMA}
	return render(request, 'user/backup.html', context)


@login_required
@allowed_users(allowed_roles=[roles.ADMIN])
@require_POST
def BackupDescarga(request):
	formatu = request.POST.get('formatu')
	if formatu not in ('json', 'sql'):
		messages.error(request, 'Hili formatu .json ka .sql.')
		return redirect('backup-index')
	if not _password_loos(request):
		rai_audit(request, 'Backup sala', f'password sala ba descarga .{formatu}')
		messages.error(request, 'Password sala.')
		return redirect('backup-index')
	path = backup.tmp_file('.' + formatu)
	try:
		(backup.dump_json if formatu == 'json' else backup.dump_sql)(path)
	except backup.BackupErru as e:
		os.unlink(path)
		messages.error(request, str(e))
		return redirect('backup-index')
	rai_audit(request, 'Backup Descarga', f'formatu .{formatu}', 0)
	resp = FileResponse(_FileTemporariu(path), as_attachment=True, filename=backup.naran_file(formatu),
		content_type='application/json' if formatu == 'json' else 'application/sql')
	resp['Cache-Control'] = 'no-store'
	return resp


@login_required
@allowed_users(allowed_roles=[roles.ADMIN])
@require_POST
def BackupRestaura(request):
	arkivu = request.FILES.get('arkivu')
	if not arkivu or not arkivu.name.lower().endswith(('.json', '.sql')):
		messages.error(request, 'Hili file .json ka .sql.')
		return redirect('backup-index')
	if request.POST.get('konfirma', '').strip() != KONFIRMA:
		messages.error(request, f'Hakerek "{KONFIRMA}" atu konfirma.')
		return redirect('backup-index')
	if not _password_loos(request):
		rai_audit(request, 'Backup sala', 'password sala ba restaura')
		messages.error(request, 'Password sala.')
		return redirect('backup-index')
	if arkivu.size > backup.MAKS_RESTAURA:
		messages.error(request, 'File boot liu (maksimu 200 MB).')
		return redirect('backup-index')
	username = request.user.username
	ext = '.json' if arkivu.name.lower().endswith('.json') else '.sql'
	path = backup.tmp_file(ext)
	try:
		with open(path, 'wb') as f:
			for chunk in arkivu.chunks():
				f.write(chunk)
		if ext == '.json':
			n = backup.restaura_json(path)
		else:
			backup.restaura_sql(path)
			n = 0
	except backup.BackupErru as e:
		messages.error(request, f'Restaura la halo: {e}')
		return redirect('backup-index')
	except Exception as e:                           # noqa: BLE001  - loaddata/DB erru barak; database la muda (transasaun)
		messages.error(request, f'Restaura falla ({e.__class__.__name__}). Hare kopia seguransa; haree log servidór.')
		return redirect('backup-index')
	finally:
		try:
			os.unlink(path)
		except OSError:
			pass
	# sesaun no uzuáriu antigu bele la iha tan (flush): rai audit ho naran de'it, depois logout molok sesaun salva
	from config.models import AuditLog
	from config.security import ip_husi
	AuditLog.objects.create(user=None, username=username[:150], aksaun='Backup Restaura', detallu=f'file {arkivu.name[:80]} ({ext})', total=n, ip=ip_husi(request))
	logout(request)
	messages.success(request, 'Restaura susesu. Tama fali ho konta husi backup.')
	return redirect('login')
