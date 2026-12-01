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
| Inspector CIE, datos oficiales versionados, grafemas, controles invisibles y bidi | PLANNED | Requieren política de datos, vectores y un contrato de presentación que aplique redacción antes de exponer detalles |
| Comparación contextual, IDNA, URLs, nombres y transformaciones | PLANNED | Requieren versión normativa fijada y límites de candidatos y expansiones |
| Contexto Python y Bash, evidencia y SITA | PLANNED | Requiere vincular los rangos a origen y regla sin modificar los esquemas vigentes |
| React, demo, Academy y exportaciones | PLANNED | Requiere integrar SG-7.2 y aprobar cualquier ampliación contractual incompatible |

Sin datasets ni dependencias nuevas en este incremento. Antes de admitir recursos de Unicode, registrar versión, licencia, hash, compatibilidad y vectores de prueba. La evaluación de UTS #39 deberá fijar una revisión y distinguir las funciones implementadas de una declaración de conformidad. [UTS #39, revisión 34](https://www.unicode.org/reports/tr39/tr39-34.html)
