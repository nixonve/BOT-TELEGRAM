import html
from datetime import datetime
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, CopyTextButton
import config


def e(s) -> str:
    return html.escape(str(s if s is not None else ""))


_STYLE_OK = "style" in InlineKeyboardButton.model_fields
_STYLES = {"g": "success", "b": "primary", "r": "danger"}
_GREEN = {"buy", "pay", "txid", "chk", "apigen", "adm_ok", "a_send", "a_go", "dep", "tm"}


def _auto(text, cb):
    """Color automático: rojo = atrás/cancelar, verde = acciones de compra/confirmar, azul = el resto."""
    if text.startswith("◀️") or "🚫" in text or "❌" in text:
        return "r"
    if cb and cb.split(":")[0] in _GREEN:
        return "g"
    return "b"


def B(text, cb=None, url=None, copy=None, c=None):
    """c: 'g' verde, 'b' azul, 'r' rojo (botones de color de Telegram). Si el aiogram instalado es viejo, se ignora."""
    c = c or _auto(text, cb)
    kw = {"style": _STYLES[c]} if _STYLE_OK else {}
    if url:
        return InlineKeyboardButton(text=text, url=url, **kw)
    if copy is not None:
        return InlineKeyboardButton(text=text, copy_text=CopyTextButton(text=str(copy)), **kw)
    return InlineKeyboardButton(text=text, callback_data=cb, **kw)


def kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=rows)


def grid(buttons, cols=2):
    return [buttons[i:i + cols] for i in range(0, len(buttons), cols)]


CUR = {
    "USD": ("🇺🇸", "Dólar estadounidense"), "EUR": ("🇪🇺", "Euro"), "GBP": ("🇬🇧", "Libra esterlina"),
    "MXN": ("🇲🇽", "Peso mexicano"), "COP": ("🇨🇴", "Peso colombiano"), "PEN": ("🇵🇪", "Sol peruano"),
    "ARS": ("🇦🇷", "Peso argentino"), "CLP": ("🇨🇱", "Peso chileno"), "BRL": ("🇧🇷", "Real brasileño"),
    "INR": ("🇮🇳", "Rupia india"), "AED": ("🇦🇪", "Dírham"), "PKR": ("🇵🇰", "Rupia pakistaní"),
    "CAD": ("🇨🇦", "Dólar canadiense"), "AUD": ("🇦🇺", "Dólar australiano"), "JPY": ("🇯🇵", "Yen japonés"),
}


def money(user, usd, eq=False) -> str:
    """eq=True agrega el equivalente en USD cuando la moneda de visualización no es USD."""
    cur = (user or {}).get("currency", "USD") or "USD"
    if cur == "USD":
        return f"${usd:,.2f}"
    s = f"{usd * config.RATES.get(cur, 1.0):,.2f} {cur}"
    return f"{s} (≈ ${usd:,.2f})" if eq else s


def fdate(ts) -> str:
    return datetime.fromtimestamp(ts).strftime("%d %b %Y")
