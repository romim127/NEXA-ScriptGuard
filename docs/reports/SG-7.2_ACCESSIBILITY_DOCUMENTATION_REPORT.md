# SG-7.2 — Accesibilidad y preparación documental

Base: `5ca171a9fb36d41227884f2d14e07da76fe8f3ff`. Rama: `feat/accessibility-documentation-readiness`. Versión: `0.5.0a1`.

## Resumen y alcance

La GUI React local, la demo estática, la ruta heredada `/legacy` y el HTML exportado se revisaron con datos sintéticos. Se corrigieron el acceso por teclado, la navegación por secciones, la semántica del HTML y la contención del código en las superficies heredadas. Se incorporaron guías bilingües y un procedimiento manual. La aceptación humana, especialmente con tecnologías de asistencia, sigue pendiente. Esta fase no emite una declaración de conformidad WCAG.

Se contrastó el estándar NGI-STD-003 en el [commit corporativo de referencia](https://github.com/romim127/NEXA-Infinity/blob/6bedae123115552125c7d76f82501edf82bc141b/docs/governance/NGI-STD-003_UI_NAVIGATION_ACCESSIBILITY_STANDARD.md), incorporado en `b308f893cd07b4a878cc0e9e3fa8edeb29703127`, y la [recomendación WCAG 2.2](https://www.w3.org/TR/WCAG22/). Inspección de código y semántica, capturas del navegador, pruebas Playwright y axe-core 4.14.1 como dependencia de desarrollo. Las observaciones visuales documentan lo visible en capturas. Las secuencias automatizadas de interacción no sustituyen la revisión manual.

## Hallazgos y correcciones

| Hallazgo en la base | Corrección y comprobación |
| --- | --- |
| La navegación React carecía de un atajo al contenido y los destinos de sección no recibían foco explícito | Enlace de salto, destinos enfocables, orden de secciones coherente y compensación del aviso fijo de la demo |
| Las áreas de evidencia de /legacy y HTML carecían de acceso directo por teclado o ajustaban líneas | Bloques nativos enfocados con teclado, nombre accesible, espacios preservados y scroll horizontal dentro del bloque |
| /legacy desbordaba 58 px a 320 px con espaciado aumentado durante la auditoría | Ajuste de mínimos y envoltura de texto fuera de los bloques de código |
| Marcado de idioma incompleto, jerarquía HTML irregular y algunos desplegables compactos | Idioma de fragmentos fijos en inglés, título/encabezados semánticos y altura mínima de los desplegables auditados |

El archivo canónico del escudo Infinity se contrastó con la base mediante Git. La GUI moderna, la demo y los exportadores conservan el modelo de datos, especialmente JSON y SARIF. Los límites existentes de PY‑004 permanecen documentados y WASM sigue experimental.

## NGI-STD-003

| ID | Requisito y superficie | Método y evidencia | Resultado | Limitación y acción | Final |
| --- | --- | --- | --- | --- | --- |
| UX-001 | Scroll vertical, dashboard e informes | Playwright y capturas, 220 hallazgos y navegación al último | Acceso a contenido inferior | — | PASS |
| UX-002 | Scroll horizontal contenido, código | SG-UI-001 y prueba del HTML | Líneas conservadas y cambio de scrollLeft | — | PASS |
| UX-003 | Teclado, puntero y táctil | Tab, Shift+Tab, Enter, clic y gesto emulado | Rutas ejercitadas | Probar dispositivo táctil real | PARTIAL |
| UX-004 | Reflow responsive | Seis ventanas, cuatro superficies | Sin desbordamiento de página en pruebas señaladas abajo | Revisión humana de todas las transiciones | PARTIAL |
| UX-005 | Evitar foco oculto y recorte | Destino bajo aviso fijo, reflow | Destino principal visible | Revisar todos los estados y escenarios de foco | PARTIAL |
| UX-006 | Orientación, secciones, hallazgos y ubicaciones | Enlace de salto, destinos, filtros y referencias SITA | Destinos verificables reciben acción | — | PASS |
| UX-007 | Identidad de producto | Diff Git del escudo y capturas | SVG idéntico en el repositorio | Aceptación visual | PASS |
| UX-008 | Severidad independiente del color | Texto y ubicación en interfaces e informe | Etiquetas de severidad presentes | — | PASS |
| UX-009 | Estados operativos comprensibles | Selección, error, informe y modo demo | Controles y mensajes visibles | Anuncios en lector | PARTIAL |
| UX-010 | WCAG 2.2 A/AA | Matriz de abajo | Auditoría parcial | Cerrar comprobaciones humanas | PARTIAL |
| UX-011 | Flujo local y demo separados | Playwright con selección local y demo sin API | Local analiza por acción, demo ofrece reporte sintético | — | PASS |
| UX-012 | Evidencia automatizada y revisión manual | Suites, capturas y guía | Evidencia automatizada disponible | Aceptación de revisión humana pendiente | PARTIAL |

## WCAG 2.2 A y AA

Los estados corresponden al alcance ensayado. El contraste mínimo aplicable es 4.5:1 para texto normal y 3:1 para texto grande y componentes gráficos pertinentes.

| Criterio | Evidencia | Estado |
| --- | --- | --- |
| 1.1.1 | Alternativa del escudo y texto de botones e iconografía representativa | PASS |
| 1.3.1, 1.3.2, 1.3.3 | Encabezados, regiones, controles nativos, orden y etiquetas textuales en casos ensayados | PASS |
| 1.3.4 | Pruebas de ventanas verticales y horizontales, alcance limitado | PARTIAL |
| 1.3.5 | Campos de análisis y filtro, sin captura de datos personales predefinidos | NOT APPLICABLE |
| 1.4.1 | Severidad, estado y acciones tienen texto visible | PASS |
| 1.4.2 | Sin audio automático | NOT APPLICABLE |
| 1.4.3, 1.4.11 | axe sin infracciones automáticas. Fondos compuestos y estados de controles requieren comprobación manual de contraste | PARTIAL |
| 1.4.4, 1.4.10, 1.4.12 | Reflow y espaciado ampliado en vistas representativas, consultar tabla | PARTIAL |
| 1.4.5 | Escudo y marca son identidad visual, contenido operativo se presenta como texto | PASS |
| 1.4.13 | Inventario de casos de contenido activado por hover o foco completo pendiente | NOT TESTED |
| 2.1.1, 2.1.2 | Saltos, tabulación, activación y desplazamiento por teclado en casos auditados | PASS |
| 2.1.4 | Sin atajos globales de carácter único implementados | NOT APPLICABLE |
| 2.2.1, 2.2.2, 2.3.1 | Sin actividad con cuenta regresiva, contenido autorrefrescante visual ni destellos en las vistas probadas | NOT APPLICABLE |
| 2.4.1, 2.4.2, 2.4.3, 2.4.4, 2.4.6 | Salto al contenido, títulos, orden de foco, enlaces y etiquetas en rutas auditadas | PASS |
| 2.4.5 | Vías para llegar a secciones en conjunto de pantallas limitado | PARTIAL |
| 2.4.7, 2.4.11 | Foco y compensación del banner en casos representativos. Falta inspección de todos los controles | PARTIAL |
| 2.5.1, 2.5.2, 2.5.3 | Controles nativos, objetivo accesible y gesto simple en casos recorridos. Falta prueba manual completa de cancelación | PARTIAL |
| 2.5.4, 2.5.7 | Controles sin activación por movimiento ni operación exclusiva por arrastre. Scroll nativo del navegador | NOT APPLICABLE |
| 2.5.8 | Altura mínima de desplegables revisados, inventario global pendiente | PARTIAL |
| 3.1.1 | Idioma base en cada documento | PASS |
| 3.1.2 | Marcado de fragmentos fijos en inglés. Texto técnico del motor y del archivo pueden mezclar idiomas | PARTIAL |
| 3.2.1, 3.2.2, 3.2.3, 3.2.4 | Cambios por acción explícita en selector, navegación y filtros ensayados | PASS |
| 3.2.6 | Ayuda distribuida en documentación, no hay mecanismo de ayuda repetido en las pantallas revisadas | NOT APPLICABLE |
| 3.3.1, 3.3.2, 3.3.3 | Instrucción del selector y error por codificación comprobados, otros errores pendientes de revisión manual | PARTIAL |
| 3.3.4, 3.3.7, 3.3.8 | Sin transacciones, introducción repetida de información ni autenticación interactiva de usuario | NOT APPLICABLE |
| 4.1.2, 4.1.3 | Roles y estados nativos y mensajes dinámicos expuestos. Anuncio efectivo con lector pendiente | PARTIAL |
| 1.2.1–1.2.5 | Sin medios audiovisuales distribuidos en las superficies evaluadas | NOT APPLICABLE |

WCAG 2.2 retiró el antiguo criterio 4.1.1. Se mantiene la comprobación de movimiento reducido en la guía de aceptación humana, sin atribuirle un resultado todavía.

## Responsive, automatización y aceptación funcional

| Ventana CSS | React local | Demo | /legacy | HTML |
| --- | --- | --- | --- | --- |
| 320×800 | Sin overflow de página | Sin overflow de página | Sin overflow de página | Sin overflow de página |
| 360×800 | PASS | PASS | PASS | PASS |
| 390×844 | PASS | PASS | PASS | PASS |
| 768×1024 | PASS | PASS | PASS | PASS |
| 1366×768 | PASS | PASS | PASS | PASS |
| 1920×1080 | PASS | PASS | PASS | PASS |

PASS en la tabla significa `documentElement.scrollWidth <= clientWidth` en las vistas sintéticas probadas. Los bloques largos conservan su scroll independiente. En SG-UI-001, el bloque de código local a 390 px midió 6071 px de contenido y 315 px visibles, y el desplazamiento cambió de 0 a 38 px. El gesto táctil emulado alcanzó 242 px. El renderizado de 220 hallazgos se observó alrededor de 600 ms desde selección hasta visibilidad en una ejecución local. Esa muestra incluye análisis y render y no representa un benchmark.

Zoom real en Chromium 159, en un perfil temporal, mediante `chrome.tabs.setZoom` y comprobación de `getZoom` y `devicePixelRatio`. Los valores son `scrollWidth/clientWidth` en píxeles CSS. El escenario local y /legacy se midió antes de seleccionar archivo, y el HTML fue el reporte sintético.

| Zoom | React local | Demo | /legacy | HTML |
| --- | --- | --- | --- | --- |
| 200 % | 623/631 | 623/631 | 631/631 | 631/631 |
| 400 % | 311/315 | 311/315 | 315/315 | 315/315 |

Las pruebas de espaciado ampliado en 320 px verificaron la ausencia de desbordamiento del documento, sin sustituir la inspección visual de texto recortado. Fuentes de la medición de zoom: [Chromium Tabs API](https://developer.chrome.com/docs/extensions/reference/api/tabs#method-setZoom) y [Playwright](https://playwright.dev/docs/chrome-extensions).

Se revisaron los estados de carga, vacío, error, selección y resultados según las rutas ejercitadas. Se probaron cadenas HTML/JavaScript como texto, Unicode, evidencia multilínea, filtros, navegación por referencia, redacción y exportaciones. NVDA, Narrador y Orca quedaron **NOT TESTED**. El [procedimiento manual reproducible](../user/ACCESSIBILITY.md) cubre lector, teclado, tacto y contraste.

| # | Criterio | Evidencia de regresión |
| --- | --- | --- |
| 1 | RUN abre la aplicación | Suite de launcher y aceptación del paquete en CI |
| 2 | Escudo original | Diff del archivo canónico respecto a la base |
| 3 | Selector funciona | Input file nativo, Playwright y selección sintética |
| 4 | Seleccionar no analiza | Estado previo, Playwright |
| 5 | Analizar mediante acción explícita | GUI local y API loopback |
| 6 | Severidad, ubicación y evidencia | Hallazgos Bash/Python y tarjetas |
| 7 | Scroll vertical y horizontal | SITA, informes extensos y SG-UI-001 |
| 8 | JSON, HTML y SARIF | Descargas Playwright y comparación de demo |
| 9 | Segundo análisis Bash/Python | Misma sesión en Playwright |
| 10 | SITA y referencias | Rangos exactos, líneas y ubicaciones no disponibles |
| 11 | Contenido analizado sin ejecutar | Fixture de no ejecución y prueba de escape HTML |

Pruebas locales de Python con `.venv`: 106 ejecutadas, 2 omitidas, resultado OK. Procedencia: 10 exitosas. Rust: 6 exitosas, rustfmt y Clippy correctos. Vitest: 10 exitosas. Playwright: 9 exitosas en Edge, incluida la prueba opcional con archivo sintético. Typecheck y ESLint correctos. npm y pip-audit reportaron cero vulnerabilidades y Gitleaks no encontró filtraciones en el historial. La instalación temporal del wheel en Windows pasó el smoke test de RUN, Bash y Python, exportaciones y cierre controlado. La regresión cubre los once criterios de la tabla.

Dos compilaciones independientes de `5fd70a1301ee6484ac1bde6ad5bce66e19b052b9` produjeron manifiestos idénticos en Windows. La inspección verificó 37 entradas del wheel, 46 del sdist y 8 archivos de la demo. Se validaron cuatro SBOM CycloneDX 1.5. La matriz de instalación independiente Linux, Windows y macOS con Python 3.10 y 3.12 se ejecuta en el [PR #9](https://github.com/romim127/NEXA-ScriptGuard/pull/9/checks). La procedencia posmerge de la base, incluyendo la verificación independiente de las nueve firmas, está en [SG-7.1](SG-7.1_PACKAGING_PROVENANCE_REPORT.md).

axe no informó infracciones en local vacío, local con resultados, SITA expandido, demo, /legacy y HTML. La regla `color-contrast` quedó incompleta en las seis vistas. Los conteos de reglas aprobadas fueron 26, 33, 33, 33, 26 y 23, respectivamente.

## Evidencia visual

| Superficie | Escritorio | Móvil |
| --- | --- | --- |
| Local | [1366](sg-7.2/local-1366.png) | [390](sg-7.2/local-390.png) |
| Demo | [1366](sg-7.2/demo-1366.png) | [390](sg-7.2/demo-390.png) |
| /legacy | [1366](sg-7.2/legacy-1366.png) | [390](sg-7.2/legacy-390.png) |
| HTML | [1366](sg-7.2/html-1366.png) | [390](sg-7.2/html-390.png) |

Las capturas usan datos sintéticos. Los tamaños corresponden al viewport y las capturas de la tabla son de página completa. La misma pulsación inicial de Tab en la demo móvil enfoca «Resumen» en el [artefacto de la base](sg-7.2/demo-keyboard-before.png) y «Saltar al contenido» en [la versión corregida](sg-7.2/demo-keyboard-after.png).

## Documentación y siguiente fase

[Guía bilingüe de usuario](../user/USER_GUIDE.md), [instalación y desarrollo](../development/SETUP.md), [seguridad](../../SECURITY.md), [arquitectura](../architecture/MASTER_ARCHITECTURE.md) y [trazabilidad](../requirements/REQUIREMENTS_TRACEABILITY.md). Para considerar SG-7.3, revisar capturas, confirmar la matriz en uso real con tecnología de asistencia y registrar aceptación humana de los riesgos residuales de foco, contraste, movimiento y entrada táctil.
