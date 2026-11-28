-- CatalogSnap AI — MySQL Schema (Team devx | Jaydeep Dey)
CREATE DATABASE IF NOT EXISTS catalogsnap_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE catalogsnap_db;

CREATE TABLE IF NOT EXISTS catalog_listings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    marketplace VARCHAR(32) NOT NULL,
    product_category VARCHAR(120) NOT NULL,
    seo_title VARCHAR(255) NOT NULL,
    bullet_points JSON NOT NULL,
    description TEXT NOT NULL,
    attributes JSON NOT NULL,
    translations JSON NOT NULL,
    compliance_score INT NOT NULL,
    compliance_flags JSON NOT NULL,
    image_meta JSON NOT NULL,
    ai_mode VARCHAR(32) DEFAULT 'gemini-live'
);
