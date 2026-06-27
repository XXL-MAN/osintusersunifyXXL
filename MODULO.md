# OSINT Users Unify XXL — Documentación del módulo

Módulo **autónomo** dentro del proyecto **SenCTINEL / CTI Express** para buscar presencia de usuarios en redes sociales y exportar los resultados en varios formatos.

Reutiliza el motor `modules/username_discovery.py`, que orquesta **Sherlock**, **Maigret** y **Socialscan**, unifica hallazgos, deduplica URLs y verifica cada perfil con comprobación DNS + HTTP (HTTP 200 = verificado).

---

## ¿Qué hace?

1. Recibe una lista de **usernames** (con o sin `@`).
2. Lanza las herramientas OSINT disponibles en el entorno.
3. Agrupa perfiles por URL, marca verificados / no verificados.
4. Exporta todo en **Excel**, **CSV**, **HTML**, **JSON** y un `manifest.json`.

Es útil cuando solo necesitas el bloque de **usuarios OSINT** sin ejecutar el informe CTI completo (dominios, Shodan, DNSTwist, etc.).

---

## Estructura del módulo

```
OSINTusers-Unify-XXL/
├── run_osint_users.py      # CLI principal
├── streamlit_app.py        # Interfaz web
├── exporters.py            # Exportación CSV / Excel / HTML / JSON
├── run.sh                  # Launcher Linux / macOS
├── run-streamlit.sh        # Streamlit en Linux
├── 0-RUN-CLI.bat           # Launcher Windows (CLI)
├── 0-RUN-STREAMLIT.bat     # Launcher Windows (Streamlit)
├── README.md               # Referencia rápida
├── MODULO.md               # Este documento
└── OUTPUTS/                # Salidas por ejecución
```

**Dependencia interna:** `../modules/username_discovery.py` (debe ejecutarse desde la raíz del proyecto o con el `PATH` de Python apuntando a ella).

---

## Dependencias

### Python

- **Python 3.9+** recomendado (mismo criterio que CTI Express).

### Paquetes pip

Instalar desde la raíz del proyecto:

```bash
pip install -r requirements.txt
```

Paquetes relevantes para este módulo:

| Paquete | Uso |
|---------|-----|
| `sherlock-project` | CLI `sherlock` (no confundir con el PyPI `sherlock`) |
| `maigret` | CLI `maigret` |
| `socialscan` | CLI `socialscan` |
| `openpyxl` | Export Excel |
| `requests` | Verificación HTTP de URLs |
| `streamlit` | Interfaz web (opcional) |

### Comprobar herramientas (sin búsqueda real)

```bash
cd OSINTusers-Unify-XXL
./run.sh --smoke          # Linux
python run_osint_users.py --smoke   # alternativa
```

Salida esperada:

```
sherlock     OK
maigret      OK
socialscan   OK
```

Si alguna marca **NO**, revisar instalación pip y que el `Scripts/` (Windows) o `bin/` (Linux) del venv esté en el `PATH`.

---

## Instalación

### Linux / servidor

```bash
cd /ruta/al/proyecto/0-VersionUnificada-InformeExpress
python3 -m venv venv
./venv/bin/pip install -r requirements.txt

cd OSINTusers-Unify-XXL
chmod +x run.sh run-streamlit.sh
./run.sh --smoke
```

> **Importante:** un `venv` creado en Windows (`venv/Scripts/`) **no funciona** en Linux. Hay que crear un venv nativo en el servidor.

### Windows

```cmd
cd C:\ruta\al\proyecto\0-VersionUnificada-InformeExpress
py -3 -m venv venv
venv\Scripts\pip install -r requirements.txt

cd OSINTusers-Unify-XXL
0-RUN-CLI.bat --smoke
```

Los `.bat` usan `venv\Scripts\python.exe` si existe; si no, el launcher `py -3`.

---

## Uso

### CLI — un usuario o varios

```bash
./run.sh --client MiEmpresa --users cysae,@antonio --timeout 15
```

Desde fichero (un usuario por línea):

```bash
./run.sh --client MiEmpresa --users-file usuarios.txt
```

Argumentos útiles:

| Argumento | Descripción |
|-----------|-------------|
| `--client` | Nombre del cliente / alcance (aparece en informes) |
| `--users` | Usuarios separados por coma, espacio o `@` (repetible) |
| `--users-file` | Fichero TXT/CSV con un término por línea |
| `--timeout` | Timeout HTTP por URL (3–120 s, default 12) |
| `--output-dir` | Carpeta de salida personalizada |
| `--smoke` | Solo comprobar herramientas OSINT |

### Streamlit

```bash
./run-streamlit.sh
# Windows: 0-RUN-STREAMLIT.bat
```

Permite introducir usuarios, lanzar la búsqueda y descargar un **ZIP** con Excel, CSV, HTML y JSON.

