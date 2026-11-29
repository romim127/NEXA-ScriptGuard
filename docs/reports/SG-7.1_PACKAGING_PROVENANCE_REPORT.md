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
