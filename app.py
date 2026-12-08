"""Team T19 Maruti Suzuki Invicto strong hybrid / fully local Streamlit glass digital twin.

Start: streamlit run app.py
This is a simulation-based academic twin, not a connected Invicto vehicle.
"""
from __future__ import annotations
import io
import json
import time
from copy import deepcopy
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from models.config import (BASELINE, REFERENCES, SOURCE_TAGS, COURSEWORK_REFERENCES,
                           default_config, merge_config, validate_config)
from models.drive_cycles import CYCLE_CHOICES, get_cycle, validate_cycle
from models.simulation import simulate
from models.inverter import pwm_lab
from ui.cockpit import cockpit_heading, model_credit, telemetry
from ui.cutaway import cutaway_view
from ui.theme import apply_theme, hero, note
from ui.engineering import (
    battery_analysis, built_in_cycle_comparison, compare_cycles, energy_budget,
    input_changes, mission_events, motor_analysis, pwm_comparison, vehicle_analysis,
)
from ui.charts import (lines, envelope_chart, comparison_chart, pwm_chart,
                       TEAL, BLUE, PURPLE, AMBER, RED, GRAY)

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title="T19 | Invicto Hybrid Digital Twin",page_icon="⚡",layout="wide",initial_sidebar_state="expanded")
apply_theme()


def run_simulation(cfg, cycle_label=None, uploaded=None, *, autoplay=False):
    if cycle_label is None:
        cycle_label=st.session_state.summary["cycle"]
        cycle=st.session_state.active_cycle
        origin=st.session_state.summary["cycle_source"]
    else:
        cycle,origin=get_cycle(cycle_label,uploaded)
    df,summ,env=simulate(cycle,cfg,cycle_label,origin)
    st.session_state.cfg=cfg
    st.session_state.active_cycle=cycle
    st.session_state.result=df
    st.session_state.summary=summ
    st.session_state.envelope=env
    st.session_state.play_idx=0
    st.session_state.frame_carry=0
    st.session_state.playing=autoplay
    st.session_state.last_tick=time.monotonic()


def init_state():
    if "cfg" not in st.session_state:
        st.session_state.drive_cycle_selection=CYCLE_CHOICES[0]
        st.session_state.form_revision=0
        st.session_state.play_idx=0
        st.session_state.play_speed=10
        st.session_state.playing=False
        st.session_state.baseline_result=None
        st.session_state.guide_step=0
        st.session_state.cfg_mode="Reference mode"
    if "result" not in st.session_state:
        run_simulation(default_config(), CYCLE_CHOICES[0], autoplay=True)


def restore_defaults():
    run_simulation(default_config(), CYCLE_CHOICES[0])
    st.session_state.drive_cycle_selection=CYCLE_CHOICES[0]
    st.session_state.cfg_mode="Reference mode"
    st.session_state.configuration_mode_control="Reference mode"
    st.session_state.baseline_result=None
    st.session_state.form_revision+=1


init_state()
df=st.session_state.result
summ=st.session_state.summary
cfg=st.session_state.cfg
env=st.session_state.envelope


def label_kg(value): return f"{value:,.1f} kg"
def fmt(number,unit="",dp=2): return f"{number:,.{dp}f}{' '+unit if unit else ''}"


def plot_chart(fig,key=None):
    st.plotly_chart(fig,width="stretch",config={"displaylogo":False,"responsive":True},key=key)


def subsection(text):
    st.markdown(f'<div class="section-bar">{text}</div>',unsafe_allow_html=True)


def check_notice():
    st.caption("ACADEMIC SIMULATION ONLY · Reconstructed WLTC speed samples and internal machine / pack / generator parameters are not OEM measurements. Positive battery power = discharge; negative = charge.")


def metric_row(entries):
    cols=st.columns(len(entries))
    for col,(name,value,extra) in zip(cols,entries):
        col.metric(name,value,extra)


def ref_dataframe(*, display=False):
    source=[]
    for section,v in cfg.items():
        for k,value in v.items():
            src=SOURCE_TAGS.get(f"{section}.{k}","Classroom model / assumed setting")
            source.append({"Section":section,"Parameter":k,"Value":str(value) if display else value,"Provenance / status":src})
    return pd.DataFrame(source)


def comparisons():
    rows=[]
    first_m=summ["cycle"].startswith("MIDC")
    if first_m:
        for title,num in [("Unit 1 electric-equivalent",153.1),("Unit 3 workbook estimate",153.1)]:
            calc=summ["electrical_equivalent_Wh_km"]
            rows.append({"Comparison":title,"Coursework baseline":num,"Python model":calc,"Units":"Wh/km","Difference (%)":100*(calc-num)/num})
    else:
        rows.append({"Comparison":"MIDC baseline (not comparable to selected cycle)","Coursework baseline":153.1,"Python model":float("nan"),"Units":"Wh/km","Difference (%)":float("nan")})
    for title,ref,actual,unit in [
        ("Nominal pack voltage",201.6,cfg["battery"]["ns"]*cfg["battery"]["cell_nominal_v"],"V"),
        ("Pack nominal energy",1.3104,cfg["battery"]["ns"]*cfg["battery"]["np"]*cfg["battery"]["cell_nominal_v"]*cfg["battery"]["cell_capacity_ah"]/1000,"kWh"),
        ("Motor rated peak power",83.73,cfg["motor"]["peak_power_kw"],"kW"),
        ("Motor rated peak torque",206.0,cfg["motor"]["peak_torque_nm"],"N·m"),
    ]:
        rows.append({"Comparison":title,"Coursework baseline":ref,"Python model":actual,"Units":unit,"Difference (%)":100*(actual-ref)/ref})
    return pd.DataFrame(rows)


