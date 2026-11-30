import os
import pandas as pd
import streamlit as st
import plotly.express as px
import mysql.connector
from dotenv import load_dotenv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT/".env")
st.set_page_config(page_title="Glow Beauty Store | EDS", page_icon="💄", layout="wide")

@st.cache_data(ttl=10)
def load_data():
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST","127.0.0.1"),
        port=int(os.getenv("DB_PORT","3306")),
        user=os.getenv("DB_USER","root"),
        password=os.getenv("DB_PASSWORD",""),
        database=os.getenv("DB_NAME","glow_beauty_store"),
    )
    products = pd.read_sql("""SELECT p.*, i.stock_qty, i.minimum_stock
        FROM products p JOIN inventory i ON p.product_id=i.product_id""", conn)
    sales = pd.read_sql("""SELECT s.sale_id,s.sale_date,d.product_id,p.product_name,p.category,
        d.quantity,d.unit_price,d.subtotal FROM sales s
        JOIN sale_details d ON s.sale_id=d.sale_id
        JOIN products p ON d.product_id=p.product_id""", conn)
    reviews = pd.read_sql("""SELECT r.review_id,r.review_date,r.review_text,p.product_name
        FROM reviews r JOIN products p ON r.product_id=p.product_id""", conn)
    conn.close()
    sales["sale_date"] = pd.to_datetime(sales["sale_date"])
    return products, sales, reviews

st.title("💄 Glow Beauty Store")
st.caption("Enterprise Data System — Integrasi penjualan, produk/stok, dan ulasan pelanggan")
st.info("Dataset pada prototipe ini adalah data simulasi untuk kebutuhan akademik, bukan transaksi toko sungguhan.")

try:
    products, sales, reviews = load_data()
except Exception as e:
    st.error("Belum dapat terhubung ke MySQL. Pastikan MySQL aktif, file .env benar, database sudah dibuat, dan ETL sudah dijalankan.")
    st.code(str(e))
    st.stop()

if sales.empty:
    st.warning("Belum ada data penjualan. Jalankan etl.py terlebih dahulu.")
    st.stop()

min_date = sales["sale_date"].min().date()
max_date = sales["sale_date"].max().date()
c1,c2 = st.columns(2)
with c1: start_date = st.date_input("Tanggal awal", min_date, min_value=min_date, max_value=max_date)
with c2: end_date = st.date_input("Tanggal akhir", max_date, min_value=min_date, max_value=max_date)
filtered = sales[(sales["sale_date"].dt.date>=start_date)&(sales["sale_date"].dt.date<=end_date)]
revenue = filtered["subtotal"].sum()
transactions = filtered["sale_id"].nunique()
units = filtered["quantity"].sum()
low_stock = products[products["stock_qty"]<=products["minimum_stock"]]

k1,k2,k3,k4 = st.columns(4)
k1.metric("Total Pendapatan", f"Rp {revenue:,.0f}".replace(",","."))
k2.metric("Jumlah Transaksi", f"{transactions:,}".replace(",","."))
k3.metric("Unit Terjual", f"{units:,}".replace(",","."))
k4.metric("Produk Stok Rendah", len(low_stock))

left,right = st.columns(2)
with left:
    st.subheader("Penjualan per Kategori")
    cat = filtered.groupby("category",as_index=False)["subtotal"].sum().sort_values("subtotal",ascending=False)
    if not cat.empty:
        st.plotly_chart(px.bar(cat,x="category",y="subtotal",labels={"category":"Kategori","subtotal":"Pendapatan (Rp)"}),use_container_width=True)
with right:
    st.subheader("Tren Pendapatan Harian")
    daily = filtered.groupby("sale_date",as_index=False)["subtotal"].sum()
    st.plotly_chart(px.line(daily,x="sale_date",y="subtotal",markers=True,labels={"sale_date":"Tanggal","subtotal":"Pendapatan (Rp)"}),use_container_width=True)

st.subheader("Produk Terlaris")
best = filtered.groupby("product_name",as_index=False)["quantity"].sum().sort_values("quantity",ascending=False).head(10)
st.dataframe(best, use_container_width=True, hide_index=True)

col1,col2 = st.columns(2)
with col1:
    st.subheader("Pemantauan Stok")
    stock_view = products[["product_name","category","stock_qty","minimum_stock"]].copy()
    stock_view["status"] = stock_view.apply(lambda x:"Perlu restock" if x.stock_qty<=x.minimum_stock else "Aman",axis=1)
    st.dataframe(stock_view.sort_values("stock_qty"),use_container_width=True,hide_index=True)
with col2:
    st.subheader("Ulasan Pelanggan")
    st.metric("Jumlah Ulasan",len(reviews))
    st.dataframe(reviews[["review_date","product_name","review_text"]].sort_values("review_date",ascending=False),use_container_width=True,hide_index=True)

with st.expander("Data Quality & Data Governance"):
    report_path = ROOT/"outputs"/"data_quality_report.json"
    if report_path.exists():
        import json
        st.write("Ringkasan pemeriksaan kualitas data (hasil proses ETL):")
        st.json(json.loads(report_path.read_text(encoding="utf-8")))
    st.markdown("""
    **Data Owner:** Pemilik toko simulasi — menentukan tujuan penggunaan data dan kebutuhan laporan.  
    **Data Steward:** Petugas pengelola data — memeriksa kelengkapan dan konsistensi data.  
    **Administrator:** Pengelola teknis — menjalankan ETL, mengelola database, dan backup.  
    **Hak akses:** Pemilik melihat laporan; administrator mengelola database.  
    **Retensi:** Dataset simulasi disimpan selama pengerjaan dan evaluasi akademik, lalu dievaluasi kembali.  
    **Metadata:** Nama file/tabel, kolom, tipe data, deskripsi, sumber, dan waktu pembaruan.
    """)
st.caption("Dashboard membaca data dari MySQL. Muat ulang halaman untuk mengambil data terbaru setelah ETL dijalankan.")
