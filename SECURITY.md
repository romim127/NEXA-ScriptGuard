# Política de seguridad

NEXA ScriptGuard es un analizador estático experimental. No constituye una frontera de seguridad, sandbox ni certificación; ningún hallazgo o resultado limpio demuestra por sí solo intención o ausencia de riesgo. El analizador no ejecuta scripts examinados ni comandos de investigación.

## Protección de datos

- Los bytes de entrada se leen bajo un límite y el SHA-256 identifica el contenido leído. No se garantiza una instantánea coherente si otro proceso modifica el archivo concurrentemente.
- Terminal y archivos de reporte aplican redacción best-effort por defecto, pero no pueden reconocer todos los formatos de credenciales. `--include-sensitive-evidence` desactiva la redacción de secretos/rutas; requiere autorización del usuario.
- El SHA-256 permanece disponible en salidas redactadas y puede correlacionarse con un archivo conocido. Las rutas pueden revelar información. Revise permisos y contenido antes de compartir.
- La CLI rechaza destinos existentes. El navegador decide el destino y las colisiones de sus descargas. La escritura de varios formatos por CLI puede quedar incompleta si el proceso se interrumpe.

## Reporte de problemas

No publiques credenciales, datos privados, instaladores o scripts de terceros. Usa GitHub Private Vulnerability Reporting si está habilitado; si no, solicita un canal privado al mantenedor.

## Alcance

Bash usa Tree-sitter y Python usa el AST de su intérprete. Los dos motores
aplican reglas y correlaciones estáticas con cobertura limitada. SITA
describe impacto potencial condicionado a la evidencia. El helper Rust
opcional es un proceso separado de alcance lineal reducido.
`--compat-heuristics`, errores de parseo, límites alcanzados o falta de
parser se informan como análisis incompleto. La demo solo distribuye
reportes precomputados. [Arquitectura](docs/architecture/MASTER_ARCHITECTURE.md) ·
[SITA y PY-004](docs/architecture/SITA.md) · [Guía](docs/user/USER_GUIDE.md)
