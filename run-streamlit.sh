#!/usr/bin/env bash
# OSINT Users Unify XXL — Streamlit (Linux / macOS)
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
cd "$HERE"

pick_python() {
  if [[ -x "$ROOT/venv/bin/python" ]]; then echo "$ROOT/venv/bin/python"; return; fi
  if [[ -x "$ROOT/venv/bin/python3" ]]; then echo "$ROOT/venv/bin/python3"; return; fi
  if [[ -x "$ROOT/.venv/bin/python3" ]]; then echo "$ROOT/.venv/bin/python3"; return; fi
  if command -v python3 >/dev/null 2>&1; then echo "python3"; return; fi
  if command -v python >/dev/null 2>&1; then echo "python"; return; fi
  return 1
}

PY="$(pick_python)" || {
  echo "ERROR: no se encontró Python (python3)." >&2
  exit 127
}

exec "$PY" -m streamlit run "$HERE/streamlit_app.py" "$@"
