# Estado de implementación

Bash, Python, CLI, GUI, escudo, exportaciones y helper Rust opcional quedaron integrados en `main` mediante el PR #1, con merge en `74a1c3cc959950c2061d48855b7f69921d7e5ace`. La suite Windows del 25 de noviembre de 2026 ejecutó 85 pruebas, con 84 aprobadas y una omitida por permisos de symlink. Rust aprobó seis pruebas. Los workflows de Python y Rust del PR #1 aprobaron en `950fc352bc58fe412897b302c4043710b161d886`.

El [informe de consolidación](../reports/NEXA_SCRIPTGUARD_CONSOLIDATION_REPORT.md) conserva el historial y las evidencias. Los trabajos abiertos y sus dependencias figuran en [tareas pendientes](PENDING_TASKS.md).

El arranque local dispone de `run-windows.bat`, `run-linux.sh` y `RUN`. Los
tres inician la GUI existente. La suite verifica el lanzador desde un
directorio externo y el manejo de apertura y cierre en Windows, Linux y macOS.
En Linux también verifica dos procesos simultáneos, el traspaso a un navegador
de prueba y el cierre de ambos puertos por señal.
[NGI-STD-002](../governance/NGI-STD-002_LOCAL_APPLICATION_LAUNCH_STANDARD.md)

Fase 4 aporta React y NextGenAI UI, cliente TypeScript y comprobación de la
rueda mediante pipx. El servidor y los motores mantienen los contratos
existentes. La referencia anterior se sirve en `/legacy`.
[ADR 0004](../decisions/ADR-0004-REACT-LOOPBACK.md)

Fase 5 implementa filtros, búsqueda, orden, evidencia expandible, navegación por línea, metadatos reales del archivo, enlaces SARIF y demo estática. La suite compara React y legacy. El experimento WASM solo mide muestras acotadas de Python y Bash e inspecciona el helper Rust compilado. [Matriz](PHASE_5_PARITY.md) · [ADR 0005](../decisions/ADR-0005-STATIC-DEMO-WASM-PROBE.md)

La rama de Fase 6 integra SITA en el motor Python, el dashboard moderno, el CLI y los reportes sintéticos. [Alcance](../architecture/SITA.md).

La Fase 6 está integrada en `e528887`. SG-7.1 añade la construcción
reproducible del candidato, inventarios y verificación de instalación.
Los resultados y límites del control de procedencia figuran en el
[informe SG-7.1](../reports/SG-7.1_PACKAGING_PROVENANCE_REPORT.md).
## SG-7.2 — Accesibilidad y documentación

La rama de evaluación incorpora regresión axe/Playwright de la GUI local, demo, /legacy e informe HTML. La matriz, las capturas y las comprobaciones pendientes están en el [informe SG-7.2](../reports/SG-7.2_ACCESSIBILITY_DOCUMENTATION_REPORT.md). La aceptación y publicación requieren decisiones humanas independientes.
