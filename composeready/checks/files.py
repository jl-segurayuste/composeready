"""Comprueba que existan los ficheros que el compose lee al arrancar.

`env_file` de cada servicio, y `file:` de los `secrets` y `configs` que usa: si falta uno,
`docker compose up` se para con un error. Un `env_file` con `required: false` puede faltar.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..compose import resolve_env
from ..finding import Finding


def _missing(raw: Any, compose_dir: Path, env: dict[str, str] | None) -> tuple[str, Path] | None:
    if not isinstance(raw, str):
        return None
    source = resolve_env(raw, env)
    path = compose_dir / Path(source).expanduser()
    return None if path.is_file() else (source, path)


def check(
    service_name: str,
    service: dict[str, Any],
    compose_dir: Path,
    env: dict[str, str] | None = None,
    data: dict[str, Any] | None = None,
) -> list[Finding]:
    wanted: list[tuple[str, Any]] = []

    env_files = service.get("env_file")
    for entry in env_files if isinstance(env_files, list) else [env_files]:
        if isinstance(entry, dict):
            if entry.get("required") is False:
                continue
            entry = entry.get("path")
        wanted.append(("env_file", entry))

    for kind in ("secrets", "configs"):
        definitions = (data or {}).get(kind)
        used = service.get(kind)
        if not isinstance(definitions, dict) or not isinstance(used, list):
            continue
        for entry in used:
            name = entry.get("source") if isinstance(entry, dict) else entry
            definition = definitions.get(name) if isinstance(name, str) else None
            if isinstance(definition, dict):
                wanted.append((f"{kind}: {name}", definition.get("file")))

    findings = []
    for what, raw in wanted:
        missing = _missing(raw, compose_dir, env)
        if missing is not None:
            findings.append(
                Finding(
                    check="file",
                    service=service_name,
                    message=f"no existe el fichero '{missing[0]}' ({what})",
                    detail=f"se resolvió a: {missing[1]}",
                )
            )
    return findings
