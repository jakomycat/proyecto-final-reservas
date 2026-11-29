"""Pruebas del backend demo (app/demo_backend.py): debe imitar las reglas del workflow real."""

import re
from datetime import datetime

import pytest

import demo_backend as demo

AHORA = datetime(2030, 12, 3, 10, 0)  # martes 3 de diciembre de 2030, 10:00
PEDIDO = "Mesa para 2 el 2030-12-04 a las 19:00. Soy Ana Pérez, ana@ejemplo.com"


@pytest.fixture(autouse=True)
def demo_limpia():
    demo.reiniciar_demo()
    yield
    demo.reiniciar_demo()


def hablar(texto, sid="s1"):
    return demo.responder_demo(sid, texto, False, ahora=AHORA)


def confirmar(propuesta, sid="s1"):
    return demo.responder_demo(sid, "Confirmo", True, propuesta, ahora=AHORA)


def test_pide_datos_faltantes_sin_propuesta():
    res = hablar("Hola, quiero reservar")
    assert res["ok"] and res["propuesta"] is None
    assert "personas" in res["output"] and "fecha" in res["output"] and "hora" in res["output"]


def test_propuesta_completa_con_mesa_de_menor_capacidad():
    res = hablar(PEDIDO)
    assert res["propuesta"] == {"nombre": "Ana Pérez", "correo": "ana@ejemplo.com", "personas": 2,
                                "fecha": "2030-12-04", "hora": "19:00", "numero_mesa": 1}
    herramientas = [e["herramienta"] for e in res["evidencia"]]
    assert herramientas == ["Consultar_Mesas", "Consultar_Reservas"]


def test_recuerda_datos_entre_mensajes_de_la_misma_sesion():
    hablar("Somos 3, mañana a las 20:00")
    res = hablar("Me llamo Luis Gómez, correo luis@ejemplo.com")
    assert res["propuesta"]["personas"] == 3
    assert res["propuesta"]["fecha"] == "2030-12-04"
    assert hablar("¿Cómo me llamo?")["output"] == "Te llamas Luis Gómez."
    assert "Aún no" in hablar("¿Cómo me llamo?", sid="otra-sesion")["output"]


def test_confirmar_registra_con_codigo_del_workflow():
    p = hablar(PEDIDO)["propuesta"]
    res = confirmar(p)
    assert res["reserva"] is not None
    assert re.fullmatch(r"RES-20301204-\d+", res["reserva"]["codigo"])
    assert res["reserva"]["estado_calendar"] == "Creado"
    assert "session_id" not in res["reserva"]


def test_confirmacion_repetida_se_rechaza():
    p = hablar(PEDIDO)["propuesta"]
    assert confirmar(p)["reserva"] is not None
    segunda = confirmar(p)
    assert segunda["ok"] and segunda["reserva"] is None
    assert segunda["output"] == "La mesa ya tiene una reserva en ese horario."


def test_choque_de_dos_horas_ofrece_otra_mesa():
    confirmar(hablar(PEDIDO)["propuesta"])
    res = hablar("Mesa para 2 el 2030-12-04 a las 20:30. Soy Eva Ruiz, eva@ejemplo.com", sid="s2")
    assert res["propuesta"]["numero_mesa"] == 2  # la 1 está ocupada de 19:00 a 21:00


def test_evidencia_no_expone_datos_de_otros_clientes():
    confirmar(hablar(PEDIDO)["propuesta"])
    res = hablar("Mesa para 2 el 2030-12-04 a las 19:00. Soy Eva Ruiz, eva@ejemplo.com", sid="s2")
    texto = str(res["evidencia"])
    assert "Ana" not in texto and "ana@ejemplo.com" not in texto


def test_sin_cupo_no_hay_propuesta():
    res = hablar("Somos 8 el 2030-12-04 a las 19:00. Soy Ana Pérez, ana@ejemplo.com")
    assert res["propuesta"] is None and "No hay mesas" in res["output"]


@pytest.mark.parametrize("hora", ["13:00", "21:30", "22:00"])
def test_fuera_de_horario_no_propone(hora):
    res = hablar(f"Mesa para 2 el 2030-12-04 a las {hora}. Soy Ana Pérez, ana@ejemplo.com")
    assert res["propuesta"] is None and "14:00" in res["output"]


def test_confirmar_sin_propuesta_se_rechaza():
    res = confirmar(None)
    assert res["reserva"] is None and res["output"] == "No se recibieron los datos de la reserva."


@pytest.mark.parametrize("cambio, motivo", [
    ({"fecha": "2030-12-01"}, "La fecha u hora de la reserva no es valida."),
    ({"hora": "22:00"}, "Horario fuera del servicio del restaurante."),
    ({"personas": 5}, "La mesa no tiene capacidad suficiente."),
    ({"correo": "malo"}, "Los datos de la reserva son invalidos."),
])
def test_confirmar_revalida_igual_que_n8n(cambio, motivo):
    p = dict(hablar(PEDIDO)["propuesta"], **cambio)
    res = confirmar(p)
    assert res["reserva"] is None and res["output"] == motivo


def test_mensaje_con_propuesta_pero_sin_confirmar_no_escribe():
    p = hablar(PEDIDO)["propuesta"]
    demo.responder_demo("s1", "ok", False, p, ahora=AHORA)
    assert demo._RESERVAS == []
