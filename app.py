import sqlite3
import pandas as pd
import streamlit as st

from db import DB_PATH, init_db
from models import (
    WaterTwin,
    PowerTwin,
    get_devices,
    set_device_state,
    ensure_default_devices,
)

st.set_page_config(
    page_title="CPS Digital Twin Dashboard",
    layout="wide",
)


@st.cache_data(ttl=10)
def load_data():
    conn = sqlite3.connect(DB_PATH)
    water = pd.read_sql_query(
        "SELECT * FROM water_readings ORDER BY timestamp DESC LIMIT 500", conn
    )
    power = pd.read_sql_query(
        "SELECT * FROM power_readings ORDER BY timestamp DESC LIMIT 500", conn
    )
    alerts = pd.read_sql_query(
        "SELECT * FROM alerts ORDER BY timestamp DESC LIMIT 200", conn
    )
    conn.close()
    return water, power, alerts


def main():
    init_db()
    ensure_default_devices()

    st.title("Gram Vista Sahrdaya CPS Dashboard")
        # Header with logo and title
    col_logo, col_title = st.columns([1, 4])

    with col_logo:
        logo_file = st.file_uploader("Upload logo", type=["png", "jpg", "jpeg"], key="logo_uploader")
        if logo_file is not None:
            st.image(logo_file, use_column_width=True)

    with col_title:
                st.markdown("## Power and Quality Monitoring System (Digital Twin)")


    water, power, alerts = load_data()

    tab1, tab2, tab3, tab4 = st.tabs(
        ["Water Quality Monitor", "Power Usage Monitor", "Alerts", " Control Center"]
    )

    # ---------- Water Quality ----------
    with tab1:
        st.subheader("Water Quality Time Series")
        if not water.empty:
            water["timestamp"] = pd.to_datetime(water["timestamp"])
            st.line_chart(
                water.set_index("timestamp")[["ph", "turbidity_ntu", "quality_index"]]
            )
            st.markdown("Latest readings")
            st.dataframe(water.head(20))
        else:
            st.info("No water data yet. Run simulate.py or add manually.")

    # ---------- Power Usage ----------
    with tab2:
        st.subheader("Power Consumption by Device")
        if not power.empty:
            power["timestamp"] = pd.to_datetime(power["timestamp"])

            # Filters
            device_list = sorted(power["device_name"].dropna().unique().tolist())
            selected_devices = st.multiselect(
                "Select devices to display",
                options=device_list,
                default=device_list,
            )

            show_only_on = st.checkbox(
                "Show only devices that are ON (based on devices table)",
                value=False,
            )

            filtered = power.copy()

            if selected_devices:
                filtered = filtered[filtered["device_name"].isin(selected_devices)]

            if show_only_on:
                devices = get_devices()
                # devices: (id, site_id, name, is_on)
                on_names = [d[2] for d in devices if d[3] == 1]
                filtered = filtered[filtered["device_name"].isin(on_names)]

            if filtered.empty:
                st.warning("No data for selected filters.")
            else:
                st.line_chart(
                    filtered.set_index("timestamp")[["power_kw", "energy_kwh_today"]]
                )
                st.markdown("Latest power records")
                st.dataframe(filtered.head(30))
        else:
            st.info("No power data yet. Run simulate.py or add manually.")

    # ---------- Alerts ----------
    with tab3:
        st.subheader("Active Alerts")
        if not alerts.empty:
            st.dataframe(alerts)
        else:
            st.success("No alerts at the moment.")

    # ---------- Manual Input & Control ----------
    with tab4:
        st.subheader("Manual Data Entry")

        col1, col2 = st.columns(2)

        # --- Manual water entry ---
        with col1:
            st.markdown("**Enter Water Quality Reading**")
            with st.form("water_form"):
                tank_id = st.text_input("Tank ID", value="tank-1")
                ph = st.number_input("pH", 0.0, 14.0, 7.2, step=0.1)
                turbidity = st.number_input("Turbidity (NTU)", 0.0, 100.0, 2.0, step=0.1)
                temp = st.number_input("Temperature (°C)", 0.0, 60.0, 26.0, step=0.1)
                tds = st.number_input("TDS (ppm)", 0.0, 2000.0, 350.0, step=1.0)
                do = st.number_input(
                    "Dissolved Oxygen (mg/L)", 0.0, 20.0, 7.0, step=0.1
                )
                submitted = st.form_submit_button("Save water reading")

            if submitted:
                twin = WaterTwin(tank_id)
                twin.save_reading(ph, turbidity, temp, tds, do)
                st.success("Water reading saved to database.")

        # --- Manual power entry ---
        with col2:
            st.markdown("**Enter Power Reading**")
            with st.form("power_form"):
                site_id = st.text_input("Site ID", value="site-1")
                device_name = st.text_input("Device name", value="Manual-Device")
                voltage = st.number_input("Voltage (V)", 0.0, 500.0, 230.0, step=1.0)
                current = st.number_input("Current (A)", 0.0, 100.0, 2.0, step=0.1)
                power_kw = st.number_input(
                    "Power (kW)", 0.0, 50.0, 0.46, step=0.1
                )
                delta_minutes = st.number_input(
                    "Interval (minutes)", 1, 60, 1
                )
                submitted_power = st.form_submit_button("Save power reading")

            if submitted_power:
                twin_p = PowerTwin(site_id, device_name)
                twin_p.save_reading(
                    voltage, current, power_kw, delta_hours=delta_minutes / 60.0
                )
                st.success("Power reading saved to database.")

        st.markdown("---")
        st.subheader("Control High-Energy Devices")

        devices = get_devices()
        if not devices:
            st.info("No devices defined in database.")
        else:
            filter_mode = st.radio(
                "Filter devices",
                ["All", "Only ON", "Only OFF"],
                horizontal=True,
            )

            for dev_id, site_id_d, name, is_on in devices:
                if filter_mode == "Only ON" and not is_on:
                    continue
                if filter_mode == "Only OFF" and is_on:
                    continue

                col_a, col_b, col_c = st.columns([3, 2, 2])
                status_label = "ON" if is_on else "OFF"

                with col_a:
                    st.write(f"**{name}** ({site_id_d}) – Status: {status_label}")

                with col_b:
                    if is_on:
                        if st.button(f"Switch OFF {name}", key=f"off_{dev_id}"):
                            set_device_state(dev_id, False)
                            st.warning(f"{name} switched OFF.")
                            st.experimental_rerun()
                    else:
                        if st.button(f"Switch ON {name}", key=f"on_{dev_id}"):
                            set_device_state(dev_id, True)
                            st.success(f"{name} switched ON.")
                            st.experimental_rerun()

                with col_c:
                    if is_on:
                        st.caption("High energy? Consider OFF during peak.")
                    else:
                        st.caption("Currently disconnected.")

        # ---------- Scenario Injection ----------
        st.markdown("---")
        st.subheader("Inject Pseudo Contamination / Power Anomalies")

        colc1, colc2 = st.columns(2)

        # --- Pseudo contamination buttons ---
        with colc1:
            st.markdown("**Contamination Scenarios (Water)**")

            if st.button("High Turbidity Spill"):
                twin = WaterTwin("tank-1")
                twin.save_reading(
                    ph=7.0,
                    turbidity=50.0,  # very high turbidity
                    temp=26.0,
                    tds=400.0,
                    do=7.0,
                )
                st.error("Injected high turbidity event in tank-1.")

            if st.button("Low DO & High TDS Event"):
                twin = WaterTwin("tank-1")
                twin.save_reading(
                    ph=7.0,
                    turbidity=3.0,
                    temp=28.0,
                    tds=1200.0,  # high TDS
                    do=3.0,      # low DO
                )
                st.error("Injected low DO & high TDS contamination in tank-1.")

        # --- Pseudo power anomaly buttons ---
        with colc2:
            st.markdown("**High Energy Use Scenarios (Power)**")

            if st.button("HVAC Overload Spike"):
                hvac_twin = PowerTwin("site-1", "HVAC")
                hvac_twin.save_reading(
                    voltage=230.0,
                    current=50.0,
                    power_kw=11.5,     # > 8 kW -> CRITICAL
                    delta_hours=1 / 60,
                )
                st.error("Injected HVAC overload spike at site-1.")

            if st.button("Pump-1 Continuous High Load"):
                pump_twin = PowerTwin("site-1", "Pump-1")
                for _ in range(5):
                    pump_twin.save_reading(
                        voltage=230.0,
                        current=40.0,
                        power_kw=9.2,   # high load
                        delta_hours=1 / 60,
                    )
                st.error("Injected sustained high-load pattern on Pump-1.")


if __name__ == "__main__":
    main()
