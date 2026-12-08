import asyncio
import logging
import re
import secrets
import time

from aiogram import BaseMiddleware, Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import BufferedInputFile, CallbackQuery, Message

import admin
import api
import binance
import chains
import config
import db
import emoji
import shop
from i18n import t
from ui import B, CUR, e, fdate, grid, kb, money

log = logging.getLogger("bot")
router = Router()
BOT_USERNAME = ""


class S(StatesGroup):
    tx = State()
    email = State()
    region = State()
    gift = State()
    amount = State()
    ob_email = State()


# ----------------------------------------------------------------- utilidades
async def show(ev, text, markup=None):
    """Edita el mensaje si viene de un botón; si no, responde."""
    if isinstance(ev, CallbackQuery):
        try:
            await ev.message.edit_text(text, reply_markup=markup)
        except TelegramBadRequest as ex:
            if "not modified" not in str(ex):
                await ev.message.answer(text, reply_markup=markup)
        await ev.answer()
    else:
        await ev.answer(text, reply_markup=markup)


def main_menu(u):
    rows = [
        [B(t(u, "store"), "store", c="g")],
        [B(t(u, "orders"), "orders", c="b"), B(t(u, "topup"), "topup", c="g")],
        [B(t(u, "settings"), "settings", c="b"), B(t(u, "support"), url=config.SUPPORT_URL, c="b")],
        [B(t(u, "refer"), "refer", c="g"), B(t(u, "language"), "lang", c="b")],
    ]
    if u["id"] in config.ADMIN_IDS:
        rows.append([B("🛠 Panel de administrador", "a:home", c="r")])
    return kb(rows)


def back(u, cb="home"):
    return [B(t(u, "back"), cb)]


def welcome(u):
    return t(u, "welcome", shop=e(config.SHOP_NAME), bal=money(u, u["balance"]))


STATUS = {
    "pending_payment": "🕓", "paid": "💳", "completed": "✅", "preorder": "⏳",
    "cancelled": "🚫", "expired": "⌛", "refunded": "↩️",
}


# ----------------------------------------------------------------- middleware
class Guard(BaseMiddleware):
    def __init__(self):
        self.last = {}

    async def __call__(self, handler, event, data):
        u = event.from_user
        if not u or u.is_bot:
            return await handler(event, data)
        now = time.monotonic()
        if now - self.last.get(u.id, 0) < 0.3:  # anti-spam
            if isinstance(event, CallbackQuery):
                await event.answer()
            return
        self.last[u.id] = now
        row = await db.get_user(u.id) or await db.create_user(u.id, u.username)
        if (u.username or "") != (row["username"] or ""):
            await db.run("UPDATE users SET username=? WHERE id=?", (u.username, u.id))
            row["username"] = u.username
        if row["banned"] and u.id not in config.ADMIN_IDS:
            return
        data["user"] = row
        if (isinstance(event, CallbackQuery) and row["ob_step"] < OB_DONE and u.id not in config.ADMIN_IDS
                and not (event.data or "").startswith("ob:")):
            await event.answer(t(row, "ob_first"), show_alert=True)
            return
        return await handler(event, data)


# ----------------------------------------------------------------- inicio
@router.message(CommandStart())
async def start(m: Message, command: CommandObject, user: dict, state: FSMContext):
    await state.clear()
    arg = command.args or ""
    if arg.startswith("ref_") and not user["referrer"] and time.time() - user["joined"] < 300:
        try:
            rid = int(arg[4:])
        except ValueError:
            rid = 0
        if rid and rid != user["id"] and await db.get_user(rid):
            await db.run("UPDATE users SET referrer=? WHERE id=?", (rid, user["id"]))
    if user["ob_step"] < OB_DONE:
        return await ob_show(m, user)
    if arg.startswith("p_") and arg[2:].isdigit():
        text, markup = await product_view(user, int(arg[2:]), 1)
        if text:
            return await m.answer(text, reply_markup=markup)
    await m.answer(welcome(user), reply_markup=main_menu(user))


@router.callback_query(F.data == "home")
async def home(c: CallbackQuery, user: dict, state: FSMContext):
    await state.clear()
    await show(c, welcome(user), main_menu(user))


@router.callback_query(F.data == "noop")
async def noop(c: CallbackQuery):
    await c.answer()


# ----------------------------------------------------------------- configuración inicial (onboarding)
OB_DONE = 5
OB_EXPECT = {"lang": (0,), "cur": (1,), "next": (1,), "email": (2,), "skip": (2, 3), "chan": (3,), "terms": (4,)}


async def ob_set(uid, step):
    await db.run("UPDATE users SET ob_step=? WHERE id=?", (step, uid))
    return await db.get_user(uid)