def make_excel_bytes():
    buffer=io.BytesIO()
    with pd.ExcelWriter(buffer,engine="xlsxwriter") as writer:
        df.to_excel(writer,index=False,sheet_name="Simulation_1Hz")
        pd.DataFrame([summ]).to_excel(writer,index=False,sheet_name="Summary")
        comparisons().to_excel(writer,index=False,sheet_name="Academic_Comparison")
        cycle_table, _ = built_in_cycle_comparison(cfg)
        cycle_table.to_excel(writer,index=False,sheet_name="Drive_Cycle_Comparison")
        ref_dataframe().to_excel(writer,index=False,sheet_name="Inputs_Provenance")
        pd.DataFrame(list(COURSEWORK_REFERENCES.items()),columns=["Reference","Value"]).to_excel(writer,index=False,sheet_name="T19_Coursework_Reference")
        for ws in writer.sheets.values():
            ws.freeze_panes(1,0)
            ws.set_row(0,28,writer.book.add_format({"bold":True,"font_color":"#FFFFFF","bg_color":"#15617A"}))
            ws.set_column(0,0,28)
            ws.set_column(1,30,18)
    return buffer.getvalue()


# LEFT NAVIGATION
st.sidebar.markdown('<div class="eyebrow">TEAM T19 / 23EEE361</div><h2 style="margin:.2rem 0 .3rem;color:#f4fbff">Invicto Twin</h2><div class="note">THS II engineering lab</div>',unsafe_allow_html=True)
st.sidebar.divider()
PAGES=["01 · Vehicle Overview","02 · Unit 1 / Vehicle","03 · Unit 2 / Battery","04 · Unit 3 / Motor + Inverter","05 · Integrated Hybrid Twin","06 · Model Configuration","07 · Results + Guided Demo"]
page=st.sidebar.radio("NAVIGATION",PAGES,label_visibility="collapsed")
st.sidebar.divider()
st.sidebar.markdown("#### Driving laboratory")
cycle_choice=st.sidebar.selectbox("Drive cycle",CYCLE_CHOICES,key="drive_cycle_selection")
custom_cycle_file=None
if cycle_choice=="Custom CSV":
    custom_cycle_file=st.sidebar.file_uploader("Upload time_s,speed_kmh CSV",type=["csv"],key="cycle_upload")
if st.sidebar.button("▶  Run entire simulation",type="primary",width="stretch"):
    try:
        run_simulation(cfg,cycle_choice,custom_cycle_file,autoplay=True)
        st.session_state.baseline_result=None
        st.rerun()
    except Exception as exc:
        st.sidebar.error(f"Simulation input error: {exc}")
st.sidebar.caption(f"Current results: {summ['cycle']} • {summ['duration_s']:.0f} s")
if cycle_choice != summ["cycle"]:
    st.sidebar.info("Selected cycle differs from the results. Press Run to recalculate.")
st.sidebar.button("↺ Restore default configuration",width="stretch",on_click=restore_defaults)
st.sidebar.markdown('<div class="glass-nav-line note">The simulation and downloaded model run locally.</div>',unsafe_allow_html=True)


