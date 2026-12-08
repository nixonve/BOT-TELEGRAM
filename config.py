import os
from dotenv import load_dotenv

load_dotenv()


def _f(name, default):
    return float(os.getenv(name, default))


BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x.strip().isdigit()}
SHOP_NAME = os.getenv("SHOP_NAME", "Mi Tienda")
SUPPORT_URL = os.getenv("SUPPORT_URL", "https://t.me/tu_usuario")

BINANCE_PAY_ID = os.getenv("BINANCE_PAY_ID", "")
BINANCE_ACCOUNT_NAME = os.getenv("BINANCE_ACCOUNT_NAME", SHOP_NAME)
BINANCE_API_KEY = os.getenv("BINANCE_API_KEY", "")
BINANCE_API_SECRET = os.getenv("BINANCE_API_SECRET", "")
ALLOW_AMOUNT_ONLY = os.getenv("ALLOW_AMOUNT_ONLY", "0") == "1"

INVOICE_MINUTES = int(_f("INVOICE_MINUTES", 30))
REF_PERCENT = _f("REF_PERCENT", 5)
LOW_STOCK = int(_f("LOW_STOCK", 3))
MIN_DEPOSIT = _f("MIN_DEPOSIT", 1)
API_PORT = int(_f("API_PORT", 0))
DB_PATH = os.getenv("DB_PATH", "shop.db")
EMOJI_FILE = os.getenv("EMOJI_FILE", "emojis.json")
CHANNEL_URL = os.getenv("CHANNEL_URL", "").strip()   # ej. https://t.me/mi_canal  (vacío = se omite el paso)
CHANNEL_ID = os.getenv("CHANNEL_ID", "").strip()     # ej. @mi_canal (el bot debe ser admin del canal para verificar)

RATES = {"USD": 1.0}
for _pair in os.getenv("CURRENCY_RATES", "USD:1,EUR:0.92,MXN:18").split(","):
    if ":" in _pair:
        _k, _v = _pair.split(":", 1)
        try:
            RATES[_k.strip().upper()] = float(_v)
        except ValueError:
            pass

# --- Métodos de recarga on-chain (opcionales: se muestran solo si pones la dirección) ---
BSC_RPC = os.getenv("BSC_RPC", "https://bsc-dataseed.binance.org")
TONCENTER_API_KEY = os.getenv("TONCENTER_API_KEY", "")
DEPOSIT_BEP20 = os.getenv("DEPOSIT_BEP20_ADDRESS", "").strip()
DEPOSIT_TON = os.getenv("DEPOSIT_TON_ADDRESS", "").strip()
DEPOSIT_LTC = os.getenv("DEPOSIT_LTC_ADDRESS", "").strip()

# clave: (nombre visible, moneda, red, dirección, ¿monto en USDT?)
METHODS = {
    "binance": {"label": "Binance Pay", "coin": "USDT", "net": "Binance Pay", "addr": BINANCE_PAY_ID, "usd": True},
    "bep20": {"label": "USDT (BEP20)", "coin": "USDT", "net": "BNB Smart Chain (BEP20)", "addr": DEPOSIT_BEP20, "usd": True},
    "ton": {"label": "USDT (TON)", "coin": "USDT", "net": "TON", "addr": DEPOSIT_TON, "usd": True},
    "ltc": {"label": "Litecoin (LTC)", "coin": "LTC", "net": "Litecoin", "addr": DEPOSIT_LTC, "usd": False},
}


def enabled_methods():
    return [k for k, v in METHODS.items() if v["addr"]]
