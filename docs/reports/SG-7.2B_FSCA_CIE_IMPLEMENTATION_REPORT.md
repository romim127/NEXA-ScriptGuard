# SG-7.2B — FSCA y CIE

## Base e integración

La base es `5ca171a9fb36d41227884f2d14e07da76fe8f3ff`. El PR #9 de SG-7.2 estaba en borrador y el árbol estaba limpio. El trabajo vive en la rama `feat/source-character-intelligence` en un worktree independiente. La integración futura del panel React depende de reconciliar la navegación aprobada en SG-7.2. SG-7.1 registró la attestation de nueve subjects del candidato correspondiente a la base.

## Incremento A — implementación inicial

```sh
nexa-scriptguard ./synthetic.py --inspect-source
```

La CLI reutiliza `ingestion.read_source` y el límite predeterminado de 5 MiB. `source_inspection.py` recibe el objeto inmutable adquirido y calcula longitud, SHA-256, cero bytes, BOM y un estado de codificación. La validación usa decodificación estricta, BOM en UTF-8/16/32 y declaraciones Python resueltas por `tokenize.detect_encoding`. ASCII, UTF-8, ISO-8859-1 y CP1252 forman el conjunto de códecs de declaración mapeados. Si un archivo sin declaración ni BOM falla al decodificar como UTF-8, el inspector no resuelve su codificación mediante una conjetura entre códecs heredados. [PEP 263](https://peps.python.org/pep-0263/)

Los intervalos semiabiertos se vinculan al tamaño y SHA-256 del objeto. Las tres coberturas publicadas distinguen lectura, inspección binaria y decodificación estricta. La unión descuenta solapamientos y el objeto vacío tiene denominador no aplicable. El BOM permanece inspeccionado y se registra por separado del contenido textual decodificado. El mapeo interno calcula offset original, línea, columna de puntos de código y columnas UTF-8 y UTF-16. Se rechazan posiciones sobre un objeto sin decodificación verificada. El costo de una consulta de posición es lineal en la longitud del prefijo.

El límite de memoria es estimado y el plazo de tiempo se comprueba entre operaciones. La decodificación de una llamada individual de la biblioteca estándar no es interrumpible. La salida es metadato fijo, sin rutas, declaraciones textuales, caracteres, contenido hexadecimal o representaciones de secretos. El código de salida 3 señala que la inspección no obtuvo una decodificación válida o completa. El análisis normal y sus informes existentes conservan su contrato y rutas de ejecución.

## Principios y trazabilidad

| Capacidad | Estado | Evidencia o dependencia |
| --- | --- | --- |
| Cobertura por técnica sin puntuación agregada | VALIDATED | Pruebas de intervalos y CLI |
| Identidad de representación, integridad de evidencia, diversidad lingüística | APPROVED_PRINCIPLE | Mapeo inmutable y ausencia de un veredicto de maliciosidad a partir de la codificación |
| Adquisición por bloques, truncamiento estructural y regiones concatenadas | PLANNED | El primer incremento reutiliza el snapshot acotado y las verificaciones de metadatos existentes |
| CIE, conteo de Script, Script Extensions, controles bidi y default ignorables | VALIDATED | UCD 16.0.0 y pruebas sintéticas de propiedades y recursos alterados |
| Grafemas, normalización, balance bidi y presentación de evidencia por carácter | PLANNED | Requieren vectores específicos, contexto y un contrato que aplique redacción antes de exponer detalles |
| Comparación contextual, IDNA, URLs, nombres y transformaciones | PLANNED | Requieren versión normativa fijada y límites de candidatos y expansiones |
| Contexto Python y Bash, evidencia y SITA | PLANNED | Requiere vincular los rangos a origen y regla sin modificar los esquemas vigentes |
| React, demo, Academy y exportaciones | PLANNED | Requiere integrar SG-7.2 y aprobar cualquier ampliación contractual incompatible |

## Incremento B — propiedades Unicode

`nexa-scriptguard ./synthetic.py --inspect-source --unicode-summary` imprime
conteos de puntos de código, Script por etiqueta ISO 15924, controles bidi y
caracteres default ignorable. El motor resuelve Script Extensions por punto de
código. Los conteos no se convierten en hallazgos ni describen balance, orden
visual o intención. Un límite de tiempo genera un resumen parcial explícito.
El reporte agrega propiedades sin publicar puntos de código ni caracteres de
la entrada. La implementación consulta solo el snapshot incluido y no mezcla
sus propiedades con la versión de `unicodedata` del intérprete.

El snapshot `UCD-16.0.0` fue publicado el 10 de septiembre de 2024 y se adquirió
el 30 de noviembre de 2026. Se compararon los cinco archivos descargados con
sus entradas del ZIP oficial `UCD.zip`, SHA-256
`c86dd81f2b14a43b0cc064aa5f89aa7241386801e35c59c7984e579832634eb2`.
El manifiesto de digests por recurso está en `unicode_properties.py`.
La redistribución incluye Unicode License V3 en el wheel y sdist.
La inspección de artefactos compara los archivos empaquetados byte a byte
contra el Git de origen y CycloneDX lista los archivos con SHA-256.
[UCD 16.0.0](https://www.unicode.org/Public/16.0.0/ucd/) ·
[Licencia Unicode](https://www.unicode.org/license.txt)

Quedan pendientes la normalización, la segmentación, la interpretación
contextual de bidi y los mecanismos de UTS #39. La comparación de identidades
deberá fijar una revisión y validar sus vectores antes de habilitar hallazgos.
[UTS #39](https://www.unicode.org/reports/tr39/)
