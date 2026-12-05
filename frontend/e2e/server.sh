#!/usr/bin/env bash
set -eu
cd ../backend
test_dir="$(mktemp -d)"
server_pid=""
cleanup() {
  if [ -n "$server_pid" ]; then
    kill "$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
  fi
  rm -f "$test_dir/workflow.db" "$test_dir/workflow.db-journal" "$test_dir/workflow.db-wal" "$test_dir/workflow.db-shm"
  rmdir "$test_dir"
}
trap cleanup EXIT
trap 'exit 130' INT TERM
export HUB_DATABASE_URL="sqlite:///$test_dir/workflow.db"
export HUB_RECAP_PROVIDER=simulated
export HUB_DEMO_PASSWORD="${HUB_E2E_PASSWORD:?Set an isolated test password}"
export HUB_SECURE_COOKIE=0
hub_python="${HUB_TEST_PYTHON:-../.venv/bin/python}"
"$hub_python" -m alembic upgrade head
"$hub_python" -m hub.seed
"$hub_python" -m uvicorn hub.main:app --host 127.0.0.1 --port 8123 &
server_pid="$!"
wait "$server_pid"
