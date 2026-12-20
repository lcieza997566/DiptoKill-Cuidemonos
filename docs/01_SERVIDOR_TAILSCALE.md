# Servidor con Tailscale Funnel

## Producción actual (20/12/2026)
- **Equipo:** Samsung 2012 `pincen2` (Debian 13, OpenSSH 10.0p2), tailnet `taila4ec5e.ts.net`, IP Tailscale `100.93.255.73`, usuario Linux `lucio`.
- **URL pública (Funnel):** `https://pincen2.taila4ec5e.ts.net` → `http://127.0.0.1:8000` (HTTPS 443).
- **Servicio:** `systemd --user` `diptokill-backend.service` (habilitado, `Restart=on-failure`), directorio `/home/lucio/.copilot/repos/copilot-worktrees/DiptoKill-Cuidemonos/diptokillbt-lucio-fluffy-train/backend`, rama `deploy/produccion` (sigue `origin/main`).
- **Datos:** `.env` enlazado a `/home/lucio/.config/diptokill/backend.env`; SQLite en `/home/lucio/.local/share/diptokill/data/diptokill.db`; backups en `/home/lucio/.local/share/diptokill/backups/`.
- **Acceso desde la PC de desarrollo:** nodo compartido por Tailscale + OpenSSH con clave (`ssh -i C:\Users\dipto\.ssh\juana-manso-ed25519 lucio@100.93.255.73`). Tailscale SSH quedó desactivado en el Samsung.
- **Comandos útiles:** `systemctl --user status diptokill-backend.service`, `journalctl --user -u diptokill-backend.service -n 50 --no-pager`, `tailscale funnel status`.
- **Verificación (20/12/2026):** `/health`, `/privacidad`, `/eliminar-datos`, `/legal`, `/legal.css` → 200; `/v1/catalog` con `APP_API_KEY` → 200 y sin clave → 401; webhook de Mercado Pago sin firma → 401; token de producción de Mercado Pago válido (`/users/me` → 200, `site_id MLA`).

## Qué es y qué límites tiene (etapa de prueba)
Funnel publica un servicio de tu notebook en internet con HTTPS y un nombre `*.ts.net`. Según su documentación solo
admite los puertos 443, 8443 y 10000, exige HTTPS y tiene límites de ancho de banda no configurables; además figuraba como beta.
Alcanza para probar con tu celular y con pocos clientes. No es un servidor de producción: si la notebook se apaga, entra en reposo
o pierde internet, la app no puede crear pedidos.

## Pasos
1. Instalar Tailscale en la notebook e iniciar sesión.
2. En la consola de administración: activar **HTTPS Certificates** (DNS) y permitir **Funnel** para ese equipo (política de acceso, `nodeAttrs` con el atributo `funnel`).
3. Levantar el backend solo en la máquina local: `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
4. Publicar: `tailscale funnel --bg 8000` y ver la URL con `tailscale funnel status`.
5. En la app: botón **Servidor** → pegar esa URL y la `APP_API_KEY` → **Probar conexión**.

## Que no se apague
- Configuración → Sistema → Energía: "Nunca" entrar en reposo con corriente.
- Programador de tareas: ejecutar el backend y `tailscale` al iniciar sesión.
- Copia diaria: `python tools\backup_db.py`, y copiar la carpeta `backups` a un disco o nube.

## ¿Cuándo pasar a algo más potente?
La base (SQLite o PostgreSQL) no es el límite: soporta miles de clientes. Pasar a un servidor chico (VPS) o a una base administrada cuando:
- haya publicidad paga o campañas de municipios (picos de tráfico),
- se active el cobro online con Mercado Pago (los avisos de pago llegan a cualquier hora),
- se supere un volumen de pedidos que no se pueda atender con la notebook encendida las 24 horas.
Cambiar de base es cambiar `DATABASE_URL` (PostgreSQL) en el `.env`.

## Seguridad
- No abrir el puerto 8000 al exterior: solo el Funnel.
- `APP_API_KEY` y `ADMIN_API_KEY` largas, distintas entre sí, y nunca en GitHub. Tener en cuenta que la clave de la app puede extraerse del APK: protege contra uso casual, no contra un atacante decidido.
- El panel `/admin` solo se usa con `X-Admin-Key`; no se carga en la app.
