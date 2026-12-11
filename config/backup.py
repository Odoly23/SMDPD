"""Backup no restaura database via web (Admin deit): formatu .json (Django dumpdata) no .sql (SQLite iterdump / MySQL mysqldump).

Seguransa:
- restaura .json: validasaun antes (modelu, formatu, iha konta Admin); kopia seguransa automátiku antes; flush+loaddata iha transasaun ida.
- restaura .sql (SQLite deit): file lee iha database temporáriu ho authorizer (la bele ATTACH/PRAGMA/trigger/view), verifika, depois kopia ba database live no `migrate`.
- Fotu membru (private_media) la tama iha .json/.sql: uza deploy/backup.sh ba file.
"""
import json
import os
import sqlite3
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from django.apps import apps
from django.conf import settings
from django.core.management import call_command
from django.db import connection, transaction

MAKS_RESTAURA = 200 * 1024 * 1024
EXCLUDE = ['contenttypes', 'auth.permission', 'sessions', 'admin.logentry']
EXCLUDE_RESTAURA = {'contenttypes.contenttype', 'auth.permission', 'sessions.session', 'admin.logentry'}


class BackupErru(ValueError):
	pass


def pasta_seguransa():
	p = Path(settings.PRIVATE_MEDIA_ROOT) / 'backups'
	p.mkdir(parents=True, exist_ok=True)
	return p


def _hamoos_antigu(pasta, prefiksu, mantein=5):
	fs = sorted(pasta.glob(prefiksu + '*'), key=lambda f: f.stat().st_mtime, reverse=True)
	for f in fs[mantein:]:
		f.unlink(missing_ok=True)


def naran_file(ext):
	return 'spbd-plp_backup_%s.%s' % (datetime.now().strftime('%Y%m%d_%H%M%S'), ext)


def engine():
	return connection.settings_dict['ENGINE'].rsplit('.', 1)[-1]


# ---------- DUMP ----------
def dump_json(path):
	with open(path, 'w', encoding='utf-8') as f:
		call_command('dumpdata', use_natural_foreign_keys=True, use_natural_primary_keys=True, exclude=EXCLUDE, indent=1, stdout=f)


def dump_sql(path):
	eng = engine()
	if eng == 'sqlite3':
		with open(path, 'w', encoding='utf-8') as f:
			for linha in connection.connection.iterdump():
				f.write(linha + '\n')
	elif eng == 'mysql':
		db = connection.settings_dict
		env = dict(os.environ, MYSQL_PWD=db.get('PASSWORD') or '')
		cmd = ['mysqldump', '--single-transaction', '--no-tablespaces', '-h', db.get('HOST') or 'localhost',
			'-P', str(db.get('PORT') or 3306), '-u', db.get('USER') or 'root', db['NAME']]
		try:
			with open(path, 'wb') as f:
				subprocess.run(cmd, env=env, stdout=f, check=True, timeout=600)      # nosec B603 - argumentu husi settings
		except (OSError, subprocess.SubprocessError) as e:
			raise BackupErru('mysqldump la funsiona iha servidór ne\'e.') from e
	else:
		raise BackupErru('Formatu .sql la suporta ba database ne\'e. Uza .json.')


# ---------- RESTAURA .json ----------
def valida_json(path):
	"""Verifika estrutura antes atu hamoos buat ida; retorna kuantidade rejistu."""
	if os.path.getsize(path) > MAKS_RESTAURA:
		raise BackupErru('File boot liu.')
	try:
		with open(path, encoding='utf-8') as f:
			dados = json.load(f)
	except (ValueError, UnicodeDecodeError) as e:
		raise BackupErru('File .json la validu.') from e
	if not isinstance(dados, list) or not dados:
		raise BackupErru('File .json mamuk ka formatu la loos (tenke lista rejistu dumpdata).')
	ada_admin = False
	for d in dados:
		if not isinstance(d, dict) or 'model' not in d or not isinstance(d.get('fields'), dict):
			raise BackupErru('Rejistu la loos iha file .json.')
		try:
			apps.get_model(d['model'])
		except (LookupError, ValueError) as e:
			raise BackupErru(f'Modelu la existe iha sistema: {d["model"]}') from e
		if d['model'].lower() in EXCLUDE_RESTAURA:
			raise BackupErru(f'Modelu la bele restaura: {d["model"]}')
		if d['model'] == 'auth.user' and d['fields'].get('is_active') and ['admin'] in (d['fields'].get('groups') or []):
			ada_admin = True
	if not ada_admin:
		raise BackupErru('Backup la iha konta Admin ativu: restaura sei halo ita la bele tama. Prosesu para.')
	return len(dados)


