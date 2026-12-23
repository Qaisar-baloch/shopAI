import streamlit as st
from comparison import compare, shopping_reply
from db import (
    init_db,
    find_product, get_product_by_id, list_products,
)
from agents import classify_message, generate_reply, resolve_ambiguous_followup
from inventory import build_order_summary, execute_order
from styles import inject_theme, page_header, sidebar_brand, footer

st.set_page_config(page_title="Customer Chat · ShopAI", page_icon="💬", layout="wide")
inject_theme()
sidebar_brand()
init_db()


@st.cache_data(ttl=30)
def cached_full_inventory():
    return [
        {"name": p["name"], "unit": p["unit"],
         "unit_price": float(p["unit_price"]),
         "stock": float(p["current_stock"])}
        for p in list_products()
    ]


if "messages" not in st.session_state:
    st.session_state.messages = []
if "draft_items" not in st.session_state:
    st.session_state.draft_items = []
if "customer_name" not in st.session_state:
    st.session_state.customer_name = "Guest"
if "pending_spend_orders" not in st.session_state:
    st.session_state.pending_spend_orders = []
if "pending_ambiguous" not in st.session_state:
    st.session_state.pending_ambiguous = None


def _trim_messages():
    if len(st.session_state.messages) > 40:
        st.session_state.messages = st.session_state.messages[-40:]


def _add_to_draft(products):
    """Update one product without replacing other pack sizes."""
    for p in products:
        if p["quantity"] <= 0:
            continue
        st.session_state.draft_items = [
            d for d in st.session_state.draft_items
            if d["product_id"] != p["product_id"]
        ]
        st.session_state.draft_items.append({
            "product": p["product"], "product_id": p["product_id"],
            "quantity": p["quantity"], "unit": p["unit"],
            "unit_price": p["unit_price"],
        })


def clear_basket():
    st.session_state.draft_items = []
    st.session_state.pending_ambiguous = None
    st.session_state.pending_spend_orders = []


page_header("New order", "Sales desk",
            "Search the catalog or type an order in English, Urdu or Roman Urdu.")

receipt = st.session_state.pop("receipt", None)
if receipt:
    st.success(receipt)

with st.container(border=True):
    st.subheader("Product catalog")
    products = {p["id"]: p for p in list_products()}
    if products:
        def label(pid):
            p = products[pid]
            return f"{p['name']}  ·  Rs. {p['unit_price']:,.2f} / {p['unit']}"

        left, middle, right = st.columns([3, 1, 1.4], vertical_alignment="bottom")
        pid = left.selectbox("Search products", list(products), format_func=label)
        product = products[pid]
        unit = product["unit"]
        stock = product["current_stock"]
        step = 0.25 if unit.lower() in ("kg", "l", "liter", "litre") else 1
        qty = middle.number_input(f"Quantity ({unit})", min_value=step,
                                  value=type(step)(1), step=step, key=f"qty_{pid}")
        exists = any(d["product_id"] == pid for d in st.session_state.draft_items)
        if right.button("Update quantity" if exists else "Add to basket",
                        disabled=qty > stock, type="primary", use_container_width=True):
            _add_to_draft([dict(product=product["name"], product_id=pid,
                                quantity=qty, unit=unit, unit_price=product["unit_price"])])
            st.rerun()
        if qty > stock:
            st.warning(f"Only {stock:g} {unit} available. Select a smaller quantity or another product.")
        else:
            st.caption(f"{stock:g} {unit} available  ·  Line total Rs. {qty * product['unit_price']:,.2f}")

        with st.expander("Compare in-stock options · budget finder"):
            search, budget = st.columns(2)
            query = search.text_input("Name or alias", placeholder="Search within this unit")
            limit = budget.number_input("Maximum line cost (Rs.)", 0.0, value=1000.0)
            rows = compare(products.values(), query, unit, qty, limit)
            st.caption(f"{qty:g} {unit} each · ranked by line cost. Check pack sizes before choosing.")
            if rows:
                st.dataframe([{"Item": p["name"], "Rs. / unit": p["unit_price"],
                               "Line (Rs.)": cost, "Available": p["current_stock"]}
                              for cost, p in rows], hide_index=True, use_container_width=True)
                option = st.selectbox("Choose a match", [p["id"] for _, p in rows],
                                      format_func=label)
                choice = products[option]
                if st.button("Set basket quantity for this match"):
                    _add_to_draft([dict(product=choice["name"], product_id=option,
                                        quantity=qty, unit=unit, unit_price=choice["unit_price"])])
                    st.rerun()
            else:
                st.info("No matches. Adjust quantity, search or budget.")
    else:
        st.info("Add a product in Inventory to start taking orders.")

