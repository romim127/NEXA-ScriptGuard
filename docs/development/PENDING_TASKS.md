# Tareas pendientes

- Mantener la verificación de descargas y de consumidores SARIF como parte del control de futuras publicaciones. El [informe de consolidación](../reports/NEXA_SCRIPTGUARD_CONSOLIDATION_REPORT.md) registra el resultado del candidato.
- Evaluar el prototipo de procesamiento en navegador y la compatibilidad de dependencias nativas antes de habilitar un servicio real. Ver el [ADR de Vercel](../decisions/ADR-0003-VERCEL-EVALUATION.md).
- Evaluar el retiro de `/legacy` en una revisión posterior.
- Validar NextGenAI UI 0.2.0 con otro producto antes de publicar la biblioteca. El consumidor sintético cubre la reutilización interna.
- Publicar la demo con conexión autorizada y realizar una auditoría integral de accesibilidad.

SITA mantiene pendientes los rangos exactos en evidencia multilineal y fuera de contexto, las ubicaciones de propagación y la cobertura de dominios reservados. [Límites](../architecture/SITA.md).

Fase 7 mantiene pendientes la revisión de accesibilidad y guías (7.2),
la validación y autorización del alojamiento (7.3) y la aceptación de
una primera prerelease (7.4). Las attestations del candidato se
verificarán desde un contexto de `main` autorizado.

Tras SG-7.1-HARDEN quedan pendientes la emisión efectiva de la procedencia,
la migración de pines de Actions con metadatos Node 20 y el lock con
hashes de herramientas de distribución por entorno.
## Seguimiento de SG-7.2

- Completar aceptación humana con lector de pantalla, navegación táctil real y revisión de contraste y foco en todos los estados aplicables. Usar [el procedimiento de aceptación](../user/ACCESSIBILITY.md).
- Registrar los resultados de la revisión humana antes de emitir una declaración de conformidad o aprobar la preparación para publicación.
