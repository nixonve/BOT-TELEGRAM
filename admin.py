"""Panel de administrador (solo IDs en ADMIN_IDS)."""
import asyncio
import secrets
import time

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, FSInputFile, Message

import config
import db
import emoji
import shop
from ui import B, e, kb

router = Router()
router.message.filter(lambda m: m.from_user and m.from_user.id in config.ADMIN_IDS)
router.callback_query.filter(lambda c: c.from_user and c.from_user.id in config.ADMIN_IDS)

HELP = """🛠 <b>Panel de administrador</b>

<b>Catálogo</b>
/addcat Nombre
/addproduct cat_id | nombre | precio | descripción | nota
/edit id campo valor  (name, price, description, note, cat_id, preorder on/off, active 1/0)
/products — lista con IDs y stock
/addstock id + líneas (una cuenta/clave por línea) o adjunta un .txt con el comando en el pie

<b>Ventas</b>
/orders — últimos pedidos
/refund id_pedido — reembolsa un pedido en preventa
/stats — estadísticas del negocio

<b>Clientes</b>
/user id · /addbalance id monto · /ban id · /unban id
/reseller id porcentaje_descuento
/gift monto usos — crea código de regalo
/broadcast texto — mensaje a todos

/backup — recibe la base de datos

<b>Emojis animados</b>
/emojipack enlace_o_nombre_del_pack — conecta un pack de emojis premium
/emojiset 🛒 ID — conecta un emoji suelto · /emojis — estado · /emojioff — quitar todos"""


@router.message(Command("admin"))
async def admin_home(m: Message, state: FSMContext):
    await state.clear()
    text, markup = await panel()
    await m.answer(text, reply_markup=markup)


@router.message(Command("help"))
async def admin_help(m: Message):
    await m.answer(HELP)


@router.message(Command("addcat"))
async def addcat(m: Message, command: CommandObject):
    if not command.args:
        return await m.answer("Uso: /addcat Nombre")
    cid, _ = await db.run("INSERT INTO categories(name) VALUES(?)", (command.args.strip(),))
    await m.answer(f"✅ Categoría creada con ID <b>{cid}</b>")


@router.message(Command("addproduct"))
async def addproduct(m: Message, command: CommandObject):
    parts = [x.strip() for x in (command.args or "").split("|")]
    try:
        cat_id, name, price = int(parts[0]), parts[1], float(parts[2])
    except Exception:
        return await m.answer("Uso: /addproduct cat_id | nombre | precio | descripción | nota\n"
                              "(descripción y nota son opcionales; usa \\n para saltos de línea)")
    desc = parts[3].replace("\\n", "\n") if len(parts) > 3 else ""
    note = parts[4].replace("\\n", "\n") if len(parts) > 4 else ""
    if not await db.q1("SELECT 1 FROM categories WHERE id=?", (cat_id,)):
        return await m.answer("❌ Esa categoría no existe. Crea una con /addcat")
    pid, _ = await db.run("INSERT INTO products(cat_id,name,price,description,note) VALUES(?,?,?,?,?)",
                          (cat_id, name, price, desc, note))
    await m.answer(f"✅ Producto creado con ID <b>{pid}</b>. Ahora carga stock: /addstock {pid}")


FIELDS = {"name": str, "price": float, "description": str, "note": str, "cat_id": int, "preorder": int, "active": int}


@router.message(Command("edit"))
async def edit(m: Message, command: CommandObject):
    a = (command.args or "").split(None, 2)
    try:
        pid, field, value = int(a[0]), a[1].lower(), a[2]
        assert field in FIELDS
        if field == "preorder":
            value = 1 if value.lower() in ("on", "1", "si", "sí") else 0
        else:
            value = FIELDS[field](value.replace("\\n", "\n") if FIELDS[field] is str else value)
    except Exception:
        return await m.answer("Uso: /edit id campo valor\nCampos: " + ", ".join(FIELDS))
    _, n = await db.run(f"UPDATE products SET {field}=? WHERE id=?", (value, pid))
    await m.answer("✅ Actualizado" if n else "❌ No existe ese producto")


@router.message(Command("products", "stock"))
async def products(m: Message):
    rows = await db.q("SELECT p.*, c.name AS cat FROM products p LEFT JOIN categories c ON c.id=p.cat_id ORDER BY p.id")
    if not rows:
        return await m.answer("Aún no hay productos. Usa /addcat y /addproduct")
    out = []
    for p in rows:
        st = await shop.stock_count(p["id"])
        pend = await db.val("SELECT SUM(qty-delivered) FROM orders WHERE product_id=? AND status='preorder'", (p["id"],))
        out.append(f"{'🟢' if p['active'] else '⚫'} <b>{p['id']}</b> · {e(p['name'])} · ${p['price']:.2f} · "
                   f"stock {st}" + (f" · ⏳{pend} en preventa" if pend else "") + f" · 📂{e(p['cat'])}")
    await m.answer("\n".join(out)[:4000])


async def _addstock(m: Message, bot: Bot, pid: int, lines: list[str]):
    p = await db.q1("SELECT * FROM products WHERE id=?", (pid,))
    if not p:
        return await m.answer("❌ No existe ese producto")
    if not lines:
        return await m.answer("Pega las líneas después del comando (una por línea) o adjunta un .txt")
    await _insert(pid, lines)
    done = await shop.fulfill_preorders(bot, pid)
    st = await shop.stock_count(pid)
    await m.answer(f"✅ Agregadas <b>{len(lines)}</b> unidades a <b>{e(p['name'])}</b>. Stock actual: {st}"
                   + (f"\n⏳ Preventas entregadas: {done}" if done else ""))


