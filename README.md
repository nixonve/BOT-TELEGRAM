# Tienda Bot para Telegram (Binance Pay)

## 1. Instalar
```
python -m venv venv
venv\Scripts\activate        (Windows)   |   source venv/bin/activate   (Linux/Mac)
pip install -r requirements.txt
copy .env.example .env       (Windows)   |   cp .env.example .env
```
Edita `.env`: pega el token de @BotFather, tu ID de Telegram en `ADMIN_IDS` (lo ves con @userinfobot) y tu Binance Pay ID.

## 2. Ejecutar
```
python bot.py
```

## 3. Cargar tu catálogo (desde Telegram, con tu cuenta admin)
Escribe `/admin` y usa los botones: **➕ Agregar producto** (asistente paso a paso) y **📥 Agregar stock**.
Los comandos de abajo siguen funcionando si prefieres escribirlos.

```
/addcat VPN
/addproduct 1 | Nord VPN 3m | 1.50 | Canjear dentro de 12 horas | Clave digital\n• Funciona en 10 dispositivos
/addstock 1
clave-1
clave-2
```
También puedes adjuntar un .txt (una clave por línea) con `/addstock 1` en el pie del archivo.
Escribe `/admin` para ver todos los comandos.

## 4. Pagos con Binance Pay
- **Modo manual** (sin API): déjalo vacío. Cada ID de transacción te llega con botones Aprobar / Rechazar.
- **Modo automático**: crea una API Key en Binance con permiso **solo lectura**, sin retiros ni trading, restringida a la IP de tu servidor, y pégala en `.env`.
  El bot revisa tu historial de Binance Pay y confirma por monto único + ID. **Prueba primero con un pago pequeño** (1 USDT)
  porque Binance puede mostrar el ID distinto según el tipo de pago; si no coincide, pon `ALLOW_AMOUNT_ONLY=1`.

## Recargas con USDT (BEP20), USDT (TON) y Litecoin
Pon tus direcciones en `.env` (`DEPOSIT_BEP20_ADDRESS`, `DEPOSIT_TON_ADDRESS`, `DEPOSIT_LTC_ADDRESS`); cada método aparece solo si tiene dirección.
- BEP20 y LTC: el cliente envía el hash/TXID. TON: pulsa «Ya pagué — verificar».
- Si la red o la API falla, el pago pasa a revisión manual con botones para ti.
- Actualiza librerías para los botones de color: `pip install -U -r requirements.txt`

## Configuración inicial del cliente
Al enviar `/start`, cada cliente nuevo pasa por: idioma → moneda → correo (opcional) → canal (opcional) → reglas → tienda.
- Para el paso del canal pon `CHANNEL_URL` (y `CHANNEL_ID` si quieres comprobar que se unió; el bot debe ser admin del canal).
- Las reglas están en `i18n.py` (clave `ob_terms`): ajústalas a tu política real.

## Verificación automática de Binance Pay
Sin API Key el bot no puede comprobar el pago por sí solo, así que lo deja en revisión y te avisa con botones Aprobar / Rechazar.
Con API Key (solo lectura) busca el pago de verdad, reintentando hasta ~90 segundos, y entrega solo.
En Binance: Perfil → Gestión de API → Crear API → marca únicamente «Habilitar lectura» → pega clave y secreto en `.env`.

## Emojis animados (Telegram Premium)
1. En Telegram busca un pack de **emojis** y copia su enlace (`t.me/addemoji/NOMBRE`).
2. Envía al bot, como admin: `/emojipack ENLACE`. Puedes conectar varios packs; el primero que tenga un emoji gana.
3. Cada emoji normal del bot que exista en el pack se vuelve animado en textos y botones. Sin reiniciar.
- Requisito de Telegram: la cuenta **dueña del bot** (la que lo creó en BotFather) debe tener Telegram Premium, o el bot tener usernames comprados en Fragment.
- Si Telegram lo rechaza, el bot lo desactiva solo y sigue con emojis normales. `/emojis` muestra el estado y `/emojioff` los quita.
- Se guardan en `emojis.json`.

## 5. Para dejarlo 24/7
Un VPS barato con `systemd` o `pm2`, o Docker. Haz copias con `/backup` (te envía la base de datos).

## API para revendedores (opcional)
Pon `API_PORT=8080` y sirve con HTTPS usando Caddy o Nginx. Asigna descuento con `/reseller id 15`.
