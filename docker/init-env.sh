#!/bin/sh
# Run from the repository root. Omit the email when importing a Windows backup.
set -euC
umask 077
if [ -e .env ]; then
    echo '.env already exists. Keep the original credentials.' >&2
    exit 1
fi
postgres_password=$(openssl rand -hex 32)
app_password=$(openssl rand -hex 32)
jwt_key=$(openssl rand -hex 32)
admin_password=
if [ -n "${1:-}" ]; then
    admin_password=$(openssl rand -hex 16)
fi
cat > .env <<ENV
APP_BIND=127.0.0.1
APP_PORT=8000
POSTGRES_PASSWORD=$postgres_password
APP_DB_PASSWORD=$app_password
JWT_SECRET_KEY=$jwt_key
INITIAL_ADMIN_EMAIL=${1:-}
INITIAL_ADMIN_PASSWORD=$admin_password
ENV
echo 'Created .env. Keep it private and back it up.'
