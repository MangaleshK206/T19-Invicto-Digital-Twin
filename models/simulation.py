"""Coupled vehicle/motor/inverter/generator/battery mission simulation."""
import numpy as np
import pandas as pd
from .battery import BatteryECM
from .hybrid import GeneratorController
from .vehicle import road_load,electric_equivalent_power
from .motor import make_envelope,rpm_from_speed,operating_point
from .inverter import inverter_point
from .drive_cycles import resample
from .config import validate_config


def _with_numeric_derivative(x,dt):
    return np.gradient(x,dt)


def simulate(cycle,cfg,cycle_label="Custom cycle",origin="User/imported"):
    validate_config(cfg)
    dt=cfg["sim"]["dt_s"]
    cycle=resample(cycle,dt)
    t=cycle.time_s.to_numpy()
    if len(t) < 2:
        raise ValueError("Drive cycle is too short for the simulation timestep")
    speeds=cycle.speed_kmh.to_numpy()
    vmps=speeds/3.6
    acc=_with_numeric_derivative(vmps,dt)
    b=BatteryECM(cfg)
    g=GeneratorController(cfg)
    # Voltage envelope precomputed at nominal; actual DC voltage margins also checked in operating_point.
    envelope=make_envelope(cfg)
    rows=[]
    last_vdc=cfg["battery"]["ns"]*cfg["battery"]["cell_nominal_v"]
    for k in range(len(t)):
        v=float(vmps[k]); a=float(acc[k]); ti=float(t[k])
        # Scenario-grade override: UI can explicitly set continuous grade.
        scenario_grade=(6.0 if cycle_label == "Hill climb" else (-6.0 if cycle_label == "Downhill regeneration" else 0.0))
        effective_grade=cfg["vehicle"]["road_grade_pct"]+scenario_grade
        veh=road_load(v,a,cfg,grade_pct=effective_grade)
        rpm=rpm_from_speed(v,cfg)
        t_wheel=float(veh["wheel_torque_nm"])
        eta=cfg["vehicle"]["transmission_efficiency"]
        Treq=t_wheel/(cfg["vehicle"]["gear_ratio"]*(eta if t_wheel>=0 else 1/max(eta,1e-6)))
        # For deceleration, only selected share is electrically recovered, friction braking covers remainder.
        if Treq<0: Treq*=cfg["vehicle"]["regeneration_fraction"]
        motor=operating_point(Treq,rpm,last_vdc,cfg,envelope)
        inv=inverter_point(motor["motor_ac_w"],motor["phase_peak_a"],last_vdc,cfg)
        dc_req=inv["dc_power_w"]+cfg["vehicle"]["auxiliary_power_w"]
        gen_power=g.step(dc_req,b.soc,dt)
        batt=b.step(dc_req-gen_power,dt,update_state=(k<len(t)-1))
        last_vdc=max(1.0,batt["pack_v"])
        effective_dc=gen_power+batt["battery_delivered_w"]
        shortage=max(0,dc_req-effective_dc)
        # The driver power request must be checked; if unmet, speed trace is commanded, not achieved.
        elec_feasible=(shortage<=2 and not motor["torque_limited"])
        requested_wheel=veh["wheel_power_w"]
        rows.append({
            "time_s":ti,"speed_kmh":float(speeds[k]),"speed_mps":v,"acceleration_mps2":a,
            **veh,"road_grade_pct":effective_grade,
            "electric_equivalent_w":electric_equivalent_power(requested_wheel,cfg),
            "motor_rpm":rpm,"motor_torque_req_nm":Treq,"motor_torque_nm":motor["torque_nm"],
            "motor_id_a":motor["id_a"],"motor_iq_a":motor["iq_a"],
            "motor_phase_peak_a":motor["phase_peak_a"],
            "motor_voltage_peak_v":motor["phase_voltage_peak_v"],
            "motor_voltage_limit_v":motor["phase_voltage_limit_v"],
            "motor_mech_kw":motor["motor_mech_w"]/1000,
            "motor_ac_kw":motor["motor_ac_w"]/1000,
            "motor_loss_kw":motor["motor_loss_w"]/1000,
            "torque_limited":motor["torque_limited"],
            "inverter_loss_kw":inv["inv_loss_w"]/1000,
            "inverter_conduction_kw":inv["inv_conduction_loss_w"]/1000,
            "inverter_switching_kw":inv["inv_switching_loss_w"]/1000,
            "inverter_efficiency":inv["inv_efficiency"],
            "electrical_demand_kw":dc_req/1000,
            "generator_power_kw":gen_power/1000,
            "battery_power_req_kw":batt["battery_req_w"]/1000,
            "battery_power_kw":batt["battery_delivered_w"]/1000,
            "battery_unmet_kw":batt["battery_unmet_w"]/1000,
            "power_shortage_kw":shortage/1000,
            "battery_soc_pct":batt["soc"]*100,
            "battery_pack_v":batt["pack_v"],
            "battery_cell_v":batt["cell_v"],
            "battery_ocv_cell_v":batt["ocv_cell_v"],
            "battery_polarization_v":batt["vpol_v"],
            "battery_current_a":batt["battery_current_a"],
            "battery_charge_limit_a":batt["charge_limit_a"],
            "battery_discharge_limit_a":batt["discharge_limit_a"],
            "battery_temp_c":batt["temp_c"],
            "battery_heat_kw":batt["battery_heat_w"]/1000,
            "battery_limit":batt["battery_limited"],
            "thermal_derating":batt["thermal_derating"],
            "speed_request_feasible":elec_feasible,
        })
    df=pd.DataFrame(rows)
    # Integrate interval values using left samples, not the final endpoint.
    interval=dt/3600
    distance_km=float(np.trapezoid(vmps,t)/1000)
    eq_Wh=float(df.electric_equivalent_w.iloc[:-1].sum()*interval)
    gen_Wh=float(df.generator_power_kw.iloc[:-1].sum()*1000*interval)
    batt_dis_Wh=float(np.maximum(0,df.battery_power_kw.iloc[:-1]).sum()*1000*interval)
    batt_chg_Wh=float(np.maximum(0,-df.battery_power_kw.iloc[:-1]).sum()*1000*interval)
    mech_Wh=float(np.maximum(0,df.wheel_power_w.iloc[:-1]).sum()*interval)
    net_dc_Wh=float(df.electrical_demand_kw.iloc[:-1].sum()*1000*interval)
    inv_loss_Wh=float(df.inverter_loss_kw.iloc[:-1].sum()*1000*interval)
    motor_loss_Wh=float(df.motor_loss_kw.iloc[:-1].sum()*1000*interval)
    balance_residual_Wh=float((df.generator_power_kw.iloc[:-1]+df.battery_power_kw.iloc[:-1]-df.electrical_demand_kw.iloc[:-1]).sum()*1000*interval)
    summary={
        "cycle":cycle_label,"cycle_source":origin,
        "duration_s":float(t[-1]-t[0]),"distance_km":distance_km,
        "peak_speed_kmh":float(df.speed_kmh.max()),
        "peak_wheel_kw":float(df.wheel_power_w.max()/1000),
        "peak_motor_kw":float(np.maximum(0,df.motor_mech_kw).max()),
        "peak_motor_torque_nm":float(df.motor_torque_nm.max()),
        "peak_battery_discharge_kw":float(df.battery_power_kw.max()),
        "peak_battery_charge_kw":float(-df.battery_power_kw.min()),
        "electrical_equivalent_Wh_km":eq_Wh/max(distance_km,1e-6),
        "electrical_equivalent_wh":eq_Wh,
        "generator_electric_kwh":gen_Wh/1000,
        "battery_discharge_kwh":batt_dis_Wh/1000,
        "battery_charge_kwh":batt_chg_Wh/1000,
        "initial_soc_pct":float(cfg["battery"]["initial_soc"]*100),
        "final_soc_pct":float(b.soc*100),
        "max_battery_temp_c":float(max(df.battery_temp_c.max(),b.temp)),
        "peak_battery_current_a":float(df.battery_current_a.max()),
        "net_dc_energy_kwh":net_dc_Wh/1000,
        "motor_losses_kwh":motor_loss_Wh/1000,
        "inverter_losses_kwh":inv_loss_Wh/1000,
        "positive_wheel_energy_kwh":mech_Wh/1000,
        "energy_balance_residual_kwh":balance_residual_Wh/1000,
        "unmet_power_seconds":int((~df.speed_request_feasible).sum()*dt),
        "unmet_electric_energy_kwh":float(df.power_shortage_kw.iloc[:-1].sum()*dt/3600),
        "battery_limit_samples":int(df.battery_limit.sum()),
        "thermal_derating_samples":int(df.thermal_derating.sum()),
    }
    return df,summary,envelope
