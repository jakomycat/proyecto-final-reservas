"""Pruebas del comprobante PDF (app/comprobante.py)."""

from comprobante import _franja, generar_comprobante_pdf

RESERVA = {"codigo": "RES-20301204-57", "nombre": "Ana Pérez", "correo": "ana@ejemplo.com",
           "personas": 2, "fecha": "2030-12-04", "hora": "19:30", "numero_mesa": 1,
           "estado": "Confirmada", "calendar_event_id": "evt1",
           "estado_calendar": "Creado", "estado_correo": "Enviado"}


def test_genera_un_pdf():
    pdf = generar_comprobante_pdf(RESERVA)
    assert isinstance(pdf, bytes)
    assert pdf.startswith(b"%PDF") and len(pdf) > 1000


def test_franja_de_dos_horas():
    assert _franja("19:30") == "19:30 - 21:30"
    assert _franja("21:00") == "21:00 - 23:00"
    assert _franja("hora rara") == "hora rara"
    assert _franja(None) == ""


def test_tolera_estados_de_error_y_caracteres_especiales():
    reserva = dict(RESERVA, nombre="Ñoño 🍽️ Müller", estado_calendar="Error", estado_correo="Error")
    assert generar_comprobante_pdf(reserva).startswith(b"%PDF")


def test_tolera_reserva_minima():
    assert generar_comprobante_pdf({"codigo": "RES-1"}).startswith(b"%PDF")
