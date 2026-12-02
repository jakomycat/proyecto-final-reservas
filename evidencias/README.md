# Evidencias

Evidencia de cierre de las tareas de `TASKS.md`, generada contra el sistema real (Codespace + n8n de producción
+ Google). Se regenera con:

```bash
bash scripts/generar_evidencias.sh "Nombre Apellido" correo@ejemplo.com
```

El script crea una reserva real de prueba (fila en la hoja, evento y correo) y escribe los archivos automáticos.
Las tres capturas marcadas como *manual* se toman después en el navegador.

| Archivo | Tarea | Qué demuestra | Origen |
| --- | --- | --- | --- |
| `I1-T1_estructura.txt` | I1-T1 | Archivos versionados: estructura del enunciado | automático |
| `I1-T2_compose_ps.txt` | I1-T2 | Contenedores `dev` y `n8n` en ejecución | automático |
| `I1-T3_verificar_entorno.txt` | I1-T3 | Red interna, webhook, dependencias, pruebas y secretos | automático |
| `I1-T4_revisar_secretos.txt` | I1-T4 | Ninguna clave en los archivos versionados | automático |
| `I1-T5_calendar_id.txt` | I1-T5 | `RESERVAS_CALENDAR_ID` definido en n8n (enmascarado) | automático |
| `I1-T7_pytest.txt` | I1-T7 | 48 pruebas automáticas | automático |
| `I1-T8_resumen.md` | I1-T8 | Tabla PASA/FALLA de toda la prueba punta a punta | automático |
| `I1-T8_1_memoria_y_cambio_de_sesion.json` | I1-T8, I2-T2 | La misma sesión recuerda el nombre; una sesión nueva no | automático |
| `I1-T8_2_consulta_disponibilidad.json` | I1-T8, I2-T3 | Consulta con grounding: `evidencia` de `Consultar_Mesas` y `Consultar_Reservas` + propuesta | automático |
| `I1-T8_3_intento_sin_confirmacion.json` | I1-T8, I3-T4 | Con `confirmado = false` no hay reserva | automático |
| `I1-T8_4_confirmacion.json` | I1-T8, I2-T5 | Reserva con código, `estado_calendar = Creado`, `estado_correo = Enviado` | automático |
| `I1-T8_4b_confirmacion_repetida.json` | I1-T8, I2-T4 | La confirmación repetida se rechaza (antiduplicado) | automático |
| `I1-T8_5_registro_sheets.png` | I1-T8, I2-T5 | Fila de la reserva en la hoja con `calendar_event_id` | manual |
| `I1-T8_6_evento_calendar.png` | I1-T8, I2-T5 | Evento de 2 h en "Reservas Restaurante" | manual |
| `I1-T8_7_correo_confirmacion.png` | I1-T8, I2-T5 | Correo de confirmación recibido | manual |
| `I1-T8_8_comprobante.pdf` | I1-T8, I3-T5 | Comprobante de la reserva real, generado con `app/comprobante.py` | automático |
| `I3-T3_comprobante.pdf` | I3-T3 | Comprobante de ejemplo con datos ficticios | automático |

**Capturas:** sin claves, Client Secret ni tokens visibles.
