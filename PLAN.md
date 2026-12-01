# PLAN — Grupo04_Reservas

> Autoría: arquitectura y D1–D4, D7 y D12 (Integrante 1, infraestructura e integración); D5, D8 y D9
> (Integrante 2, workflow y agente); D6 (integración); D10 y D11 (Integrante 3, interfaz y SDD).

## 1. Arquitectura

```text
Navegador (PC)
  ├── https://<codespace>-8501.app.github.dev ──► [dev]  Streamlit (app/app.py)
  └── https://<codespace>-5678.app.github.dev ──► [n8n]  editor
                                                     ▲
[dev] Streamlit ── POST http://n8n:5678/webhook/agente-reservas ──┘
                                                     │
[n8n] Webhook → ¿confirmado?
        ├── no → AI Agent (T = 0, memoria por sessionId)
        │         herramientas de solo lectura: Consultar_Mesas, Consultar_Reservas (Google Sheets)
        │         → Estructurar_Propuesta → {output, propuesta, evidencia}
        └── sí → validar → reverificar en Sheets → Registrar (Sheets) → Evento (Google Calendar)
                 → Correo (Gmail) → Actualizar fila → {output, reserva}
      Modelo: OpenRouter (modelo :free)
```

Ambos contenedores están definidos en `.devcontainer/docker-compose.yml` y comparten la red de Compose.

## 2. Decisiones y justificación

**D1. Streamlit y n8n en el mismo Codespace, comunicados por `http://n8n:5678`.**
El enunciado exige que la interfaz invoque a n8n por la dirección interna. Con `docker-outside-of-docker` cada
contenedor tiene su propio `localhost`, así que se usa el nombre del servicio (DNS interno de Compose).
La URL `https://...app.github.dev` pasa por el proxy de Codespaces y desde el código devuelve 401.
*Descartado:* `localhost:5678` (no llega al contenedor n8n) y la URL pública (401, depende del nombre del Codespace).

**D2. n8n self-hosted con versión fijada, no `latest` ni n8n Cloud.**
Igual que en las Clases 10–11; fijar la versión evita que un `pull` antes de la demo cambie los nodos.
*Descartado:* n8n Cloud (cuenta y límites externos al curso).

**D3. Un n8n de producción: el del Codespace del Integrante 1.**
Cada Codespace tiene su propio volumen `n8n_data`; workflows y credenciales no se sincronizan.
El Integrante 2 desarrolla en su Codespace y entrega `n8n/workflow.json` por pull request;
el Integrante 1 lo importa, reasigna credenciales y publica.

**D4. Secretos solo en Credentials de n8n; URLs solo en variables de entorno o barra lateral.**
El repo lleva `app/.env.example` con nombres y valores internos. `scripts/revisar_secretos.sh` y el
workflow de GitHub Actions `revisar-secretos.yml` lo verifican en cada push.

**D5. El agente solo lee; la escritura es una rama determinista sin LLM.**
El agente conversa, consulta Sheets y devuelve una `propuesta`. Solo con `confirmado = true` (casilla explícita
en la UI) se ejecuta la rama de confirmación, que vuelve a validar los datos y la disponibilidad antes de escribir.
Así el modelo no puede registrar reservas por error ni inventar datos en la escritura, y la segunda verificación
evita duplicados (una confirmación repetida choca con la primera).
*Descartado:* herramientas de escritura dentro del agente (`crear_reserva` como `ai_tool`), como en la planeación
inicial: dependería de que el modelo respete la descripción para no escribir sin confirmación.

**D6. Evidencia de grounding saneada.**
Se activan los pasos intermedios del agente y `Estructurar_Propuesta` los devuelve como `evidencia`, pero solo con
columnas sin datos personales (mesa, capacidad, estado, fecha, hora). El panel de evidencia muestra el grounding
real sin exponer nombres ni correos de otros clientes.

**D7. Calendar y Gmail no bloquean la reserva.**
Sheets es la fuente de verdad: si Calendar o Gmail fallan, la reserva ya quedó registrada, el workflow continúa,
la fila guarda `Error` en `estado_calendar` o `estado_correo` y la respuesta lo dice con honestidad.

