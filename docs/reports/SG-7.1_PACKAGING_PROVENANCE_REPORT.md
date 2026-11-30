# SG-7.1 · Empaquetado, reproducibilidad y procedencia

Base aprobada `e5288876fa00842fbdc53d7f7fb0cfa6bfd8232b`. Rama
`feat/distribution-provenance`. Se conserva `0.5.0a1` y se reserva
`0.5.0a2` como propuesta. La [auditoría SG-7.0](SG-7.0_PUBLICATION_READINESS_AUDIT.md)
conserva la evidencia previa.

## Cambios

- `pyproject.toml` y `MANIFEST.in` describen el producto, fijan el
  backend y establecen un sdist orientado a construir el paquete. La suite
  y sus fixtures se conservan en Git y se excluyen juntos del sdist.
- Los manifiestos npm y su lock añaden versiones a los workspaces
  privados. El grafo y las versiones resueltas permanecen iguales.
- `tools/distribution/` construye, inspecciona y prueba candidatos y
  genera inventarios verificables. `.gitattributes` fija LF para el
  escudo canónico ya almacenado en Git con LF. Su objeto Git sigue intacto.
- `.gitleaksignore` enumera seis huellas históricas exactas de muestras
  sintéticas usadas en dos pruebas de redacción. El escáner conserva
  cobertura de los demás cambios y aplica redacción completa.
- Los workflows `distribution.yml` y `distribution-provenance.yml`
  separan validación de PR y procedencia de `main`.

## Reproducción y artefactos

En la auditoría SG-7.0 coincidieron el orden y el contenido interno de los
miembros del wheel, y sus permisos ZIP. Diferían seis timestamps ZIP,
catorce timestamps TAR y los timestamps del encabezado gzip. La
distribución candidata toma `SOURCE_DATE_EPOCH` del commit, construye
desde dos `git archive` independientes y normaliza orden, modo,
propietarios y timestamps de TAR y gzip antes de construir el wheel a
partir del sdist normalizado.

Se fijan `build 1.6.1`, setuptools `84.2.1`, wheel `0.48.0` y sus
herramientas directas en `tools/distribution/requirements.txt`.
CI define Ubuntu 24.04, Python 3.12.10 y Node 24.14.1 para el build
canónico. La prueba local usó Windows x64, Python 3.14.3,
pip 25.3, Node 24.14.1 y npm 11.11.0. El lock de npm y el manifiesto
Python definen las entradas. Las dos ejecuciones independientes
demostraron coincidencia dentro del entorno Windows evaluado.

Para repetir desde la raíz, usá un venv de herramientas y directorios de
salida vacíos fuera del checkout.

```text
python -m pip install -r tools/distribution/requirements.txt
python tools/distribution/build.py <salida-1> --commit <sha>
python tools/distribution/build.py <salida-2> --commit <sha>
python tools/distribution/inspect_artifacts.py <salida-1>
python tools/distribution/sbom.py <salida-1> --python <venv-runtime-python>
python tools/distribution/inspect_artifacts.py <salida-1> --refresh-checksums
```

Hashes de las dos ejecuciones locales con fuente
`ff0c74c41d3319e3cd7041c98116fff38dfb60ef`.

| Artefacto | SHA-256 |
| --- | --- |
| Wheel, 37 miembros | `25f4fe6b2628d8f43a86b730fe608daa475e4a73adf86523e69249dc876ff7e1` |
| Sdist, 46 archivos | `fc12ecfcafd7f327f74006a534e47f4f447e6eb82963da1e62a8de698eaae1db` |
| Demo, 8 archivos | `a9297a9055d2bf4bcac9e2f8759b3483abbfa4a75c61ee950391ea4f3366eb52` |
| SOURCE_COMMIT | `625463b606e9ddd20d71dd0baba67aab3e225541b75b343be2dae47769cc0878` |

La comprobación verifica motores, catálogos, SITA, GUI, SVG original,
licencia y entry points. La demo contiene exclusivamente las salidas
sintéticas y sus recursos. Los SBOM se añaden después de comparar los
artefactos reproducibles. El inventario npm conserva UUID y otros
metadatos de generación. `SHA256SUMS` registra el resultado exacto de
cada corrida e incluye los cuatro SBOM.

## Inventario y seguridad

