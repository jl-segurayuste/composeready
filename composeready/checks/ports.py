"""Comprueba que los puertos publicados estén libres en el host.

Solo TCP — UDP no se puede comprobar de forma fiable con un simple bind
(muchos servicios UDP no mantienen el socket abierto entre paquetes).
También avisa si dos servicios del mismo compose publican el mismo puerto.
"""

from __future__ import annotations

import errno
import re
import socket
from typing import Any

from ..compose import resolve_env
from ..finding import Finding

_ANY = {"", "0.0.0.0", "::", "*"}
_PORTS = re.compile(r"(\d+)(?:-(\d+))?")


def _expand(text: str) -> range | None:
    """«8080» u «8080-8090»; None si no es un puerto o un rango."""
    match = _PORTS.fullmatch(text)
    if match is None:
        return None
    first = int(match[1])
    return range(first, int(match[2] or first) + 1)


def _short_form(entry: str) -> tuple[str, range] | None:
    """(IP, puertos del host) de `[IP:]HOST:CONTENEDOR`; None si no se publica un puerto fijo."""
    host, sep, _container = entry.split("/")[0].rpartition(":")
    if not sep:
        return None  # solo puerto de contenedor: Docker elige uno libre
    ip, _sep, published = host.rpartition(":")
    ports = _expand(published)
    return None if ports is None else (ip.strip("[]"), ports)


def _port_problem(ip: str, port: int) -> str | None:
    """Por qué no se podría publicar el puerto; None si está libre o no se pudo determinar."""
    if not 1 <= port <= 65535:
        return f"el puerto {port} no es válido (de 1 a 65535)"
    address = "0.0.0.0" if ip in _ANY else ip
    family = socket.AF_INET6 if ":" in address else socket.AF_INET
    where = f"{port}/tcp" if ip in _ANY else f"{port}/tcp ({ip})"
    try:
        with socket.socket(family, socket.SOCK_STREAM) as sock:
            # Como hace Docker: sin esto, una conexión recién cerrada (TIME_WAIT) contaba como ocupado
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind((address, port))
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            return f"el puerto {where} ya está ocupado en este host"
        if exc.errno == errno.EADDRNOTAVAIL:
            return f"la IP {ip} no es de este host, no se puede publicar ahí el puerto {port}"
    return None


def published_ports(service: dict[str, Any], env: dict[str, str] | None = None) -> list[tuple[str, int]]:
    """(IP, puerto) TCP que publica el servicio."""
    ports = service.get("ports")
    found: list[tuple[str, int]] = []
    for entry in ports if isinstance(ports, list) else []:
        parsed: tuple[str, range] | None = None
        if isinstance(entry, str):
            # "${WEB_PORT:-8080}:80": hay que resolver antes de buscar rangos, por el "-"
            entry = resolve_env(entry, env)
            if not entry.endswith("/udp"):
                parsed = _short_form(entry)
        elif isinstance(entry, dict) and entry.get("protocol", "tcp") == "tcp":
            expanded = _expand(resolve_env(str(entry.get("published")), env))
            if expanded is not None:
                parsed = (resolve_env(str(entry.get("host_ip") or ""), env), expanded)
                target = entry.get("target")
                if len(expanded) > 1 and isinstance(target, int):
                    continue  # un puerto de contenedor y un rango: Docker coge uno libre del rango
        if parsed is not None and len(parsed[1]) <= 65535:
            found.extend((parsed[0], port) for port in parsed[1])
    return found


def check(
    service_name: str,
    service: dict[str, Any],
    env: dict[str, str] | None = None,
    used: dict[int, list[tuple[str, str]]] | None = None,
) -> list[Finding]:
    """`used`: puertos ya vistos en otros servicios del compose, para detectar choques entre ellos."""
    findings: list[Finding] = []
    for ip, port in published_ports(service, env):
        problem = _port_problem(ip, port)
        detail = "algo (otro contenedor, otro servicio) ya lo tiene enlazado"
        if problem is not None and "ocupado" not in problem:
            detail = "docker compose fallará al arrancar el servicio"
        if problem is None and used is not None:
            for other_ip, other in used.get(port, []):
                if ip == other_ip or ip in _ANY or other_ip in _ANY:
                    problem = f"el puerto {port}/tcp también lo publica el servicio '{other}'"
                    detail = "los dos no pueden arrancar a la vez (salvo que sean de perfiles distintos)"
                    break
        if used is not None:
            used.setdefault(port, []).append((ip, service_name))
        if problem is not None:
            findings.append(Finding(check="port", service=service_name, message=problem, detail=detail))
    return findings
