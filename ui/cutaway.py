"""Live component inspector for the engineering cutaway (Qashqai shell as stand-in)."""
from pathlib import Path
from math import tau

import streamlit as st


ROOT = Path(__file__).resolve().parent
PARTS = {
    "battery": ("HV battery", "Stores energy and supports the DC link during transient demand."),
    "motor": ("Traction motor", "MG2 drives the wheels and recovers energy under braking. MG1 (generator) is represented inside the same electric drive housing."),
    "inverter": ("Traction inverter", "Converts DC power to three-phase AC and incurs switching and conduction losses."),
    "engine": ("Petrol engine", "Drives the wheels directly and turns MG1 through the planetary gear; the coupling shown stands for that path."),
}
buttons = "".join(
    f'<button type="button" class="part" data-part="{key}" aria-pressed="false">{label}</button>'
    for key, (label, _) in PARTS.items()
)
hotspots = "".join(
    f'<button type="button" slot="hotspot-{key}" class="pin" data-part="{key}" '
    f'data-position="0m 0m 0m" data-normal="0m 1m 0m" aria-label="{label}" aria-pressed="false">{key.capitalize()}</button>'
    for key, (label, _) in PARTS.items()
)
HTML = f"""
<section class="lab" aria-label="Engineering cutaway">
  <header><div><h2>Engineering cutaway</h2><p>Watch the drive cycle or select a part to see its live readings.</p></div></header>
  <div class="engine-bar">
    <div class="engine-readout" role="status">
      <span class="engine-name">Petrol engine</span>
      <strong class="engine-state"></strong>
      <span class="engine-since"></span>
    </div>
    <button type="button" data-camera="shaft" disabled>Zoom to shaft</button>
  </div>
  <div class="viewport" hidden>
    <model-viewer alt="Translucent car shell (Qashqai stand-in) showing the petrol engine beside the electric drive unit, plus the inverter and battery" camera-controls
       touch-action="pan-y" shadow-intensity="0.52" exposure="1.14" field-of-view="37deg" interaction-prompt="none">{hotspots}
      <span slot="hotspot-shaft" class="shaft-pin" data-position="0m 0m 0m" data-normal="0m 1m 0m"><span>Shaft</span></span>
    </model-viewer>
    <div class="camera-actions" hidden>
      <button type="button" data-orbit aria-pressed="true">Auto orbit</button>
      <button type="button" data-camera="home">Reset view</button>
      <button type="button" data-camera="top">Top view</button>
      <button type="button" data-camera="focus">Focus on part</button>
      <button type="button" data-xray>Show solid body</button>
    </div>
  </div>
  <dl class="power-paths" aria-label="Power flow">
    <div data-flow="generator"><dt>Engine supply → DC bus</dt><dd></dd></div>
    <div data-flow="battery"><dt>Battery → DC bus</dt><dd></dd></div>
    <div data-flow="motor"><dt>Inverter → motor</dt><dd></dd></div>
  </dl>
  <nav aria-label="Hybrid components">{buttons}</nav>
  <section class="inspection">
    <h3></h3><p class="description"></p><dl></dl>
  </section>
  <p class="message" role="status"></p>
</section>
"""

_CUTAWAY = st.components.v2.component(
    "qashqai_cutaway",
    html=HTML,
    css=(ROOT / "cutaway.css").read_text(encoding="utf-8-sig"),
    js=(ROOT / "cutaway.js").read_text(encoding="utf-8-sig"),
)


def cutaway_view(row, cfg, playing, *, engine_state):
    active, since_s = engine_state
    battery_data = [
        ("State of charge", f"{row.battery_soc_pct:.2f}%"),
        ("Pack voltage", f"{row.battery_pack_v:.1f} V"),
        ("Pack current", f"{row.battery_current_a:+.1f} A"),
        ("Cell temperature", f"{row.battery_temp_c:.2f} °C"),
    ]
    motor_data = [
        ("Shaft speed", f"{row.motor_rpm:,.0f} rpm"),
        ("Requested torque", f"{row.motor_torque_req_nm:+.1f} N·m"),
        ("Modeled torque", f"{row.motor_torque_nm:+.1f} N·m"),
        ("Shaft power", f"{row.motor_mech_kw:+.2f} kW"),
    ]
    inverter_data = [
        ("Modulation", cfg["inverter"]["modulation"]),
        ("Phase voltage", f"{row.motor_voltage_peak_v:.1f} V peak"),
        ("Conduction loss", f"{row.inverter_conduction_kw * 1000:.1f} W"),
        ("Switching loss", f"{row.inverter_switching_kw * 1000:.1f} W"),
    ]
    engine_data = [
        ("Engine", "2.0 L four-cylinder Atkinson petrol (3D block is illustrative)"),
        ("Mechanical coupling", "Driving wheels and MG1" if active else "Stopped"),
        ("Engine electrical-path output", f"{row.generator_power_kw:.2f} kW"),
        ("DC demand", f"{row.electrical_demand_kw:+.2f} kW"),
        ("DC shortfall", f"{row.power_shortage_kw:.2f} kW"),
        ("Modeled ramp limit", f'{cfg["generator"]["ramp_kw_per_s"]:g} kW/s'),
    ]
    measurements = {
        "battery": battery_data,
        "motor": motor_data,
        "inverter": inverter_data,
        "engine": engine_data,
    }
    _CUTAWAY(
        key="qashqai_cutaway_lab",
        data={
            "parts": {
                key: {"label": label, "description": description, "values": measurements[key]}
                for key, (label, description) in PARTS.items()
            },
            "playing": bool(playing),
            "engine": {"on": active, "since": f"Since T+{since_s:.1f} s"},
            "wheel_rps": float(row.speed_kmh / 3.6 / (tau * cfg["vehicle"]["wheel_radius_m"])),
            "power": {
                "generator": float(row.generator_power_kw),
                "battery": float(row.battery_power_kw),
                "motor": float(row.motor_ac_kw),
            },
        },
    )