with st.container(border=True):
    st.subheader("Basket")
    if not st.session_state.draft_items:
        st.caption("Add a product above or try typing “5kg atta” below.")
    else:
        summary = build_order_summary(st.session_state.draft_items)
        for item in summary["items"] + summary["out_of_stock"]:
            name, price, action = st.columns([3, 1.5, 1], vertical_alignment="center")
            name.write(f"{item['product']}  ×  {item['quantity']:g} {item['unit']}")
            if item["available"]:
                price.write(f"Rs. {item['line_total']:,.2f}")
            else:
                price.warning(item["reason"])
            if action.button("Remove", key=f"remove_{item['product_id']}", use_container_width=True):
                st.session_state.draft_items.remove(next(
                    d for d in st.session_state.draft_items if d["product_id"] == item["product_id"]))
                st.rerun()
        st.divider()
        customer, total = st.columns([2, 1])
        buyer = customer.text_input("Customer name (optional)", placeholder="Guest", max_chars=80,
                                    key="basket_customer")
        total.metric("Available items", f"Rs. {summary['grand_total']:,.2f}")
        st.caption("Stock is deducted when the shopkeeper accepts the order.")
        send, clear = st.columns([2, 1])
        if send.button("Send for approval", type="primary", use_container_width=True,
                       disabled=bool(summary["out_of_stock"]) or not summary["items"]):
            result = execute_order(summary, customer=buyer.strip() or "Guest")
            if result["ok"]:
                st.session_state.receipt = (
                    f"{result['order_code']} · Rs. {result['total']:,.2f} · Awaiting approval")
                clear_basket()
                st.cache_data.clear()
                st.rerun()
            else:
                st.error(result["error"])
        if clear.button("Clear basket", use_container_width=True):
            clear_basket()
            st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


user_msg = st.chat_input("Order or try ‘compare rice under 500’")
if user_msg:
    comparison = shopping_reply(user_msg, products.values())
    if comparison:
        st.session_state.messages.extend([{"role": "user", "content": user_msg},
                                          {"role": "assistant", "content": comparison}])
        _trim_messages()
        st.rerun()
