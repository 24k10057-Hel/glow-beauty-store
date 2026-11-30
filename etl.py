import os, re, json
from pathlib import Path
import pandas as pd
import mysql.connector
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
load_dotenv(ROOT / ".env")

def db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "glow_beauty_store"),
    )

def read_reviews_txt(path):
    raw = path.read_text(encoding="utf-8")
    blocks = [b.strip() for b in raw.split("---") if "Review ID:" in b]
    rows = []
    for block in blocks:
        fields = {}
        for line in block.splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                fields[key.strip()] = value.strip()
        rows.append({
            "review_id": fields.get("Review ID"),
            "product_id": fields.get("Product ID"),
            "review_date": fields.get("Review Date"),
            "review_text": fields.get("Review Text"),
        })
    return pd.DataFrame(rows)

def main():
    print("=== GLOW BEAUTY STORE | ETL PIPELINE ===")
    products = pd.read_excel(DATA / "products_inventory.xlsx")
    sales = pd.read_csv(DATA / "sales.csv")
    reviews = read_reviews_txt(DATA / "customer_reviews.txt")

    # Standardisasi format dan tipe data
    products.columns = products.columns.str.strip().str.lower()
    sales.columns = sales.columns.str.strip().str.lower()
    for col in ["product_id", "product_name", "brand", "category"]:
        products[col] = products[col].astype("string").str.strip()
    products["unit_price"] = pd.to_numeric(products["unit_price"], errors="coerce")
    products["stock_qty"] = pd.to_numeric(products["stock_qty"], errors="coerce")
    products["minimum_stock"] = pd.to_numeric(products["minimum_stock"], errors="coerce")

    sales["sale_id"] = sales["sale_id"].astype("string").str.strip()
    sales["product_id"] = sales["product_id"].astype("string").str.strip()
    sales["sale_date"] = pd.to_datetime(sales["sale_date"], errors="coerce").dt.date
    sales["quantity"] = pd.to_numeric(sales["quantity"], errors="coerce")
    sales["unit_price"] = pd.to_numeric(sales["unit_price"], errors="coerce")

    reviews["review_id"] = reviews["review_id"].astype("string").str.strip()
    reviews["product_id"] = reviews["product_id"].astype("string").str.strip()
    reviews["review_date"] = pd.to_datetime(reviews["review_date"], errors="coerce").dt.date
    reviews["review_text"] = reviews["review_text"].astype("string").str.strip()

    product_ids = set(products["product_id"].dropna())
    # Data quality: completeness, validity/accuracy, consistency, uniqueness
    p_bad = products[["product_id","product_name","brand","category","unit_price","stock_qty","minimum_stock"]].isna().any(axis=1)
    p_bad |= products["unit_price"].lt(0) | products["stock_qty"].lt(0) | products["minimum_stock"].lt(0)
    p_bad |= products["product_id"].duplicated(keep="first")
    p_valid = products.loc[~p_bad].copy()

    s_bad = sales[["sale_id","sale_date","product_id","quantity","unit_price"]].isna().any(axis=1)
    s_bad |= sales["quantity"].le(0) | sales["unit_price"].lt(0)
    s_bad |= ~sales["product_id"].isin(product_ids)
    s_bad |= sales.duplicated(subset=["sale_id","product_id"], keep="first")
    s_valid = sales.loc[~s_bad].copy()
    s_valid["subtotal"] = s_valid["quantity"] * s_valid["unit_price"]

    r_bad = reviews[["review_id","product_id","review_date","review_text"]].isna().any(axis=1)
    r_bad |= reviews["review_text"].str.len().fillna(0).eq(0)
    r_bad |= ~reviews["product_id"].isin(product_ids)
    r_bad |= reviews["review_id"].duplicated(keep="first")
    r_valid = reviews.loc[~r_bad].copy()

    # Simpan baris bermasalah dan ringkasan kualitas agar dapat didokumentasikan
    rejects = []
    for name, df, mask in [("products", products, p_bad), ("sales", sales, s_bad), ("reviews", reviews, r_bad)]:
        if mask.any():
            temp = df.loc[mask].copy()
            temp.insert(0, "source", name)
            rejects.append(temp.astype(str))
    if rejects:
        pd.concat(rejects, ignore_index=True).to_csv(OUT/"rejected_rows.csv", index=False)
    else:
        (OUT/"rejected_rows.csv").write_text("source\n", encoding="utf-8")

    quality = {
        "products": {"total": int(len(products)), "accepted": int(len(p_valid)), "rejected": int(p_bad.sum())},
        "sales_details": {"total": int(len(sales)), "accepted": int(len(s_valid)), "rejected": int(s_bad.sum())},
        "reviews": {"total": int(len(reviews)), "accepted": int(len(r_valid)), "rejected": int(r_bad.sum())},
        "checks": ["completeness", "validity/accuracy", "consistency", "uniqueness"],
    }
    (OUT/"data_quality_report.json").write_text(json.dumps(quality, indent=2), encoding="utf-8")

    conn = db_connection()
    cur = conn.cursor()
    try:
        # Reload data secara deterministik untuk demo/replikasi.
        cur.execute("SET FOREIGN_KEY_CHECKS=0")
        for table in ["reviews","sale_details","sales","inventory","products","etl_quality_log"]:
            cur.execute(f"DELETE FROM {table}")
        cur.execute("SET FOREIGN_KEY_CHECKS=1")

        for row in p_valid.itertuples(index=False):
            cur.execute("""INSERT INTO products(product_id,product_name,brand,category,unit_price)
                           VALUES(%s,%s,%s,%s,%s)""",
                        (str(row.product_id),str(row.product_name),str(row.brand),str(row.category),float(row.unit_price)))
            cur.execute("""INSERT INTO inventory(product_id,stock_qty,minimum_stock)
                           VALUES(%s,%s,%s)""",
                        (str(row.product_id),int(row.stock_qty),int(row.minimum_stock)))

        sales_header = s_valid[["sale_id","sale_date"]].drop_duplicates()
        for row in sales_header.itertuples(index=False):
            cur.execute("INSERT INTO sales(sale_id,sale_date) VALUES(%s,%s)", (str(row.sale_id),row.sale_date))
        for row in s_valid.itertuples(index=False):
            cur.execute("""INSERT INTO sale_details(sale_id,product_id,quantity,unit_price,subtotal)
                           VALUES(%s,%s,%s,%s,%s)""",
                        (str(row.sale_id),str(row.product_id),int(row.quantity),float(row.unit_price),float(row.subtotal)))

        for row in r_valid.itertuples(index=False):
            cur.execute("""INSERT INTO reviews(review_id,product_id,review_date,review_text)
                           VALUES(%s,%s,%s,%s)""",
                        (str(row.review_id),str(row.product_id),row.review_date,str(row.review_text)))

        for source, values in [
            ("products_inventory.xlsx", (len(products),len(p_valid),int(p_bad.sum()))),
            ("sales.csv", (len(sales),len(s_valid),int(s_bad.sum()))),
            ("customer_reviews.txt", (len(reviews),len(r_valid),int(r_bad.sum()))),
        ]:
            cur.execute("""INSERT INTO etl_quality_log
                (source_name,total_rows,accepted_rows,rejected_rows,completeness_issues,validity_issues,duplicate_issues)
                VALUES(%s,%s,%s,%s,%s,%s,%s)""",
                (source,*values,0,0,0))
        conn.commit()
        print("ETL BERHASIL.")
        print(json.dumps(quality, indent=2))
        print("Data berhasil dimuat ke database glow_beauty_store.")
        print("File kualitas data: outputs/data_quality_report.json")
        print("File baris ditolak: outputs/rejected_rows.csv")
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    main()
