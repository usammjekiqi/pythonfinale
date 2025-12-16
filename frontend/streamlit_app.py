import streamlit as st
import requests
import os

BASE = "http://127.0.0.1:8000/products/"
API_KEY = os.getenv("API_KEYS", "")

st.set_page_config("Neptun Store", layout="wide")

# ===== HEADER =====
st.markdown("""
<h1 style='color:#005baa;'>Neptun Store</h1>
<hr>
""", unsafe_allow_html=True)

# ===== FETCH =====
def fetch():
    return requests.get(BASE).json()

products = fetch()

# ===== SIDEBAR =====
st.sidebar.header("🛠 Admin")

with st.sidebar.expander("➕ Add Product"):
    name = st.text_input("Name")
    brand = st.text_input("Brand")
    price = st.number_input("Price", min_value=0.0)
    status = st.selectbox("Status", ["in stock", "out of stock", "preorder"])
    if st.button("Create"):
        requests.post(
            BASE,
            json={"name":name,"brand":brand,"price":price,"status":status},
            headers={"api-key":API_KEY}
        )
        st.experimental_rerun()

# ===== PRODUCTS GRID =====
cols = st.columns(4)

for i, p in enumerate(products):
    with cols[i % 4]:
        st.markdown(f"""
        <div style='border:1px solid #ddd;padding:12px;border-radius:8px'>
        <b>{p['name']}</b><br>
        Brand: {p['brand'] or '-'}<br>
        Price: €{p['price']}<br>
        Status: {p['status']}
        </div>
        """, unsafe_allow_html=True)

        c1, c2 = st.columns(2)
        with c1:
            if st.button("✏️", key=f"e{p['id']}"):
                st.session_state.edit = p
        with c2:
            if st.button("🗑", key=f"d{p['id']}"):
                requests.delete(f"{BASE}{p['id']}", headers={"api-key":API_KEY})
                st.experimental_rerun()

# ===== EDIT MODAL =====
if "edit" in st.session_state:
    p = st.session_state.edit
    st.subheader("Edit Product")
    name = st.text_input("Name", p["name"])
    brand = st.text_input("Brand", p["brand"])
    price = st.number_input("Price", value=p["price"])
    status = st.selectbox("Status", ["in stock","out of stock","preorder"])
    if st.button("Save"):
        requests.put(
            f"{BASE}{p['id']}",
            json={"name":name,"brand":brand,"price":price,"status":status},
            headers={"api-key":API_KEY}
        )
        del st.session_state.edit
        st.experimental_rerun()
