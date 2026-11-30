# Guía de usuario / User guide

## Inicio rápido · Español

NEXA ScriptGuard examina estáticamente archivos Bash (`.sh`) y Python
(`.py`). Lee el código sin ejecutar ni importar el archivo. La demo
identificada con **DEMO MODE — SYNTHETIC DATA** usa reportes precomputados.

1. Prepará un entorno según [Instalación](../development/SETUP.md) y ejecutá
   `RUN scriptguard`. Mantené abierta la terminal del servidor local.
2. Elegí un archivo. Confirmá el nombre y el lenguaje. La selección queda
   pendiente hasta pulsar **Analizar archivo**.
3. Revisá el resumen y si el análisis quedó completo o incompleto. Abrí
   **Limitaciones del análisis** para conocer las restricciones.
4. En **Hallazgos**, buscá o filtrá por criticidad y regla. Usá el índice
   de ubicaciones para ir a una tarjeta. Abrí la evidencia y los detalles
   de SITA cuando necesites revisar la conclusión.
5. Descargá [JSON, HTML o SARIF](#exportaciones--exports) en **Exportaciones**.
   Podés elegir otro archivo y analizarlo en la misma instancia. Guardá
   el reporte anterior primero si necesitás conservarlo.
6. Presioná **Ctrl+C** en la terminal que inició el servidor para detenerlo.

## Hallazgos e impacto · Español

El ID identifica la regla. La criticidad prioriza la revisión y la
confianza expresa cuán directa es la evidencia. Línea y columna ubican
la coincidencia. La correlación vincula señales cuando el motor puede
sustentarla. La evidencia y la recomendación ayudan a revisar el contexto.
Una señal puede ser un falso positivo. El análisis también puede omitir
problemas. Revisá el reporte y sus limitaciones antes de tomar decisiones.

SITA relaciona recursos y operaciones con límites de confianza. Describe
efectos potenciales sobre confidencialidad, integridad y disponibilidad
(CIA), condiciones, confianza y cobertura. Una conclusión estática
describe lo que podría ocurrir bajo ciertas condiciones. La aplicación
no observó la ejecución ni sus efectos. Ausencia de SITA, procedencia sin
cobertura, límite de recursos y cobertura parcial tienen avisos distintos.
Una referencia exacta resalta un fragmento. Una referencia de línea lleva
el foco sin resaltarlo. Las ubicaciones sin destino verificable explican
la limitación. [Alcance y límites de PY-004](../architecture/SITA.md).

## Quick start · English

NEXA ScriptGuard statically examines Bash (`.sh`) and Python (`.py`)
files. It reads the code without running or importing the file.
The demo labeled **DEMO MODE — SYNTHETIC DATA** uses precomputed reports.

1. Set up the environment using the [installation instructions](../development/SETUP.md)
   and run `RUN scriptguard`. Keep the server terminal open.
2. Choose a file and check its name and language. Select **Analizar archivo**
   to start analysis explicitly.
3. Check the summary and whether analysis is complete. Expand
   **Limitaciones del análisis** for the constraints.
4. Under **Hallazgos**, search or filter by severity and rule. Use the
   location index to jump to a finding. Expand the evidence and SITA
   details to review its conclusion.
5. Download JSON, HTML or SARIF from **Exportaciones**. You can analyze
   another file in the same session. Save your earlier report first if needed.
6. Press **Ctrl+C** in the server terminal to stop the service.

## Findings and impact · English

A rule ID identifies the detection. Severity helps prioritize review and
confidence reflects the strength of its evidence. Line and column locate
the match. Correlation links signals where supported. Review the evidence
and recommendation in context. The analyzer can produce false positives
and miss issues. Use human review even when the report has zero findings.

SITA connects system resources and operations to trust boundaries. It
reports potential effects on confidentiality, integrity and availability
(CIA), conditions, confidence and coverage. It draws static conclusions
about possible effects and does not observe runtime outcomes. Historical
reports, unsupported sources, resource limits and partial coverage have
different messages. Exact references highlight evidence. A line-only
reference moves focus without highlighting. Unverifiable locations show
their limitations without an action. [Coverage, including PY-004](../architecture/SITA.md).

## Exportaciones / Exports

| Formato | ES | EN |
| --- | --- | --- |
| JSON 1.0 | Datos estructurados y analizables por herramientas. El campo SITA puede faltar en informes anteriores. | Structured data for tools. Earlier reports may omit SITA. |
| HTML | Reporte legible sin dependencias externas. Los bloques de código tienen foco y scroll independiente. | Standalone browser report. Code blocks support focus and independent scrolling. |
| SARIF 2.1.0 | Interoperabilidad con consumidores SARIF. SITA se conserva en propiedades de extensión. | Interoperability with SARIF consumers. SITA is preserved in extension properties. |

ES: Los filtros afectan la vista. La descarga utiliza el reporte completo.
El SHA-256 de origen identifica los bytes analizados y puede correlacionarse
con un archivo conocido. La redacción heurística reduce exposición, pero
el reporte puede conservar datos sensibles. Revisá antes de compartir.

EN: Filters change the view. Downloads contain the full report. The
source SHA-256 identifies analyzed bytes and can be correlated with a known
file. Heuristic redaction reduces exposure and may leave sensitive data.
Review exports before sharing. [Contratos / Contracts](../architecture/REPORTING_CONTRACTS.md)

## Diagnóstico / Troubleshooting

| Síntoma | ES | EN |
| --- | --- | --- |
| RUN no reconocido | Verificá la resolución con `Get-Command RUN` o `command -v RUN`; usá el ejecutable instalado por ruta absoluta si el PATH tiene otra entrada. | Check command resolution. Use the installed executable by absolute path if PATH resolves another entry. |
| Python o recursos incorrectos | Comprobá en consola el paquete y el intérprete. Usá la instalación con los bundles incluidos. | Check the package and interpreter printed by the launcher. Use an installation that includes the bundles. |
| Navegador o puerto | Verificá el navegador predeterminado, la dirección base y que el servidor siga activo. Si se detuvo, reiniciá y usá la pestaña que abre el lanzador. | Confirm the default browser, base address and server status. If the server stopped, restart it and use the tab opened by the launcher. |
| Sesión o exportación vencida | Volvé a analizar en la instancia activa. Solo se conserva el último resultado. | Analyze again in the active instance. Only the latest result is retained. |
| Archivo inválido | Revisá extensión, tamaño y codificación. Para Bash se requiere UTF-8. Para Python se respeta la detección de codificación del parser. | Check extension, size and encoding. Bash requires UTF-8. Python uses the parser’s encoding detection. |
| Error o análisis incompleto | Leé el aviso y las limitaciones. Cerrá con Ctrl+C si necesitás iniciar una sesión nueva. | Read the error and limitations. Stop with Ctrl+C if a new session is needed. |

## Privacidad / Privacy

ES: La GUI escucha en `127.0.0.1`, con un puerto dinámico y un token por
sesión. La consola muestra la dirección base. El lanzador entrega la
sesión al navegador. El análisis y las exportaciones ocurren en el equipo.
La demo carece de carga de archivos. La instalación y el desarrollo pueden
descargar dependencias. Consultá [seguridad](../../SECURITY.md) y el
[modelo de seguridad](../architecture/SECURITY_MODEL.md).

EN: The GUI listens on `127.0.0.1` with a dynamic port and per-session token.
The console shows the base address. The launcher hands the session to the
browser. Analysis and exports remain local. The demo has no upload flow.
Installation and development may download dependencies. See
[security](../../SECURITY.md) and the [security model](../architecture/SECURITY_MODEL.md).
