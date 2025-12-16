from datetime import datetime
from db import get_conn


# ---------- Alerts ----------

def insert_alert(source, entity_id, severity, message):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO alerts(timestamp, source, entity_id, severity, message) "
        "VALUES (?, ?, ?, ?, ?)",
        (datetime.utcnow().isoformat(), source, entity_id, severity, message),
    )
    conn.commit()
    conn.close()


# ---------- Digital twins ----------

class WaterTwin:
    def __init__(self, tank_id: str):
        self.tank_id = tank_id

    def compute_quality_index(self, ph, turbidity, tds, do, temp):
        # Simple demo index
        score = 0
        if 6.5 <= ph <= 8.5:
            score += 25
        if turbidity <= 5:
            score += 25
        if tds <= 500:
            score += 25
        if 6 <= do <= 8:
            score += 25
        return score

    def classify_status(self, q_index):
        if q_index >= 75:
            return "OK"
        elif q_index >= 50:
            return "WARNING"
        else:
            return "CRITICAL"

    def save_reading(self, ph, turbidity, temp, tds, do):
        q_index = self.compute_quality_index(ph, turbidity, tds, do, temp)
        status = self.classify_status(q_index)

        conn = get_conn()
        cur = conn.cursor()
        cur.execute("""
        INSERT INTO water_readings(
            timestamp, tank_id, ph, turbidity_ntu,
            temperature_c, tds_ppm, do_mg_l,
            quality_index, status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.utcnow().isoformat(),
            self.tank_id,
            ph,
            turbidity,
            temp,
            tds,
            do,
            q_index,
            status
        ))
        conn.commit()
        conn.close()

        if status != "OK":
            insert_alert(
                "water",
                self.tank_id,
                status,
                f"Water quality {status} (index={q_index})"
            )


class PowerTwin:
    def __init__(self, site_id: str, device_name: str):
        self.site_id = site_id
        self.device_name = device_name
        self.energy_kwh_today = 0.0

    def save_reading(self, voltage, current, power_kw, delta_hours):
        self.energy_kwh_today += power_kw * delta_hours

        status = "OK"
        if power_kw > 5:
            status = "WARNING"
        if power_kw > 8:
            status = "CRITICAL"

        conn = get_conn()
        cur = conn.cursor()
        cur.execute("""
        INSERT INTO power_readings(
            timestamp, site_id, device_name,
            voltage_v, current_a, power_kw,
            energy_kwh_today, status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.utcnow().isoformat(),
            self.site_id,
            self.device_name,
            voltage,
            current,
            power_kw,
            self.energy_kwh_today,
            status
        ))
        conn.commit()
        conn.close()

        if status != "OK":
            insert_alert(
                "power",
                f"{self.site_id}:{self.device_name}",
                status,
                f"High power usage {power_kw:.2f} kW at {self.device_name}"
            )


# ---------- Device control helpers ----------

def get_devices():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, site_id, name, is_on FROM devices")
    rows = cur.fetchall()
    conn.close()
    return rows


def set_device_state(device_id: int, is_on: bool):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "UPDATE devices SET is_on = ? WHERE id = ?",
        (1 if is_on else 0, device_id),
    )
    conn.commit()
    conn.close()


def ensure_default_devices():
    """Seed some example devices if table is empty."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM devices")
    (count,) = cur.fetchone()
    if count == 0:
        demo_devices = [
            ("site-1", "HVAC"),
            ("site-1", "Pump-1"),
            ("site-1", "Lab-Block-A"),
        ]
        cur.executemany(
            "INSERT INTO devices(site_id, name, is_on) VALUES (?, ?, 1)",
            demo_devices,
        )
        conn.commit()
    conn.close()
