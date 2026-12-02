# TASKS — Grupo04_Reservas

Formato de cada tarea: **qué se hace**, **evidencia de cierre** y **commit o PR**.
Las evidencias están en [`evidencias/`](evidencias/README.md) y se regeneran contra el sistema real con
`bash scripts/generar_evidencias.sh "Nombre" correo@ejemplo.com`. Una tarea = un cambio.

Etapas: 1 Preparación · 2 Desarrollo inicial · 3 Desarrollo central · 4 Integración · 5 Verificación · 6 Entrega.

## Integrante 1 — Infraestructura e integración (Jacobo Chalarca Vásquez)

- [x] **I1-T1 Estructura del repo** (etapa 1). Carpetas del enunciado, `.devcontainer/`, `.gitignore`, esqueletos SDD,
      colaboradores. Evidencia: [`I1-T1_estructura.txt`](evidencias/I1-T1_estructura.txt). PR #1.
- [x] **I1-T2 Codespace con 2 contenedores** (etapa 1). `dev` (Python 3.11) + `n8n` (2.47.3) en una red de Compose.
      Evidencia: [`I1-T2_compose_ps.txt`](evidencias/I1-T2_compose_ps.txt). PR #1.
- [x] **I1-T3 Red interna** (etapa 2). Streamlit llama a n8n por `http://n8n:5678`; webhook de prueba `n8n/pruebas/ping.json`.
      Evidencia: [`I1-T3_verificar_entorno.txt`](evidencias/I1-T3_verificar_entorno.txt). PR #1.
- [x] **I1-T4 Cero secretos** (etapa 2). `app/.env.example`, `.gitignore`, `scripts/revisar_secretos.sh` y job `secretos`
      en GitHub Actions. Evidencia: [`I1-T4_revisar_secretos.txt`](evidencias/I1-T4_revisar_secretos.txt); check verde en cada PR. PR #1.
- [x] **I1-T5 Google Cloud y calendario** (etapa 3). APIs Sheets, Drive, Calendar y Gmail; OAuth (Externo + usuarios de prueba);
      calendario "Reservas Restaurante" con su ID en el secreto de Codespaces `RESERVAS_CALENDAR_ID`.
      Evidencia: [`I1-T5_calendar_id.txt`](evidencias/I1-T5_calendar_id.txt) y el evento real de
      [`I1-T8_6_evento_calendar.png`](evidencias/I1-T8_6_evento_calendar.png).
- [x] **I1-T6 Credenciales y hoja en n8n** (etapa 3). Credenciales de OpenRouter, Sheets, Calendar y Gmail en el n8n de producción;
      hoja `Reservas_Restaurante_Plantilla_Automatizacion` con `fecha` y `hora` en texto.
      Evidencia: lectura, escritura, evento y correo reales en [`I1-T8_resumen.md`](evidencias/I1-T8_resumen.md).
- [x] **I1-T7 Integración** (etapa 4). Correcciones al workflow (contrato v2, `Actualizar_Reserva` con `calendar_event_id`,
      calendario por variable, modelo `:free`, evidencia saneada, Calendar/Gmail no bloquean) e integración de `app/` al
      contrato v2 (`cliente.py`, confirmación de la `propuesta`, rechazos como error, PDF desde `reserva`), con pruebas
      automáticas y el job `pruebas` en GitHub Actions; arreglo del 502 del puerto 8501.
      Evidencia: [`I1-T7_pytest.txt`](evidencias/I1-T7_pytest.txt); checks verdes de los PR #4 y #5. PR #3, #4 y #5.
- [x] **I1-T8 Prueba punta a punta** (etapa 5). Contra el n8n de producción (`/webhook/agente-reservas`): memoria y cambio de
      sesión, consulta con grounding, intento sin confirmación, confirmación con fila en Sheets, evento en Calendar,
      correo, antiduplicado y comprobante PDF.
      Evidencia: [`I1-T8_resumen.md`](evidencias/I1-T8_resumen.md) (tabla PASA/FALLA) con sus archivos
      `I1-T8_1` a `I1-T8_8` en [`evidencias/`](evidencias/README.md).
- [x] **I1-T9 Entrega** (etapa 6). `workflow.json` exportado del n8n de producción sin pinned data, README con equipo,
      guion de la demo y enlaces, presentación en la raíz, evidencias y etiqueta `v1.0`.
      Evidencia: `git tag` muestra `v1.0`.

## Integrante 2 — Workflow y agente en n8n (Juan Eduardo Paez Galviz)

