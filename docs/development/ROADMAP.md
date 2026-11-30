# Hoja de ruta de desarrollo

La [hoja de ruta histórica](../ROADMAP.md) conserva las fases y sus antecedentes. El incremento actual consolida Bash y Python con verificación de exportaciones y trazabilidad de publicación. Los incrementos siguientes consideran paridad de motores en navegador, demostración con datos sintéticos, nuevos lenguajes y asistencia de modelos locales. La evolución web tiene sus propias condiciones de aceptación en el [ADR de Vercel](../decisions/ADR-0003-VERCEL-EVALUATION.md).

La Fase 4 adopta React, TypeScript y Vite y conserva los lanzadores y `RUN`.
El próximo incremento de NextGenAI UI evaluará un segundo consumidor y la
evolución de la referencia anterior. [ADR 0004](../decisions/ADR-0004-REACT-LOOPBACK.md)

La Fase 5 implementa exploración de hallazgos, mejoras SARIF y un consumidor independiente sintético. La evolución posterior contempla revisar accesibilidad y el adaptador para análisis en el navegador.

Fase 6 incorpora SITA en el dashboard moderno y exportaciones. La [matriz de alcance](../architecture/SITA.md) documenta límites y espacios reservados.

## Fase 7 · Preparación de publicación y distribución

- **7.0** [Auditoría de preparación](../reports/SG-7.0_PUBLICATION_READINESS_AUDIT.md).
- **7.1** Empaquetado, reproducibilidad, inventario y procedencia.
- **7.2** Auditoría de accesibilidad y actualización documental.
- **7.3** Preparación y publicación web con autorización específica.
- **7.4** Candidato de distribución y aceptación humana.

La versión permanece en `0.5.0a1`. `0.5.0a2` es una propuesta de
prerelease pendiente de aprobación.
