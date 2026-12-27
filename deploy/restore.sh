#!/bin/sh
# Replaces the current database and uploaded files with a backup.
# Usage, from the project folder: deploy/restore.sh db-….dump files-….tar.gz
set -eu
database="${1:?Give the .dump file}"
files="${2:?Give the .tar.gz file}"
compose="docker compose -f docker-compose.prod.yml --env-file .env.production"

printf 'This replaces all current data. Type "replace" to continue: '
read -r answer
[ "$answer" = replace ] || exit 1

$compose stop web worker beat
$compose exec -T db pg_restore -U skillswap -d skillswap --clean --if-exists --single-transaction < "$database"
$compose exec -T api sh -c 'rm -rf /data/media/* /data/private/* && tar -C /data -xzf -' < "$files"
$compose up -d
