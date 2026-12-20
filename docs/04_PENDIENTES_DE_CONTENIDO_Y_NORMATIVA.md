# Pendientes de contenido y normativa (revisar antes de publicar)

Surgieron al comparar el rótulo (MARBETE_DIPTOKILL-BT.jpeg) con la tienda web y el repositorio. La app usa **solo lo que dice el rótulo**.

## 1. Número de RNE (confirmado 20/12/2026)
- **Correcto: RNE 020046396** (certificado y textos de la tienda web).
- El rótulo impreso dice **020046936**; corregirlo en la próxima impresión. Si hay ejemplares impresos, revisar con el área regulatoria.

## 2. Certificado de RNE vigente (confirmado 20/12/2026)
La imagen del certificado que muestra la tienda indica una inscripción de 2010 con vencimiento el 3 de febrero de 2015. El usuario **confirmó que existe un certificado vigente posterior a 2015**; actualizar la imagen pública de la tienda con ese certificado antes de enviar a revisión.

## 3. Dosis y frecuencia (confirmado 20/12/2026)
- Se mantiene la dosis del **rótulo**: **2 a 4 cm³ por cada 10 m²** (40 a 80 gotas por 10 m²).
- Frecuencia: **una aplicación por semana o después de cada lluvia**.
- La calculadora usa «2 a 4 gotas por recipiente» (tienda web) y lo aclara en pantalla. La web usa 2–3 cm³ / 40–60 gotas y 15/12/7 días; no se usa en la app.

## 4. Afirmaciones de la tienda que no están en el rótulo (confirmado 20/12/2026)
«Muerte larvaria entre 8 y 24 horas», «eficaz contra cepas resistentes a permetrina (V410L)» y «certificados oficiales ANMAT» **quedan fuera de la ficha y de la app**. El rótulo dice: «Es eficaz contra la larva de Aedes aegypti». El registro del producto figura como PAMS del Ministerio de Salud; el certificado RNE es del Instituto Nacional de Alimentos (ANMAT) para el establecimiento.

## 5. Precios tachados
La tienda muestra un precio «anterior» (por ejemplo $12.250 en el gotero) y un «ahorro» del pack calculado contra ese precio de lista, no contra el precio de venta real ($10.430). La app **no muestra precios tachados** (`show_list_price: false`). Mostrar un precio de referencia solo si se cobró efectivamente antes (Ley 24.240 de Defensa del Consumidor).

## 6. Datos personales (Ley 25.326)
- Responsable de la base: Laboratorios Pincen S.A., CUIT 30-70923985-2. Aviso de privacidad en `GET /v1/privacy`.
- **Edad:** se pide para verificar que el comprador es mayor de 18 años (la app rechaza menores). Mantener esa finalidad escrita; no usarla para otros fines sin consentimiento.
- Recordatorios de reaplicación: consentimiento **separado y opcional**.
- Derecho de supresión: `POST /admin/orders/{código}/anonymize` (borra nombres, email, teléfono, edad, calle, localidad, provincia, CP, notas, seguimiento y recordatorios; conserva el registro anonimizado del pedido).
- Páginas legales en `site/` (Política de Privacidad y Eliminación de datos, Ley 25.326, plazos arts. 14 y 16, AAIP), servidas por el backend en `/privacidad` y `/eliminar-datos`, y **publicadas en GitHub Pages**:
  - https://lcieza997566.github.io/DiptoKill-Cuidemonos/privacidad.html
  - https://lcieza997566.github.io/DiptoKill-Cuidemonos/eliminar-datos.html
- Consultar con la abogada: inscripción de la base ante la Agencia de Acceso a la Información Pública y plazos de conservación.

## 7. Publicación en Google Play
- Título de la ficha (≤30): **«DiptoKill Cuidémonos Dengue»** (27). Nombre en el teléfono: **«DiptoKill-Cuidémonos del Dengue»** (30). Textos definitivos en `05_FICHA_GOOGLE_PLAY.md`, **cargados como borrador en Play Console** junto con ícono, gráfico destacado y 6 capturas.
- Apps de salud: Google Play pide la declaración de apps de salud y revisa las afirmaciones médicas. El tablero cita la fuente (BEN) y aclara que no reemplaza la consulta médica.
- Evitar «previene el dengue» o «cura»: el producto controla **larvas** de mosquito.
- Declaración de recursos de IA en la ficha: **«No etiquetar recursos»** (los assets se generaron por código con PIL; sin IA generativa).
- **Antes de enviar a revisión:** actualizar la imagen pública del certificado RNE vigente (confirmado por el usuario), recapturar las capturas desde el build release sin el botón «Servidor», confirmar en el panel de Mercado Pago que el webhook apunta a `https://pincen2.taila4ec5e.ts.net/webhooks/mercadopago` (evento Pagos), hacer una prueba de pago real chica y completar la prueba cerrada (12 testers × 14 días). El backend actualizado ya está desplegado y verificado (20/12/2026).
