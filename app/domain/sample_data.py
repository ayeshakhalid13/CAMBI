"""
CAMBI Domain Database — sample business data for investigations.
"""

import sqlite3
from pathlib import Path
from app.config import get_config


SAMPLE_DATA_SQL = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT,
    price REAL,
    cost REAL
);

CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY,
    product_id INTEGER REFERENCES products(id),
    date TEXT,
    quantity INTEGER,
    revenue REAL,
    region TEXT
);

CREATE TABLE IF NOT EXISTS inventory (
    id INTEGER PRIMARY KEY,
    product_id INTEGER REFERENCES products(id),
    date TEXT,
    stock_level INTEGER,
    stockout_days INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    name TEXT,
    segment TEXT,
    join_date TEXT,
    churn_date TEXT,
    lifetime_value REAL
);

CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY,
    department TEXT,
    category TEXT,
    amount REAL,
    date TEXT
);

CREATE TABLE IF NOT EXISTS monthly_targets (
    id INTEGER PRIMARY KEY,
    metric TEXT,
    target_value REAL,
    actual_value REAL,
    period TEXT
);
"""

SAMPLE_DATA = """
INSERT OR IGNORE INTO products VALUES
(1, 'Product A', 'Electronics', 299.99, 180.00),
(2, 'Product B', 'Electronics', 499.99, 320.00),
(3, 'Product C', 'Clothing', 59.99, 25.00),
(4, 'Product D', 'Clothing', 89.99, 40.00),
(5, 'Product E', 'Food', 12.99, 6.00);

INSERT OR IGNORE INTO sales VALUES
(1, 1, '2025-07-01', 150, 44998.50, 'North'),
(2, 1, '2025-07-15', 120, 35998.80, 'South'),
(3, 1, '2025-08-01', 80, 23999.20, 'North'),
(4, 1, '2025-08-15', 45, 13499.55, 'South'),
(5, 2, '2025-07-01', 90, 44999.10, 'North'),
(6, 2, '2025-07-15', 85, 42499.15, 'South'),
(7, 2, '2025-08-01', 88, 43999.12, 'North'),
(8, 2, '2025-08-15', 82, 40999.18, 'South'),
(9, 3, '2025-07-01', 300, 17997.00, 'North'),
(10, 3, '2025-07-15', 280, 16797.20, 'South'),
(11, 3, '2025-08-01', 310, 18596.90, 'North'),
(12, 3, '2025-08-15', 295, 17697.05, 'South'),
(13, 4, '2025-07-01', 200, 17998.00, 'North'),
(14, 4, '2025-07-15', 180, 16198.20, 'South'),
(15, 4, '2025-08-01', 190, 17098.10, 'North'),
(16, 4, '2025-08-15', 175, 15748.25, 'South'),
(17, 5, '2025-07-01', 500, 6495.00, 'North'),
(18, 5, '2025-07-15', 480, 6235.20, 'South'),
(19, 5, '2025-08-01', 510, 6624.90, 'North'),
(20, 5, '2025-08-15', 490, 6365.10, 'South');

INSERT OR IGNORE INTO inventory VALUES
(1, 1, '2025-07-01', 200, 0),
(2, 1, '2025-07-15', 120, 0),
(3, 1, '2025-08-01', 30, 12),
(4, 1, '2025-08-15', 65, 0),
(5, 2, '2025-07-01', 150, 0),
(6, 2, '2025-07-15', 110, 0),
(7, 2, '2025-08-01', 100, 0),
(8, 2, '2025-08-15', 90, 0),
(9, 3, '2025-07-01', 400, 0),
(10, 3, '2025-07-15', 350, 0),
(11, 3, '2025-08-01', 380, 0),
(12, 3, '2025-08-15', 360, 0),
(13, 4, '2025-07-01', 500, 0),
(14, 4, '2025-07-15', 420, 0),
(15, 4, '2025-08-01', 450, 0),
(16, 4, '2025-08-15', 400, 0),
(17, 5, '2025-07-01', 1000, 0),
(18, 5, '2025-07-15', 900, 0),
(19, 5, '2025-08-01', 950, 0),
(20, 5, '2025-08-15', 880, 0);

INSERT OR IGNORE INTO customers VALUES
(1, 'Acme Corp', 'Enterprise', '2023-01-15', NULL, 2400.00),
(2, 'Beta Inc', 'Enterprise', '2023-03-20', NULL, 1800.00),
(3, 'Gamma LLC', 'SMB', '2024-01-10', NULL, 320.00),
(4, 'Delta Co', 'SMB', '2024-02-15', NULL, 280.00),
(5, 'Epsilon Ltd', 'SMB', '2024-03-01', '2025-06-15', 150.00),
(6, 'Zeta Corp', 'Enterprise', '2023-06-01', NULL, 2100.00),
(7, 'Eta Inc', 'SMB', '2024-04-20', NULL, 400.00),
(8, 'Theta LLC', 'SMB', '2024-05-10', '2025-07-20', 120.00);

INSERT OR IGNORE INTO expenses VALUES
(1, 'Marketing', 'Advertising', 45000, '2025-07'),
(2, 'Marketing', 'Advertising', 62000, '2025-08'),
(3, 'Operations', 'Rent', 25000, '2025-07'),
(4, 'Operations', 'Rent', 25000, '2025-08'),
(5, 'Operations', 'Utilities', 8000, '2025-07'),
(6, 'Operations', 'Utilities', 8500, '2025-08'),
(7, 'HR', 'Salaries', 180000, '2025-07'),
(8, 'HR', 'Salaries', 195000, '2025-08'),
(9, 'IT', 'Software', 12000, '2025-07'),
(10, 'IT', 'Software', 15000, '2025-08'),
(11, 'Logistics', 'Shipping', 18000, '2025-07'),
(12, 'Logistics', 'Shipping', 21000, '2025-08');

INSERT OR IGNORE INTO monthly_targets VALUES
(1, 'Revenue', 500000, 482000, '2025-08'),
(2, 'Profit Margin', 42.0, 37.0, '2025-Q3'),
(3, 'Customer Retention', 95.0, 93.0, '2025-08'),
(4, 'Cost Ratio', 60.0, 65.0, '2025-08');
"""


def init_sample_db():
    """Create and populate the sample business database."""
    cfg = get_config()
    db_path = Path(cfg.project_root) / "sample_business.db"
    conn = sqlite3.connect(str(db_path))
    try:
        conn.executescript(SAMPLE_DATA_SQL)
        conn.executescript(SAMPLE_DATA)
        conn.commit()
    finally:
        conn.close()
    return db_path


def get_sample_db_path() -> Path:
    cfg = get_config()
    return Path(cfg.project_root) / "sample_business.db"
