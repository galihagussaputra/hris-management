#!/usr/bin/env bash
# HRIS Management — backup/restore drill on scratch targets.
#
# Verifies that a PostgreSQL dump and the media volume can be restored and
# that restored content matches the source. Never touches the live database
# or the live media volume except to read a dump/manifest.
#
# Usage:
#   COMPOSE="docker compose" ./scripts/backup_restore_drill.sh
#   COMPOSE="/usr/libexec/docker/cli-plugins/docker-compose" ./scripts/backup_restore_drill.sh
#
# Environment:
#   BACKUP_DIR          scratch output directory (default: /tmp/opencode/backup-drill)
#   POSTGRES_DB         source database (default: hris_management)
#   COMPOSE_PROJECT_NAME project prefix for the scratch volume (default: hris-management)

set -euo pipefail

COMPOSE="${COMPOSE:-docker compose}"
BACKUP_DIR="${BACKUP_DIR:-/tmp/opencode/backup-drill}"
DB_NAME="${POSTGRES_DB:-hris_management}"
DB_USER="${POSTGRES_USER:-hris_user}"
SCRATCH_DB="hris_restore_drill"
SCRATCH_VOL="${COMPOSE_PROJECT_NAME:-hris-management}_media_restore_drill"
WEB_IMAGE="${WEB_IMAGE:-hris-management-web:latest}"

mkdir -p "$BACKUP_DIR"

cleanup() {
  # Intentionally best-effort: the drill must not mask its own result during cleanup.
  $COMPOSE exec -T db dropdb -U "$DB_USER" --if-exists "$SCRATCH_DB" >/dev/null 2>&1 || true
  docker volume rm "$SCRATCH_VOL" >/dev/null 2>&1 || true
}
trap cleanup EXIT

echo "[1/6] Dump live database '$DB_NAME' (read only)"
$COMPOSE exec -T db pg_dump -U "$DB_USER" -Fc -d "$DB_NAME" > "$BACKUP_DIR/db.dump"
test -s "$BACKUP_DIR/db.dump"

echo "[2/6] Create scratch database '$SCRATCH_DB'"
$COMPOSE exec -T db dropdb -U "$DB_USER" --if-exists "$SCRATCH_DB" >/dev/null
$COMPOSE exec -T db createdb -U "$DB_USER" "$SCRATCH_DB"

echo "[3/6] Restore dump into scratch database"
$COMPOSE exec -T db pg_restore -U "$DB_USER" --no-owner --no-privileges -d "$SCRATCH_DB" < "$BACKUP_DIR/db.dump"

echo "[4/6] Compare row counts on representative tables"
for table in django_migrations hris_branding_brandingprofile employee_employee; do
  source_count=$($COMPOSE exec -T db psql -U "$DB_USER" -At -d "$DB_NAME" -c "SELECT count(*) FROM $table;" | tr -d '[:space:]')
  restore_count=$($COMPOSE exec -T db psql -U "$DB_USER" -At -d "$SCRATCH_DB" -c "SELECT count(*) FROM $table;" | tr -d '[:space:]')
  printf '  %-38s source=%s restored=%s\n' "$table" "$source_count" "$restore_count"
  test "$source_count" = "$restore_count"
done

echo "[5/6] Back up and restore media volume into scratch volume"
$COMPOSE exec -T web tar -czf - -C /app/media . > "$BACKUP_DIR/media.tar.gz"
test -s "$BACKUP_DIR/media.tar.gz"
docker volume create "$SCRATCH_VOL" >/dev/null
docker run --rm --user root --entrypoint sh \
  -v "$SCRATCH_VOL:/media" -v "$BACKUP_DIR:/backup:ro" "$WEB_IMAGE" \
  -c "tar -xzf /backup/media.tar.gz -C /media"

echo "[6/6] Compare media manifests (path + size)"
$COMPOSE exec -T web sh -c 'cd /app/media && find . -type f -printf "%P %s\n" | sort' > "$BACKUP_DIR/media-source.manifest"
docker run --rm --user root --entrypoint sh -v "$SCRATCH_VOL:/media" "$WEB_IMAGE" \
  -c 'cd /media && find . -type f -printf "%P %s\n" | sort' > "$BACKUP_DIR/media-restored.manifest"
diff -u "$BACKUP_DIR/media-source.manifest" "$BACKUP_DIR/media-restored.manifest"
echo "  $(wc -l < "$BACKUP_DIR/media-source.manifest") files matched"

echo "BACKUP/RESTORE DRILL PASS"
