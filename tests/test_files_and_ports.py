import json
import socket

import pytest

from composeready.checks import ports
from composeready.cli import main


@pytest.fixture
def busy():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        yield s.getsockname()[1]


def run(tmp_path, text, *args):
    (tmp_path / "compose.yaml").write_text(text)
    return main([str(tmp_path), *args])


@pytest.mark.parametrize("text", ["", "hola", "[1, 2]", "services:", "volumes: {a: }", "a: " + "[" * 5000])
def test_lo_que_no_es_un_compose_no_sale_listo(tmp_path, text):
    assert run(tmp_path, text) == 2


@pytest.mark.parametrize("service", ["{devices: 3}", "{ports: 80}", "{env_file: 3}", "{volumes: {a: b}}", "{secrets: x}"])
def test_tipos_inesperados_no_lo_rompen(tmp_path, service):
    assert run(tmp_path, f"services: {{a: {service}}}") == 0


def test_puerto_fuera_de_rango(tmp_path, capsys):
    assert run(tmp_path, 'services: {a: {ports: ["99999:80"]}}') == 1
    assert "no es válido" in capsys.readouterr().out


def test_ip_concreta(busy):
    assert ports.check("a", {"ports": [f"127.0.0.1:{busy}:80"]})
    assert ports.check("a", {"ports": [f"{busy}:80"]})
    assert not ports.check("a", {"ports": [f"127.0.0.2:{busy}:80"]})
    assert "no es de este host" in ports.check("a", {"ports": ["203.0.113.9:18080:80"]})[0].message


def test_rangos(busy):
    assert len(ports.check("a", {"ports": [f"{busy}-{busy + 1}:80-81"]})) >= 1
    assert ports.published_ports({"ports": ["8080-8082:80-82", {"published": "9000-9001", "target": 80}]}) == [
        ("", 8080), ("", 8081), ("", 8082)]


def test_mismo_puerto_en_dos_servicios(tmp_path, capsys):
    with socket.socket() as s:
        s.bind(("", 0))
        free = s.getsockname()[1]
    text = "services: {a: {ports: ['%s:80']}, b: {ports: ['127.0.0.1:%s:80']}}"
    assert run(tmp_path, text % (free, free)) == 1
    assert "también lo publica el servicio 'a'" in capsys.readouterr().out
    assert run(tmp_path, text.replace("'%s:80'", "'127.0.0.2:%s:80'") % (free, free)) == 0


def test_ficheros_que_faltan(tmp_path, capsys):
    text = """
services:
  a:
    env_file: [no.env, {path: quiza.env, required: false}]
    secrets: [clave, {source: otra}]
secrets:
  clave: {file: ./clave.txt}
  otra: {environment: OTRA}
"""
    assert run(tmp_path, text, "--json") == 1
    assert len(json.loads(capsys.readouterr().out)) == 2
    (tmp_path / "no.env").touch()
    (tmp_path / "clave.txt").touch()
    assert run(tmp_path, text) == 0
    (tmp_path / "no.env").unlink()
    assert run(tmp_path, text, "--skip", "file") == 0


def test_dolar_doble_es_literal():
    from composeready.compose import resolve_env

    assert resolve_env("$$HOME ${X:-1}", {"HOME": "/root"}) == "$HOME 1"
