import streamlit as st
from db import (
    init_db,
    pending_orders,
    recent_orders,
    order_items_for,
)
from inventory import accept_order, reject_order, reopen_order
from styles import inject_theme, page_header, sidebar_brand, footer

st.set_page_config(page_title="Orders · ShopAI", page_icon="🧾", layout="wide")
inject_theme()
sidebar_brand()
init_db()


@st.cache_data(ttl=10)
def cached_pending():
    return pending_orders()


@st.cache_data(ttl=10)
def cached_recent(limit=50):
    return recent_orders(limit)


@st.cache_data(ttl=10)
def cached_items(order_id):
    return order_items_for(order_id)


# ---------------------------------------------------------------
# Page header
# ---------------------------------------------------------------
page_header(
    "Order queue",
    "Fulfillment",
    "Check each basket before accepting. Only approved orders reduce stock.",
)


# ================================================================
# SECTION 1 — Pending orders
# ================================================================
def decide(action, order):
    result = action(order["id"])
    st.cache_data.clear()
    message = {
        accept_order: "Confirmed and stock updated",
        reject_order: "Rejected without changing stock",
        reopen_order: "Reopened for review",
    }[action]
    st.session_state["order_feedback"] = (
        result["ok"], result.get("error", f"{order['order_code']} · {message}")
    )
    st.rerun()


feedback = st.session_state.pop("order_feedback", None)
if feedback:
    (st.success if feedback[0] else st.error)(feedback[1])
pending = cached_pending()

if pending:
    st.subheader(f"🔔 Pending Orders ({len(pending)})")
    st.caption("These orders are waiting for shopkeeper approval. Stock is NOT yet deducted.")

    for order in pending:
        items = cached_items(order["id"])

        with st.expander(
            f"**{order['order_code']}** — {order['customer']} — Rs.{order['total']:.2f}  ·  PENDING",
            expanded=True,
        ):
            st.markdown(f"**Placed:** {order['created_at'][:19]}")

            if items:
                st.markdown("**Items:**")
                for it in items:
                    st.markdown(
                        f"- {it['product_name']} — {it['quantity']} {it['unit']} "
                        f"× Rs.{it['unit_price']:.2f} = **Rs.{it['line_total']:.2f}**"
                    )
            else:
                st.caption("No items on this order.")

            st.markdown(f"### Total: Rs.{order['total']:.2f}")
            st.divider()

            col_a, col_b = st.columns(2)

            with col_a:
                if st.button(
                    "✅ Accept Order",
                    key=f"accept_{order['id']}",
                    use_container_width=True,
                    type="primary",
                ):
                    decide(accept_order, order)

            with col_b:
                if st.button(
                    "❌ Reject Order",
                    key=f"reject_{order['id']}",
                    use_container_width=True,
                ):
                    decide(reject_order, order)

else:
    st.success("✅ No pending orders right now.")


st.divider()


# ================================================================
# SECTION 2 — Order history
# ================================================================
st.subheader("📜 Order History")

col1, col2 = st.columns([2, 3])
with col1:
    status_filter = st.selectbox(
        "Filter by Status",
        ["All", "PENDING", "CONFIRMED", "REJECTED"],
        index=0,
    )
with col2:
    limit_choice = st.selectbox("Show orders", [10, 20, 50, 100], index=1)

all_orders = cached_recent(limit_choice)
if status_filter != "All":
    all_orders = [o for o in all_orders if o["status"] == status_filter]

if not all_orders:
    st.info(f"No orders found (filter: {status_filter}).")
else:
    for order in all_orders:
        status_icon = {
            "PENDING": "🟡",
            "CONFIRMED": "🟢",
            "REJECTED": "🔴",
        }.get(order["status"], "⚪")

        with st.expander(
            f"{status_icon} **{order['order_code']}** — {order['customer']} — "
            f"Rs.{order['total']:.2f}  ·  {order['status']}"
        ):
            st.markdown(f"**Placed:** {order['created_at'][:19]}")

            items = cached_items(order["id"])
            if items:
                for it in items:
                    st.markdown(
                        f"- {it['product_name']} — {it['quantity']} {it['unit']} "
                        f"× Rs.{it['unit_price']:.2f} = Rs.{it['line_total']:.2f}"
                    )
                st.markdown(f"**Total:** Rs.{order['total']:.2f}")
            else:
                st.caption("No items.")

            if order["status"] == "REJECTED":
                if st.button("Reopen for review", key=f"reopen_{order['id']}"):
                    decide(reopen_order, order)

footer()