async def _insert(pid, lines):
    for ln in lines:
        await db.run("INSERT INTO stock(product_id,data) VALUES(?,?)", (pid, ln))


@router.message(Command("addstock"))
async def addstock(m: Message, bot: Bot):
    first, _, rest = (m.text or "").partition("\n")
    parts = first.split()
    if len(parts) < 2 or not parts[1].isdigit():
        return await m.answer("Uso:\n/addstock 3\ncuenta1:clave1\ncuenta2:clave2")
    await _addstock(m, bot, int(parts[1]), [x.strip() for x in rest.splitlines() if x.strip()])


@router.message(F.document, F.caption.startswith("/addstock"))
async def addstock_file(m: Message, bot: Bot):
    parts = m.caption.split()
    if len(parts) < 2 or not parts[1].isdigit():
        return await m.answer("Pon en el pie del archivo: /addstock ID")
    f = await bot.get_file(m.document.file_id)
    buf = await bot.download_file(f.file_path)
    lines = [x.strip() for x in buf.read().decode("utf-8", "ignore").splitlines() if x.strip()]
    await _addstock(m, bot, int(parts[1]), lines)


@router.message(Command("orders"))
async def orders(m: Message):
    rows = await db.q("SELECT o.*, p.name FROM orders o JOIN products p ON p.id=o.product_id ORDER BY o.id DESC LIMIT 15")
    await m.answer("\n".join(f"#{o['id']} · {e(o['name'])} x{o['qty']} · ${o['total']:.2f} · {o['status']} · "
                             f"<code>{o['user_id']}</code>" for o in rows) or "Sin pedidos")


@router.message(Command("refund"))
async def refund(m: Message, command: CommandObject):
    if not (command.args or "").strip().isdigit():
        return await m.answer("Uso: /refund id_pedido")
    o = await db.q1("SELECT * FROM orders WHERE id=?", (int(command.args),))
    if not o or o["status"] != "preorder":
        return await m.answer("❌ Solo se pueden reembolsar pedidos en estado preventa")
    amt = round(o["total"] * (o["qty"] - o["delivered"]) / o["qty"], 2)
    _, n = await db.run("UPDATE orders SET status='refunded' WHERE id=? AND status='preorder'", (o["id"],))
    if n:
        await shop.add_balance(o["user_id"], amt, f"reembolso:{o['id']}")
        await shop.safe_send(m.bot, o["user_id"], f"↩️ Se reembolsaron <b>${amt:.2f}</b> a tu saldo por el pedido #{o['id']}.")
        await m.answer(f"✅ Reembolsados ${amt:.2f}")


async def stats_text() -> str:
    day = int(time.time()) - 86400
    week = int(time.time()) - 7 * 86400
    ok = "status IN ('paid','completed','preorder')"
    out = [
        "📊 <b>Estadísticas</b>",
        f"Ventas hoy (24h): ${await db.val(f'SELECT SUM(total) FROM orders WHERE {ok} AND created>?', (day,), 0.0):.2f} "
        f"({await db.val(f'SELECT COUNT(*) FROM orders WHERE {ok} AND created>?', (day,))} pedidos)",
        f"Ventas 7 días: ${await db.val(f'SELECT SUM(total) FROM orders WHERE {ok} AND created>?', (week,), 0.0):.2f}",
        f"Ventas totales: ${await db.val(f'SELECT SUM(total) FROM orders WHERE {ok}', (), 0.0):.2f}",
        f"Usuarios: {await db.val('SELECT COUNT(*) FROM users')} (nuevos 24h: {await db.val('SELECT COUNT(*) FROM users WHERE joined>?', (day,))})",
        f"Saldo total de clientes: ${await db.val('SELECT SUM(balance) FROM users', (), 0.0):.2f}",
        f"Preventas pendientes: {await db.val('SELECT COUNT(*) FROM orders WHERE status=?', ('preorder',))}",
        f"Pagos por revisar: {await db.val('SELECT COUNT(*) FROM invoices WHERE status=?', ('review',))}",
    ]
    top = await db.q(f"SELECT p.name, SUM(o.qty) AS n FROM orders o JOIN products p ON p.id=o.product_id "
                     f"WHERE o.{ok} GROUP BY p.id ORDER BY n DESC LIMIT 5")
    if top:
        out.append("\n🏆 <b>Más vendidos</b>\n" + "\n".join(f"• {e(x['name'])} — {x['n']}" for x in top))
    return "\n".join(out)


@router.message(Command("stats"))
async def stats(m: Message):
    await m.answer(await stats_text())


@router.message(Command("user"))
async def user_info(m: Message, command: CommandObject):
    if not (command.args or "").strip().isdigit():
        return await m.answer("Uso: /user id")
    u = await db.get_user(int(command.args))
    if not u:
        return await m.answer("No existe")
    n = await db.val("SELECT COUNT(*) FROM orders WHERE user_id=?", (u["id"],))
    await m.answer(f"👤 <code>{u['id']}</code> @{e(u['username'])}\nSaldo: ${u['balance']:.2f}\nPedidos: {n}\n"
                   f"Revendedor: {u['reseller_discount']:g}%\nBaneado: {'sí' if u['banned'] else 'no'}")


@router.message(Command("addbalance"))
async def addbalance(m: Message, command: CommandObject):
    try:
        uid, amt = (command.args or "").split()
        uid, amt = int(uid), float(amt)
    except Exception:
        return await m.answer("Uso: /addbalance id monto (puede ser negativo)")
    if not await db.get_user(uid):
        return await m.answer("No existe ese usuario")
    await shop.add_balance(uid, amt, f"admin:{m.from_user.id}")
    await shop.safe_send(m.bot, uid, f"💰 Tu saldo fue ajustado: <b>{amt:+.2f} USD</b>")
    await m.answer("✅ Listo")


