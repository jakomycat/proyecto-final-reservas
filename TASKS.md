# TASKS — Grupo04_Reservas

Formato de cada tarea: **qué se hace**, **evidencia** (comando + salida o captura en `evidencias/`) y **commit**.
Una tarea = un cambio. Se marca `[x]` solo cuando su evidencia está en el repo.

Etapas: 1 Preparación · 2 Desarrollo inicial · 3 Desarrollo central · 4 Integración · 5 Verificación · 6 Entrega.

## Integrante 1 — Infraestructura e integración

- [ ] **I1-T1 Estructura del repo** (etapa 1). Carpetas del enunciado, `.devcontainer/`, `.gitignore`, esqueletos SDD, colaboradores.
      Evidencia: `tree -a -L 2 -I .git > evidencias/I1-T1_tree.txt`.
- [ ] **I1-T2 Codespace con 2 contenedores** (etapa 1). `dev` + `n8n` arriba.
      Evidencia: `docker compose -f .devcontainer/docker-compose.yml ps > evidencias/I1-T2_compose_ps.txt`.
- [ ] **I1-T3 Red interna** (etapa 2). Importar y publicar `n8n/pruebas/ping.json`.
      Evidencia: `bash scripts/verificar_entorno.sh > evidencias/I1-T3_verificar_entorno.txt 2>&1` (todo PASA salvo app.py).
- [ ] **I1-T4 Cero secretos** (etapa 2). `app/.env.example`, `.gitignore`, CI `revisar-secretos.yml`.
      Evidencia: `bash scripts/revisar_secretos.sh` → OK, y check verde en GitHub Actions.
- [ ] **I1-T5 Google Cloud y calendario** (etapa 3). APIs Sheets/Drive/Calendar/**Gmail**, OAuth (Externo + usuarios de prueba),
      calendario "Reservas Restaurante" compartido, `RESERVAS_CALENDAR_ID` como secreto de Codespaces, hoja compartida con la
      cuenta de n8n. Evidencia: capturas `I1-T5_*.png` sin claves visibles.
- [ ] **I1-T6 Pruebas de humo Calendar y Sheets** (etapa 3). Credenciales conectadas en n8n; evento de prueba a la hora correcta.
      Evidencia: `I1-T6_evento_prueba.png`, `I1-T6_lectura_sheets.png`.
- [ ] **I1-T7 Integración** (etapa 4). `workflow.json` con correcciones de integración (contrato v2, `event_id` a Sheets,
      calendario por variable, modelo `:free`, evidencia saneada) importado y publicado; simulado desactivado.
      `app/` del Integrante 3 integrado al contrato v2 (PR #4: `cliente.py`, confirmación de la `propuesta`, rechazos
      como error, PDF desde `reserva`) con pruebas automáticas en `tests/` y en GitHub Actions.
      Evidencia: `python -m pytest -v > evidencias/I1-T7_pytest.txt`, check verde del PR y
      `python scripts/probar_contrato.py --guardar evidencias/I1-T7_contrato.json`.
- [ ] **I1-T8 Prueba punta a punta** (etapa 5). Memoria, consulta, propuesta, escritura sin y con confirmación, sin duplicados, PDF.
      Evidencia: los 4 pasos de `n8n/README.md#prueba-punta-a-punta` + `--memoria` en `evidencias/I1-T8_*.json` + capturas de hoja, calendario y correo.
- [ ] **I1-T9 Repo final** (etapa 6). Estructura completa, `workflow.json` final sin pinned data, README, etiqueta `v1.0`.
      Evidencia: `bash scripts/verificar_entorno.sh` todo PASA, `git status` limpio.

## Integrante 2 — Workflow y agente en n8n
*(por completar: Sheets Mesas/Reservas, webhook + contrato, agente T = 0, memoria, 5 herramientas, publicación)*

## Integrante 3 — Interfaz, SDD y documentación

- [x] **I3-T1 SPEC y diseño de la UI** (etapa 1). Completar `SPEC.md`: objetivo, alcance, turnos, historias de
      usuario (HU-1…HU-7) y criterios de aceptación medibles (CA-1…CA-9).
      Evidencia: `SPEC.md` sin secciones *(por completar)* propias del Integrante 3.
- [x] **I3-T2 Streamlit local** (etapa 2). `app/app.py` (cliente delgado) con chat e historial, panel de
      evidencia del grounding, formulario de confirmación explícita y estados vacío/cargando/error en español.
      Módulos de apoyo `app/comprobante.py` y `app/demo_backend.py`. Modo demo para probar sin n8n.
      Evidencia: `python -m py_compile app/*.py` y arranque de `streamlit run app/app.py` (HTTP 200).
      *Integración (I1-T7): adaptado al contrato v2; el formulario confirma la `propuesta` del agente.*
- [x] **I3-T3 Comprobante PDF** (etapa 2). Generación del comprobante en el cliente con `fpdf2`.
      Evidencia: `evidencias/I3-T3_comprobante.pdf` (regenerado con los campos de `reserva` del contrato v2).
- [ ] **I3-T4 Chat y confirmación contra n8n** (etapa 3). Conectar la UI al `workflow.json` del Integrante 2
      y validar el flujo consulta → confirmación → escritura con el contrato real.
      Evidencia: capturas `I3-T4_chat.png`, `I3-T4_confirmacion.png`, `I3-T4_evidencia.png`.
- [ ] **I3-T5 PDF y evidencia** (etapa 4). Recopilar evidencias de las tareas y el comprobante de una reserva
      real. Evidencia: `evidencias/I3-T5_*`.
- [ ] **I3-T6 Matriz de pruebas** (etapa 5). Casos: consulta, creación, sin confirmación, sin cupo, memoria,
      rechazo/duplicado. Relacionar cada CA del SPEC con su prueba automática (`tests/`) o manual.
      Evidencia: `evidencias/I3-T6_matriz_pruebas.md` con resultado de cada caso.
- [ ] **I3-T7 Documentación y presentación** (etapa 6). Cerrar PLAN/TASKS/AGENTS, skills propias y
      `Presentacion.pdf`. Evidencia: `Presentacion.pdf` y su fuente en el repo.
