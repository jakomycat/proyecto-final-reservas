# SPEC — Agente de reservas para restaurante (Grupo04_Reservas)

> Responsable: Integrante 3. El SPEC manda: si el código lo contradice, se cambia el código.

## 1. Objetivo

**Problema de negocio.** Un restaurante (horario 14:00–23:00, 5 mesas) recibe peticiones de reserva por
mensajes en lenguaje natural ("somos 4, el viernes tipo 8"). Atenderlas a mano es lento, se cometen errores
al anotar fecha/hora/personas y se producen dobles reservas de una misma mesa en el mismo turno.

**Usuarios afectados.**
- **Cliente del restaurante:** quiere saber si hay mesa y reservar conversando, sin formularios rígidos.
- **Anfitrión/recepción:** necesita que cada reserva quede registrada en una fuente de verdad (Google Sheets)
  y visible en el calendario del local (Google Calendar), sin huecos ni duplicados.

**Qué decisión apoya el agente.** Decide, con base en la disponibilidad real leída de la hoja, **qué mesa
ofrecer** para una fecha, turno y número de personas; y, solo tras confirmación explícita, **registra** la
reserva y crea su evento. El valor de PLN está en **extraer** fecha/turno/personas/nombre del texto libre y
en **clasificar la intención** (consultar vs. reservar) para elegir la herramienta correcta.

## 2. Alcance

### 2.1 Qué hace el agente
- **Consultar disponibilidad** de mesas por fecha, turno y número de personas (lectura con grounding desde
  Google Sheets). La respuesta se basa en la hoja; si no hay cupo, lo dice.
- **Extraer** del lenguaje natural los datos de la reserva (personas, fecha, turno, nombre) y pedir solo lo
  que falte.
- **Crear la reserva** en la hoja Reservas y **crear su evento** en Google Calendar, **únicamente** cuando el
  cliente confirma de forma explícita en la interfaz (`confirmado = true`).
- **Mantener memoria por `sessionId`:** dentro de una misma conversación recuerda lo ya dicho; una sesión
  nueva empieza de cero.

### 2.2 Qué NO hace
- No **modifica** ni **cancela** reservas (fuera de alcance de esta entrega: solo consultar y crear).
- No reserva fuera del horario 14:00–23:00 ni en turnos inexistentes.
- No **cobra** ni procesa pagos.
- No envía correos ni recordatorios (fuera de alcance; Calendar cubre el recordatorio visible).
- No escribe nada sin `confirmado = true`.

### 2.3 Turnos
Turnos fijos del restaurante: **14:00, 16:00, 18:00, 20:00**. Cada reserva ocupa la mesa **2 horas**
(turno 20:00 → 20:00–22:00), por lo que el último turno cierra a las 22:00 y el local atiende hasta las 23:00.

## 3. Historias de usuario

- **HU-1 (consultar).** Como cliente quiero preguntar en lenguaje natural si hay mesa para una fecha, turno y
  número de personas, para saber si puedo reservar sin llamar al restaurante.
- **HU-2 (reservar con confirmación).** Como cliente quiero confirmar explícitamente antes de que se registre
  la reserva, para no quedar reservado por error.
- **HU-3 (datos incompletos).** Como cliente quiero que el agente me pida solo los datos que faltan (p. ej.
  la hora si solo di el día), para no repetir lo que ya dije.
- **HU-4 (continuidad de la conversación).** Como cliente quiero que el agente recuerde lo dicho en los
  mensajes anteriores de la misma conversación, para no empezar de cero cada vez.
- **HU-5 (evidencia).** Como evaluador quiero ver la respuesta cruda del agente y las llamadas a herramientas,
  para comprobar que la respuesta está fundamentada en la hoja (grounding) y no inventada.
- **HU-6 (comprobante).** Como cliente quiero descargar un comprobante en PDF de mi reserva confirmada, para
  tener constancia con el código `RES-XXXX`.
- **HU-7 (reserva en el calendario).** Como anfitrión quiero que cada reserva confirmada aparezca en Google
  Calendar el día y turno pedidos, para verla junto al resto de la operación del local.

## 4. Contratos

### 4.1 Contrato HTTP Streamlit → n8n
Definido en `skills/n8n-webhook-reservas/SKILL.md` (estado: PROPUESTA hasta que el equipo lo apruebe).

