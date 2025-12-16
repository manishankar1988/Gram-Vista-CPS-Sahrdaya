import sqlite3

DB_PATH = "cps_dt.db"


def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    # Water readings
    cur.execute("""
    CREATE TABLE IF NOT EXISTS water_readings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        tank_id TEXT,
        ph REAL,
        turbidity_ntu REAL,
        temperature_c REAL,
        tds_ppm REAL,
        do_mg_l REAL,
        quality_index REAL,
        status TEXT
    );
    """)

    # Power readings
    cur.execute("""
    CREATE TABLE IF NOT EXISTS power_readings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        site_id TEXT,
        device_name TEXT,
        voltage_v REAL,
        current_a REAL,
        power_kw REAL,
        energy_kwh_today REAL,
        status TEXT
    );
    """)

    # Alerts
    cur.execute("""
    CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        source TEXT,
        entity_id TEXT,
        severity TEXT,
        message TEXT
    );
    """)

    # Devices / areas that can be switched ON/OFF
    cur.execute("""
    CREATE TABLE IF NOT EXISTS devices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        site_id TEXT,
        name TEXT,
        is_on INTEGER DEFAULT 1  -- 1 = ON, 0 = OFF
    );
    """)

    conn.commit()
    conn.close()
