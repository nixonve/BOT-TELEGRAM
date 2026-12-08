import time
import aiosqlite
import config

_db: aiosqlite.Connection | None = None

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, username TEXT, balance REAL DEFAULT 0, email TEXT, lang TEXT DEFAULT 'es',
  region TEXT, currency TEXT DEFAULT 'USD', notify INTEGER DEFAULT 1, grid INTEGER DEFAULT 1,
  group_cat INTEGER DEFAULT 1, referrer INTEGER, banned INTEGER DEFAULT 0,
  reseller_discount REAL DEFAULT 0, api_key TEXT, joined INTEGER, ob_step INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS products(
  id INTEGER PRIMARY KEY AUTOINCREMENT, cat_id INTEGER, name TEXT, price REAL,
  description TEXT DEFAULT '', note TEXT DEFAULT '', preorder INTEGER DEFAULT 1, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS stock(
  id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER, data TEXT, sold INTEGER DEFAULT 0, order_id INTEGER);
CREATE INDEX IF NOT EXISTS idx_stock ON stock(product_id, sold);
CREATE TABLE IF NOT EXISTS orders(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, product_id INTEGER, qty INTEGER,
  delivered INTEGER DEFAULT 0, total REAL, status TEXT, method TEXT, created INTEGER);
CREATE TABLE IF NOT EXISTS invoices(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, kind TEXT, order_id INTEGER, amount REAL,
  pay_amount REAL, status TEXT DEFAULT 'open', txid TEXT, attempts INTEGER DEFAULT 0, created INTEGER, expires INTEGER);
CREATE TABLE IF NOT EXISTS used_tx(txid TEXT PRIMARY KEY, invoice_id INTEGER);
CREATE TABLE IF NOT EXISTS gifts(code TEXT PRIMARY KEY, amount REAL, uses INTEGER);
CREATE TABLE IF NOT EXISTS gift_uses(code TEXT, user_id INTEGER, PRIMARY KEY(code, user_id));
CREATE TABLE IF NOT EXISTS ledger(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, amount REAL, reason TEXT, ts INTEGER);
"""


async def init():
    global _db
    _db = await aiosqlite.connect(config.DB_PATH)
    _db.row_factory = aiosqlite.Row
    await _db.executescript(SCHEMA)
    cols = [r["name"] for r in await q("PRAGMA table_info(invoices)")]
    if "method" not in cols:  # migración para bases creadas con la versión anterior
        await _db.execute("ALTER TABLE invoices ADD COLUMN method TEXT DEFAULT 'binance'")
    ucols = [r["name"] for r in await q("PRAGMA table_info(users)")]
    if "ob_step" not in ucols:  # migración: usuarios anteriores repiten la configuración inicial una vez
        await _db.execute("ALTER TABLE users ADD COLUMN ob_step INTEGER DEFAULT 0")
    await _db.commit()


async def q(sql, args=()):
    cur = await _db.execute(sql, args)
    rows = await cur.fetchall()
    await cur.close()
    return [dict(r) for r in rows]


async def q1(sql, args=()):
    rows = await q(sql, args)
    return rows[0] if rows else None


async def val(sql, args=(), default=0):
    r = await q1(sql, args)
    if not r:
        return default
    v = list(r.values())[0]
    return default if v is None else v


async def run(sql, args=()):
    """Ejecuta y confirma. Devuelve (lastrowid, filas_afectadas)."""
    cur = await _db.execute(sql, args)
    await _db.commit()
    res = (cur.lastrowid, cur.rowcount)
    await cur.close()
    return res


async def get_user(uid):
    return await q1("SELECT * FROM users WHERE id=?", (uid,))


async def create_user(uid, username):
    await run("INSERT OR IGNORE INTO users(id,username,joined) VALUES(?,?,?)", (uid, username, int(time.time())))
    return await get_user(uid)
