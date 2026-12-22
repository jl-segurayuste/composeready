# Cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); versiones según
[SemVer](https://semver.org/lang/es/). Cada versión publicada tiene su etiqueta `vX.Y.Z` y su
release en GitHub; desde la 0.1.4, también su paquete en PyPI. Las versiones anteriores a la
0.1.2 no tienen etiqueta: se publicaron solo en la rama principal.

## [Sin publicar]

### Añadido
- Check `file`: avisa si falta un `env_file`, o el fichero de un `secret` o `config` que usa el servicio.
- Rangos de puertos (`8080-8090:80-90`), IP concreta (`127.0.0.1:8080:80`, que antes se comprobaba en
  todas las IP) y dos servicios del compose que publican el mismo puerto.
- `--json`: resultado para otras herramientas.

### Corregido
- Un fichero vacío o que no es un compose salía como «listo». Ahora sale con código 2.
- Un puerto fuera de rango (`99999:80`) o un tipo inesperado terminaban con una traza de Python.
- Un puerto con una conexión recién cerrada (TIME_WAIT) contaba como ocupado.
- `$$` se trata como un `$` literal, igual que en Compose.

### Seguridad
- Los nombres y textos de ficheros ajenos se escapan al mostrarlos: podían llevar secuencias que
  borran líneas de la terminal y esconder un hallazgo.

### Interno
- CI: comprobación de tipos con mypy y cobertura mínima en todos los jobs de tests.

## [0.1.4] — 2026-12-02

### Añadido
- Publicado en PyPI: `pipx install composeready` o `pip install composeready`.
- Política de seguridad (`SECURITY.md`) con aviso privado de vulnerabilidades.

### Interno
- Licencia declarada en formato SPDX y CI con Python 3.15.
- El CI mide la cobertura de tests (ramas incluidas) y exige un mínimo; permisos mínimos del token.

## [0.1.3] — 2026-11-30

### Añadido
- Opción `--version`.

## [0.1.2] — 2026-11-30

### Añadido
- Captura de la salida en el README.
- GPU solicitada con `gpus:` y con dispositivos CDI.

### Corregido
- Los ficheros de compose se buscan en el mismo orden que `docker compose`.
- Un YAML inválido sale con código 2 y un mensaje, sin traza de Python.

## 0.1.1 — 2026-11-04

### Corregido
- Los puertos con variables (`"${WEB_PORT:-8080}:80"`) no se comprobaban: el `-` del valor por
  defecto parecía un rango.
- Las variables se leen también del `.env` de la carpeta del proyecto, como hace
  `docker compose`; antes se comprobaba el valor por defecto en vez del real.
- `${VAR:-x}` usa `x` también con la variable vacía; `${VAR-x}`, solo si no existe.

## 0.1.0 — 2026-08-25

### Añadido
- Primera versión: comprueba si el host cumple lo que un `docker-compose.yml` da por hecho
  (rutas de bind-mount, puertos libres, GPU y runtime de NVIDIA) antes de `docker compose up`.

[Sin publicar]: https://github.com/jl-segurayuste/composeready/compare/v0.1.4...HEAD
[0.1.4]: https://github.com/jl-segurayuste/composeready/releases/tag/v0.1.4
[0.1.3]: https://github.com/jl-segurayuste/composeready/releases/tag/v0.1.3
[0.1.2]: https://github.com/jl-segurayuste/composeready/releases/tag/v0.1.2
