#!/bin/sh
# Backs up the database and uploaded files, and keeps the last 14 days.
# Usage, from the project folder: deploy/backup.sh /var/backups/skillswap
set -eu
target="${1:?Give a backup folder}"
stamp="$(date +%Y%m%d-%H%M%S)"
compose="docker compose -f docker-compose.prod.yml --env-file .env.production"
mkdir -p "$target"
umask 077

$compose exec -T db pg_dump -U skillswap -Fc skillswap > "$target/db-$stamp.dump.part"
mv "$target/db-$stamp.dump.part" "$target/db-$stamp.dump"
$compose exec -T api tar -C /data -czf - media private > "$target/files-$stamp.tar.gz.part"
mv "$target/files-$stamp.tar.gz.part" "$target/files-$stamp.tar.gz"

find "$target" -name 'db-*.dump' -mtime +14 -delete
find "$target" -name 'files-*.tar.gz' -mtime +14 -delete
echo "Saved $target/db-$stamp.dump and files-$stamp.tar.gz"