async def ob_show(ev, user):
    step = user["ob_step"]
    if step == 3 and not config.CHANNEL_URL:  # sin canal configurado, se salta el paso
        user = await ob_set(user["id"], 4)
        step = 4
    if step == 0:
        txt = t("es", "ob_lang")
        rows = [[B("🇪🇸 Español", "ob:lang:es", c="g"), B("🇺🇸 English", "ob:lang:en", c="b")]]
    elif step == 1:
        cur = user["currency"]
        flag, name = CUR.get(cur, ("💱", cur))
        txt = t(user, "ob_cur", flag=flag, code=cur, name=name, ex=money(user, 1.0))
        btns = [B(("✅ " if k == cur else "") + f"{CUR.get(k, ('💱', k))[0]} {k}", f"ob:cur:{k}", c="g" if k == cur else "b")
                for k in config.RATES]
        rows = grid(btns, 2) + [[B(t(user, "ob_cont"), "ob:next", c="g")]]
    elif step == 2:
        txt = t(user, "ob_email")
        rows = [[B(t(user, "ob_add_email"), "ob:email", c="g")], [B(t(user, "ob_skip"), "ob:skip", c="b")]]
    elif step == 3:
        txt = t(user, "ob_chan")
        rows = [[B(t(user, "ob_join"), url=config.CHANNEL_URL, c="b")], [B(t(user, "ob_check"), "ob:chan", c="g")],
                [B(t(user, "ob_skip"), "ob:skip", c="b")]]
    else:
        txt = t(user, "ob_terms")
        rows = [[B(t(user, "ob_agree"), "ob:terms", c="g")], [B(t(user, "ob_full"), url=config.SUPPORT_URL, c="b")]]
    await show(ev, txt, kb(rows))


async def ob_finish(ev, user):
    name = e(ev.from_user.first_name or "")
    await show(ev, t(user, "ob_ready", name=name) + "\n\n" + welcome(user), main_menu(user))


@router.callback_query(F.data.startswith("ob:"))
async def ob_cb(c: CallbackQuery, user: dict, state: FSMContext, bot: Bot):
    parts = c.data.split(":")
    act = parts[1]
    if user["ob_step"] not in OB_EXPECT.get(act, ()):  # botón viejo: solo muestra el paso actual
        return await ob_finish(c, user) if user["ob_step"] >= OB_DONE else await ob_show(c, user)
    if act == "lang" and parts[2] in ("es", "en"):
        await db.run("UPDATE users SET lang=? WHERE id=?", (parts[2], user["id"]))
        user = await ob_set(user["id"], 1)
    elif act == "cur":
        if parts[2] in config.RATES:
            await db.run("UPDATE users SET currency=? WHERE id=?", (parts[2], user["id"]))
        user = await db.get_user(user["id"])
    elif act == "next":
        user = await ob_set(user["id"], 2)
    elif act == "skip":
        user = await ob_set(user["id"], user["ob_step"] + 1)
    elif act == "email":
        await state.set_state(S.ob_email)
        await c.message.answer(t(user, "ask_email"))
        return await c.answer()
    elif act == "chan":
        if config.CHANNEL_ID:
            try:
                m = await bot.get_chat_member(config.CHANNEL_ID, user["id"])
                joined = m.status in ("member", "administrator", "creator")
            except Exception:
                log.warning("No pude verificar el canal (¿el bot es admin del canal?). Se deja pasar.")
                joined = True
            if not joined:
                return await c.answer(t(user, "ob_not_joined"), show_alert=True)
        user = await ob_set(user["id"], 4)
    elif act == "terms":
        user = await ob_set(user["id"], OB_DONE)
        return await ob_finish(c, user)
    await ob_show(c, user)


@router.message(S.ob_email, F.text)
async def ob_email_msg(m: Message, user: dict, state: FSMContext):
    v = m.text.strip()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", v):
        return await m.answer(t(user, "email_invalid"))
    await db.run("UPDATE users SET email=? WHERE id=?", (v, user["id"]))
    await state.clear()
    user = await ob_set(user["id"], 3)
    await m.answer(t(user, "saved"))
    await ob_show(m, user)


# ----------------------------------------------------------------- tienda
PAGE = 8


def stock_color(st):
    """rojo = agotado · verde = poco stock · azul = buen stock"""
    return "r" if st <= 0 else "g" if st < 10 else "b"


@router.callback_query(F.data == "store")
async def store(c: CallbackQuery, user: dict):
    cats = await db.q("SELECT c.* FROM categories c WHERE c.active=1 AND EXISTS "
                      "(SELECT 1 FROM products p WHERE p.cat_id=c.id AND p.active=1) ORDER BY c.id")
    if not cats:
        return await show(c, t(user, "empty"), kb([back(user)]))
    if user["group_cat"]:
        palette = ["g", "b"]
        btns = [B(f"📂 {x['name']}", f"cat:{x['id']}:0", c=palette[i % 2]) for i, x in enumerate(cats)]
        return await show(c, t(user, "cats"), kb(grid(btns, 1 if user["grid"] == 1 else 2) + [back(user)]))
    await show_products(c, user, None, 0)


