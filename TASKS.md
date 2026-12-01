# TASKS — Grupo04_Reservas

Formato de cada tarea: **qué se hace**, **evidencia de cierre** y **commit o PR**.
La evidencia es verificable dentro del repo: un comando que cualquiera puede repetir, una prueba de `tests/`,
un nodo de `n8n/workflow.json` o un archivo. Una tarea = un cambio. Se marca `[x]` cuando su evidencia se cumple.

Etapas: 1 Preparación · 2 Desarrollo inicial · 3 Desarrollo central · 4 Integración · 5 Verificación · 6 Entrega.

## Integrante 1 — Infraestructura e integración

- [x] **I1-T1 Estructura del repo** (etapa 1). Carpetas del enunciado, `.devcontainer/`, `.gitignore`, esqueletos SDD,
      colaboradores. Evidencia: `tree -a -L 2 -I .git` coincide con la sección 4 del enunciado. PR #1.
- [x] **I1-T2 Codespace con 2 contenedores** (etapa 1). `dev` (Python 3.11) + `n8n` (2.47.3) en una red de Compose.
      Evidencia: `docker compose -f .devcontainer/docker-compose.yml ps` muestra ambos en *running*. PR #1.
- [x] **I1-T3 Red interna** (etapa 2). Streamlit llama a n8n por `http://n8n:5678`; webhook de prueba `n8n/pruebas/ping.json`.
      Evidencia: `bash scripts/verificar_entorno.sh` (comprobaciones 3 y 4 en PASA). PR #1.
- [x] **I1-T4 Cero secretos** (etapa 2). `app/.env.example`, `.gitignore`, `scripts/revisar_secretos.sh` y job `secretos`
      en GitHub Actions. Evidencia: `bash scripts/revisar_secretos.sh` → OK; check verde en cada PR. PR #1.
- [x] **I1-T5 Google Cloud y calendario** (etapa 3). APIs Sheets, Drive, Calendar y Gmail; OAuth (Externo + usuarios de prueba);
      calendario "Reservas Restaurante" con su ID en el secreto de Codespaces `RESERVAS_CALENDAR_ID`.
      Evidencia: `docker compose -f .devcontainer/docker-compose.yml exec n8n printenv RESERVAS_CALENDAR_ID` devuelve el ID;
      credenciales en estado *Account connected* en n8n.
- [x] **I1-T6 Credenciales y hoja en n8n** (etapa 3). Credenciales de OpenRouter, Sheets, Calendar y Gmail en el n8n de producción;
      hoja `Reservas_Restaurante_Plantilla_Automatizacion` con `fecha` y `hora` en texto.
      Evidencia: los 9 nodos con credencial de `n8n/workflow.json` sin errores al abrir el workflow publicado.
- [x] **I1-T7 Integración** (etapa 4). Correcciones al workflow (contrato v2, `Actualizar_Reserva` con `calendar_event_id`,
      calendario por variable, modelo `:free`, evidencia saneada, Calendar/Gmail no bloquean) e integración de `app/` al
      contrato v2 (`cliente.py`, confirmación de la `propuesta`, rechazos como error, PDF desde `reserva`), con 46 pruebas
      automáticas y el job `pruebas` en GitHub Actions; arreglo del 502 del puerto 8501.
      Evidencia: `python -m pytest -v` → 46 passed; checks verdes del PR #4. PR #3 y PR #4.
- [x] **I1-T8 Prueba punta a punta** (etapa 5). Desde la interfaz contra el n8n de producción: consulta con grounding, propuesta,
      confirmación con fila en Sheets (`calendar_event_id`, `Creado`, `Enviado`), evento en Calendar, correo y comprobante PDF.
      Evidencia: ejecuciones en verde en la pestaña *Executions* de n8n; ciclo repetible con los 4 comandos de
      `n8n/README.md#prueba-punta-a-punta`. Ajustes resultantes en este cierre: regla 12 del prompt y campos extra ignorados.
- [ ] **I1-T9 Entrega** (etapa 6). `workflow.json` final sin pinned data, README con equipo y enlaces, presentación en el repo,
      etiqueta `v1.0`. Evidencia: `git tag` muestra `v1.0`; `bash scripts/verificar_entorno.sh` todo en PASA.

## Integrante 2 — Workflow y agente en n8n

