# SPEC — Agente de reservas para restaurante (Grupo04_Reservas)

> Responsable: Integrante 3. El SPEC manda: si el código lo contradice, se cambia el código.
> §1–3 y §5: Integrante 3. §4: contrato v2 acordado en la integración (Integrantes 1 y 2).

## 1. Objetivo

**Problema de negocio.** Un restaurante (horario 14:00–23:00, 5 mesas) recibe peticiones de reserva por
mensajes en lenguaje natural ("somos 4, el viernes tipo 8"). Atenderlas a mano es lento, se cometen errores
al anotar fecha/hora/personas y se producen dobles reservas de una misma mesa en el mismo horario.

**Usuarios afectados.**
- **Cliente del restaurante:** quiere saber si hay mesa y reservar conversando, sin formularios rígidos.
- **Anfitrión/recepción:** necesita que cada reserva quede registrada en una fuente de verdad (Google Sheets)
  y visible en el calendario del local (Google Calendar), sin huecos ni duplicados.

**Qué decisión apoya el agente.** Decide, con base en la disponibilidad real leída de la hoja, **qué mesa
proponer** para una fecha, hora y número de personas; y, solo tras confirmación explícita, el sistema
**registra** la reserva, crea su evento y envía la confirmación. El valor de PLN está en **extraer**
fecha/hora/personas/nombre/correo del texto libre (incluidas expresiones como "mañana" o "el viernes"),
en **pedir solo lo que falta** y en **responder con grounding** sobre la hoja.

## 2. Alcance

### 2.1 Qué hace el sistema
- **Consultar disponibilidad** de mesas por fecha, hora y número de personas (lectura con grounding desde
  Google Sheets). La respuesta se basa en la hoja; si no hay cupo, lo dice.
- **Extraer** del lenguaje natural los datos de la reserva (nombre, correo, personas, fecha, hora) y pedir solo
  lo que falte.
- **Proponer** una reserva (mesa libre de menor capacidad suficiente) que la interfaz muestra para confirmar.
- **Registrar la reserva** en la hoja Reservas, **crear su evento** en Google Calendar y **enviar la
  confirmación** por correo, **únicamente** cuando el cliente confirma de forma explícita en la interfaz
  (`confirmado = true` + la `propuesta` recibida). Esa escritura la hace una rama determinista, no el modelo.
- **Mantener memoria por `sessionId`:** dentro de una misma conversación recuerda lo ya dicho; una sesión
  nueva empieza de cero.
- **Generar el comprobante PDF** de la reserva confirmada en la interfaz (cliente delgado).

### 2.2 Qué NO hace
- No **modifica** ni **cancela** reservas (fuera de alcance de esta entrega: solo consultar y crear).
- No reserva en fechas u horas pasadas ni fuera del horario de inicio permitido (§2.3).
- No **cobra** ni procesa pagos.
- No escribe nada sin `confirmado = true` y una `propuesta` válida.
- No revela datos personales de otros clientes (ni en el chat ni en la evidencia).

### 2.3 Horario
El restaurante atiende de **14:00 a 23:00** y cada reserva ocupa la mesa **2 horas** desde su hora de inicio.
Por eso una reserva puede **empezar entre 14:00 y 21:00** (formato `HH:mm`, ej. 19:30 → 19:30–21:30).

## 3. Historias de usuario

- **HU-1 (consultar).** Como cliente quiero preguntar en lenguaje natural si hay mesa para una fecha, hora y
  número de personas, para saber si puedo reservar sin llamar al restaurante.
- **HU-2 (reservar con confirmación).** Como cliente quiero revisar la propuesta del agente y confirmarla
  explícitamente antes de que se registre, para no quedar reservado por error.
- **HU-3 (datos incompletos).** Como cliente quiero que el agente me pida solo los datos que faltan (p. ej.
  la hora si solo di el día), para no repetir lo que ya dije.
- **HU-4 (continuidad de la conversación).** Como cliente quiero que el agente recuerde lo dicho en los
  mensajes anteriores de la misma conversación, para no empezar de cero cada vez.
- **HU-5 (evidencia).** Como evaluador quiero ver la respuesta cruda del agente y las llamadas a herramientas,
  para comprobar que la respuesta está fundamentada en la hoja (grounding) y no inventada.
- **HU-6 (comprobante).** Como cliente quiero descargar un comprobante en PDF de mi reserva confirmada, para
  tener constancia con su código `RES-AAAAMMDD-n`.
- **HU-7 (reserva en el calendario).** Como anfitrión quiero que cada reserva confirmada aparezca en Google
  Calendar el día y hora pedidos, para verla junto al resto de la operación del local.

## 4. Contratos

### 4.1 Contrato HTTP Streamlit → n8n (v2, en dos pasos)
Detalle, ejemplos y errores en `skills/n8n-webhook-reservas/SKILL.md`.

- `POST http://n8n:5678/webhook/agente-reservas`
- **Paso 1, conversar:** `{"sessionId": str, "chatInput": str, "confirmado": false}`
  → `{"output": str, "propuesta": obj|null, "evidencia": list}`
- **Paso 2, confirmar:** `{"sessionId": str, "chatInput": str, "confirmado": true, "propuesta": obj}`
  → `{"output": str, "reserva": obj}`, o solo `{"output": motivo}` si se rechaza
