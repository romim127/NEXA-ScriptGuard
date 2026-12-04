# Contratos de módulos

| Módulo | Entrada y salida | Dependencias, errores y límites |
|---|---|---|
| `gui.py` y `gui_assets/` | Archivo seleccionado y token local → informe y descargas | Loopback, tamaño y concurrencia acotados. Rechaza solicitudes inválidas y exportaciones con ID obsoleto. |
| `frontend/src/services/api.ts` | `POST /analyze` envía bytes del archivo con `Content-Type: application/octet-stream`, `X-Nexa-Filename` codificado y token. Devuelve reporte JSON e ID en `X-Nexa-Result`. | Valida contenido, campos y estado de respuesta. Usa el mismo origen y rechaza redirecciones. |
| Cliente de exportación | `GET /export/{json,html,sarif}` envía token e ID del resultado. Recibe bytes y MIME del formato. | Python verifica sesión, resultado vigente y tamaño. El navegador gestiona nombre y destino. |
| `packages/nextgenai-ui` | Props tipadas, nodos React y eventos de usuario → componentes accesibles. | Presentación reutilizable sin acceso directo a archivos, red ni motores. |
| `cli.py` y `__main__.py` | Ruta, opciones y destinos → terminal, archivos y código de salida | Ingestión y reportes compartidos. Falla explícitamente ante colisión y error de publicación. |
| `ingestion.py`, `limits.py` | Ruta o bytes → snapshot con hash y presupuestos | Valida lectura regular y bytes. Rechaza entradas fuera de los límites. |
| `analysis.py` | Snapshot y extensión → resultado común | Despacha `.sh` y `.py`. Gramática, plazo cooperativo y límites de evidencia pueden producir un resultado incompleto. |
| `parser.py`, `rules.py`, `bash.json`, `contextual.py`, `dataflow.py`, `compat.py`, `legacy.py` | Bash → nodos, hallazgos y correlaciones | Tree-sitter y catálogo Bash. La compatibilidad heurística se identifica como incompleta. |
| `python_analysis.py`, `python_rules.json` | Python → hallazgos PY-001 a PY-008 | AST estándar, resolución conservadora y límite de nodos. La versión del intérprete determina la gramática. |
| `rust_bridge.py`, helper Rust | Snapshot Bash → JSON auxiliar versionado | Ejecutable de confianza, stdin acotado, timeout y validación de protocolo. |
| `model.py`, `classification.py`, `redaction.py` | Hallazgos → informe ordenado y evidencia compartible | Identificadores estables, límites de evidencia y redacción heurística. |
| `reports.py` | Informe → JSON, HTML, SARIF o terminal | Validación estructural, escape de contenido y límite de salida según el punto de entrada. |

Consultar [contratos de reportes](REPORTING_CONTRACTS.md) y [garantías de archivos y límites](../ARCHITECTURE.md).

El explorador React usa campos existentes de reporte (`file`, `lines`) y hallazgo (`engine`). Filtra y ordena en memoria sin modificar el reporte exportado. El consumidor estático usa props públicas de `@nextgenai/ui` y reportes precomputados, sin invocar el servicio local.

El atributo `data-max-input-bytes` del HTML local anuncia el límite vigente
para validar la selección en ambas GUI. El límite sigue bajo control de
Python y se comprueba también en `POST /analyze`.

El contrato opcional de impacto 1.0 por hallazgo y sus límites se especifican en [SITA](SITA.md).

## Contrato interno de coordenadas FSCA

`SourceInspection.coordinates` construye un índice bajo demanda a partir del snapshot original con decodificación estricta. Los offsets originales y los índices de puntos de código tienen base cero. La línea lógica tiene base uno y las columnas base cero en puntos de código, bytes UTF-8 o unidades UTF-16. CR, LF y CRLF delimitan líneas lógicas. CRLF cuenta como una sola frontera y su posición intermedia solo se conserva como offset y frontera de puntos de código. El fin de archivo es una frontera válida. El BOM está fuera del texto decodificado y el índice cero señala el primer byte posterior al BOM.

Python AST usa líneas lógicas y bytes UTF-8 aun para entradas declaradas en otro códec. Tree-sitter usa filas desde cero, LF como único salto y columnas en bytes originales, incluido un posible BOM en la primera fila. Los adaptadores rechazan columnas interiores de secuencias multibyte, unidades de un par sustituto, posiciones dentro del BOM y columnas fuera de la línea solicitada. La disponibilidad de un parser, el éxito de decodificación y la cobertura efectiva son estados separados.