async def show_products(c, user, cat_id, page=0):
    if cat_id:
        prods = await db.q("SELECT * FROM products WHERE cat_id=? AND active=1 ORDER BY id", (cat_id,))
        cat = await db.q1("SELECT name FROM categories WHERE id=?", (cat_id,))
        title = cat["name"] if cat else ""
    else:
        prods = await db.q("SELECT * FROM products WHERE active=1 ORDER BY id")
        title = t(user, "store")
    pages = max(1, -(-len(prods) // PAGE))
    page = max(0, min(page, pages - 1))
    rows = []
    for p in prods[page * PAGE:(page + 1) * PAGE]:
        st = await shop.stock_count(p["id"])
        label = f"{p['name']} — {money(user, shop.user_price(user, p))} ({t(user, 'stock_btn', n=st)})"
        rows.append([B(label, f"prod:{p['id']}", c=stock_color(st))])
    base = f"cat:{cat_id}" if cat_id else "all"
    nav = [B(t(user, "refresh"), f"{base}:{page}", c="g")]
    if page > 0:
        nav.insert(0, B(t(user, "prev"), f"{base}:{page - 1}", c="b"))
    if page < pages - 1:
        nav.append(B(t(user, "next"), f"{base}:{page + 1}", c="b"))
    rows.append(nav)
    rows.append(back(user, "store" if cat_id else "home"))
    head = t(user, "prods", cat=e(title)) + (f"  ·  {page + 1}/{pages}" if pages > 1 else "")
    text = f"{head}\n{t(user, 'legend')}\n<i>{t(user, 'updated', time=time.strftime('%H:%M:%S'))}</i>"
    if not prods:
        text = t(user, "empty")
    await show(c, text, kb(rows))


@router.callback_query(F.data.startswith("cat:"))
async def cat(c: CallbackQuery, user: dict):
    p = c.data.split(":")
    await show_products(c, user, int(p[1]), int(p[2]) if len(p) > 2 else 0)


@router.callback_query(F.data.startswith("all:"))
async def all_products(c: CallbackQuery, user: dict):
    await show_products(c, user, None, int(c.data.split(":")[1]))


async def product_view(user, pid, qty):
    p = await db.q1("SELECT * FROM products WHERE id=? AND active=1", (pid,))
    if not p:
        return None, None
    st = await shop.stock_count(pid)
    if not p["preorder"] and st > 0:
        qty = min(qty, st)
    qty = max(1, min(qty, 50))
    price = shop.user_price(user, p)
    lines = [f"<b>{e(p['name'])}</b>"]
    if p["description"]:
        lines.append(f"<blockquote>{e(p['description'])}</blockquote>")
    lines.append(t(user, "price_each", p=money(user, price, eq=True)))
    if st > 0:
        lines.append(t(user, "in_stock", n=st))
    elif p["preorder"]:
        lines.append(t(user, "sold_out"))
    else:
        lines.append(t(user, "sold_out_np"))
    can_buy = st > 0 or p["preorder"]
    if can_buy:
        lines.append("")
        lines.append(t(user, "qty", q=qty))
        lines.append(t(user, "total", t=money(user, price * qty, eq=True)))
    rows = []
    if can_buy:
        rows.append([B("➖", f"q:{pid}:{qty - 1}"), B(str(qty), "noop"), B("➕", f"q:{pid}:{qty + 1}")])
        label = t(user, "reserve") if st < qty else t(user, "buy")
        rows.append([B(label, f"buy:{pid}:{qty}")])
    rows.append([B(t(user, "copy_link"), copy=f"https://t.me/{BOT_USERNAME}?start=p_{pid}")])
    if p["description"] or p["note"]:
        rows.append([B(t(user, "note"), f"note:{pid}")])
    rows.append(back(user, f"cat:{p['cat_id']}:0" if user["group_cat"] else "all:0"))
    return "\n".join(lines), kb(rows)


@router.callback_query(F.data.startswith("prod:"))
async def prod(c: CallbackQuery, user: dict):
    text, markup = await product_view(user, int(c.data[5:]), 1)
    if not text:
        return await c.answer(t(user, "not_found"), show_alert=True)
    await show(c, text, markup)


@router.callback_query(F.data.startswith("q:"))
async def qty(c: CallbackQuery, user: dict):
    _, pid, n = c.data.split(":")
    text, markup = await product_view(user, int(pid), int(n))
    if text:
        await show(c, text, markup)


@router.callback_query(F.data.startswith("note:"))
async def note(c: CallbackQuery, user: dict):
    pid = int(c.data[5:])
    p = await db.q1("SELECT * FROM products WHERE id=?", (pid,))
    if not p:
        return await c.answer()
    txt = f"📋 <b>{e(p['name'])}</b>\n\n"
    if p["description"]:
        txt += f"<b>{t(user, 'description')}</b>\n<blockquote>{e(p['description'])}</blockquote>\n\n"
    if p["note"]:
        txt += f"<b>{t(user, 'note_title')}</b>\n<blockquote expandable>{e(p['note'])}</blockquote>"
    await show(c, txt, kb([back(user, f"prod:{pid}")]))


# ----------------------------------------------------------------- compra
@router.callback_query(F.data.startswith("buy:"))
async def buy(c: CallbackQuery, user: dict):
    _, pid, n = c.data.split(":")
    pid, n = int(pid), int(n)
    p = await db.q1("SELECT * FROM products WHERE id=? AND active=1", (pid,))
    if not p:
        return await c.answer(t(user, "not_found"), show_alert=True)
    st = await shop.stock_count(pid)
    if not p["preorder"] and n > st:
        return await c.answer(t(user, "no_stock"), show_alert=True)
    total = round(shop.user_price(user, p) * n, 2)
    txt = t(user, "confirm", name=e(p["name"]), q=n, total=money(user, total), bal=money(user, user["balance"]))
    if n > st:
        txt += "\n\n" + t(user, "preorder_warn", n=n - st)
    rows = []
    if user["balance"] >= total:
        rows.append([B(t(user, "pay_balance"), f"pay:bal:{pid}:{n}")])
    if config.BINANCE_PAY_ID:
        rows.append([B(t(user, "pay_binance"), f"pay:bin:{pid}:{n}")])
    rows.append(back(user, f"prod:{pid}"))
    await show(c, txt, kb(rows))


@router.callback_query(F.data.startswith("pay:"))
async def pay(c: CallbackQuery, user: dict, state: FSMContext, bot: Bot):
    _, method, pid, n = c.data.split(":")
    pid, n = int(pid), int(n)
    if method == "bal":
        res = await shop.purchase_balance(bot, user, pid, n)
        if not res["ok"]:
            return await c.answer(t(user, "err_" + res["error"]), show_alert=True)
        return await show(c, t(user, "order_done", id=res["order_id"]),
                          kb([[B(t(user, "orders"), "orders"), B(t(user, "store"), "store")]]))
    p = await db.q1("SELECT * FROM products WHERE id=? AND active=1", (pid,))
    if not p:
        return await c.answer(t(user, "not_found"), show_alert=True)
    st = await shop.stock_count(pid)
    if not p["preorder"] and n > st:
        return await c.answer(t(user, "no_stock"), show_alert=True)
    total = round(shop.user_price(user, p) * n, 2)
    oid = await shop.create_order(user["id"], pid, n, total, "binance", "pending_payment")
    inv = await shop.new_invoice(user["id"], "order", total, oid)
    label = t(user, "inv_order", id=oid, name=e(p["name"]), q=n, total=money(user, total))
    if n > st:
        label += "\n" + t(user, "preorder_warn", n=n - st)
    await send_invoice(c, user, inv, label, state)


async def send_invoice(ev, user, inv, label, state: FSMContext):
    m = inv.get("method") or "binance"
    meta = config.METHODS[m]
    if m == "binance":
        txt = t(user, "invoice", label=label, pay=f"{inv['pay_amount']:.3f}", acc=e(config.BINANCE_ACCOUNT_NAME),
                pid=e(config.BINANCE_PAY_ID), mins=config.INVOICE_MINUTES)
        pay = f"{inv['pay_amount']:.3f}"
        copy_rows = [[B(t(user, "copy_amount"), copy=pay, c="b")], [B(t(user, "copy_id"), copy=config.BINANCE_PAY_ID, c="b")]]
    else:
        pay = (f"{inv['pay_amount']:.8f}".rstrip("0").rstrip(".")) if m == "ltc" else f"{inv['pay_amount']:.3f}"
        txt = t(user, "invoice_chain", title=meta["label"].upper(), label=label, pay=pay, coin=meta["coin"],
                net=meta["net"], addr=e(meta["addr"]), steps=t(user, "steps_" + m), warn=t(user, "warn_" + m),
                mins=config.INVOICE_MINUTES)
        copy_rows = [[B(t(user, "copy_amount"), copy=pay, c="b")], [B(t(user, "copy_addr"), copy=meta["addr"], c="b")]]
    action = [B(t(user, "verify_now"), f"chk:{inv['id']}", c="g")] if m == "ton" else [B(t(user, "send_tx"), f"txid:{inv['id']}", c="g")]
    await show(ev, txt, kb(copy_rows + [action, [B(t(user, "cancel_pay"), f"cinv:{inv['id']}", c="r")]]))
    if m != "ton":
        await state.set_state(S.tx)
        await state.update_data(inv=inv["id"])


@router.callback_query(F.data.startswith("txid:"))
async def ask_tx(c: CallbackQuery, user: dict, state: FSMContext):
    await state.set_state(S.tx)
    await state.update_data(inv=int(c.data[5:]))
    await c.message.answer(t(user, "ask_tx"))
    await c.answer()


@router.callback_query(F.data.startswith("chk:"))
async def chk(c: CallbackQuery, user: dict, state: FSMContext, bot: Bot):
    await c.answer()
    if await process_tx(bot, c.message, user, int(c.data[4:]), ""):
        await state.clear()


@router.callback_query(F.data.startswith("cinv:"))
async def cancel_inv(c: CallbackQuery, user: dict, state: FSMContext):
    iid = int(c.data[5:])
    inv = await db.q1("SELECT * FROM invoices WHERE id=? AND user_id=?", (iid, user["id"]))
    if inv and inv["status"] == "open":
        await db.run("UPDATE invoices SET status='cancelled' WHERE id=?", (iid,))
        if inv["order_id"]:
            await db.run("UPDATE orders SET status='cancelled' WHERE id=? AND status='pending_payment'", (inv["order_id"],))
    await state.clear()
    await show(c, t(user, "cancelled"), kb([back(user)]))


def bar(pct):
    n = pct // 10
    return "▓" * n + "░" * (10 - n)


WAIT_MAX = 90   # segundos máximos buscando el pago
WAIT_STEP = 6   # cada cuántos segundos reintenta


async def verify(inv, txid):
    """Devuelve (estado, id_canónico): ok | pending | notfound | manual."""
    m = inv.get("method") or "binance"
    if m == "binance":
        if not (config.BINANCE_API_KEY and config.BINANCE_API_SECRET):
            return "manual", None
        found = await binance.find_payment(txid, inv["pay_amount"], (inv["created"] - 120) * 1000)
        return ("ok", txid) if found else ("notfound", None)
    return await chains.check(m, inv, txid)


async def process_tx(bot: Bot, m: Message, user: dict, inv_id: int, txid: str) -> bool:
    """True si la factura quedó resuelta (pagada o en revisión)."""
    inv = await db.q1("SELECT * FROM invoices WHERE id=? AND user_id=?", (inv_id, user["id"]))
    if not inv or inv["status"] != "open":
        await m.answer(t(user, "inv_closed"))
        return True
    if inv["expires"] < shop.now():
        await m.answer(t(user, "inv_expired"))
        return True
    if inv["attempts"] >= 8:
        await m.answer(t(user, "too_many"))
        return True
    if txid and await db.q1("SELECT 1 FROM used_tx WHERE txid=?", (txid.lower(),)):
        await m.answer(t(user, "tx_used"))
        return False
    await db.run("UPDATE invoices SET attempts=attempts+1 WHERE id=?", (inv_id,))
    shown = txid or "—"
    msg = await m.answer(t(user, "verifying", tx=e(shown), bar=bar(0), pct=0))

    async def manual():
        ref = txid or f"manual-{inv_id}"
        await db.run("UPDATE invoices SET status='review',txid=? WHERE id=?", (ref, inv_id))
        await msg.edit_text(t(user, "manual_review"))
        meth = config.METHODS.get(inv.get("method") or "binance", {}).get("label", "")
        await shop.admin_notify(
            bot, f"🔎 <b>Pago por revisar</b>\nFactura #{inv_id} · {meth} · {inv['kind']} · <b>{inv['pay_amount']:.6g}</b>\n"
                 f"Usuario: <code>{user['id']}</code>\nTxID: <code>{e(ref)}</code>",
            kb([[B("✅ Aprobar", f"adm_ok:{inv_id}", c="g"), B("❌ Rechazar", f"adm_no:{inv_id}", c="r")]]))

    # Binance Pay sin API Key no se puede comprobar solo: va directo a revisión (sin simular una verificación).
    if (inv.get("method") or "binance") == "binance" and not (config.BINANCE_API_KEY and config.BINANCE_API_SECRET):
        await manual()
        return True

    # Verificación real con reintentos: el historial de Binance/la red puede tardar en mostrar el pago.
    t0 = time.monotonic()
    status, cid = "notfound", None
    while True:
        try:
            status, cid = await verify(inv, txid)
        except Exception:
            log.exception("verificación de pago")
            status, cid = "manual", None  # si la API/red falla, pasa a revisión manual
        if status in ("ok", "manual"):
            break
        waited = time.monotonic() - t0
        if waited + WAIT_STEP > WAIT_MAX:
            break
        try:
            await msg.edit_text(t(user, "verifying", tx=e(shown), bar=bar(min(95, int(waited / WAIT_MAX * 100))),
                                  pct=min(95, int(waited / WAIT_MAX * 100))))
        except Exception:
            pass
        await asyncio.sleep(WAIT_STEP)
    if status == "manual":
        await manual()
        return True
    if status == "ok":
        if await shop.confirm_invoice(bot, inv, (cid or txid).lower()):
            await msg.edit_text(t(user, "pay_ok"))
            return True
        await msg.edit_text(t(user, "tx_used"))
        return False
    await msg.edit_text(t(user, "pay_pending" if status == "pending" else "pay_not_found"))
    return False


TXRE = re.compile(r"^[A-Za-z0-9_\-]{6,70}$")


@router.message(S.tx, F.text)
async def got_tx(m: Message, user: dict, state: FSMContext, bot: Bot):
    txt = m.text.strip()
    if not TXRE.match(txt):
        return await m.answer(t(user, "tx_invalid"))
    data = await state.get_data()
    if await process_tx(bot, m, user, data.get("inv", 0), txt):
        await state.clear()


# ----------------------------------------------------------------- pedidos
@router.callback_query(F.data == "orders")
async def orders(c: CallbackQuery, user: dict):
    rows = await db.q("SELECT o.*, p.name FROM orders o JOIN products p ON p.id=o.product_id "
                      "WHERE o.user_id=? ORDER BY o.id DESC LIMIT 10", (user["id"],))
    if not rows:
        return await show(c, t(user, "no_orders"), kb([back(user)]))
    btns = [[B(f"{STATUS.get(o['status'], '•')} #{o['id']} · {o['name']} x{o['qty']}", f"ord:{o['id']}")] for o in rows]
    await show(c, t(user, "orders_title"), kb(btns + [back(user)]))


@router.callback_query(F.data.startswith("ord:"))
async def order_detail(c: CallbackQuery, user: dict):
    oid = int(c.data[4:])
    o = await db.q1("SELECT o.*, p.name FROM orders o JOIN products p ON p.id=o.product_id "
                    "WHERE o.id=? AND o.user_id=?", (oid, user["id"]))
    if not o:
        return await c.answer()
    items = await db.q("SELECT data FROM stock WHERE order_id=?", (oid,))
    txt = t(user, "order_detail", id=oid, st=STATUS.get(o["status"], "") + " " + t(user, "st_" + o["status"]),
            name=e(o["name"]), q=o["qty"], d=o["delivered"], total=money(user, o["total"]), date=fdate(o["created"]))
    body = "\n".join(f"<code>{e(i['data'])}</code>" for i in items)
    if body and len(txt + body) < 3800:
        txt += "\n\n" + body
    elif body:
        await c.message.answer_document(BufferedInputFile("\n".join(i["data"] for i in items).encode(),
                                                          filename=f"pedido_{oid}.txt"))
    await show(c, txt, kb([back(user, "orders")]))


# ----------------------------------------------------------------- billetera
METHOD_ICON = {"binance": ("🟡 Binance Pay", "g"), "bep20": ("🟨 USDT (BEP20)", "g"),
               "ton": ("💎 USDT (TON)", "b"), "ltc": ("🪙 Litecoin (LTC)", "b")}


@router.callback_query(F.data == "topup")
async def topup(c: CallbackQuery, user: dict, state: FSMContext):
    await state.clear()
    ms = config.enabled_methods()
    if not ms:
        return await show(c, t(user, "no_binance"), kb([back(user)]))
    rows = [[B(METHOD_ICON[k][0], f"tm:{k}", c=METHOD_ICON[k][1])] for k in ms]
    await show(c, t(user, "topup_title", bal=money(user, user["balance"])), kb(rows + [back(user)]))


@router.callback_query(F.data.startswith("tm:"))
async def topup_method(c: CallbackQuery, user: dict, state: FSMContext):
    m = c.data[3:]
    if m not in config.enabled_methods():
        return await c.answer(t(user, "no_method"), show_alert=True)
    rows = [[B(f"${a}", f"dep:{m}:{a}", c="g") for a in (5, 10, 25, 50)], [B(t(user, "other_amount"), f"depx:{m}", c="b")],
            back(user, "topup")]
    await show(c, t(user, "topup_amount", label=config.METHODS[m]["label"], min=config.MIN_DEPOSIT), kb(rows))


@router.callback_query(F.data.startswith("depx:"))
async def dep_other(c: CallbackQuery, user: dict, state: FSMContext):
    await state.set_state(S.amount)
    await state.update_data(method=c.data[5:])
    await c.message.answer(t(user, "ask_amount", min=config.MIN_DEPOSIT))
    await c.answer()


async def start_deposit(ev, user, amount, state, method="binance"):
    if method not in config.enabled_methods():
        return await show(ev, t(user, "no_method"), kb([back(user)]))
    label = t(user, "inv_deposit", amt=f"{amount:.2f}")
    pay = None
    if method == "ltc":
        try:
            price = await chains.ltc_price_usd()
        except Exception:
            log.exception("precio LTC")
            return await show(ev, t(user, "ltc_price_fail"), kb([back(user, "topup")]))
        pay = round(amount / price, 8)
        label += f"\n💱 1 LTC ≈ ${price:,.2f}"
    inv = await shop.new_invoice(user["id"], "deposit", float(amount), method=method, pay_amount=pay)
    await send_invoice(ev, user, inv, label, state)


@router.callback_query(F.data.startswith("dep:"))
async def dep(c: CallbackQuery, user: dict, state: FSMContext):
    _, m, a = c.data.split(":")
    await start_deposit(c, user, float(a), state, m)


@router.message(S.amount, F.text)
async def dep_amount(m: Message, user: dict, state: FSMContext):
    try:
        amt = round(float(m.text.replace(",", ".").strip()), 2)
        assert config.MIN_DEPOSIT <= amt <= 10000
    except Exception:
        return await m.answer(t(user, "amount_invalid", min=config.MIN_DEPOSIT))
    method = (await state.get_data()).get("method", "binance")
    await start_deposit(m, user, amt, state, method)


@router.callback_query(F.data == "deposits")
async def deposits(c: CallbackQuery, user: dict):
    rows = await db.q("SELECT * FROM invoices WHERE user_id=? AND kind='deposit' ORDER BY id DESC LIMIT 10", (user["id"],))
    if not rows:
        return await show(c, t(user, "no_deposits"), kb([back(user, "settings")]))
    lines = [f"{'✅' if r['status'] == 'paid' else '🕓' if r['status'] in ('open', 'review') else '🚫'} "
             f"#{r['id']} · {r['pay_amount']:.3f} USDT · {fdate(r['created'])}" for r in rows]
    await show(c, t(user, "deposits_title") + "\n\n" + "\n".join(lines), kb([back(user, "settings")]))


# ----------------------------------------------------------------- referidos / idioma
@router.callback_query(F.data == "refer")
async def refer(c: CallbackQuery, user: dict):
    n = await db.val("SELECT COUNT(*) FROM users WHERE referrer=?", (user["id"],))
    earned = await db.val("SELECT SUM(amount) FROM ledger WHERE user_id=? AND reason LIKE 'ref:%'", (user["id"],), 0.0)
    link = f"https://t.me/{BOT_USERNAME}?start=ref_{user['id']}"
    await show(c, t(user, "refer_text", pct=f"{config.REF_PERCENT:g}", n=n, earned=money(user, earned), link=link),
               kb([[B(t(user, "copy_link"), copy=link)], back(user)]))


@router.callback_query(F.data == "lang")
async def lang(c: CallbackQuery, user: dict):
    await show(c, t(user, "choose_lang"), kb([[B("🇪🇸 Español", "langset:es"), B("🇺🇸 English", "langset:en")], back(user)]))


@router.callback_query(F.data.startswith("langset:"))
async def langset(c: CallbackQuery, user: dict):
    await db.run("UPDATE users SET lang=? WHERE id=?", (c.data[8:], user["id"]))
    user = await db.get_user(user["id"])
    await show(c, welcome(user), main_menu(user))


# ----------------------------------------------------------------- ajustes
def settings_view(u):
    flag = "🇪🇸 Español (Spanish)" if u["lang"] == "es" else "🇺🇸 English"
    txt = t(u, "profile", id=u["id"], user=f"@{u['username']}" if u["username"] else "—",
            email=e(u["email"]) if u["email"] else t(u, "not_set"), bal=money(u, u["balance"]), cur=u["currency"],
            lang=flag, region=e(u["region"]) if u["region"] else t(u, "not_set"),
            notif=t(u, "on") if u["notify"] else t(u, "off"), joined=fdate(u["joined"]))
    rows = grid([
        B(t(u, "b_stats"), "stats"), B(t(u, "orders"), "orders"),
        B(t(u, "language"), "lang"), B(t(u, "b_notif"), "notif"),
        B(t(u, "b_email"), "email"), B(t(u, "b_deposits"), "deposits"),
        B(t(u, "b_region"), "region"), B(t(u, "b_gift"), "gift"),
        B(t(u, "b_tutorial"), "tutorial"), B(t(u, "b_prices"), "prices"),
        B(t(u, "b_currency"), "cur"), B(t(u, "b_view"), "view"),
        B(t(u, "b_group"), "groupcat"), B(t(u, "b_api"), "api"),
    ], 2)
    return txt, kb(rows + [back(u)])


@router.callback_query(F.data == "settings")
async def settings(c: CallbackQuery, user: dict, state: FSMContext):
    await state.clear()
    txt, markup = settings_view(user)
    await show(c, txt, markup)


async def refresh_settings(c, uid):
    u = await db.get_user(uid)
    txt, markup = settings_view(u)
    await show(c, txt, markup)


@router.callback_query(F.data == "stats")
async def stats(c: CallbackQuery, user: dict):
    uid = user["id"]
    n = await db.val("SELECT COUNT(*) FROM orders WHERE user_id=? AND status IN ('paid','completed','preorder')", (uid,))
    spent = await db.val("SELECT SUM(total) FROM orders WHERE user_id=? AND status IN ('paid','completed','preorder')", (uid,), 0.0)
    dep_total = await db.val("SELECT SUM(pay_amount) FROM invoices WHERE user_id=? AND kind='deposit' AND status='paid'", (uid,), 0.0)
    refs = await db.val("SELECT COUNT(*) FROM users WHERE referrer=?", (uid,))
    earned = await db.val("SELECT SUM(amount) FROM ledger WHERE user_id=? AND reason LIKE 'ref:%'", (uid,), 0.0)
    await show(c, t(user, "stats_text", n=n, spent=money(user, spent), dep=money(user, dep_total), refs=refs,
                    earned=money(user, earned)), kb([back(user, "settings")]))


@router.callback_query(F.data == "notif")
async def notif(c: CallbackQuery, user: dict):
    await db.run("UPDATE users SET notify=? WHERE id=?", (0 if user["notify"] else 1, user["id"]))
    await refresh_settings(c, user["id"])


@router.callback_query(F.data == "view")
async def view(c: CallbackQuery, user: dict):
    await db.run("UPDATE users SET grid=? WHERE id=?", (2 if user["grid"] == 1 else 1, user["id"]))
    await refresh_settings(c, user["id"])


@router.callback_query(F.data == "groupcat")
async def groupcat(c: CallbackQuery, user: dict):
    await db.run("UPDATE users SET group_cat=? WHERE id=?", (0 if user["group_cat"] else 1, user["id"]))
    await refresh_settings(c, user["id"])


@router.callback_query(F.data == "cur")
async def cur(c: CallbackQuery, user: dict):
    btns = [B(("✅ " if k == user["currency"] else "") + k, f"curset:{k}") for k in config.RATES]
    await show(c, t(user, "choose_cur"), kb(grid(btns, 3) + [back(user, "settings")]))


@router.callback_query(F.data.startswith("curset:"))
async def curset(c: CallbackQuery, user: dict):
    k = c.data[7:]
    if k in config.RATES:
        await db.run("UPDATE users SET currency=? WHERE id=?", (k, user["id"]))
    await refresh_settings(c, user["id"])


async def ask(c, user, state, st, key):
    await state.set_state(st)
    await c.message.answer(t(user, key))
    await c.answer()


@router.callback_query(F.data == "email")
async def email_btn(c: CallbackQuery, user: dict, state: FSMContext):
    await ask(c, user, state, S.email, "ask_email")


@router.message(S.email, F.text)
async def email_set(m: Message, user: dict, state: FSMContext):
    v = m.text.strip()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", v):
        return await m.answer(t(user, "email_invalid"))
    await db.run("UPDATE users SET email=? WHERE id=?", (v, user["id"]))
    await state.clear()
    u = await db.get_user(user["id"])
    txt, markup = settings_view(u)
    await m.answer(t(u, "saved"))
    await m.answer(txt, reply_markup=markup)


@router.callback_query(F.data == "region")
async def region_btn(c: CallbackQuery, user: dict, state: FSMContext):
    await ask(c, user, state, S.region, "ask_region")


@router.message(S.region, F.text)
async def region_set(m: Message, user: dict, state: FSMContext):
    await db.run("UPDATE users SET region=? WHERE id=?", (m.text.strip()[:40], user["id"]))
    await state.clear()
    u = await db.get_user(user["id"])
    txt, markup = settings_view(u)
    await m.answer(t(u, "saved"))
    await m.answer(txt, reply_markup=markup)


@router.callback_query(F.data == "gift")
async def gift_btn(c: CallbackQuery, user: dict, state: FSMContext):
    await ask(c, user, state, S.gift, "ask_gift")


@router.message(S.gift, F.text)
async def gift_redeem(m: Message, user: dict, state: FSMContext):
    code = m.text.strip().upper()
    g = await db.q1("SELECT * FROM gifts WHERE code=?", (code,))
    if not g or g["uses"] <= 0:
        return await m.answer(t(user, "gift_invalid"))
    if await db.q1("SELECT 1 FROM gift_uses WHERE code=? AND user_id=?", (code, user["id"])):
        return await m.answer(t(user, "gift_used"))
    _, n = await db.run("UPDATE gifts SET uses=uses-1 WHERE code=? AND uses>0", (code,))
    if not n:
        return await m.answer(t(user, "gift_invalid"))
    await db.run("INSERT INTO gift_uses(code,user_id) VALUES(?,?)", (code, user["id"]))
    await shop.add_balance(user["id"], g["amount"], f"gift:{code}")
    await state.clear()
    await m.answer(t(user, "gift_ok", amt=money(user, g["amount"])))


@router.callback_query(F.data == "tutorial")
async def tutorial(c: CallbackQuery, user: dict):
    await show(c, t(user, "tutorial_text"), kb([back(user, "settings")]))


@router.callback_query(F.data == "prices")
async def prices(c: CallbackQuery, user: dict):
    cats = await db.q("SELECT * FROM categories WHERE active=1 ORDER BY id")
    out = [t(user, "prices_title")]
    for ct in cats:
        prods = await db.q("SELECT * FROM products WHERE cat_id=? AND active=1 ORDER BY id", (ct["id"],))
        if not prods:
            continue
        out.append(f"\n<b>📂 {e(ct['name'])}</b>")
        for p in prods:
            st = await shop.stock_count(p["id"])
            out.append(f"• {e(p['name'])} — <b>{money(user, shop.user_price(user, p))}</b> "
                       f"({t(user, 'stock_short', n=st) if st else t(user, 'preorder_short')})")
    text = "\n".join(out)
    await c.message.answer(text[:4000])
    await c.answer()


@router.callback_query(F.data == "api")
async def api_btn(c: CallbackQuery, user: dict):
    key = user["api_key"]
    txt = t(user, "api_text", disc=f"{user['reseller_discount']:g}",
            key=f"<code>{key}</code>" if key else t(user, "not_set"),
            doc=t(user, "api_doc") if config.API_PORT else t(user, "api_off"))
    rows = [[B(t(user, "api_gen") if not key else t(user, "api_regen"), "apigen")], back(user, "settings")]
    await show(c, txt, kb(rows))


@router.callback_query(F.data == "apigen")
async def apigen(c: CallbackQuery, user: dict):
    await db.run("UPDATE users SET api_key=? WHERE id=?", (secrets.token_urlsafe(24), user["id"]))
    await api_btn(c, await db.get_user(user["id"]))


# ----------------------------------------------------------------- respaldo: ID suelto sin estado
@router.message(F.text.regexp(r"^[A-Za-z0-9_\-]{8,70}$"))
async def loose_tx(m: Message, user: dict, state: FSMContext, bot: Bot):
    """Si el cliente pega el ID sin pulsar el botón (p. ej. tras reiniciar el bot)."""
    inv = await db.q1("SELECT * FROM invoices WHERE user_id=? AND status='open' ORDER BY id DESC LIMIT 1", (user["id"],))
    if inv:
        await process_tx(bot, m, user, inv["id"], m.text.strip())


# ----------------------------------------------------------------- tareas de fondo
async def expiry_loop(bot: Bot):
    while True:
        try:
            for inv in await db.q("SELECT * FROM invoices WHERE status='open' AND expires<?", (shop.now(),)):
                _, n = await db.run("UPDATE invoices SET status='expired' WHERE id=? AND status='open'", (inv["id"],))
                if n:
                    if inv["order_id"]:
                        await db.run("UPDATE orders SET status='expired' WHERE id=? AND status='pending_payment'", (inv["order_id"],))
                    u = await db.get_user(inv["user_id"])
                    await shop.safe_send(bot, inv["user_id"], t(u, "inv_expired_note", id=inv["id"]))
        except Exception:
            log.exception("expiry_loop")
        await asyncio.sleep(60)


async def main():
    global BOT_USERNAME
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if not config.BOT_TOKEN:
        raise SystemExit("Falta BOT_TOKEN en el archivo .env")
    await db.init()
    bot = Bot(config.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    BOT_USERNAME = (await bot.me()).username
    emoji.load()
    bot.session.middleware(emoji.AnimatedEmoji())
    dp = Dispatcher(storage=MemoryStorage())
    guard = Guard()
    dp.message.outer_middleware(guard)
    dp.callback_query.outer_middleware(guard)
    dp.include_router(admin.router)
    dp.include_router(router)
    asyncio.create_task(expiry_loop(bot))
    if config.API_PORT:
        await api.start(bot)
    log.info("Emojis animados: %s", f"{len(emoji.MAP)} conectados" if emoji.MAP else "sin pack (usa /emojipack)")
    log.info("Bot @%s iniciado. Modo de pagos: %s", BOT_USERNAME,
             "Binance API (automático)" if config.BINANCE_API_KEY else "manual (aprobación del admin)")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
