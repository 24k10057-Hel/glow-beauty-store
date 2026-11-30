CREATE DATABASE IF NOT EXISTS glow_beauty_store
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE glow_beauty_store;

CREATE TABLE IF NOT EXISTS products (
  product_id VARCHAR(10) PRIMARY KEY,
  product_name VARCHAR(150) NOT NULL,
  brand VARCHAR(80) NOT NULL,
  category VARCHAR(50) NOT NULL,
  unit_price DECIMAL(12,2) NOT NULL,
  CHECK (unit_price >= 0)
);

CREATE TABLE IF NOT EXISTS inventory (
  inventory_id INT AUTO_INCREMENT PRIMARY KEY,
  product_id VARCHAR(10) NOT NULL UNIQUE,
  stock_qty INT NOT NULL,
  minimum_stock INT NOT NULL,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_inventory_product FOREIGN KEY (product_id) REFERENCES products(product_id),
  CHECK (stock_qty >= 0),
  CHECK (minimum_stock >= 0)
);

CREATE TABLE IF NOT EXISTS sales (
  sale_id VARCHAR(15) PRIMARY KEY,
  sale_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS sale_details (
  detail_id INT AUTO_INCREMENT PRIMARY KEY,
  sale_id VARCHAR(15) NOT NULL,
  product_id VARCHAR(10) NOT NULL,
  quantity INT NOT NULL,
  unit_price DECIMAL(12,2) NOT NULL,
  subtotal DECIMAL(14,2) NOT NULL,
  CONSTRAINT fk_detail_sale FOREIGN KEY (sale_id) REFERENCES sales(sale_id),
  CONSTRAINT fk_detail_product FOREIGN KEY (product_id) REFERENCES products(product_id),
  CHECK (quantity > 0),
  CHECK (unit_price >= 0),
  CHECK (subtotal >= 0)
);

CREATE TABLE IF NOT EXISTS reviews (
  review_id VARCHAR(15) PRIMARY KEY,
  product_id VARCHAR(10) NOT NULL,
  review_date DATE NOT NULL,
  review_text TEXT NOT NULL,
  CONSTRAINT fk_review_product FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE TABLE IF NOT EXISTS etl_quality_log (
  log_id INT AUTO_INCREMENT PRIMARY KEY,
  run_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  source_name VARCHAR(100),
  total_rows INT,
  accepted_rows INT,
  rejected_rows INT,
  completeness_issues INT,
  validity_issues INT,
  duplicate_issues INT
);