---

## Salida generada

Carpeta: `OUTPUTS/<cliente>_<YYYYMMDD_HHMMSS>/`

| Fichero | Contenido |
|---------|-----------|
| `OSINT_users_*.csv` | Tabla plana de perfiles |
| `OSINT_users_*.xlsx` | Hojas: portada, usuarios detectados, resumen, herramientas |
| `OSINT_users_*.html` | Informe navegable con KPIs y enlaces |
| `OSINT_users_*_raw.json` | JSON completo por usuario |
| `manifest.json` | Metadatos del run |

### Columnas (perfiles)

- `keyword_usuario` — término buscado  
- `tipo` — `verificado` / `no_verificado` / `sin_perfiles`  
- `plataforma`, `url`, `url_final`, `http_status`  
- `herramientas` — Sherlock / Maigret / Socialscan que aportaron el hallazgo  
- `errores_modulo` — errores globales del run  

**Verificado** = DNS resuelve y HTTP responde **200**. El resto queda como no verificado (puede existir el perfil pero bloqueado, redirección, etc.).

---

## Variables de entorno (opcional)

| Variable | Efecto |
|----------|--------|
| `SENCTINEL_MAIGRET_TOP_SITES` | Sitios top Maigret (default `120`; menos = más rápido) |
| `SENCTINEL_SHERLOCK_SITES` | Lista `sitio1,sitio2` → limita Sherlock a esos sitios |
| `SENCTINEL_INSECURE_SSL=1` | Desactiva verificación TLS (**solo laboratorio**) |

---

## Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---------|----------------|----------|
| `python: not found` (Linux) | Solo existe `python3` | Usar `./run.sh` actualizado o `python3 run_osint_users.py` |
| Herramientas `NO` en `--smoke` | pip no instalado en el venv activo | `pip install sherlock-project maigret socialscan` |
| 0 perfiles con usuario conocido | Timeout bajo o salida CLI cambiada | Subir `--timeout`; probar `python modules/username_discovery.py --users X` |
| Run muy lento | Maigret escanea cientos de sitios | `export SENCTINEL_MAIGRET_TOP_SITES=50` |
| venv no activo en Windows | `.bat` sin venv | Crear venv en raíz del proyecto |

---

## Relación con CTI Express

El informe completo **SenCTINEL** (`cti_express.py` + `senCTInel_streamlit_app.py`) usa la **misma lógica** de `username_discovery.py` dentro del pipeline global.

**OSINT Users Unify XXL** es un acceso directo: mismo motor, exportación dedicada, sin dominios ni reputación IP.

---

## Mensaje para grupo de Telegram

Copia y pega el bloque siguiente (puedes acortar o adaptar el tono):

---

```
🔍 OSINT Users Unify XXL — nuevo módulo SenCTINEL

Hemos añadido un módulo autónomo para buscar usuarios en redes sociales (Sherlock + Maigret + Socialscan) y exportar resultados en Excel, CSV y HTML.

📂 Carpeta: OSINTusers-Unify-XXL/
🔗 Motor: modules/username_discovery.py (mismo que el informe CTI Express)

Qué hace:
• Recibe usernames (con o sin @)
• Unifica y deduplica perfiles entre herramientas
• Verifica URLs (DNS + HTTP 200 = perfil verificado)
• Genera Excel, CSV, HTML, JSON y manifest

Cómo probar (rápido):
Linux → cd OSINTusers-Unify-XXL && ./run.sh --smoke
Windows → 0-RUN-CLI.bat --smoke

Ejemplo real:
./run.sh --client TEST --users usuario1,usuario2 --timeout 15

🙏 Pedimos ayuda al grupo para:
1. Probar en distintos SO (Windows / Linux) y confirmar que sherlock, maigret y socialscan aparecen como OK en --smoke
2. Revisar dependencias pip (requirements.txt) y reportar si falta algo en vuestro entorno
3. Lanzar búsquedas con usuarios de prueba y comentar si los exports (xlsx/csv/html) se generan bien
4. Avisar de timeouts, falsos negativos o errores de parseo de alguna herramienta

Si algo falla, indicad:
• SO y versión de Python
• Salida de --smoke
• Comando usado y mensaje de error (captura o texto)

Gracias por echar un ojo 🚀 Cualquier feedback nos ayuda a dejarlo estable antes de usarlo en cliente.
```

---

## Contacto / feedback

Documentar incidencias con:

1. Sistema operativo y versión de Python (`python3 --version`)
2. Salida de `./run.sh --smoke`
3. Comando ejecutado y log completo
4. Ficheros generados en `OUTPUTS/` (o ZIP de Streamlit)

---

*SenCTINEL · CTI Express · módulo OSINT Users Unify XXL*
