import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from faostat_data import load_data, COUNTRIES

# ── FAO Brand Colors ──────────────────────────────────────────────────────────
FAO_CYAN   = "#009FDA"
FAO_DARK   = "#003F7D"
FAO_LIGHT  = "#5BC4F5"
FAO_GRAY   = "#F4F8FB"
FAO_BORDER = "#D0E8F5"
FAO_RED    = "#E8392A"
FAO_AMBER  = "#F5A623"
FAO_GREEN  = "#27AE60"
FAO_TEXT   = "#1A2B3C"
FAO_MUTED  = "#6B8299"

st.set_page_config(
    page_title="AgriWatch | FAO Food Security Intelligence",
    page_icon="🌾", layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@300;400;600;700&family=Source+Serif+4:wght@400;600&display=swap');
html, body, [class*="css"] {{ font-family:'Source Sans 3',sans-serif; color:{FAO_TEXT}; background:{FAO_GRAY}; }}

section[data-testid="stSidebar"] {{ background:{FAO_DARK} !important; border-right:3px solid {FAO_CYAN}; }}
section[data-testid="stSidebar"] * {{ color:#E0F4FF !important; }}
section[data-testid="stSidebar"] hr {{ border-color:rgba(0,159,218,0.3) !important; }}

.hero-banner {{
    background:linear-gradient(135deg,{FAO_DARK} 0%,#005A9E 50%,{FAO_CYAN} 100%);
    border-radius:14px; padding:2rem 2.5rem; margin-bottom:1.2rem; position:relative; overflow:hidden;
}}
.hero-badge {{ display:inline-block; background:rgba(0,159,218,0.3); border:1px solid rgba(0,159,218,0.6);
    color:#A8DFFF; font-size:0.68rem; font-weight:700; letter-spacing:0.1em;
    padding:0.2rem 0.7rem; border-radius:20px; margin-bottom:0.7rem; text-transform:uppercase; }}
.hero-title {{ font-family:'Source Serif 4',serif; font-size:2.1rem; font-weight:600; color:white; margin:0 0 0.3rem 0; }}
.hero-sub   {{ font-size:0.92rem; color:rgba(255,255,255,0.7); margin:0; font-weight:300; }}

.kpi-card {{ background:white; border-radius:12px; padding:1.1rem 1.3rem;
    border-top:4px solid {FAO_CYAN}; box-shadow:0 2px 12px rgba(0,63,125,0.08); }}
.kpi-card.d {{ border-top-color:{FAO_RED}; }}
.kpi-card.w {{ border-top-color:{FAO_AMBER}; }}
.kpi-card.s {{ border-top-color:{FAO_GREEN}; }}
.kpi-label {{ font-size:0.7rem; color:{FAO_MUTED}; text-transform:uppercase; letter-spacing:0.06em; margin-bottom:0.35rem; }}
.kpi-value {{ font-size:1.9rem; font-weight:700; color:{FAO_DARK}; line-height:1; }}
.kpi-value.d {{ color:{FAO_RED}; }} .kpi-value.w {{ color:{FAO_AMBER}; }} .kpi-value.s {{ color:{FAO_GREEN}; }}
.kpi-sub   {{ font-size:0.75rem; color:{FAO_MUTED}; margin-top:0.25rem; }}

.sec-hdr {{ display:flex; align-items:flex-start; gap:0.6rem; margin:1.6rem 0 0.7rem 0; }}
.sec-dot {{ width:10px; height:10px; background:{FAO_CYAN}; border-radius:50%; flex-shrink:0; margin-top:5px; }}
.sec-title {{ font-family:'Source Serif 4',serif; font-size:1.15rem; font-weight:600; color:{FAO_DARK}; margin:0; }}
.sec-desc  {{ font-size:0.8rem; color:{FAO_MUTED}; margin:0.1rem 0 0 0; }}

.insight-box {{ background:linear-gradient(135deg,#EBF7FF,#F0FAFF);
    border:1px solid {FAO_BORDER}; border-left:4px solid {FAO_CYAN};
    border-radius:10px; padding:1.1rem 1.4rem; margin-top:0.8rem; }}
.insight-tag {{ display:inline-block; background:{FAO_CYAN}; color:white;
    font-size:0.67rem; font-weight:700; letter-spacing:0.1em;
    padding:0.18rem 0.6rem; border-radius:20px; margin-bottom:0.5rem; text-transform:uppercase; }}
.insight-text {{ color:{FAO_DARK}; font-size:0.91rem; line-height:1.65; margin:0; }}

.src-bar {{ background:white; border:1px solid {FAO_BORDER}; border-radius:8px;
    padding:0.5rem 1rem; font-size:0.77rem; color:{FAO_MUTED}; margin-bottom:1.1rem; }}

.footer {{ margin-top:2.5rem; padding:1.1rem; background:white; border-radius:10px;
    border:1px solid {FAO_BORDER}; font-size:0.75rem; color:{FAO_MUTED};
    text-align:center; line-height:1.7; }}
.footer strong {{ color:{FAO_DARK}; }}

#MainMenu, footer {{ visibility:hidden; }}
.block-container {{ padding-top:1.5rem; }}
</style>
""", unsafe_allow_html=True)

# ── Helpers ───────────────────────────────────────────────────────────────────
REGIONS = sorted(set(v[2] for v in COUNTRIES.values()))

def intervention_type(row):
    un, y = row["Undernourishment (%)"], row["Cereal Yield (kg/ha)"]
    if un > 20 and y < 2500: return "Production + Access"
    if un > 20 and y >= 2500: return "Market Access"
    if un <= 20 and y < 2500: return "Productivity"
    return "Resilience"

def priority_cls(un):
    if un > 25: return "d"
    if un > 10: return "w"
    return "s"

def generate_insight(row):
    un, y, vol, country = row["Undernourishment (%)"], row["Cereal Yield (kg/ha)"], row["Food Price Volatility"], row["Country"]
    if un > 35:
        c = "faces a critical food security crisis"
        a = "Emergency digital early-warning systems and direct smallholder advisory tools are the highest-impact intervention."
    elif un > 20:
        c = "has a significant undernourishment challenge"
        a = "Digital extension services and mobile-based market access platforms could have measurable impact at scale."
    elif un > 10:
        c = "shows moderate food insecurity"
        a = "Price stabilization through digital market intelligence and supply chain transparency are the key levers."
    else:
        c = "is relatively food secure"
        a = "Climate resilience and precision agriculture tools should be the priority to protect current gains."
    yn = (f"Cereal yields of {y:,.0f} kg/ha sit below regional potential — precision input advisory tools could close this gap."
          if y < 3000 else f"Strong cereal yields ({y:,.0f} kg/ha) suggest production is not the binding constraint.")
    return f"{country} {c}, with {un:.1f}% of the population undernourished. {yn} {a}"

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"""
    <div style='text-align:center;padding:0.5rem 0 1rem 0;'>
      <div style='font-size:2rem'>🌾</div>
      <div style='font-family:"Source Serif 4",serif;font-size:1.25rem;font-weight:600;color:white;'>AgriWatch</div>
      <div style='font-size:0.7rem;color:rgba(255,255,255,0.45);letter-spacing:0.06em;'>FAO DIGITAL AGRICULTURE</div>
    </div>""", unsafe_allow_html=True)
    st.divider()
    selected_region = st.selectbox("🌍 Region", ["All Regions"] + REGIONS)
    selected_indicator = st.selectbox("📊 Indicator",
        ["Undernourishment (%)", "Cereal Yield (kg/ha)", "Food Price Volatility", "Food Security Score"])
    st.divider()
    crisis_only = st.checkbox("Crisis countries only (>25% undernourished)", False)
    st.divider()
    st.markdown("""<div style='font-size:0.71rem;color:rgba(255,255,255,0.4);line-height:1.7;'>
    <strong style='color:rgba(255,255,255,0.65)'>Data Sources</strong><br>
    FAOSTAT API · World Bank<br>FAO estimates 2022–2024<br><br>
    <strong style='color:rgba(255,255,255,0.65)'>Author</strong><br>
    Nahom Melkamu Worku<br>Economics & Data Science<br>University of Cassino<br><br>
    <em style='color:rgba(0,159,218,0.8)'>WFF Science & Innovation<br>Volunteer · Oct 2025</em>
    </div>""", unsafe_allow_html=True)

# ── Load data ─────────────────────────────────────────────────────────────────
with st.spinner("Connecting to FAOSTAT..."):
    df, data_source = load_data()

df["Intervention Type"] = df.apply(intervention_type, axis=1)
df["Urgency Score"] = (df["Undernourishment (%)"] * 1.5 + df["Food Price Volatility"] * 0.5
                       - df["Cereal Yield (kg/ha)"] / 200).round(1)

df_view = df[df["Region"] == selected_region].copy() if selected_region != "All Regions" else df.copy()
if crisis_only:
    df_view = df_view[df_view["Undernourishment (%)"] > 25]

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="hero-banner">
  <div class="hero-badge">🛰️ FAO Office of Innovation · Digital Agriculture Unit</div>
  <div class="hero-title">AgriWatch — Food Security Intelligence</div>
  <div class="hero-sub">Interactive explorer for food security, agricultural productivity & digital intervention priorities
    &nbsp;·&nbsp; {len(df_view)} countries &nbsp;·&nbsp; {"All Regions" if selected_region=="All Regions" else selected_region}
  </div>
</div>
<div class="src-bar">
  <strong>Data:</strong> {data_source} &nbsp;·&nbsp;
  Undernourishment & cereal yield: FAOSTAT public API &nbsp;·&nbsp;
  Price volatility: FAO/World Bank published estimates
</div>
""", unsafe_allow_html=True)

# ── KPIs ──────────────────────────────────────────────────────────────────────
avg_un   = df_view["Undernourishment (%)"].mean()
avg_yld  = df_view["Cereal Yield (kg/ha)"].mean()
avg_vol  = df_view["Food Price Volatility"].mean()
n_crisis = int((df_view["Undernourishment (%)"] > 25).sum())
n_total  = len(df_view)
pct_sdg  = int((df_view["Undernourishment (%)"] <= 5).sum() / max(n_total,1) * 100)

un_c  = "d" if avg_un > 20  else "w" if avg_un > 10  else "s"
vol_c = "d" if avg_vol > 70 else "w" if avg_vol > 45 else "s"

k1,k2,k3,k4,k5 = st.columns(5)
with k1: st.markdown(f'<div class="kpi-card {un_c}"><div class="kpi-label">Avg Undernourishment</div><div class="kpi-value {un_c}">{avg_un:.1f}<span style="font-size:1rem">%</span></div><div class="kpi-sub">of population</div></div>', unsafe_allow_html=True)
with k2: st.markdown(f'<div class="kpi-card"><div class="kpi-label">Avg Cereal Yield</div><div class="kpi-value">{avg_yld:,.0f}</div><div class="kpi-sub">kg / hectare</div></div>', unsafe_allow_html=True)
with k3: st.markdown(f'<div class="kpi-card {vol_c}"><div class="kpi-label">Price Volatility</div><div class="kpi-value {vol_c}">{avg_vol:.0f}<span style="font-size:1rem">/100</span></div><div class="kpi-sub">market instability</div></div>', unsafe_allow_html=True)
with k4: st.markdown(f'<div class="kpi-card d"><div class="kpi-label">Countries in Crisis</div><div class="kpi-value d">{n_crisis}<span style="font-size:1rem">/{n_total}</span></div><div class="kpi-sub">&gt;25% undernourished</div></div>', unsafe_allow_html=True)
with k5:
    sdg_c = "s" if pct_sdg > 50 else "w" if pct_sdg > 25 else "d"
    st.markdown(f'<div class="kpi-card {sdg_c}"><div class="kpi-label">On Track SDG 2</div><div class="kpi-value {sdg_c}">{pct_sdg}<span style="font-size:1rem">%</span></div><div class="kpi-sub">≤5% undernourished</div></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Map + Bar ─────────────────────────────────────────────────────────────────
higher_worse = selected_indicator in ["Undernourishment (%)", "Food Price Volatility"]
scale_map = {
    "Undernourishment (%)":  "Reds",
    "Cereal Yield (kg/ha)":  "Blues",
    "Food Price Volatility": "Oranges",
    "Food Security Score":   "Teal",
}
cscale = scale_map[selected_indicator] + ("" if higher_worse else "_r")

st.markdown(f'<div class="sec-hdr"><div class="sec-dot"></div><div><div class="sec-title">{selected_indicator} — Global View</div><div class="sec-desc">Choropleth map with country ranking · hover for details</div></div></div>', unsafe_allow_html=True)

col_map, col_bar = st.columns([3,2], gap="medium")

with col_map:
    fig_map = px.choropleth(
        df_view, locations="ISO", color=selected_indicator,
        hover_name="Country",
        hover_data={"ISO":False,"Region":True,
                    "Undernourishment (%)":":.1f",
                    "Cereal Yield (kg/ha)":":,.0f",
                    "Intervention Type":True},
        color_continuous_scale=cscale,
        projection="natural earth",
    )
    fig_map.update_layout(
        margin=dict(l=0,r=0,t=0,b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        geo=dict(bgcolor="rgba(0,0,0,0)", showframe=False,
                 showcoastlines=True, coastlinecolor="#BDD8EC",
                 landcolor="#EBF4FB", oceancolor="#D6EBF7",
                 showocean=True, showlakes=True, lakecolor="#D6EBF7"),
        coloraxis_colorbar=dict(thickness=12, len=0.7, tickfont=dict(size=10)),
        height=380, font=dict(family="Source Sans 3"),
    )
    st.plotly_chart(fig_map, use_container_width=True, config={"displayModeBar":False})

with col_bar:
    top10 = (df_view.nlargest(10, selected_indicator) if higher_worse
             else df_view.nsmallest(10, selected_indicator))
    top10 = top10.sort_values(selected_indicator, ascending=not higher_worse)
    bar_c = FAO_RED if higher_worse else FAO_CYAN
    fig_bar = px.bar(top10, x=selected_indicator, y="Country", orientation="h",
                     color_discrete_sequence=[bar_c])
    fig_bar.update_layout(
        title=dict(text=f"{'Most At-Risk' if higher_worse else 'Best Performing'} — Top 10",
                   font=dict(size=12, family="Source Serif 4")),
        margin=dict(l=0,r=10,t=40,b=0),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(title=None, tickfont=dict(size=11)),
        xaxis=dict(title=None, gridcolor="#E0EEF7"),
        height=380, font=dict(family="Source Sans 3"),
    )
    st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar":False})

# ── Intervention Matrix ───────────────────────────────────────────────────────
st.markdown('<div class="sec-hdr"><div class="sec-dot"></div><div><div class="sec-title">Digital Intervention Priority Matrix</div><div class="sec-desc">Where should digital agriculture tools be deployed? Bubble size = price volatility</div></div></div>', unsafe_allow_html=True)

col_s, col_leg = st.columns([3,1], gap="medium")

int_colors = {"Production + Access":FAO_RED,"Market Access":FAO_AMBER,"Productivity":FAO_CYAN,"Resilience":FAO_GREEN}

with col_s:
    fig_sc = px.scatter(
        df_view, x="Cereal Yield (kg/ha)", y="Undernourishment (%)",
        color="Intervention Type", size="Food Price Volatility",
        hover_name="Country",
        color_discrete_map=int_colors,
        size_max=28,
        hover_data={"Region":True,"Food Price Volatility":True},
    )
    fig_sc.add_hline(y=5,  line_dash="dot",  line_color=FAO_GREEN, line_width=1.5,
                     annotation_text="SDG 2 target (5%)", annotation_font_size=10, annotation_font_color=FAO_GREEN)
    fig_sc.add_hline(y=25, line_dash="dash", line_color=FAO_RED,   line_width=1,
                     annotation_text="Crisis threshold (25%)", annotation_font_size=10, annotation_font_color=FAO_RED)
    fig_sc.add_vline(x=3000, line_dash="dot", line_color=FAO_MUTED, line_width=1,
                     annotation_text="Productivity threshold", annotation_font_size=10, annotation_font_color=FAO_MUTED)
    for txt, x, y, c in [
        ("⚠️ Production\n+ Access", 1100, 45, FAO_RED),
        ("📦 Market\nAccess", 5800, 45, FAO_AMBER),
        ("🌱 Productivity\nGap", 1100, 2, FAO_CYAN),
        ("✅ Resilience\nFocus", 5800, 2, FAO_GREEN),
    ]:
        fig_sc.add_annotation(x=x,y=y,text=txt,showarrow=False,
            font=dict(size=9,color=c), bgcolor=f"rgba(255,255,255,0.7)",
            bordercolor=c, borderwidth=1, borderpad=3)
    fig_sc.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title="Cereal Yield (kg/ha)", gridcolor="#E0EEF7", zeroline=False),
        yaxis=dict(title="Undernourishment (%)", gridcolor="#E0EEF7", zeroline=False),
        height=420, font=dict(family="Source Sans 3"),
        legend=dict(title="Intervention Type", orientation="h", yanchor="bottom", y=1.01, font=dict(size=10)),
    )
    st.plotly_chart(fig_sc, use_container_width=True, config={"displayModeBar":False})

with col_leg:
    for itype, color, desc in [
        ("🔴 Production + Access", FAO_RED,   "Low yield & high hunger. Digital farm advisory + market tools needed."),
        ("🟠 Market Access",       FAO_AMBER, "Good yields but food unreachable. Digital price & logistics tools."),
        ("🔵 Productivity",        FAO_CYAN,  "Low yields but food accessible. Precision agriculture focus."),
        ("🟢 Resilience",          FAO_GREEN, "Near food secure. Climate-smart tools to protect gains."),
    ]:
        st.markdown(f"""
        <div style='background:white;border:1px solid {FAO_BORDER};border-left:3px solid {color};
             border-radius:8px;padding:0.7rem 0.9rem;margin-bottom:0.6rem;'>
          <div style='font-size:0.82rem;font-weight:700;color:{FAO_DARK};margin-bottom:0.3rem;'>{itype}</div>
          <div style='font-size:0.76rem;color:{FAO_MUTED};line-height:1.5;'>{desc}</div>
        </div>""", unsafe_allow_html=True)
    st.markdown(f'<div style="font-size:0.75rem;color:{FAO_MUTED};margin-top:0.3rem;">Bubble size = food price volatility index</div>', unsafe_allow_html=True)

# ── Country Deep-Dive ─────────────────────────────────────────────────────────
st.markdown('<div class="sec-hdr"><div class="sec-dot"></div><div><div class="sec-title">Country Intelligence Profile</div><div class="sec-desc">Radar analysis vs. regional average + AI intervention insight</div></div></div>', unsafe_allow_html=True)

col_sel, _ = st.columns([1,2])
with col_sel:
    sel_country = st.selectbox("Select country", sorted(df_view["Country"].tolist()), label_visibility="collapsed")

if sel_country:
    row = df_view[df_view["Country"] == sel_country].iloc[0]
    un_v, y_v, vol_v, scr_v = row["Undernourishment (%)"], row["Cereal Yield (kg/ha)"], row["Food Price Volatility"], row["Food Security Score"]
    uc = priority_cls(un_v)

    dc1, dc2 = st.columns([2,3], gap="medium")
    with dc1:
        vc = "d" if vol_v>70 else "w" if vol_v>45 else "s"
        st.markdown(f"""
        <div style='display:grid;grid-template-columns:1fr 1fr;gap:0.6rem;margin-bottom:0.7rem;'>
          <div class='kpi-card {uc}'><div class='kpi-label'>Undernourishment</div><div class='kpi-value {uc}'>{un_v:.1f}%</div></div>
          <div class='kpi-card'><div class='kpi-label'>Cereal Yield</div><div class='kpi-value' style='font-size:1.4rem'>{y_v:,.0f}</div><div class='kpi-sub'>kg/ha</div></div>
          <div class='kpi-card {vc}'><div class='kpi-label'>Price Volatility</div><div class='kpi-value {vc}'>{vol_v}<span style='font-size:0.85rem'>/100</span></div></div>
          <div class='kpi-card'><div class='kpi-label'>Food Sec. Score</div><div class='kpi-value' style='font-size:1.4rem'>{scr_v:.0f}</div><div class='kpi-sub'>composite pts</div></div>
        </div>
        <div style='background:white;border:1px solid {FAO_BORDER};border-radius:8px;padding:0.8rem 1rem;font-size:0.82rem;'>
          <div style='color:{FAO_MUTED};margin-bottom:0.2rem;'>Region</div>
          <strong style='color:{FAO_DARK};'>{row['Region']}</strong><br><br>
          <div style='color:{FAO_MUTED};margin-bottom:0.2rem;'>Digital priority</div>
          <strong style='color:{FAO_DARK};'>{row['Intervention Type']}</strong><br><br>
          <div style='color:{FAO_MUTED};margin-bottom:0.2rem;'>Urgency score</div>
          <strong style='color:{FAO_DARK};font-size:1.1rem;'>{row['Urgency Score']}</strong>
        </div>""", unsafe_allow_html=True)

    with dc2:
        cats = ["Food Security","Yield Performance","Price Stability","Hunger Gap","Overall Score"]
        vals = [
            max(0, min(100 - un_v*1.5, 100)),
            max(0, min(y_v/80, 100)),
            max(0, 100 - vol_v),
            max(0, min(100 - un_v*2, 100)),
            max(0, min(scr_v, 100)),
        ]
        reg_df = df_view[df_view["Region"] == row["Region"]]
        reg_vals = [
            max(0, min(100 - reg_df["Undernourishment (%)"].mean()*1.5, 100)),
            max(0, min(reg_df["Cereal Yield (kg/ha)"].mean()/80, 100)),
            max(0, 100 - reg_df["Food Price Volatility"].mean()),
            max(0, min(100 - reg_df["Undernourishment (%)"].mean()*2, 100)),
            max(0, min(reg_df["Food Security Score"].mean(), 100)),
        ]
        cats_c = cats + [cats[0]]
        fig_r = go.Figure()
        fig_r.add_trace(go.Scatterpolar(r=vals+[vals[0]], theta=cats_c, fill="toself",
            fillcolor="rgba(0,159,218,0.12)", line=dict(color=FAO_CYAN,width=2.5), name=sel_country))
        fig_r.add_trace(go.Scatterpolar(r=reg_vals+[reg_vals[0]], theta=cats_c, fill="toself",
            fillcolor="rgba(0,63,125,0.07)", line=dict(color=FAO_DARK,width=1.5,dash="dot"),
            name=f"{row['Region']} avg"))
        fig_r.update_layout(
            polar=dict(bgcolor="white",
                radialaxis=dict(visible=True,range=[0,100],gridcolor="#E0EEF7",tickfont=dict(size=8)),
                angularaxis=dict(gridcolor="#E0EEF7",tickfont=dict(size=10))),
            paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=25,r=25,t=25,b=25), height=280,
            legend=dict(orientation="h",y=-0.08,font=dict(size=10)),
            font=dict(family="Source Sans 3"),
        )
        st.plotly_chart(fig_r, use_container_width=True, config={"displayModeBar":False})

    st.markdown(f"""
    <div class="insight-box">
      <span class="insight-tag">🤖 AgriWatch Digital Agriculture Insight</span>
      <p class="insight-text">{generate_insight(row)}</p>
    </div>""", unsafe_allow_html=True)

# ── Regional Benchmarking ─────────────────────────────────────────────────────
st.markdown('<div class="sec-hdr"><div class="sec-dot"></div><div><div class="sec-title">Regional Benchmarking</div><div class="sec-desc">Where is digital agriculture investment most needed across regions?</div></div></div>', unsafe_allow_html=True)

reg_s = df_view.groupby("Region").agg(
    Undernourishment=("Undernourishment (%)", "mean"),
    Yield=("Cereal Yield (kg/ha)", "mean"),
    Volatility=("Food Price Volatility", "mean"),
).reset_index().round(1)

rb1, rb2 = st.columns(2, gap="medium")
with rb1:
    fig_rg = go.Figure()
    fig_rg.add_trace(go.Bar(name="Undernourishment (%)", x=reg_s["Region"], y=reg_s["Undernourishment"],
        marker_color=FAO_RED, opacity=0.85))
    fig_rg.add_trace(go.Bar(name="Price Volatility (/10)", x=reg_s["Region"], y=reg_s["Volatility"]/10,
        marker_color=FAO_AMBER, opacity=0.85))
    fig_rg.add_hline(y=5, line_dash="dot", line_color=FAO_GREEN, line_width=1.5,
                     annotation_text="SDG 2 target", annotation_font_size=10, annotation_font_color=FAO_GREEN)
    fig_rg.update_layout(barmode="group", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(tickangle=-20,tickfont=dict(size=9),gridcolor="#E0EEF7"),
        yaxis=dict(gridcolor="#E0EEF7"), height=290,
        legend=dict(orientation="h",y=1.05,font=dict(size=10)),
        font=dict(family="Source Sans 3"),
        title=dict(text="Hunger & Price Volatility by Region",font=dict(size=12,family="Source Serif 4")),
        margin=dict(l=0,r=0,t=45,b=0))
    st.plotly_chart(fig_rg, use_container_width=True, config={"displayModeBar":False})

with rb2:
    fig_yld = px.bar(reg_s.sort_values("Yield"), x="Yield", y="Region", orientation="h",
        color="Yield", color_continuous_scale="Blues", text="Yield")
    fig_yld.update_traces(texttemplate="%{text:,.0f}", textposition="outside", textfont_size=10)
    fig_yld.add_vline(x=3000, line_dash="dot", line_color=FAO_MUTED, line_width=1.5,
                      annotation_text="3,000 kg/ha threshold", annotation_font_size=10)
    fig_yld.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title="Avg Cereal Yield (kg/ha)", gridcolor="#E0EEF7"),
        yaxis=dict(title=None), height=290, showlegend=False, coloraxis_showscale=False,
        font=dict(family="Source Sans 3"),
        title=dict(text="Cereal Yield by Region", font=dict(size=12, family="Source Serif 4")),
        margin=dict(l=0,r=60,t=45,b=0))
    st.plotly_chart(fig_yld, use_container_width=True, config={"displayModeBar":False})

# ── Priority Table ────────────────────────────────────────────────────────────
st.markdown('<div class="sec-hdr"><div class="sec-dot"></div><div><div class="sec-title">Deployment Priority Rankings</div><div class="sec-desc">Ranked by urgency score — where to focus digital agriculture resources first</div></div></div>', unsafe_allow_html=True)

tbl = df_view[["Country","Region","Undernourishment (%)","Cereal Yield (kg/ha)",
               "Food Price Volatility","Intervention Type","Urgency Score"]].sort_values(
    "Urgency Score", ascending=False).head(15)

st.dataframe(tbl.rename(columns={
    "Undernourishment (%)":"Undernourishment","Cereal Yield (kg/ha)":"Cereal Yield",
    "Food Price Volatility":"Price Volatility","Intervention Type":"Digital Tool Priority"}),
    use_container_width=True, hide_index=True,
    column_config={
        "Undernourishment": st.column_config.ProgressColumn("Undernourishment (%)", min_value=0, max_value=50, format="%.1f%%"),
        "Cereal Yield":     st.column_config.NumberColumn("Cereal Yield (kg/ha)", format="%,.0f"),
        "Price Volatility": st.column_config.ProgressColumn("Price Volatility", min_value=0, max_value=100, format="%d/100"),
        "Urgency Score":    st.column_config.NumberColumn("Urgency Score ↓", format="%.1f"),
        "Digital Tool Priority": st.column_config.TextColumn(width="medium"),
    }, height=400)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="footer">
  <strong>AgriWatch — Food Security Intelligence Explorer</strong><br>
  Built by <strong>Nahom Melkamu Worku</strong> · BSc Economics & Data Science, University of Cassino, Italy (graduating July 2026)<br>
  Inspired by experience at the <strong>FAO World Food Forum — Science & Innovation Forum, October 2025</strong><br><br>
  Data: FAOSTAT Public API · World Bank Open Data · FAO Food Price Index (2022–2024 estimates)<br>
  <span style='color:{FAO_CYAN};'>This prototype demonstrates how open FAO data can power actionable intelligence for digital agriculture decision-making.</span>
</div>
""", unsafe_allow_html=True)
