# Guía para completar el examen final

Revisión hecha el 7 de diciembre de 2026 sobre la rama `feat/examen-final`.

## Qué hay y qué falta

| Punto | Estado hoy | Falta |
| --- | --- | --- |
| Pruebas unitarias e integración | 28 pruebas, todas pasan | Correrlas en el pipeline |
| E2E (Playwright) | 14 pruebas: 11 pasan, 3 fallan según la hora | Corregirlas y correrlas en el pipeline |
| Linter y sintaxis | Prettier pasa; Ruff instalado pero sin configurar | `ruff.toml`, corregir 1 hallazgo, formato, `astro check` |
| Secretos y API keys | URL de un webhook de Discord (ya borrado) escrita en el compose | Quitarla y agregar gitleaks |
| Vulnerabilidades (ZAP) | Se corrió a mano, reportes en `zap/` | Política `FAIL/WARN` y correrlo en el pipeline |
| Lanzar el flujo en cada PR | No existe `.github/workflows/` | `ci.yaml` |
| Monitoreo | n8n solo avisa citas, todavía por Discord | Pasar a Telegram; flujos monitor y de errores |
| Reportes | Solo los de ZAP y Burp, manuales | `resumen.json`, artifacts, reporte diario |
| Proteger `main` | Sin protección | Ruleset (lo hace quien administra el repo) |

Interpreté "lanzar ppr" como "lanzar el pipeline con cada Pull Request (y desde el chat)".
Confírmenlo con la rúbrica.

El orden importa: sigan los pasos de arriba hacia abajo.

---

## Paso 1. Cambiar los avisos de Discord a Telegram

El webhook de Discord ya no existe (responde `404 Unknown Webhook`), así que hoy
no llega ningún aviso. Se reemplaza por su bot de Telegram.

El token del bot va **solo** en `.env` (ya está en `.gitignore`). No lo escriban
en el compose, en el código, en un flujo exportado ni en un chat.

1. En `.env`:

   ```
   TELEGRAM_BOT_TOKEN=tu_token
   TELEGRAM_CHAT_ID=tu_numero_de_chat
   ```

2. En `docker-compose.yml`, reemplacen la línea `DISCORD_WEBHOOK_URL` y su
   comentario por:

   ```yaml
         TELEGRAM_BOT_TOKEN: ${TELEGRAM_BOT_TOKEN:-}
   ```

3. En `n8n/arranque.sh`, reemplacen las dos líneas del `printf` por las
   siguientes y cambien "Discord" por "Telegram" en el comentario inicial:

   ```sh
   printf '[{"id":"TelegramClinica1","name":"Telegram Clínica","type":"telegramApi","data":{"accessToken":"%s"}}]' \
     "$TELEGRAM_BOT_TOKEN" > "$credenciales"
   ```

4. En `.env.example`, cambien `# DISCORD_WEBHOOK_URL=` por
   `# TELEGRAM_BOT_TOKEN=` y ajusten el comentario.
5. Ejecuten `docker compose up -d`, abran `http://localhost:5678` y en
   "Clínica: eventos de citas" sustituyan el nodo "Avisar a recepción" por un
   nodo **Telegram → Send Message**, conectado desde "Cita nueva" y "Cita
   cancelada":
   - **Credential:** `Telegram Clínica`.
   - **Chat ID:** su número de chat.
   - **Additional Fields:** *Parse Mode* = HTML y desactiven *Append n8n
     Attribution*.
   - **Text** (en modo *Expression*):

     ```
     {{ $json.titulo }}
     Paciente: {{ $json.paciente.replaceAll('&', '&amp;') }}
     Contacto: {{ $json.contacto.replaceAll('&', '&amp;') }}
     Médico: {{ $json.medico.replaceAll('&', '&amp;') }} · {{ $json.especialidad.replaceAll('&', '&amp;') }}
     Fecha y hora: {{ $json.fecha }}
     ```

