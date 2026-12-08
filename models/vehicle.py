"""Unit 1: road load and electrical-equivalent energy baseline."""
import numpy as np


def road_load(speed_mps, acceleration_mps2, cfg, grade_pct=None):
    p = cfg["vehicle"]
    v = float(max(0, speed_mps))
    grade = p["road_grade_pct"] if grade_pct is None else float(grade_pct)
    theta = np.arctan(grade / 100)
    relative = v + p["wind_mps"]
    f_aero = 0.5*p["air_density"]*p["cd"]*p["frontal_area_m2"]*relative*abs(relative)
    f_roll = p["crr"]*p["mass_kg"]*p["gravity"]*np.cos(theta) if v > 1e-4 else 0
    f_grade = p["mass_kg"]*p["gravity"]*np.sin(theta)
    f_acc = p["mass_kg"]*p["rotational_mass_factor"]*acceleration_mps2
    f_total = f_aero+f_roll+f_grade+f_acc
    return {"f_aero_n":f_aero,"f_roll_n":f_roll,"f_grade_n":f_grade,"f_acc_n":f_acc,
            "f_total_n":f_total,"wheel_power_w":f_total*v,"wheel_torque_nm":f_total*p["wheel_radius_m"]}


def electric_equivalent_power(wheel_power_w, cfg):
    """Same classroom energy proxy as Unit 1, not battery-only energy measurement."""
    p = cfg["vehicle"]
    eta = p["transmission_efficiency"]*0.92*0.97  # Unit 1 motor/converter efficiencies (T19), not modelled actual
    return (max(wheel_power_w,0)/eta + min(wheel_power_w,0)*p["regeneration_fraction"]*eta + p["auxiliary_power_w"])
