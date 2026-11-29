"""Generación del comprobante de reserva en PDF (cliente delgado).

El PDF se arma en la app de Streamlit, no en n8n: el enunciado pide que la
generación de archivos ocurra en el cliente. Usa fpdf2 (ver requirements.txt).
Los datos salen del objeto `reserva` que devuelve n8n al confirmar (contrato v2).
"""

from __future__ import annotations

from datetime import datetime, timedelta

from fpdf import FPDF

RESTAURANTE = "Restaurante Grupo04"
DURACION = timedelta(hours=2)

_ESTADOS = {"Creado": "Creado", "Enviado": "Enviado", "Error": "No se pudo completar"}


def _txt(valor) -> str:
    """fpdf2 con las fuentes core usa latin-1; se limpian caracteres fuera de rango."""
    return str(valor).encode("latin-1", "replace").decode("latin-1")


def _franja(hora: str) -> str:
    """'19:30' -> '19:30 - 21:30' (cada reserva dura 2 horas)."""
    try:
        inicio = datetime.strptime(hora, "%H:%M")
    except (TypeError, ValueError):
        return str(hora or "")
    return f"{inicio:%H:%M} - {inicio + DURACION:%H:%M}"


def generar_comprobante_pdf(reserva: dict) -> bytes:
    """Devuelve los bytes de un PDF con los datos de la reserva confirmada.

    reserva esperada (contrato v2): {codigo, nombre, correo, personas, fecha, hora,
    numero_mesa, estado, calendar_event_id?, estado_calendar?, estado_correo?}
    """
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Encabezado
    pdf.set_fill_color(31, 58, 95)
    pdf.rect(0, 0, 210, 28, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_xy(15, 8)
    pdf.cell(0, 10, _txt(f"{RESTAURANTE} - Comprobante de reserva"))

    pdf.set_text_color(0, 0, 0)
    pdf.ln(24)

    # Código destacado
    pdf.set_font("Helvetica", "B", 15)
    pdf.set_text_color(27, 127, 75)
    pdf.cell(0, 12, _txt(f"Código: {reserva.get('codigo', 'RES-?')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)

    # Tabla de datos
    filas = [
        ("Nombre", reserva.get("nombre", "")),
        ("Correo", reserva.get("correo", "")),
        ("Personas", reserva.get("personas", "")),
        ("Fecha", reserva.get("fecha", "")),
        ("Horario", f"{_franja(reserva.get('hora'))} (2 horas)"),
        ("Mesa", reserva.get("numero_mesa", "")),
        ("Estado", reserva.get("estado", "Confirmada")),
    ]
    if reserva.get("estado_calendar"):
        filas.append(("Calendario", _ESTADOS.get(reserva["estado_calendar"], reserva["estado_calendar"])))
    if reserva.get("estado_correo"):
        filas.append(("Correo de confirmación", _ESTADOS.get(reserva["estado_correo"], reserva["estado_correo"])))

    for etiqueta, valor in filas:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(55, 10, _txt(f"{etiqueta}:"))
        pdf.set_font("Helvetica", "", 12)
        pdf.cell(0, 10, _txt(valor), new_x="LMARGIN", new_y="NEXT")

    # Pie
    pdf.ln(8)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(90, 90, 90)
    emitido = datetime.now().strftime("%Y-%m-%d %H:%M")
    pdf.multi_cell(
        0, 5,
        _txt(f"Emitido el {emitido}. Comprobante generado por el cliente Streamlit "
             f"(Grupo04_Reservas) a partir de la reserva registrada en el sistema. "
             f"Conserve el código para cualquier consulta."),
    )

    return bytes(pdf.output())  # fpdf2 devuelve bytearray
