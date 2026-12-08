"""Offline SVG vehicle illustration and animated hybrid power flow."""
import html
import streamlit as st


def vehicle_visual(speed=0,soc=65,generator_kw=0,battery_kw=0,motor_kw=0,regen=False,animate=True):
    running=bool(speed>1)
    wheel_class='drive-wheel' if running and animate else ''
    engine_on=generator_kw>0.4
    power_class='power-moving' if animate and engine_on else ''
    battery_class='charge-moving' if animate and regen else ('power-moving' if animate and battery_kw>0 else '')
    engine_color='#63e8d1' if engine_on else '#5a7086'
    battery_color='#7ca4ff' if battery_kw>=0 else '#b6a4ff'
    brake_text='REGEN ACTIVE' if regen else ('BATTERY ASSIST' if battery_kw>0.2 else 'ENGINE DRIVE')
    svg=f'''
    <div class="vehicle-canvas">
    <svg viewBox="0 0 850 290" role="img" aria-label="Stylized Invicto power-split hybrid component and energy flow diagram">
      <defs>
        <linearGradient id="carpaint" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#d0e9fb"/><stop offset=".35" stop-color="#7faac5"/><stop offset=".7" stop-color="#50768e"/><stop offset="1" stop-color="#25384c"/></linearGradient>
        <linearGradient id="glass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#203f57"/><stop offset="1" stop-color="#3f7e91"/></linearGradient>
        <linearGradient id="floor" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#2b596e" stop-opacity=".45"/><stop offset="1" stop-color="#0a1b2c" stop-opacity="0"/></linearGradient>
      </defs>
      <ellipse cx="435" cy="227" rx="334" ry="20" fill="#49e4d6" opacity=".12"/>
      <path d="M67 197L91 149Q100 132 155 132H195L260 91Q288 73 339 72L548 75Q594 81 630 128L701 144Q752 151 774 182L788 201L784 219H66L59 205Z" fill="url(#carpaint)" stroke="#d9eff9" stroke-opacity=".45" stroke-width="2" class="glow-car"/>
      <path d="M226 133L271 96Q296 82 337 82L413 82L414 133Z" fill="url(#glass)" stroke="#c9efff" stroke-opacity=".35" stroke-width="2"/>
      <path d="M428 82L540 84Q577 89 606 130L431 133Z" fill="url(#glass)" stroke="#c9efff" stroke-opacity=".35" stroke-width="2"/>
      <path d="M420 85V130M215 148H694" stroke="#daecfa" stroke-opacity=".38" stroke-width="2"/>
      <path d="M92 164L125 166L113 176L81 175Z" fill="#e5fff3"/><path d="M736 175L773 185L781 200L735 196Z" fill="#ffb18a"/>
      <rect x="462" y="145" rx="4" width="35" height="4" fill="#e8f7fa" opacity=".68"/>
      <path d="M80 214H764" stroke="#9ed0dd" opacity=".8" stroke-width="3"/>
      <g class="{wheel_class}"><circle cx="207" cy="217" r="48" fill="#07111e" stroke="#304b60" stroke-width="6"/><circle cx="207" cy="217" r="28" fill="#263f52" stroke="#e4fbff" stroke-width="3"/><path d="M179 217H235M207 189V245M187 197L227 237M227 197L187 237" stroke="#9ac2d5" stroke-width="4"/><circle cx="207" cy="217" r="8" fill="#d9eef5"/></g>
      <g class="{wheel_class}"><circle cx="667" cy="217" r="48" fill="#07111e" stroke="#304b60" stroke-width="6"/><circle cx="667" cy="217" r="28" fill="#263f52" stroke="#e4fbff" stroke-width="3"/><path d="M639 217H695M667 189V245M647 197L687 237M687 197L647 237" stroke="#9ac2d5" stroke-width="4"/><circle cx="667" cy="217" r="8" fill="#d9eef5"/></g>
      <rect x="110" y="145" width="135" height="51" rx="12" fill="#132d3e" stroke="{engine_color}" stroke-width="2"/>
      <text x="177" y="166" class="vehicle-label" text-anchor="middle">ENGINE</text><text x="177" y="182" class="vehicle-state" text-anchor="middle">{generator_kw:.1f} kW MG1</text>
      <rect x="332" y="150" width="154" height="50" rx="10" fill="#101f37" stroke="{battery_color}" stroke-width="2"/>
      <text x="409" y="170" class="vehicle-label" text-anchor="middle">HV BATTERY</text><text x="409" y="186" class="vehicle-state" text-anchor="middle">SOC {soc:.1f}%</text>
      <rect x="550" y="149" width="131" height="51" rx="12" fill="#0b3040" stroke="#68d7ef" stroke-width="2"/>
      <text x="615" y="168" class="vehicle-label" text-anchor="middle">INVERTER</text><text x="615" y="183" class="vehicle-state" text-anchor="middle">PMSM MOTOR</text>
      <path d="M245 173H324" stroke="{engine_color}" stroke-width="3" opacity=".65"/>
      <path d="M245 173H324" stroke="#6df5d9" stroke-width="4" class="{power_class}"/>
      <path d="M486 174H544" stroke="{battery_color}" stroke-width="3" opacity=".7"/>
      <path d="M486 174H544" stroke="{battery_color}" stroke-width="4" class="{battery_class}"/>
      <path d="M615 200V216H667" stroke="#69e3f4" fill="none" stroke-width="3" opacity=".6"/>
      <text x="427" y="30" font-family="Segoe UI,sans-serif" font-size="13" letter-spacing="3" text-anchor="middle" fill="#9ee7e0">POWER-SPLIT HYBRID · THS II</text>
      <text x="427" y="50" font-family="Segoe UI,sans-serif" font-size="11" text-anchor="middle" fill="#a5b8c9">Engine and MG2 both drive the wheels • MG1 supplies the electrical path</text>
      <text x="427" y="275" font-family="Segoe UI,sans-serif" font-size="11" text-anchor="middle" fill="#90dfda">{html.escape(brake_text)}</text>
    </svg>
    <div class="vehicle-footer"><span>COMMAND SPEED <b>{speed:.1f} km/h</b></span><span>BATTERY <b>{battery_kw:+.2f} kW</b></span><span>MOTOR <b>{motor_kw:+.2f} kW</b></span></div>
    </div>
    '''
    st.markdown(svg,unsafe_allow_html=True)
