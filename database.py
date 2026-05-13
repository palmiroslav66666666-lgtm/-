import sqlite3
import json
from datetime import datetime
from typing import List, Dict

DB_PATH = "dns_bot.db"


class Database:
    def get_connection(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    # ── Инициализация БД ─────────────────────────────────────────────────────
    def init_db(self):
        with self.get_connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id          INTEGER PRIMARY KEY,
                    tg_user_id  INTEGER UNIQUE NOT NULL,
                    name        TEXT,
                    username    TEXT,
                    created_at  TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    tg_user_id  INTEGER NOT NULL,
                    role        TEXT NOT NULL,
                    content     TEXT NOT NULL,
                    created_at  TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS products (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    name        TEXT NOT NULL,
                    category    TEXT NOT NULL,
                    price       INTEGER NOT NULL,
                    in_stock    INTEGER DEFAULT 1,
                    specs       TEXT,
                    description TEXT
                );

                CREATE INDEX IF NOT EXISTS idx_messages_user
                    ON messages(tg_user_id, created_at);
            """)
        print("✅ База данных инициализирована")

    # ── Пользователи ─────────────────────────────────────────────────────────
    def ensure_user(self, tg_user_id: int, name: str, username: str):
        with self.get_connection() as conn:
            conn.execute("""
                INSERT OR IGNORE INTO users (tg_user_id, name, username)
                VALUES (?, ?, ?)
            """, (tg_user_id, name, username))

    # ── История диалога ───────────────────────────────────────────────────────
    def save_message(self, tg_user_id: int, role: str, content: str):
        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO messages (tg_user_id, role, content)
                VALUES (?, ?, ?)
            """, (tg_user_id, role, content))

    def get_history(self, tg_user_id: int, limit: int = 20) -> List[Dict]:
        with self.get_connection() as conn:
            rows = conn.execute("""
                SELECT role, content FROM messages
                WHERE tg_user_id = ?
                ORDER BY created_at DESC
                LIMIT ?
            """, (tg_user_id, limit)).fetchall()

        # Возвращаем в хронологическом порядке
        return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]

    def clear_history(self, tg_user_id: int):
        with self.get_connection() as conn:
            conn.execute("DELETE FROM messages WHERE tg_user_id = ?", (tg_user_id,))

    # ── Товары ───────────────────────────────────────────────────────────────
    def get_all_products(self) -> List[Dict]:
        with self.get_connection() as conn:
            rows = conn.execute("SELECT * FROM products").fetchall()
        return [dict(r) for r in rows]

    def seed_products(self):
        """Заполняем тестовыми товарами DNS если БД пустая"""
        with self.get_connection() as conn:
            count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            if count > 0:
                return  # уже заполнено

        products = [
            # ── Смартфоны ────────────────────────────────────────────────────
            {
                "name": "Samsung Galaxy S24",
                "category": "Смартфоны",
                "price": 79990,
                "in_stock": True,
                "specs": "6.2\" AMOLED, Exynos 2400, 8/256GB, 50+12+10 Мп, 4000 мАч, Android 14",
                "description": "Флагманский смартфон Samsung с топовой камерой и мощным процессором. Отличный выбор для фото и видео."
            },
            {
                "name": "iPhone 15",
                "category": "Смартфоны",
                "price": 89990,
                "in_stock": True,
                "specs": "6.1\" Super Retina XDR, A16 Bionic, 128GB, 48+12 Мп, 3349 мАч, iOS 17",
                "description": "Актуальный iPhone с динамическим островом и USB-C. Лучшая экосистема для пользователей Apple."
            },
            {
                "name": "Xiaomi Redmi Note 13",
                "category": "Смартфоны",
                "price": 19990,
                "in_stock": True,
                "specs": "6.67\" AMOLED 120Hz, Snapdragon 685, 6/128GB, 108+8+2 Мп, 5000 мАч, MIUI 14",
                "description": "Лучший смартфон до 20 000 ₽. Яркий экран, хорошая камера и большой аккумулятор."
            },
            {
                "name": "Samsung Galaxy A55",
                "category": "Смартфоны",
                "price": 34990,
                "in_stock": True,
                "specs": "6.6\" Super AMOLED 120Hz, Exynos 1480, 8/256GB, 50+12+5 Мп, 5000 мАч",
                "description": "Надёжный средний класс от Samsung. Металлический корпус, отличный экран и долгая поддержка обновлений."
            },

            # ── Ноутбуки ─────────────────────────────────────────────────────
            {
                "name": "Ноутбук Lenovo IdeaPad 3",
                "category": "Ноутбуки",
                "price": 49990,
                "in_stock": True,
                "specs": "15.6\" FHD, Intel Core i5-1235U, 16GB RAM, 512GB SSD, Intel Iris Xe, Windows 11",
                "description": "Универсальный ноутбук для учёбы и работы. Быстрый процессор, достаточно памяти, хорошая автономность."
            },
            {
                "name": "Ноутбук ASUS TUF Gaming F15",
                "category": "Ноутбуки",
                "price": 89990,
                "in_stock": True,
                "specs": "15.6\" FHD 144Hz, Intel Core i7-12700H, 16GB RAM, 512GB SSD, NVIDIA RTX 4060 8GB",
                "description": "Мощный игровой ноутбук. Тянет все современные игры на высоких настройках, прочный корпус."
            },
            {
                "name": "MacBook Air M2",
                "category": "Ноутбуки",
                "price": 119990,
                "in_stock": False,
                "specs": "13.6\" Liquid Retina, Apple M2, 8GB RAM, 256GB SSD, macOS Sonoma",
                "description": "Лёгкий и тонкий ноутбук Apple. Невероятная автономность до 18 часов, тихая работа без вентилятора."
            },
            {
                "name": "Ноутбук HP Pavilion 15",
                "category": "Ноутбуки",
                "price": 44990,
                "in_stock": True,
                "specs": "15.6\" FHD IPS, AMD Ryzen 5 7530U, 8GB RAM, 256GB SSD, AMD Radeon, Windows 11",
                "description": "Доступный ноутбук для повседневных задач. Хорошее соотношение цена/качество."
            },

            # ── Наушники ─────────────────────────────────────────────────────
            {
                "name": "AirPods Pro 2",
                "category": "Наушники",
                "price": 24990,
                "in_stock": True,
                "specs": "TWS, активное шумоподавление, чип H2, до 6ч без кейса / 30ч с кейсом, MagSafe",
                "description": "Лучшие TWS-наушники для iPhone. Топовое шумоподавление и пространственный звук."
            },
            {
                "name": "Sony WH-1000XM5",
                "category": "Наушники",
                "price": 29990,
                "in_stock": True,
                "specs": "Накладные, ANC, Bluetooth 5.2, до 30 часов, USB-C, складная конструкция",
                "description": "Эталон шумоподавления в накладных наушниках. Идеальны для работы, перелётов и концентрации."
            },
            {
                "name": "Xiaomi Redmi Buds 5",
                "category": "Наушники",
                "price": 2990,
                "in_stock": True,
                "specs": "TWS, шумоподавление до 46дБ, до 10ч без кейса / 40ч с кейсом, IP54",
                "description": "Отличные бюджетные наушники. За свои деньги — лучший выбор на рынке."
            },

            # ── Планшеты ─────────────────────────────────────────────────────
            {
                "name": "iPad 10 (2022)",
                "category": "Планшеты",
                "price": 44990,
                "in_stock": True,
                "specs": "10.9\" Liquid Retina, Apple A14 Bionic, 64GB, WiFi, iPadOS 17, USB-C",
                "description": "Лучший планшет для учёбы и развлечений. Отличный экран, быстрая работа, долгая поддержка."
            },
            {
                "name": "Samsung Galaxy Tab S9 FE",
                "category": "Планшеты",
                "price": 39990,
                "in_stock": True,
                "specs": "10.9\" TFT 90Hz, Exynos 1380, 6/128GB, IP68, S Pen в комплекте, Android 13",
                "description": "Планшет с стилусом в комплекте за разумные деньги. Хорош для рисования и заметок."
            },

            # ── Телевизоры ───────────────────────────────────────────────────
            {
                "name": "Телевизор Samsung 55\" QLED",
                "category": "Телевизоры",
                "price": 69990,
                "in_stock": True,
                "specs": "55\", QLED 4K, 120Hz, HDR10+, Smart TV (Tizen), HDMI 2.1, Wi-Fi",
                "description": "Яркий и контрастный QLED-экран. Отличный выбор для домашнего кинотеатра и игр на PS5/Xbox."
            },
            {
                "name": "Телевизор LG 43\" IPS 4K",
                "category": "Телевизоры",
                "price": 29990,
                "in_stock": True,
                "specs": "43\", IPS 4K, 60Hz, HDR10, Smart TV (webOS), Bluetooth, Wi-Fi",
                "description": "Бюджетный 4K телевизор с хорошей цветопередачей IPS-матрицы. Отличный вариант для спальни или кухни."
            },
        ]

        with self.get_connection() as conn:
            for p in products:
                conn.execute("""
                    INSERT INTO products (name, category, price, in_stock, specs, description)
                    VALUES (:name, :category, :price, :in_stock, :specs, :description)
                """, p)

        print(f"✅ Загружено {len(products)} товаров DNS в БД")