# The cutaway uses a stable component key during timeline updates.
@st.fragment(run_every=0.35)
def playback_panel():
    state = st.session_state
    data = state.result
    last_sample = len(data) - 1
    if state.playing:
        now = time.monotonic()
        elapsed = max(0, now - state.last_tick)
        state.last_tick = now
        state.frame_carry += elapsed * state.play_speed / state.cfg["sim"]["dt_s"]
        advance = int(state.frame_carry)
        state.frame_carry -= advance
        state.play_idx = min(last_sample, state.play_idx + advance)
        if state.play_idx == last_sample:
            state.playing = False

    schematic, controls = st.columns([2.25, 1], gap="medium")

    with controls, st.container(border=True, key="qashqai-playback"):
        st.subheader("Drive playback")
        play, reset = st.columns(2, gap="small")
        if play.button("Ⅱ Pause" if state.playing else "▶ Play", width="stretch", key="play_toggle"):
            if not state.playing and state.play_idx == last_sample:
                state.play_idx = 0
            state.playing = not state.playing
            state.last_tick = time.monotonic()
            state.frame_carry = 0
            st.rerun(scope="fragment")
        if reset.button("↺ Reset", width="stretch", key="play_reset"):
            state.play_idx = 0
            state.playing = False
            state.frame_carry = 0
            st.rerun(scope="fragment")

        rates = [1, 2, 5, 10, 20, 50]
        state.play_speed = st.selectbox(
            "Playback speed", rates, index=rates.index(state.play_speed),
            format_func=lambda rate: f"{rate}×", key="speed_selector",
        )
        peak_drive, peak_regen = st.columns(2, gap="small")
        drive_index = int(data.motor_ac_kw.idxmax())
        regen_index = int(data.motor_ac_kw.idxmin())
        selected_event = None
        if peak_drive.button("Peak drive", width="stretch", disabled=data.motor_ac_kw.iloc[drive_index] <= 0):
            selected_event = drive_index
        if peak_regen.button("Peak regen", width="stretch", disabled=data.motor_ac_kw.iloc[regen_index] >= 0):
            selected_event = regen_index
        if selected_event is not None:
            state.play_idx = selected_event
            state.playing = False
            state.frame_carry = 0
            st.rerun(scope="fragment")

        index = min(max(0, int(state.play_idx)), last_sample)
        selected = st.slider(
            "Drive cycle timeline", 0, last_sample, value=index,
            help="Move the slider to inspect the simulation at any sample.",
        )
        if selected != index:
            state.play_idx = selected
            state.frame_carry = 0
        row = data.iloc[state.play_idx]
        start = data.time_s.iloc[0]
        duration = data.time_s.iloc[-1] - start
        st.caption(f"T+{row.time_s - start:.1f} s / {duration:.1f} s")
        telemetry(row)
        if not row.speed_request_feasible:
            st.warning("This sample exceeds a modeled power or torque limit.")

    with schematic:
        dispatched = data.generator_power_kw.to_numpy()[:state.play_idx + 1] > 0
        changes = np.flatnonzero(dispatched[1:] != dispatched[:-1])
        since_index = int(changes[-1] + 1) if changes.size else 0
        engine_state = bool(dispatched[-1]), float(data.time_s.iloc[since_index] - start)
        cutaway_view(row, state.cfg, state.playing, engine_state=engine_state)
        model_credit()


# SCREEN 1
if page==PAGES[0]:
    cockpit_heading()
    playback_panel()

    st.subheader("Drive-cycle results")
    metric_row([
        ("Active cycle", summ["cycle"].split(" — ")[0], None),
        ("Cycle distance", f'{summ["distance_km"]:.2f} km', None),
        ("Electrical-equivalent", f'{summ["electrical_equivalent_Wh_km"]:.1f} Wh/km', None),
        ("Final battery SOC", f'{summ["final_soc_pct"]:.1f}%', None),
    ])
    subplot_left, subplot_right = st.columns(2)
    with subplot_left:
        plot_chart(lines(df, [("speed_kmh", "Command speed", TEAL)], "Drive-cycle speed", ylabel="km/h"))
    with subplot_right:
        plot_chart(lines(df, [
            ("generator_power_kw", "Engine → MG1", AMBER), ("battery_power_kw", "Battery", BLUE),
        ], "Electrical-source power", ylabel="kW"))
    mission_events(df)
    check_notice()


# SCREEN 2
elif page==PAGES[1]:
    hero("Unit 1 / Vehicle dynamics","Road load & drive cycles",
         "Force balance, mass, aerodynamic drag, rolling resistance, road grade, mechanical wheel power and a comparable electric-equivalent energy proxy.",
         ["MIDC","WLTC RECONSTRUCTED","1 Hz INPUT","LINEAR INTERPOLATION"])
    metric_row([("Distance",f'{summ["distance_km"]:.3f} km',None),
                ("Peak speed",f'{summ["peak_speed_kmh"]:.1f} km/h',None),
                ("Peak wheel power",f'{summ["peak_wheel_kw"]:.1f} kW',None),
                ("Elec. equivalent",f'{summ["electrical_equivalent_Wh_km"]:.1f} Wh/km',"Not fuel economy")])
    a,b=st.columns(2)
    with a:
        plot_chart(lines(df,[("speed_kmh","Commanded speed",TEAL)],"Speed vs time",ylabel="km/h"))
        plot_chart(lines(df,[
            ("f_aero_n","Aerodynamic",BLUE),("f_roll_n","Rolling",AMBER),
            ("f_grade_n","Gradient",PURPLE),("f_acc_n","Inertia",GRAY),("f_total_n","Total road force",TEAL),
        ],"Wheel force components",ylabel="Force (N)"))
    with b:
        plot_chart(lines(df,[("acceleration_mps2","Acceleration",AMBER)],"Acceleration profile",ylabel="m/s²"))
        plot_chart(lines(df,[("wheel_power_w","Wheel power (W)",TEAL)],"Wheel mechanical power",ylabel="W"))
    vehicle_analysis(cfg, df["road_grade_pct"].iloc[0])
    with st.expander("Unit 1 equations & trace provenance"):
        st.latex(r"F_{wheel}=ma+\tfrac12\rho C_d A v^2+mgC_{rr}\cos\theta+mg\sin\theta")
        st.latex(r"P_{wheel}=F_{wheel}v,\quad E_{eq}=\int P_{electrical\ proxy}\,dt")
        st.write("Speed input:",summ["cycle_source"])
        st.write("Vehicle mass and peak motor specs are documented model references. Cd, wheel radius, efficiencies, generator dispatch and tyre effects are assumptions.")
    check_notice()

