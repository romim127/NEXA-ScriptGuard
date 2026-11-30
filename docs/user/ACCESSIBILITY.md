# Accesibilidad / Accessibility

## Español

Usá Tab para llegar a **Saltar al contenido**, a la navegación, al selector
de archivos y a los controles. Enter abre enlaces y destinos. Enter o
Espacio activan controles nativos cuando corresponda. Shift+Tab recorre
el orden inverso. El foco se delinea en cyan. Al llegar a un bloque de
código largo, las flechas permiten el scroll horizontal de ese bloque.
El resto del informe usa scroll vertical. SITA distingue un fragmento
resaltable, una ubicación de línea y una referencia sin destino verificable.

El producto permite el zoom del navegador. Los viewports de reflow, el
resultado de zoom real y la cobertura de movimiento reducido se registran
en el [informe SG-7.2](../reports/SG-7.2_ACCESSIBILITY_DOCUMENTATION_REPORT.md).
Los resultados de axe y Playwright cubren escenarios definidos.

## English

Use Tab to reach **Saltar al contenido** (Skip to content), navigation,
the file picker and other controls. Enter follows links. Enter or Space
operates native controls as appropriate. Shift+Tab navigates backward.
Focus has a cyan outline. Use arrow keys to scroll a focused long code
block horizontally. The report itself scrolls vertically. SITA
distinguishes an exact range, a line location and an unverifiable location.

Browser zoom remains enabled. See the [SG-7.2 report](../reports/SG-7.2_ACCESSIBILITY_DOCUMENTATION_REPORT.md)
for measured reflow, real zoom and reduced-motion evidence. axe and
Playwright check defined scenarios.

## Aceptación manual / Manual acceptance

1. Usá un archivo sintético. En Windows con NVDA o Linux con Orca, verificá
   título, idioma, encabezados y regiones al navegar. / Use a synthetic
   file and check title, language, headings and landmarks with NVDA or Orca.
2. Recorré selector, análisis, error, estado vacío y exportación. Verificá
   nombre, estado y anuncios. / Check the file picker, analysis, error,
   empty state and export. Record names, states and announcements.
3. Abrí y cerrá evidencia y SITA. Probá las tres clases de referencia,
   retorno por teclado y scroll dentro del código. / Expand and collapse
   evidence and SITA. Check all reference types, backward navigation and code scroll.
4. Probá local, demo, HTML y `/legacy` con zoom real al 200 % y 400 %.
   Registrá navegador, ancho CSS, lector, versión y resultado. / Test each
   surface at real 200% and 400% browser zoom. Record settings and outcomes.

Comunicá incidencias de accesibilidad con datos sintéticos en
[GitHub Issues](https://github.com/romim127/NEXA-ScriptGuard/issues).
Para hallazgos de seguridad que incluyan datos privados, seguí el canal
indicado en [SECURITY](../../SECURITY.md).
