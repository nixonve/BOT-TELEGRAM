"""Verificación de pagos recibidos por Binance Pay usando la API oficial (solo lectura)."""
import hmac
import hashlib
import time
from urllib.parse import urlencode
import aiohttp
import config

BASE = "https://api.binance.com"


async def pay_transactions(start_ms: int, end_ms: int | None = None, limit: int = 100) -> list[dict]:
    params = {
        "startTime": start_ms,
        "endTime": end_ms or int(time.time() * 1000),
        "limit": limit,
        "timestamp": int(time.time() * 1000),
        "recvWindow": 10000,
    }
    qs = urlencode(params)
    sig = hmac.new(config.BINANCE_API_SECRET.encode(), qs.encode(), hashlib.sha256).hexdigest()
    url = f"{BASE}/sapi/v1/pay/transactions?{qs}&signature={sig}"
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(timeout=timeout) as s:
        async with s.get(url, headers={"X-MBX-APIKEY": config.BINANCE_API_KEY}) as r:
            data = await r.json(content_type=None)
            status = r.status
    ok = status == 200 and (data.get("success") is True or str(data.get("code")) == "000000")
    if not ok:
        raise RuntimeError(f"Binance Pay API error {status}: {data}")
    return data.get("data") or []


def _ids(t: dict) -> set[str]:
    out = set()
    for k in ("transactionId", "orderId", "prepayId", "merchantTradeNo", "id"):
        v = t.get(k)
        if v:
            out.add(str(v).strip())
    return out


async def find_payment(txid: str, pay_amount: float, since_ms: int) -> dict | None:
    """Busca un pago ENTRANTE en USDT con el monto exacto de la factura.
    Coincide por ID de transacción (o solo por monto único si ALLOW_AMOUNT_ONLY=1)."""
    txs = await pay_transactions(since_ms)
    txid = txid.strip()
    for t in txs:
        try:
            amt = float(t.get("amount", 0))
        except (TypeError, ValueError):
            continue
        if amt <= 0 or (t.get("currency") or "").upper() != "USDT":
            continue
        if abs(amt - pay_amount) > 0.0005:
            continue
        ids = _ids(t)
        if txid in ids or any(i.endswith(txid) for i in ids) or config.ALLOW_AMOUNT_ONLY:
            return t
    return None
