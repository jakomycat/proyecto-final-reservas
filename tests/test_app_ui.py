"""Prueba de la interfaz Streamlit completa en modo demo, sin navegador (AppTest).

Recorre el flujo de la demostración: estado vacío, conversación con propuesta,
intento de confirmar sin marcar la casilla (no escribe), confirmación (comprobante),
rechazo honesto y nueva conversación.
"""

from datetime import date, timedelta

import pytest
from streamlit.testing.v1 import AppTest

import demo_backend as demo

MANANA = (date.today() + timedelta(days=1)).isoformat()
PEDIDO = f"Mesa para 2 el {MANANA} a las 19:00. Soy Ana Pérez, ana@ejemplo.com"


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv("MODO_DEMO", "1")
    demo.reiniciar_demo()
    at = AppTest.from_file("../app/app.py", default_timeout=30)
    at.run()
    yield at
    demo.reiniciar_demo()


def boton(at, etiqueta):
    return next(b for b in at.button if b.label == etiqueta)


def textos(elementos):
    return " ".join(e.value for e in elementos)


def test_estado_vacio_en_espanol(app):
    assert not app.exception
    assert "Escribe tu solicitud" in textos(app.info)
    assert "modo demo" in textos(app.caption)


def test_flujo_completo_de_reserva(app):
    # 1. Conversar hasta recibir propuesta: aparece la tabla y el formulario
    app.chat_input[0].set_value(PEDIDO).run()
    assert not app.exception
    assert app.session_state["propuesta_pendiente"]["numero_mesa"] == 1
    assert len(app.table) == 1 and len(app.checkbox) == 1
    assert len(app.dataframe) >= 1  # panel de evidencia con filas consultadas

    # 2. Pulsar Confirmar SIN marcar la casilla: no se envía nada
    boton(app, "Confirmar reserva").click().run()
    assert "No se envió nada" in textos(app.warning)
    assert demo._RESERVAS == []
    assert app.session_state["reserva_confirmada"] is None

    # 3. Marcar la casilla y confirmar: reserva registrada y comprobante disponible
    app.checkbox[0].check()
    boton(app, "Confirmar reserva").click().run()
    assert not app.exception
    assert len(demo._RESERVAS) == 1
    reserva = app.session_state["reserva_confirmada"]
    assert reserva["codigo"].startswith(f"RES-{MANANA.replace('-', '')}-")
    assert app.session_state["propuesta_pendiente"] is None
    assert "Reserva confirmada" in textos(app.success)
    assert reserva["codigo"] in textos(app.caption)  # resumen del comprobante


def test_rechazo_se_muestra_como_error_sin_comprobante(app):
    app.chat_input[0].set_value(PEDIDO).run()
    propuesta = app.session_state["propuesta_pendiente"]
    # Otra persona reserva esa misma mesa y hora antes de que confirmemos
    assert demo.responder_demo("otra", "Confirmo", True, propuesta)["reserva"] is not None

    app.checkbox[0].check()
    boton(app, "Confirmar reserva").click().run()
    assert not app.exception
    assert "No se registró la reserva" in textos(app.error)
    assert "ya tiene una reserva" in textos(app.error)
    assert app.session_state["reserva_confirmada"] is None
    assert not any("Reserva confirmada" in s.value for s in app.success)


def test_nueva_conversacion_reinicia_sesion(app):
    app.chat_input[0].set_value(PEDIDO).run()
    sesion_anterior = app.session_state["session_id"]
    boton(app, "🆕 Nueva conversación").click().run()
    assert app.session_state["session_id"] != sesion_anterior
    assert app.session_state["propuesta_pendiente"] is None
    assert "Escribe tu solicitud" in textos(app.info)
