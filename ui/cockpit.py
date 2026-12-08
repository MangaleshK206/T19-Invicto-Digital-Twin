"""Vehicle overview layout and 3D viewer (Qashqai shell as stand-in)."""
import streamlit as st


MODEL_PAGE = (
    "https://sketchfab.com/3d-models/"
    "2024-nissan-qashqai-glory-3d26c0e62eaa46f1bbead9f3073540b3"
)
MODEL_LICENSE = "https://creativecommons.org/licenses/by-nc-sa/4.0/"


def cockpit_heading():
    st.html("""
        <section class="cockpit-heading">
            <div class="cockpit-context">TEAM T19 <span></span> POWER-SPLIT HYBRID DIGITAL TWIN</div>
            <h1>Invicto <em>Hybrid</em></h1>
            <p>Explore the vehicle in 3D and replay the simulated drive cycle.</p>
        </section>
    """)


def model_credit():
    st.caption(
        f"[2024 Nissan Qashqai Glory]({MODEL_PAGE}) by Ddiaz Design · "
        f"[CC BY-NC-SA 4.0]({MODEL_LICENSE}) · 3D shell is a Qashqai stand-in, not the Invicto body · hybrid teaching overlays by Team T19, adapted from Team T36"
    )


def telemetry(row):
    if not row.speed_request_feasible:
        state, tone = "Demand limited", "limit"
    elif row.motor_mech_kw < -0.2 and row.battery_power_kw < -0.2:
        state, tone = "Regenerative braking", "charge"
    elif row.battery_power_kw < -0.2:
        state, tone = "Battery charging", "charge"
    elif row.battery_power_kw > 0.2:
        state, tone = "Battery assist", "drive"
    elif row.speed_kmh < 1:
        state, tone = "Stationary", "idle"
    else:
        state, tone = "Cycle underway", "drive"

    st.html(f"""
        <div class="cockpit-telemetry">
            <div class="cockpit-mode cockpit-mode-{tone}"><span></span>{state}</div>
            <div class="cockpit-primary">
                <div><span>Command speed</span><strong>{row.speed_kmh:.0f}<small> km/h</small></strong></div>
                <div><span>Battery SOC</span><strong>{row.battery_soc_pct:.1f}<small>%</small></strong></div>
            </div>
            <dl class="cockpit-readouts">
                <div><dt>Engine → MG1</dt><dd>{row.generator_power_kw:.1f} kW</dd></div>
                <div><dt>Battery power</dt><dd>{row.battery_power_kw:+.1f} kW</dd></div>
                <div><dt>Pack voltage</dt><dd>{row.battery_pack_v:.1f} V</dd></div>
                <div><dt>Motor shaft</dt><dd>{row.motor_mech_kw:+.1f} kW</dd></div>
            </dl>
        </div>
    """)
