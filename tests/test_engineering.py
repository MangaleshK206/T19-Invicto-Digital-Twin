"""Numerical checks for the worked examples and engineering comparisons."""
import numpy as np
import pytest

from models.config import COURSEWORK_REFERENCES, default_config
from models.drive_cycles import CYCLE_CHOICES, get_cycle
from models.engineering import dc_energy_trace, pwm_spectrum, steady_state
from models.inverter import pwm_lab
from models.simulation import simulate


@pytest.fixture(scope="module")
def mission():
    cfg = default_config()
    label = CYCLE_CHOICES[1]
    cycle, origin = get_cycle(label)
    data, summary, _ = simulate(cycle, cfg, label, origin)
    return cfg, data, summary


def test_steady_state_80_kmh_agrees_with_workbook():
    sample = steady_state(default_config(), 0, 80)
    assert sample["wheel_power_w"] == pytest.approx(sample["f_total_n"] * 80 / 3.6)
    reference = COURSEWORK_REFERENCES["Steady 80 km/h Unit 1 electrical-equivalent (kW)"]
    assert sample["electrical_kw"] == pytest.approx(reference, abs=0.01)


def test_battery_breakdown_uses_same_sample_for_all_voltage_terms(mission):
    cfg, data, _ = mission
    pack = cfg["battery"]
    cell_current = data.battery_current_a / pack["np"]
    r0 = pack["r0_ohm"] * (1 + 0.012 * abs(data.battery_temp_c - 25))
    terminal_v = data.battery_ocv_cell_v - data.battery_polarization_v - cell_current * r0
    np.testing.assert_allclose(data.battery_cell_v, terminal_v)
    np.testing.assert_allclose(data.battery_pack_v, terminal_v * pack["ns"])
    assert (data.battery_current_a <= data.battery_discharge_limit_a + 1e-8).all()
    assert (data.battery_current_a >= -data.battery_charge_limit_a - 1e-8).all()


def test_dc_budget_reconciles_with_the_mission_summary(mission):
    cfg, data, summary = mission
    energy = dc_energy_trace(data, cfg["sim"]["dt_s"])
    assert energy.iloc[0].drop("time_s").eq(0).all()
    end = energy.iloc[-1]
    assert end.generator == pytest.approx(summary["generator_electric_kwh"])
    assert end.discharge == pytest.approx(summary["battery_discharge_kwh"])
    assert end.charge == pytest.approx(summary["battery_charge_kwh"])
    assert end.shortfall == pytest.approx(summary["unmet_electric_energy_kwh"])
    assert end.surplus - end.shortfall == pytest.approx(summary["energy_balance_residual_kwh"])


@pytest.mark.parametrize("method", ["SPWM", "SVPWM"])
def test_pwm_spectrum_reports_the_correct_fundamental_rms(method):
    pwm = pwm_lab(default_config(), method, 0.9, 10000)
    frequency, rms = pwm_spectrum(pwm)
    assert frequency[1] == pytest.approx(50)
    assert rms[1] == pytest.approx(pwm["fundamental_vrms"])
