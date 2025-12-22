# streamlit_app.py
import streamlit as st
import requests
import os
from dotenv import load_dotenv
import json
from html import escape

load_dotenv()

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000")
PROD_API = f"{BASE_URL.rstrip('/')}/products/"

st.set_page_config(page_title="Neptun — Browse products", layout="wide")
st.title("Neptun — Browse & Manage Products (demo)")

# API key in sidebar
st.sidebar.header("API Key / Settings")
env_api_keys = os.getenv("API_KEYS", "")
default_key = ""
if env_api_keys:
    default_key = env_api_keys.split(",")[0].strip()
api_key_input = st.sidebar.text_input("API key (for POST/PUT/DELETE)", value=default_key, type="password")
API_KEY = api_key_input or default_key or None

# Add product (sidebar expander)
with st.sidebar.expander("➕ Add a new product", expanded=False):
    st.write("Create a new product and save to backend.")
    with st.form("add_product_form"):
        name = st.text_input("Product name")
        brand_field = st.text_input("Brand")
        price_field = st.text_input("Price (e.g. 129.99)")
        status_field = st.selectbox("Status", ["", "in stock", "out of stock", "preorder"])
        url_field = st.text_input("Product page URL (optional)")
        submit_add = st.form_submit_button("Add product")

    if submit_add:
        if not name:
            st.error("Name required")
        else:
            try:
                price_val = float(price_field) if price_field not in ("", None, "") else None
            except:
                st.error("Price must be numeric")
                price_val = None
            payload = {"name": name, "brand": brand_field or None, "status": status_field or None, "price": price_val, "product_url": url_field or None}
            if not API_KEY:
                st.error("API key required to add products")
            else:
                headers = {"api-key": API_KEY, "Content-Type": "application/json"}
                try:
                    r = requests.post(PROD_API, json=payload, headers=headers, timeout=8)
                    if r.status_code in (200,201):
                        st.success("Product added.")
                        st.experimental_rerun()
                    else:
                        try:
                            detail = r.json()
                        except:
                            detail = r.text
                        st.error(f"Failed: {r.status_code} {detail}")
                except Exception as e:
                    st.error("Network error: " + str(e))

# Filter form
with st.form("filters"):
    q = st.text_input("Search product name")
    brand = st.text_input("Brand (optional)")
    status = st.selectbox("Status", ["", "in stock", "out of stock", "preorder"])
    col1, col2 = st.columns(2)
    with col1:
        price_min = st.number_input("Min price", value=0.0, step=1.0)
    with col2:
        price_max = st.number_input("Max price", value=10000.0, step=1.0)
    submitted = st.form_submit_button("Search")

params = {}
if q:
    params["q"] = q
if brand:
    params["brand"] = brand
if status:
    params["status"] = status
if price_min:
    params["price_min"] = price_min
if price_max:
    params["price_max"] = price_max

def fetch_products(params=None):
    try:
        r = requests.get(PROD_API, params=params or {}, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error("Could not fetch products: " + str(e))
        return []

products = fetch_products(params)
st.write(f"Found {len(products)} products")

# helper for opening edit modal via session_state
if "edit_product" not in st.session_state:
    st.session_state.edit_product = None

cols = st.columns(3)
card_height = 140

for i, p in enumerate(products):
    c = cols[i % 3]
    with c:
        nm = escape(str(p.get("name") or ""))
        br = escape(str(p.get("brand") or "-"))
        stt = escape(str(p.get("status") or "-"))
        pr = p.get("price")
        prtxt = f"{pr}" if pr is not None else "-"
        html = f"""
        <div style="height:{card_height}px; padding:6px 8px;">
          <div style="font-weight:600; font-size:15px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{nm}</div>
          <div style="font-size:13px; margin-top:6px;">Brand: {br}</div>
          <div style="font-size:13px;">Price: {prtxt}</div>
          <div style="font-size:13px;">Status: {stt}</div>
        </div>
        """
        st.markdown(html, unsafe_allow_html=True)

        col_a, col_b, col_c = st.columns([1,1,1])
        with col_a:
            if st.button("View", key=f"view_{p.get('id')}"):
                st.session_state.selected = p
        with col_b:
            if st.button("✏️", key=f"edit_{p.get('id')}"):
                st.session_state.edit_product = p
                st.experimental_rerun()
        with col_c:
            if st.button("🗑️", key=f"del_{p.get('id')}"):
                # open confirm area in sidebar
                st.session_state.to_delete = p
                st.experimental_rerun()

# Edit modal/area
if st.session_state.get("edit_product"):
    product = st.session_state.edit_product
    pid = product.get("id")
    st.sidebar.header("Edit product")
    e_name = st.sidebar.text_input("Name", value=product.get("name") or "")
    e_brand = st.sidebar.text_input("Brand", value=product.get("brand") or "")
    e_price = st.sidebar.text_input("Price", value=str(product.get("price")) if product.get("price") is not None else "")
    e_status = st.sidebar.selectbox("Status", ["", "in stock", "out of stock", "preorder"], index=0 if not product.get("status") else (["", "in stock", "out of stock", "preorder"].index(product.get("status")) if product.get("status") in ["in stock","out of stock","preorder"] else 0))
    e_url = st.sidebar.text_input("Product URL", value=product.get("product_url") or "")
    if st.sidebar.button("Save changes"):
        try:
            price_val = float(e_price) if e_price not in ("", None) and e_price != "" else None
        except:
            st.sidebar.error("Price must be numeric.")
            price_val = None
        payload = {"name": e_name, "brand": e_brand or None, "status": e_status or None, "price": price_val, "product_url": e_url or None}
        if not API_KEY:
            st.sidebar.error("API key required to edit")
        else:
            headers = {"api-key": API_KEY, "Content-Type": "application/json"}
            try:
                r = requests.put(f"{PROD_API}{pid}", json=payload, headers=headers, timeout=8)
                if r.status_code in (200,201):
                    st.sidebar.success("Updated.")
                    st.session_state.edit_product = None
                    st.experimental_rerun()
                else:
                    try:
                        detail = r.json()
                    except:
                        detail = r.text
                    st.sidebar.error(f"Failed: {r.status_code} {detail}")
            except Exception as e:
                st.sidebar.error("Network error: " + str(e))

# Delete confirm
if st.session_state.get("to_delete"):
    product = st.session_state.to_delete
    st.sidebar.warning(f"Delete product: {product.get('name')}")
    if st.sidebar.button("Confirm delete"):
        if not API_KEY:
            st.sidebar.error("API key required to delete")
        else:
            headers = {"api-key": API_KEY}
            try:
                r = requests.delete(f"{PROD_API}{product.get('id')}", headers=headers, timeout=8)
                if r.status_code in (200, 204):
                    st.sidebar.success("Deleted.")
                    st.session_state.to_delete = None
                    st.experimental_rerun()
                else:
                    try:
                        detail = r.json()
                    except:
                        detail = r.text
                    st.sidebar.error(f"Failed: {r.status_code} {detail}")
            except Exception as e:
                st.sidebar.error("Network error: " + str(e))

# Selected product details
if st.session_state.get("selected"):
    item = st.session_state.selected
    st.sidebar.header("Selected")
    st.sidebar.write(item.get("name"))
    st.sidebar.write("Brand:", item.get("brand"))
    st.sidebar.write("Price:", item.get("price"))
    st.sidebar.write("Status:", item.get("status"))
    if item.get("product_url"):
        st.sidebar.markdown(f"[Product page]({item.get('product_url')})")

# Helpful footer
st.markdown("---")
st.write("Tip: use the scraper to import many products quickly; then use the UI to fine-tune or remove duplicates.")
