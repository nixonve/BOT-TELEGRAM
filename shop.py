"""Lógica de negocio: saldo, pedidos, entrega, facturas, referidos, alertas."""
import logging
import sqlite3
import time
import aiosqlite  # noqa: F401
from aiogram.types import BufferedInputFile
import config
import db
from i18n import t
from ui import e, money

log = logging.getLogger("shop")


def now() -> int:
    return int(time.time())


async def safe_send(bot, uid, text, markup=None):
    try:
        await bot.send_message(uid, text, reply_markup=markup)
        return True
    except Exception as ex:  # usuario bloqueó el bot, etc.
        log.debug("send fail %s: %s", uid, ex)
        return False


async def admin_notify(bot, text, markup=None):
    for aid in config.ADMIN_IDS:
        await safe_send(bot, aid, text, markup)


async def stock_count(pid) -> int:
    return await db.val("SELECT COUNT(*) FROM stock WHERE product_id=? AND sold=0", (pid,))


def user_price(user, product) -> float:
    return round(product["price"] * (1 - (user.get("reseller_discount") or 0) / 100), 2)


async def add_balance(uid, amount, reason):
    await db.run("UPDATE users SET balance=balance+? WHERE id=?", (amount, uid))
    await db.run("INSERT INTO ledger(user_id,amount,reason,ts) VALUES(?,?,?,?)", (uid, amount, reason, now()))


async def charge_balance(uid, amount, reason) -> bool:
    _, n = await db.run("UPDATE users SET balance=balance-? WHERE id=? AND balance>=?", (amount, uid, amount))
    if n:
        await db.run("INSERT INTO ledger(user_id,amount,reason,ts) VALUES(?,?,?,?)", (uid, -amount, reason, now()))
    return bool(n)


async def create_order(uid, pid, qty, total, method, status) -> int:
    oid, _ = await db.run(
        "INSERT INTO orders(user_id,product_id,qty,total,status,method,created) VALUES(?,?,?,?,?,?,?)",
        (uid, pid, qty, total, status, method, now()))
    return oid


async def deliver(oid):
    """Entrega lo que haya en stock. Devuelve (items_entregados, unidades_pendientes)."""
    o = await db.q1("SELECT * FROM orders WHERE id=?", (oid,))
    need = o["qty"] - o["delivered"]
    got = []
    if need > 0:
        rows = await db.q("SELECT id,data FROM stock WHERE product_id=? AND sold=0 ORDER BY id LIMIT ?",
                          (o["product_id"], need))
        for r in rows:
            _, n = await db.run("UPDATE stock SET sold=1,order_id=? WHERE id=? AND sold=0", (oid, r["id"]))
            if n:
                got.append(r["data"])
    delivered = o["delivered"] + len(got)
    status = "completed" if delivered >= o["qty"] else "preorder"
    await db.run("UPDATE orders SET delivered=?,status=? WHERE id=?", (delivered, status, oid))
    return got, o["qty"] - delivered


async def send_delivery(bot, uid, oid, name, got, left):
    u = await db.get_user(uid) or {"lang": "es"}
    head = t(u, "delivered_head", id=oid, name=e(name))
    if got:
        body = "\n".join(f"<code>{e(x)}</code>" for x in got)
        if len(body) > 3000:
            try:
                await bot.send_document(
                    uid, BufferedInputFile("\n".join(got).encode(), filename=f"pedido_{oid}.txt"),
                    caption=head + t(u, "delivered_file"))
            except Exception as ex:
                log.warning("doc fail %s", ex)
        else:
            await safe_send(bot, uid, head + body)
    if left:
        await safe_send(bot, uid, t(u, "preorder_left", n=left))


async def pay_referral(bot, uid, total, oid):
    u = await db.get_user(uid)
    if u and u["referrer"] and config.REF_PERCENT > 0:
        c = round(total * config.REF_PERCENT / 100, 3)
        await add_balance(u["referrer"], c, f"ref:{oid}")
        r = await db.get_user(u["referrer"])
        if r and r["notify"]:
            await safe_send(bot, r["id"], t(r, "ref_earned", amt=money(r, c)))