El contexto léxico entrega rangos originales de clases seleccionadas. Python usa `tokenize` y Bash usa el árbol Tree-sitter. Un resultado completo significa recorrido conforme al presupuesto, y no una validación de toda la gramática ni cobertura de reglas. La revisión bidi se limita a una región léxica y registra cierres ausentes, implícitos o sin apertura. No simula el orden visual. La comparación Unicode devuelve igualdad para cada forma y registra la versión de Unicode de Python. Las propiedades Script, Bidi_Control y Default_Ignorable provienen por separado del snapshot empaquetado.

## Identidad contextual privada (SG-FSCA-CIE-003)

`analyze_source_identity` verifica que los bytes y su SHA-256 coincidan con el snapshot. Las observaciones retienen rangos originales semiabiertos, clase léxica y offset del ámbito. Los registros devueltos no contienen grafías, identidades normalizadas ni skeletons. Los offsets se resuelven con el índice FSCA; una frontera imprecisa deja el resultado incompleto.

Python compara asignaciones directas del módulo y funciones reconocibles. Cada destino `ast.Name` se recupera en su grafía original y se verifica contra el identificador NFKC del AST de la versión de Python en ejecución. Los ámbitos que contienen directivas `global` o `nonlocal` quedan sin resolver. Bash compara nombres de variable ASCII por separado de comandos y alias estáticos. La identidad Bash conserva la grafía original. El alcance Bash es el documento y no representa resolución de símbolos, orden de ejecución ni expansión.

Se comparan candidatos con la misma identidad o el mismo `internalSkeleton` dentro de su grupo. Una igualdad de skeleton indica posible confusión contextual, sin evaluar apariencia visual ni intención. La señal de mezcla usa la intersección de Script Extensions sin Common, Inherited ni Unknown. Es orientativa y no implementa todos los conjuntos aumentados ni perfiles de UTS #39. Los resultados soportan presupuestos de entrada, memoria estimada, cantidad, longitud, pares y plazo.

## Evidencia CIE y asociación SITA (SG-FSCA-CIE-004)

El modo interno optativo `analyze(..., _include_identity_evidence=True)` adjunta metadatos mediante `AnalysisReport.identity_evidence`. El sobre privado conserva cobertura, contextos sin resolver y limitaciones. Sus observaciones reutilizan `Location` y agregan SHA-256 del objeto, rangos de bytes semiabiertos, clase léxica, ámbito, fuente y versión Unicode, técnica, precisión y estado de redacción. Los identificadores SHA-256 se calculan sobre metadatos canónicos, ordenan los rangos y desduplican relaciones repetidas. El campo no forma parte de `to_dict()`.

La asociación reutiliza una referencia de destino SITA ya producida por una regla independiente. Exige ubicación exacta, coincidencia del texto visible con el rango original y evidencia de una superficie y un límite de confianza en la misma referencia. Se omite si la evidencia visible está truncada o las convenciones de líneas pueden divergir. La asociación describe coincidencia de evidencia; no atribuye causalidad, ejecución, impacto CIA ni severidad.

## Consulta privada de evidencia CIE (SG-FSCA-CIE-005)

`query_identity_evidence` opera dentro de un consumidor de confianza que ya obtuvo autorización para un objeto. El SHA-256 provisto por ese consumidor debe coincidir con el informe, la inspección y el registro privado. El SHA-256 delimita el objeto consultado y no sustituye autenticación. La consulta acepta un identificador de evidencia retenida, no rangos libres. Revalida fronteras y ubicación antes de producir una vista. Si no puede verificarlas, entrega el estado `unavailable` sin anclas ni corroboración.

La vista separa observaciones, inferencias y referencias SITA. La disponibilidad es independiente de la cobertura. La colisión semántica demostrada es una observación. La diferencia visual queda en `not_assessed` hasta contar con evidencia visual. Las propiedades Unicode se limitan a presencia de controles bidi e ignorables por defecto por ancla, sin secuencias ni posiciones de caracteres individuales.

Toda ancla se considera potencialmente confidencial. Se reemplaza por el mismo marcador fijo antes de producir texto, hexadecimal, binario o escapes Unicode. Esas vistas representan el marcador y no tienen correspondencia de píxel o carácter con la evidencia. Los controles, invisibles y contenido activo del origen quedan retenidos. El contrato contiene texto y metadatos, nunca HTML ni capacidad de resaltado del marcador. No se exponen grafías, skeletons, rutas ni contenido derivado del origen.
