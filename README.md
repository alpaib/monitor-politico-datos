# Monitor político

Lo que deciden cada día el Gobierno, el Congreso y el Senado y las comunidades autónomas, contado sin jerga y con enlace a la fuente de cada dato.

Web: https://alpaib.github.io/monitor-politico-datos/ (proyecto en pruebas).

## La web

- `docs/index.html`: la página. No contiene datos; los carga de `docs/datos/`.
- `docs/datos/barridos.json`: un barrido por día (titular, resumen y noticias con su «Qué significa» y su fuente).
- `docs/datos/presupuestos.json`: situación de los presupuestos del Estado y de las 17 comunidades.
- `docs/datos/fechas.json`: próximas fechas.
- `docs/datos/glosario.json`: los términos que la página enlaza y explica.
- `docs/datos/gobiernos.json`: quién preside cada comunidad, con qué socios y escaños, y quién preside cada diputación, cabildo y consell, con la población oficial (INE, 1 de enero de 2025).
- `docs/datos/bulos.json`: bulos ya desmentidos por verificadores (Maldita.es, Newtral, EFE Verifica o Verificat), resumidos y enlazados.
- `docs/datos/balance.json`: balance de legislaturas. `anterior`: promesas de la XV legislatura con su estado (`cumplida`, `a-medias`, `no`), qué pasó, por qué y la fuente. `actual`: propuestas de PP y Vox por temas; cada propuesta puede llevar `estado` (`programa`, `acuerdo`, `en-marcha`, `aprobada`, `descartada`) para seguir su cumplimiento.
- `docs/datos/internacional.json`: sección Internacional. `indicadores` (precios que se notan en España: gasolina, diésel, Brent, rebajas de impuestos), `noticias` (lo que pasa fuera y cómo afecta a España, con `tema`: energia, seguridad, ue, comercio, migracion u otros), `cadenas` (explicaciones de cómo llega a tu bolsillo) y `vigilar` (fechas y asuntos pendientes).
- `docs/datos/votaciones-xv.json`: todas las votaciones del Pleno de la XV legislatura (2023-2026), generado desde los datos abiertos del Congreso. No se edita a mano. Cada votación: `[id, fecha, tipo, texto, detalle, resultado (a/r/e), [sí, no, abst., no vota], votos por partido en el orden de «partidos» (o null si fue por llamamiento)]`.
- `docs/mapa-ccaa.json` y `docs/mapa-provincias.json`: mapas del IGN (CC BY 4.0) vía es-atlas.

Antes de subir cambios a los datos: `python scripts/validar.py` (comprueba el formato y los ordena).

## Sumario del BOE

Cada mañana de lunes a sábado, un proceso de GitHub Actions descarga el sumario del Boletín Oficial del Estado desde su [API de datos abiertos](https://www.boe.es/datosabiertos/) y lo guarda en `data/boe/`:

- `AAAA-MM-DD.json`: el sumario completo, tal como lo da la API.
- `AAAA-MM-DD-resumen.json`: solo las disposiciones generales (sección I), con título, identificador y enlaces.
- `ultimo-resumen.json`: el resumen más reciente.

Los textos del BOE son disposiciones oficiales sin derechos de autor (art. 13 de la Ley de Propiedad Intelectual). El texto que vale es siempre el publicado en boe.es.

Para descargar un día concreto: pestaña *Actions* → *Sumario diario del BOE* → *Run workflow* y escribe la fecha.

## Redes sociales

- `docs/redes/AAAA-MM-DD/spec.json`: contenido de la publicación del día para Instagram y TikTok. Campos: `fecha` (texto, por ejemplo «Miércoles, 2 de diciembre»), `variante` (`claro`, `color` u `oscuro`; claro y color se alternan para que el feed haga damero, oscuro es el resumen del sábado), `portada` {titular, sub}, `claves` (3 a 6, cada una con icono, etq, titular, txt o lista, claro opcional con claro_t, fuente), `cierre` {titular, txt, web, aviso}, `instagram` {texto, alt: un texto por imagen} y `tiktok` {titulo, texto}. Límites de longitud en `scripts/redes/render.py`.
- Al subir un `spec.json`, la acción «Imágenes y vídeos de redes» genera `carrusel-NN.png` (1080x1350) y `video.mp4` (1080x1920) en la misma carpeta. Se publican en `https://alpaib.github.io/monitor-politico-datos/redes/AAAA-MM-DD/`.
- `python scripts/redes/render.py --validar AAAA-MM-DD` comprueba un spec sin generar nada.
- `docs/redes/publicaciones.json`: registro de lo publicado (fecha, tipo y variante), para alternar las portadas.