- `POST http://n8n:5678/webhook/agente-reservas`
- Petición: `{"sessionId": str, "chatInput": str, "confirmado": bool}`
- Respuesta 200: `[{"output": str}]` o `{"output": str}`. Si el Integrante 2 activa *Return Intermediate
  Steps*, llega además `intermediateSteps` (lo consume el panel de evidencia).

### 4.2 Herramientas del agente
| Herramienta | Tipo | Cuándo se usa | Prohibido |
| --- | --- | --- | --- |
| `consultar_disponibilidad` | lectura (Sheets) | cuando el cliente pregunta por mesas/disponibilidad o antes de ofrecer una mesa para reservar | inventar mesas; ofrecer una mesa ocupada en ese turno; responder sin leer la hoja |
| `crear_reserva` | escritura controlada (Sheets) | solo tras `confirmado = true`, cuando ya hay fecha, turno, personas y nombre, y una mesa libre | ejecutarse sin `confirmado = true`; crear si no hay mesa libre |
| `crear_evento_calendar` | escritura controlada (Calendar) | inmediatamente después de `crear_reserva`, en la misma reserva confirmada | sin `confirmado = true`; fuera de 14:00–23:00; duplicar si ya hay `event_id` |
| `generar_codigo_reserva` | utilidad | antes de `crear_reserva`, para obtener el código `RES-XXXX` | persistir datos; solo da formato |
| `validar_fecha_turno` (opcional) | utilidad | al normalizar expresiones como "el viernes a las 8" a fecha ISO + turno | aceptar fechas pasadas o turnos fuera de 14:00–23:00 |

### 4.3 Estructura de la hoja
*(acordar con el Integrante 2; propuesta del Integrante 3)*

- **Pestaña `Mesas`:** `mesa_id | nombre | capacidad | zona`
  (ej.: `1 | Mesa 1 | 2 | ventana`; `3 | Mesa 3 | 4 | interior`; `5 | Mesa 5 | 6 | terraza`).
- **Pestaña `Reservas`:** `codigo | nombre | personas | fecha | turno | mesa_id | estado | event_id`
  (`fecha` en ISO `YYYY-MM-DD`; `turno` en `HH:MM`; `estado` = `confirmada`; `event_id` lo devuelve Calendar).

**Disponibilidad** = mesas de `Mesas` con `capacidad >= personas` que **no** tengan una fila en `Reservas`
con el mismo `fecha` + `turno` + `mesa_id` y `estado = confirmada`.

## 5. Criterios de aceptación (medibles: pasan o no pasan)

- [ ] **CA-1 Memoria.** Mismo `sessionId` en dos mensajes: el segundo usa información del primero; `sessionId`
      nuevo: no. Evidencia: `python scripts/probar_contrato.py --memoria`.
- [ ] **CA-2 Sin confirmación no escribe.** Una petición de reserva con `confirmado = false` no crea fila ni
      evento (el agente pide confirmación). Evidencia: ejecución del contrato + captura de Sheets sin cambios.
- [ ] **CA-3 Confirmación escribe una vez.** Una reserva con `confirmado = true` crea 1 fila con código
      `RES-XXXX`, 1 evento a la hora correcta y guarda su `event_id`. Evidencia: captura Sheets + Calendar.
- [ ] **CA-4 Grounding visible.** La UI muestra la respuesta cruda del agente en el panel de evidencia para
      cada respuesta. Evidencia: captura `evidencias/I3-*_evidencia.png`.
- [ ] **CA-5 Confirmación en la UI.** El mensaje de escritura solo sale con `confirmado = true` tras pulsar el
      botón de confirmación del formulario; sin pulsarlo no se envía nada que escriba. Evidencia: captura.
- [ ] **CA-6 Estados en español.** La interfaz muestra estados vacío, cargando y error en español.
- [ ] **CA-7 Comprobante PDF.** Tras una reserva confirmada, la app genera y descarga un PDF con el código y
      los datos de la reserva (generación en el cliente). Evidencia: `evidencias/I3-*_comprobante.pdf`.
- [ ] **CA-8 Cero secretos.** `bash scripts/revisar_secretos.sh` imprime OK; la URL del webhook solo viene de
      variable de entorno o de la barra lateral, nunca del código.
- [ ] **CA-9 Sin cupo.** Si no hay mesa libre para la fecha/turno/personas, el agente lo indica y no ofrece
      ninguna mesa. Evidencia: ejecución del contrato.