- [x] **I2-T1 Fuente de verdad en Google Sheets** (etapa 2). Pestañas `Mesas` (`numero_mesa`, `capacidad`, `estado_mesa`) y
      `Reservas` (12 columnas, de `codigo` a `session_id`). Evidencia: `SPEC.md` §4.3, columnas del nodo `Registrar_Reserva`
      y la fila real de [`I1-T8_5_registro_sheets.png`](evidencias/I1-T8_5_registro_sheets.png). Commit db8b58e (PR #2).
- [x] **I2-T2 Webhook, agente y memoria** (etapa 3). `Webhook` POST `agente-reservas` → `Validar_Confirmacion`; `AI Agent` con
      `OpenRouter Chat Model` a temperatura 0 y `Simple Memory` de 15 mensajes con clave `sessionId`.
      Evidencia: [`I1-T8_1_memoria_y_cambio_de_sesion.json`](evidencias/I1-T8_1_memoria_y_cambio_de_sesion.json). Commit db8b58e.
- [x] **I2-T3 Herramientas de lectura con grounding** (etapa 3). `Consultar_Mesas` y `Consultar_Reservas` (filtro por `fecha`
      generado con `$fromAI`) con descripción restrictiva: cuándo usarlas, parámetros y prohibiciones.
      Evidencia: [`I1-T8_2_consulta_disponibilidad.json`](evidencias/I1-T8_2_consulta_disponibilidad.json) (campo `evidencia`).
      Commit db8b58e.
- [x] **I2-T4 Rama de confirmación determinista** (etapa 3). `Validar_Datos_Reserva` (formato, correo, mesa 1–5, fecha futura),
      `Verificar_Mesa` + `Verificar_Reservas` (relectura de Sheets) y `Comprobar_Disponibilidad` (capacidad, estado,
      horario 14:00–21:00 de inicio, choque de 2 h, código `RES-AAAAMMDD-n`).
      Evidencia: [`I1-T8_3_intento_sin_confirmacion.json`](evidencias/I1-T8_3_intento_sin_confirmacion.json) y
      [`I1-T8_4b_confirmacion_repetida.json`](evidencias/I1-T8_4b_confirmacion_repetida.json). Commit db8b58e.
- [x] **I2-T5 Escritura controlada** (etapa 4). `Registrar_Reserva` (Sheets), `Crear_Evento` (Calendar), `Enviar_Correo` (Gmail)
      y respuesta final, solo con `confirmado = true`.
      Evidencia: [`I1-T8_4_confirmacion.json`](evidencias/I1-T8_4_confirmacion.json),
      [`I1-T8_5_registro_sheets.png`](evidencias/I1-T8_5_registro_sheets.png),
      [`I1-T8_6_evento_calendar.png`](evidencias/I1-T8_6_evento_calendar.png) y
      [`I1-T8_7_correo_confirmacion.png`](evidencias/I1-T8_7_correo_confirmacion.png).
      Commit db8b58e; ampliada en PR #3 (`Actualizar_Reserva`).

## Integrante 3 — Interfaz, SDD y documentación (David Henao Rojas)

- [x] **I3-T1 SPEC** (etapa 1). `SPEC.md`: objetivo, alcance, horario, historias de usuario (HU-1…HU-7) y criterios de
      aceptación medibles (CA-1…CA-10). Evidencia: [`SPEC.md`](SPEC.md). Commit 647e8fa (PR #4).
- [x] **I3-T2 Streamlit** (etapa 2). `app/app.py` (cliente delgado) con chat e historial, panel de evidencia del grounding,
      formulario de confirmación explícita y estados vacío/cargando/error en español; modo demo sin n8n.
      Evidencia: pruebas `tests/test_app_ui.py` en [`I1-T7_pytest.txt`](evidencias/I1-T7_pytest.txt). Commit eafa24e;
      adaptado al contrato v2 en el PR #4.
- [x] **I3-T3 Comprobante PDF** (etapa 2). Generación del comprobante en el cliente con `fpdf2`.
      Evidencia: [`I3-T3_comprobante.pdf`](evidencias/I3-T3_comprobante.pdf). Commit bd4ed01.
- [x] **I3-T4 Chat y confirmación contra n8n** (etapa 4). La UI usa el contrato v2: muestra la `propuesta` sin permitir
      editarla, envía `confirmado = true` con la propuesta solo con la casilla marcada y trata los rechazos como error.
      Evidencia: [`I1-T8_3_intento_sin_confirmacion.json`](evidencias/I1-T8_3_intento_sin_confirmacion.json) y pruebas
      `tests/test_cliente.py`, `tests/test_app_ui.py`. PR #4.
- [x] **I3-T5 Comprobante desde la reserva real** (etapa 4). El PDF toma código, mesa, horario y estados del objeto `reserva`
      que devuelve n8n. Evidencia: [`I1-T8_8_comprobante.pdf`](evidencias/I1-T8_8_comprobante.pdf). PR #4.
- [x] **I3-T6 Matriz de pruebas** (etapa 5). Cada criterio CA-1…CA-10 relacionado con su prueba automática y su verificación
      contra el sistema real. Evidencia: [`SPEC.md` §6](SPEC.md#6-matriz-de-verificación).
- [x] **I3-T7 Documentación** (etapa 6). `PLAN.md` (decisiones D8–D12, riesgos), `TASKS.md`, `AGENTS.md`, skills.
      Evidencia: [`PLAN.md`](PLAN.md). PR #5.
- [x] **I3-T8 Presentación** (etapa 6). 10 diapositivas con la estructura de la sección 5 del enunciado.
      Evidencia: [`Presentacion.pdf`](Presentacion.pdf) y su fuente [`scripts/generar_diapositivas.py`](scripts/generar_diapositivas.py).
      PR #6.
