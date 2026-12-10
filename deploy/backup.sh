#!/usr/bin/env bash
# Backup enkriptadu: database + private_media (fotu membru) + media (logo orgaun). La inklui .env (segredu mantein separadu!).
#
#   BACKUP_PASSPHRASE='...' deploy/backup.sh          # ka BACKUP_PASSPHRASE_FILE=/dalan/file (chmod 600)
#   Opsionál: APP_DIR, BACKUP_DIR (defeitu ./backups), BACKUP_KEEP (defeitu 30 kopia ikus), PYTHON
#
# Enkripsaun: AES-256-CBC (openssl, PBKDF2 600.000 iterasaun) + SHA-256 ba verifika integridade molok restaura.
# Rai kopia balun iha fatin seluk (komputadór/servidór seluk) no TESTE restaura dala-dala.
set -euo pipefail
umask 077
APP_DIR="${APP_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
BACKUP_DIR="${BACKUP_DIR:-$APP_DIR/backups}"
KEEP="${BACKUP_KEEP:-30}"
PY="${PYTHON:-python3}"
if [ -z "${BACKUP_PASSPHRASE:-}" ] && [ -n "${BACKUP_PASSPHRASE_FILE:-}" ]; then
	BACKUP_PASSPHRASE="$(cat "$BACKUP_PASSPHRASE_FILE")"
fi
: "${BACKUP_PASSPHRASE:?Define BACKUP_PASSPHRASE ka BACKUP_PASSPHRASE_FILE}"
export BACKUP_PASSPHRASE

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cd "$APP_DIR"
"$PY" deploy/dump_db.py "$TMP"
for d in private_media media; do
	if [ -d "$d" ]; then cp -a "$d" "$TMP/$d"; fi
done
mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"
OUT="$BACKUP_DIR/spbd-$(date +%Y%m%d-%H%M%S).tar.gz.enc"
tar -C "$TMP" -czf - . | openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt -pass env:BACKUP_PASSPHRASE -out "$OUT"
( cd "$BACKUP_DIR" && sha256sum "$(basename "$OUT")" > "$(basename "$OUT").sha256" )
# retensaun: mantein deit KEEP kopia ikus
ls -1t "$BACKUP_DIR"/spbd-*.tar.gz.enc 2>/dev/null | tail -n +"$((KEEP + 1))" | while read -r f; do rm -f "$f" "$f.sha256"; done
echo "OK: $OUT ($(du -h "$OUT" | cut -f1))"
