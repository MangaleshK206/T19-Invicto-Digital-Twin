"""Unit 2: 1RC Thevenin equivalent Ni-MH cell with thermal and safety constraints."""
import numpy as np

SOC_POINTS = np.array([0,.05,.10,.20,.30,.40,.50,.60,.70,.80,.90,1.0])
OCV_POINTS = 1.14 + 0.12 * SOC_POINTS  # Ni-MH cell OCV: assumed linear 1.14-1.26 V †


class BatteryECM:
    def __init__(self,cfg):
        self.p=cfg["battery"]
        self.soc=float(self.p["initial_soc"])
        self.temp=float(self.p["initial_temp_c"])
        self.vpol=0.0

    def step(self,p_req_w,dt,update_state=True):
        p=self.p
        z=self.soc;temp=self.temp;vpol=self.vpol
        ocv=float(np.interp(z,SOC_POINTS,OCV_POINTS))
        tf=1+0.012*abs(temp-25)
        r0=p["r0_ohm"]*tf;r1=p["r1_ohm"]*tf;c1=p["c1_f"]
        vb=ocv-self.vpol
        thermal_fac=1.0
        if temp >= p["temp_derate_start_c"]:
            thermal_fac=np.clip((p["max_temp_c"]-temp)/(p["max_temp_c"]-p["temp_derate_start_c"]),0,1)
        if temp<0: thermal_fac=0
        max_dis=p["max_discharge_a_per_cell"]*p["np"]*thermal_fac
        max_chg=p["max_charge_a_per_cell"]*p["np"]*thermal_fac
        max_dis=min(max_dis,max(0,(vb-p["cell_v_min"])/r0)*p["np"])
        max_chg=min(max_chg,max(0,(p["cell_v_max"]-vb)/r0)*p["np"])
        max_dis=min(max_dis,max(0,z-p["min_soc"])*p["cell_capacity_ah"]*3600*p["np"]/dt)
        max_chg=min(max_chg,max(0,p["max_soc"]-z)*p["cell_capacity_ah"]*3600*p["np"]/dt)
        Voc=p["ns"]*vb
        Rpack=p["ns"]*r0/p["np"]
        disc=Voc**2-4*Rpack*p_req_w
        infeasible=disc<0
        if p_req_w==0:
            ireq=0
        elif disc>=0 and Voc>0:
            ireq=2*p_req_w/(Voc+np.sqrt(disc))
        elif Voc>0:
            ireq=Voc/(2*Rpack) if p_req_w>0 else -max_chg
        else:
            ireq=0
        I=float(np.clip(ireq,-max_chg,max_dis))
        icell=I/p["np"]
        cell_v=ocv-self.vpol-icell*r0
        pack_v=p["ns"]*cell_v
        delivered=pack_v*I
        heat_per_cell=icell**2*r0+self.vpol**2/max(r1,1e-9)
        Cth=p["cell_mass_kg"]*p["heat_capacity_j_kgk"]
        soc_next=np.clip(z-icell*dt/(3600*p["cell_capacity_ah"]),p["min_soc"],p["max_soc"])
        vpol_next=self.vpol+dt*(-self.vpol/(r1*c1)+icell/c1)
        temp_next=temp+dt*(heat_per_cell-(temp-p["ambient_c"])/p["thermal_resistance_k_w"])/Cth
        if update_state:
            self.soc=float(soc_next);self.vpol=float(vpol_next);self.temp=float(temp_next)
        return {"soc":z,"temp_c":temp,"ocv_cell_v":ocv,"vpol_v":vpol,
                "pack_v":pack_v,"cell_v":cell_v,"battery_current_a":I,"battery_req_w":p_req_w,
                "battery_delivered_w":delivered,"battery_unmet_w":p_req_w-delivered,
                "battery_heat_w":heat_per_cell*p["ns"]*p["np"],
                "charge_limit_a":max_chg,"discharge_limit_a":max_dis,
                "battery_limited":abs(p_req_w-delivered)>2.0 or infeasible,
                "thermal_derating":thermal_fac<1-1e-9,
                "voltage_margin_v":min(cell_v-p["cell_v_min"],p["cell_v_max"]-cell_v)}