@router.message(Command("ban", "unban"))
async def ban(m: Message, command: CommandObject):
    if not (command.args or "").strip().isdigit():
        return await m.answer("Uso: /ban id")
    flag = 1 if (m.text or "").startswith("/ban") else 0
    await db.run("UPDATE users SET banned=? WHERE id=?", (flag, int(command.args)))
    await m.answer("✅ Listo")


@router.message(Command("reseller"))
async def reseller(m: Message, command: CommandObject):
    try:
        uid, pct = (command.args or "").split()
        uid, pct = int(uid), float(pct)
        assert 0 <= pct < 100
    except Exception:
        return await m.answer("Uso: /reseller id porcentaje (0-99)")
    await db.run("UPDATE users SET reseller_discount=? WHERE id=?", (pct, uid))
    await m.answer(f"✅ Descuento de revendedor: {pct:g}%")


@router.message(Command("gift"))
async def gift(m: Message, command: CommandObject):
    try:
        amt, uses = (command.args or "").split()
        amt, uses = float(amt), int(uses)
    except Exception:
        return await m.answer("Uso: /gift monto usos")
    code = "GIFT-" + secrets.token_hex(4).upper()
    await db.run("INSERT INTO gifts(code,amount,uses) VALUES(?,?,?)", (code, amt, uses))
    await m.answer(f"🎁 Código: <code>{code}</code> · ${amt:.2f} · {uses} usos")


@router.message(Command("broadcast"))
async def broadcast(m: Message, command: CommandObject, bot: Bot):
    text = (command.args or "").strip()
    if not text:
        return await m.answer("Uso: /broadcast texto (acepta HTML: <b>negrita</b>)")
    users = await db.q("SELECT id FROM users WHERE notify=1 AND banned=0")
    await m.answer(f"📣 Enviando a {len(users)} usuarios…")
    ok = 0
    for u in users:
        ok += await shop.safe_send(bot, u["id"], text)
        await asyncio.sleep(0.05)  # ~20 msg/s, dentro del límite de Telegram
    await m.answer(f"✅ Entregados: {ok}/{len(users)}")


@router.message(Command("backup"))
async def backup(m: Message):
    await m.answer_document(FSInputFile(config.DB_PATH, filename="shop_backup.db"))


# ---- Revisión manual de pagos (cuando no hay API de Binance o falla) ----
@router.callback_query(F.data.startswith("adm_ok:"))
async def adm_ok(c: CallbackQuery, bot: Bot):
    inv = await db.q1("SELECT * FROM invoices WHERE id=?", (int(c.data[7:]),))
    if not inv or inv["status"] not in ("open", "review") or not inv["txid"]:
        return await c.answer("Factura no disponible", show_alert=True)
    ok = await shop.confirm_invoice(bot, inv, inv["txid"])
    await c.message.edit_text(c.message.html_text + ("\n\n✅ <b>Aprobado</b>" if ok else "\n\n⚠️ ID ya usado"))
    await c.answer()


@router.callback_query(F.data.startswith("adm_no:"))
async def adm_no(c: CallbackQuery, bot: Bot):
    inv = await db.q1("SELECT * FROM invoices WHERE id=?", (int(c.data[7:]),))
    if inv and inv["status"] == "review":
        await db.run("UPDATE invoices SET status='open',txid=NULL WHERE id=?", (inv["id"],))
        await shop.safe_send(bot, inv["user_id"], "❌ No pudimos confirmar tu pago. Verifica el ID y el monto exacto y envíalo de nuevo, "
                                                  "o contacta soporte.")
    await c.message.edit_text(c.message.html_text + "\n\n❌ <b>Rechazado</b>")
    await c.answer()


# =====================================================================
#                    PANEL DE ADMINISTRADOR CON BOTONES
# =====================================================================
class A(StatesGroup):
    cat_name = State()
    p_name = State()
    p_price = State()
    p_desc = State()
    p_note = State()
    stock = State()
    edit = State()
    bc_text = State()
    gift_amt = State()
    gift_uses = State()
    user_id = State()
    bal_amt = State()
    res_pct = State()


PG = 8


async def ashow(ev, text, markup=None):
    if isinstance(ev, CallbackQuery):
        try:
            await ev.message.edit_text(text, reply_markup=markup)
        except TelegramBadRequest as ex:
            if "not modified" not in str(ex):
                await ev.message.answer(text, reply_markup=markup)
        await ev.answer()
    else:
        await ev.answer(text, reply_markup=markup)


PANEL_BACK = [B("◀️ Panel", "a:home")]


async def panel():
    day = int(time.time()) - 86400
    ok = "status IN ('paid','completed','preorder')"
    sales = await db.val(f"SELECT SUM(total) FROM orders WHERE {ok} AND created>?", (day,), 0.0)
    n_orders = await db.val(f"SELECT COUNT(*) FROM orders WHERE {ok} AND created>?", (day,))
    review = await db.val("SELECT COUNT(*) FROM invoices WHERE status='review'")
    pre = await db.val("SELECT COUNT(*) FROM orders WHERE status='preorder'")
    users = await db.val("SELECT COUNT(*) FROM users")
    text = ("🛠 <b>Panel de administrador</b>\n━━━━━━━━━━━━━━\n"
            f"💰 Ventas 24h: <b>${sales:.2f}</b> ({n_orders} pedidos)\n"
            f"⏳ Preventas pendientes: <b>{pre}</b>\n🔎 Pagos por revisar: <b>{review}</b>\n👥 Usuarios: <b>{users}</b>")
    rows = [
        [B("➕ Agregar producto", "a:addp", c="g"), B("📥 Agregar stock", "a:stock:0", c="g")],
        [B("📂 Categorías", "a:cats", c="b"), B("🛍 Productos", "a:prods:0", c="b")],
        [B("📦 Pedidos", "a:orders", c="b"), B(f"🔎 Pagos por revisar ({review})", "a:review", c="r" if review else "b")],
        [B("📊 Estadísticas", "a:stats", c="b"), B("📣 Difusión", "a:bc", c="b")],
        [B("🎁 Código de regalo", "a:gift", c="b"), B("👤 Usuarios", "a:user", c="b")],
        [B("💾 Backup", "a:backup", c="b"), B("📖 Comandos", "a:help", c="b")],
        [B("✨ Emojis animados", "a:emoji", c="g")],
        [B("🏠 Menú de cliente", "home", c="g")],
    ]
    return text, kb(rows)