- [x] **I2-T1 Fuente de verdad en Google Sheets** (etapa 2). Pestañas `Mesas` (`numero_mesa`, `capacidad`, `estado_mesa`) y
      `Reservas` (12 columnas, de `codigo` a `session_id`). Evidencia: `SPEC.md` §4.3 y las columnas del nodo
      `Registrar_Reserva`. Commit db8b58e (PR #2).
- [x] **I2-T2 Webhook, agente y memoria** (etapa 3). `Webhook` POST `agente-reservas` → `Validar_Confirmacion`; `AI Agent` con
      `OpenRouter Chat Model` a temperatura 0 y `Simple Memory` de 15 mensajes con clave `sessionId`.
      Evidencia: nodos `Webhook`, `AI Agent`, `OpenRouter Chat Model` y `Simple Memory`; `python scripts/probar_contrato.py --memoria`.
      Commit db8b58e.
- [x] **I2-T3 Herramientas de lectura con grounding** (etapa 3). `Consultar_Mesas` y `Consultar_Reservas` (filtro por `fecha`
      generado con `$fromAI`) con descripción restrictiva: cuándo usarlas, parámetros y prohibiciones.
      Evidencia: `toolDescription` de ambos nodos; `evidencia` en la respuesta del paso 1 del contrato. Commit db8b58e.
- [x] **I2-T4 Rama de confirmación determinista** (etapa 3). `Validar_Datos_Reserva` (formato, correo, mesa 1–5, fecha futura),
      `Verificar_Mesa` + `Verificar_Reservas` (relectura de Sheets) y `Comprobar_Disponibilidad` (capacidad, estado,
      horario 14:00–21:00 de inicio, choque de 2 h, código `RES-AAAAMMDD-n`).
      Evidencia: esos nodos; pruebas `tests/test_demo_backend.py::test_confirmar_revalida_igual_que_n8n` reproducen sus mensajes
      de rechazo. Commit db8b58e.
- [x] **I2-T5 Escritura controlada** (etapa 4). `Registrar_Reserva` (Sheets), `Crear_Evento` (Calendar), `Enviar_Correo` (Gmail)
      y respuesta final, solo con `confirmado = true`. Evidencia: rama `Mesa_Disponible → … → Respuesta_Final` del workflow;
      paso 3 de `n8n/README.md#prueba-punta-a-punta`. Commit db8b58e; ampliada en PR #3 (`Actualizar_Reserva`).

## Integrante 3 — Interfaz, SDD y documentación

- [x] **I3-T1 SPEC** (etapa 1). `SPEC.md`: objetivo, alcance, horario, historias de usuario (HU-1…HU-7) y criterios de
      aceptación medibles (CA-1…CA-10). Evidencia: `SPEC.md` sin secciones por completar. Commit 647e8fa (PR #4).
- [x] **I3-T2 Streamlit** (etapa 2). `app/app.py` (cliente delgado) con chat e historial, panel de evidencia del grounding,
      formulario de confirmación explícita y estados vacío/cargando/error en español; modo demo sin n8n.
      Evidencia: `python -m pytest tests/test_app_ui.py -v`. Commit eafa24e; adaptado al contrato v2 en el PR #4.
- [x] **I3-T3 Comprobante PDF** (etapa 2). Generación del comprobante en el cliente con `fpdf2`.
      Evidencia: `python -m pytest tests/test_comprobante.py -v`; ejemplo en `evidencias/I3-T3_comprobante.pdf`. Commit bd4ed01.
- [x] **I3-T4 Chat y confirmación contra n8n** (etapa 4). La UI usa el contrato v2: muestra la `propuesta` sin permitir
      editarla, envía `confirmado = true` con la propuesta solo con la casilla marcada y trata los rechazos como error.
      Evidencia: `python -m pytest tests/test_cliente.py tests/test_app_ui.py -v`; prueba punta a punta de I1-T8. PR #4.
- [x] **I3-T5 Comprobante desde la reserva real** (etapa 4). El PDF toma código, mesa, horario y estados del objeto `reserva`
      que devuelve n8n. Evidencia: `tests/test_app_ui.py::test_flujo_completo_de_reserva`. PR #4.
- [x] **I3-T6 Matriz de pruebas** (etapa 5). Cada criterio CA-1…CA-10 relacionado con su prueba automática y su verificación
      contra el sistema real. Evidencia: `SPEC.md` §6.
- [x] **I3-T7 Documentación** (etapa 6). `PLAN.md` (decisiones D8–D12, riesgos), `TASKS.md`, `AGENTS.md`, skills.
      Evidencia: ningún documento contiene secciones por completar.
- [ ] **I3-T8 Presentación** (etapa 6). `Presentacion.pdf` (máximo 10 diapositivas) y su archivo fuente en la raíz del repo,
      con el guion de sustentación. Evidencia: ambos archivos en el repo.
