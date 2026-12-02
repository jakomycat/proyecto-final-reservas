# Proyecto Final — Agente de reservas para restaurante (Grupo04_Reservas)

Procesamiento de Lenguaje Natural · Universidad Nacional de Colombia, sede Manizales.

Un agente en **n8n** atiende reservas en lenguaje natural: consulta la disponibilidad real de mesas en
**Google Sheets** y propone una reserva. Solo con confirmación explícita, una rama sin LLM vuelve a verificar,
registra la reserva en Sheets, crea su evento en **Google Calendar** y envía la confirmación por **Gmail**.
La interfaz es un cliente delgado en **Streamlit** construido con Spec-Driven Development.

## Arquitectura

```mermaid
flowchart LR
    B[Navegador] -- "https :8501 (PORTS)" --> S
    B -- "https :5678 (PORTS)" --> N
    subgraph CS["Codespace · red de Docker Compose"]
        S["dev<br/>Streamlit app/app.py"] -- "POST http://n8n:5678/webhook/agente-reservas" --> N["n8n<br/>conversar: AI Agent T=0 (solo lee)<br/>confirmar: rama sin LLM (escribe)"]
    end
    N --> GS[(Google Sheets<br/>Mesas · Reservas)]
    N --> GC[Google Calendar<br/>Reservas Restaurante]
    N --> GM[Gmail<br/>confirmación]
    N --> OR[OpenRouter<br/>modelo de lenguaje]
```

Regla de oro: el **navegador** usa las URL `https` de la pestaña PORTS; el **código** dentro del Codespace usa
`http://n8n:5678`. Decisiones y riesgos en [`PLAN.md`](PLAN.md).

## Puesta en marcha

1. **Crear el Codespace:** *Code → Codespaces → Create codespace on main*. Al terminar se instalan las
   dependencias de `app/requirements.txt` y quedan arriba los contenedores `dev` y `n8n`.
2. **Abrir n8n** desde la pestaña *PORTS* (puerto 5678, URL `https`) y crear el usuario local.
3. **Credenciales en n8n** (cada n8n crea las suyas; nunca van al repo):
   OpenRouter, Google Sheets OAuth2 API, Google Calendar OAuth2 API y Gmail OAuth2.
   Pasos y errores típicos: [`skills/google-calendar-n8n/SKILL.md`](skills/google-calendar-n8n/SKILL.md).
4. **Importar** `n8n/workflow.json`, reasignar credenciales en cada nodo y *Publish* ([`n8n/README.md`](n8n/README.md)).
5. **Verificar:**
   ```bash
   bash scripts/verificar_entorno.sh
   python scripts/probar_contrato.py --memoria
   ```
   El ciclo completo (consulta → propuesta → intento sin confirmar → confirmación) está en
   [`n8n/README.md`](n8n/README.md#prueba-punta-a-punta).
6. **Interfaz:** `streamlit run app/app.py` y abrir el puerto 8501 desde *PORTS*.

Variables: ver [`app/.env.example`](app/.env.example). El ID del calendario se define como secreto de Codespaces
`RESERVAS_CALENDAR_ID` (*Settings → Secrets and variables → Codespaces*) y luego
`cd .devcontainer && docker compose up -d --force-recreate n8n`.

## Estructura

| Ruta | Contenido |
| --- | --- |
| `SPEC.md`, `PLAN.md`, `TASKS.md`, `AGENTS.md` | documentación SDD |
| `app/` | cliente Streamlit (`app.py`, `requirements.txt`, `.env.example`) |
| `n8n/workflow.json` | workflow del agente exportado de n8n |
| `n8n/pruebas/` | workflows de prueba de infraestructura (no son parte del agente) |
| `skills/` | fichas reutilizables con el conocimiento propio del proyecto |
| `scripts/` | verificación del entorno, del contrato y de secretos |
| `tests/` | pruebas automáticas del cliente: contrato v2, modo demo, PDF e interfaz (`python -m pytest -v`) |
| `evidencias/` | evidencia de cierre de cada tarea contra el sistema real (índice en `evidencias/README.md`) |
| `pytest.ini` | configuración de las pruebas (`python -m pytest -v` desde la raíz) |
| `.devcontainer/` | definición del Codespace (Docker Compose: `dev` + `n8n`) |
| `Presentacion.pdf` | presentación final (10 diapositivas); fuente: `scripts/generar_diapositivas.py` |

## Guion de la demostración (10 minutos)

Antes de empezar: Codespace abierto, n8n con `WF_01_Agente_Reservas` publicado (y el simulado desactivado),
`streamlit run app/app.py` corriendo, y en otras pestañas la hoja, el calendario "Reservas Restaurante" y el correo.

| Min | Paso del enunciado | Qué se hace | Qué se muestra |
| --- | --- | --- | --- |
| 0–2 | 1. Memoria y cambio de sesión | Escribir *"Hola, me llamo Ana y somos 2"* y luego *"¿Cómo me llamo?"*; pulsar **Nueva conversación** y repetir la pregunta | La misma sesión recuerda el nombre; la nueva no |
| 2–4 | 2. Consulta real | *"¿Hay mesa para 2 el próximo viernes a las 19:00?"* | Respuesta basada en la hoja; panel de evidencia con `Consultar_Mesas` y `Consultar_Reservas` |
| 4–6 | 3. Escritura sin confirmación | Dar nombre y correo; con la propuesta en pantalla, pulsar **Confirmar reserva** sin la casilla | Aviso "No se envió nada"; la hoja no cambia |
| 6–8 | 3. Escritura con confirmación | Marcar la casilla y confirmar | Fila nueva en `Reservas` con `calendar_event_id`, `Creado` y `Enviado` |
| 8–9 | 4. Integración diferenciadora | Abrir Calendar y el correo | Evento de 2 h en "Reservas Restaurante" y correo de confirmación |
| 9–10 | 5. Artefacto final | **Descargar comprobante (PDF)** | PDF con el código `RES-AAAAMMDD-n` generado en el cliente |

Si queda tiempo: repetir la confirmación para mostrar el rechazo por duplicado (CA-10), o pedir mesa para 8 (CA-9).

## Equipo

| Integrante | Rol | Entregables |
| --- | --- | --- |
| Jacobo Chalarca Vásquez ([@jakomycat](https://github.com/jakomycat)) | Infraestructura e integración | Codespace, repositorio, Google Cloud, Calendar y Gmail, integración y pruebas automáticas |
| Juan Eduardo Paez Galviz ([@Juanedu8](https://github.com/Juanedu8)) | Workflow y agente en n8n | Google Sheets, `workflow.json`, agente, herramientas, memoria y rama de confirmación |
| David Henao Rojas ([@dahenaor-source](https://github.com/dahenaor-source)) | Interfaz, SDD y documentación | `app.py`, comprobante PDF, SPEC, matriz de pruebas, presentación |

## Enlaces

- Repositorio: <https://github.com/jakomycat/proyecto-final-reservas>
- Demostración: en vivo durante la sustentación, con el guion de arriba.
- Presentación: [`Presentacion.pdf`](Presentacion.pdf), generada con [`scripts/generar_diapositivas.py`](scripts/generar_diapositivas.py).
