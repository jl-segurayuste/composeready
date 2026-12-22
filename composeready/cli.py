from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

import yaml

from . import __version__
from .checks import bind_mounts, files, gpu, ports
from .compose import find_compose_file, iter_services, load_compose, project_env
from .finding import Finding
from .terminal import printable


def run(compose_path: Path, skip: set[str]) -> list[Finding]:
    data = load_compose(compose_path)
    compose_dir = compose_path.parent
    env = project_env(compose_dir)
    findings: list[Finding] = []
    used: dict[int, list[tuple[str, str]]] = {}

    for name, service in iter_services(data):
        if "bind_mount" not in skip:
            findings.extend(bind_mounts.check(name, service, compose_dir, env))
        if "port" not in skip:
            findings.extend(ports.check(name, service, env, used))
        if "file" not in skip:
            findings.extend(files.check(name, service, compose_dir, env, data))
        if "gpu" not in skip:
            findings.extend(gpu.check(name, service))

    return findings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="composeready",
        description=(
            "Comprueba si el host real cumple lo que un docker-compose asume "
            "(rutas de bind-mount, puertos libres, ficheros, GPU) antes de levantarlo."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Fichero compose o directorio que lo contiene (por defecto: directorio actual)",
    )
    parser.add_argument(
        "--skip",
        action="append",
        choices=["bind_mount", "port", "gpu", "file"],
        default=[],
        help="Check a omitir (repetible)",
    )
    parser.add_argument("--json", action="store_true", help="Resultado en JSON, para otras herramientas")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    compose_path = find_compose_file(Path(args.path))
    if compose_path is None:
        print(f"composeready: no se encontró ningún fichero compose en '{args.path}'", file=sys.stderr)
        return 2

    try:
        findings = run(compose_path, set(args.skip))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        # 2 y no 1: 1 significa «el host no cumple»; un compose ilegible es otra cosa.
        print(printable(f"composeready: no se pudo leer {compose_path}: {exc}"), file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps([asdict(f) for f in findings], ensure_ascii=False, indent=2))
        return 1 if findings else 0

    if not findings:
        print(f"composeready: {compose_path} — listo, el host cumple lo que asume.")
        return 0

    for f in findings:
        print(f.format())
    print(f"\n{len(findings)} problema(s) encontrado(s) antes de arrancar.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
