# Development setup

## Windows PowerShell

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install ".[test]"
python -m nexa_scriptguard.gui
```

The GUI binds only to loopback. Keep the process running while using the
browser tab it opens. The console shows the base address. `Ctrl+C` stops it.
The optional helper is built with:

```powershell
cargo build --manifest-path rust\nexa-scriptguard-helper\Cargo.toml
```

## Linux and macOS

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ".[test]"
python -m nexa_scriptguard.gui
```

## Instalación desde wheel / Installing from a wheel

ES: Usá un wheel de procedencia conocida. Compará su SHA-256 con
`SHA256SUMS` y verificá la attestation cuando esté disponible. Usá un
entorno virtual nuevo para evitar reemplazar una instalación operativa.
La matriz verificó Windows x64, Linux x64 y macOS arm64 con Python 3.10
y 3.12. También se comprobó Windows x64 con Python 3.14.3 de forma local.

EN: Use a wheel of known provenance. Compare its SHA-256 with
`SHA256SUMS` and verify its attestation when available. Use a new virtual
environment to preserve an existing installation. CI verified Windows x64,
Linux x64 and macOS arm64 on Python 3.10 and 3.12. Windows x64 with Python
3.14.3 was also tested locally.

```text
python -m venv .venv
python -m pip hash /path/to/nexa_scriptguard-0.5.0a1-py3-none-any.whl
# Activate the new environment, then use its Python:
python -m pip install /path/to/nexa_scriptguard-0.5.0a1-py3-none-any.whl
RUN scriptguard
```

ES: También podés usar `pipx install /ruta/al/wheel.whl` en una instalación
explícita. Revisá el PATH por colisiones con RUN. El wheel trae los
recursos web compilados. Node.js y Cargo se usan durante el desarrollo;
para usar el helper Rust se necesita un ejecutable compatible y de confianza.

EN: Alternatively, explicitly install with `pipx install /path/to/wheel.whl`.
Check PATH for RUN collisions. The wheel contains compiled web assets.
Node.js and Cargo are development tools. The optional Rust helper requires
a compatible trusted executable.

[Evidencia de instalación y procedencia](../reports/SG-7.1_PACKAGING_PROVENANCE_REPORT.md)

## Arranque habitual

Después de instalar las dependencias, ejecutá `run-windows.bat` en CMD o
`.\run-windows.bat` en PowerShell. En Bash usá `./run-linux.sh` o
`bash ./run-linux.sh`. Desde otro directorio indicá la ruta completa al
lanzador. Los lanzadores priorizan el `.venv` del repositorio y aceptan un
entorno virtual activo compatible cuando falta ese intérprete. Los argumentos
se reenvían a la GUI. Usá una ruta absoluta para el helper Rust cuando
arranques desde otro directorio.

Mantené la terminal abierta durante el uso. La GUI verifica por HTTP la interfaz,
sus recursos y la sesión antes de abrir el navegador predeterminado. La
terminal muestra la dirección base, el paquete y el intérprete usados. Cada
instancia usa un puerto propio en `127.0.0.1` y entrega la sesión al navegador.
Si falla la apertura, corregí el navegador predeterminado y volvé a ejecutar
el comando.
Presioná Ctrl+C para cerrar. Si CMD pregunta si debe terminar el archivo por
lotes, confirmá el cierre.

## Instalar `RUN` para usarlo desde cualquier directorio

Con pipx instalado, ejecutá `pipx install .` desde la raíz del repositorio.
Usá `pipx environment --value PIPX_BIN_DIR` para consultar la ubicación del
comando. Podés ejecutarlo por ruta absoluta, o elegir `pipx ensurepath` para
agregar el directorio al PATH de tu usuario. Abrí otra terminal después de ese
cambio, verificá con `RUN --help` y ejecutá `RUN scriptguard` para iniciar.
`RUN` sin argumentos sigue funcionando. En CMD usá
`where RUN`, en PowerShell `Get-Command RUN`, y en Bash `command -v RUN` si
hay otro programa con ese nombre.

La instalación puede descargar dependencias. El arranque y el análisis
funcionan offline una vez instalado el proyecto. Para actualizar desde el
repositorio, ejecutá `pipx reinstall nexa-scriptguard`. Para retirar el comando,
ejecutá `pipx uninstall nexa-scriptguard`.
[Configuración de PATH de pipx](https://pipx.pypa.io/latest/how-to/configure-paths.html)

## Desarrollo del frontend

Con Node.js 24, desde la raíz, ejecutá `npm ci`, `npm run typecheck`,
`npm run lint`, `npm test` y `npm run build`. El bundle se genera en
`nexa_scriptguard/gui_assets/modern` y se versiona junto con su fuente.
Iniciá Python con el lanzador habitual para probarlo. Las instalaciones con
bundle funcionan sin Node.js ni servidor Vite. Para comparar la GUI anterior,
abrí `/legacy` en la misma pestaña de sesión.
