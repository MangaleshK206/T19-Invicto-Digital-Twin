# TEAM T19 · MARUTI SUZUKI INVICTO STRONG HYBRID · DIGITAL TWIN

23EEE361 · Python/Streamlit · 7 screens · offline simulation and interactive 3D cutaway.
Adapted from Team T36's Qashqai e-POWER twin. The structure, 3D viewer and screens are kept; every input, label and reference is now the Invicto's (Units 1–3 of Team T19).

## Start
Python 3.11 or 3.12. Windows: double-click `start_windows.bat`. Other systems:
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m streamlit run app.py --server.address=127.0.0.1
```
Open http://127.0.0.1:8501. The app runs offline once installed. Tests: `python -m pytest tests` (21 pass).

## What changed from T36
| Area | T36 Qashqai | T19 Invicto |
|---|---|---|
| Vehicle | 1624 kg, Cd 0.32 | 1785 kg test mass, Cd 0.28 †, 215/60 R17, gear 8.49 † |
| Motor | 151 kW, 330 N·m | MG2 83.73 kW, 206 N·m (brochure); Prius IPM parameters † |
| Battery | 96S1P Li-ion, 2.07 kWh | 1P168S Ni-MH, 1.31 kWh rebuilt (published figures disagree) |
| Hybrid layout | Series (engine only drives a generator) | Power-split, represented by the engine electrical path (28 % of 112 kW †) |
| MIDC | T36 workbook trace | T19 Unit 3 16_MIDC trace (1181 samples) |
| References | 164.31 / 159.85 Wh/km | 153.1 Wh/km (Units 1 and 3), 80 km/h: 11.57 kW |

† = assumption or similar Toyota hybrid value, named in `models/config.py` (SOURCE_TAGS). Not published for the Invicto: usable battery energy, cell supplier, engine power alone, Cd, inverter device, motor parameters.

## Results with the defaults
MIDC: 148.1 Wh/km electrical-equivalent against 153.1 Wh/km in the workbook (−3.3 %); the surrogate engine path lets SoC fall from 60 % to 48 %, and 95 s of the cycle are flagged power-limited because the 201.6 V DC link limits the torque envelope (same finding as Unit 3).

## 3D model (read this)
The 3D shell is the **Nissan Qashqai** model supplied with T36's app, kept as a visual stand-in. It is not the Invicto body, and the engine block shows three cylinders (the Invicto has four). Credit: [2024 Nissan Qashqai Glory by Ddiaz Design](https://sketchfab.com/3d-models/2024-nissan-qashqai-glory-3d26c0e62eaa46f1bbead9f3073540b3), CC BY-NC-SA 4.0, bundled as `static/qashqai-glory.glb`; `static/qashqai-xray.glb` adds the T36 component meshes. Renderer: Google model-viewer 4.1.0 (Apache 2.0). To use an Invicto body, `tools/build_cutaway.py` must be rewritten for that model's geometry.

## Limitations
Simulation only, no vehicle CAN or ECU data. The power-split gear is not modelled; the engine's electrical path is a rule-based surrogate. The inverter loss values are illustrative (13_Losses not completed). The motor speed rating (6600 rpm) is below what a 170 km/h top speed needs, so the Highway scenario is flagged power-limited. Comparing with the Excel values is academic verification, not validation.

## Sources
NEXA Invicto brochure · Toyota Bharat Hycross page (168-cell Ni-MH) · NREL Prius pack data · Gierczynski et al., Energies 17(19):4796 (2024) · dieselnet WLTP cycle (reconstructed trace).
