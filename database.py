"""
CatalogSnap AI — Database Layer (MySQL with Seamless SQLite Fallback)
Connects to MySQL when MYSQL_HOST is configured in .env; otherwise automatically
initializes a zero-config SQLite database so the app runs anywhere out-of-the-box.
"""
import json
import os
import sqlite3
from datetime import datetime
from typing import Dict, Any, List, Optional

try:
    import mysql.connector
    MYSQL_DRIVER_AVAILABLE = True
except Exception:
    MYSQL_DRIVER_AVAILABLE = False

_here = os.path.dirname(os.path.abspath(__file__))
SQLITE_PATH = os.path.join(_here if os.access(_here, os.W_OK) else "/tmp", "catalogsnap_local.db")


class CatalogDatabase:
    def __init__(self) -> None:
        self.use_mysql = bool(os.getenv("MYSQL_HOST")) and MYSQL_DRIVER_AVAILABLE
        self.engine_name = "MySQL" if self.use_mysql else "SQLite (Local)"
        self._init_db()

    def _get_mysql_conn(self):
        return mysql.connector.connect(
            host=os.getenv("MYSQL_HOST", "localhost"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user=os.getenv("MYSQL_USER", "root"),
            password=os.getenv("MYSQL_PASSWORD", ""),
            database=os.getenv("MYSQL_DATABASE", "catalogsnap_db"),
        )

    def _init_db(self) -> None:
        if self.use_mysql:
            try:
                conn = self._get_mysql_conn()
                cur = conn.cursor()
                cur.execute(
                    """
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
                        ai_mode VARCHAR(64) DEFAULT 'gemini-live'
                    )
                    """
                )
                conn.commit()
                cur.close()
                conn.close()
                return
            except Exception:
                # Gracefully fall back to SQLite if MySQL server isn't reachable
                self.use_mysql = False
                self.engine_name = "SQLite (MySQL Fallback)"

        conn = sqlite3.connect(SQLITE_PATH)
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS catalog_listings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                marketplace TEXT NOT NULL,
                product_category TEXT NOT NULL,
                seo_title TEXT NOT NULL,
                bullet_points TEXT NOT NULL,
                description TEXT NOT NULL,
                attributes TEXT NOT NULL,
                translations TEXT NOT NULL,
                compliance_score INTEGER NOT NULL,
                compliance_flags TEXT NOT NULL,
                image_meta TEXT NOT NULL,
                ai_mode TEXT NOT NULL
            )
            """
        )
        conn.commit()
        conn.close()

    def save_listing(
        self,
        marketplace: str,
        listing: Dict[str, Any],
        compliance: Dict[str, Any],
        image_meta: Dict[str, Any],
    ) -> int:
        category = (listing.get("attributes") or {}).get("category", "General")
        seo_title = listing.get("seo_title", "Untitled Product")
        bullets_json = json.dumps(listing.get("bullet_points", []), ensure_ascii=False)
        description = listing.get("description", "")
        attrs_json = json.dumps(listing.get("attributes", {}), ensure_ascii=False)
        trans_json = json.dumps(listing.get("translations", {}), ensure_ascii=False)
        score = int(compliance.get("score", 0))
        flags_json = json.dumps(compliance.get("checks", []), ensure_ascii=False)
        meta_json = json.dumps(image_meta, ensure_ascii=False)
        ai_mode = listing.get("ai_mode", "gemini-live")

        if self.use_mysql:
            conn = self._get_mysql_conn()
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO catalog_listings (
                    marketplace, product_category, seo_title, bullet_points,
                    description, attributes, translations, compliance_score,
                    compliance_flags, image_meta, ai_mode
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    marketplace, category, seo_title, bullets_json, description,
                    attrs_json, trans_json, score, flags_json, meta_json, ai_mode
                ),
            )
            conn.commit()
            row_id = cur.lastrowid
            cur.close()
            conn.close()
            return int(row_id)

        conn = sqlite3.connect(SQLITE_PATH)
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO catalog_listings (
                created_at, marketplace, product_category, seo_title, bullet_points,
                description, attributes, translations, compliance_score,
                compliance_flags, image_meta, ai_mode
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                marketplace, category, seo_title, bullets_json, description,
                attrs_json, trans_json, score, flags_json, meta_json, ai_mode
            ),
        )
        conn.commit()
        row_id = cur.lastrowid
        conn.close()
        return int(row_id)

    def list_recent(self, limit: int = 12) -> List[Dict[str, Any]]:
        if self.use_mysql:
            conn = self._get_mysql_conn()
            cur = conn.cursor(dictionary=True)
            cur.execute(
                "SELECT id, created_at, marketplace, product_category, seo_title, compliance_score, ai_mode "
                "FROM catalog_listings ORDER BY id DESC LIMIT %s",
                (limit,),
            )
            rows = cur.fetchall()
            cur.close()
            conn.close()
            for r in rows:
                r["created_at"] = str(r["created_at"])
            return rows

        conn = sqlite3.connect(SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(
            "SELECT id, created_at, marketplace, product_category, seo_title, compliance_score, ai_mode "
            "FROM catalog_listings ORDER BY id DESC LIMIT ?",
            (limit,),
        )
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    def get_listing(self, listing_id: int) -> Optional[Dict[str, Any]]:
        if self.use_mysql:
            conn = self._get_mysql_conn()
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT * FROM catalog_listings WHERE id = %s", (listing_id,))
            row = cur.fetchone()
            cur.close()
            conn.close()
        else:
            conn = sqlite3.connect(SQLITE_PATH)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute("SELECT * FROM catalog_listings WHERE id = ?", (listing_id,))
            r = cur.fetchone()
            row = dict(r) if r else None
            conn.close()

        if not row:
            return None

        for field in ("bullet_points", "attributes", "translations", "compliance_flags", "image_meta"):
            if isinstance(row.get(field), str):
                row[field] = json.loads(row[field])
        row["created_at"] = str(row["created_at"])
        return row
