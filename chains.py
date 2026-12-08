"""Verificación de pagos on-chain (USDT BEP20, USDT TON, Litecoin) con APIs públicas.
check() devuelve (estado, id_canónico):  "ok" | "pending" | "notfound"
Cualquier error de red lanza excepción → el bot pasa el pago a revisión manual."""
import re
import aiohttp
import config

USDT_BSC = "0x55d398326f99059ff775485246999027b3197955"
TRANSFER_SIG = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
USDT_TON_MASTER = "b113a994b5024a16719f69139328eb759596c38a25f59028b146fecdc3621dfe"
LTC_APIS = ["https://litecoinspace.org/api"]
TIMEOUT = aiohttp.ClientTimeout(total=20)


async def _get(url, headers=None):
    async with aiohttp.ClientSession(timeout=TIMEOUT) as s:
        async with s.get(url, headers=headers or {}) as r:
            if r.status == 404:
                return None
            r.raise_for_status()
            return await r.json(content_type=None)


async def _rpc(method, params):
    async with aiohttp.ClientSession(timeout=TIMEOUT) as s:
        async with s.post(config.BSC_RPC, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}) as r:
            r.raise_for_status()
            return (await r.json()).get("result")


async def check_bep20(inv, txid):
    txid = txid.strip().lower()
    if not re.fullmatch(r"0x[0-9a-f]{64}", txid):
        return "notfound", None
    rc = await _rpc("eth_getTransactionReceipt", [txid])
    if not rc:
        return "notfound", None
    if rc.get("status") != "0x1":
        return "notfound", None
    mine = config.DEPOSIT_BEP20.lower()
    hit = False
    for lg in rc.get("logs", []):
        tp = lg.get("topics", [])
        if lg.get("address", "").lower() == USDT_BSC and len(tp) == 3 and tp[0] == TRANSFER_SIG:
            if ("0x" + tp[2][-40:]).lower() == mine:
                val = int(lg["data"], 16) / 1e18
                if abs(val - inv["pay_amount"]) <= 0.0005:
                    hit = True
    if not hit:
        return "notfound", None
    block = int(rc["blockNumber"], 16)
    latest = int(await _rpc("eth_blockNumber", []), 16)
    if latest - block < 2:
        return "pending", None
    blk = await _rpc("eth_getBlockByNumber", [rc["blockNumber"], False])
    if int(blk["timestamp"], 16) < inv["created"] - 120:  # pago anterior a la factura
        return "notfound", None
    return "ok", txid


async def check_ton(inv, txid):
    url = (f"https://toncenter.com/api/v3/jetton/transfers?owner_address={config.DEPOSIT_TON}"
           f"&direction=in&limit=50&sort=desc")
    hdr = {"X-API-Key": config.TONCENTER_API_KEY} if config.TONCENTER_API_KEY else {}
    data = await _get(url, hdr) or {}
    for tr in data.get("jetton_transfers", []):
        master = str(tr.get("jetton_master", "")).lower().replace("0:", "")
        if master != USDT_TON_MASTER:
            continue
        amt = int(tr.get("amount", 0)) / 1e6
        if abs(amt - inv["pay_amount"]) <= 0.0005 and int(tr.get("transaction_now", 0)) >= inv["created"] - 120:
            return "ok", tr["transaction_hash"]
    return "notfound", None


async def _ltc_tx(txid):
    for base in LTC_APIS:
        try:
            tx = await _get(f"{base}/tx/{txid}")
            if tx:
                return tx
        except Exception:
            continue
    return None


async def check_ltc(inv, txid):
    txid = txid.strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", txid):
        return "notfound", None
    tx = await _ltc_tx(txid)
    if not tx:
        return "notfound", None
    mine = config.DEPOSIT_LTC.lower()
    got = sum(o.get("value", 0) for o in tx.get("vout", []) if str(o.get("scriptpubkey_address", "")).lower() == mine) / 1e8
    if got < inv["pay_amount"] * 0.97:  # 3% de tolerancia por comisiones/redondeo
        return "notfound", None
    st = tx.get("status", {})
    if not st.get("confirmed"):
        return "pending", None
    if st.get("block_time", 0) < inv["created"] - 300:
        return "notfound", None
    return "ok", txid


async def ltc_price_usd() -> float:
    d = await _get("https://api.binance.com/api/v3/ticker/price?symbol=LTCUSDT")
    return float(d["price"])


async def check(method, inv, txid):
    if method == "bep20":
        return await check_bep20(inv, txid)
    if method == "ton":
        return await check_ton(inv, txid)
    if method == "ltc":
        return await check_ltc(inv, txid)
    raise ValueError(method)
