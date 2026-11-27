"""Generación del comprobante de reserva en PDF (cliente delgado).

El PDF se arma en la app de Streamlit, no en n8n: el enunciado pide que la
generación de archivos ocurra en el cliente. Usa fpdf2 (ver requirements.txt).
"""

from __future__ import annotations

from datetime import datetime

from fpdf import FPDF

RESTAURANTE = "Restaurante Grupo04"


def _txt(valor) -> str:
    """fpdf2 con las fuentes core usa latin-1; se limpian caracteres fuera de rango."""
    return str(valor).encode("latin-1", "replace").decode("latin-1")


def generar_comprobante_pdf(datos: dict) -> bytes:
    """Devuelve los bytes de un PDF con los datos de la reserva confirmada.

    datos esperado: {codigo, nombre, personas, fecha, turno, respuesta?}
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
    pdf.cell(0, 12, _txt(f"Código: {datos.get('codigo', 'RES-?')}"), ln=1)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)

    # Tabla de datos
    filas = [
        ("Nombre", datos.get("nombre", "")),
        ("Personas", datos.get("personas", "")),
        ("Fecha", datos.get("fecha", "")),
        ("Turno", f"{datos.get('turno', '')} (2 horas)"),
        ("Estado", "Confirmada"),
    ]
    pdf.set_font("Helvetica", "", 12)
    for etiqueta, valor in filas:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(45, 10, _txt(f"{etiqueta}:"))
        pdf.set_font("Helvetica", "", 12)
        pdf.cell(0, 10, _txt(valor), ln=1)

    # Respuesta del agente (evidencia)
    respuesta = datos.get("respuesta")
    if respuesta:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 8, _txt("Respuesta del agente:"), ln=1)
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(0, 6, _txt(respuesta))

    # Pie
    pdf.ln(6)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(90, 90, 90)
    emitido = datetime.now().strftime("%Y-%m-%d %H:%M")
    pdf.multi_cell(
        0, 5,
        _txt(f"Emitido el {emitido}. Comprobante generado por el cliente Streamlit "
             f"(Grupo04_Reservas). Conserve el código para cualquier consulta."),
    )

    salida = pdf.output()  # fpdf2 devuelve bytearray
    return bytes(salida)
