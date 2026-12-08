"""Fully offline, responsive frosted-glass visual language."""
import streamlit as st

GLASS_CSS = r"""
<style>
:root { color-scheme: dark; --glass-border: rgba(207,241,255,.14); --neon:#76edd8; --purple:#a7a1ff; --muted:#b5bfd3; }
html, body, [data-testid="stApp"] { font-family: 'Segoe UI', Inter, system-ui, sans-serif; }
[data-testid="stApp"] {
  background:
    radial-gradient(ellipse 46vw 45vh at 80% 4%,rgba(84,77,168,.25) 0,transparent 78%),
    radial-gradient(ellipse 54vw 46vh at 6% 32%,rgba(22,159,166,.17) 0,transparent 78%),
    linear-gradient(125deg,#080f1e 0%,#111b2a 48%,#080e1d 100%) !important;
  color:#eef5ff;
}
[data-testid="stAppViewContainer"]{background:transparent!important}
[data-testid="stHeader"]{background:transparent!important}
[data-testid="stSidebar"]{
 background:linear-gradient(160deg,rgba(15,25,45,.91),rgba(13,19,36,.96))!important;
 border-right:1px solid rgba(221,244,255,.11);
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { color:#d6e7f1; }
.block-container{padding-top:1.25rem!important;padding-bottom:2.4rem!important;max-width:1580px!important}
[data-testid="stVerticalBlockBorderWrapper"]{
 background:rgba(194,220,255,.045);
 border:1px solid rgba(220,242,255,.12);border-radius:21px;
 box-shadow:0 18px 44px rgba(0,0,0,.12);
 backdrop-filter:blur(18px); -webkit-backdrop-filter:blur(18px);
}
[data-testid="stMetric"]{
 background:linear-gradient(145deg,rgba(174,208,255,.10),rgba(70,100,151,.05));
 padding:14px 16px;border:1px solid var(--glass-border);border-radius:17px;
 box-shadow:inset 0 1px rgba(255,255,255,.05);
}
[data-testid="stMetricLabel"]{color:#b8c6d7!important}
[data-testid="stMetricValue"]{color:#f3faff!important}
[data-testid="stFileUploader"]{border:1px dashed rgba(111,217,204,.35);border-radius:15px;background:rgba(255,255,255,.025)}
[data-testid="stExpander"]{border-radius:16px!important;border-color:rgba(220,242,255,.13)!important;background:rgba(255,255,255,.025)}
.stButton>button[kind="primary"],.stDownloadButton>button[kind="primary"]{
 background:linear-gradient(112deg,#3dc9c0,#5888dd)!important;
 border:0!important;color:#071a25!important;font-weight:750!important;
 box-shadow:0 6px 20px rgba(31,201,190,.22);border-radius:13px!important;
}
.stButton>button,.stDownloadButton>button{border-radius:12px!important;border-color:rgba(180,233,251,.2)!important}
.stTabs [data-baseweb="tab-list"]{gap:.4rem;background:rgba(217,237,255,.045);padding:6px;border-radius:14px}
.stTabs [data-baseweb="tab"]{border-radius:11px;font-weight:600;color:#b5c9dc}
.stTabs [aria-selected="true"]{background:rgba(112,241,212,.14);color:#b8fff0}
[data-baseweb="select"] > div,[data-baseweb="input"] > div {background:rgba(22,35,53,.75)!important;border-color:rgba(209,237,255,.14)!important;}
hr{border-color:rgba(224,244,255,.1)!important}
a{color:#84f0df!important}
h1,h2,h3{letter-spacing:-.028em;color:#f7fbff!important}
h1{font-size:2.2rem!important;line-height:1.15!important}
h2{font-size:1.37rem!important;margin-bottom:.5em!important}
h3{font-size:1.1rem!important}
.glass-card{background:linear-gradient(135deg,rgba(190,227,255,.11),rgba(118,177,216,.03) 66%);border:1px solid rgba(216,242,255,.16);
  border-radius:21px;padding:20px 22px;backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);
  box-shadow:0 12px 35px rgba(2,8,20,.18), inset 0 1px 0 rgba(255,255,255,.045);}
.glass-hero{background:radial-gradient(circle at 85% 0%,rgba(108,138,232,.24),transparent 48%),
 linear-gradient(125deg,rgba(92,165,185,.17),rgba(90,83,153,.08));
 border:1px solid rgba(196,247,254,.18);border-radius:26px;padding:25px 28px;margin-bottom:15px;overflow:hidden;position:relative;
 backdrop-filter:blur(24px);-webkit-backdrop-filter:blur(24px);box-shadow:0 22px 50px rgba(0,0,0,.17);}
.glass-hero h1{font-size:2.6rem!important;margin:.2rem 0 .4rem!important}
.glass-hero p{color:#b9cadc;margin:0 0 4px;max-width:680px}
.eyebrow{font-size:.69rem;letter-spacing:.19em;text-transform:uppercase;color:#7df6dd;font-weight:750}
.pill{display:inline-block;font-size:.69rem;padding:5px 10px;border:1px solid rgba(122,246,216,.27);
  border-radius:99px;background:rgba(69,196,168,.12);color:#90f5df;font-weight:700;letter-spacing:.06em;margin:6px 5px 0 0;}
.note {color:#c0cee0;font-size:.86rem;line-height:1.7}
.section-bar{color:#a7b8cd;text-transform:uppercase;letter-spacing:.15em;font-size:.75rem;font-weight:800;padding:11px 0 8px}
.glass-nav-line{border-top:1px solid rgba(220,240,255,.1);padding-top:12px;margin-top:12px}
.stStatusWidget{visibility:hidden}
.vehicle-canvas{background:radial-gradient(ellipse at 50% 65%,rgba(36,204,185,.15),transparent 54%),
    linear-gradient(155deg,rgba(19,37,60,.54),rgba(12,22,38,.62));border:1px solid rgba(161,234,240,.13);
    border-radius:24px;position:relative;min-height:315px;overflow:hidden;padding:16px 24px;}
.vehicle-canvas svg{width:100%;height:auto;max-height:260px;display:block;margin:auto;}
.drive-wheel{animation:wheelspin 1.7s linear infinite; transform-box:fill-box;transform-origin:center}
@keyframes wheelspin{to{transform:rotate(360deg)}}
.power-moving{stroke-dasharray:7 9;animation:dashflow 1.2s linear infinite}
@keyframes dashflow{to{stroke-dashoffset:-33}}
.charge-moving{stroke-dasharray:5 8;animation:dashflow 1.2s linear infinite reverse}
.vehicle-label{font-size:12px;letter-spacing:.06em;fill:#c8e9f0;font-weight:600}
.vehicle-state{font-size:11px;fill:#89f6de;font-weight:700}
.glow-car{filter:drop-shadow(0 6px 12px rgba(34,206,183,.18))}
.vehicle-footer{display:flex;gap:12px;justify-content:center;flex-wrap:wrap;margin-top:4px;color:#aebfcb;font-size:.77rem}
.vehicle-footer b{color:#e0f4ff}
@media (max-width:900px){.glass-hero{padding:18px 15px}.glass-hero h1{font-size:1.7rem!important}.vehicle-canvas{min-height:220px;padding:9px}.block-container{padding-left:1rem!important;padding-right:1rem!important}}

.cockpit-heading{margin:6px 0 0;padding:16px 0 5px}
.cockpit-context{display:flex;align-items:center;gap:10px;font-size:.71rem;font-weight:750;letter-spacing:.17em;color:#a8bccf}
.cockpit-context span{width:20px;height:1px;background:#73ead7}
.cockpit-heading h1{font-size:clamp(2.5rem,5.2vw,4.8rem)!important;line-height:1.03!important;margin:.4rem 0 .3rem!important;font-weight:760;letter-spacing:-.055em}
.cockpit-heading h1 em{font-style:normal;color:#83f2da}
.cockpit-heading p{color:#bdcddd;margin:0;font-size:1rem}
.st-key-qashqai-playback{border-radius:19px}
.cockpit-telemetry{font-variant-numeric:tabular-nums}
.cockpit-mode{display:inline-flex;align-items:center;gap:8px;color:#afc2d2;font-size:.8rem;font-weight:650}
.cockpit-mode span{width:7px;height:7px;background:currentColor;border-radius:50%}
.cockpit-mode-drive{color:#95edd7}
.cockpit-mode-charge{color:#c9b6ff}
.cockpit-mode-limit{color:#ffbdac}
.cockpit-primary{display:grid;grid-template-columns:1fr 1fr;gap:.55rem;margin:1rem 0 .65rem}
.cockpit-primary>div{min-width:0;border-bottom:1px solid #35485e;padding-bottom:.6rem}
.cockpit-primary span{display:block;font-size:.78rem;color:#bdcdde;margin-bottom:4px}
.cockpit-primary strong{display:block;white-space:nowrap;font-size:clamp(1.2rem,2.4vw,2.35rem);font-weight:700;line-height:1.1;letter-spacing:-.035em;color:#f0fcff}
.cockpit-primary small{font-size:.8rem;color:#9dc2d0;letter-spacing:normal}
.cockpit-readouts{margin:0}
.cockpit-readouts div{display:flex;justify-content:space-between;gap:8px;border-bottom:1px solid rgba(180,213,239,.13);padding:.42rem 0;font-size:.84rem}
.cockpit-readouts dt{color:#b6c9dc}
.cockpit-readouts dd{margin:0;color:#edfaff;font-weight:650;white-space:nowrap}
@media (max-width:780px){
 .cockpit-heading{padding-top:4px}
 .cockpit-context{font-size:.63rem;letter-spacing:.13em}
 .cockpit-primary strong{font-size:1.75rem}
}
@media (prefers-reduced-motion:reduce){.drive-wheel,.power-moving,.charge-moving{animation:none}}
</style>
"""


def apply_theme():
    st.markdown(GLASS_CSS,unsafe_allow_html=True)


def hero(section,title,subtitle,tags=()):
    tags_html=' '.join(f'<span class="pill">{tag}</span>' for tag in tags)
    st.markdown(f'<div class="glass-hero"><div class="eyebrow">{section}</div><h1>{title}</h1><p>{subtitle}</p>{tags_html}</div>',unsafe_allow_html=True)


def note(text):
    st.markdown(f'<div class="glass-card note">{text}</div>',unsafe_allow_html=True)
