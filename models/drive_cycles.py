"""Drive cycles. MIDC is from T19 Unit 3; WLTC is labelled reconstructed."""
from pathlib import Path
import io
import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"


def load_midc():
    df = pd.read_csv(DATA / "MIDC_T19_U3_1Hz.csv")
    return validate_cycle(df), "T19 Unit 3 MIDC 1-Hz coursework speed profile"


def load_wltc():
    df = pd.read_csv(DATA / "WLTC_Class3b_RECONSTRUCTED.csv")
    return validate_cycle(df), "Reconstructed WLTC Class 3b example; NOT official 1-Hz homologation trace"


def validate_cycle(df):
    names = {str(k).strip().lower():k for k in df.columns}
    if "time_s" not in names or "speed_kmh" not in names:
        raise ValueError("Drive-cycle file must have columns: time_s, speed_kmh")
    out = df[[names["time_s"], names["speed_kmh"]]].copy()
    out.columns = ["time_s", "speed_kmh"]
    out = out.apply(pd.to_numeric, errors="raise").astype(float)
    if len(out) < 3 or len(out) > 100000:
        raise ValueError("Drive cycle requires 3 to 100,000 samples")
    if not np.all(np.isfinite(out.to_numpy())):
        raise ValueError("Cycle contains NaN or infinite data")
    if out["time_s"].iloc[0] < 0 or np.any(np.diff(out["time_s"]) <= 0):
        raise ValueError("Time values must be increasing, nonnegative and unique")
    if out["speed_kmh"].min() < 0 or out["speed_kmh"].max() > 250:
        raise ValueError("Cycle speed must be between 0 and 250 km/h")
    if out["time_s"].iloc[-1] > 150000:
        raise ValueError("Uploaded cycle is longer than the safe demo limit")
    return out.reset_index(drop=True)


def parse_uploaded_cycle(file):
    return validate_cycle(pd.read_csv(io.BytesIO(file.getvalue())))


def resample(df, dt=1.0):
    """Linear interp1-equivalent resampling. Does not alter any certified cycle definition."""
    t0 = float(df.time_s.iloc[0]); t1 = float(df.time_s.iloc[-1])
    times = np.arange(t0, t1 + dt * 0.5, dt)
    times = np.minimum(times, t1)
    times = np.unique(times)
    speed = np.interp(times, df.time_s.to_numpy(), df.speed_kmh.to_numpy())
    return pd.DataFrame({"time_s": times, "speed_kmh": speed})


def generate_scenario(name, duration=900, dt=1.0, seed=36, grade_pct=0):
    """Clearly artificial teaching scenarios, never standardized test cycles."""
    t = np.arange(0, duration+dt/2, dt)
    if name == "City traffic":
        period = 76.0
        r = t % period
        v = np.where(r<10,0,np.where(r<26,(r-10)/16*42,np.where(r<44,42,np.where(r<60,(60-r)/16*42,0))))
        v *= (0.85 + .15*np.sin(2*np.pi*t/340)**2)
    elif name == "Highway":
        v = 93 + 8*np.sin(2*np.pi*t/200) + 5*np.sin(2*np.pi*t/67)
        v = np.minimum(v, 115)
        v *= np.minimum(1,t/45)
        v *= np.minimum(1,(duration-t)/35)
    elif name == "Hill climb":
        v = 55 + 10*np.sin(2*np.pi*t/260)
        v *= np.minimum(1,t/30)
        v *= np.minimum(1,(duration-t)/30)
    elif name == "Downhill regeneration":
        v = 75 + 10*np.sin(2*np.pi*t/130)
        v *= np.minimum(1,t/25)
        v *= np.minimum(1,(duration-t)/35)
    else:
        raise ValueError(f"Unsupported scenario {name}")
    return pd.DataFrame({"time_s": t,"speed_kmh":np.maximum(0,v)})


def get_cycle(label, uploaded=None):
    if label == "MIDC — T19 workbook": return load_midc()
    if label == "WLTC — reconstructed example": return load_wltc()
    if label == "Custom CSV":
        if uploaded is None: raise ValueError("Please upload a time_s,speed_kmh CSV")
        return parse_uploaded_cycle(uploaded),"User-supplied speed cycle (not assumed homologated)"
    if label in ("City traffic","Highway","Hill climb","Downhill regeneration"):
        return generate_scenario(label), "Synthetic educational driving scenario"
    raise ValueError("Unknown cycle")


CYCLE_CHOICES = ["MIDC — T19 workbook", "WLTC — reconstructed example", "City traffic", "Highway", "Hill climb", "Downhill regeneration", "Custom CSV"]
