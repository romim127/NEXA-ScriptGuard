# Functional requirements

Status labels: **implemented** means present in the current repository;
**partial** means bounded or heuristic; **not implemented** means not
available.

| Requirement | Status | Notes |
|---|---|---|
| Analyze Bash and Python source without executing it | Implemented | Tree-sitter Bash and Python `ast` |
| Select `.sh` or `.py` in the local GUI | Implemented | Other extensions rejected |
| Show findings, severity, location, evidence, and recommendations | Implemented | Evidence is shared/redacted by default |
| Report complete versus incomplete analysis | Implemented | Reaching a known limit is not a clean result |
| Export JSON, HTML, and SARIF | Implemented | GUI uses browser downloads; browser collision behavior is external |
| Use optional Rust helper with a versioned JSON protocol | Implemented, limited | Rust capability subset is documented |
| Analyze installer binaries or execute scripts | Not implemented | Deliberately outside current scope |
| Provide hosted Vercel analysis | Not implemented | Evaluation only; no deployment or endpoint |
| Launch the local GUI from any working directory | Implemented | Platform launchers and an explicitly installed `RUN` command. [NGI-STD-002](../governance/NGI-STD-002_LOCAL_APPLICATION_LAUNCH_STANDARD.md) |
| Serve a keyboard-accessible frontend in the Python distribution | Implemented | React and NextGenAI UI. Packaged assets serve locally without a second server. |

Rule coverage and semantics are documented in
[`../RULES.md`](../RULES.md) and
[`../ARCHITECTURE.md`](../ARCHITECTURE.md).

Phase 5 adds finding filters, search, sorting, collapsible evidence, navigation to locations, file summary and engine metadata. Export continues to include the complete current report. [Parity matrix](../development/PHASE_5_PARITY.md)

SITA-01 requiere recursos, límites, relaciones y dimensiones CIA trazables a evidencia. SITA-02 requiere navegar sus referencias en el dashboard moderno. [Contrato](../architecture/SITA.md).

## SG-FSCA-CIE-002

- FSCA-002.1. Convertir coordenadas exactas entre bytes originales, puntos de código, líneas lógicas, UTF-8, UTF-16, Python AST y Tree-sitter. Rechazar coordenadas sin correspondencia exacta.
- FSCA-002.2. Distinguir decodificación, soporte del códec por la herramienta y por el lenguaje, disponibilidad de tokenización/parser y cobertura medida.
- CIE-002.1. Observar puntos de código y propiedades oficiales, comparar las cuatro formas de normalización y comprobar el anidamiento bidi por rango léxico.
- CIE-002.2. Mantener agregada la salida pública, incluso con fuentes válidas que contienen información sensible.

## SG-FSCA-CIE-003

- CIE-003.1. Calcular `internalSkeleton` de UTS #39 revisión 30 sobre datos Unicode 16.0.0 íntegros.
- CIE-003.2. Distinguir identidad NFKC de Python de similitud contextual, sin aplicar reglas Python a Bash.
- CIE-003.3. Mantener privado el contenido de las grafías y las formas derivadas. Retener rangos y procedencia suficientes para revisión interna.