6. Publiquen el flujo y expórtenlo. Si no lo exportan, se pierde al reiniciar:

   ```bash
   docker compose run --rm --entrypoint n8n n8n export:workflow --id=ClinicaEventos01 --pretty --output=/n8n/workflows/clinica-eventos.json
   ```

   Antes del commit, cambien en el archivo exportado el valor de `chatId` por
   `TU_CHAT_ID`. `n8n/arranque.sh` lo sustituye al arrancar y el compose le pasa
   la variable `TELEGRAM_CHAT_ID`.

7. Creen una cita en `http://localhost:4321`: el aviso debe llegar al bot. Si no
   llega, revisen la pestaña **Executions** de n8n.
8. Actualicen `README.md`, `REQUERIMIENTOS.md` y
   `docs/adr/004-notificaciones-n8n.md`, que mencionan Discord.

La cuenta demo de n8n (`ClinicaDemo2026`) es pública. n8n solo escucha en
`127.0.0.1`, así que el riesgo es bajo; díganlo si lo preguntan.

## Paso 2. gitleaks

Creen `.gitleaks.toml` en la raíz:

```toml
title = "Clinica"

[extend]
useDefault = true

[[rules]]
id = "discord-webhook-url"
description = "URL de webhook de Discord"
regex = '''https://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\d{17,20}/[A-Za-z0-9_-]{60,}'''
keywords = ["/api/webhooks/"]
```

El historial conserva la URL de Discord y el pipeline fallaría siempre. Como ese
webhook ya está borrado, creen `.gitleaksignore` con esta línea:

```
dfec121b6530c238cf2ad81f5055a4335d4813ca:docker-compose.yml:discord-webhook-url:71
```

Probar:

```bash
docker run --rm -v "$PWD":/repo ghcr.io/gitleaks/gitleaks:latest git /repo -c /repo/.gitleaks.toml -i /repo --redact -v
```

Debe decir `no leaks found`. Las reglas por defecto de gitleaks ya incluyen los
tokens de bots de Telegram.

## Paso 3. Linter

Creen `ruff.toml` en la raíz:

```toml
target-version = "py314"
extend-exclude = ["*.md"]

[lint]
select = ["E", "F", "B", "S", "C90", "UP", "I"]
# E501: el largo de línea lo controla `ruff format`
# UP042: pasar a StrEnum cambia el comportamiento de str(); se deja como está
ignore = ["E501", "UP042"]

[lint.mccabe]
max-complexity = 8

[lint.per-file-ignores]
"backend/tests/**" = ["S101", "S106"]
"e2e/**" = ["S101", "S603", "S607", "S608"]
# create_server solo registra herramientas MCP, una tras otra
"backend/src/clinica_app/adapters/mcp/server.py" = ["C901"]
# La URL del webhook viene de la configuración, no del usuario
"backend/src/clinica_app/adapters/notifications/webhook_notification_sender.py" = ["S310"]

[lint.flake8-bugbear]
extend-immutable-calls = ["fastapi.Query", "fastapi.Depends", "fastapi.Body"]
```

Queda un hallazgo (S608) en
`backend/src/clinica_app/adapters/persistence/sqlite/cita_repository.py:116`.
Es un falso positivo: `columna` la fija el código y el valor va parametrizado.
Márquenlo en esa línea:

```python
                f"SELECT * FROM citas WHERE {columna}=? ORDER BY fecha_hora, id",  # noqa: S608
```

Apliquen correcciones automáticas y formato:

```bash
docker run --rm -v "$PWD":/r -w /r python:3.14-slim sh -c \
  "pip install -q ruff==0.16.8 && ruff check --fix . && ruff format backend e2e && ruff check ."
```

Para el frontend:

```bash
cd frontend
npm install -D @astrojs/check typescript@5
npx astro check        # hoy: 0 errores
npm run format:check
```

## Paso 4. Corregir las E2E

Las 3 pruebas de citas fallan después de las 16:30: el calendario abre en el
día actual y ya no quedan horarios libres. En el pipeline fallarían al azar.

En `e2e/pages/calendario_page.py`, dentro de `abrir`, antes del clic en "Día":

