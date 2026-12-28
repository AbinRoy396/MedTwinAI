#!/usr/bin/env bash
# Run only on an ephemeral CI runner with the demo backend already built.
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true ]]
image=$(docker compose images -q backend | head -n 1)
test -n "$image"
# This server has no external interface, published port or persistent data.
# Only the two short-lived test clients share its loopback namespace.
password=$(openssl rand -hex 24)
echo "::add-mask::$password"
database=$(docker run -d --rm --network none --tmpfs /var/lib/postgresql/data \
  -e POSTGRES_PASSWORD="$password" -e POSTGRES_DB=fixture postgres:16-alpine)
trap 'docker stop "$database" >/dev/null' EXIT
for i in {1..45}; do
  if docker exec "$database" pg_isready -h 127.0.0.1 -U postgres -d fixture; then break; fi
  sleep 1
done
docker exec "$database" pg_isready -h 127.0.0.1 -U postgres -d fixture
url="postgresql+psycopg://postgres:$password@127.0.0.1:5432/fixture"
run_tests() {
  local auth="$1"
  shift
  local -a coverage_args=()
  if [[ -n "${MEDTWIN_CI_COVERAGE_DIR:-}" ]]; then
    coverage_args=(--mount "type=bind,source=$MEDTWIN_CI_COVERAGE_DIR,target=/coverage-output"
      -e "CI_COVERAGE_OUTPUT=/coverage-output/postgres-$auth.json"
      -e COVERAGE_FILE=/tmp/.coverage)
  fi
  docker run --rm --read-only --tmpfs /tmp --cap-drop ALL \
    --security-opt no-new-privileges --network "container:$database" \
    -e MEDTWIN_AUTH="$auth" -e MEDTWIN_LOCAL_DEVELOPMENT=1 \
    -e DATABASE_URL="$url" -e MEDTWIN_DOCUMENT_TEST_DATABASE_URL="$url" \
    "${coverage_args[@]}" "$image" sh -ec '
      if [ -n "${CI_COVERAGE_OUTPUT:-}" ]; then
        python -m coverage run --source=app -m pytest -q -rs -p no:cacheprovider --junitxml=/tmp/results.xml "$@"
        python -m coverage json -o "$CI_COVERAGE_OUTPUT"
      else
        python -m pytest -q -rs -p no:cacheprovider --junitxml=/tmp/results.xml "$@"
      fi
      python -c "import xml.etree.ElementTree as ET; root=ET.parse(\"/tmp/results.xml\"); assert not root.findall(\".//skipped\"), \"Unexpected PostgreSQL skip\""
    ' test "$@"
}
# Include transitive users of postgres_docs. Keep live OCR and the
# authenticated workspace in their own environments.
run_tests 0 tests -p scripts.v3_schema_tests \
  --ignore=tests/test_document_deployment.py --ignore=tests/test_workspace.py \
  --ignore=tests/test_phase19_ocr_live.py --ignore=tests/test_phase8_synthetic_pilot.py \
  -k 'not test_composed_workflow_real_ocr_correction_and_publication'
run_tests 1 tests/test_workspace.py::test_concurrent_postgres_writers_preserve_independent_timeline_changes
