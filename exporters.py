"""
Exportadores CSV / Excel / HTML para búsqueda OSINT de usuarios.
"""

from __future__ import annotations

import csv
import html
import json
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from modules.username_discovery import sanitize_export_cell

PROFILE_COLUMNS: List[str] = [
    "keyword_usuario",
    "tipo",
    "plataforma",
    "url",
    "url_final",
    "http_status",
    "herramientas",
    "errores_modulo",
]

VERIFIED_FILL = PatternFill("solid", fgColor="C6EFCE")
UNVERIFIED_FILL = PatternFill("solid", fgColor="FFEB9C")
EMPTY_FILL = PatternFill("solid", fgColor="F2F2F2")


def flatten_username_result(keyword: str, result: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Convierte la salida de ``find_username_profiles`` en filas planas (Excel / CSV / HTML)."""
    errs = sanitize_export_cell("; ".join(result.get("errors") or []))
    out: List[Dict[str, Any]] = []

    for p in result.get("profiles_verified") or []:
        out.append(
            {
                "keyword_usuario": keyword,
                "tipo": "verificado",
                "plataforma": p.get("platform"),
                "url": p.get("url"),
                "url_final": p.get("url_final"),
                "http_status": p.get("http_status"),
                "herramientas": ", ".join(p.get("source_tools") or []),
                "errores_modulo": errs,
            }
        )
    for p in result.get("profiles_unverified") or []:
        out.append(
            {
                "keyword_usuario": keyword,
                "tipo": "no_verificado",
                "plataforma": p.get("platform"),
                "url": p.get("url"),
                "url_final": p.get("url_final"),
                "http_status": p.get("http_status"),
                "herramientas": ", ".join(p.get("source_tools") or []),
                "errores_modulo": errs,
            }
        )
    if not out:
        out.append(
            {
                "keyword_usuario": keyword,
                "tipo": "sin_perfiles",
                "plataforma": "",
                "url": "",
                "url_final": "",
                "http_status": "",
                "herramientas": "",
                "errores_modulo": errs or "sin hallazgos",
            }
        )
    return out


def flatten_all_results(results_by_user: Mapping[str, Mapping[str, Any]]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for keyword, result in results_by_user.items():
        rows.extend(flatten_username_result(keyword, result))
    return rows


def build_summary_rows(results_by_user: Mapping[str, Mapping[str, Any]]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for keyword, result in results_by_user.items():
        summ = result.get("summary") or {}
        rows.append(
            {
                "usuario": keyword,
                "raw_encontrados": summ.get("total_results_raw", 0),
                "verificados": summ.get("total_profiles_verified", 0),
                "no_verificados": summ.get("total_profiles_unverified", 0),
                "herramientas_ejecutadas": summ.get("total_tools_executed", 0),
                "herramientas_disponibles": summ.get("total_tools_available", 0),
                "errores": sanitize_export_cell("; ".join(result.get("errors") or [])),
            }
        )
    return rows


def build_tools_rows(results_by_user: Mapping[str, Mapping[str, Any]]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for keyword, result in results_by_user.items():
        for tool in result.get("tools") or []:
            rows.append(
                {
                    "usuario": keyword,
                    "herramienta": tool.get("name"),
                    "disponible": tool.get("available"),
                    "ejecutada": tool.get("executed"),
                    "exito": tool.get("success"),
                    "resultados": tool.get("results_found", 0),
                    "error": sanitize_export_cell(tool.get("error") or ""),
                }
            )
    return rows


def write_csv(path: str, rows: Sequence[Dict[str, Any]], *, columns: Optional[Sequence[str]] = None) -> None:
    if not rows:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write("(sin datos)\n")
        return
    fieldnames = list(columns or rows[0].keys())
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: sanitize_export_cell(r.get(k)) for k in fieldnames})


def _auto_width(ws) -> None:
    from openpyxl.utils import get_column_letter

    for col in ws.columns:
        max_len = 0
        letter = get_column_letter(col[0].column)
        for cell in col:
            try:
                max_len = max(max_len, len(str(cell.value or "")))
            except Exception:
                pass
        ws.column_dimensions[letter].width = min(max_len + 2, 72)


def _append_sheet(wb: Workbook, title: str, rows: List[Dict[str, Any]], *, color_tipo: bool = False) -> None:
    ws = wb.create_sheet(title=title[:31])
    if not rows:
        ws.append(["(sin datos)"])
        return
    headers = list(rows[0].keys())
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")
    for r in rows:
        ws.append([r.get(h) for h in headers])
    if color_tipo and "tipo" in headers:
        idx = headers.index("tipo")
        for row in ws.iter_rows(min_row=2):
            tipo = str(row[idx].value or "")
            if tipo == "verificado":
                fill = VERIFIED_FILL
            elif tipo == "no_verificado":
                fill = UNVERIFIED_FILL
            else:
                fill = EMPTY_FILL
            for cell in row:
                cell.fill = fill
    _auto_width(ws)


def write_excel(
    path: str,
    profile_rows: List[Dict[str, Any]],
    summary_rows: List[Dict[str, Any]],
    tools_rows: List[Dict[str, Any]],
    *,
    title: str = "OSINT Users Unify XXL",
) -> None:
    wb = Workbook()
    cover = wb.active
    cover.title = "portada"
    cover["A1"] = title
    cover["A1"].font = Font(size=16, bold=True)
    cover["A3"] = "Generado (UTC)"
    cover["B3"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    cover["A4"] = "Usuarios analizados"
    cover["B4"] = len(summary_rows)
    cover["A5"] = "Filas perfiles"
    cover["B5"] = len(profile_rows)
    _auto_width(cover)

    _append_sheet(wb, "usuarios detectados", profile_rows, color_tipo=True)
    _append_sheet(wb, "resumen", summary_rows)
    _append_sheet(wb, "herramientas", tools_rows)
    wb.save(path)


def _esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""))


def _table_html(headers: Sequence[str], rows: Sequence[Mapping[str, Any]]) -> str:
    thead = "".join(f"<th>{_esc(h)}</th>" for h in headers)
    body: List[str] = []
    for r in rows:
        tds: List[str] = []
        for h in headers:
            val = r.get(h, "")
            if h in ("url", "url_final") and val:
                tds.append(f'<td><a href="{_esc(val)}" target="_blank" rel="noopener">{_esc(val)}</a></td>')
            else:
                tds.append(f"<td>{_esc(val)}</td>")
        tipo = str(r.get("tipo", ""))
        cls = ""
        if tipo == "verificado":
            cls = ' class="row-verified"'
        elif tipo == "no_verificado":
            cls = ' class="row-unverified"'
        body.append(f"<tr{cls}>{''.join(tds)}</tr>")
    return f"""
<table>
  <thead><tr>{thead}</tr></thead>
  <tbody>{''.join(body)}</tbody>
</table>"""


def write_html(
    path: str,
    *,
    client: str,
    generated_at: str,
    profile_rows: List[Dict[str, Any]],
    summary_rows: List[Dict[str, Any]],
    tools_rows: List[Dict[str, Any]],
) -> None:
    n_ver = sum(1 for r in profile_rows if r.get("tipo") == "verificado")
    n_unv = sum(1 for r in profile_rows if r.get("tipo") == "no_verificado")
    n_users = len(summary_rows)

    prof_headers = list(PROFILE_COLUMNS)
    sum_headers = list(summary_rows[0].keys()) if summary_rows else ["usuario"]
    tool_headers = list(tools_rows[0].keys()) if tools_rows else ["herramienta"]

    doc = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>OSINT Users Unify XXL — {_esc(client)}</title>
  <style>
    :root {{
      --bg: #0f1419;
      --card: #1a2332;
      --text: #e8eef4;
      --muted: #8b9cb3;
      --accent: #3a6ea5;
      --ok: #2d6a4f;
      --warn: #b08900;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; padding: 1.5rem;
      font-family: "Segoe UI", system-ui, sans-serif;
      background: var(--bg); color: var(--text); line-height: 1.45;
    }}
    h1 {{ margin: 0 0 .25rem; font-size: 1.6rem; }}
    .sub {{ color: var(--muted); margin-bottom: 1.25rem; }}
    .kpis {{ display: flex; flex-wrap: wrap; gap: .75rem; margin-bottom: 1.25rem; }}
    .kpi {{
      background: var(--card); border-radius: 8px; padding: .75rem 1rem; min-width: 120px;
      border: 1px solid #2a3544;
    }}
    .kpi b {{ display: block; font-size: 1.4rem; color: #fff; }}
    .kpi span {{ font-size: .8rem; color: var(--muted); }}
    section {{ background: var(--card); border-radius: 10px; padding: 1rem 1.1rem; margin-bottom: 1rem; border: 1px solid #2a3544; }}
    h2 {{ margin: 0 0 .75rem; font-size: 1.1rem; color: #c5d4e8; }}
    .table-wrap {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: .85rem; }}
    th, td {{ padding: .45rem .55rem; border-bottom: 1px solid #2a3544; text-align: left; vertical-align: top; }}
    th {{ background: #243044; color: #dbe4f0; position: sticky; top: 0; }}
    tr.row-verified td {{ background: rgba(45, 106, 79, .22); }}
    tr.row-unverified td {{ background: rgba(176, 137, 0, .15); }}
    a {{ color: #7eb8ff; word-break: break-all; }}
    footer {{ margin-top: 1.5rem; font-size: .75rem; color: var(--muted); }}
  </style>
</head>
<body>
  <h1>OSINT Users Unify XXL</h1>
  <p class="sub">Cliente / alcance: <strong>{_esc(client)}</strong> · Generado: {_esc(generated_at)}</p>
  <div class="kpis">
    <div class="kpi"><b>{n_users}</b><span>Usuarios buscados</span></div>
    <div class="kpi"><b>{n_ver}</b><span>Perfiles verificados (HTTP 200)</span></div>
    <div class="kpi"><b>{n_unv}</b><span>Perfiles no verificados</span></div>
    <div class="kpi"><b>{len(profile_rows)}</b><span>Filas totales</span></div>
  </div>
  <section>
    <h2>Resumen por usuario</h2>
    <div class="table-wrap">{_table_html(sum_headers, summary_rows)}</div>
  </section>
  <section>
    <h2>Usuarios detectados (Sherlock / Maigret / Socialscan)</h2>
    <div class="table-wrap">{_table_html(prof_headers, profile_rows[:2000])}</div>
  </section>
  <section>
    <h2>Estado de herramientas</h2>
    <div class="table-wrap">{_table_html(tool_headers, tools_rows)}</div>
  </section>
  <footer>Motor: modules/username_discovery.py · SenCTINEL CTI Express</footer>
</body>
</html>"""
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(doc)


def safe_slug(value: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]", "_", (value or "").strip())
    return s.strip("_") or "OSINT"


def create_output_folder(base_dir: str, client: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder = os.path.join(base_dir, "OUTPUTS", f"{safe_slug(client)}_{ts}")
    os.makedirs(folder, exist_ok=True)
    return folder


def export_bundle(
    output_dir: str,
    client: str,
    results_by_user: Mapping[str, Mapping[str, Any]],
    *,
    basename: Optional[str] = None,
) -> Dict[str, str]:
    """
    Escribe CSV, Excel, HTML y JSON crudo en ``output_dir``.
    Devuelve rutas absolutas de cada fichero generado.
    """
    profile_rows = flatten_all_results(results_by_user)
    summary_rows = build_summary_rows(results_by_user)
    tools_rows = build_tools_rows(results_by_user)
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    base = basename or f"OSINT_users_{safe_slug(client)}"
    csv_path = os.path.join(output_dir, f"{base}.csv")
    xlsx_path = os.path.join(output_dir, f"{base}.xlsx")
    html_path = os.path.join(output_dir, f"{base}.html")
    json_path = os.path.join(output_dir, f"{base}_raw.json")

    write_csv(csv_path, profile_rows, columns=PROFILE_COLUMNS)
    write_excel(xlsx_path, profile_rows, summary_rows, tools_rows)
    write_html(
        html_path,
        client=client,
        generated_at=generated_at,
        profile_rows=profile_rows,
        summary_rows=summary_rows,
        tools_rows=tools_rows,
    )
    with open(json_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(results_by_user), f, ensure_ascii=False, indent=2)

    manifest_path = os.path.join(output_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(
            {
                "product": "OSINTusers-Unify-XXL",
                "client": client,
                "generated_at": generated_at,
                "users": list(results_by_user.keys()),
                "files": {
                    "csv": os.path.basename(csv_path),
                    "xlsx": os.path.basename(xlsx_path),
                    "html": os.path.basename(html_path),
                    "raw_json": os.path.basename(json_path),
                },
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    return {
        "csv": csv_path,
        "xlsx": xlsx_path,
        "html": html_path,
        "json": json_path,
        "manifest": manifest_path,
    }
