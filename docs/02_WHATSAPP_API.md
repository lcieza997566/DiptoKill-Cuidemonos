# WhatsApp: cómo pasar de «enlace con mensaje» a API

## Hoy (etapa 1, sin API)
La app guarda el pedido en la base y abre WhatsApp con el mensaje ya escrito (`wa.me`) hacia el +54 9 11 7110-2222. El cliente lo envía.
No hace falta API ni tiene costo. Limitación: si el cliente no toca «Enviar», el pedido igual queda guardado y se ve en `/admin/orders`.

## Para qué sirve la API (etapa 2)
Avisos automáticos de la empresa al cliente: pedido recibido, pago confirmado, despacho con seguimiento y recordatorio de reaplicación.
Los mensajes que inicia la empresa fuera de la ventana de 24 horas requieren **plantillas aprobadas** por Meta y tienen costo por mensaje.

## Cómo conseguirla (WhatsApp Business Platform – Cloud API)
Verificá estos pasos en la documentación vigente de Meta, porque cambian con frecuencia.
1. Tener un **portafolio comercial de Meta** (Meta Business Suite) a nombre de Laboratorios Pincen S.A. y completar la **verificación de la empresa** (CUIT, documentación).
2. En developers.facebook.com crear una **app** de tipo Empresa y agregar el producto **WhatsApp**.
3. **Número:** el +54 9 11 7110-2222 hoy se usa en la app WhatsApp Business del celular. Opciones:
   - **Coexistencia** (si está disponible para tu cuenta): permite usar el mismo número en la app del celular y en la API a la vez, mediante el registro incorporado de Meta. Es la opción recomendada para no perder el celular. Requiere una versión reciente de la app WhatsApp Business.
   - Migrar el número a la API: deja de funcionar en la app del celular (se atiende desde un panel). No recomendado.
   - Usar un número nuevo exclusivo para la API.
4. Crear un **usuario del sistema** en la configuración del negocio y generar un **token de acceso permanente** con los permisos `whatsapp_business_messaging` y `whatsapp_business_management`.
5. Anotar el **ID del número de teléfono** y el **ID de la cuenta de WhatsApp Business**.
6. Crear y enviar a aprobación las **plantillas** (pedido recibido, pago confirmado, despachado, recordatorio).
7. Configurar el **webhook** (URL pública del backend: Funnel sirve) para recibir estados y respuestas.

En el backend se cargarán, en el `.env`: `WHATSAPP_TOKEN` y `WHATSAPP_PHONE_NUMBER_ID`. Nunca van en la app ni en GitHub.

## Recomendación
Salir con la etapa 1 y activar la API cuando haya volumen. Los recordatorios de reaplicación pueden ir primero como **notificaciones de la propia app** (sin costo por mensaje).
