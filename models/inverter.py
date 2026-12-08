"""Unit 3: lumped conduction / switching losses + short high-resolution PWM lab."""
import numpy as np


def inverter_point(ac_power_w,phase_peak_a,vdc,cfg):
    p=cfg["inverter"]
    i=float(abs(phase_peak_a))
    # Average of 3 legs: 2 switches conducting about half the cycle each.
    irms=i/np.sqrt(2)
    p_cond=3*p["mosfet_rds_on_ohm"]*irms**2*0.62 + 3*p["diode_drop_v"]*i*0.035
    p_sw=6*p["switching_frequency_hz"]*p["esw_ref_j"]*(i/max(p["reference_current_a"],1e-5))*vdc/max(p["reference_voltage_v"],1e-5)
    p_recovery=6*p["switching_frequency_hz"]*p["erec_ref_j"]*(i/max(p["reference_current_a"],1e-5))*vdc/max(p["reference_voltage_v"],1e-5)
    loss=p_cond+p_sw+p_recovery
    dc=ac_power_w+loss if ac_power_w>=0 else min(0,ac_power_w+loss)
    eff=abs(ac_power_w)/max(abs(ac_power_w)+loss,1e-9) if abs(ac_power_w)>1 else 0
    return {"ac_power_w":ac_power_w,"dc_power_w":dc,
        "inv_conduction_loss_w":p_cond,"inv_switching_loss_w":p_sw+p_recovery,
        "inv_loss_w":loss,"inv_efficiency":eff}


def pwm_lab(cfg, method="SVPWM",mod_index=None,carrier_hz=None,fundamental_hz=50.0,cycles=1,samples=8000):
    """Switching waveform illustration, not OEM inverter telemetry."""
    p=cfg["inverter"]
    vdc=cfg["battery"]["ns"]*cfg["battery"]["cell_nominal_v"]
    m=float(mod_index if mod_index is not None else p["modulation_index"])
    fs=float(carrier_hz if carrier_hz is not None else p["switching_frequency_hz"])
    t=np.linspace(0,cycles/fundamental_hz,samples,endpoint=False)
    th=2*np.pi*fundamental_hz*t
    a=np.sin(th);b=np.sin(th-2*np.pi/3);c=np.sin(th+2*np.pi/3)
    if method=="SVPWM":
        zero=-0.5*(np.maximum.reduce([a,b,c])+np.minimum.reduce([a,b,c]))
        a,b,c=a+zero,b+zero,c+zero
    aa=m*a;bb=m*b;cc=m*c
    carrier=2*np.abs(2*((fs*t)%1)-1)-1
    sa=(aa>=carrier).astype(float);sb=(bb>=carrier).astype(float);sc=(cc>=carrier).astype(float)
    vab=(sa-sb)*vdc
    # Per-cycle FFT: fundamental at bin 'cycles'; THD includes switching components.
    F=np.abs(np.fft.rfft(vab))/len(vab)*2
    harm=F[int(cycles)]
    thd=np.sqrt(np.sum(F[2*int(cycles):]**2))/max(harm,1e-9)
    return {"time_s":t,"carrier":carrier,"reference_a":aa,"reference_b":bb,
        "phase_a_switch":sa,"phase_b_switch":sb,"vab_v":vab,
        "fundamental_vpeak":harm,"fundamental_vrms":harm/np.sqrt(2),
        "thd_full_spectrum":thd,"method":method}
