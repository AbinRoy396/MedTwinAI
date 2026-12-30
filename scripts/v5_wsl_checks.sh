#!/usr/bin/env bash
# Disposable non-root PostgreSQL 16 and Linux-only synthetic verification.
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
test "$(id -u)" -ne 0
python=${MEDTWIN_TEST_PYTHON:-python3}
pg=$(pg_config --bindir)
"$pg/initdb" --version | grep -q '16\.'
work=$(mktemp -d /tmp/medtwin-v5-checks.XXXXXXXX)
started=0
cleanup() {
    if [[ $started == 1 ]]; then "$pg/pg_ctl" -D "$work/data" -m fast -w stop >/dev/null; fi
    case "$work" in /tmp/medtwin-v5-checks.*) rm -rf -- "$work";; esac
}
trap cleanup EXIT
password=$("$python" -c 'import secrets; print(secrets.token_hex(24))')
printf '%s\n' "$password" > "$work/password"
chmod 600 "$work/password"
port=$("$python" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
"$pg/initdb" -D "$work/data" -U fixture --auth=scram-sha-256 --pwfile="$work/password" >/dev/null
"$pg/pg_ctl" -D "$work/data" -o "-h 127.0.0.1 -p $port -k $work" -l "$work/postgres.log" -w start >/dev/null
started=1
export PGPASSWORD="$password"
"$pg/createdb" -h 127.0.0.1 -p "$port" -U fixture fixture
unset PGPASSWORD
export DATABASE_URL="postgresql+psycopg://fixture:$password@127.0.0.1:$port/fixture"
export MEDTWIN_DOCUMENT_TEST_DATABASE_URL="$DATABASE_URL"
export MEDTWIN_LOCAL_DEVELOPMENT=1 MEDTWIN_AUTH=0 MEDTWIN_STORAGE=postgres
export MEDTWIN_STATE_FILE="$work/state.json" PYTHONPATH="$root/backend:$root"
export MEDTWIN_DOCUMENT_LINUX_DEPLOYMENT_TEST=1 MEDTWIN_REAL_OCR_TEST=1
if [[ ${1:-} != --auth-only ]]; then
    "$python" -m pytest backend/tests/test_document_deployment.py backend/tests/test_phase19_ocr_live.py backend/tests/test_document_postgres.py -q -rs -p no:cacheprovider
fi
export MEDTWIN_AUTH=1
"$python" -m app.migrate
"$python" -m pytest backend/tests/test_workspace.py backend/tests/test_v11_grants.py backend/tests/test_twin_simulation.py backend/tests/test_v5_twin_replay.py -q -rs -p no:cacheprovider
