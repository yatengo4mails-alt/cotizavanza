# CotizAvanza — Sprint 0 (app editable, sin candados todavía)

Esto NO toca producción ni BVC. Es solo la app de cotizaciones, ya editable para cualquier oficio, que guarda tu trabajo y funciona sin señal.

## Qué cambió (en palabras simples)
1. **Todo es tuyo y editable:** servicios, categorías, precios, nombres de las dos columnas (ej. "Refacciones" / "Servicio"), condiciones del PDF, datos del negocio, IVA por defecto y prefijo del folio. Plantillas: "Aire acondicionado" (ejemplo) o "En blanco".
2. **Bug 1 arreglado:** si cambias un precio en el catálogo (sección 2), se actualiza en las líneas de la cotización (sección 3) que no hayas tocado a mano. Lo que cambies en una línea vale solo para esa cotización y no cambia el catálogo. Los conceptos personalizados se quedan en esa cotización.
3. **Bug 2 arreglado:** la cotización en curso se guarda sola (cliente, líneas, descuento, IVA, anticipo, estado). Si cierras la app, la encuentras igual. El folio ya no se reinicia: sube solo con «Nueva cotización».
4. **Totales:** subtotal, IVA (16% por defecto; chips 16/8/0 o escribes la tasa) y total. Sin retenciones ni CFDI (hay aviso en Ajustes y en el PDF).
5. **Sin señal:** el generador de PDF ya viene dentro de la app (no depende de internet) y hay service worker + manifest. Se instala en la pantalla de inicio.
6. **Respaldo:** exportar/importar archivo .json con ajustes y catálogo.
7. Se quitaron: chip "Prototipo", historial demo, cotización de ejemplo precargada, datos de contacto fijos del PDF, fuentes de Google.

## Archivos
`index.html`, `sw.js`, `manifest.webmanifest`, `icon-192.png`, `icon-512.png`, `vercel.json`, `vendor/jspdf.umd.min.js`, `tests/e2e.py`.
Todos van en la **raíz** del proyecto. No hay package.json ni SQL en este sprint.

## Cómo subirlo (Preview, sin tocar producción)
1. Crea un proyecto nuevo de Vercel para CotizAvanza (o usa el que ya tengas para él) conectado a su repo de GitHub. No uses el proyecto de BVC.
2. En GitHub crea la rama `sprint0` y sube todos los archivos de esta carpeta a la raíz.
3. Vercel crea el Preview solo. Abre la URL de la rama (la que termina con el nombre de la rama, no la de cada commit).
4. Pruébalo en tu teléfono. Para instalarlo: iPhone → Compartir → Agregar a pantalla de inicio; Android → menú → Instalar app.
5. No hagas «Promote to Production».

## Qué probar tú (5 minutos)
- Elige "ejemplo de aire acondicionado", escribe tu negocio en Ajustes.
- Agrega un servicio, cambia su precio en el catálogo: debe cambiar en el detalle.
- Cierra la pestaña a media cotización y vuelve: sigue ahí.
- Genera el PDF y mándalo por WhatsApp.
- Activa modo avión, cierra y abre la app instalada, genera un PDF.
- Exporta respaldo, borra datos del sitio, importa.

## Rollback
Borra la rama `sprint0` o no hagas Promote. Producción nunca se tocó.

## Pruebas que corrí (Chromium, 54 verificaciones, todas OK)
Bienvenida, plantillas, bug 1 y bug 2 (recarga), folio persistente y que sube, IVA 16/8/0/manual, sin IVA, descuento, conceptos personalizados, edición/alta/baja de servicios y categorías, etiquetas de columnas, condiciones, PDF con `pdftotext` (negocio, cliente, etiquetas, IVA, total, pie), PDF y recarga **sin red** con service worker, exportar/importar, respaldo inválido y hostil (sin XSS), almacenamiento corrupto, sin errores de JavaScript.

## Lo que NO probé
- iPhone Safari ni Chrome Android reales (compartir PDF con WhatsApp, instalar en pantalla de inicio, guardar en Archivos).
- Teléfonos viejos reales.
- Mercado real: nadie lo ha usado todavía.

## Limitaciones conocidas
- Catálogo, ajustes y borrador viven en **cada dispositivo**: teléfono y computadora no se sincronizan (se puede llevar el catálogo con el respaldo). Sincronizar por servidor sería un sprint aparte.
- Si el navegador borra los datos del sitio, se pierde todo salvo que tengas un respaldo. Hazlo de vez en cuando.
- El respaldo no incluye la cotización en curso.
- Los datos del prototipo viejo (`cotizavanza_catalogo_v1`) no se migran; nunca estuvo en producción.
- No calcula retenciones ni genera facturas (CFDI).
- Letra del sistema (ya no Google Fonts), se ve un poco distinta.
- No hay candados ni pagos: eso es el Sprint 1.
