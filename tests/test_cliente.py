"""Pruebas del cliente HTTP (app/cliente.py) contra un n8n simulado por HTTP.

El servidor de prueba responde como el workflow real (contrato v2), así se verifica
el parseo, la detección de rechazos y los mensajes de error sin levantar n8n.
"""

import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from cliente import armar_resultado, enviar_al_agente, normalizar, propuesta_valida

PROPUESTA = {"nombre": "Ana Pérez", "correo": "ana@ejemplo.com", "personas": 2,
             "fecha": "2030-12-04", "hora": "19:00", "numero_mesa": 1}


class _N8nSimulado(BaseHTTPRequestHandler):
    recibidas: list = []

    def log_message(self, *args):
        pass

    def do_POST(self):
        cuerpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _N8nSimulado.recibidas.append(cuerpo)
        ruta = self.path
        if ruta.endswith("/no-publicado"):
            return self._responder(404, {"code": 404, "message": "not registered"})
        if ruta.endswith("/roto"):
            return self._responder(500, {"message": "Error in workflow"})
        if ruta.endswith("/lista"):
            return self._responder(200, [{"output": "en lista", "propuesta": None}])
        if ruta.endswith("/propuesta-mala"):
            return self._responder(200, {"output": "x", "propuesta": dict(PROPUESTA, numero_mesa=9)})
        if ruta.endswith("/sin-output"):
            return self._responder(200, {"otra": 1})
        if cuerpo.get("confirmado") is True:
            if cuerpo.get("propuesta") == PROPUESTA:
                reserva = dict(PROPUESTA, codigo="RES-20301204-57", estado="Confirmada",
                               calendar_event_id="evt1", estado_calendar="Creado", estado_correo="Enviado")
                return self._responder(200, {"output": "Tu reserva ha sido confirmada.", "reserva": reserva})
            return self._responder(200, {"output": "La mesa ya tiene una reserva en ese horario."})
        return self._responder(200, {
            "output": "Te propongo la mesa 1. ¿Confirmas?",
            "propuesta": PROPUESTA,
            "evidencia": [{"herramienta": "Consultar_Mesas", "entrada": None,
                           "resultado": [{"numero_mesa": 1, "capacidad": 2, "estado_mesa": "Disponible"}]}],
        })

    def _responder(self, status, datos):
        datos = json.dumps(datos).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(datos)


@pytest.fixture(scope="module")
def base_url():
    servidor = HTTPServer(("127.0.0.1", 0), _N8nSimulado)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    yield f"http://127.0.0.1:{servidor.server_port}/webhook"
    servidor.shutdown()


@pytest.fixture(autouse=True)
def limpiar_recibidas():
    _N8nSimulado.recibidas.clear()


# ---------------------------------------------------------------- utilidades
def test_normalizar_acepta_dict_lista_y_basura():
    assert normalizar({"output": "a"}) == {"output": "a"}
    assert normalizar([{"output": "b"}]) == {"output": "b"}
    assert normalizar([]) == {}
    assert normalizar("texto") == {}


@pytest.mark.parametrize("cambio, esperado", [
    ({}, True),
    ({"correo": "sin-arroba"}, False),
    ({"personas": True}, False),
    ({"personas": 0}, False),
    ({"numero_mesa": 6}, False),
    ({"hora": "7:00 p. m."}, False),
    ({"fecha": "04/12/2030"}, False),
    ({"nombre": "   "}, False),
])
def test_propuesta_valida(cambio, esperado):
    assert propuesta_valida(dict(PROPUESTA, **cambio)) is esperado


def test_propuesta_incompleta_no_es_valida():
    incompleta = dict(PROPUESTA)
    del incompleta["correo"]
    assert propuesta_valida(incompleta) is False
    assert propuesta_valida(None) is False


# ------------------------------------------------------------ paso 1: conversar
def test_conversar_devuelve_propuesta_y_evidencia(base_url):
    res = enviar_al_agente(f"{base_url}/agente-reservas", "s1", "Mesa para 2", False, 5)
    assert res["ok"] is True
    assert res["propuesta"] == PROPUESTA
    assert res["evidencia"][0]["herramienta"] == "Consultar_Mesas"
    assert res["reserva"] is None
    enviado = _N8nSimulado.recibidas[-1]
    assert enviado == {"sessionId": "s1", "chatInput": "Mesa para 2", "confirmado": False}
    assert "propuesta" not in enviado


def test_propuesta_mal_formada_no_se_ofrece(base_url):
    res = enviar_al_agente(f"{base_url}/propuesta-mala", "s1", "x", False, 5)
    assert res["ok"] is True
    assert res["propuesta"] is None


def test_respuesta_en_lista_se_acepta(base_url):
    res = enviar_al_agente(f"{base_url}/lista", "s1", "x", False, 5)
    assert res["ok"] is True and res["output"] == "en lista"


# ------------------------------------------------------------ paso 2: confirmar
def test_confirmar_envia_propuesta_y_devuelve_reserva(base_url):
    res = enviar_al_agente(f"{base_url}/agente-reservas", "s1", "Confirmo", True, 5, PROPUESTA)
    enviado = _N8nSimulado.recibidas[-1]
    assert enviado["confirmado"] is True
    assert enviado["propuesta"] == PROPUESTA
    assert res["ok"] is True
    assert res["reserva"]["codigo"] == "RES-20301204-57"


def test_rechazo_no_se_trata_como_reserva(base_url):
    otra = dict(PROPUESTA, hora="20:00")
    res = enviar_al_agente(f"{base_url}/agente-reservas", "s1", "Confirmo", True, 5, otra)
    assert res["ok"] is True                      # n8n respondió bien...
    assert res["reserva"] is None                 # ...pero NO hay reserva: es un rechazo
    assert "ya tiene una reserva" in res["output"]


def test_reserva_sin_codigo_no_cuenta():
    res = armar_resultado({}, 200, {"output": "x", "reserva": {"nombre": "Ana"}})
    assert res["reserva"] is None


# ------------------------------------------------------------ errores
def test_404_explica_que_falta_publicar(base_url):
    res = enviar_al_agente(f"{base_url}/no-publicado", "s1", "x", False, 5)
    assert res["ok"] is False and "publicado" in res["error"]


def test_404_en_webhook_test(base_url):
    url = base_url.replace("/webhook", "/webhook-test") + "/no-publicado"
    res = enviar_al_agente(url, "s1", "x", False, 5)
    assert "/webhook-test/" in res["error"]


def test_500_remite_a_executions(base_url):
    res = enviar_al_agente(f"{base_url}/roto", "s1", "x", False, 5)
    assert res["ok"] is False and "Executions" in res["error"]


def test_200_sin_output_incumple_contrato(base_url):
    res = enviar_al_agente(f"{base_url}/sin-output", "s1", "x", False, 5)
    assert res["ok"] is False and "contrato" in res["error"]


def test_sin_conexion_no_lanza_excepcion():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto_libre = s.getsockname()[1]
    res = enviar_al_agente(f"http://localhost:{puerto_libre}/webhook/x", "s1", "x", False, 2)
    assert res["ok"] is False
    assert "localhost" in res["error"] and res["propuesta"] is None and res["reserva"] is None
