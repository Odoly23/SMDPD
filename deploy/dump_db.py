"""Dump database (SQLite ka MySQL) ba pasta destinu + manifest. Uza husi deploy/backup.sh.

	python deploy/dump_db.py /dalan/pasta
"""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Core.settings')

import django  # noqa: E402

django.setup()
from django.conf import settings  # noqa: E402


def main(destinu):
	destinu = Path(destinu)
	destinu.mkdir(parents=True, exist_ok=True)
	db = settings.DATABASES['default']
	engine = db['ENGINE'].rsplit('.', 1)[-1]
	if engine == 'sqlite3':
		src = sqlite3.connect(str(db['NAME']))
		dst = sqlite3.connect(str(destinu / 'db.sqlite3'))
		with dst:
			src.backup(dst)                         # backup online ho konsistente (la kopia file simples)
		src.close(); dst.close()
		fiheiru = 'db.sqlite3'
	elif engine == 'mysql':
		env = dict(os.environ, MYSQL_PWD=db.get('PASSWORD') or '')
		cmd = ['mysqldump', '--single-transaction', '--routines', '--no-tablespaces', '-h', db.get('HOST') or 'localhost',
			'-P', str(db.get('PORT') or 3306), '-u', db.get('USER') or 'root', db['NAME']]
		with open(destinu / 'db.sql', 'wb') as f:
			subprocess.run(cmd, env=env, stdout=f, check=True)      # nosec B603 - komandu fixu, argumentu husi settings
		fiheiru = 'db.sql'
	else:
		sys.exit(f'Database {engine} seidauk suporta iha backup ne\'e.')
	(destinu / 'manifest.json').write_text(json.dumps({
		'sistema': 'SPBD-PLP', 'engine': engine, 'fiheiru': fiheiru, 'django': django.get_version(),
		'data': datetime.now(timezone.utc).isoformat()}, indent=2))
	print(f'dump {engine}: {fiheiru}')


if __name__ == '__main__':
	if len(sys.argv) != 2:
		sys.exit(__doc__)
	main(sys.argv[1])
