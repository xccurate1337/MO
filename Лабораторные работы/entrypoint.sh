#!/usr/bin/env bash
set -e

PG_BIN="/usr/lib/postgresql/17/bin"
PGDATA="${PGDATA:-/var/lib/rag_postgres}"
DB_NAME="${DB_NAME:-ragdb}"
DB_USER="${DB_USER:-raguser}"
DB_PASSWORD="${DB_PASSWORD:-password}"
APP_PORT="${APP_PORT:-8080}"

mkdir -p "$PGDATA" /var/run/postgresql
chown -R postgres:postgres "$PGDATA" /var/run/postgresql

if [ ! -f "$PGDATA/PG_VERSION" ]; then
    gosu postgres "$PG_BIN/initdb" -D "$PGDATA" --encoding=UTF8 --locale=C.UTF-8 >/dev/null
    {
        echo "listen_addresses = '127.0.0.1'"
        echo "port = 5432"
    } >> "$PGDATA/postgresql.conf"
    {
        echo "local all all trust"
        echo "host all all 127.0.0.1/32 trust"
    } > "$PGDATA/pg_hba.conf"
fi

gosu postgres "$PG_BIN/pg_ctl" -D "$PGDATA" status >/dev/null 2>&1 || rm -f "$PGDATA/postmaster.pid"
gosu postgres "$PG_BIN/pg_ctl" -D "$PGDATA" -l "$PGDATA/postgresql.log" -o "-k /var/run/postgresql -p 5432" -w start

ROLE_EXISTS="$(gosu postgres psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='${DB_USER}'")"
if [ "$ROLE_EXISTS" != "1" ]; then
    gosu postgres psql -v ON_ERROR_STOP=1 -c "CREATE USER ${DB_USER} WITH SUPERUSER PASSWORD '${DB_PASSWORD}';"
else
    gosu postgres psql -v ON_ERROR_STOP=1 -c "ALTER USER ${DB_USER} WITH SUPERUSER;"
fi

DB_EXISTS="$(gosu postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='${DB_NAME}'")"
if [ "$DB_EXISTS" != "1" ]; then
    gosu postgres psql -v ON_ERROR_STOP=1 -c "CREATE DATABASE ${DB_NAME} OWNER ${DB_USER};"
fi

TABLE_EXISTS="$(gosu postgres psql -d "${DB_NAME}" -tAc "SELECT to_regclass('public.documents') IS NOT NULL;")"
if [ "$TABLE_EXISTS" != "t" ]; then
    if [ -f "/app/data/sql/rag_seed.sql" ]; then
        PGPASSWORD="$DB_PASSWORD" psql -h 127.0.0.1 -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 -f /app/data/sql/rag_seed.sql >/dev/null
    elif [ -f "/app/data/sql/init_rag.sql" ]; then
        PGPASSWORD="$DB_PASSWORD" psql -h 127.0.0.1 -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 -f /app/data/sql/init_rag.sql >/dev/null
    fi
fi

UVICORN_PID=""
cleanup() {
    if [ -n "$UVICORN_PID" ] && kill -0 "$UVICORN_PID" 2>/dev/null; then
        kill -TERM "$UVICORN_PID" 2>/dev/null || true
        wait "$UVICORN_PID" 2>/dev/null || true
    fi
    gosu postgres "$PG_BIN/pg_ctl" -D "$PGDATA" -m fast -w stop >/dev/null 2>&1 || true
}
trap cleanup SIGTERM SIGINT

uvicorn app:app --host 0.0.0.0 --port "$APP_PORT" &
UVICORN_PID=$!
wait "$UVICORN_PID"
