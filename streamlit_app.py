#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Interfaz Streamlit para OSINT Users Unify XXL."""

from __future__ import annotations

import io
import os
import re
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import streamlit as st

_PKG_ROOT = Path(__file__).resolve().parent
_PROJECT_ROOT = _PKG_ROOT.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from modules.username_discovery import normalize_osint_username_token  # noqa: E402
from exporters import export_bundle, flatten_all_results  # noqa: E402
from run_osint_users import run_search  # noqa: E402

st.set_page_config(
    page_title="OSINT Users Unify XXL",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.title("OSINT Users Unify XXL")
st.caption("Búsqueda de usuarios en redes sociales · Sherlock / Maigret / Socialscan · Export Excel, CSV, HTML")

client_name = st.text_input("Cliente / alcance", placeholder="MiEmpresa")
timeout = st.sidebar.slider("Timeout HTTP (s)", min_value=3, max_value=120, value=12)

users_text = st.text_area(
    "Usuarios a buscar",
    placeholder="@usuario1\nusuario2, usuario3",
    help="Uno por línea o separados por comas/espacios. Se ignora la @ inicial.",
)
uploaded = st.file_uploader("O cargar fichero TXT/CSV", type=["txt", "csv"])

users: List[str] = []
raw_tokens: List[str] = []
if users_text:
    raw_tokens.extend(re.split(r"[,\n\s]+", users_text))
if uploaded:
    raw_tokens.extend(
        line.split("#", 1)[0].strip()
        for line in uploaded.getvalue().decode("utf-8", errors="ignore").splitlines()
        if line.strip()
    )
seen: set[str] = set()
for raw in raw_tokens:
    norm = normalize_osint_username_token(raw)
    if norm and norm not in seen:
        seen.add(norm)
        users.append(norm)

if users:
    st.success(f"Usuarios a analizar: {len(users)}")
    st.code("\n".join(f"@{u}" for u in users))
else:
    st.info("Introduce al menos un usuario.")

run_btn = st.button(
    "Buscar y exportar",
    type="primary",
    disabled=not (client_name.strip() and users),
)

if run_btn:
    progress = st.progress(0)
    status = st.empty()
    client = client_name.strip()

    def _on_progress(cur: int, total: int, user: str) -> None:
        progress.progress(int(cur / total * 90))
        status.info(f"[{cur}/{total}] Buscando @{user}…")

    with st.spinner("Ejecutando herramientas OSINT…"):
        results = run_search(users, timeout=timeout, on_progress=_on_progress)

    with tempfile.TemporaryDirectory() as td:
        paths = export_bundle(td, client, results)
        progress.progress(100)
        status.success("Exportación completada")

        profile_rows = flatten_all_results(results)
        st.dataframe(profile_rows, use_container_width=True)

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in paths.values():
                if os.path.isfile(p):
                    zf.write(p, arcname=os.path.basename(p))
        buf.seek(0)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        st.download_button(
            "Descargar ZIP (Excel + CSV + HTML + JSON)",
            data=buf.getvalue(),
            file_name=f"OSINT_users_{client}_{ts}.zip",
            mime="application/zip",
        )

        col1, col2, col3 = st.columns(3)
        with col1:
            with open(paths["csv"], "rb") as f:
                st.download_button("CSV", f.read(), file_name=os.path.basename(paths["csv"]))
        with col2:
            with open(paths["xlsx"], "rb") as f:
                st.download_button("Excel", f.read(), file_name=os.path.basename(paths["xlsx"]))
        with col3:
            with open(paths["html"], "rb") as f:
                st.download_button("HTML", f.read(), file_name=os.path.basename(paths["html"]))
