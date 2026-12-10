#!/usr/bin/env bash
# Restaura backup enkriptadu husi deploy/backup.sh.
#
#   BACKUP_PASSPHRASE='...' deploy/restore.sh /dalan/spbd-AAAAMMDD-JJMMSS.tar.gz.enc [--yes]
#
# TAUK uluk aplikasaun (gunicorn/web app) no halo kopia foun molok restaura. Database no pasta media ne'ebé iha ona
# la hamoos: muda naran ba *.antes-restaura-<tempu> (bele hamoos manuál bainhira hotu OK).
set -euo pipefail
umask 077
APP_DIR="${APP_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
PY="${PYTHON:-python3}"
FILE="${1:?Uza: restore.sh <file.tar.gz.enc> [--yes]}"
SIM="${2:-}"
if [ -z "${BACKUP_PASSPHRASE:-}" ] && [ -n "${BACKUP_PASSPHRASE_FILE:-}" ]; then
	BACKUP_PASSPHRASE="$(cat "$BACKUP_PASSPHRASE_FILE")"
fi
: "${BACKUP_PASSPHRASE:?Define BACKUP_PASSPHRASE ka BACKUP_PASSPHRASE_FILE}"
export BACKUP_PASSPHRASE
[ -f "$FILE" ] || { echo "File la iha: $FILE" >&2; exit 1; }
if [ -f "$FILE.sha256" ]; then
	( cd "$(dirname "$FILE")" && sha256sum -c "$(basename "$FILE").sha256" ) || { echo "Integridade la loos (SHA-256). Para." >&2; exit 1; }
else
	echo "AVIZU: laiha file .sha256 - integridade la verifika." >&2
fi
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -pass env:BACKUP_PASSPHRASE -in "$FILE" | tar -C "$TMP" -xzf - \
	|| { echo "La bele loke: passphrase sala ka file aat." >&2; exit 1; }
cat "$TMP/manifest.json"
if [ "$SIM" != "--yes" ]; then
	read -r -p "Restaura ba $APP_DIR? Database agora sei troka. Hakerek 'sim': " R
	[ "$R" = "sim" ] || { echo "Kansela."; exit 1; }
fi
cd "$APP_DIR"
TEMPU="$(date +%Y%m%d-%H%M%S)"
ENGINE="$("$PY" -c "import json;print(json.load(open('$TMP/manifest.json'))['engine'])")"
if [ "$ENGINE" = "sqlite3" ]; then
	DBFILE="$("$PY" - <<'PYEOF'
import os, sys
sys.path.insert(0, '.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Core.settings')
import django; django.setup()
from django.conf import settings
print(settings.DATABASES['default']['NAME'])
PYEOF
)"
	[ -f "$DBFILE" ] && mv "$DBFILE" "$DBFILE.antes-restaura-$TEMPU"
	cp "$TMP/db.sqlite3" "$DBFILE"
	chmod 600 "$DBFILE"
else
	"$PY" - <<PYEOF
import os, subprocess, sys
sys.path.insert(0, '.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Core.settings')
import django; django.setup()
from django.conf import settings
db = settings.DATABASES['default']
env = dict(os.environ, MYSQL_PWD=db.get('PASSWORD') or '')
with open('$TMP/db.sql', 'rb') as f:
    subprocess.run(['mysql', '-h', db.get('HOST') or 'localhost', '-P', str(db.get('PORT') or 3306), '-u', db.get('USER') or 'root', db['NAME']], env=env, stdin=f, check=True)  # nosec B603
PYEOF
fi
for d in private_media media; do
	if [ -d "$TMP/$d" ]; then
		[ -d "$d" ] && mv "$d" "$d.antes-restaura-$TEMPU"
		cp -a "$TMP/$d" "$d"
	fi
done
echo "Restaura OK. Verifika: python manage.py check && python manage.py migrate --plan"