if user_msg:
    st.session_state.messages.append({"role": "user", "content": user_msg})
    with st.chat_message("user"):
        st.markdown(user_msg)

    with st.chat_message("assistant"):
        with st.spinner("Ek second..."):
            # CHANGED (bug fix): if the bot just asked "which size?", try
            # to resolve THIS message against those specific options
            # first, before running the full parser from scratch. This
            # is what makes a short follow-up like "5kg wla kardo" work
            # instead of requiring the customer to repeat the product
            # name every time.
            pending = st.session_state.get("pending_ambiguous")
            resolved_option = None
            if pending:
                resolved_option = resolve_ambiguous_followup(pending, user_msg)

            if resolved_option:
                qty = pending.get("requested_qty") or 1.0
                _add_to_draft([{
                    "product": resolved_option["name"],
                    "product_id": resolved_option["product_id"],
                    "quantity": qty,
                    "unit": resolved_option["unit"],
                    "unit_price": resolved_option["unit_price"],
                }])
                st.session_state.pending_ambiguous = None
                data = {
                    "added_items": [{
                        "name": resolved_option["name"], "qty": qty,
                        "unit": resolved_option["unit"],
                    }],
                    "draft_total": sum(
                        d["quantity"] * d["unit_price"] for d in st.session_state.draft_items
                    ),
                }
                reply = generate_reply(user_msg, "order_intent", data, "ur_roman")
                st.markdown(reply)
                st.session_state.messages.append({"role": "assistant", "content": reply})
                _trim_messages()
                st.rerun()

            # A pending question existed but this message didn't answer
            # it (e.g. the customer asked something unrelated instead) —
            # clear it so they don't stay stuck, then parse normally.
            if pending and not resolved_option:
                st.session_state.pending_ambiguous = None

            parsed = classify_message(user_msg)
            intent = parsed.get("intent", "other")
            language = parsed.get("language", "en")
            products = parsed.get("products", [])
            ambiguous = parsed.get("ambiguous", [])
            spend_orders = parsed.get("spend_orders", [])
            mismatches = parsed.get("unit_mismatch", [])
            rate_limit = parsed.get("_rate_limit")   # set by classifier if Groq failed

            # P1: explicit rate-limit — say so honestly, no fake reply
            if rate_limit and rate_limit.get("kind") == "rate_limit":
                wait_txt = ""
                if rate_limit.get("retry_seconds"):
                    mins = max(1, rate_limit["retry_seconds"] // 60)
                    wait_txt = f" ({mins} min baad try karein)" if language == "ur_roman" \
                               else f" (~{mins} min)"
                reply = (
                    f"⚠️ AI service ka daily limit khatam ho gaya hai{wait_txt}.\n\n"
                    f"Filhal simple orders **offline** handle ho rahe hain:\n"
                    f"- `2kg atta`\n- `1 dozen eggs`\n- `100 ka tel`\n\n"
                    f"Ye try karein."
                    if language in ("ur_roman", "ur") else
                    f"⚠️ The AI service has reached its daily limit{wait_txt}.\n\n"
                    f"Simple orders are still handled offline:\n"
                    f"- `2kg atta`\n- `1 dozen eggs`\n- `100 ka tel`\n\n"
                    f"Give these a try."
                )

            # P2: unit mismatch
            elif mismatches and not products:
                m = mismatches[0]
                real = find_product(m.get("product", ""))
                data = {"mismatch": {
                    "product": m.get("product"),
                    "catalog_unit": real["unit"] if real else "?",
                    "price_per_unit": float(real["unit_price"]) if real else 0,
                }}
                reply = generate_reply(user_msg, "unit_mismatch", data, language)

            # P3: over-stock
            elif any(p.get("exceeds_stock") for p in products):
                bad = next(p for p in products if p.get("exceeds_stock"))
                reply = (
                    f"Sirf {bad['stock_available']} {bad['unit']} {bad['product']} bacha hai. "
                    f"Aap ne {bad['quantity']} maanga. Kitna lena chahenge?"
                )

            # P4: products and/or spend orders and/or ambiguous
            elif products or spend_orders or ambiguous:
                added_items_payload = []
                if products:
                    _add_to_draft(products)
                    added_items_payload = [
                        {"name": p["product"], "qty": p["quantity"], "unit": p["unit"]}
                        for p in products
                    ]
                actionable_spend = [
                    s for s in spend_orders
                    if s.get("fulfilment") in ("fraction", "full_units_with_leftover")
                    and not s.get("exceeds_stock")
                ]
                st.session_state.pending_spend_orders = actionable_spend

                # CHANGED (bug fix): remember what we just asked about so
                # a short follow-up reply can resolve it next turn (see
                # resolve_ambiguous_followup above). Only tracks the
                # first ambiguous item — good enough for a hackathon demo
                # where one disambiguation at a time is the common case.
                if ambiguous:
                    first = ambiguous[0]
                    st.session_state.pending_ambiguous = {
                        "family": first["family"],
                        "requested_qty": first.get("requested_qty") or 1.0,
                        "options": [
                            {
                                "product_id": o["id"],
                                "name": o["name"],
                                "unit": o["unit"],
                                "unit_price": float(o["unit_price"]),
                            }
                            for o in first["options"]
                        ],
                    }
                else:
                    st.session_state.pending_ambiguous = None

                data = {
                    "added_items": added_items_payload,
                    "spend_orders": spend_orders,
                    "ambiguous": ambiguous,
                    "draft_total": sum(d["quantity"] * d["unit_price"]
                                       for d in st.session_state.draft_items),
                }
                reply = generate_reply(user_msg, intent, data, language)

            elif intent == "greeting":
                reply = generate_reply(user_msg, intent, {"note": "greeted"}, language)

            elif intent == "inventory_query":
                all_items = cached_full_inventory()
                in_stock = [it for it in all_items if it["stock"] > 0]
                reply = generate_reply(user_msg, intent, {"all_items": in_stock}, language)

            elif intent in ("product_query", "price_query"):
                all_items = cached_full_inventory()
                in_stock = [it for it in all_items if it["stock"] > 0]
                reply = generate_reply(user_msg, "inventory_query",
                                       {"all_items": in_stock}, language)

            elif intent == "confirm":
                pending = st.session_state.get("pending_spend_orders", [])
                if pending:
                    for s in pending:
                        _add_to_draft([{
                            "product": s["product"], "product_id": s["product_id"],
                            "quantity": s["computed_quantity"], "unit": s["unit"],
                            "unit_price": s["unit_price"],
                        }])
                    st.session_state.pending_spend_orders = []
                    reply = "Theek hai, add kar diya. Upar Send for approval dabaiye."
                else:
                    reply = "Upar 'Send for approval' button dabaiye. 🙂"

            elif intent == "cancel":
                st.session_state.draft_items = []
                st.session_state.pending_ambiguous = None
                st.session_state.pending_spend_orders = []
                reply = "Cancel kar diya."

            else:
                unknown = parsed.get("unknown", [])
                if unknown:
                    reply = f"Ye products nahi hain: {', '.join(unknown)}. Try: atta, chawal, doodh, anday, cheeni, tel."
                else:
                    reply = (
                        "Main samajh nahi paya. Try:\n"
                        "- Order: `5kg atta, 1 dozen eggs`\n"
                        "- Price: `atta ka rate`\n"
                        "- Stock: `stock me kia hai`"
                    )

            if not reply or not reply.strip():
                reply = "Dobara likh dein? Jaise: `5kg atta`."

            st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})
            _trim_messages()
            st.rerun()

