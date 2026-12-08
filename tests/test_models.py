"""Academic verification checks for the T19 simulation (NOT real-vehicle validation)."""
import numpy as np
import pandas as pd
import pytest
from models.config import default_config, validate_config, merge_config
from models.drive_cycles import get_cycle, resample, validate_cycle
from models.simulation import simulate
from models.inverter import pwm_lab
from models.motor import make_envelope


def test_config_and_reference_pack():
    cfg=default_config()
    assert validate_config(cfg)
    assert cfg["battery"]["ns"]*cfg["battery"]["cell_nominal_v"] == pytest.approx(201.6)
    assert cfg["battery"]["ns"]*cfg["battery"]["np"]*cfg["battery"]["cell_capacity_ah"]*cfg["battery"]["cell_nominal_v"] == pytest.approx(1310.4)


def test_midc_source_is_workbook_extract():
    cycle,prov=get_cycle("MIDC — T19 workbook")
    assert len(cycle)==1181
    assert cycle.time_s.iloc[-1]==1180
    assert cycle.speed_kmh.max()==pytest.approx(90)
    assert "T19 Unit 3" in prov


def test_wltc_reconstruction_label_and_distance():
    cycle,prov=get_cycle("WLTC — reconstructed example")
    assert len(cycle)==1801
    dist=np.trapezoid(cycle.speed_kmh/3.6,cycle.time_s)/1000
    assert dist==pytest.approx(23.267,abs=.02)
    assert cycle.speed_kmh.max()==pytest.approx(131.3,abs=.05)
    assert "NOT official" in prov


def test_interpolation_midpoints():
    cycle=pd.DataFrame({"time_s":[0,2,4],"speed_kmh":[0,20,0]})
    r=resample(cycle,dt=1)
    assert np.allclose(r.speed_kmh,[0,10,20,10,0])


def test_input_validation_and_param_bounds():
    with pytest.raises(ValueError):
        validate_cycle(pd.DataFrame({"time_s":[0,3,2],"speed_kmh":[0,20,5]}))
    cfg=merge_config(default_config(),{"battery":{"initial_soc":.5}})
    assert cfg["battery"]["initial_soc"]==.5
    with pytest.raises(ValueError):
        merge_config(default_config(),{"fake": {"whatever":5}})


def test_midc_integrated_physics():
    cyc,prov=get_cycle("MIDC — T19 workbook")
    cfg=default_config()
    d,summ,env=simulate(cyc,cfg,"MIDC — T19 workbook",prov)
    assert 10.6 < summ["distance_km"] < 10.8
    assert 130 < summ["electrical_equivalent_Wh_km"] < 190
    assert (d.battery_soc_pct >= 100*cfg["battery"]["min_soc"]-1e-6).all()
    assert (d.battery_soc_pct <= 100*cfg["battery"]["max_soc"]+1e-6).all()
    assert np.isfinite(d.select_dtypes('number').to_numpy()).all()
    assert (d.battery_pack_v>0).all()
    assert (d.motor_torque_nm.abs()<=cfg["motor"]["peak_torque_nm"]+1e-3).all()
    assert abs(summ["electrical_equivalent_Wh_km"]-153.1)<8  # model 148.1 vs workbook 153.1 Wh/km
    assert env[:,1].max()<=cfg["motor"]["peak_torque_nm"]+1e-3


def test_hill_vs_flat_force():
    c,_=get_cycle("Hill climb")
    cfg=default_config()
    flat=merge_config(cfg,{"vehicle":{"road_grade_pct":-6}})
    _,steep,_=simulate(c,cfg,"Hill climb")
    _,flat_s,_=simulate(c,flat,"Hill climb")
    assert steep["electrical_equivalent_Wh_km"] > flat_s["electrical_equivalent_Wh_km"]


def test_generator_cap_and_tracking_failure_disclosure():
    c,_=get_cycle("Highway")
    cfg=merge_config(default_config(),{"generator":{"max_power_kw":20},"battery":{"max_discharge_a_per_cell":10}})
    d,s,_=simulate(c,cfg,"Highway")
    assert d.generator_power_kw.max()<=20.001
    assert s["unmet_power_seconds"]>0


def test_pwm_methods_return_real_waveforms():
    c=default_config()
    a=pwm_lab(c,"SPWM",.9,10000,samples=4000)
    b=pwm_lab(c,"SVPWM",.9,10000,samples=4000)
    assert len(a["time_s"])==4000
    assert np.isfinite(a["fundamental_vrms"])
    assert np.isfinite(b["thd_full_spectrum"])
    assert a["fundamental_vrms"]>0 and b["fundamental_vrms"]>0
