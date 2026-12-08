"""T19 Invicto model inputs. 'source' metadata is deliberately explicit. † = assumption or similar-vehicle value."""
from copy import deepcopy

BASELINE = {
    "vehicle": {
        "mass_kg": 1785.0, "cd": 0.28, "frontal_area_m2": 2.65,
        "crr": 0.012, "air_density": 1.20, "gravity": 9.81,
        "wheel_radius_m": 0.3449, "gear_ratio": 8.49,
        "transmission_efficiency": 0.95, "auxiliary_power_w": 300.0,
        "regeneration_fraction": 0.50, "rotational_mass_factor": 1.0,
        "road_grade_pct": 0.0, "wind_mps": 0.0,
    },
    "battery": {
        "ns": 168, "np": 1, "cell_capacity_ah": 6.5,
        "cell_nominal_v": 1.2, "cell_mass_kg": 0.1733,
        "cell_v_min": 1.0, "cell_v_max": 1.45,
        "max_discharge_a_per_cell": 188.0, "max_charge_a_per_cell": 188.0,
        "r0_ohm": 0.0019, "r1_ohm": 0.0010, "c1_f": 6000.0,
        "thermal_resistance_k_w": 0.25, "heat_capacity_j_kgk": 950.0,
        "initial_soc": 0.60, "min_soc": 0.40, "max_soc": 0.80,
        "ambient_c": 25.0, "initial_temp_c": 25.0,
        "temp_derate_start_c": 40.0, "max_temp_c": 55.0,
    },
    "motor": {
        "type": "PMSM (similar Toyota IPM †)", "peak_power_kw": 83.73,
        "peak_torque_nm": 206.0, "max_rpm": 6600.0,
        "pole_pairs": 4, "flux_wb": 0.0752, "ld_h": 0.000617,
        "lq_h": 0.001221, "rs_ohm": 0.0436,
        "max_phase_peak_a": 695.0, "iron_loss_at_max_rpm_w": 1750.0,
        "mechanical_loss_fraction": 0.009,
    },
    "inverter": {
        "switching_frequency_hz": 10000.0, "mosfet_rds_on_ohm": 0.0009,
        "diode_drop_v": 1.2, "esw_ref_j": 0.003, "erec_ref_j": 0.001,
        "reference_current_a": 100.0, "reference_voltage_v": 400.0,
        "modulation": "SVPWM", "modulation_index": 0.90,
        "max_rms_phase_current_a": 491.0,
    },
    "generator": {
        "max_power_kw": 31.1, "load_share": 0.28,
        "soc_target": 0.60, "soc_feedback_kw_per_soc": 40.0,
        "ramp_kw_per_s": 25.0, "min_running_power_kw": 0.0,
    },
    "sim": {"dt_s": 1.0},
}

REFERENCES = {
    "oem": "https://www.nexaexperience.com/pdf-viewer?pdf=%2Fcontent%2Fdam%2Fmsil%2Fnexa%2Fin%2Fen%2Fassets%2Fcars%2Finvicto%2Fdocuments%2FNEXA-Invicto-Brochure.pdf",
    "cell": "https://nrel.gov/docs/fy05osti/38164.pdf",
    "wltc": "https://dieselnet.com/standards/cycles/wltp.php",
    "gen3": "https://www.toyotabharat.com/showroom/innova/features-specs.html",
}

SOURCE_TAGS = {
    "vehicle.mass_kg": "Brochure kerb mass 1685 kg + 100 kg load (Unit 1 test mass)",
    "vehicle.cd": "Proxy from the T15 Hycross workbook; not published for the Invicto †",
    "vehicle.frontal_area_m2": "0.8 × width × height from the brochure (Unit 1 method)",
    "vehicle.wheel_radius_m": "Calculated from 215/60 R17 tyre geometry, not dynamic rolling radius",
    "vehicle.gear_ratio": "Overall reduction from the T15 Hycross workbook (same transaxle) †",
    "vehicle.transmission_efficiency": "Unit 1 class assumption †",
    "motor.peak_power_kw": "Brochure: 83.73 kW @ 4000 rpm (MG2 traction motor)",
    "motor.peak_torque_nm": "Brochure: 206 N·m (MG2)",
    "motor.type": "Brochure: AC synchronous motor; Prius IPM data used for parameters †",
    "motor.max_rpm": "Rated speed from the T15 Hycross workbook †; below the speed a 170 km/h top speed needs",
    "motor.pole_pairs": "4th-gen Toyota Prius IPMSM, Gierczynski et al. Energies 2024 †",
    "motor.flux_wb": "4th-gen Toyota Prius IPMSM †", "motor.ld_h": "4th-gen Toyota Prius IPMSM †",
    "motor.lq_h": "4th-gen Toyota Prius IPMSM †", "motor.rs_ohm": "4th-gen Toyota Prius IPMSM †",
    "motor.max_phase_peak_a": "Unit 3 11_Inverter peak phase current at the 201.6 V pack voltage",
    "battery.ns": "Toyota page: 168-cell Ni-MH; Unit 2 gives 1P168S (28 modules × 6 cells)",
    "battery.np": "Unit 2 energy step; the power step is invalid for a power-split hybrid",
    "battery.cell_capacity_ah": "Toyota hybrid Ni-MH cell 6.5 Ah (Prius pack data); Invicto cell not published †",
    "battery.cell_nominal_v": "Ni-MH nominal 1.2 V",
    "battery.cell_mass_kg": "Derived: 1.04 kg module ÷ 6 cells †",
    "battery.max_discharge_a_per_cell": "Derived: 37.9 kW pack capability ÷ 201.6 V †",
    "battery.max_charge_a_per_cell": "Same as discharge †",
    "battery.cell_v_min": "Modelling assumption (1.0 V per cell) †",
    "battery.cell_v_max": "Study guide: 1.4–1.45 V full charge †",
    "battery.r0_ohm": "Derived: 11.4 mΩ Panasonic module ÷ 6 cells (NREL) †",
    "battery.r1_ohm": "Assumed Thevenin polarization resistance; needs HPPC data †",
    "battery.c1_f": "Assumed Thevenin RC capacitance; needs HPPC data †",
    "battery.min_soc": "T15 workbook 40–80 % usable window (0.68 kWh) †",
    "generator.max_power_kw": "0.278 × 112 kW engine: electrical path of the planetary gear (ρ = 0.385 †)",
    "generator.load_share": "Electrical-path share ρ/(1+ρ) of the planetary gear †",
    "inverter.mosfet_rds_on_ohm": "Illustrative IGBT equivalent (13_Losses not filled in); device not published †",
    "inverter.switching_frequency_hz": "Unit 3 assumed switching frequency †",
    "inverter.modulation": "Selectable academic VSI modulation method; Toyota method unverified",
}

