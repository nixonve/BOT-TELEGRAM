"""API HTTP opcional para revendedores. Activa con API_PORT en .env (usa HTTPS con un proxy: Caddy/Nginx)."""
from aiohttp import web
import db
import shop


async def _auth(request):
    key = request.headers.get("X-API-Key", "")
    u = await db.q1("SELECT * FROM users WHERE api_key=? AND banned=0", (key,)) if key else None
    if not u:
        raise web.HTTPUnauthorized(text='{"error":"invalid_api_key"}', content_type="application/json")
    return u


async def products(request):
    u = await _auth(request)
    out = []
    for p in await db.q("SELECT * FROM products WHERE active=1 ORDER BY id"):
        out.append({"id": p["id"], "name": p["name"], "price": shop.user_price(u, p),
                    "stock": await shop.stock_count(p["id"]), "preorder": bool(p["preorder"])})
    return web.json_response({"products": out})


async def balance(request):
    u = await _auth(request)
    return web.json_response({"balance": u["balance"], "discount": u["reseller_discount"]})


async def buy(request):
    u = await _auth(request)
    try:
        body = await request.json()
        pid, qty = int(body["product_id"]), int(body.get("qty", 1))
        assert 1 <= qty <= 100
    except Exception:
        return web.json_response({"error": "bad_request"}, status=400)
    res = await shop.purchase_balance(request.app["bot"], u, pid, qty)
    return web.json_response(res, status=200 if res["ok"] else 400)


async def start(bot, port=None):
    import config
    app = web.Application()
    app["bot"] = bot
    app.add_routes([web.get("/api/v1/products", products), web.get("/api/v1/balance", balance),
                    web.post("/api/v1/buy", buy)])
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", port or config.API_PORT).start()