@router.callback_query(F.data == "a:home")
async def a_home(c: CallbackQuery, state: FSMContext):
    await state.clear()
    text, markup = await panel()
    await ashow(c, text, markup)


@router.callback_query(F.data == "a:help")
async def a_help(c: CallbackQuery):
    await ashow(c, HELP, kb([PANEL_BACK]))


# ---------------- Agregar producto (asistente) ----------------
@router.callback_query(F.data == "a:addp")
async def a_addp(c: CallbackQuery, state: FSMContext):
    await state.clear()
    cats = await db.q("SELECT * FROM categories WHERE active=1 ORDER BY id")
    rows = [[B(f"📂 {x['name']}", f"a:pc:{x['id']}", c="b")] for x in cats]
    rows.append([B("➕ Nueva categoría", "a:pcnew", c="g")])
    rows.append(PANEL_BACK)
    await ashow(c, "➕ <b>Nuevo producto</b>\n\nPaso 1/5 · Elige la categoría:", kb(rows))


@router.callback_query(F.data == "a:pcnew")
async def a_pcnew(c: CallbackQuery, state: FSMContext):
    await state.set_state(A.cat_name)
    await state.update_data(flow="addp")
    await c.message.answer("📂 Escribe el nombre de la nueva categoría:")
    await c.answer()


@router.callback_query(F.data.startswith("a:pc:"))
async def a_pc(c: CallbackQuery, state: FSMContext):
    await state.set_state(A.p_name)
    await state.update_data(cat_id=int(c.data[5:]))
    await c.message.answer("Paso 2/5 · Escribe el <b>nombre</b> del producto (ej. Nord VPN 3m):")
    await c.answer()


@router.message(A.cat_name, F.text)
async def s_cat_name(m: Message, state: FSMContext):
    data = await state.get_data()
    cid, _ = await db.run("INSERT INTO categories(name) VALUES(?)", (m.text.strip()[:40],))
    if data.get("flow") == "addp":
        await state.set_state(A.p_name)
        await state.update_data(cat_id=cid)
        return await m.answer("✅ Categoría creada.\n\nPaso 2/5 · Escribe el <b>nombre</b> del producto:")
    await state.clear()
    await m.answer("✅ Categoría creada.", reply_markup=kb([[B("📂 Ver categorías", "a:cats", c="b")], PANEL_BACK]))


@router.message(A.p_name, F.text)
async def s_p_name(m: Message, state: FSMContext):
    await state.update_data(name=m.text.strip()[:80])
    await state.set_state(A.p_price)
    await m.answer("Paso 3/5 · Escribe el <b>precio en USD</b> (ej. 1.50):")


@router.message(A.p_price, F.text)
async def s_p_price(m: Message, state: FSMContext):
    try:
        price = round(float(m.text.replace(",", ".").strip()), 2)
        assert 0 < price < 100000
    except Exception:
        return await m.answer("❌ Precio no válido. Escribe un número, por ejemplo 1.50")
    await state.update_data(price=price)
    await state.set_state(A.p_desc)
    await m.answer("Paso 4/5 · Escribe la <b>descripción</b> corta (ej. Canjear dentro de 12 horas):",
                   reply_markup=kb([[B("⏭ Omitir", "a:skip", c="b")]]))


async def _ask_note(ev, state):
    await state.set_state(A.p_note)
    msg = "Paso 5/5 · Escribe la <b>nota</b> que verá el cliente en «Ver nota» (puedes usar varias líneas):"
    await (ev.message if isinstance(ev, CallbackQuery) else ev).answer(msg, reply_markup=kb([[B("⏭ Omitir", "a:skip", c="b")]]))


async def _create_product(ev, state, note):
    d = await state.get_data()
    pid, _ = await db.run("INSERT INTO products(cat_id,name,price,description,note) VALUES(?,?,?,?,?)",
                          (d["cat_id"], d["name"], d["price"], d.get("desc", ""), note))
    await state.clear()
    msg = f"✅ <b>Producto creado</b>\n\n{e(d['name'])} · ${d['price']:.2f} · ID {pid}\n\n¿Quieres cargar stock ahora?"
    markup = kb([[B("📥 Agregar stock ahora", f"a:sp:{pid}", c="g")], [B("➕ Otro producto", "a:addp", c="b")], PANEL_BACK])
    await (ev.message if isinstance(ev, CallbackQuery) else ev).answer(msg, reply_markup=markup)


@router.message(A.p_desc, F.text)
async def s_p_desc(m: Message, state: FSMContext):
    await state.update_data(desc=m.text.strip())
    await _ask_note(m, state)


@router.message(A.p_note, F.text)
async def s_p_note(m: Message, state: FSMContext):
    await _create_product(m, state, m.text.strip())