- `propuesta` = `{nombre, correo, personas, fecha "YYYY-MM-DD", hora "HH:mm", numero_mesa 1–5}`
- `reserva` = propuesta + `{codigo, estado, calendar_event_id, estado_calendar, estado_correo}`

### 4.2 Capacidades del agente y del workflow
| Capacidad | Nodo(s) | Tipo | Cuándo | Prohibido |
| --- | --- | --- | --- | --- |
| Consultar mesas | `Consultar_Mesas` (herramienta del agente) | lectura con grounding (Sheets) | siempre antes de ofrecer una mesa | concluir disponibilidad horaria solo con el estado; inventar mesas |
| Consultar reservas del día | `Consultar_Reservas` (herramienta del agente) | lectura con grounding (Sheets) | siempre antes de ofrecer una mesa; exige `fecha` | revelar datos de otros clientes; escribir |
| Validar y verificar disponibilidad | `Validar_Datos_Reserva`, `Verificar_Mesa`, `Verificar_Reservas`, `Comprobar_Disponibilidad` | utilidad determinista | solo con `confirmado = true` | aceptar fechas pasadas, inicio fuera de 14:00–21:00, o choque de 2 h |
| Generar código | `Comprobar_Disponibilidad` | utilidad | al aprobar la verificación | — |
| Registrar reserva | `Registrar_Reserva`, `Actualizar_Reserva` | escritura controlada (Sheets) | solo tras verificación con `confirmado = true` | ejecutarse desde el agente |
| Crear evento | `Crear_Evento` | escritura controlada (Calendar) | tras registrar | usar un calendario distinto de `RESERVAS_CALENDAR_ID` |
| Enviar confirmación | `Enviar_Correo` | escritura controlada (Gmail) | tras crear el evento | enviar sin reserva registrada |

El agente **solo lee**; toda escritura ocurre en la rama determinista de confirmación.

### 4.3 Estructura de la hoja
Documento `Reservas_Restaurante_Plantilla_Automatizacion` (ver `skills/google-calendar-n8n/SKILL.md`):

- `Mesas`: `numero_mesa`, `capacidad`, `estado_mesa`
- `Reservas`: `codigo`, `nombre`, `correo`, `personas`, `fecha`, `hora`, `numero_mesa`, `estado`,
  `calendar_event_id`, `estado_calendar`, `estado_correo`, `session_id`
  (`fecha` y `hora` en formato *Texto sin formato*)

**Disponibilidad** = mesas de `Mesas` con `estado_mesa = Disponible` y `capacidad >= personas` que **no**
tengan en `Reservas`, el mismo día, otra reserva no cancelada de la misma mesa cuyo intervalo de 2 h se cruce.

## 5. Criterios de aceptación (medibles: pasan o no pasan)

- [ ] **CA-1 Memoria.** Mismo `sessionId` en dos mensajes: el segundo usa información del primero; `sessionId`
      nuevo: no. Evidencia: `python scripts/probar_contrato.py --memoria`.
- [ ] **CA-2 Sin confirmación no escribe.** Una petición con `propuesta` pero `confirmado = false` no crea fila,
      evento ni correo. Evidencia: `probar_contrato.py --propuesta` sin `--confirmado` + captura de Sheets sin cambios.
- [ ] **CA-3 Confirmación escribe una vez.** Una confirmación válida crea 1 fila con código `RES-AAAAMMDD-n`,
      1 evento a la hora correcta, envía 1 correo y guarda `calendar_event_id` en la fila; la respuesta trae
      `reserva`. Evidencia: captura de Sheets + Calendar + correo.
- [ ] **CA-4 Grounding visible.** La UI muestra, para cada respuesta, las herramientas consultadas (`evidencia`)
      y la respuesta cruda. La evidencia no contiene nombres ni correos de otros clientes.
      Evidencia: captura `evidencias/I3-*_evidencia.png`.
- [ ] **CA-5 Confirmación en la UI.** El formulario de confirmación solo aparece cuando la respuesta trae
      `propuesta`, muestra sus datos sin permitir editarlos, y la petición con `confirmado = true` solo sale al
      marcar la casilla y pulsar el botón. Evidencia: captura + `pytest`.
- [ ] **CA-6 Estados en español.** La interfaz muestra estados vacío, cargando y error en español.
- [ ] **CA-7 Comprobante PDF.** Tras una reserva confirmada, la app genera y descarga un PDF con el código y
      los datos de `reserva` (generación en el cliente). Evidencia: `evidencias/I3-*_comprobante.pdf`.
- [ ] **CA-8 Cero secretos.** `bash scripts/revisar_secretos.sh` imprime OK; la URL del webhook solo viene de
      variable de entorno o de la barra lateral, nunca escrita fija en el código.
- [ ] **CA-9 Sin cupo.** Si no hay mesa libre para la fecha/hora/personas, el agente lo indica y no envía
      `propuesta`. Evidencia: ejecución del contrato.
- [ ] **CA-10 Rechazo honesto.** Si la confirmación se rechaza (mesa ocupada, datos inválidos, duplicado), la UI
      muestra el motivo como error y **no** muestra "confirmada" ni genera PDF. Evidencia: `pytest` + captura.
