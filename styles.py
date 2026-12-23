"""Shared visual system and navigation for ShopAI."""
from html import escape

import streamlit as st

CHAT = "pages/1_💬_Customer_Chat.py"
DASHBOARD = "pages/2_📊_Dashboard.py"
INVENTORY = "pages/3_📦_Inventory.py"
ORDERS = "pages/4_🧾_Orders.py"
CUSTOMERS = "pages/5_👥_Customers.py"


def inject_theme():
    st.markdown("""
<style>
.stApp {background:#f6f7f2}
[data-testid="stHeader"] {background:transparent;height:2.5rem}
.block-container {max-width:1280px;padding:3.5rem 4% 2rem}
[data-testid="stSidebar"] {background:#fff;border-right:1px solid #dee5de}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {padding-top:1rem}
.brand {display:flex;align-items:center;gap:12px;font-size:26px;font-weight:800;letter-spacing:-1px;margin-bottom:16px}
.brand b {display:grid;place-items:center;width:40px;height:40px;border-radius:13px;
 background:#104c40;color:#d0f18a;font-size:23px}
[data-testid="stPageLink"] a {border-radius:11px;padding:.65rem .85rem}
[data-testid="stPageLink"] a:hover,[data-testid="stPageLink"] a[aria-current="page"] {background:#e4f2e9;color:#125541}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:.4rem}
[data-testid="stVerticalBlockBorderWrapper"]:has(>div>[data-testid="stVerticalBlock"]){border-color:#dfe6dc}
[data-testid="stMetric"],[data-testid="stExpander"],[data-testid="stChatMessage"] {
 background:white;border:1px solid #dfe6dc;border-radius:16px;padding:12px 18px}
[data-testid="stMetricValue"] {font-size:clamp(20px,2vw,32px);font-weight:650;letter-spacing:-.04em}
.stButton button,.stDownloadButton button {border-radius:10px;font-weight:600;min-height:44px}
h1,h2,h3 {letter-spacing:-.035em}
.eyebrow {color:#287059;font-size:11px;letter-spacing:1.6px;font-weight:750;text-transform:uppercase;margin:12px 0 6px}
.page-title {font-weight:750;line-height:1.15;font-size:clamp(28px,3vw,40px);letter-spacing:-.04em}
.subtitle {margin:8px 0 10px;color:#597169}
.shop-banner {background:#104c40;color:white;border-radius:23px;position:relative;overflow:hidden;padding:32px 35% 33px 34px}
.shop-banner .eyebrow {color:#c6ed91;margin:0}
.shop-banner .page-title {margin:12px 0}
.shop-banner .subtitle {color:#d8e9df;margin:0}
.shop-banner img {position:absolute;height:100%;width:35%;right:2%;top:0;object-fit:contain}
.panel {background:white;border:1px solid #dee5de;border-radius:17px;padding:20px 22px}
.panel-title {font-size:19px;font-weight:700;margin-bottom:12px;letter-spacing:-.45px}
.shop-row {display:flex;align-items:center;justify-content:space-between;gap:12px;border-top:1px solid #edf0ea;padding:13px 0;font-size:14px;overflow-wrap:anywhere}
.shop-row small {display:block;color:#63766e;margin-top:3px}
.shop-row span:last-child{text-align:right}
.tag {display:inline-block;font-size:12px;font-weight:600;padding:4px 9px;border-radius:8px;color:#16604b;background:#e4f4e8}
.pending {color:#86510c;background:#fff0ce}
.rejected {color:#9e3f36;background:#fce8e2}
.empty {color:#52685f;border:1px dashed #cbd9ce;border-radius:12px;text-align:center;padding:35px 15px}
.empty b {display:block;color:#1c3e33;margin-bottom:6px}
.shopai-footer {margin:26px 0;color:#60746a;font-size:12px}
@media(max-width:700px){
 .shop-banner {padding:24px}
 .shop-banner img {display:none}
 .block-container {padding:3.5rem 1rem 2rem}
 .panel {padding:14px}
}
</style>""", unsafe_allow_html=True)


def page_header(title, tag="", subtitle=""):
    st.markdown(f'<div class="eyebrow">{escape(tag)}</div><div class="page-title">{escape(title)}</div>'
                f'<div class="subtitle">{escape(subtitle)}</div>', unsafe_allow_html=True)


def sidebar_brand():
    with st.sidebar:
        st.markdown('<div class="brand"><b>S</b>ShopAI</div>', unsafe_allow_html=True)
        for group, links in [
            ("Workspace", [("app.py", "Overview", "space_dashboard"),
                           (CHAT, "New order", "add_shopping_cart"), (ORDERS, "Orders", "receipt_long")]),
            ("Manage", [(INVENTORY, "Inventory", "inventory_2"),
                        (CUSTOMERS, "Customers", "group"), (DASHBOARD, "Analytics", "bar_chart")]),
        ]:
            st.markdown(f'<div class="eyebrow">{group}</div>', unsafe_allow_html=True)
            for path, label, icon in links:
                st.page_link(path, label=label, icon=f":material/{icon}:", use_container_width=True)


def status_to_badge(status):
    kind = status.lower() if status in ("PENDING", "REJECTED") else "confirmed"
    return f'<span class="tag {kind}">{escape(status.title())}</span>'


def footer():
    st.markdown('<div class="shopai-footer">ShopAI · Demo workspace · Prices in PKR · No payments processed</div>',
                unsafe_allow_html=True)
