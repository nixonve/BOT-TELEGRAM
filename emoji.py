"""Emojis animados (custom emoji de Telegram Premium) en mensajes y botones.

Funciona así: el admin conecta un pack de emojis con /emojipack; desde ese momento cada emoji normal del bot
(🛒 ✅ 💎 …) que exista en el pack se envía como emoji animado, tanto en los textos como en el icono de los botones.
Si Telegram rechaza el envío (por ejemplo, cuenta sin Premium), el bot lo desactiva solo y sigue con emojis normales."""
import json
import logging
import re

from aiogram.client.session.middlewares.base import BaseRequestMiddleware
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import InlineKeyboardMarkup

import config

log = logging.getLogger("emoji")
MAP: dict[str, str] = {}
_RX = None
_enabled = True
_CODE = re.compile(r"(<code>.*?</code>|<pre>.*?</pre>|<a [^>]*>)", re.S)


def norm(s: str) -> str:
    return s.replace("\ufe0f", "").strip()


def _compile():
    global _RX
    keys = sorted(MAP, key=len, reverse=True)
    _RX = re.compile("(" + "|".join(re.escape(k) for k in keys) + ")\ufe0f?") if keys else None


def load():
    global MAP
    try:
        with open(config.EMOJI_FILE, encoding="utf-8") as f:
            MAP = json.load(f)
    except (FileNotFoundError, ValueError):
        MAP = {}
    _compile()


def save():
    with open(config.EMOJI_FILE, "w", encoding="utf-8") as f:
        json.dump(MAP, f, ensure_ascii=False, indent=1)
    _compile()


def clear():
    global _enabled
    MAP.clear()
    _enabled = True
    save()


def reenable():
    global _enabled
    _enabled = True


def active() -> bool:
    return _enabled and bool(MAP) and _RX is not None


def apply_text(text):
    if not text or not active() or "<tg-emoji" in text:
        return text
    parts = _CODE.split(text)
    for i in range(0, len(parts), 2):  # las posiciones pares quedan fuera de <code>, <pre> y etiquetas <a>
        parts[i] = _RX.sub(lambda m: f'<tg-emoji emoji-id="{MAP[m.group(1)]}">{m.group(0)}</tg-emoji>', parts[i])
    return "".join(parts)


def apply_markup(markup):
    if not active() or not isinstance(markup, InlineKeyboardMarkup):
        return markup
    rows = []
    for row in markup.inline_keyboard:
        new = []
        for b in row:
            m = _RX.match(b.text or "")
            rest = b.text[m.end():].lstrip() if m else ""
            if m and rest and not b.icon_custom_emoji_id:
                new.append(b.model_copy(update={"text": rest, "icon_custom_emoji_id": MAP[m.group(1)]}))
            else:
                new.append(b)
        rows.append(new)
    return markup.model_copy(update={"inline_keyboard": rows})


class AnimatedEmoji(BaseRequestMiddleware):
    async def __call__(self, make_request, bot, method):
        global _enabled
        if not active():
            return await make_request(bot, method)
        upd = {}
        pm = getattr(method, "parse_mode", None)
        if pm is None or not isinstance(pm, str) or pm.upper() == "HTML":
            for f in ("text", "caption"):
                v = getattr(method, f, None)
                if isinstance(v, str):
                    nv = apply_text(v)
                    if nv != v:
                        upd[f] = nv
        rm = getattr(method, "reply_markup", None)
        if rm is not None:
            nrm = apply_markup(rm)
            if nrm is not rm:
                upd["reply_markup"] = nrm
        if not upd:
            return await make_request(bot, method)
        try:
            return await make_request(bot, method.model_copy(update=upd))
        except TelegramBadRequest as ex:
            if "not modified" in str(ex):
                raise
            res = await make_request(bot, method)  # si también falla sin emojis animados, se propaga el error real
            _enabled = False
            log.warning("Telegram rechazó los emojis animados (%s). Se desactivan hasta reiniciar. "
                        "Revisa que la cuenta dueña del bot tenga Telegram Premium.", ex)
            return res
