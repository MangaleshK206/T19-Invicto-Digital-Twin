"""Plotly charts: fully local rendering, glass-compatible dark theme."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

TEAL="#75efda";BLUE="#90b7ff";PURPLE="#b6a2ff";AMBER="#ffcc8d";RED="#ff8297";GRAY="#a3b8cc"


def style(fig,title="",xlabel="Time (s)",ylabel=None,height=340):
    fig.update_layout(
        title=dict(text=title,font=dict(size=16,color="#eefaff"),x=.01,xanchor="left"),
        font=dict(family="Segoe UI, sans-serif",color="#bad0de",size=11),
        paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(13,27,43,.28)",
        margin=dict(l=12,r=15,t=48,b=26),height=height,
        legend=dict(orientation="h",y=-.28,bgcolor="rgba(0,0,0,0)",font=dict(size=10)),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#15253b",font_color="#fff"),
    )
    fig.update_xaxes(title_text=xlabel,gridcolor="rgba(158,208,224,.085)",zerolinecolor="rgba(158,208,224,.085)",showline=False)
    fig.update_yaxes(title_text=ylabel,gridcolor="rgba(158,208,224,.085)",zerolinecolor="rgba(158,208,224,.085)",showline=False)
    return fig


def lines(df,items,title="",xlabel="Time (s)",ylabel=None,height=340,play_idx=None):
    fig=go.Figure()
    for col,label,color in items:
        fig.add_trace(go.Scatter(x=df.time_s,y=df[col],name=label,mode="lines",line=dict(color=color,width=2)))
    if play_idx is not None and 0 <= play_idx<len(df):
        fig.add_vline(x=float(df.time_s.iloc[play_idx]),line=dict(color="rgba(255,255,255,.45)",width=1,dash="dot"))
    return style(fig,title,xlabel,ylabel,height)


def envelope_chart(envelope,df=None):
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=envelope[:,0],y=envelope[:,1],mode="lines",name="Modelled maximum",line=dict(color=TEAL,width=3),fill="tozeroy",fillcolor="rgba(74,225,191,.06)"))
    if df is not None:
        fig.add_trace(go.Scatter(x=df.motor_rpm.iloc[::max(1,len(df)//240)],y=np.abs(df.motor_torque_nm.iloc[::max(1,len(df)//240)]),mode="markers",name="Cycle operating points",marker=dict(color=AMBER,size=5,opacity=.7)))
    return style(fig,"PMSM torque–speed envelope","Motor RPM","Torque (N·m)",390)


def comparison_chart(labels,ref,sim):
    fig=go.Figure()
    fig.add_trace(go.Bar(x=labels,y=ref,name="Coursework reference",marker_color=BLUE))
    fig.add_trace(go.Bar(x=labels,y=sim,name="Python result",marker_color=TEAL))
    fig.update_layout(barmode="group")
    return style(fig,"Reference vs digital-twin model","Metric","Wh/km",370)


def pwm_chart(pwm):
    n=min(len(pwm["time_s"]),1800)
    fig=make_subplots(rows=2,cols=1,shared_xaxes=True,vertical_spacing=.15,
        subplot_titles=("Reference and carrier (normalized)","Switched line-to-line voltage"))
    t=pwm["time_s"][:n]*1000
    fig.add_trace(go.Scatter(x=t,y=pwm["reference_a"][:n],name="Modulating signal",line=dict(color=TEAL,width=1.5)),row=1,col=1)
    fig.add_trace(go.Scatter(x=t,y=pwm["carrier"][:n],name="Carrier",line=dict(color=PURPLE,width=1),opacity=.6),row=1,col=1)
    fig.add_trace(go.Scatter(x=t,y=pwm["vab_v"][:n],name="Vab (switching)",line=dict(color=AMBER,width=1)),row=2,col=1)
    return style(fig,f'{pwm["method"]} — short switching-window illustration',"Time (ms)",None,480)