```python
        # La semana siguiente siempre tiene huecos libres, sin importar la hora actual.
        self.page.get_by_role("button", name="Periodo siguiente").click()
```

Con ese cambio pasan las 14. Para correrlas:

```bash
docker compose up -d --build backend frontend
python3 -m venv .venv && source .venv/bin/activate
pip install -r e2e/requirements-e2e.txt
playwright install chromium
pytest -c e2e/pytest.ini e2e
```

Levanten solo `backend frontend`, con n8n detenido (`docker compose stop n8n`):
así las citas de prueba no mandan avisos a Telegram.

## Paso 5. Política de ZAP

Creen `zap/rules.tsv`. Las columnas van separadas por **tabuladores**:

```
40018	FAIL	(Inyección SQL)
40012	FAIL	(XSS reflejado)
40014	FAIL	(XSS persistente)
90019	FAIL	(Inyección de código en el servidor)
90020	FAIL	(Inyección de comandos)
6	FAIL	(Path traversal)
7	FAIL	(Inclusión remota de archivos)
10049	IGNORE	(Intencional: la API responde Cache-Control: no-store)
```

Con el código actual, esta política **falla**: ZAP reporta la alerta 40014 (XSS
persistente en JSON) en `/medicos` y `/pacientes`. Sus reportes de
`zap/reportes/despues/` no la muestran, pero la prueba de hoy sí la encontró.
La corrección es que la API no acepte `<` ni `>`.

Nuevo archivo `backend/src/clinica_app/adapters/http/schemas/texto.py`:

```python
from typing import Annotated

from pydantic import Field

# Sin < ni >: la API no guarda HTML (alerta ZAP 40014).
TextoSinHtml = Annotated[str, Field(pattern=r"^[^<>]*$")]
```

En `schemas/medico.py` (agreguen el import
`from clinica_app.adapters.http.schemas.texto import TextoSinHtml`):

```python
class MedicoInput(BaseModel):
    nombre: TextoSinHtml
    especialidad: TextoSinHtml


class MedicoOutput(MedicoInput):
    # La salida no valida: los datos guardados antes se deben poder leer.
    nombre: str
    especialidad: str
    id: UUID
```

En `schemas/paciente.py`, con el mismo import:

```python
class PacienteInput(BaseModel):
    nombre: TextoSinHtml
    fecha_nacimiento: date
    contacto: TextoSinHtml


class PacienteOutput(PacienteInput):
    # La salida no valida: los datos guardados antes se deben poder leer.
    nombre: str
    contacto: str
    id: UUID
```

Con ese cambio ZAP termina con `FAIL-NEW: 0` y las 28 pruebas siguen pasando.
Agreguen una prueba en `backend/tests/test_http_api.py` que envíe
`<script>` como nombre y espere 422. La validación es solo de la API HTTP; las
herramientas MCP no pasan por estos esquemas.

## Paso 6. Pipeline en GitHub Actions

Necesita dos scripts de la guía de clase (`guia_cicd_conversor`, paso 11).
Cópienlos a `scripts/ci_salidas.py` y `scripts/resumen.py` sin cambios. Después
agreguen a `ruff.toml`, dentro de `[lint.per-file-ignores]`:

```toml
"scripts/*.py" = ["S"]
```

Creen `.github/workflows/ci.yaml`:

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  workflow_dispatch:
    inputs:
      motivo:
        description: "Quién lanzó la ejecución"
        default: "manual"
        type: string

permissions:
  contents: read

