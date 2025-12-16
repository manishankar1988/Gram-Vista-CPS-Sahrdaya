import random
import time
from models import WaterTwin, PowerTwin, ensure_default_devices
from db import init_db


def simulate():
    init_db()
    ensure_default_devices()

    # One water tank twin
    water = WaterTwin("tank-1")

    # Some power devices at site-1
    hvac = PowerTwin("site-1", "HVAC")
    pump = PowerTwin("site-1", "Pump-1")
    lab = PowerTwin("site-1", "Lab-Block-A")

    # Initial values
    ph = 7.2
    turbidity = 2.0
    temp = 26.0
    tds = 350.0
    do = 7.0

    voltage = 230.0
    current_hvac = 3.0
    current_pump = 2.0
    current_lab = 1.5

    while True:
        # ---- Water dynamics ----
        ph += random.uniform(-0.05, 0.05)
        turbidity = max(0, turbidity + random.uniform(-0.2, 0.4))
        temp += random.uniform(-0.1, 0.1)
        tds += random.uniform(-5, 5)
        do += random.uniform(-0.1, 0.1)

        water.save_reading(ph, turbidity, temp, tds, do)

        # ---- Power dynamics (per device) ----
        current_hvac = max(0.5, current_hvac + random.uniform(-0.2, 0.3))
        current_pump = max(0.5, current_pump + random.uniform(-0.1, 0.3))
        current_lab = max(0.3, current_lab + random.uniform(-0.1, 0.2))

        power_kw_hvac = voltage * current_hvac / 1000.0
        power_kw_pump = voltage * current_pump / 1000.0
        power_kw_lab = voltage * current_lab / 1000.0

        delta_hours = 1 / 60  # 1 minute

        hvac.save_reading(voltage, current_hvac, power_kw_hvac, delta_hours)
        pump.save_reading(voltage, current_pump, power_kw_pump, delta_hours)
        lab.save_reading(voltage, current_lab, power_kw_lab, delta_hours)

        time.sleep(5)  # slow down for demo


if __name__ == "__main__":
    simulate()
