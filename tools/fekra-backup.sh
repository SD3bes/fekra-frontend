#!/bin/sh
# Fekra Tech Academy - weekly portal backup (Linux / cPanel / any server with curl)
#
# 1. In the portal: Security -> Automatic backups -> Create backup key. Paste it below.
# 2. Save this file on your server, e.g. as  ~/fekra-backup.sh
# 3. Protect it so only you can read the key:      chmod 700 ~/fekra-backup.sh
# 4. Try it once:                                   sh ~/fekra-backup.sh
# 5. Run it every Sunday at 03:00 (crontab -e, or cPanel -> Cron Jobs):
#        0 3 * * 0 /bin/sh $HOME/fekra-backup.sh
#
# Backups are saved in ~/fekra-backups as fekra-backup-YYYY-MM-DD.json.gz; the newest 52 (one year) are kept.
# The key can only download backups. Passwords are never included in a backup.

KEY="PASTE-YOUR-BACKUP-KEY-HERE"
DIR="$HOME/fekra-backups"
KEEP=52
API="https://fekra-backend-roan.vercel.app/api/backup"

umask 077
mkdir -p "$DIR" || exit 1
FILE="$DIR/fekra-backup-$(date +%Y-%m-%d).json"

if curl -fsS --max-time 180 -H "X-Backup-Key: $KEY" "$API" -o "$FILE.part"; then
  mv "$FILE.part" "$FILE" && gzip -f "$FILE"
  echo "Backup saved: $FILE.gz"
else
  rm -f "$FILE.part"
  echo "Backup FAILED - check the key in this file, or create a new one in the portal." >&2
  exit 1
fi

# keep only the newest $KEEP backups
ls -1t "$DIR"/fekra-backup-*.json.gz 2>/dev/null | tail -n +$((KEEP + 1)) | while read -r old; do rm -f "$old"; done
