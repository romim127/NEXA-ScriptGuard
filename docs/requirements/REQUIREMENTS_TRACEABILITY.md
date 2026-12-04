# Trazabilidad de requisitos

| Requisito | Módulos o reglas | Evidencia y criterio |
|---|---|---|
| Analizar Bash y Python como datos | `analysis`, `parser`, `rules`, `python_analysis` y PY-001 a PY-008 | `test_parser.py`, `test_python_analysis.py`, `test_analysis_core.py`. Reglas y estado de análisis verificables. |
| Ingestión segura y límites | `ingestion`, `limits`, `gui` | `test_ingestion.py`, `test_gui.py`. Rechazo acotado y visibilidad de análisis incompleto. |
| Modelo, compatibilidad y privacidad | `model`, `classification`, `redaction`, `reports` | `test_report_schemas.py`, `test_redaction.py`. Formatos válidos, evidencia sensible redactada y HTML escapado. |
| Exportar desde GUI y CLI | `reports`, `cli`, `frontend/src/services/api.ts` | `test_cli.py`, `test_gui.py` y descargas físicas en Playwright. Los destinos CLI se publican sin reemplazo. |
| Helper opcional | `rust_bridge`, `src/main.rs` | `test_rust_bridge.py`, `cargo test` y matriz Rust. |
| Reproducibilidad y compatibilidad | `pyproject.toml`, `Cargo.lock`, `.github/workflows` | Suites de [CI y pruebas](../development/TESTING.md) asociadas al SHA evaluado. |
| Arranque local estable | Lanzadores, `RUN`, `gui.main` | `test_launch.py`. Inicio desde otro directorio, navegador, loopback, puertos independientes y cierre. |
| Interfaz tipada, reutilizable y offline | `frontend`, `packages/nextgenai-ui`, bundle Python | Typecheck, ESLint, Vitest, auditoría npm y Playwright con instalación pipx. Se prueba navegación, scroll, estados, evidencia no confiable, análisis y exportación. |
| UX-002 · SG-UI-001 | `CodeBlock`, `EvidenceViewer`, `AnalysisFinding` | Líneas de código íntegras y scroll horizontal independiente con teclado y tacto, sin desbordamiento de página. [Verificación en cinco viewports](../development/TESTING.md#sg-ui-001--desplazamiento-de-código-y-evidencia) |

Ver [criterios de aceptación](ACCEPTANCE_CRITERIA.md), [requisitos funcionales](FUNCTIONAL_REQUIREMENTS.md) y [no funcionales](NONFUNCTIONAL_REQUIREMENTS.md).

Fase 5 verifica equivalencia de campos, límites, teclado y descargas en [la matriz de paridad](../development/PHASE_5_PARITY.md). Las anclas `helpUri` del catálogo se cubren en `test_report_schemas.py`. El consumidor independiente se valida con Playwright.

SITA-01 a SITA-03 se trazan a `tests/test_impact.py`, `tests/test_report_schemas.py` y `frontend/tests/e2e/local.spec.ts`. [Matriz](../architecture/SITA.md#matriz-de-reglas).

NGI-STD-003 tiene como fuente normativa el repositorio NEXA-Infinity.
Se consultó el árbol corporativo `6bedae123115552125c7d76f82501edf82bc141b`;
el último commit del archivo fue `b308f893cd07b4a878cc0e9e3fa8edeb29703127`.
UX-002 sigue trazado a SG-UI-001. La evaluación integral UX/WCAG pertenece
a SG-7.2. [Estándar corporativo](https://github.com/romim127/NEXA-Infinity/blob/6bedae123115552125c7d76f82501edf82bc141b/docs/governance/NGI-STD-003_UI_NAVIGATION_ACCESSIBILITY_STANDARD.md)

SG-7.1-HARDEN-001 se traza a la comprobación del contexto, metadatos y
manifiesto en `tools/distribution/provenance.py`. HARDEN-002 se traza
a los hashes de Gitleaks y CycloneDX y al inventario de herramientas.
[Informe](../reports/SG-7.1_PACKAGING_PROVENANCE_REPORT.md#sg-71-harden-001--procedencia-de-builds-confiables)

## SG-FSCA-CIE-002

| Requisito | Contrato y prueba |
| --- | --- |
| FSCA-002.1 | `source_coordinates.py`, pruebas de ida y vuelta y conexión con nodos AST y Tree-sitter reales |
| FSCA-002.2 | `SourceInspection`, pruebas de declaraciones Python y UTF-16 decodificable sin contexto Bash |
| CIE-002.1 | `character_context.py`, pruebas de equivalencia canónica, compatibilidad, contexto y bidi |
| CIE-002.2 | Pruebas de CLI con dos procesos, rutas ausentes y representaciones alternativas |

[Informe SG-7.2B](../reports/SG-7.2B_FSCA_CIE_IMPLEMENTATION_REPORT.md).

## SG-FSCA-CIE-003

| Requisito | Validación |
| --- | --- |
| CIE-003.1 | `confusables.py`, entradas MA oficiales, comparaciones multicaracter y vectores de normalización |
| CIE-003.2 | `source_identity.py`, colisiones AST, aislamiento de ámbitos, variables, comandos y alias Bash |
| CIE-003.3 | `test_source_identity.py`, contraste de offsets, evidencia sin grafías, reproducibilidad y budgets |
| Distribución | Inspección de wheel y sdist, inventario CycloneDX y prueba de tablas desde la instalación independiente |

## SG-FSCA-CIE-004

| Requisito | Evidencia |
| --- | --- |
| Metadatos y rangos exactos | `identity_evidence.py`, offsets multibyte, SHA e identificador determinista |
| Corroboración independiente | `test_identity_evidence.py`, destino SITA exacto, destino ajeno y evidencia truncada |
| Privacidad y contratos | `test_identity_evidence.py`, JSON y HTML idénticos y SARIF válido e idéntico con el adaptador activado |

## SG-FSCA-CIE-005

| Requisito | Validación |
| --- | --- |
| Consulta privada con ámbito de objeto | `query_identity_evidence` y pruebas de SHA ajeno, registro ausente y frontera multibyte inválida |
| Vistas redactadas antes de transformar | Pruebas con secretos, rutas, HTML, escapes de terminal, bidi e invisibles. Las cuatro representaciones reproducen solo el marcador |
| Estados de presentación y SITA | Pruebas de cobertura parcial, colisión, inferencia, asociación exacta y evidencia truncada |
| Compatibilidad pública | Comparación JSON, HTML y SARIF antes y después de la consulta |
