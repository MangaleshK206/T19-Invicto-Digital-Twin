"""Illustrative engine electrical-path (MG1) dispatch for a power-split hybrid; not a Toyota/Maruti ECU map. The direct mechanical path is not separated."""
import numpy as np


class GeneratorController:
    def __init__(self,cfg):
        self.p=cfg["generator"]
        self.previous_power_w=0.0

    def step(self,pdc_w,soc,dt):
        p=self.p
        # Feedforward fraction of positive electrical load, plus charge sustain bias.
        charge_bias_w=p["soc_feedback_kw_per_soc"]*1000*(p["soc_target"]-soc)
        desired=max(0,p["load_share"]*max(pdc_w,0)+charge_bias_w)
        desired=min(desired,p["max_power_kw"]*1000)
        ramp=p["ramp_kw_per_s"]*1000*dt
        power=float(np.clip(desired,self.previous_power_w-ramp,self.previous_power_w+ramp))
        self.previous_power_w=power
        return power