# SCREEN 3
elif page==PAGES[2]:
    hero("Unit 2 / Thevenin ECM","High-voltage battery & BMS",
         "Representative 1P168S Toyota Ni-MH cell design, 1RC polarization, Coulomb-counted SOC, current constraints and a lumped cell thermal model.",
         ["NOMINAL 345.6 V","6.0 Ah REFERENCE CELL","SOC LIMITS","THERMAL RESPONSE"])
    b=cfg["battery"]
    metric_row([("Pack nominal energy",f'{b["ns"]*b["np"]*b["cell_nominal_v"]*b["cell_capacity_ah"]/1000:.3f} kWh',"Representative, not usable"),
                ("Peak discharge",f'{summ["peak_battery_discharge_kw"]:.1f} kW',None),
                ("Min./Final SOC",f'{df.battery_soc_pct.min():.1f}% / {summ["final_soc_pct"]:.1f}%',None),
                ("Maximum temp",f'{summ["max_battery_temp_c"]:.1f} °C',None)])
    a,c=st.columns(2)
    with a:
        plot_chart(lines(df,[("battery_soc_pct","SOC",TEAL)],"State of charge",ylabel="%"))
        plot_chart(lines(df,[("battery_current_a","Pack current",BLUE)],"Pack current (+ discharge, − charge)",ylabel="A"))
        plot_chart(lines(df,[("battery_temp_c","Cell temperature",AMBER)],"Temperature rise and cooling",ylabel="°C"))
    with c:
        plot_chart(lines(df,[("battery_pack_v","Terminal pack voltage",PURPLE)],"Thevenin pack voltage",ylabel="V"))
        plot_chart(lines(df,[("battery_power_req_kw","Requested",GRAY),("battery_power_kw","Delivered",TEAL)],"Requested vs feasible battery power",ylabel="kW"))
        plot_chart(lines(df,[("battery_heat_kw","Heat generation",RED)],"Pack total heat generation",ylabel="kW"))
    if summ["battery_limit_samples"]>0:
        st.info(f'{summ["battery_limit_samples"]} samples hit a battery power/current/SOC/voltage constraint; these are simulated model limits.')
    battery_analysis(df, cfg)
    with st.expander("Unit 2 equations and cell limitations"):
        st.latex(r"V_{cell}=OCV(SOC)-V_{RC}-I_{cell}R_0")
        st.latex(r"\dot{V}_{RC}=-\frac{V_{RC}}{R_1C_1}+\frac{I_{cell}}{C_1},\qquad\dot{SOC}=-\frac{I_{cell}}{3600 Q_{Ah}}")
        st.latex(r"C_{th}\dot{T}=I_{cell}^{2}R_0+\frac{V_{RC}^{2}}{R_1}-\frac{T-T_{amb}}{R_{th}}")
        st.write("The real Invicto cell supplier, OCV/HPPC curves and BMS thresholds are not published; the representative Toyota Ni-MH cell is used.")
    check_notice()

# SCREEN 4
elif page==PAGES[3]:
    hero("Unit 3 / PMSM + inverter","Electromagnetic drive laboratory",
         "Classroom PMSM d–q current/voltage model, voltage-limited torque–speed envelope, approximate SiC switch losses and short-window SPWM/SVPWM waveforms.",
         ["151 kW PEAK REFERENCE","330 N·m PEAK REFERENCE","d–q","SPWM / SVPWM"])
    metric_row([("Max modeled torque",f'{summ["peak_motor_torque_nm"]:.1f} N·m',None),
                ("Max mission motor power",f'{summ["peak_motor_kw"]:.1f} kW',None),
                ("Inverter energy loss",f'{summ["inverter_losses_kwh"]*1000:.1f} Wh',None),
                ("Motor energy loss",f'{summ["motor_losses_kwh"]*1000:.1f} Wh',None)])
    a,b=st.columns(2)
    with a:
        plot_chart(envelope_chart(env,df))
        plot_chart(lines(df,[("motor_torque_req_nm","Requested",GRAY),("motor_torque_nm","Modelled feasible",TEAL)],"Demand vs delivered motor torque",ylabel="N·m"))
    with b:
        plot_chart(lines(df,[("motor_id_a","i_d",PURPLE),("motor_iq_a","i_q",AMBER)],"d–q current trajectory",ylabel="A"))
        plot_chart(lines(df,[("inverter_conduction_kw","Conduction",BLUE),("inverter_switching_kw","Switching",RED)],"Inverter loss components",ylabel="kW"))
    motor_analysis(df, cfg)
    subsection("High-resolution switching lab • short time window")
    pa,pb,pc=st.columns(3)
    method=pa.selectbox("Modulation",["SPWM","SVPWM"],index=0 if cfg["inverter"]["modulation"]=="SPWM" else 1)
    mi=pb.slider("Modulation index",0.10,1.15,float(cfg["inverter"]["modulation_index"]),0.05)
    carrier=pc.select_slider("Carrier frequency (Hz)",options=[2000,4000,6000,8000,10000,12000,16000],value=min([2000,4000,6000,8000,10000,12000,16000],key=lambda x:abs(x-cfg["inverter"]["switching_frequency_hz"])))
    pwm=pwm_lab(cfg,method,mi,carrier)
    plot_chart(pwm_chart(pwm))
    c1,c2=st.columns(2)
    c1.metric("Fundamental line voltage (RMS)",f'{pwm["fundamental_vrms"]:.1f} V')
    c2.metric("Switched-waveform spectral THD",f'{pwm["thd_full_spectrum"]*100:.1f}%')
    st.caption("PWM is a reconstructed short switching waveform; the motor's actual Invicto switching strategy, device type and internal parameters are not public here. The displayed THD includes carrier harmonics and depends on sample/window selection.")
    pwm_comparison(cfg, pwm, mi, carrier)
    with st.expander("Unit 3 equations"):
        st.latex(r"T_e=\tfrac32p\,[\psi_f i_q+(L_d-L_q)i_di_q]")
        st.latex(r"v_d=R_si_d-\omega_eL_qi_q,\qquad v_q=R_si_q+\omega_e(L_di_d+\psi_f)")
        st.latex(r"V_{phase,peak}\leq V_{dc}/\sqrt{3}\ \text{for linear SVPWM}")
    check_notice()

