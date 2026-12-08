"""Textos del bot (español / inglés). Edita aquí el tono de tu tienda y las reglas (ob_terms)."""

T = {
"es": {
 # ---- menú principal ----
 "welcome": "🌟 <b>{shop}</b>\n▬▬▬▬▬▬▬▬▬▬▬▬▬▬\nProductos digitales con entrega automática, pagos en cripto y ayuda de verdad.\n\n👛 Tu saldo: <b>{bal}</b>\n\n¿Qué hacemos hoy? 👇",
 "store": "🛒 Catálogo", "orders": "🧾 Mis compras", "topup": "💎 Cargar saldo", "settings": "⚙️ Mi cuenta",
 "support": "🛟 Ayuda", "refer": "🎁 Invita y gana", "language": "🌐 Idioma", "back": "◀️ Volver",
 # ---- catálogo ----
 "empty": "🌫 El catálogo está vacío por ahora. Vuelve en unos minutos.",
 "cats": "🗂 <b>Catálogo</b>\nElige una categoría:", "prods": "🛍 <b>{cat}</b>\nToca un producto para ver los detalles:",
 "not_found": "Ese producto ya no está disponible.", "no_stock": "Sin unidades disponibles.",
 "price_each": "💎 Precio: <b>{p}</b> c/u", "in_stock": "📦 Disponibles: <b>{n}</b>",
 "sold_out": "⏳ <b>Sin stock por ahora</b>\nPuedes reservar tu unidad: se cobra hoy y te llega sola apenas repongamos.",
 "sold_out_np": "🚫 <b>Agotado</b>",
 "qty": "🔢 Cantidad: <b>{q}</b>", "total": "🧾 Total: <b>{t}</b>",
 "reserve": "⏳ Reservar ahora", "buy": "🛒 Comprar ahora", "copy_link": "🔗 Copiar enlace", "note": "📋 Detalles y notas",
 "description": "Qué incluye:", "note_title": "Lo que debes saber:",
 "stock_btn": "Stock: {n}", "refresh": "🔄 Actualizar", "prev": "◀️ Anterior", "next": "Siguiente ▶️",
 "legend": "🔵 disponible · 🟢 poco stock · 🔴 agotado (reserva)", "updated": "Actualizado {time}",
 # ---- compra ----
 "confirm": "🧾 <b>Resumen de tu compra</b>\n▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n{name} × {q}\nTotal: <b>{total}</b>\nTu saldo: {bal}\n\nElige cómo pagar 👇",
 "preorder_warn": "⏳ {n} unidad(es) quedarán en <b>reserva</b> y se entregan solas cuando haya stock.",
 "pay_balance": "👛 Pagar con mi saldo", "pay_binance": "🟡 Pagar con Binance Pay",
 "err_product_not_found": "Ese producto ya no está disponible.", "err_out_of_stock": "Sin unidades disponibles.",
 "err_insufficient_balance": "Tu saldo no alcanza. Carga saldo y vuelve a intentar.",
 "order_done": "🎉 <b>¡Compra #{id} completada!</b>\nTu pedido te llegó en el mensaje anterior.",
 "delivered_head": "🎁 <b>Pedido #{id} listo</b> · {name}\n\n", "delivered_file": "Tus productos van en el archivo adjunto.",
 "preorder_left": "⏳ Reserva activa: faltan <b>{n}</b> unidad(es). Las recibirás aquí apenas lleguen.",
 # ---- facturas y verificación ----
 "inv_order": "🔖 Pedido <b>#{id}</b>\n📦 {name} × {q}\n💲 Total: <b>{total}</b>",
 "inv_deposit": "💎 Carga de saldo: <b>${amt}</b>",
 "invoice": ("💠 <b>FACTURA · BINANCE PAY</b>\n▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n\n{label}\n\n"
             "💵 Paga exactamente: <b>{pay} USDT</b>\n🏷 Titular: {acc}\n🆔 Pay ID: <code>{pid}</code>\n\n"
             "<b>En 4 pasos</b>\n① Binance → Pay → Enviar\n② Pega el Pay ID como destinatario\n"
             "③ Envía exactamente <b>{pay} USDT</b>\n④ Copia el ID de transacción del historial y mándalo aquí\n\n"
             "⏳ Esta factura caduca en {mins} min."),
 "invoice_chain": ("💠 <b>FACTURA · {title}</b>\n▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n\n{label}\n\n💵 Paga exactamente: <b>{pay} {coin}</b>\n"
                   "🌐 Red: <b>{net}</b>\n📥 Dirección:\n<code>{addr}</code>\n\n<b>Cómo hacerlo</b>\n{steps}\n\n"
                   "⚠️ {warn}\n⏳ Esta factura caduca en {mins} min."),
 "steps_bep20": "① Abre tu billetera o exchange\n② Envía USDT por la red <b>BEP20 (BSC)</b> a la dirección de arriba\n③ Manda el monto exacto\n④ Copia el <b>hash</b> de la transacción (empieza con 0x) y pégalo aquí",
 "steps_ton": "① Abre tu billetera TON (Tonkeeper, @wallet…)\n② Envía USDT por la red <b>TON</b> a la dirección de arriba\n③ Manda el monto exacto\n④ Toca <b>Ya pagué — verificar</b>",
 "steps_ltc": "① Abre tu billetera de Litecoin\n② Envía los LTC indicados a la dirección de arriba\n③ Copia el <b>TXID</b> de la transacción\n④ Pégalo aquí (se valida con 1 confirmación de red)",
 "warn_bep20": "Solo USDT por BEP20. Otra red o moneda se pierde.", "warn_ton": "Solo USDT por la red TON. Otra red o moneda se pierde.",
 "warn_ltc": "Solo Litecoin (LTC). El monto sale del precio actual.",
 "copy_amount": "📋 Copiar monto exacto", "copy_id": "🆔 Copiar Pay ID", "copy_addr": "📋 Copiar dirección",
 "send_tx": "✅ Ya pagué — enviar ID", "verify_now": "✅ Ya pagué — verificar", "cancel_pay": "🚫 Cancelar pago",
 "ask_tx": "📨 Perfecto. Envíame ahora el <b>ID de transacción</b> (en Binance: Pay → Historial).",
 "cancelled": "🚫 Pago cancelado. Cuando quieras, retomamos.",
 "tx_invalid": "Mmm, ese ID no parece válido. Cópialo tal cual aparece en tu historial.",
 "inv_closed": "Esta factura ya no está activa.",
 "inv_expired": "⌛ La factura caducó. Si ya pagaste, escríbenos desde Ayuda con tu ID de transacción.",
 "too_many": "Demasiados intentos con esta factura. Escríbenos desde Ayuda con tu ID de transacción.",
 "tx_used": "Ese ID de transacción ya fue usado en otro pago.",
 "verifying": "🔍 <b>Buscando tu pago…</b>\n\nRef: <code>{tx}</code>\n\n{bar} {pct}%\n\nEstamos revisando la red; puede tardar hasta un minuto y medio. No cierres el chat.",
 "manual_review": "🧾 <b>Comprobante recibido</b>\n\nTu pago quedó en revisión. Apenas lo confirmemos, tu pedido llega aquí mismo (suele tomar pocos minutos).",
 "pay_ok": "✅ <b>¡Pago confirmado!</b> Preparando tu pedido…",
 "pay_not_found": "🔎 Todavía no vemos ese pago. Revisa que el ID y el monto exacto sean correctos y vuelve a enviar el ID en un par de minutos (a veces los pagos tardan en aparecer).",
 "pay_pending": "⏳ Encontramos tu transacción, pero aún no tiene suficientes confirmaciones. Vuelve a enviar el ID en un par de minutos.",
 "inv_expired_note": "⌛ La factura #{id} caducó. Si ya habías pagado, escríbenos desde Ayuda con tu ID de transacción.",
 "deposit_ok": "💎 <b>Saldo cargado:</b> {amt}",
 # ---- compras / recargas ----
 "no_orders": "Todavía no tienes compras. ¡El catálogo te espera! 🛒", "orders_title": "🧾 <b>Tus últimas compras</b>",
 "order_detail": "🧾 <b>Pedido #{id}</b>\nEstado: {st}\n{name} × {q} (entregadas: {d})\nTotal: {total}\nFecha: {date}",
 "st_pending_payment": "Esperando pago", "st_paid": "Pagado", "st_completed": "Entregado", "st_preorder": "En reserva",
 "st_cancelled": "Cancelado", "st_expired": "Caducado", "st_refunded": "Reembolsado",
 "topup_title": "💎 <b>Cargar saldo</b>\nSaldo actual: <b>{bal}</b>\n\n¿Con qué quieres cargar?",
 "topup_amount": "💎 <b>{label}</b>\n¿Cuánto quieres cargar? (mínimo ${min:g}):",
 "other_amount": "✍️ Otro monto", "ask_amount": "Escribe el monto en USD (mínimo {min:g}):",
 "amount_invalid": "Monto no válido. El mínimo es {min:g} USD.", "no_binance": "Los pagos por Binance no están configurados.",
 "no_method": "Ese método de carga no está disponible.", "ltc_price_fail": "No pudimos obtener el precio de LTC ahora. Intenta en un momento.",
 "no_deposits": "Aún no has cargado saldo.", "deposits_title": "🧾 <b>Tus recargas</b>",
 # ---- referidos / idioma ----
 "refer_text": ("🎁 <b>Invita y gana</b>\n\nGana <b>{pct}%</b> de cada compra que hagan tus invitados, directo a tu saldo.\n\n"
                "👥 Invitados: <b>{n}</b>\n💰 Ganado: <b>{earned}</b>\n\n🔗 Tu enlace personal:\n{link}"),
 "ref_earned": "🎉 Un invitado tuyo compró y ganaste <b>{amt}</b>.",
 "choose_lang": "🌐 Elige tu idioma:", "choose_cur": "💱 Elige cómo quieres ver los precios:",
 # ---- mi cuenta ----
 "profile": ("🪪 <b>Tu perfil</b>\n▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n🆔 ID: <code>{id}</code>\n👤 Usuario: {user}\n📧 Correo: {email}\n"
             "👛 Saldo: <b>{bal}</b>\n💱 Moneda: {cur}\n🌐 Idioma: {lang}\n📍 País: {region}\n"
             "🔔 Avisos: {notif}\n📅 Con nosotros desde: {joined}"),
 "not_set": "Sin definir", "on": "Activados ✅", "off": "Silenciados 🔕",
 "b_stats": "📈 Mi actividad", "b_notif": "🔔 Avisos", "b_email": "📧 Mi correo",
 "b_deposits": "🧾 Mis recargas", "b_region": "📍 Mi país", "b_gift": "🎁 Canjear código",
 "b_tutorial": "💡 Cómo funciona", "b_prices": "📋 Lista de precios", "b_currency": "💱 Moneda",
 "b_view": "🖥 Diseño del catálogo", "b_group": "🗂 Agrupar por categoría", "b_api": "🔌 API revendedores",
 "stats_text": ("📈 <b>Tu actividad</b>\n\nCompras: <b>{n}</b>\nGastado: <b>{spent}</b>\nCargado: <b>{dep}</b>\n"
                "Invitados: <b>{refs}</b>\nGanado por invitados: <b>{earned}</b>"),
 "ask_email": "Escribe tu correo electrónico:", "email_invalid": "Ese correo no parece válido. Inténtalo otra vez.",
 "ask_region": "¿Desde qué país nos escribes?", "saved": "✅ Guardado.",
 "ask_gift": "Escribe tu código de regalo:", "gift_invalid": "Ese código no es válido o ya se agotó.",
 "gift_used": "Ya canjeaste este código.", "gift_ok": "🎁 ¡Canjeado! <b>{amt}</b> ya están en tu saldo.",
 "tutorial_text": ("💡 <b>Cómo funciona</b>\n\n① Entra al <b>Catálogo</b> y elige tu producto\n② Ajusta la cantidad y toca Comprar\n"
                   "③ Paga con tu saldo o con cripto\n④ Si pagas con cripto, mándanos el ID de la transacción\n"
                   "⑤ Recibes tu pedido aquí mismo, en automático\n\nSi algo está agotado, puedes <b>reservarlo</b>: se entrega solo al reponer.\n"
                   "Tip: carga saldo una vez y compra con un toque."),
 "prices_title": "📋 <b>Lista de precios</b>", "stock_short": "{n} disp.", "preorder_short": "reserva",
 "api_text": "🔌 <b>API para revendedores</b>\n\nTu descuento: <b>{disc}%</b>\nTu clave: {key}\n\n{doc}",
 "api_doc": "Encabezado: <code>X-API-Key</code>\nGET /api/v1/products\nGET /api/v1/balance\nPOST /api/v1/buy {{\"product_id\":1,\"qty\":2}}",
 "api_off": "La API HTTP no está activada en esta tienda.", "api_gen": "🔑 Generar clave", "api_regen": "🔄 Regenerar clave",
 # ---- configuración inicial ----
 "ob_lang": "👋 <b>Welcome · Bienvenido</b>\n\nVamos a dejar tu cuenta lista en un minuto.\nChoose your language · Elige tu idioma:",
 "ob_cur": ("💱 <b>Paso 2/5 · Tu moneda</b>\n\nSeleccionada: {flag} <b>{code}</b> · {name}\nEjemplo: $1.00 = <b>{ex}</b>\n\n"
            "Todo se cobra en USDT. La moneda que elijas solo cambia cómo ves los precios; siempre te mostramos el equivalente en dólares."),
 "ob_email": ("📧 <b>Paso 3/5 · Tu correo</b> (opcional)\n\nLo usamos para avisos importantes de tu cuenta y tus pedidos. "
              "Puedes agregarlo ahora o después en <b>Mi cuenta</b>."),
 "ob_chan": ("📣 <b>Paso 4/5 · Nuestro canal</b>\n\nAhí soltamos novedades, restock y promos antes que nadie. "
             "Únete y toca <b>Ya me uní</b>, o sáltalo."),
 "ob_terms": ("📜 <b>Paso 5/5 · Reglas de la casa</b>\n\n<blockquote>"
              "• Revisa producto, precio y duración antes de confirmar. Los precios pueden cambiar, pero tus pedidos ya hechos no.\n"
              "• Las entregas son digitales e inmediatas; la garantía (si aplica) aparece en la ficha de cada producto.\n"
              "• Los reembolsos por motivos válidos se acreditan como saldo de la tienda, no en efectivo.\n"
              "• Jamás te pediremos contraseñas ni códigos fuera de este bot.\n"
              "• El abuso (reclamos falsos, contracargos, cuentas múltiples para promos, explotar errores) puede restringir tu cuenta.\n"
              "• Podemos actualizar estas reglas; seguir usando la tienda significa que las aceptas."
              "</blockquote>\n\n📩 ¿Quieres el texto completo? Pídelo en Ayuda.\n\nToca <b>Acepto</b> para entrar."),
 "ob_ready": "🎉 <b>¡Listo, {name}!</b> Tu cuenta quedó configurada.",
 "ob_add_email": "📧 Agregar mi correo", "ob_skip": "⏭ Omitir", "ob_join": "📣 Unirme al canal", "ob_check": "✅ Ya me uní",
 "ob_agree": "✅ Acepto — entrar a la tienda", "ob_full": "📩 Pedir texto completo", "ob_cont": "Continuar ▶️",
 "ob_not_joined": "Aún no te vemos en el canal. Únete y vuelve a tocar «Ya me uní».",
 "ob_first": "Primero termina la configuración inicial. Envía /start.",
},
"en": {
 "welcome": "🌟 <b>{shop}</b>\n▬▬▬▬▬▬▬▬▬▬▬▬▬▬\nDigital goods with automatic delivery, crypto payments and real support.\n\n👛 Your balance: <b>{bal}</b>\n\nWhat shall we do today? 👇",
 "store": "🛒 Catalog", "orders": "🧾 My purchases", "topup": "💎 Add funds", "settings": "⚙️ My account",
 "support": "🛟 Help", "refer": "🎁 Invite & earn", "language": "🌐 Language", "back": "◀️ Back",
 "empty": "🌫 The catalog is empty for now. Check back in a few minutes.",
 "cats": "🗂 <b>Catalog</b>\nPick a category:", "prods": "🛍 <b>{cat}</b>\nTap a product to see the details:",
 "not_found": "That product is no longer available.", "no_stock": "No units available.",
 "price_each": "💎 Price: <b>{p}</b> each", "in_stock": "📦 Available: <b>{n}</b>",
 "sold_out": "⏳ <b>Out of stock for now</b>\nYou can reserve your unit: you're charged today and it arrives on its own as soon as we restock.",
 "sold_out_np": "🚫 <b>Sold out</b>",
 "qty": "🔢 Quantity: <b>{q}</b>", "total": "🧾 Total: <b>{t}</b>",
 "reserve": "⏳ Reserve now", "buy": "🛒 Buy now", "copy_link": "🔗 Copy link", "note": "📋 Details & notes",
 "description": "What's included:", "note_title": "Good to know:",
 "stock_btn": "Stock: {n}", "refresh": "🔄 Refresh", "prev": "◀️ Previous", "next": "Next ▶️",
 "legend": "🔵 available · 🟢 low stock · 🔴 sold out (reserve)", "updated": "Updated {time}",
 "confirm": "🧾 <b>Your order summary</b>\n▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n{name} × {q}\nTotal: <b>{total}</b>\nYour balance: {bal}\n\nChoose how to pay 👇",
 "preorder_warn": "⏳ {n} unit(s) will be <b>reserved</b> and delivered automatically once restocked.",
 "pay_balance": "👛 Pay with my balance", "pay_binance": "🟡 Pay with Binance Pay",
 "err_product_not_found": "That product is no longer available.", "err_out_of_stock": "No units available.",
 "err_insufficient_balance": "Your balance isn't enough. Add funds and try again.",
 "order_done": "🎉 <b>Purchase #{id} complete!</b>\nYour order arrived in the previous message.",
 "delivered_head": "🎁 <b>Order #{id} ready</b> · {name}\n\n", "delivered_file": "Your items are in the attached file.",
 "preorder_left": "⏳ Reservation active: <b>{n}</b> unit(s) to go. You'll get them here as soon as they arrive.",
 "inv_order": "🔖 Order <b>#{id}</b>\n📦 {name} × {q}\n💲 Total: <b>{total}</b>",
 "inv_deposit": "💎 Add funds: <b>${amt}</b>",
 "invoice": ("💠 <b>INVOICE · BINANCE PAY</b>\n▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n\n{label}\n\n"
             "💵 Pay exactly: <b>{pay} USDT</b>\n🏷 Account: {acc}\n🆔 Pay ID: <code>{pid}</code>\n\n"
             "<b>In 4 steps</b>\n① Binance → Pay → Send\n② Paste the Pay ID as recipient\n"
             "③ Send exactly <b>{pay} USDT</b>\n④ Copy the transaction ID from history and send it here\n\n"
             "⏳ This invoice expires in {mins} min."),
 "invoice_chain": ("💠 <b>INVOICE · {title}</b>\n▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n\n{label}\n\n💵 Pay exactly: <b>{pay} {coin}</b>\n"
                   "🌐 Network: <b>{net}</b>\n📥 Address:\n<code>{addr}</code>\n\n<b>How to do it</b>\n{steps}\n\n"
                   "⚠️ {warn}\n⏳ This invoice expires in {mins} min."),
 "steps_bep20": "① Open your wallet or exchange\n② Send USDT on <b>BEP20 (BSC)</b> to the address above\n③ Send the exact amount\n④ Copy the transaction <b>hash</b> (starts with 0x) and paste it here",
 "steps_ton": "① Open your TON wallet (Tonkeeper, @wallet…)\n② Send USDT on the <b>TON</b> network to the address above\n③ Send the exact amount\n④ Tap <b>I paid — verify</b>",
 "steps_ltc": "① Open your Litecoin wallet\n② Send the LTC amount shown to the address above\n③ Copy the transaction <b>TXID</b>\n④ Paste it here (needs 1 network confirmation)",
 "warn_bep20": "USDT on BEP20 only. Other networks or coins are lost.", "warn_ton": "USDT on the TON network only. Other networks or coins are lost.",
 "warn_ltc": "Litecoin (LTC) only. The amount comes from the current price.",
 "copy_amount": "📋 Copy exact amount", "copy_id": "🆔 Copy Pay ID", "copy_addr": "📋 Copy address",
 "send_tx": "✅ I paid — send ID", "verify_now": "✅ I paid — verify", "cancel_pay": "🚫 Cancel payment",
 "ask_tx": "📨 Great. Now send me the <b>transaction ID</b> (in Binance: Pay → History).",
 "cancelled": "🚫 Payment cancelled. We can pick it up whenever you like.",
 "tx_invalid": "Hmm, that ID doesn't look valid. Copy it exactly as shown in your history.",
 "inv_closed": "This invoice is no longer active.",
 "inv_expired": "⌛ The invoice expired. If you already paid, message us via Help with your transaction ID.",
 "too_many": "Too many attempts on this invoice. Message us via Help with your transaction ID.",
 "tx_used": "That transaction ID was already used for another payment.",
 "verifying": "🔍 <b>Looking for your payment…</b>\n\nRef: <code>{tx}</code>\n\n{bar} {pct}%\n\nWe're checking the network; it can take up to a minute and a half. Please keep this chat open.",
 "manual_review": "🧾 <b>Receipt received</b>\n\nYour payment is under review. As soon as we confirm it, your order arrives right here (usually a few minutes).",
 "pay_ok": "✅ <b>Payment confirmed!</b> Preparing your order…",
 "pay_not_found": "🔎 We can't see that payment yet. Check the ID and the exact amount, then resend the ID in a couple of minutes (payments sometimes take a while to show up).",
 "pay_pending": "⏳ We found your transaction, but it doesn't have enough confirmations yet. Resend the ID in a couple of minutes.",
 "inv_expired_note": "⌛ Invoice #{id} expired. If you had already paid, message us via Help with your transaction ID.",
 "deposit_ok": "💎 <b>Funds added:</b> {amt}",
 "no_orders": "No purchases yet. The catalog is waiting for you! 🛒", "orders_title": "🧾 <b>Your latest purchases</b>",
 "order_detail": "🧾 <b>Order #{id}</b>\nStatus: {st}\n{name} × {q} (delivered: {d})\nTotal: {total}\nDate: {date}",
 "st_pending_payment": "Awaiting payment", "st_paid": "Paid", "st_completed": "Delivered", "st_preorder": "Reserved",
 "st_cancelled": "Cancelled", "st_expired": "Expired", "st_refunded": "Refunded",
 "topup_title": "💎 <b>Add funds</b>\nCurrent balance: <b>{bal}</b>\n\nHow would you like to add funds?",
 "topup_amount": "💎 <b>{label}</b>\nHow much would you like to add? (minimum ${min:g}):",
 "other_amount": "✍️ Other amount", "ask_amount": "Type the amount in USD (minimum {min:g}):",
 "amount_invalid": "Invalid amount. The minimum is {min:g} USD.", "no_binance": "Binance payments are not configured.",
 "no_method": "That payment method is not available.", "ltc_price_fail": "Couldn't get the LTC price right now. Try again in a moment.",
 "no_deposits": "You haven't added funds yet.", "deposits_title": "🧾 <b>Your top-ups</b>",
 "refer_text": ("🎁 <b>Invite & earn</b>\n\nEarn <b>{pct}%</b> of every purchase your invitees make, straight to your balance.\n\n"
                "👥 Invitees: <b>{n}</b>\n💰 Earned: <b>{earned}</b>\n\n🔗 Your personal link:\n{link}"),
 "ref_earned": "🎉 One of your invitees bought something and you earned <b>{amt}</b>.",
 "choose_lang": "🌐 Choose your language:", "choose_cur": "💱 Choose how you want to see prices:",
 "profile": ("🪪 <b>Your profile</b>\n▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n🆔 ID: <code>{id}</code>\n👤 Username: {user}\n📧 Email: {email}\n"
             "👛 Balance: <b>{bal}</b>\n💱 Currency: {cur}\n🌐 Language: {lang}\n📍 Country: {region}\n"
             "🔔 Alerts: {notif}\n📅 With us since: {joined}"),
 "not_set": "Not set", "on": "On ✅", "off": "Muted 🔕",
 "b_stats": "📈 My activity", "b_notif": "🔔 Alerts", "b_email": "📧 My email",
 "b_deposits": "🧾 My top-ups", "b_region": "📍 My country", "b_gift": "🎁 Redeem code",
 "b_tutorial": "💡 How it works", "b_prices": "📋 Price list", "b_currency": "💱 Currency",
 "b_view": "🖥 Catalog layout", "b_group": "🗂 Group by category", "b_api": "🔌 Reseller API",
 "stats_text": ("📈 <b>Your activity</b>\n\nPurchases: <b>{n}</b>\nSpent: <b>{spent}</b>\nAdded: <b>{dep}</b>\n"
                "Invitees: <b>{refs}</b>\nInvite earnings: <b>{earned}</b>"),
 "ask_email": "Type your email address:", "email_invalid": "That email doesn't look valid. Try again.",
 "ask_region": "Which country are you writing from?", "saved": "✅ Saved.",
 "ask_gift": "Type your gift code:", "gift_invalid": "That code is invalid or used up.",
 "gift_used": "You already redeemed this code.", "gift_ok": "🎁 Redeemed! <b>{amt}</b> is now in your balance.",
 "tutorial_text": ("💡 <b>How it works</b>\n\n① Open the <b>Catalog</b> and pick your product\n② Set the quantity and tap Buy\n"
                   "③ Pay with your balance or crypto\n④ If you pay with crypto, send us the transaction ID\n"
                   "⑤ You get your order right here, automatically\n\nIf something is sold out you can <b>reserve</b> it: it's delivered on restock.\n"
                   "Tip: add funds once and buy in one tap."),
 "prices_title": "📋 <b>Price list</b>", "stock_short": "{n} avail.", "preorder_short": "reserve",
 "api_text": "🔌 <b>Reseller API</b>\n\nYour discount: <b>{disc}%</b>\nYour key: {key}\n\n{doc}",
 "api_doc": "Header: <code>X-API-Key</code>\nGET /api/v1/products\nGET /api/v1/balance\nPOST /api/v1/buy {{\"product_id\":1,\"qty\":2}}",
 "api_off": "The HTTP API is not enabled in this shop.", "api_gen": "🔑 Generate key", "api_regen": "🔄 Regenerate key",
 "ob_lang": "👋 <b>Welcome · Bienvenido</b>\n\nLet's get your account ready in a minute.\nChoose your language · Elige tu idioma:",
 "ob_cur": ("💱 <b>Step 2/5 · Your currency</b>\n\nSelected: {flag} <b>{code}</b> · {name}\nExample: $1.00 = <b>{ex}</b>\n\n"
            "Everything is charged in USDT. The currency you pick only changes how prices look; we always show the dollar equivalent."),
 "ob_email": ("📧 <b>Step 3/5 · Your email</b> (optional)\n\nWe use it for important account and order notices. "
              "Add it now or later under <b>My account</b>."),
 "ob_chan": ("📣 <b>Step 4/5 · Our channel</b>\n\nWe drop news, restocks and promos there first. "
             "Join and tap <b>I joined</b>, or skip it."),
 "ob_terms": ("📜 <b>Step 5/5 · House rules</b>\n\n<blockquote>"
              "• Check product, price and duration before confirming. Prices may change, but your existing orders won't.\n"
              "• Deliveries are digital and immediate; any warranty is listed on each product page.\n"
              "• Refunds for valid reasons are credited as shop balance, not cash.\n"
              "• We will never ask for passwords or codes outside this bot.\n"
              "• Abuse (false claims, chargebacks, multiple accounts for promos, exploiting errors) may restrict your account.\n"
              "• We may update these rules; continuing to use the shop means you accept them."
              "</blockquote>\n\n📩 Want the full text? Ask in Help.\n\nTap <b>I agree</b> to enter."),
 "ob_ready": "🎉 <b>All set, {name}!</b> Your account is ready.",
 "ob_add_email": "📧 Add my email", "ob_skip": "⏭ Skip", "ob_join": "📣 Join the channel", "ob_check": "✅ I joined",
 "ob_agree": "✅ I agree — enter the shop", "ob_full": "📩 Ask for full text", "ob_cont": "Continue ▶️",
 "ob_not_joined": "We can't see you in the channel yet. Join and tap «I joined» again.",
 "ob_first": "Please finish the initial setup first. Send /start.",
},
}


def t(user_or_lang, key, **kw):
    lang = user_or_lang.get("lang", "es") if isinstance(user_or_lang, dict) else (user_or_lang or "es")
    s = T.get(lang, T["es"]).get(key) or T["es"].get(key) or key
    try:
        return s.format(**kw)
    except (KeyError, IndexError):
        return s
