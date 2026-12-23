import base64
from datetime import date
from html import escape
from pathlib import Path

import streamlit as st

from db import dashboard_stats, init_db, list_products, low_stock_products, recent_orders
from styles import CHAT, INVENTORY, ORDERS, footer, inject_theme, sidebar_brand, status_to_badge

st.set_page_config(page_title="ShopAI | Overview", page_icon="🛒", layout="wide")
inject_theme()
sidebar_brand()
init_db()

stats = dashboard_stats()
products = list_products()
alerts = sorted(low_stock_products(), key=lambda p: p["current_stock"])
recent = recent_orders(5)
art = base64.b64encode(Path(__file__).with_name("store.svg").read_bytes()).decode()
st.markdown(f"""
<div class="shop-banner">
<div class="eyebrow">Store overview &nbsp; / &nbsp; {date.today():%d %b %Y}</div>
<div class="page-title">Your shop at a glance</div>
<div class="subtitle">Take an order in English, Urdu or Roman Urdu, or pick items directly from your catalog.</div>
<img alt="" src="data:image/svg+xml;base64,{art}">
</div>""", unsafe_allow_html=True)

for col, label, path, icon in zip(st.columns(3), ["New order", "Review orders", "Manage stock"],
                                   [CHAT, ORDERS, INVENTORY], ["add", "receipt_long", "inventory_2"]):
    if col.button(label, icon=f":material/{icon}:", use_container_width=True,
                  type="primary" if path == CHAT else "secondary"):
        st.switch_page(path)

for col, (name, value) in zip(st.columns(4), [
    ("Confirmed sales", f"Rs. {stats['total_sales']:,.2f}"),
    ("Pending orders", stats["pending_count"]),
    ("Products", len(products)),
    ("Low or out of stock", len(alerts)),
]):
    col.metric(name, value)


def panel(title, rows, empty):
    body = "".join(rows) or f'<div class="empty">{empty}</div>'
    st.markdown(f'<section class="panel"><div class="panel-title">{title}</div>{body}</section>',
                unsafe_allow_html=True)


left, right = st.columns([1.3, 1])
with left:
    panel("Latest orders", [
        f'<div class="shop-row"><span><b>{escape(o["customer"] or "Guest")}</b>'
        f'<small>{escape(o["order_code"])} · {o["created_at"][:10]}</small></span>'
        f'<span>Rs. {o["total"]:,.2f}<br>{status_to_badge(o["status"])}</span></div>'
        for o in recent
    ], "<b>No orders yet</b>Choose New order to start a basket.")
with right:
    panel("Restock watch", [
        f'<div class="shop-row"><span><b>{escape(i["name"])}</b><small>Minimum {i["min_stock"]:g}</small></span>'
        f'<span class="tag pending">{i["current_stock"]:g} {escape(i["unit"])} left</span></div>'
        for i in alerts[:5]
    ], "<b>Stock looks healthy</b>All products are above their minimum.")
    if len(alerts) > 5:
        st.caption(f"Showing 5 of {len(alerts)} items. Open Inventory for the full list.")
footer()