# SCREEN 5
elif page==PAGES[4]:
    hero("Integrated model / Series hybrid","The power flow, connected",
         "The engine-generator supplies part of the DC demand; the HV battery covers transients or absorbs regeneration. Simulated voltage and current limits feed back into feasibility checks.",
         ["GENERATOR → DC LINK","BATTERY ↔ DC LINK","INVERTER → PMSM","ENERGY ACCOUNTING"])
    metric_row([("Generator electricity",f'{summ["generator_electric_kwh"]:.3f} kWh',"Not fuel energy"),
                ("Battery discharged",f'{summ["battery_discharge_kwh"]:.3f} kWh',None),
                ("Battery charging",f'{summ["battery_charge_kwh"]:.3f} kWh',None),
                ("Unmet traction time",f'{summ["unmet_power_seconds"]} s',"Speed request unproven if >0")])
    playback_panel()
    a,b=st.columns(2)
    with a:
        plot_chart(lines(df,[("electrical_demand_kw","DC demand",GRAY),("generator_power_kw","Engine → MG1",AMBER),("battery_power_kw","Battery",TEAL)],"DC-bus power dispatch",ylabel="kW",height=390))
        plot_chart(lines(df,[("motor_mech_kw","Motor mechanical",BLUE),("motor_ac_kw","Motor AC",PURPLE),("electrical_demand_kw","DC total",TEAL)],"Electrical conversion chain",ylabel="kW"))
    with b:
        plot_chart(lines(df,[("power_shortage_kw","Unmet demand",RED)],"Power shortfall and feasibility",ylabel="kW",height=390))
        plot_chart(lines(df,[("generator_power_kw","Engine → MG1",AMBER),("battery_power_kw","Battery",TEAL)],"Energy-source split: positive discharge, negative recharge",ylabel="kW"))
    energy_budget(df, cfg["sim"]["dt_s"])
    st.markdown("**Simulation constraint summary**")
    st.dataframe(pd.DataFrame([{"Power-limited time (s)":summ["unmet_power_seconds"],
        "Power shortfall (kWh)":round(summ["unmet_electric_energy_kwh"],4)+0.0,
        "Generator electric output (kWh)":summ["generator_electric_kwh"],
        "DC energy balance residual (kWh)":round(summ["energy_balance_residual_kwh"],4)+0.0}]),hide_index=True,width="stretch")
    st.warning("The dashboard tracks a commanded speed cycle. When generator, motor or battery limits prevent the requested power, it flags the interval rather than claiming actual road-speed tracking. Petrol fuel consumption cannot be inferred without a calibrated engine-generator fuel map.")
    check_notice()