def restaura_json(path):
	n = valida_json(path)
	kopia_seguransa()
	with transaction.atomic():
		call_command('flush', interactive=False, verbosity=0)
		call_command('loaddata', str(path), verbosity=0)
	return n


# ---------- RESTAURA .sql (SQLite) ----------
_BOLE = {sqlite3.SQLITE_CREATE_TABLE, sqlite3.SQLITE_CREATE_INDEX, sqlite3.SQLITE_CREATE_TEMP_TABLE, sqlite3.SQLITE_CREATE_TEMP_INDEX,
	sqlite3.SQLITE_INSERT, sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE, sqlite3.SQLITE_TRANSACTION,
	sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_SAVEPOINT, sqlite3.SQLITE_DROP_TABLE, sqlite3.SQLITE_DROP_INDEX, sqlite3.SQLITE_ALTER_TABLE, sqlite3.SQLITE_REINDEX}


def _authorizer(acao, arg1, arg2, db, origem):
	if acao in _BOLE:
		return sqlite3.SQLITE_OK
	if acao == sqlite3.SQLITE_PRAGMA and arg1 in ('foreign_keys', 'defer_foreign_keys'):
		return sqlite3.SQLITE_OK
	return sqlite3.SQLITE_DENY                      # ATTACH/DETACH/PRAGMA seluk/TRIGGER/VIEW


def le_sql_ba_temporariu(path):
	"""Lee file .sql ba database SQLite temporáriu (ho authorizer) no retorna konexaun."""
	if os.path.getsize(path) > MAKS_RESTAURA:
		raise BackupErru('File boot liu.')
	try:
		with open(path, encoding='utf-8') as f:
			sql = f.read()
	except UnicodeDecodeError as e:
		raise BackupErru('File .sql la validu (UTF-8).') from e
	con = sqlite3.connect(':memory:')
	con.set_authorizer(_authorizer)
	try:
		con.executescript(sql)
	except sqlite3.Error as e:
		con.close()
		raise BackupErru(f'File .sql la loos ka la permitidu: {e}') from e
	con.set_authorizer(None)
	try:
		tabelas = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
		if not {'django_migrations', 'auth_user', 'membro_membro'} <= tabelas:
			raise BackupErru('File .sql la mai husi sistema ida-ne\'e (tabela báziku la iha).')
		if con.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
			raise BackupErru('Database iha .sql korruptu.')
		if not con.execute("SELECT 1 FROM auth_user u JOIN auth_user_groups ug ON ug.user_id=u.id JOIN auth_group g ON g.id=ug.group_id "
				"WHERE u.is_active=1 AND g.name='admin' LIMIT 1").fetchone():
			raise BackupErru('Backup la iha konta Admin ativu: restaura sei halo ita la bele tama. Prosesu para.')
	except BackupErru:
		con.close()
		raise
	except sqlite3.Error as e:
		con.close()
		raise BackupErru(f'File .sql la loos: {e}') from e
	return con


def restaura_sql(path, destinu=None):
	if engine() != 'sqlite3':
		raise BackupErru('Restaura .sql husi web deit ba SQLite. Ba MySQL uza komandu `mysql < file.sql`, ka uza .json.')
	src = le_sql_ba_temporariu(path)
	kopia_seguransa()
	try:
		src.backup(destinu if destinu is not None else connection.connection)
	finally:
		src.close()
	if destinu is None:
		call_command('migrate', interactive=False, verbosity=0)


# ---------- kopia seguransa antes restaura ----------
def kopia_seguransa():
	pasta = pasta_seguransa()
	dump_json(pasta / ('antes-restaura_' + naran_file('json')))
	_hamoos_antigu(pasta, 'antes-restaura_')


def tmp_file(sufiksu):
	fd, p = tempfile.mkstemp(suffix=sufiksu, prefix='spbd_')
	os.close(fd)
	return p
