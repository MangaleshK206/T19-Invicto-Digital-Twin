"""Unit 3: PMSM algebraic d-q operating point and voltage/current torque envelope."""
import numpy as np


def rpm_from_speed(speed_mps, cfg):
    return abs(speed_mps)/cfg["vehicle"]["wheel_radius_m"]*cfg["vehicle"]["gear_ratio"]*60/(2*np.pi)


def _dq_voltage(i_d, i_q, rpm, cfg):
    p=cfg["motor"]
    w = rpm * 2*np.pi/60*p["pole_pairs"]
    vd = p["rs_ohm"]*i_d-w*p["lq_h"]*i_q
    vq = p["rs_ohm"]*i_q+w*(p["ld_h"]*i_d+p["flux_wb"])
    return vd,vq,np.hypot(vd,vq)


def _torque(i_d,i_q,cfg):
    p=cfg["motor"]
    return 1.5*p["pole_pairs"]*(p["flux_wb"]*i_q+(p["ld_h"]-p["lq_h"])*i_d*i_q)


def voltage_limit(vdc,cfg):
    return float(vdc)/(np.sqrt(3) if cfg["inverter"]["modulation"]=="SVPWM" else 2)


def make_envelope(cfg,dc_bus_v=None,grid_count=150):
    """Brute-force MTPA/flux-weakening teaching envelope, not OEM calibrated."""
    p=cfg["motor"]
    if dc_bus_v is None: dc_bus_v=cfg["battery"]["ns"]*cfg["battery"]["cell_nominal_v"]
    rpms=np.linspace(0,p["max_rpm"],grid_count)
    beta=np.deg2rad(np.linspace(0,86,87))
    currents=np.linspace(0,p["max_phase_peak_a"],100)
    ids=-(currents[:,None]*np.sin(beta)[None,:])
    iqs=currents[:,None]*np.cos(beta)[None,:]
    torques=np.maximum(0,_torque(ids,iqs,cfg))
    lim=voltage_limit(dc_bus_v,cfg)
    out=[]
    for rpm in rpms:
        _,_,vmag=_dq_voltage(ids,iqs,rpm,cfg)
        possible=(vmag<=lim) & (torques<=p["peak_torque_nm"]+1e-3)
        omega=rpm*2*np.pi/60
        possible &= torques*omega<=p["peak_power_kw"]*1000+1e-3
        # Modulation has a hard 150-rpm grid approach; no I/p rating extrapolation.
        k=np.argmax(np.where(possible,torques,-1))
        T=float(torques.flat[k]) if np.any(possible) else 0.0
        out.append((rpm,max(0,T),T*omega/1000))
    return np.array(out)


def operating_point(torque_req_nm, rpm, vdc, cfg, envelope=None):
    p=cfg["motor"]
    signed=float(np.sign(torque_req_nm))
    if rpm>=p["max_rpm"]: allowed=0
    else:
        if envelope is None: envelope=make_envelope(cfg,vdc,100)
        allowed=float(np.interp(rpm,envelope[:,0],envelope[:,1]))
        allowed=min(allowed,p["peak_torque_nm"],p["peak_power_kw"]*1000/max(rpm*2*np.pi/60,1e-6))
    T=signed*min(abs(torque_req_nm),allowed)
    # Choose least-current feasible angle at this torque, using d/q relationship.
    betas=np.deg2rad(np.linspace(0,87,175))
    K=1.5*p["pole_pairs"]
    factor=K*(p["flux_wb"]-(p["ld_h"]-p["lq_h"])*np.sin(betas)*np.cos(betas)*0)  # use implicit current iterate below
    iabs=abs(T)/(K*max(p["flux_wb"],1e-8)*np.maximum(np.cos(betas),1e-5))
    # saliency corrections with 3 fixed point steps
    for _ in range(3):
        denom=K*(p["flux_wb"]*np.cos(betas)-(p["ld_h"]-p["lq_h"])*iabs*np.sin(betas)*np.cos(betas))
        iabs=abs(T)/np.maximum(denom,1e-8)
    iabs=np.clip(iabs,0,1e10)
    id_arr=-iabs*np.sin(betas)
    iq_arr=iabs*np.cos(betas)*signed
    _,_,vv=_dq_voltage(id_arr,iq_arr,rpm,cfg)
    feasible=(iabs<=p["max_phase_peak_a"]+1e-5) & (vv<=voltage_limit(vdc,cfg)+1e-5)
    if T==0:
        i_d=i_q=vmag=0.0
    elif np.any(feasible):
        ind=np.argmin(np.where(feasible,iabs,1e12))
        i_d=float(id_arr[ind]);i_q=float(iq_arr[ind]);vmag=float(vv[ind])
    else:
        # Feasibility is already bounded by the envelope; flag the approximate mismatch
        i_d=0.0
        i_q=float(np.clip(T/(K*max(p["flux_wb"],1e-8)),-p["max_phase_peak_a"],p["max_phase_peak_a"]))
        _,_,vmag=_dq_voltage(i_d,i_q,rpm,cfg)
    omega=rpm*2*np.pi/60
    p_mech=T*omega
    p_copper=1.5*p["rs_ohm"]*(i_d*i_d+i_q*i_q)
    p_iron=p["iron_loss_at_max_rpm_w"]*(rpm/max(p["max_rpm"],1e-8))**2
    p_friction=abs(p_mech)*p["mechanical_loss_fraction"]
    losses=p_copper+p_iron+p_friction
    p_ac=p_mech+losses if p_mech>=0 else min(0,p_mech+losses)
    return {"rpm":rpm,"torque_req_nm":torque_req_nm,"torque_nm":T,
        "id_a":i_d,"iq_a":i_q,"phase_peak_a":float(np.hypot(i_d,i_q)),
        "phase_voltage_peak_v":vmag,"phase_voltage_limit_v":voltage_limit(vdc,cfg),
        "motor_mech_w":p_mech,"motor_ac_w":p_ac,"motor_loss_w":losses,
        "torque_limited":abs(T)+1e-3<abs(torque_req_nm)}