# SCREEN 6
elif page==PAGES[5]:
    hero("Experiment controls / traceability","Model configuration",
         "Reference Mode keeps our T19 nominal project values. Experiment Mode unlocks engineering variables, with original values and provenance recorded for comparison.",
         ["BASELINE + EXPERIMENT","UNIT-WISE INPUTS","OPTIONAL CSV / XLSX / JSON","PROVENANCE"])
    if "configuration_mode_control" not in st.session_state:
        st.session_state.configuration_mode_control=st.session_state.cfg_mode
    mode=st.radio("Select configuration mode",["Reference mode","Experiment mode"],horizontal=True,key="configuration_mode_control")
    st.session_state.cfg_mode=mode
    if mode=="Reference mode" and cfg!=BASELINE:
        run_simulation(default_config())
        st.session_state.baseline_result=None
        st.session_state.form_revision+=1
        st.rerun()
    if mode=="Reference mode":
        st.info("Reference mode displays the baseline; editing controls is disabled. Switch to Experiment mode for changes.")
    disabled=(mode=="Reference mode")
    if notice:=st.session_state.pop("config_notice",None):
        st.success(notice)
    revision=st.session_state.form_revision
    with st.form("config_form"):
        tabs=st.tabs(["Unit 1 — Vehicle","Unit 2 — Battery","Unit 3 — Motor","Unit 3 — Inverter","Hybrid Controller"])
        updates={}
        spec={
            "vehicle":[("mass_kg","Vehicle mass (kg)",800.,2800.,1.),("cd","Drag coefficient Cd",.15,.7,.01),
               ("frontal_area_m2","Frontal area (m²)",1.5,4.,.01),("crr","Rolling resistance Crr",.004,.035,.001),
               ("wheel_radius_m","Wheel effective radius (m)",.25,.5,.001),("gear_ratio","Reduction gear ratio",4.,14.,.1),
               ("transmission_efficiency","Transmission efficiency",.5,1.,.01),("regeneration_fraction","Regen fraction",0.,1.,.05),
               ("auxiliary_power_w","Auxiliary demand (W)",0.,2500.,50.),("road_grade_pct","Road grade (%)",-18.,25.,.5),
               ("wind_mps","Headwind (+) / tailwind (−) m/s",-15.,20.,.5)],
            "battery":[("ns","Number of series cells",100.,220.,1.),("np","Parallel cell strings",1.,4.,1.),
               ("cell_capacity_ah","Cell capacity (Ah)",3.,7.,.1),("r0_ohm","R0 per cell (Ω)",.001,.030,.0005),
               ("r1_ohm","R1 per cell (Ω)",.0005,.025,.0005),("c1_f","RC capacitance (F)",1000.,16000.,100.),
               ("initial_soc","Initial SOC fraction",.21,.79,.01),("min_soc","BMS minimum SOC fraction",.05,.45,.01),
               ("max_soc","BMS maximum SOC fraction",.65,.95,.01),
               ("max_discharge_a_per_cell","Cell discharge current limit (A)",10.,250.,1.),
               ("max_charge_a_per_cell","Cell charge current limit (A)",5.,250.,1.),
               ("ambient_c","Ambient temperature (°C)",-10.,48.,.5),
               ("thermal_resistance_k_w","Cell thermal Rth (K/W)",.05,1.5,.01),
               ("temp_derate_start_c","Temperature derating start (°C)",30.,50.,.5),
               ("max_temp_c","Maximum temperature (°C)",45.,70.,.5)],
            "motor":[("peak_power_kw","Motor rated peak power (kW)",60.,180.,1.),
               ("peak_torque_nm","Peak torque reference (N·m)",160.,500.,1.),
               ("max_rpm","RPM ceiling",3000.,18000.,100.),
               ("pole_pairs","Pole pairs",2.,10.,1.),
               ("flux_wb","Permanent magnet flux (Wb)",.02,.15,.001),
               ("ld_h","d-axis inductance (H)",.00005,.002,.00001),
               ("lq_h","q-axis inductance (H)",.00005,.002,.00001),
               ("rs_ohm","Stator phase resistance (Ω)",.002,.12,.001),
               ("max_phase_peak_a","Phase current peak ceiling (A)",150.,1100.,10.)],
            "inverter":[("switching_frequency_hz","Switching frequency (Hz)",2000.,20000.,500.),
               ("mosfet_rds_on_ohm","Device on-resistance (Ω)",.0005,.03,.0001),
               ("esw_ref_j","Turn-on/off reference event energy (J)",.0005,.015,.0005),
               ("erec_ref_j","Recovery event energy (J)",.0001,.008,.0001),
               ("modulation_index","Modulation index",.2,1.15,.05)],
            "generator":[("max_power_kw","Generator electric power ceiling (kW)",20.,190.,1.),
               ("load_share","Generator fraction of positive DC demand",0.,1.,.01),
               ("soc_target","Charge-sustaining SOC target",.30,.75,.01),
               ("soc_feedback_kw_per_soc","SOC feedback (kW per SOC unit)",0.,120.,1.),
               ("ramp_kw_per_s","Generator ramp rate (kW/s)",1.,120.,1.)],
        }
        sections=["vehicle","battery","motor","inverter","generator"]
        for tab,section in zip(tabs,sections):
            with tab:
                ps={}
                cc=st.columns(2)
                for j,(field,label,lo,hi,step) in enumerate(spec[section]):
                    current=float(cfg[section][field]);current=float(np.clip(current,lo,hi))
                    with cc[j%2]:
                        if field in ["ns","np","pole_pairs"]:
                            val=st.number_input(label,min_value=int(lo),max_value=int(hi),value=int(current),step=int(step),disabled=disabled,key=f"param_{section}_{field}_{revision}")
                        else:
                            val=st.number_input(label,min_value=float(lo),max_value=float(hi),value=float(current),step=float(step),disabled=disabled,key=f"param_{section}_{field}_{revision}",format="%.6f" if step<.001 else "%.3f")
                    ps[field]=val
                if section=="inverter":
                    ps["modulation"]=st.selectbox("PWM mode for averaged voltage limit",["SVPWM","SPWM"],index=0 if cfg["inverter"]["modulation"]=="SVPWM" else 1,disabled=disabled,key=f"param_inverter_modulation_{revision}")
                updates[section]=ps
        submit=st.form_submit_button("Apply parameters and rerun simulation",type="primary",disabled=disabled)
    if submit:
        try:
            next_cfg=merge_config(cfg,updates)
            validate_config(next_cfg)
            previous=deepcopy(st.session_state.summary)
            run_simulation(next_cfg)
            st.session_state.baseline_result=previous
            st.session_state.config_notice="Updated parameters and recalculated the active drive cycle."
            st.rerun()
        except Exception as exc:st.error(f"Invalid configuration: {exc}")
    subsection("Optional standardized parameter imports")
    st.caption("Import files with columns section, parameter, value (CSV or .xlsx), or a nested JSON config. Raw Unit 1/2/3 coursework workbook layouts are preserved in baseline provenance, but are not automatically interchangeable with this input schema.")
    uploaded=st.file_uploader("Optional input override: CSV, XLSX or JSON",type=["csv","xlsx","json"],key="parameter_import")
    if uploaded and disabled:
        st.info("Switch to Experiment mode to apply this import.")
    if uploaded and not disabled and st.button("Import values and recalculate"):
        try:
            if uploaded.name.lower().endswith(".json"):
                patch=json.loads(uploaded.getvalue().decode("utf-8"))
            elif uploaded.name.lower().endswith(".xlsx"):
                tab=pd.read_excel(io.BytesIO(uploaded.getvalue()))
                patch={}
                for _,r in tab.iterrows(): patch.setdefault(str(r["section"]).strip(),{})[str(r["parameter"]).strip()]=r["value"]
            else:
                tab=pd.read_csv(io.BytesIO(uploaded.getvalue()))
                patch={}
                for _,r in tab.iterrows(): patch.setdefault(str(r["section"]).strip(),{})[str(r["parameter"]).strip()]=r["value"]
            next_cfg=merge_config(cfg,patch);validate_config(next_cfg)
            previous=deepcopy(st.session_state.summary)
            run_simulation(next_cfg)
            st.session_state.baseline_result=previous
            st.session_state.form_revision+=1
            st.session_state.config_notice="Imported parameters and recalculated the active drive cycle."
            st.rerun()
        except Exception as exc:st.error(f"Could not read input: {exc}")
    st.download_button("↓ Download input CSV template",pd.read_csv(ROOT/"data"/"T19_Parameter_Import_Template.csv").to_csv(index=False).encode(),"T19_Parameter_Import_Template.csv",mime="text/csv")
    st.download_button("↓ Download full current JSON configuration",json.dumps(cfg,indent=2).encode(),"T19_model_configuration.json",mime="application/json")
    input_changes(cfg)
    subsection("Parameter provenance register")
    st.dataframe(ref_dataframe(display=True),hide_index=True,width="stretch",height=375)
    st.caption("OEM values are reference specifications only. Experimental changes produce a hypothetical vehicle and must not be described as actual Invicto measurements.")