jobs:
  calidad:
    name: Calidad y pruebas
    runs-on: ubuntu-latest
    outputs:
      ruff_hallazgos: ${{ steps.salidas.outputs.ruff_hallazgos }}
      pruebas_fallidas: ${{ steps.salidas.outputs.pruebas_fallidas }}
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.14"
      - uses: actions/setup-node@v5
        with:
          node-version: "24"
      - run: pip install uv ruff==0.16.8
      - name: Ruff (lint)
        run: ruff check . --output-format=github
      - name: Ruff (formato)
        if: ${{ !cancelled() }}
        run: ruff format --check backend e2e
      - name: Frontend (formato, tipos y build)
        if: ${{ !cancelled() }}
        working-directory: frontend
        run: |
          npm ci
          npm run format:check
          npx astro check
          npm run build
      - name: Pruebas unitarias y de integración
        if: ${{ !cancelled() }}
        working-directory: backend
        run: |
          uv run --frozen --group mcp --with pytest python -m pytest tests -v --junitxml=../reports/pytest.xml
      - name: Datos para el resumen
        id: salidas
        if: ${{ !cancelled() }}
        run: |
          echo "ruff_hallazgos=$(ruff check . --output-format=json --exit-zero | python scripts/ci_salidas.py contar)" >> "$GITHUB_OUTPUT"
          echo "pruebas_fallidas=$(python scripts/ci_salidas.py fallidas reports/pytest.xml)" >> "$GITHUB_OUTPUT"
      - uses: actions/upload-artifact@v6
        if: ${{ !cancelled() }}
        with:
          name: reporte-pytest
          path: reports/pytest.xml

  e2e:
    name: Pruebas end-to-end
    runs-on: ubuntu-latest
    outputs:
      pruebas_fallidas: ${{ steps.salidas.outputs.pruebas_fallidas }}
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.14"
      - run: |
          pip install -r e2e/requirements-e2e.txt
          python -m playwright install --with-deps chromium
      - name: Levantar la app (sin n8n)
        run: |
          docker compose up --build -d backend frontend
          timeout 120 sh -c 'until curl -sf http://localhost:4321/api/pacientes; do sleep 2; done'
      - name: Playwright
        run: python -m pytest -c e2e/pytest.ini e2e --output=test-results --junitxml=reports/e2e.xml
      - name: Datos para el resumen
        id: salidas
        if: ${{ !cancelled() }}
        run: echo "pruebas_fallidas=$(python scripts/ci_salidas.py fallidas reports/e2e.xml)" >> "$GITHUB_OUTPUT"
      - if: failure()
        run: docker compose logs
      - uses: actions/upload-artifact@v6
        if: failure()
        with:
          name: playwright-evidencia
          path: test-results/

  zap:
    name: Seguridad dinámica (ZAP)
    runs-on: ubuntu-latest
    outputs:
      alertas: ${{ steps.salidas.outputs.alertas }}
    steps:
      - uses: actions/checkout@v5
      - name: Preparar carpeta de reportes
        run: |
          mkdir -p zap/reportes/ci
          cp zap/rules.tsv zap/reportes/ci/
          chmod -R a+rwx zap/reportes/ci
      - name: Escaneo activo de la API
        run: >
          FASE=ci docker compose -f zap/compose.yml --profile scan run --rm zap-activo
          zap-api-scan.py -t http://backend:8000/openapi.json -f openapi
          -c rules.tsv -I -r activo.html -J activo.json
      - name: Datos para el resumen
        id: salidas
        if: ${{ !cancelled() }}
        run: echo "alertas=$(python3 scripts/ci_salidas.py zap zap/reportes/ci/activo.json zap/rules.tsv)" >> "$GITHUB_OUTPUT"
      - uses: actions/upload-artifact@v6
        if: always()
        with:
          name: zap-reportes
          path: zap/reportes/ci/

  secretos:
    name: Escaneo de secretos
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with:
          fetch-depth: 0
      - uses: gitleaks/gitleaks-action@v2
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          GITLEAKS_ENABLE_COMMENTS: false

  veredicto:
    name: Veredicto
    needs: [calidad, e2e, zap, secretos]
    if: ${{ !cancelled() }}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - name: Generar resumen.json
        env:
          NEEDS: ${{ toJSON(needs) }}
          RAMA: ${{ github.head_ref || github.ref_name }}
          SHA: ${{ github.event.pull_request.head.sha || github.sha }}
          PR: ${{ github.event.pull_request.number }}
          MOTIVO: ${{ inputs.motivo }}
        run: python3 scripts/resumen.py generar > resumen.json
      - uses: actions/upload-artifact@v6
        with:
          name: resumen
          path: resumen.json
          retention-days: 30
      - name: Decidir
        run: |
          cat resumen.json >> "$GITHUB_STEP_SUMMARY"
          python3 scripts/resumen.py verificar resumen.json