async def finish_order(bot, oid):
    o = await db.q1("SELECT * FROM orders WHERE id=?", (oid,))
    p = await db.q1("SELECT * FROM products WHERE id=?", (o["product_id"],))
    got, left = await deliver(oid)
    await send_delivery(bot, o["user_id"], oid, p["name"], got, left)
    await pay_referral(bot, o["user_id"], o["total"], oid)
    await admin_notify(bot, f"🛒 Venta #{oid} · {e(p['name'])} x{o['qty']} · ${o['total']:.2f} · usuario <code>{o['user_id']}</code>"
                            f"{' · ⏳ preventa' if left else ''}")
    st = await stock_count(p["id"])
    if st <= config.LOW_STOCK:
        await admin_notify(bot, f"⚠️ Stock bajo: <b>{e(p['name'])}</b> (id {p['id']}) → {st} disponibles")
    return got, left


async def purchase_balance(bot, user, pid, qty):
    """Compra pagando con saldo. Devuelve dict con ok / error."""
    p = await db.q1("SELECT * FROM products WHERE id=? AND active=1", (pid,))
    if not p:
        return {"ok": False, "error": "product_not_found"}
    st = await stock_count(pid)
    if not p["preorder"] and qty > st:
        return {"ok": False, "error": "out_of_stock"}
    total = round(user_price(user, p) * qty, 2)
    if not await charge_balance(user["id"], total, f"compra:{pid}x{qty}"):
        return {"ok": False, "error": "insufficient_balance"}
    oid = await create_order(user["id"], pid, qty, total, "balance", "paid")
    got, left = await finish_order(bot, oid)
    return {"ok": True, "order_id": oid, "items": got, "pending": left, "total": total}


async def fulfill_preorders(bot, pid):
    rows = await db.q("SELECT id FROM orders WHERE product_id=? AND status='preorder' ORDER BY id", (pid,))
    p = await db.q1("SELECT name FROM products WHERE id=?", (pid,))
    done = 0
    for r in rows:
        if await stock_count(pid) == 0:
            break
        o = await db.q1("SELECT user_id FROM orders WHERE id=?", (r["id"],))
        got, left = await deliver(r["id"])
        if got:
            done += 1
            await send_delivery(bot, o["user_id"], r["id"], p["name"], got, left)
    return done


# ---------- Facturas ----------
async def unique_amount(base: float) -> float:
    for k in range(100):
        c = round(base + k * 0.001, 3)
        if not await db.q1("SELECT 1 FROM invoices WHERE status='open' AND pay_amount=?", (c,)):
            return c
    return round(base + 0.1, 3)


async def new_invoice(uid, kind, amount, order_id=None, method="binance", pay_amount=None):
    """pay_amount: monto a pagar en la moneda del método (para LTC, ya convertido). Si es None, USDT con centavos únicos."""
    pay = pay_amount if pay_amount is not None else await unique_amount(round(amount, 3))
    iid, _ = await db.run(
        "INSERT INTO invoices(user_id,kind,order_id,amount,pay_amount,method,created,expires) VALUES(?,?,?,?,?,?,?,?)",
        (uid, kind, order_id, amount, pay, method, now(), now() + config.INVOICE_MINUTES * 60))
    return await db.q1("SELECT * FROM invoices WHERE id=?", (iid,))


async def confirm_invoice(bot, inv, txid) -> bool:
    """Marca la factura como pagada UNA sola vez y entrega / acredita."""
    try:
        await db.run("INSERT INTO used_tx(txid,invoice_id) VALUES(?,?)", (txid, inv["id"]))
    except sqlite3.IntegrityError:
        return False
    _, n = await db.run("UPDATE invoices SET status='paid',txid=? WHERE id=? AND status IN ('open','review')",
                        (txid, inv["id"]))
    if not n:
        await db.run("DELETE FROM used_tx WHERE txid=?", (txid,))
        return False
    u = await db.get_user(inv["user_id"])
    if inv["kind"] == "deposit":
        usdt = config.METHODS.get(inv.get("method") or "binance", {}).get("usd", True)
        credit = inv["pay_amount"] if usdt else inv["amount"]  # LTC: se acredita el monto en USD de la factura
        await add_balance(inv["user_id"], credit, f"deposito:{inv['id']}")
        await safe_send(bot, inv["user_id"], t(u, "deposit_ok", amt=money(u, credit)))
        meth = config.METHODS.get(inv.get("method") or "binance", {}).get("label", "")
        await admin_notify(bot, f"💳 Depósito #{inv['id']} · {meth} · ${credit:.3f} · usuario <code>{inv['user_id']}</code>")
    else:
        await db.run("UPDATE orders SET status='paid' WHERE id=?", (inv["order_id"],))
        await finish_order(bot, inv["order_id"])
    return True