COURSEWORK_REFERENCES = {
    "MIDC Unit 1 electrical-equivalent (Wh/km)": 153.1,
    "MIDC Unit 3 workbook (Wh/km)": 153.1,
    "Steady 80 km/h Unit 1 electrical-equivalent (kW)": 11.57,
    "Usable battery energy used in Unit 2 (kWh) †": 0.68,
    "Rebuilt pack nominal energy (kWh)": 1.3104,
    "Motor peak power (kW)": 83.73,
    "Motor peak torque (N.m)": 206.0,
}


def default_config():
    return deepcopy(BASELINE)


def merge_config(base, patch):
    """Safe limited deep update, unknown keys rejected."""
    result = deepcopy(base)
    for section, changes in patch.items():
        if section not in result or not isinstance(changes, dict):
            raise ValueError(f"Unknown config section: {section}")
        for key, value in changes.items():
            if key not in result[section]:
                raise ValueError(f"Unknown config input: {section}.{key}")
            old = result[section][key]
            if isinstance(old, (int, float)) and not isinstance(old, bool):
                value = float(value)
                if not (value == value and abs(value) < 1e12):
                    raise ValueError(f"Invalid numeric value: {section}.{key}")
            result[section][key] = value
    return result


def validate_config(cfg):
    b, v, m, inv, gen = (cfg[s] for s in ["battery", "vehicle", "motor", "inverter", "generator"])
    if b["ns"] < 1 or b["np"] < 1 or b["cell_capacity_ah"] <= 0:
        raise ValueError("Battery series, parallel and capacity values must be positive")
    if not 0 <= b["min_soc"] < b["initial_soc"] < b["max_soc"] <= 1:
        raise ValueError("SOC minimum < initial SOC < maximum SOC is required")
    if not b["cell_v_min"] < b["cell_nominal_v"] < b["cell_v_max"]:
        raise ValueError("Battery cell voltage limits are inconsistent")
    if b["max_temp_c"] <= b["temp_derate_start_c"]:
        raise ValueError("Temperature maximum must exceed derating start")
    for section, keys in [(b,["r0_ohm","r1_ohm","c1_f","thermal_resistance_k_w","heat_capacity_j_kgk","cell_mass_kg"]),
                          (v,["mass_kg","frontal_area_m2","wheel_radius_m","gear_ratio","transmission_efficiency"]),
                          (m,["peak_power_kw","peak_torque_nm","max_rpm","pole_pairs","flux_wb","max_phase_peak_a"]),
                          (inv,["switching_frequency_hz","max_rms_phase_current_a"]),
                          (gen,["max_power_kw","ramp_kw_per_s"])]:
        if any(section[k] <= 0 for k in keys):
            raise ValueError("Resistances, geometry, ratings, and positive constants must be positive")
    if not 0 < v["transmission_efficiency"] <= 1 or not 0 <= v["regeneration_fraction"] <= 1:
        raise ValueError("Check transmission efficiency and regeneration fraction")
    if not 0 <= gen["load_share"] <= 1 or gen["soc_target"] <= 0 or gen["soc_target"] >= 1:
        raise ValueError("Check generator dispatch parameters")
    if inv["modulation"] not in ("SVPWM", "SPWM"):
        raise ValueError("Unknown PWM method")
    if cfg["sim"]["dt_s"] <= 0:
        raise ValueError("Simulation timestep must be positive")
    return True