| Inventario | Alcance validado |
| --- | --- |
| Python | Seis paquetes de runtime, tres directos y tres transitivos. Dependencias derivadas de los metadatos instalados y sus marcadores. |
| Frontend distribuido | Cinco componentes incluyendo NextGenAI UI y las cuatro librerías reportadas por Vite. Grafo acotado al bundle. |
| npm desarrollo y build | 274 componentes del lock completo. Los marcadores de npm identifican dependencias de desarrollo, con nodos transitivos y de plataforma. |
| Rust | Helper como raíz y cero dependencias externas en Cargo.lock. |

Los cuatro documentos validaron con CycloneDX 1.5, usando los esquemas
publicados en el commit `c320fc0f0b46873864927d9d5684eea7ba439728`.
`npm audit` y `pip-audit` se aplican a las resoluciones npm y Python,
respectivamente. Los avisos MIT/BSD-2-Clause de Python se revisaron en
SG-7.0. Se verifican la licencia MIT y el aviso de terceros dentro de los
artefactos. Cargo usa `--locked --offline` y CI exige revisión si se
incorpora una dependencia externa.

Los checksums permiten comprobar integridad. El workflow confiable
restringe la generación y verificación de attestations a un push en
`main` del repositorio autorizado. El job de firma recibe el candidato
que pasó los jobs sin escritura, comprueba `SOURCE_COMMIT` y los digests,
y verifica cada firma con `gh attestation verify`, workflow firmante y
SHA fuente. El PR no recibe permisos OIDC ni de escritura. El repositorio
público es elegible, pero la generación y verificación efectiva se
mantienen pendientes del contexto de `main` autorizado.
[Documentación de attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations)

## Pruebas y límites

La prueba `smoke.py` usa un wheel instalado fuera del árbol fuente y
sin Node.js ni Cargo en PATH. Comprueba CLI, `RUN scriptguard`, recursos,
Bash y Python con SITA, tres exportaciones y Ctrl+C controlado.
La prueba local Windows x64 / Python 3.14.3 conserva la evidencia de
SG-7.0 y se repite con el candidato SG-7.1. En CI la matriz cubre Windows,
Linux y macOS con Python 3.10 y 3.12, y registra OS, arquitectura,
intérprete y dependencias. El job Linux intenta una red aislada con solo
loopback cuando `unshare` está disponible. Windows y macOS usan proxies
inactivos, con el alcance más limitado indicado en el log.

| Control local | Resultado |
| --- | --- |
| Python y contratos JSON/SARIF | 104 aprobadas, 2 omitidas por plataforma. |
| Rust | 6 aprobadas. Rustfmt y Clippy pasaron. |
| Typecheck, lint y Vitest | Pasaron. 10 pruebas Vitest aprobadas. |
| Playwright desde el wheel candidato | 7 aprobadas, una omitida por requerir un archivo externo. Se ejecutaron los once criterios funcionales con fixtures sintéticos. |
| Instalación Windows x64 / CPython 3.14.3 | Pasaron `pip check`, los endpoints Bash/Python y las tres exportaciones, recursos y Ctrl+C. |
| SCA y Gitleaks | npm y pip-audit no informaron vulnerabilidades. Gitleaks v8.30.0 completó el escaneo histórico sin coincidencias nuevas tras revisar seis huellas sintéticas. |
| Instalación CI Windows/Linux/macOS | Resultado por job en el PR. Las plataformas se consideran comprobadas solo cuando pasa su instalación independiente. |
| Attestations | Implementadas para `main`. Generación y verificación efectivas pendientes de autorización del contexto de confianza. |

La revisión corporativa de NGI-STD-003 se traza al checkout de
NEXA-Infinity `6bedae123115552125c7d76f82501edf82bc141b` y al commit
del archivo `b308f893cd07b4a878cc0e9e3fa8edeb29703127`. SG-7.2
conserva la evaluación integral de accesibilidad. La semántica del
motor, SITA y PY-004 quedan fuera de los cambios de empaquetado.

## SG-7.1-HARDEN-001 · Procedencia de builds confiables

La validación produce el SHA fuente, el digest del manifiesto y el ID
y digest del artefacto de Actions. Su nombre incluye ejecución e intento.
El firmante limita el contexto a `push` en `refs/heads/main` del repositorio
autorizado, exige que el SHA del contexto, el workflow, el checkout y la
validación coincidan y compara el metadato REST del artefacto con la
ejecución y los valores devueltos por el productor. La descarga selecciona
el ID exacto en la misma ejecución. Un reintento parcial que reutilice un
candidato de otro intento se rechaza. En ese caso se repite la ejecución
completa.

