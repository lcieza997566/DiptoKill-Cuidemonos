# Ficha de Google Play — textos definitivos

App: **Cuidémonos del Dengue** (`ar.com.diptokill.cuidemonos`).
Idioma de la ficha: **Español (Latinoamérica) (es-419)**. Categoría: **Compras**.
Recursos gráficos en `store/` (se generan con `python store/make_assets.py`).

## Nombre de la app (≤30)
**DiptoKill Cuidémonos Dengue** (27 caracteres)

## Nombre en el teléfono (≤30)
**DiptoKill-Cuidémonos del Dengue** (30)

## Descripción breve (≤80)
```
Control de larvas de mosquito en tu hogar: tienda, calculadora y datos del BEN.
```
(79 caracteres)

## Descripción completa (≤4000)
```
Cuidémonos del Dengue reúne en un solo lugar las herramientas para el control doméstico de larvas de mosquito, con DiptoKill-Bt® de Laboratorios Pincen.

• TIENDA: comprá el gotero de 30 cc de DiptoKill-Bt®, el Pack Dúo Hogar, el Pack Consorcio y Comunitario o el Kit Integral. Elegí envío a CABA y GBA o al interior del país, y pagá con Mercado Pago o por transferencia bancaria (con descuento).
• CALCULADORA DE DOSIS: contá cuántos lugares de tu casa juntan agua (macetas, rejillas, canaletas, floreros, piletas) y te estimamos cuántos goteros necesitás para la temporada, con la dosis del rótulo.
• TABLERO DEL BEN: consultá los casos de dengue notificados en el país y por provincia, según el Boletín Epidemiológico Nacional del Ministerio de Salud de la Nación.
• PEDIDO SIMPLE: completás tus datos, confirmás el pedido y lo seguís desde la app. Podés enviar el resumen por WhatsApp.

DiptoKill-Bt® es un insecticida biológico a base de Bacillus thuringiensis israelensis (Bti) 0,6 %, formulado para el control de larvas de Aedes aegypti. Venta libre. Industria Argentina. Leer la etiqueta antes de usar. Mantener fuera del alcance de los niños y de los animales domésticos. Agitar antes de usar.

La aplicación vende únicamente a mayores de 18 años. Los datos personales se tratan conforme a la Ley 25.326; podés consultar la política de privacidad y pedir la eliminación de tus datos.

Los datos epidemiológicos son informativos y no reemplazan la consulta médica ni las indicaciones de las autoridades sanitarias.
```
(1522 caracteres)

Notas sobre el texto:
- No usa «previene el dengue» ni «cura»: el producto controla **larvas** de mosquito.
- No incluye afirmaciones de la tienda web que no están en el rótulo (muerte larvaria 8–24 h, cepas resistentes a permetrina, «certificados oficiales ANMAT»). Ver `04_PENDIENTES_DE_CONTENIDO_Y_NORMATIVA.md`.
- La dosis citada es la del rótulo (2 a 4 cm³ / 40 a 80 gotas por 10 m²).

## Recursos gráficos (`store/`)
| Recurso | Archivo | Tamaño | Requisito Play |
|---|---|---|---|
| Ícono de la app | `store/icon-512.png` | 512×512 PNG | 512×512, ≤1 MB |
| Gráfico destacado | `store/feature-graphic-1024x500.png` | 1024×500 PNG | 1024×500, JPEG/PNG ≤15 MB |
| Capturas (mín. 2, máx. 8) | `store/screenshots/01-inicio.png` … `06-carrito.png` | 1080×1920 PNG (9:16) | 9:16 o 16:9, lados 320–3840 px, ≤8 MB |

Capturas: `01-inicio` (Inicio), `02-tienda` (Tienda), `03-calculadora` (Calculadora con recomendación),
`04-tablero` (Tablero BEN), `05-producto` (detalle Gotero 30 cc), `06-carrito` (carrito con envío y total).

> **Actualizado 20/12/2026:** las 6 capturas y el gráfico destacado se regeneraron desde el **APK release v1.0.0 (versionCode 2)** conectado al backend de producción (`https://pincen2.taila4ec5e.ts.net`), sin el botón «Servidor». `python store/make_assets.py` regenera ícono y gráfico destacado usando `01-inicio.png` como mockup.

## Páginas legales (`site/`)
- `site/privacidad.html` — Política de Privacidad.
- `site/eliminar-datos.html` — Eliminación de datos.
- `site/index.html` — índice y `site/legal.css` — estilos.
- El backend también las sirve en `/privacidad`, `/eliminar-datos`, `/legal`, `/legal.css` (y alias `.html`).
- **Publicadas en GitHub Pages** (workflow `.github/workflows/pages.yml`):
  - https://lcieza997566.github.io/DiptoKill-Cuidemonos/privacidad.html
  - https://lcieza997566.github.io/DiptoKill-Cuidemonos/eliminar-datos.html
- Cargadas en Play Console: URL de Política de Privacidad (Contenido de la aplicación) y URL de eliminación de datos (Seguridad de los datos).

## Datos de contacto de la ficha (Play Console → Configuración de la tienda)
- Email: `info@laboratoriospincen.com.ar`
- Teléfono: `+5491171102222`
- Sitio web: `https://ventas.diptokill-bt.com.ar`
- Estado: **publicados** el 20/12/2026 («Cambio publicado»).

## Estado en Play Console (20/12/2026)
- **Seguridad de los datos**: los 5 pasos completados y guardados como **borrador** (8 tipos: Nombre, Email, Dirección, Número de teléfono, Otra información, Historial de compras, Interacciones con la aplicación, IDs de dispositivo o de otro tipo; todos «Se recogen», no se comparten, no temporales, necesarios).
- **Ficha de Play Store predeterminada (es-419)**: textos cargados (27/30, 79/80, 1522/4000), declaración de recursos de IA «No etiquetar recursos», ícono `store/icon-512.png`, gráfico destacado `store/feature-graphic-1024x500.png` y 6 capturas de teléfono (1080×1920). **Guardada como borrador**, sin enviar a revisión.
- Las capturas actuales son del APK release v1.0.0 (20/12/2026, sin «Servidor»), con el gráfico destacado regenerado. **Hecho:** las 6 capturas y el gráfico se subieron a la biblioteca de Play Console y se guardaron en la ficha como borrador (verificado tras recargar). La sección opcional de plegables quedó vacía porque Play exige allí relaciones 1:1, 4:3 y 10:16. Nada enviado a revisión.
