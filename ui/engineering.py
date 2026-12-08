"""Engineering panels for the T19 coursework dashboard."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from models.battery import OCV_POINTS, SOC_POINTS
from models.config import BASELINE, COURSEWORK_REFERENCES, SOURCE_TAGS
from models.drive_cycles import CYCLE_CHOICES, get_cycle
from models.engineering import dc_energy_trace, pwm_spectrum, steady_state
from models.inverter import pwm_lab
from models.simulation import simulate
from ui.charts import AMBER, BLUE, GRAY, PURPLE, RED, TEAL, lines, style


def show_chart(fig):
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False})


def data_table(rows):
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


def operating_sample(df, label, key, default_index):
    index = st.slider(
        label, 0, len(df) - 1, int(default_index), key=key,
        help="Select a row of the active simulation. The corresponding time is shown below.",
    )
    return index, df.iloc[index]


def mission_events(df):
    st.subheader("Key operating points")
    cases = [
        ("Peak wheel power", df["wheel_power_w"].idxmax()),
        ("Highest battery power", df["battery_power_kw"].idxmax()),
        ("Lowest battery power", df["battery_power_kw"].idxmin()),
        ("Lowest battery SOC", df["battery_soc_pct"].idxmin()),
    ]
    limited = df.loc[~df["speed_request_feasible"]]
    if not limited.empty:
        cases.append(("First power or torque constraint", limited.index[0]))
    rows = []
    for event, index in cases:
        sample = df.loc[index]
        rows.append({
            "Operating point": event,
            "Time (s)": round(sample.time_s, 2),
            "Command (km/h)": round(sample.speed_kmh, 1),
            "Wheel (kW)": round(sample.wheel_power_w / 1000, 2),
            "Generator (kW)": round(sample.generator_power_kw, 2),
            "Battery (kW)": round(sample.battery_power_kw, 2),
            "SOC (%)": round(sample.battery_soc_pct, 2),
        })
    data_table(rows)
    st.caption("Battery power is positive during discharge and negative during charging. Use the overview timeline to replay an event.")


def vehicle_analysis(cfg, grade_pct):
    st.subheader("Steady-speed road-load calculation")
    st.caption(f"Zero acceleration, {grade_pct:+.1f}% effective road grade and {cfg['vehicle']['wind_mps']:+.1f} m/s headwind for the active scenario.")
    speed = st.slider("Road-load calculation speed (km/h)", 0, 160, 80)
    sample = steady_state(cfg, grade_pct, speed)
    summary = st.columns(3)
    summary[0].metric("Total road force", f"{sample['f_total_n']:,.1f} N")
    summary[1].metric("Mechanical wheel power", f"{sample['wheel_kw']:,.2f} kW")
    summary[2].metric("Electrical-equivalent power", f"{sample['electrical_kw']:,.2f} kW")
    chart, calculation = st.columns([3, 2])
    with chart:
        sweep = pd.DataFrame(steady_state(cfg, grade_pct, value) for value in range(0, 161, 2))
        fig = go.Figure()
        for field, name, color in [
            ("wheel_kw", "Mechanical wheel power", BLUE),
            ("electrical_kw", "Electrical-equivalent power", TEAL),
        ]:
            fig.add_scatter(x=sweep.speed_kmh, y=sweep[field], name=name, line={"color": color})
        fig.add_vline(x=speed, line_dash="dot", line_color=GRAY)
        show_chart(style(fig, "Power required at steady speed", "Commanded speed (km/h)", "Power (kW)"))
    with calculation:
        data_table([
            {"Force component": name, "Force (N)": round(sample[field], 2)}
            for field, name in [
                ("f_aero_n", "Aerodynamic drag"),
                ("f_roll_n", "Rolling resistance"),
                ("f_grade_n", "Road grade"),
                ("f_total_n", "Total"),
            ]
        ])
        st.latex(
            rf"P_{{wheel}}=F_{{road}}v={sample['f_total_n']:.1f}\times {speed / 3.6:.2f}"
            rf"={sample['wheel_power_w']:.1f}\ \mathrm{{W}}"
        )
    workbook = COURSEWORK_REFERENCES["Steady 80 km/h Unit 1 electrical-equivalent (kW)"]
    nominal = steady_state(BASELINE, 0, 80)["electrical_kw"]
    st.caption(f"Flat-road reference at 80 km/h with default inputs. Python {nominal:.3f} kW, Unit 1 workbook {workbook:.3f} kW, difference {nominal - workbook:+.3f} kW.")


def battery_analysis(df, cfg):
    st.subheader("Cell voltage and battery current limits")
    battery = cfg["battery"]
    index, sample = operating_sample(
        df, "Battery calculation sample", "battery_calculation",
        df["battery_current_a"].abs().idxmax(),
    )
    st.caption(f"Time {sample.time_s:.2f} s · SOC {sample.battery_soc_pct:.2f}% · cell temperature {sample.battery_temp_c:.2f} °C")
    limits, curve = st.columns(2)
    with limits:
        current = df.assign(charge_limit_signed=-df["battery_charge_limit_a"])
        show_chart(lines(current, [
            ("battery_current_a", "Pack current", TEAL),
            ("battery_discharge_limit_a", "Discharge limit", AMBER),
            ("charge_limit_signed", "Charge limit", BLUE),
        ], "Pack current and dynamic BMS bounds", ylabel="Current (A)", play_idx=index))
    with curve:
        fig = go.Figure()
        fig.add_scatter(x=100 * SOC_POINTS, y=OCV_POINTS, name="Cell OCV model", line={"color": BLUE})
        fig.add_scatter(
            x=[sample.battery_soc_pct], y=[sample.battery_ocv_cell_v], mode="markers",
            name="Selected sample", marker={"color": AMBER, "size": 10},
        )
        show_chart(style(fig, "Open-circuit voltage vs state of charge", "State of charge (%)", "Cell voltage (V)"))
    cell_current = sample.battery_current_a / battery["np"]
    corrected_r0 = battery["r0_ohm"] * (1 + 0.012 * abs(sample.battery_temp_c - 25))
    drop = cell_current * corrected_r0
    data_table([
        {"Voltage term": "Open-circuit voltage per cell", "Value (V)": round(sample.battery_ocv_cell_v, 4)},
        {"Voltage term": "Polarization drop per cell", "Value (V)": round(sample.battery_polarization_v, 4)},
        {"Voltage term": "Ohmic drop per cell", "Value (V)": round(drop, 4)},
        {"Voltage term": "Terminal voltage per cell", "Value (V)": round(sample.battery_cell_v, 4)},
        {"Voltage term": "Terminal voltage of pack", "Value (V)": round(sample.battery_pack_v, 3)},
    ])
    st.latex(r"V_{cell}=V_{OCV}-V_{RC}-I_{cell}R_0, \qquad V_{pack}=N_s V_{cell}")
    st.caption("The BMS bounds combine configured current, voltage, SOC and temperature limits. Signed voltage drops can reverse during charging.")


def motor_analysis(df, cfg):
    st.subheader("Motor operating point and limit utilization")
    index, sample = operating_sample(
        df, "Motor calculation sample", "motor_calculation", df["motor_mech_kw"].idxmax(),
    )
    utilization = df.assign(
        voltage_pct=100 * df["motor_voltage_peak_v"] / df["motor_voltage_limit_v"],
        current_pct=100 * df["motor_phase_peak_a"] / cfg["motor"]["max_phase_peak_a"],
    )
    graph, calculation = st.columns([3, 2])
    with graph:
        fig = lines(utilization, [
            ("voltage_pct", "Phase voltage / limit", BLUE),
            ("current_pct", "Phase current / limit", TEAL),
        ], "Electrical limit utilization", ylabel="Percent of model limit (%)", play_idx=index)
        fig.add_hline(y=100, line_dash="dash", line_color=RED)
        show_chart(fig)
    with calculation:
        st.caption(f"Time {sample.time_s:.2f} s · shaft speed {sample.motor_rpm:,.0f} rpm")
        data_table([
            {"Motor variable": label, "Value": round(value, 2), "Unit": unit}
            for label, value, unit in [
                ("Requested torque", sample.motor_torque_req_nm, "N·m"),
                ("Modeled delivered torque", sample.motor_torque_nm, "N·m"),
                ("d-axis current", sample.motor_id_a, "A"),
                ("q-axis current", sample.motor_iq_a, "A"),
                ("Phase voltage magnitude", sample.motor_voltage_peak_v, "V peak"),
                ("Phase voltage limit", sample.motor_voltage_limit_v, "V peak"),
                ("Motor loss", sample.motor_loss_kw, "kW"),
            ]
        ])
        st.latex(
            rf"P_{{shaft}}=T\frac{{2\pi n}}{{60}}={sample.motor_mech_kw:.2f}\ \mathrm{{kW}}"
        )
    st.caption("The modeled electrical utilization can exceed 100% at a fallback point. Inspect the separate torque limitation and DC supply flags before interpreting feasibility.")


def pwm_comparison(cfg, selected_pwm, modulation_index, carrier_hz):
    st.subheader("SPWM and SVPWM at matching settings")
    other = "SVPWM" if selected_pwm["method"] == "SPWM" else "SPWM"
    waveforms = {
        selected_pwm["method"]: selected_pwm,
        other: pwm_lab(cfg, other, modulation_index, carrier_hz),
    }
    dc_v = cfg["battery"]["ns"] * cfg["battery"]["cell_nominal_v"]
    st.caption(f"Both methods use a {dc_v:.1f} V nominal DC link, {carrier_hz:,} Hz carrier, 50 Hz fundamental and modulation index {modulation_index:.2f}.")
    fig = go.Figure()
    rows = []
    for method, color in [("SPWM", BLUE), ("SVPWM", TEAL)]:
        pwm = waveforms[method]
        freq, rms = pwm_spectrum(pwm)
        visible = (freq > 0) & (freq <= 2 * carrier_hz)
        fig.add_scatter(x=freq[visible], y=rms[visible], name=method, mode="lines", line={"color": color})
        rows.append({
            "Modulation": method,
            "Fundamental VLL (V RMS)": round(pwm["fundamental_vrms"], 2),
            "Switched THD (%)": round(100 * pwm["thd_full_spectrum"], 2),
            "Fundamental / DC link (%)": round(100 * pwm["fundamental_vrms"] / dc_v, 2),
        })
    data_table(rows)
    show_chart(style(fig, "Line-to-line voltage spectrum through twice the carrier", "Frequency (Hz)", "Magnitude (V RMS)"))
    st.caption("The table's THD includes switching harmonics across the full simulated spectrum. The plot shows the first two carrier bands.")


def energy_budget(df, dt_s):
    st.subheader("DC-bus energy accounting")
    energy = dc_energy_trace(df, dt_s)
    show_chart(lines(energy, [
        ("generator", "Generator output", AMBER),
        ("discharge", "Battery discharge", TEAL),
        ("charge", "Battery charging", BLUE),
        ("demand", "Net DC demand", PURPLE),
    ], "Cumulative DC energy", ylabel="Energy (kWh)"))
    total = energy.iloc[-1]
    available = total.generator + total.discharge - total.charge
    residual = available - total.demand
    data_table([
        {"DC term": label, "Energy (Wh)": round(value * 1000, 3)}
        for label, value in [
            ("Generator output", total.generator),
            ("Battery discharged", total.discharge),
            ("Battery absorbed", total.charge),
            ("Net source energy", available),
            ("Net electrical demand", total.demand),
            ("Shortfall at constrained samples", total.shortfall),
            ("Surplus at constrained samples", total.surplus),
            ("Signed residual (sources minus demand)", residual),
        ]
    ])
    st.caption("The residual is surplus minus shortfall. A small net residual can conceal larger shortfalls and surpluses that offset each other.")


def input_changes(cfg):
    st.subheader("Active settings compared with the reference")
    rows = [
        {
            "Section": section.capitalize(),
            "Parameter": parameter,
            "Reference": str(BASELINE[section][parameter]),
            "Active": str(value),
            "Source or status": SOURCE_TAGS.get(f"{section}.{parameter}", "Coursework model setting"),
        }
        for section, values in cfg.items()
        for parameter, value in values.items()
        if value != BASELINE[section][parameter]
    ]
    if rows:
        data_table(rows)
    else:
        st.caption("All active inputs match the T19 reference model.")


@st.cache_data(show_spinner=False, max_entries=12)
def built_in_cycle_comparison(cfg):
    cases = {}
    for label in CYCLE_CHOICES[:2]:
        cycle, origin = get_cycle(label)
        frame, summary, _ = simulate(cycle, cfg, label, origin)
        cases[label.split(" — ")[0]] = (frame[["time_s", "speed_kmh", "battery_soc_pct"]], summary)
    comparisons = [
        ("Duration", "s", "duration_s", 0),
        ("Distance", "km", "distance_km", 3),
        ("Peak command speed", "km/h", "peak_speed_kmh", 1),
        ("Peak wheel power", "kW", "peak_wheel_kw", 2),
        ("Electrical-equivalent consumption", "Wh/km", "electrical_equivalent_Wh_km", 2),
        ("Final battery SOC", "%", "final_soc_pct", 2),
        ("Peak cell temperature", "°C", "max_battery_temp_c", 2),
        ("Generator output", "kWh", "generator_electric_kwh", 3),
        ("Battery charging", "kWh", "battery_charge_kwh", 3),
        ("Motor loss", "kWh", "motor_losses_kwh", 3),
        ("Inverter loss", "kWh", "inverter_losses_kwh", 3),
        ("Power- or torque-limited time", "s", "unmet_power_seconds", 0),
    ]
    table = []
    for label, unit, key, digits in comparisons:
        midc = cases["MIDC"][1][key]
        wltc = cases["WLTC"][1][key]
        table.append({
            "Metric": label, "Unit": unit,
            "MIDC": round(midc, digits), "Reconstructed WLTC": round(wltc, digits),
            "WLTC − MIDC": round(wltc - midc, digits),
        })
    return pd.DataFrame(table), {name: result[0] for name, result in cases.items()}


def compare_cycles(cfg):
    st.subheader("MIDC vs reconstructed WLTC")
    st.caption("Both profiles are simulated with the current inputs, so the comparison varies the speed trace while holding the model settings fixed.")
    table, traces = built_in_cycle_comparison(cfg)
    st.dataframe(table, hide_index=True, width="stretch")
    left, right = st.columns(2)
    for col, field, title, unit in [
        (left, "speed_kmh", "Commanded speed", "Speed (km/h)"),
        (right, "battery_soc_pct", "Battery state of charge", "SOC (%)"),
    ]:
        with col:
            fig = go.Figure()
            for name, frame in traces.items():
                label, color = ("MIDC", TEAL) if name == "MIDC" else ("Reconstructed WLTC", BLUE)
                fig.add_scatter(x=frame["time_s"], y=frame[field], name=label, line={"color": color})
            show_chart(style(fig, title, "Time (s)", unit))
    st.caption("The WLTC profile is a teaching reconstruction. Electrical-equivalent consumption is the coursework energy proxy. SOC differences are in percentage points.")