```

Este archivo todavía no se ha ejecutado en GitHub. Hagan `push`, abran el PR y
corrijan lo que salga en la pestaña Actions.

```bash
git add .github ruff.toml .gitleaks.toml .gitleaksignore zap/rules.tsv scripts e2e backend frontend n8n docs docker-compose.yml .env.example README.md REQUERIMIENTOS.md
git commit -m "ci: pipeline con linter, secretos, pruebas, E2E y ZAP"
git push -u origin feat/examen-final
gh pr create --base main
```

## Paso 7. Proteger `main`

Después de que `Veredicto` haya corrido una vez. Requiere ser administrador:
lo hace `eduardoPeniche` (con permiso de escritura no aparece la opción).

Settings → Rules → Rulesets → New branch ruleset → Active → Include default
branch → *Require a pull request before merging* y *Require status checks to
pass* → agregar `Veredicto`.

## Paso 8. Monitoreo y reportes con n8n

Usen los JSON de `practica_n8n`. Ya vienen con Telegram; solo cambia esto:

| En la práctica | En su proyecto |
| --- | --- |
| `TU_USUARIO/TU_REPO` | `eduardoPeniche/tsw-clinica-app` |
| `TU_CHAT_ID` | Su número de chat |
| Credencial de Telegram | `Telegram Clínica` (la crea `arranque.sh`) |
| `n8n/docker-compose.yaml` | No hace falta: ya está en `docker-compose.yml` |

1. En GitHub creen un token *fine-grained* para este repo: Actions *Read*,
   Contents *Read*, Pull requests *Read and write*. Si no pueden seleccionar el
   repo porque no es suyo, pidan a quien lo administra que genere el token.
2. En n8n (`http://localhost:5678`): credenciales GitHub API y Google Gemini,
   y la tabla `ejecuciones_procesadas` con la columna `run_id` (String).
3. Importen, en este orden:

   | Flujo | Cubre | ¿Obligatorio? |
   | --- | --- | --- |
   | 4b Vigilancia de errores | Monitoreo | Sí |
   | 1 Monitor del pipeline | Monitoreo y reporte por PR | Sí |
   | 4a Reporte diario | Reportes | Sí |
   | 2a y 2 Lanzar pipeline | Lanzar desde el chat | Sí, si "lanzar" lo incluye |
   | 3 Agente de consulta | Extra | Opcional |

4. En cada nodo con ⚠️ elijan la credencial que corresponde. En los flujos 1, 2a
   y 4a asignen el 4b como *Error Workflow* y publíquenlos.
5. Para el flujo 2, cambien el permiso Actions a *Read and write*.
6. Expórtenlos a `n8n/workflows/` **sin credenciales** y súbanlos por PR.
   `arranque.sh` solo importa `clinica-eventos.json`; los demás se importan a
   mano y se conservan en el volumen `n8n_data`.

**Opcional, monitoreo de la aplicación.** Si la rúbrica pide vigilar que la app
esté viva, hagan un flujo: Schedule (1 min) → HTTP Request a
`http://backend:8000/openapi.json` con *On Error: Continue* → IF hay error →
Telegram.

## Paso 9. Evidencia para la entrega

1. Un PR en verde con los cinco jobs.
2. Un PR a propósito en rojo, sin mergear, con: un `import os` sin usar (Ruff),
   una clave falsa con formato de webhook de Discord (gitleaks) y una prueba que
   falle.
3. Capturas: botón de merge bloqueado, artifacts (`resumen`, `zap-reportes`),
   comentario de la IA en el PR, mensajes en Telegram y reporte diario.

## Extra, si sobra tiempo

`npm audit` en `frontend/` reporta 20 vulnerabilidades de dependencias (1
crítica, 9 altas). No está en los puntos que pidieron, pero pueden preguntarlo:
prueben `npm audit fix` y vuelvan a correr las E2E.
