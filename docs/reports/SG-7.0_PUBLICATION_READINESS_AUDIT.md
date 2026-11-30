# SG-7.0 · Auditoría de publicación y distribución

Auditoría del 28 de noviembre de 2026. Base `main` en
`e5288876fa00842fbdc53d7f7fb0cfa6bfd8232b`, sincronizada con el remoto y
con árbol limpio. Esta evidencia describe el estado previo a SG-7.1.

| Control | Resultado |
| --- | --- |
| Base e instalación operativa | Aprobado. `nexa-scriptguard 0.5.0a1` en `.venv`, `RUN scriptguard --help` resuelto desde el PATH de usuario. CI aprobado en [Python](https://github.com/romim127/NEXA-ScriptGuard/actions/runs/46097918309), [Rust](https://github.com/romim127/NEXA-ScriptGuard/actions/runs/46097918332) y [frontend](https://github.com/romim127/NEXA-ScriptGuard/actions/runs/46097918319). |
| Build frontend | Aprobado. `npm ci`, build local, build demo, typecheck y lint pasaron. Vitest 10 aprobadas, Playwright 7 aprobadas y una omitida por depender de un archivo externo. Dos builds de demo coincidieron. |
| Contenido demo | Aprobado. Ocho archivos y 434 387 bytes. HTML, JS, CSS, SVG original, aviso de licencias y tres reportes sintéticos. El rastreo limitado no detectó credenciales, rutas personales ni archivos privados. |
| Seguridad web | Parcial. El servidor HTTP temporal entregó CSP, nosniff y referrer policy. Chromium bloqueó una petición de prueba con `connect-src 'none'`. Solo se solicitaron recursos locales de la demo. Filtros, SITA, banner y descargas pasaron. Sin selector, análisis real ni API. Endpoint público, TLS, encabezados del proveedor, analítica del alojamiento y rollback no evaluados. |
| Artefactos Python | Parcial. Wheel desde sdist con 37 miembros y los catálogos, SITA, recursos, licencia y entry points. Sdist con 60 entradas, 12 archivos de prueba y sin sus fixtures ni esquemas. Advertencia de setuptools sobre directorios de recursos. Hashes de dos builds distintos incluso con contenido interno del wheel idéntico. |
| Instalación independiente | Aprobado para Windows x64, Python 3.14.3. `pip install`, `pip check`, CLI, `RUN scriptguard`, Bash, Python, SITA, tres exportaciones y Ctrl+C. Sin Node ni Cargo en PATH y proxies externos inactivos. Red a nivel del sistema operativo no aislada. pipx temporal instaló y resolvió los tres ejecutables. Linux, macOS y otras arquitecturas no evaluadas como instalaciones independientes en esta auditoría. |
| Dependencias y licencias | Parcial. npm y pip-audit sin vulnerabilidades informadas. Rust sin dependencias externas y 6 pruebas aprobadas con `--locked --offline`; cargo-audit no disponible. Seis dependencias Python MIT/BSD-2-Clause. SBOM Python generado, npm falló con `EINVALIDPURLTYPE`. Rastreo de secretos por patrones limitado. Attestations no evaluadas. |
| Accesibilidad | Parcial. Teclado, foco, contraste seleccionado y reflow automatizados. Local y demo obtuvieron 305 px de `scrollWidth` para 320 CSS px. Lectores de pantalla, contraste integral y zoom real 200/400 % no evaluados. El estándar corporativo no estaba identificado en el checkout auditado. |
| Publicación | No aplicable. No hubo despliegue, tags, releases ni PyPI. |

## Hashes observados

| Artefacto | SHA-256 |
| --- | --- |
| Primer wheel | `7f40767b0f37e81d7e03213f6f83378a7a659556a6b630153b830d72b75909e4` |
| Primer sdist | `453ae264b6ddbee5e28f9dee8d6747178a76201868f939f149b6f04953f847e2` |
| Segundo wheel | `f8d6630f2d11682412e5052282f8ea91560f6b7269ce7b264b1eb34b7557f0cd` |
| Segundo sdist | `eaaec722bc7555a16c90f74414972515a14ca88d4504d38a04906860dc3b1a98` |
| JS demo | `66aa86f2c4c218f70cbc4d87b9c09e11c7c999bf1651fa616bd08af7b1978300` |

Se usaron `git archive`, `npm ci`, los builds local y demo de Vite, el
servidor HTTP temporal, Playwright, `python -m build`, `pip check`,
`npm audit`, `pip-audit`, `cargo metadata --locked --offline` y
`Get-FileHash`. Los artefactos y venv de auditoría se mantuvieron fuera del
checkout.

## Bloqueadores y propuesta

Vercel conserva los encabezados declarados, pero Hobby exige verificar el
carácter personal/no comercial y sus límites. GitHub Pages admite Vite y
HTTPS en el repositorio público, con rutas relativas ya probadas.
Probar encabezados de respuesta personalizados requiere otra solución en
Pages. Vercel ofrece rollback al despliegue anterior en Hobby, mientras
que Pages requiere republicar el artefacto anterior. Ambos ofrecen
subdominio del proveedor. [Planes Vercel](https://vercel.com/docs/plans) ·
[Términos Vercel](https://vercel.com/legal/terms) ·
[Configuración](https://vercel.com/docs/project-configuration/vercel-json) ·
[Rollback](https://vercel.com/docs/cli/rollback) ·
[GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) ·
[Vite](https://vite.dev/guide/static-deploy)

Los README bilingües aún indican que se imprime la URL privada, SECURITY
mezcla el AST Python con Tree-sitter Bash y el changelog describe la
implantación inicial. Mantener el historial y corregir las guías en 7.2.
La versión propuesta para una primera prerelease es `0.5.0a2` tras
aprobación humana, con wheel, sdist, SHA-256, SBOM, notas, guías, matriz de
plataformas y limitaciones. GitHub Releases es el canal inicial propuesto,
con enlace a la demo cuando esté autorizada y validada.
[GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)

Secuencia propuesta y posteriormente aprobada: 7.1 empaquetado y
procedencia, 7.2 accesibilidad y documentación, 7.3 preparación y
publicación web autorizada, 7.4 candidato de distribución. La salida de
7.4 requiere CI verde para el SHA, instalación limpia en las plataformas
anunciadas, once criterios funcionales, artefactos verificables y
aceptación humana.