# SCREEN 7
elif page==PAGES[6]:
    hero("Academic validation / Faculty demo","Evidence, comparisons & exports",
         "Unit 1/2/3 coursework references against the Python model; coherent energy-flow checks, before/after comparisons, downloadable data and a guided faculty walkthrough.",
         ["ACADEMIC CROSS-CHECK","CSV / EXCEL","7-SCREEN TOUR","OFFLINE EXPORT"])
    subsection("Unit-wise academic comparison")
    comp=comparisons()
    st.dataframe(comp,hide_index=True,width="stretch",
        column_config={"Coursework baseline":st.column_config.NumberColumn(format="%.3f"),
                       "Python model":st.column_config.NumberColumn(format="%.3f"),
                       "Difference (%)":st.column_config.NumberColumn(format="%+.2f")})
    if summ["cycle"].startswith("MIDC"):
        plot_chart(comparison_chart(["Unit 1 MIDC","Unit 3 MIDC"],[153.1,153.1],[summ["electrical_equivalent_Wh_km"]]*2))
    else:
        st.info("For a direct MIDC-to-MIDC course comparison, run the MIDC — T19 workbook cycle. Other cycles are still analyzed but not compared against MIDC as like-for-like results.")
    if st.session_state.baseline_result:
        b=st.session_state.baseline_result
        st.markdown("**Before vs after the most recent configuration change**")
        keys=["electrical_equivalent_Wh_km","final_soc_pct","peak_wheel_kw","max_battery_temp_c","inverter_losses_kwh","generator_electric_kwh"]
        st.dataframe(pd.DataFrame([{"Metric":k.replace('_',' '),"Before":b.get(k),"After":summ.get(k),"Difference":summ.get(k,0)-b.get(k,0)} for k in keys]),hide_index=True,width="stretch")
    compare_cycles(cfg)
    st.markdown("**Model verification checks**")
    st.dataframe(pd.DataFrame([{"Check":"Energy dispatch residual (sources − load)","Value":summ["energy_balance_residual_kwh"],"Unit":"kWh","Assessment":"Net of surplus and shortfall"},
        {"Check":"Unmet positive demand","Value":summ["unmet_electric_energy_kwh"],"Unit":"kWh","Assessment":"Must be disclosed if > 0"},
        {"Check":"SOC inside configured limits","Value":float(((df.battery_soc_pct>=100*cfg["battery"]["min_soc"]-1e-6)&(df.battery_soc_pct<=100*cfg["battery"]["max_soc"]+1e-6)).all()),"Unit":"1=true","Assessment":"Coulomb counting with limits"},
        {"Check":"Motor torque peak at or below reference","Value":float((df.motor_torque_nm.abs()<=cfg["motor"]["peak_torque_nm"]+1e-3).all()),"Unit":"1=true","Assessment":"Voltage/current envelope constrained"}]),hide_index=True,width="stretch")
    st.info("These comparisons verify consistency with selected coursework assumptions; they are not experimental validation of the real vehicle. The Unit 2 MATLAB time-series outputs were not provided as measurement data, so no artificial voltage/SOC match is claimed.")
    subsection("Export simulation evidence")
    xa,xb,xc=st.columns(3)
    xa.download_button("↓ Time-series CSV",df.to_csv(index=False).encode(),"T19_Integrated_Simulation.csv",mime="text/csv",width="stretch")
    xb.download_button("↓ Excel report (.xlsx)",make_excel_bytes(),"T19_Digital_Twin_Academic_Results.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",width="stretch")
    xc.download_button("↓ Summary + inputs JSON",json.dumps({"summary":summ,"configuration":cfg,"references":COURSEWORK_REFERENCES},indent=2).encode(),"T19_Digital_Twin_Summary.json",mime="application/json",width="stretch")
    subsection("Guided presentation / faculty demonstration")
    steps=[
      ("Project context","Explain the Toyota Hybrid System II power split. The engine drives the wheels directly and through MG1; MG2 adds or recovers torque. Clearly identify simulation-based assumptions."),
      ("Unit 1 — Vehicle dynamics","Show imported MIDC, reconstructed WLTC and grade scenarios. Identify aero/rolling/acceleration forces and wheel-power demand."),
      ("Unit 2 — Battery","Explain the 1P168S representative Ni-MH pack, OCV–SOC interpolation, R0/R1/C1, SOC, voltage sag and heat. Do not imply the Invicto uses this exact cell."),
      ("Unit 3 — PMSM & inverter","Show the 83.73 kW, 206 N·m MG2 reference, d–q surrogate, torque envelope, losses and a short SPWM/SVPWM comparison."),
      ("Integrated powertrain","Replay acceleration and braking. Show engine electrical-path output, battery assistance, regeneration and power-limit warnings."),
      ("Academic comparison","Compare Python electrical-equivalent MIDC values with 153.1 and 153.1 Wh/km coursework references. Explain any changed assumptions."),
      ("Conclusions and limitations","Export CSV/Excel. Note reconstructed WLTC trace, lack of an Invicto engine map, simulated (not measured) motor/pack parameters and absence of real CAN telemetry."),
    ]
    st.progress((st.session_state.guide_step+1)/len(steps))
    step_i=st.session_state.guide_step
    h,txt=steps[step_i]
    st.markdown(f'<div class="glass-card"><div class="eyebrow">DEMONSTRATION STEP {step_i+1} / {len(steps)}</div><h3>{h}</h3><p class="note">{txt}</p></div>',unsafe_allow_html=True)
    aa,bb=st.columns(2)
    if aa.button("← Previous step",disabled=step_i==0,width="stretch"):st.session_state.guide_step=max(0,step_i-1);st.rerun()
    if bb.button("Next step →",disabled=step_i==len(steps)-1,width="stretch",type="primary"):st.session_state.guide_step=min(len(steps)-1,step_i+1);st.rerun()
    with st.expander("Project sources and explicit assumptions"):
        st.write("Maruti NEXA Invicto brochure:",REFERENCES["oem"])
        st.write("Representative Toyota Ni-MH pack data (NREL):",REFERENCES["cell"])
        st.write("WLTC general phase description:",REFERENCES["wltc"])
        st.write("Toyota Bharat Hycross hybrid page:",REFERENCES["gen3"])
        st.dataframe(ref_dataframe(display=True).iloc[:35],width="stretch",hide_index=True)
    check_notice()

st.markdown('<div class="glass-nav-line note" style="text-align:center;margin-top:20px">TEAM T19 · 23EEE361 · EDUCATIONAL SIMULATION · Local simulation · No Invicto CAN connection</div>',unsafe_allow_html=True)
