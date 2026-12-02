# I1-T8 — Prueba punta a punta contra producción

- Fecha de ejecución: 2026-12-02 08:03
- URL: `http://n8n:5678/webhook/agente-reservas`
- Reserva de prueba: 2 personas, 2026-12-16 19:00
- Generado con: `python scripts/evidencias_e2e.py --nombre ... --correo ...`

| Paso | Archivo | Comprobación | Resultado |
| --- | --- | --- | --- |
| Memoria (misma sesión) | `I1-T8_1_memoria_y_cambio_de_sesion.json` | el turno 2 menciona «Jacobo» | PASA |
| Cambio de sesión | `I1-T8_1_memoria_y_cambio_de_sesion.json` | la sesión nueva no conoce a «Jacobo» | PASA |
| Consulta con grounding | `I1-T8_2_consulta_disponibilidad.json` | evidencia con Consultar_Mesas y Consultar_Reservas | PASA |
| Propuesta | `I1-T8_2_consulta_disponibilidad.json` | llega una propuesta completa | PASA |
| Intento sin confirmación | `I1-T8_3_intento_sin_confirmacion.json` | la respuesta no trae reserva | PASA |
| Confirmación | `I1-T8_4_confirmacion.json` | trae reserva con código RES-… | PASA |
| Calendar | `I1-T8_4_confirmacion.json` | estado_calendar = Creado | PASA |
| Correo | `I1-T8_4_confirmacion.json` | estado_correo = Enviado | PASA |
| Antiduplicado | `I1-T8_4b_confirmacion_repetida.json` | la segunda confirmación se rechaza sin reserva | PASA |
| Comprobante PDF | `I1-T8_8_comprobante.pdf` | PDF de RES-20261216-33 | PASA |

Capturas del sistema real (tomadas a mano):

- `I1-T8_5_registro_sheets.png`: fila de la reserva con `calendar_event_id`, `Creado` y `Enviado`
- `I1-T8_6_evento_calendar.png`: evento de 2 h en el calendario "Reservas Restaurante"
- `I1-T8_7_correo_confirmacion.png`: correo de confirmación recibido
