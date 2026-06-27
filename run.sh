#!/usr/bin/env bash
# OSINT Users Unify XXL — launcher Linux / macOS
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
cd "$HERE"

pick_python() {
  # venv nativo Linux/macOS
  if [[ -x "$ROOT/venv/bin/python" ]]; then
    echo "$ROOT/venv/bin/python"
    return 0
  fi
  if [[ -x "$ROOT/venv/bin/python3" ]]; then
    echo "$ROOT/venv/bin/python3"
    return 0
  fi
  # venv del sistema (Debian/Ubuntu)
  if [[ -x "$ROOT/.venv/bin/python3" ]]; then
    echo "$ROOT/.venv/bin/python3"
    return 0
  fi
  if command -v python3 >/dev/null 2>&1; then
    echo "python3"
    return 0
  fi
  if command -v python >/dev/null 2>&1; then
    echo "python"
    return 0
  fi
  return 1
}

PY="$(pick_python)" || {
  echo "ERROR: no se encontró Python. Instala python3 o crea un venv en $ROOT" >&2
  echo "  python3 -m venv $ROOT/venv && $ROOT/venv/bin/pip install -r $ROOT/requirements.txt" >&2
  exit 127
}

exec "$PY" "$HERE/run_osint_users.py" "$@"