**D8. El agente responde en JSON y un nodo de código lo valida antes de llegar al cliente.**
El prompt exige `{"mensaje", "propuesta"}` y `Estructurar_Propuesta` lo parsea y valida campo por campo (correo, personas,
fecha `YYYY-MM-DD`, hora `HH:mm`, mesa 1–5). Una propuesta incompleta o mal formada nunca llega a la interfaz, así que
nunca se puede confirmar. Si el modelo responde en texto libre, se muestra ese texto sin propuesta. La regla 12 del prompt
evita que un día sin reservas se confunda con un fallo de la herramienta.
*Descartado:* devolver el texto del agente tal cual y extraer los datos en Streamlit (el cliente dejaría de ser delgado
y la extracción dependería de expresiones regulares sobre texto libre).

**D9. Memoria de ventana por `sessionId`, con el identificador generado por el cliente.**
`Simple Memory` guarda los últimos 15 mensajes con clave `sessionId`, que Streamlit genera por conversación y renueva
con "Nueva conversación". 15 mensajes cubren una reserva completa (datos, consulta, correcciones) sin crecer sin límite.
*Descartado:* memoria persistente en base de datos (no la pide el alcance y añade otro servicio).

**D10. Cliente delgado con confirmación de solo lectura.**
Streamlit no decide nada del negocio: muestra la `propuesta` del agente en una tabla que no se puede editar, la reenvía
igual con `confirmado = true` solo si se marca la casilla, y trata como error cualquier respuesta sin `reserva`.
Si el usuario quiere cambiar algo, lo pide en el chat y el agente vuelve a consultar. El PDF se genera en el cliente
con los datos de `reserva`, como pide el enunciado.
*Descartado:* el formulario con datos editables y turnos fijos de la primera versión de la UI (el cliente inventaba
datos que el agente no había verificado).

**D11. Lógica del contrato separada y probada automáticamente.**
`app/cliente.py` concentra el contrato sin depender de Streamlit; `app/demo_backend.py` reproduce las reglas y mensajes
del workflow para desarrollar sin n8n. 46 pruebas (`tests/`) cubren cliente, demo, PDF e interfaz completa (AppTest) y
corren en GitHub Actions en cada PR.
*Descartado:* solo pruebas manuales (no detectan regresiones al integrar ramas).

**D12. Streamlit `<1.56` y puerto 8501 publicado en el compose.**
En Codespaces, el reenvío configurado del 8501 llega por la máquina del Codespace, no por el contenedor `dev`, y daba 502,
mientras que un puerto reenviado por VS Code (8502) funcionaba. Se publica `8501:8501` en el servicio `dev`, igual que
el 5678 de n8n, para que ese reenvío llegue al contenedor; si fallara, `streamlit run app/app.py --server.port 8502`
es la alternativa comprobada. Se fija la versión de Streamlit con la que se probó la demo.

## 3. Contratos de las interfaces
Ver `SPEC.md` §4 y `skills/n8n-webhook-reservas/SKILL.md`.

## 4. Riesgos y mitigación
| Riesgo | Mitigación |
| --- | --- |
| El token OAuth de Google vence a los 7 días (app en modo *Testing*) | reconectar la credencial el día anterior a la demo |
| Se borra o recrea el Codespace del Integrante 1 (cambia la URL y se pierde `n8n_data`) | `n8n/workflow.json` siempre actualizado en el repo; registrar la nueva redirect URI |
| El modelo gratuito de OpenRouter falla, cambia o no responde en JSON | el modelo es un subnodo intercambiable; tener un segundo modelo `:free` anotado; si no responde en JSON se muestra su texto sin propuesta (nunca se puede confirmar algo no validado) |
| Sheets convierte `fecha`/`hora` a formato fecha y el filtro no encuentra reservas | columnas en *Texto sin formato*; con hora mal formateada la verificación falla cerrada (rechaza) |
| Tras confirmar, la memoria del agente no sabe que la reserva se hizo | limitación conocida; la UI muestra la reserva confirmada. Trabajo futuro: escribir un resumen en la memoria |
| Dos workflows activos en `agente-reservas` (simulado y real) | desactivar `contrato_simulado` al importar el real (`n8n/README.md`) |
| El Codespace se suspende por inactividad durante la demo | abrirlo antes de empezar y dejar la app y n8n abiertos; arranca de nuevo con `streamlit run app/app.py` |
| Límite de uso del modelo gratuito de OpenRouter el día de la demo | no hacer pruebas masivas ese día; segundo modelo `:free` anotado para cambiar el subnodo |
| Un compañero publica el webhook en otro n8n con el mismo `path` | solo el n8n del Codespace del Integrante 1 es de producción (D3) |
