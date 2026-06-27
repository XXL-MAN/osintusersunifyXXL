# OSINT Users Unify XXL

Módulo **autónomo** para buscar usuarios en redes sociales reutilizando
`modules/username_discovery.py` (Sherlock, Maigret, Socialscan) y exportar el
resultado en **Excel**, **CSV** y **HTML**.

📄 **Documentación completa y mensaje Telegram:** [`MODULO.md`](MODULO.md)

## Requisitos

Mismas dependencias que el proyecto principal (`requirements.txt`):

```bash
pip install sherlock-project maigret socialscan openpyxl streamlit
```

Ejecutar desde el **venv** del proyecto para que las CLI OSINT estén en el `PATH`.

## CLI

### Linux / servidor (Xeon, etc.)

```bash
cd OSINTusers-Unify-XXL
chmod +x run.sh run-streamlit.sh   # solo la primera vez
./run.sh --smoke
./run.sh --client ACME --users cysae,@antonio --timeout 15
./run-streamlit.sh
```

Si `./run.sh` falla con «python: not found», el script ya usa `python3` automáticamente.
En Linux **no** sirve un `venv` copiado desde Windows (`venv/Scripts/`); usa `python3` del sistema
o crea un venv nativo:

```bash
cd ..   # raíz del proyecto
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

Alternativa directa (sin script):

```bash
python3 run_osint_users.py --client ACME --users cysae
```

### Windows

Doble clic o consola:

- `0-RUN-CLI.bat --client ACME --users cysae`
- `0-RUN-STREAMLIT.bat`

Usa `venv\Scripts\python.exe` del proyecto si existe; si no, el launcher `py -3`.

```bash
cd OSINTusers-Unify-XXL

# Comprobar herramientas (rápido)
python run_osint_users.py --smoke

# Uno o varios usuarios
python run_osint_users.py --client ACME --users cysae,@antonio --timeout 15

# Desde fichero (un usuario por línea)
python run_osint_users.py --client ACME --users-file usuarios.txt
```

### Salida

Se crea una carpeta en `OSINTusers-Unify-XXL/OUTPUTS/<cliente>_<timestamp>/`:

| Fichero | Contenido |
|---------|-----------|
| `OSINT_users_*.csv` | Perfiles detectados (hoja plana) |
| `OSINT_users_*.xlsx` | Portada + usuarios detectados + resumen + herramientas |
| `OSINT_users_*.html` | Informe navegable con KPIs y tablas |
| `OSINT_users_*_raw.json` | JSON completo por usuario |
| `manifest.json` | Metadatos del run |

## Streamlit

```bash
cd OSINTusers-Unify-XXL
streamlit run streamlit_app.py
```

Permite introducir usuarios, lanzar la búsqueda y descargar un ZIP con todos los formatos.

## Columnas exportadas (perfiles)

- `keyword_usuario`, `tipo` (verificado / no_verificado / sin_perfiles)
- `plataforma`, `url`, `url_final`, `http_status`
- `herramientas`, `errores_modulo`

## Variables de entorno (opcional)

Las mismas que `username_discovery.py`:

- `SENCTINEL_MAIGRET_TOP_SITES` — sitios top Maigret (default 120)
- `SENCTINEL_SHERLOCK_SITES` — lista de sitios Sherlock (`--site`)
- `SENCTINEL_INSECURE_SSL=1` — desactivar verificación TLS (solo lab)

## Integración con CTI Express

El informe completo CTI Express sigue usando la misma lógica en `cti_express.py`.
Este módulo es para **runs dedicados solo a usuarios OSINT** con exportación unificada.
