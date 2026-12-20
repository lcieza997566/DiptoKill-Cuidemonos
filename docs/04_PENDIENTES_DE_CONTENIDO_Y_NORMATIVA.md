# Pendientes de contenido y normativa (revisar antes de publicar)

Surgieron al comparar el rótulo (MARBETE_DIPTOKILL-BT.jpeg) con la tienda web y el repositorio. La app usa **solo lo que dice el rótulo**.

## 1. Número de RNE: el rótulo y el certificado no coinciden
- Rótulo: **RNE 020046936**.
- Certificado RNE del repositorio y textos de la tienda web: **020046396**.
Parecen dígitos invertidos. Si el error está en el rótulo impreso, conviene corregirlo en la próxima impresión y revisar con el área regulatoria.

## 2. El certificado de RNE que muestra la tienda tiene vencimiento 2015
La imagen del certificado indica una inscripción de 2010 con vencimiento el 3 de febrero de 2015. Confirmar que existe un certificado vigente y mostrar ese.

## 3. Dosis
- Rótulo: de **2 a 4 cm³ por cada 10 m²** (40 a 80 gotas por 10 m²).
- Tienda web: «2 a 3 cm³ por 10 m² (40 a 60 gotas)». La app usa la del rótulo.
- La calculadora usa **una aplicación por semana o después de cada lluvia** (indicación de Laboratorios Pincén) y «2 a 4 gotas por recipiente» (tienda web). Ninguna figura en el **rótulo**; la app lo aclara en pantalla. Confirmar con el respaldo técnico o agregarlas al rótulo. Con una aplicación por semana, una casa típica de la calculadora necesita unos 5 goteros por temporada.

## 4. Afirmaciones de la tienda que no están en el rótulo (no incluidas en la app)
«Muerte larvaria entre 8 y 24 horas», «eficaz contra cepas resistentes a permetrina (V410L)», «certificados oficiales ANMAT». El rótulo dice: «Es eficaz contra la larva de Aedes aegypti». Incluirlas solo con respaldo documental y revisión regulatoria. El registro del producto figura como PAMS del Ministerio de Salud; el certificado RNE es del Instituto Nacional de Alimentos (ANMAT) para el establecimiento.

## 5. Precios tachados
La tienda muestra un precio «anterior» (por ejemplo $12.250 en el gotero) y un «ahorro» del pack calculado contra ese precio de lista, no contra el precio de venta real ($10.430). La app **no muestra precios tachados** (`show_list_price: false`). Mostrar un precio de referencia solo si se cobró efectivamente antes (Ley 24.240 de Defensa del Consumidor).

## 6. Datos personales (Ley 25.326)
- Responsable de la base: Laboratorios Pincen S.A., CUIT 30-70923985-2. Aviso de privacidad en `GET /v1/privacy`.
- **Edad:** se pide para verificar que el comprador es mayor de 18 años (la app rechaza menores). Mantener esa finalidad escrita; no usarla para otros fines sin consentimiento.
- Recordatorios de reaplicación: consentimiento **separado y opcional**.
- Derecho de supresión: `POST /admin/orders/{código}/anonymize` (borra nombres, email, teléfono, edad, calle, localidad, provincia, CP, notas, seguimiento y recordatorios; conserva el registro anonimizado del pedido).
- Páginas legales en `site/` (Política de Privacidad y Eliminación de datos, Ley 25.326, plazos arts. 14 y 16, AAIP), servidas por el backend en `/privacidad` y `/eliminar-datos`.
- Consultar con la abogada: inscripción de la base ante la Agencia de Acceso a la Información Pública y plazos de conservación.

## 7. Publicación en Google Play
- Título de la ficha: máximo **30 caracteres**. Propuesto: «DiptoKill Cuidémonos Dengue» (27). Nombre en el teléfono: «DiptoKill-Cuidémonos del Dengue» (30). Textos definitivos en `05_FICHA_GOOGLE_PLAY.md`.
- Apps de salud: Google Play pide la declaración de apps de salud y revisa las afirmaciones médicas. El tablero cita la fuente (BEN) y aclara que no reemplaza la consulta médica.
- Evitar «previene el dengue» o «cura»: el producto controla **larvas** de mosquito.
- Antes de publicar la ficha: confirmar RNE (punto 1), dosis/frecuencia (punto 3), afirmaciones (punto 4), hosting de las páginas legales y URL/clave del backend para el build release.
