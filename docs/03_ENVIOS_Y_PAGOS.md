# Envíos (Correo Argentino / Paq.ar) y pagos (Mercado Pago Checkout Pro)

## Envíos
- **Todos los pedidos se despachan por Correo Argentino**, con la cuenta Paq.ar de Laboratorios Pincen S.A. No hay retiro en el laboratorio.
- Tarifa fija como en la tienda web (CABA y GBA $3.900, interior $5.900; gratis arriba de $45.000 y en el pack comunitario). Se edita en `backend/data/catalog.json`.
- Despacho: `GET /admin/orders?status=pagado` o `/admin/orders.csv` entregan los pedidos pagados (nombre, domicilio, código postal, teléfono). El seguimiento se carga con `POST /admin/orders/{código}/status`.
- El número de cliente de Paq.ar va en `PAQAR_CLIENT_NUMBER` del `.env`, no en el código.
- Etapa siguiente: **MiCorreo API** (cotizar por código postal) y **API Paq.ar** (etiquetas y seguimiento). Hay que pedir las credenciales a Correo Argentino. Por eso la app ya pide código postal.

## Cobro automático con Mercado Pago (Checkout Pro)
**Cómo funciona.** El cliente elige «Mercado Pago» → el backend crea una *preferencia* de pago y la app abre el enlace → el cliente paga en Mercado Pago → Mercado Pago avisa al backend (webhook) → el backend verifica la firma, consulta el pago a la API de Mercado Pago, comprueba que el importe coincida y marca el pedido como **pagado** → la app lo muestra sola. Si el aviso falla, el backend responde error y Mercado Pago lo reintenta.

**Qué hay que cargar en `backend/.env`** (nunca en la app, nunca en GitHub, nunca en un chat):
| Variable | Qué es |
|---|---|
| `MP_ACCESS_TOKEN` | **Access Token** de la aplicación (secreto). Es el que permite crear cobros. |
| `MP_WEBHOOK_SECRET` | **Clave secreta** de Webhooks (secreto). Valida que el aviso venga de Mercado Pago. |
| `PUBLIC_BASE_URL` | URL pública **https** del backend (Tailscale Funnel), sin barra final. |

**Importante sobre el dato que pasaste** (`APP_USR-cff911ab-…`): por su formato (un código con guiones tipo UUID) casi seguro corresponde a la **Public Key**, no al Access Token ni al número de la aplicación. La Public Key es pública, no sirve para cobrar y el servidor no la usa. Lo que necesitamos es el **Access Token**, que se ve distinto (más largo, con números y letras) y es secreto.

**Pasos** (los nombres de los menús de Mercado Pago pueden variar):
1. Mercado Pago Developers → *Tus integraciones* → la aplicación → **Checkout Pro**.
2. **Credenciales de prueba** primero: copiar el Access Token de prueba a `MP_ACCESS_TOKEN`.
3. **Webhooks → Configurar notificaciones**: URL `https://<tu-funnel>.ts.net/webhooks/mercadopago`, evento **Pagos**. Copiar la **clave secreta** a `MP_WEBHOOK_SECRET`.
4. `PUBLIC_BASE_URL=https://<tu-funnel>.ts.net` y reiniciar el backend. Al arrancar debe decir `MP_ACCESS_TOKEN: OK`.
5. Probar con usuarios y tarjetas de prueba de Mercado Pago: el pedido debe pasar a `pagado` en `/admin/orders` y la app mostrar «Pago confirmado».
6. Cuando funcione, reemplazar por las **credenciales de producción** (el Access Token y la clave secreta de producción) y repetir la prueba con un pago real chico.

**Detalles:** el cobro con Mercado Pago no lleva el 15 % de descuento (queda para transferencia); las comisiones de Mercado Pago las asume la empresa; el aviso de pago exige que el servidor esté encendido y alcanzable por internet (Funnel). Si estuvo apagado, Mercado Pago reintenta y el pedido se actualiza al volver.

## Transferencia por alias
`laboratoriospincen` con 15 % de descuento. Un alias no avisa solo cuando alguien transfiere: el pago se confirma a mano (comprobante por WhatsApp) y se cambia el estado en el panel.

## Avisos de pedidos nuevos y pagos
Antes los pedidos llegaban por WhatsApp. Ahora el backend los guarda y, si se configuran `SMTP_*` y `NOTIFY_EMAIL_TO` en el `.env`, envía un **email a la empresa** por cada pedido nuevo y por cada pago confirmado (con Gmail: usar una *contraseña de aplicación*). Sin SMTP, los pedidos se ven en `/admin/orders`.
La contabilidad de ventas con tarjeta, transferencia y comisiones debe revisarla el contador.
