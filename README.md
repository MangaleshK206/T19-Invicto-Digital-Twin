# TEAM T19 · MARUTI SUZUKI INVICTO STRONG HYBRID · DIGITAL TWIN

23EEE361 · Python/Streamlit · 7 screens · offline simulation and interactive 3D cutaway.
(Units 1–3 of Team T19).

## Start
Python 3.11 or 3.12. Windows: double-click `start_windows.bat`. Other systems:
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m streamlit run app.py --server.address=127.0.0.1
```
Open http://127.0.0.1:8501. The app runs offline once installed. Tests: `python -m pytest tests` (21 pass).

## Limitations
We dont have any 3D resources for Maruti suzuki invicto, so we use 3D model of innovo hycross, which is identical to Maruti suzuki invicto. 
Simulation only, no vehicle CAN or ECU data. The power-split gear is not modelled; the engine's electrical path is a rule-based surrogate. The inverter loss values are illustrative (13_Losses not completed). The motor speed rating (6600 rpm) is below what a 170 km/h top speed needs, so the Highway scenario is flagged power-limited. Comparing with the Excel values is academic verification, not validation.

## Sources
NEXA Invicto brochure · Toyota Bharat Hycross page (168-cell Ni-MH) · NREL Prius pack data · Gierczynski et al., Energies 17(19):4796 (2024) · dieselnet WLTP cycle (reconstructed trace).
