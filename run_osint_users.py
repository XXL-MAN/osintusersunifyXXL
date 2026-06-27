#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OSINT Users Unify XXL — búsqueda de usuarios en redes (Sherlock / Maigret / Socialscan)
y exportación a Excel, CSV y HTML.

Uso:
  python run_osint_users.py --client ACME --users cysae,@antonio
  python run_osint_users.py --client ACME --users-file usuarios.txt --timeout 15
  python run_osint_users.py --smoke
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

_PKG_ROOT = Path(__file__).resolve().parent
_PROJECT_ROOT = _PKG_ROOT.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from modules.username_discovery import (  # noqa: E402
    ensure_osint_tools_on_path,
    find_username_profiles,
    is_tool_available,
    normalize_osint_username_token,
)
from exporters import create_output_folder, export_bundle  # noqa: E402


def _parse_users(values: List[str], users_file: str | None) -> List[str]:
    tokens: List[str] = []
    for v in values:
        tokens.extend(re.split(r"[,\n\s]+", v))
    if users_file:
        with open(users_file, encoding="utf-8-sig", errors="replace") as f:
            for line in f:
                t = line.split("#", 1)[0].strip()
                if t:
                    tokens.append(t)
    seen: set[str] = set()
    out: List[str] = []
    for raw in tokens:
        norm = normalize_osint_username_token(raw)
        if norm and norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


def run_search(
    users: List[str],
    *,
    timeout: int = 12,
    on_progress=None,
) -> Dict[str, Dict[str, Any]]:
    ensure_osint_tools_on_path()
    results: Dict[str, Dict[str, Any]] = {}
    total = len(users)
    for i, user in enumerate(users, start=1):
        if on_progress:
            on_progress(i, total, user)
        print(f"[{i}/{total}] Buscando @{user} …", flush=True)
        t0 = time.perf_counter()
        results[user] = find_username_profiles(user, timeout=timeout)
        summ = results[user].get("summary") or {}
        print(
            f"  → raw={summ.get('total_results_raw', 0)} "
            f"verified={summ.get('total_profiles_verified', 0)} "
            f"unverified={summ.get('total_profiles_unverified', 0)} "
            f"({time.perf_counter() - t0:.1f}s)",
            flush=True,
        )
    return results


def smoke_check() -> int:
    ensure_osint_tools_on_path()
    print("OSINT Users Unify XXL — disponibilidad de herramientas\n")
    rc = 0
    for name in ("sherlock", "maigret", "socialscan"):
        ok = is_tool_available(name)
        print(f"  {name:12} {'OK' if ok else 'NO'}")
        if not ok:
            rc = 1
    return rc


def main() -> int:
    ap = argparse.ArgumentParser(description="OSINT Users Unify XXL — export Excel / CSV / HTML")
    ap.add_argument("--client", default="OSINT", help="Nombre del cliente o alcance del informe")
    ap.add_argument(
        "--users",
        action="append",
        default=[],
        help="Usuario(s) separados por coma, espacio o @ (repetible)",
    )
    ap.add_argument("--users-file", help="Fichero TXT/CSV con un usuario por línea")
    ap.add_argument("--timeout", type=int, default=12, help="Timeout HTTP por URL (3–120)")
    ap.add_argument(
        "--output-dir",
        help="Carpeta de salida (por defecto OSINTusers-Unify-XXL/OUTPUTS/<cliente>_<ts>)",
    )
    ap.add_argument("--smoke", action="store_true", help="Comprobar herramientas OSINT (rápido)")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

    if args.smoke:
        return smoke_check()

    users = _parse_users(args.users, args.users_file)
    if not users:
        print("Indica al menos un usuario con --users o --users-file.", file=sys.stderr)
        return 1

    timeout = max(3, min(120, int(args.timeout)))
    client = (args.client or "OSINT").strip()

    out_dir = args.output_dir
    if not out_dir:
        out_dir = create_output_folder(str(_PKG_ROOT), client)
    else:
        os.makedirs(out_dir, exist_ok=True)

    print(f"[INFO] Cliente: {client}")
    print(f"[INFO] Usuarios: {', '.join(users)}")
    print(f"[INFO] Salida: {out_dir}")

    results = run_search(users, timeout=timeout)
    paths = export_bundle(out_dir, client, results)

    print("\n[INFO] Exportación completada:")
    for kind, path in paths.items():
        print(f"  {kind:8} → {path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