@router.callback_query(F.data == "a:skip")
async def a_skip(c: CallbackQuery, state: FSMContext):
    cur = await state.get_state()
    await c.answer()
    if cur == A.p_desc.state:
        await state.update_data(desc="")
        await _ask_note(c, state)
    elif cur == A.p_note.state:
        await _create_product(c, state, "")


# ---------------- Agregar stock ----------------
async def pick_product(ev, page, pagecb, itemcb, title):
    prods = await db.q("SELECT * FROM products ORDER BY id")
    if not prods:
        return await ashow(ev, "Aún no hay productos. Crea uno con ➕ Agregar producto.", kb([PANEL_BACK]))
    pages = max(1, -(-len(prods) // PG))
    page = max(0, min(page, pages - 1))
    rows = []
    for p in prods[page * PG:(page + 1) * PG]:
        st = await shop.stock_count(p["id"])
        mark = "" if p["active"] else "⚫ "
        rows.append([B(f"{mark}{p['name']} — ${p['price']:.2f} (Stock: {st})", f"{itemcb}:{p['id']}",
                       c="r" if st <= 0 else "g" if st < 10 else "b")])
    nav = [B("🔄 Actualizar", f"{pagecb}:{page}", c="g")]
    if page > 0:
        nav.insert(0, B("◀️ Anterior", f"{pagecb}:{page - 1}", c="b"))
    if page < pages - 1:
        nav.append(B("Siguiente ▶️", f"{pagecb}:{page + 1}", c="b"))
    await ashow(ev, f"{title}  ·  {page + 1}/{pages}\n🔵 buen stock · 🟢 poco · 🔴 agotado", kb(rows + [nav, PANEL_BACK]))


@router.callback_query(F.data.startswith("a:stock:"))
async def a_stock(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await pick_product(c, int(c.data.split(":")[2]), "a:stock", "a:sp", "📥 <b>Agregar stock</b> · elige el producto")


@router.callback_query(F.data.startswith("a:sp:"))
async def a_sp(c: CallbackQuery, state: FSMContext):
    pid = int(c.data[5:])
    p = await db.q1("SELECT * FROM products WHERE id=?", (pid,))
    if not p:
        return await c.answer("No existe", show_alert=True)
    await state.set_state(A.stock)
    await state.update_data(pid=pid)
    st = await shop.stock_count(pid)
    await c.message.answer(
        f"📥 <b>{e(p['name'])}</b> · stock actual: {st}\n\nEnvía ahora las cuentas/claves, <b>una por línea</b>, "
        f"o adjunta un archivo <b>.txt</b>.\nSi hay clientes en preventa, se les entrega solo.",
        reply_markup=kb([[B("🚫 Cancelar", "a:home")]]))
    await c.answer()


async def _stock_done(m: Message, bot: Bot, state: FSMContext, lines):
    pid = (await state.get_data())["pid"]
    p = await db.q1("SELECT * FROM products WHERE id=?", (pid,))
    if not lines:
        return await m.answer("❌ No encontré líneas. Envía una cuenta/clave por línea.")
    await _insert(pid, lines)
    done = await shop.fulfill_preorders(bot, pid)
    st = await shop.stock_count(pid)
    await state.clear()
    await m.answer(f"✅ Agregadas <b>{len(lines)}</b> unidades a <b>{e(p['name'])}</b>.\nStock actual: <b>{st}</b>"
                   + (f"\n⏳ Preventas entregadas: <b>{done}</b>" if done else ""),
                   reply_markup=kb([[B("📥 Más stock a este producto", f"a:sp:{pid}", c="g")], [B("📥 Otro producto", "a:stock:0", c="b")], PANEL_BACK]))


@router.message(A.stock, F.text)
async def s_stock_text(m: Message, bot: Bot, state: FSMContext):
    await _stock_done(m, bot, state, [x.strip() for x in m.text.splitlines() if x.strip()])


@router.message(A.stock, F.document)
async def s_stock_doc(m: Message, bot: Bot, state: FSMContext):
    f = await bot.get_file(m.document.file_id)
    buf = await bot.download_file(f.file_path)
    await _stock_done(m, bot, state, [x.strip() for x in buf.read().decode("utf-8", "ignore").splitlines() if x.strip()])


# ---------------- Categorías ----------------
@router.callback_query(F.data == "a:cats")
async def a_cats(c: CallbackQuery, state: FSMContext):
    await state.clear()
    cats = await db.q("SELECT * FROM categories ORDER BY id")
    rows = []
    for x in cats:
        n = await db.val("SELECT COUNT(*) FROM products WHERE cat_id=?", (x["id"],))
        rows.append([B(f"{'✅' if x['active'] else '⚫'} {x['name']} ({n})", f"a:ct:{x['id']}", c="g" if x["active"] else "r")])
    rows.append([B("➕ Nueva categoría", "a:cnew", c="g")])
    rows.append(PANEL_BACK)
    await ashow(c, "📂 <b>Categorías</b>\nToca una para mostrarla u ocultarla a los clientes.", kb(rows))


@router.callback_query(F.data.startswith("a:ct:"))
async def a_ct(c: CallbackQuery, state: FSMContext):
    await db.run("UPDATE categories SET active=1-active WHERE id=?", (int(c.data[5:]),))
    await a_cats(c, state)


@router.callback_query(F.data == "a:cnew")
async def a_cnew(c: CallbackQuery, state: FSMContext):
    await state.set_state(A.cat_name)
    await state.update_data(flow=None)
    await c.message.answer("📂 Escribe el nombre de la nueva categoría:")
    await c.answer()


# ---------------- Productos ----------------
@router.callback_query(F.data.startswith("a:prods:"))
async def a_prods(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await pick_product(c, int(c.data.split(":")[2]), "a:prods", "a:p", "🛍 <b>Productos</b> · toca uno para editarlo")


async def product_card(pid):
    p = await db.q1("SELECT p.*, c.name AS cat FROM products p LEFT JOIN categories c ON c.id=p.cat_id WHERE p.id=?", (pid,))
    if not p:
        return None, None
    st = await shop.stock_count(pid)
    pend = await db.val("SELECT SUM(qty-delivered) FROM orders WHERE product_id=? AND status='preorder'", (pid,))
    text = (f"🛍 <b>{e(p['name'])}</b>  (ID {pid})\n📂 {e(p['cat'])} · 💵 <b>${p['price']:.2f}</b>\n"
            f"📦 Stock: <b>{st}</b>" + (f" · ⏳ en preventa: <b>{pend}</b>" if pend else "") + "\n"
            f"Estado: {'🟢 Visible' if p['active'] else '⚫ Oculto'} · Preventa: {'✅' if p['preorder'] else '❌'}\n\n"
            f"📝 {e(p['description']) or '—'}\n🗒 {e(p['note'])[:300] or '—'}")
    rows = [
        [B("💲 Precio", f"a:e:price:{pid}", c="b"), B("✏️ Nombre", f"a:e:name:{pid}", c="b")],
        [B("📝 Descripción", f"a:e:description:{pid}", c="b"), B("🗒 Nota", f"a:e:note:{pid}", c="b")],
        [B("📥 Agregar stock", f"a:sp:{pid}", c="g")],
        [B("👁 Ocultar" if p["active"] else "👁 Mostrar", f"a:tg:active:{pid}", c="r" if p["active"] else "g"),
         B("⏳ Preventa " + ("OFF" if p["preorder"] else "ON"), f"a:tg:preorder:{pid}", c="b")],
        [B("◀️ Productos", "a:prods:0")],
    ]
    return text, kb(rows)


@router.callback_query(F.data.startswith("a:p:"))
async def a_p(c: CallbackQuery, state: FSMContext):
    await state.clear()
    text, markup = await product_card(int(c.data[4:]))
    if not text:
        return await c.answer("No existe", show_alert=True)
    await ashow(c, text, markup)


@router.callback_query(F.data.startswith("a:tg:"))
async def a_tg(c: CallbackQuery):
    _, _, field, pid = c.data.split(":")
    if field in ("active", "preorder"):
        await db.run(f"UPDATE products SET {field}=1-{field} WHERE id=?", (int(pid),))
    text, markup = await product_card(int(pid))
    await ashow(c, text, markup)


PROMPTS = {"price": "💲 Escribe el nuevo precio en USD:", "name": "✏️ Escribe el nuevo nombre:",
           "description": "📝 Escribe la nueva descripción:", "note": "🗒 Escribe la nueva nota (puede tener varias líneas):"}


@router.callback_query(F.data.startswith("a:e:"))
async def a_e(c: CallbackQuery, state: FSMContext):
    _, _, field, pid = c.data.split(":")
    await state.set_state(A.edit)
    await state.update_data(field=field, pid=int(pid))
    await c.message.answer(PROMPTS[field], reply_markup=kb([[B("🚫 Cancelar", f"a:p:{pid}")]]))
    await c.answer()


@router.message(A.edit, F.text)
async def s_edit(m: Message, state: FSMContext):
    d = await state.get_data()
    val = m.text.strip()
    if d["field"] == "price":
        try:
            val = round(float(val.replace(",", ".")), 2)
            assert val > 0
        except Exception:
            return await m.answer("❌ Precio no válido.")
    await db.run(f"UPDATE products SET {d['field']}=? WHERE id=?", (val, d["pid"]))
    await state.clear()
    text, markup = await product_card(d["pid"])
    await m.answer("✅ Actualizado\n\n" + text, reply_markup=markup)


# ---------------- Pedidos / pagos por revisar / estadísticas ----------------
@router.callback_query(F.data == "a:orders")
async def a_orders(c: CallbackQuery):
    rows = await db.q("SELECT o.*, p.name FROM orders o JOIN products p ON p.id=o.product_id ORDER BY o.id DESC LIMIT 15")
    text = "📦 <b>Últimos pedidos</b>\n\n" + ("\n".join(
        f"#{o['id']} · {e(o['name'])} x{o['qty']} · ${o['total']:.2f} · {o['status']} · <code>{o['user_id']}</code>"
        for o in rows) or "Sin pedidos")
    await ashow(c, text, kb([PANEL_BACK]))


@router.callback_query(F.data == "a:review")
async def a_review(c: CallbackQuery):
    rows = await db.q("SELECT * FROM invoices WHERE status='review' ORDER BY id LIMIT 10")
    if not rows:
        return await ashow(c, "🔎 No hay pagos por revisar. ✅", kb([PANEL_BACK]))
    await c.answer()
    for inv in rows:
        meth = config.METHODS.get(inv.get("method") or "binance", {}).get("label", "")
        await c.message.answer(
            f"🔎 <b>Pago por revisar</b>\nFactura #{inv['id']} · {meth} · {inv['kind']} · <b>{inv['pay_amount']:.6g}</b>\n"
            f"Usuario: <code>{inv['user_id']}</code>\nTxID: <code>{e(inv['txid'])}</code>",
            reply_markup=kb([[B("✅ Aprobar", f"adm_ok:{inv['id']}", c="g"), B("❌ Rechazar", f"adm_no:{inv['id']}", c="r")]]))


@router.callback_query(F.data == "a:stats")
async def a_stats(c: CallbackQuery):
    await ashow(c, await stats_text(), kb([PANEL_BACK]))


# ---------------- Difusión ----------------
@router.callback_query(F.data == "a:bc")
async def a_bc(c: CallbackQuery, state: FSMContext):
    await state.set_state(A.bc_text)
    await c.message.answer("📣 Escribe el mensaje que quieres enviar a todos los clientes (acepta HTML: &lt;b&gt;negrita&lt;/b&gt;):",
                           reply_markup=kb([[B("🚫 Cancelar", "a:home")]]))
    await c.answer()


@router.message(A.bc_text, F.text)
async def s_bc(m: Message, state: FSMContext):
    n = await db.val("SELECT COUNT(*) FROM users WHERE notify=1 AND banned=0")
    await state.update_data(text=m.html_text)
    await m.answer(f"👁 <b>Vista previa</b> (se enviará a {n} usuarios):\n\n{m.html_text}",
                   reply_markup=kb([[B("✅ Enviar a todos", "a:bcgo", c="g"), B("🚫 Cancelar", "a:home")]]))


@router.callback_query(F.data == "a:bcgo")
async def a_bcgo(c: CallbackQuery, state: FSMContext, bot: Bot):
    text = (await state.get_data()).get("text")
    await state.clear()
    if not text:
        return await c.answer("Nada que enviar", show_alert=True)
    users = await db.q("SELECT id FROM users WHERE notify=1 AND banned=0")
    await c.message.answer(f"📣 Enviando a {len(users)} usuarios…")
    await c.answer()
    ok = 0
    for u in users:
        ok += await shop.safe_send(bot, u["id"], text)
        await asyncio.sleep(0.05)
    await c.message.answer(f"✅ Entregados: {ok}/{len(users)}", reply_markup=kb([PANEL_BACK]))


# ---------------- Código de regalo ----------------
@router.callback_query(F.data == "a:gift")
async def a_gift(c: CallbackQuery, state: FSMContext):
    await state.set_state(A.gift_amt)
    await c.message.answer("🎁 ¿Cuántos USD vale el código? (ej. 5)")
    await c.answer()


@router.message(A.gift_amt, F.text)
async def s_gift_amt(m: Message, state: FSMContext):
    try:
        amt = round(float(m.text.replace(",", ".")), 2)
        assert amt > 0
    except Exception:
        return await m.answer("❌ Monto no válido.")
    await state.update_data(amt=amt)
    await state.set_state(A.gift_uses)
    await m.answer("¿Cuántas personas pueden canjearlo? (ej. 1)")


@router.message(A.gift_uses, F.text)
async def s_gift_uses(m: Message, state: FSMContext):
    if not m.text.strip().isdigit() or int(m.text) < 1:
        return await m.answer("❌ Escribe un número entero.")
    amt = (await state.get_data())["amt"]
    code = "GIFT-" + secrets.token_hex(4).upper()
    await db.run("INSERT INTO gifts(code,amount,uses) VALUES(?,?,?)", (code, amt, int(m.text)))
    await state.clear()
    await m.answer(f"🎁 Código creado:\n<code>{code}</code>\n${amt:.2f} · {int(m.text)} uso(s)", reply_markup=kb([[B("🎁 Crear otro", "a:gift", c="g")], PANEL_BACK]))


# ---------------- Usuarios ----------------
async def user_card(uid):
    u = await db.get_user(uid)
    if not u:
        return None, None
    n = await db.val("SELECT COUNT(*) FROM orders WHERE user_id=?", (uid,))
    spent = await db.val("SELECT SUM(total) FROM orders WHERE user_id=? AND status IN ('paid','completed','preorder')", (uid,), 0.0)
    text = (f"👤 <b>Usuario</b> <code>{uid}</code> @{e(u['username'])}\n💰 Saldo: <b>${u['balance']:.2f}</b>\n"
            f"📦 Pedidos: {n} · Gastado: ${spent:.2f}\n🏷 Revendedor: {u['reseller_discount']:g}%\n"
            f"Estado: {'🚫 Baneado' if u['banned'] else '🟢 Activo'}")
    rows = [[B("💰 Ajustar saldo", f"a:ub:{uid}", c="g"), B("🏷 Revendedor %", f"a:ur:{uid}", c="b")],
            [B("✅ Desbanear" if u["banned"] else "🚫 Banear", f"a:ubn:{uid}", c="g" if u["banned"] else "r")], PANEL_BACK]
    return text, kb(rows)


@router.callback_query(F.data == "a:user")
async def a_user(c: CallbackQuery, state: FSMContext):
    await state.set_state(A.user_id)
    await c.message.answer("👤 Escribe el ID numérico del usuario:")
    await c.answer()


@router.message(A.user_id, F.text)
async def s_user_id(m: Message, state: FSMContext):
    if not m.text.strip().isdigit():
        return await m.answer("❌ Escribe solo el ID numérico.")
    text, markup = await user_card(int(m.text))
    if not text:
        return await m.answer("❌ Ese usuario no existe.")
    await state.clear()
    await m.answer(text, reply_markup=markup)


@router.callback_query(F.data.startswith("a:ubn:"))
async def a_ubn(c: CallbackQuery):
    uid = int(c.data[6:])
    await db.run("UPDATE users SET banned=1-banned WHERE id=?", (uid,))
    text, markup = await user_card(uid)
    await ashow(c, text, markup)


@router.callback_query(F.data.startswith("a:ub:"))
async def a_ub(c: CallbackQuery, state: FSMContext):
    await state.set_state(A.bal_amt)
    await state.update_data(uid=int(c.data[5:]))
    await c.message.answer("💰 Escribe el monto a sumar (o negativo para restar), en USD:")
    await c.answer()


@router.message(A.bal_amt, F.text)
async def s_bal(m: Message, state: FSMContext, bot: Bot):
    try:
        amt = round(float(m.text.replace(",", ".")), 2)
    except ValueError:
        return await m.answer("❌ Monto no válido.")
    uid = (await state.get_data())["uid"]
    await shop.add_balance(uid, amt, f"admin:{m.from_user.id}")
    await shop.safe_send(bot, uid, f"💰 Tu saldo fue ajustado: <b>{amt:+.2f} USD</b>")
    await state.clear()
    text, markup = await user_card(uid)
    await m.answer("✅ Listo\n\n" + text, reply_markup=markup)


@router.callback_query(F.data.startswith("a:ur:"))
async def a_ur(c: CallbackQuery, state: FSMContext):
    await state.set_state(A.res_pct)
    await state.update_data(uid=int(c.data[5:]))
    await c.message.answer("🏷 Escribe el % de descuento de revendedor (0 a 99):")
    await c.answer()


@router.message(A.res_pct, F.text)
async def s_res(m: Message, state: FSMContext):
    try:
        pct = float(m.text.replace(",", "."))
        assert 0 <= pct < 100
    except Exception:
        return await m.answer("❌ Escribe un número entre 0 y 99.")
    uid = (await state.get_data())["uid"]
    await db.run("UPDATE users SET reseller_discount=? WHERE id=?", (pct, uid))
    await state.clear()
    text, markup = await user_card(uid)
    await m.answer("✅ Listo\n\n" + text, reply_markup=markup)


@router.callback_query(F.data == "a:backup")
async def a_backup(c: CallbackQuery):
    await c.answer()
    await c.message.answer_document(FSInputFile(config.DB_PATH, filename="shop_backup.db"))


# =====================================================================
#                          EMOJIS ANIMADOS
# =====================================================================
async def emoji_preview(m: Message):
    await m.answer("✨ <b>Vista previa</b>\n🛒 Catálogo · 💎 Saldo · ✅ Listo · 🎁 Regalo · 🔔 Avisos",
                   reply_markup=kb([[B("🛒 Catálogo", "noop", c="g"), B("💎 Saldo", "noop", c="b")], [B("✅ Listo", "noop", c="g")]]))


@router.message(Command("emojipack"))
async def emojipack(m: Message, command: CommandObject, bot: Bot):
    arg = (command.args or "").split()
    if not arg:
        return await m.answer("Uso: /emojipack https://t.me/addemoji/NOMBRE\n(o solo el NOMBRE). Añade «reemplazar» al final para sobrescribir lo ya conectado.")
    name = arg[0].rstrip("/").split("/")[-1]
    replace = len(arg) > 1 and arg[1].lower().startswith("reempl")
    try:
        st = await bot.get_sticker_set(name)
    except Exception:
        return await m.answer("❌ No encontré ese pack. Usa el enlace que empieza con t.me/addemoji/")
    if getattr(st, "sticker_type", "") != "custom_emoji":
        return await m.answer("❌ Ese es un pack de stickers. Necesito un pack de <b>emojis</b> (enlace t.me/addemoji/…).")
    added = []
    for s in st.stickers:
        if s.custom_emoji_id and s.emoji:
            k = emoji.norm(s.emoji)
            if replace or k not in emoji.MAP:
                emoji.MAP[k] = s.custom_emoji_id
                added.append(s.emoji)
    emoji.save()
    emoji.reenable()
    await m.answer(f"✅ Pack <b>{e(st.title)}</b>: {len(added)} emojis conectados.\n{' '.join(added) or '—'}\n\n"
                   f"Total activos: {len(emoji.MAP)}. Ya se aplican en todo el bot, sin reiniciar.")
    await emoji_preview(m)


@router.message(Command("emojiset"))
async def emojiset(m: Message, command: CommandObject):
    a = (command.args or "").split()
    if len(a) != 2 or not a[1].isdigit():
        return await m.answer("Uso: /emojiset 🛒 5368324170671202286")
    emoji.MAP[emoji.norm(a[0])] = a[1]
    emoji.save()
    emoji.reenable()
    await m.answer("✅ Conectado.")
    await emoji_preview(m)


@router.message(Command("emojis"))
async def emojis_status(m: Message):
    if not emoji.MAP:
        return await m.answer("Aún no hay emojis animados. Usa /emojipack con el enlace de un pack de emojis.")
    state = "🟢 activos" if emoji.active() else "🔴 desactivados (Telegram los rechazó: ¿la cuenta dueña del bot tiene Premium?)"
    await m.answer(f"✨ Emojis animados: {state}\nConectados: {len(emoji.MAP)}\n{' '.join(emoji.MAP)}")
    await emoji_preview(m)


@router.message(Command("emojioff"))
async def emojioff(m: Message):
    emoji.clear()
    await m.answer("✅ Emojis animados quitados. El bot vuelve a usar emojis normales.")


@router.callback_query(F.data == "a:emoji")
async def a_emoji(c: CallbackQuery):
    estado = f"{len(emoji.MAP)} conectados" if emoji.MAP else "sin pack"
    await ashow(c, "✨ <b>Emojis animados</b>\nEstado: " + estado + "\n\n1. En Telegram busca un pack de emojis y copia su enlace (t.me/addemoji/…).\n"
                   "2. Envíame: <code>/emojipack ENLACE</code>\n3. Listo: los emojis del bot se vuelven animados.\n\n"
                   "⚠️ Requiere que la cuenta dueña del bot tenga Telegram Premium.\n/emojis · /emojioff", kb([PANEL_BACK]))
