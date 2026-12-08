"""Engineering calculations derived from a recorded simulation and its inputs."""
import numpy as np
import pandas as pd

from .vehicle import electric_equivalent_power, road_load


def steady_state(cfg, grade_pct, speed_kmh):
    """Evaluate zero acceleration at one speed with the active road-load assumptions."""
    speed_mps = speed_kmh / 3.6
    load = road_load(speed_mps, 0, cfg, grade_pct)
    return {
        "speed_kmh": speed_kmh,
        **load,
        "electrical_kw": electric_equivalent_power(load["wheel_power_w"], cfg) / 1000,
        "wheel_kw": load["wheel_power_w"] / 1000,
    }


def dc_energy_trace(df, dt_s):
    """Integrate signed DC-bus terms using the simulation's left-sample convention."""
    battery = df["battery_power_kw"]
    demand = df["electrical_demand_kw"]
    generator = df["generator_power_kw"]
    residual = generator + battery - demand
    powers = pd.DataFrame({
        "generator": generator,
        "discharge": battery.clip(lower=0),
        "charge": -battery.clip(upper=0),
        "demand": demand,
        "shortfall": -residual.clip(upper=0),
        "surplus": residual.clip(lower=0),
    })
    energy = powers.shift(1, fill_value=0).cumsum() * dt_s / 3600
    return energy.assign(time_s=df["time_s"])


def pwm_spectrum(pwm):
    voltage = pwm["vab_v"]
    timestep = pwm["time_s"][1] - pwm["time_s"][0]
    frequency_hz = np.fft.rfftfreq(len(voltage), d=timestep)
    rms_v = np.abs(np.fft.rfft(voltage)) * np.sqrt(2) / len(voltage)
    rms_v[0] /= np.sqrt(2)
    if len(voltage) % 2 == 0:
        rms_v[-1] /= np.sqrt(2)
    return frequency_hz, rms_v