`tools/distribution/provenance.py` exige nueve archivos regulares, ocho
entradas únicas en `SHA256SUMS`, el `SOURCE_COMMIT` exacto y la conformidad
del manifiesto y todos sus digests. Rechaza archivos omitidos, adicionales,
entradas duplicadas y enlaces simbólicos. El manifiesto queda fuera de su
propia lista y se coteja con el digest que entregó el job de validación.

Se comprobó localmente la sintaxis de `gh attestation verify` con GitHub
CLI 2.92.0. El workflow comprueba los flags en su runner antes de firmar
y verifica después cada firma por repositorio, workflow firmante, SHA y
ref. El permiso `actions: read` permite consultar el artefacto. OIDC y
`attestations: write` permanecen limitados al job de procedencia de main.
La emisión y verificación criptográfica reales quedan pendientes de un
merge autorizado. [GitHub CLI](https://cli.github.com/manual/gh_attestation_verify)

## SG-7.1-HARDEN-002 · Dependencias de verificación

- Gitleaks conserva v8.30.0. CI obtiene el archivo Linux x64 oficial,
  coteja su SHA-256 `79a3ab579b53f71efd634f3aaf7e04a0fa0cf206b7ed434638d1547a2470a66e`
  con el valor publicado y extrae solo el ejecutable después de verificarlo.
  El escaneo de historial sigue redactando al 100 % y conserva las seis
  excepciones exactas de fixtures sintéticos. El hash fija los bytes del
  archivo y no verifica quién lo compiló.
- CycloneDX 1.5 mantiene la revisión
  `c320fc0f0b46873864927d9d5684eea7ba439728`. Se verifican los bytes de
  cada esquema antes de parsear JSON. Los prefijos de SHA-256 son
  `067f7824` (BOM), `4f6e2b05` (SPDX) y `8bae002c` (JSF). Los
  digests completos están en `tools/distribution/sbom.py`. Se evaluó
  versionarlos localmente para evitar la dependencia de red. Se conserva
  la descarga fijada por commit y hash. Una incorporación futura debe
  conservar la licencia Apache-2.0 de la distribución del esquema,
  los avisos JSF y revisar la procedencia del esquema auxiliar SPDX.
- Se fijan las dependencias directas de herramientas en
  `tools/distribution/requirements.txt`: build, setuptools, wheel,
  packaging, pyproject-hooks, colorama condicionado a Windows,
  jsonschema, referencing y pip-audit. Los transitivos siguen resueltos
  dinámicamente. Incluyen attrs, jsonschema-specifications y rpds-py en
  validación, y requests, CacheControl, rich, pip-api y
  cyclonedx-python-lib en SCA. CI registra todas las versiones resueltas.
  Un lock con hashes mejora repetibilidad, pero requiere generar y
  mantener resoluciones por entorno, con los wheels nativos pertinentes.
  Queda como refuerzo separado. No cambia ninguna dependencia de runtime.
- CI anotó que los pines de checkout, setup-node, setup-python y
  upload-artifact declaraban Node 20 y el runner los forzó a Node 24.
  download-artifact v4 también declara Node 20 en sus metadatos. El
  build del proyecto ya fija Node 24.14.1. Queda pendiente migrar
  individualmente los pines a versiones que declaren Node 24 y repetir
  la matriz. [Aviso observado](https://github.com/romim127/NEXA-ScriptGuard/actions/runs/46272084422/job/141375027196) ·
  [Retirada de Node 20](https://github.blog/changelog/2026-09-23-node-20-is-no-longer-available-in-github-actions/)

## Regresión HARDEN

`python -m unittest discover -s tools/distribution/tests -v` aprobó
diez casos sintéticos. Se comprobaron el candidato válido, SHA fuente
incorrecto, artefacto alterado, checksum incorrecto, archivo requerido
ausente, archivo inesperado, archivo sin entrada, esquema alterado,
contexto no autorizado y metadatos de otra ejecución. Los casos negativos
utilizaron directorios temporales.

Archivos de la revisión: workflows de distribución y procedencia,
`provenance.py`, `inspect_artifacts.py`, `sbom.py`,
`requirements.txt`, suite `tools/distribution/tests`, informe,
trazabilidad y pendientes. El build canónico publica en el resumen
de su job los digests exactos de la corrida. Los hashes de SG-7.1
anteriores se mantienen como evidencia histórica.

Dos builds locales independientes desde
`a4b682495e40f812a4b6d8ff829f91e7307628fc` obtuvieron estos SHA-256, con
Windows x64, Python 3.14.3 y Node 24.14.1.

| Candidato | SHA-256 |
| --- | --- |
| Wheel | `47d89fa67518e0736c3dd6ee8a590132d380addf1a5d4a7d291ca487541706b4` |
| Sdist | `681e7522545a6a75d6793a282bc702be2ee8295486b27f466c14773ec5efc29b` |
| Demo | `8b64d596600a04d845c27f3636af50002825a01df4381d8701b9607915245018` |
| SOURCE_COMMIT | `20fb567bfd9ea81f6eae95e1589f15944d00a180230b4553559aa51e95fb9ed6` |

Comandos de regresión: `python -m unittest discover -s tests -q` (104
aprobadas, 2 omitidas), `cargo test --locked --offline --all-targets`
(6 aprobadas), `cargo fmt -- --check`, `cargo clippy --locked --offline`,
`npm run typecheck`, `npm run lint` y `npm test` (10 aprobadas). Los
comandos de empaquetado, SBOM e inspección se repitieron con el candidato.
También se cotejó el digest Linux de Gitleaks con el manifiesto oficial
de la release. Los tres esquemas originales pasaron y cada copia con un
byte adicional fue rechazada.

Playwright sobre el wheel independiente obtuvo siete aprobadas y una
omitida por requerir un archivo de aceptación externo. Pasaron los
once criterios funcionales con fixtures sintéticos. `smoke.py` obtuvo
cierre Ctrl+C, Bash, Python, SITA y los tres formatos en Windows x64.
`pip check`, las dos SCA y Gitleaks pasaron. Las SCA informaron cero
vulnerabilidades conocidas para las resoluciones probadas.
## Evidencia posterior al merge

La fuente de esta verificación es `5ca171a9fb36d41227884f2d14e07da76fe8f3ff`. Los resultados históricos anteriores siguen identificados por su propio SHA.

| Workflow posterior al merge | Resultado |
| --- | --- |
| [Python](https://github.com/romim127/NEXA-ScriptGuard/actions/runs/46326356943) | SUCCESS |
| [Rust](https://github.com/romim127/NEXA-ScriptGuard/actions/runs/46326357006) | SUCCESS |
| [Frontend](https://github.com/romim127/NEXA-ScriptGuard/actions/runs/46326356954) | SUCCESS |
| [Distribución y procedencia](https://github.com/romim127/NEXA-ScriptGuard/actions/runs/46326357024) | SUCCESS, ocho trabajos incluidos seis de instalación independiente |

El [job attest](https://github.com/romim127/NEXA-ScriptGuard/actions/runs/46326357024/job/141546584514) registró GitHub CLI 2.105.0, validación de metadatos, validación del candidato y verificación individual exitosa de nueve subjects con certificado Public Good Sigstore. La ejecución registró una [attestation](https://github.com/romim127/NEXA-ScriptGuard/attestations/73818093) y una entrada en [Rekor](https://search.sigstore.dev?logIndex=4185848799).

| Evidencia verificada localmente | SHA-256 |
| --- | --- |
| Archivo del artefacto 15336485744 | `69ddc40f95600d923552b04b268ca6da4c9f02933fdabe9882322c5e82895073` |
| Manifiesto SHA256SUMS del candidato | `50975a41b6d84b7e3b5df1bb128726c1b5c61a84cedd40d48893839ff7935bb2` |

Se descargó el artefacto en un entorno temporal y se verificaron el inventario, `SOURCE_COMMIT` y los digests del candidato. La verificación criptográfica se repitió de manera independiente sobre los nueve archivos con GitHub CLI 2.105.0. Se recuperaron los bundles públicos por digest desde la API de GitHub y las raíces de confianza con `gh attestation trusted-root`. La consulta inicial del emisor devolvió un error. Indicar explícitamente la raíz con `--custom-trusted-root` permitió verificar todos los archivos.

El comando `gh attestation verify` se ejecutó por archivo con `--bundle`, `--custom-trusted-root`, `--repo romim127/NEXA-ScriptGuard`, `--signer-workflow romim127/NEXA-ScriptGuard/.github/workflows/distribution-provenance.yml`, `--source-digest 5ca171a9fb36d41227884f2d14e07da76fe8f3ff` y `--source-ref refs/heads/main`. El resultado JSON de la CLI confirmó el nombre y SHA-256 de cada subject. Los nueve archivos aprobaron. La comprobación del candidato se limitó a leer archivos y verificar metadatos, digests y firmas.
