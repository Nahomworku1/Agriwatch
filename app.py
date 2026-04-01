import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from faostat_data import load_data, COUNTRIES

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AgriWatch | FAO Food Security Explorer",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&family=DM+Sans:wght@300;400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}
h1, h2, h3 {
    font-family: 'DM Serif Display', serif;
}

/* Header */
.hero {
    background: linear-gradient(135deg, #1a3a2a 0%, #2d6a4f 60%, #1b4332 100%);
    padding: 2.5rem 2rem 2rem 2rem;
    border-radius: 16px;
    margin-bottom: 1.5rem;
    color: white;
}
.hero h1 { color: white; font-size: 2.4rem; margin-bottom: 0.2rem; }
.hero p  { color: #b7e4c7; font-size: 1rem; margin: 0; }

/* Metric cards */
.metric-card {
    background: white;
    border: 1px solid #e8f5e9;
    border-left: 5px solid #2d6a4f;
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}
.metric-card .label { font-size: 0.78rem; color: #6b7280; text-transform: uppercase; letter-spacing: 0.05em; }
.metric-card .value { font-size: 2rem; font-weight: 600; color: #1a3a2a; line-height: 1.2; }
.metric-card .delta { font-size: 0.82rem; color: #40916c; margin-top: 0.2rem; }

/* Insight box */
.insight-box {
    background: #f0fdf4;
    border: 1px solid #86efac;
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    margin-top: 1rem;
}
.insight-box .tag {
    display: inline-block;
    background: #2d6a4f;
    color: white;
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    padding: 0.2rem 0.6rem;
    border-radius: 20px;
    margin-bottom: 0.5rem;
    text-transform: uppercase;
}
.insight-box p { color: #14532d; font-size: 0.95rem; margin: 0; line-height: 1.6; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #1a3a2a;
}
section[data-testid="stSidebar"] * { color: #d1fae5 !important; }
section[data-testid="stSidebar"] .stSelectbox label,
section[data-testid="stSidebar"] .stSlider label { color: #86efac !important; font-size: 0.85rem; }

.footer {
    margin-top: 3rem;
    padding-top: 1rem;
    border-top: 1px solid #e8f5e9;
    font-size: 0.78rem;
    color: #9ca3af;
    text-align: center;
}
</style>
""", unsafe_allow_html=True)


# ── Data loading (FAOSTAT public API + fallback) ──────────────────────────────

REGIONS = sorted(set(v[2] for v in COUNTRIES.values()))

def generate_insight(row):
    country = row["Country"]
    un = row["Undernourishment (%)"]
    yield_v = row["Cereal Yield (kg/ha)"]
    vol = row["Food Price Volatility"]
    score = row["Food Security Score"]

    if un > 35:
        severity = "faces a critical food security crisis"
        action = "Urgent investment in both emergency food aid and long-term productivity programs is needed."
    elif un > 20:
        severity = "has a significant undernourishment challenge"
        action = "Targeted digital agriculture tools for smallholder yield improvement could have high impact."
    elif un > 10:
        severity = "shows moderate food insecurity"
        action = "Market access and food price stabilization mechanisms are the key levers here."
    else:
        severity = "is relatively food secure"
        action = "Focus should shift to resilience — climate shocks remain the primary risk."

    yield_note = (
        f"Cereal yields at {yield_v:,} kg/ha are below regional potential — "
        "digital advisory tools and precision inputs could close this gap."
        if yield_v < 3000
        else f"Cereal yields at {yield_v:,} kg/ha are relatively strong, "
             "suggesting production isn't the primary constraint."
    )

    return (
        f"**{country}** {severity}, with {un}% of the population undernourished "
        f"and a food price volatility index of {vol}/100. {yield_note} {action}"
    )


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🌾 AgriWatch")
    st.markdown("*FAO Digital Agriculture Explorer*")
    st.divider()

    selected_region = st.selectbox(
        "Region", ["All Regions"] + REGIONS
    )
    selected_indicator = st.selectbox(
        "Primary Indicator",
        ["Undernourishment (%)", "Cereal Yield (kg/ha)", "Food Price Volatility", "Food Security Score"],
    )
    st.divider()
    st.markdown(
        "<small>Data sourced from FAOSTAT & World Bank estimates (2022–2024). "
        "Built as part of a Digital Agriculture portfolio for FAO OIN.</small>",
        unsafe_allow_html=True,
    )


# ── Load & filter data ────────────────────────────────────────────────────────
with st.spinner("Loading FAOSTAT data..."):
    df, data_source = load_data()

if selected_region != "All Regions":
    df_filtered = df[df["Region"] == selected_region]
else:
    df_filtered = df.copy()


# ── Header ────────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="hero">
  <h1>🌾 AgriWatch</h1>
  <p>Food Security Intelligence Explorer · FAO Digital Agriculture Unit · 2024 Data</p>
</div>
""", unsafe_allow_html=True)

st.caption(f"📡 Data source: **{data_source}** · Food price volatility based on FAO/World Bank published estimates")


# ── KPI row ───────────────────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)

avg_un   = df_filtered["Undernourishment (%)"].mean()
avg_yld  = df_filtered["Cereal Yield (kg/ha)"].mean()
avg_vol  = df_filtered["Food Price Volatility"].mean()
n_crisis = (df_filtered["Undernourishment (%)"] > 25).sum()

with k1:
    st.markdown(f"""
    <div class="metric-card">
      <div class="label">Avg Undernourishment</div>
      <div class="value">{avg_un:.1f}%</div>
      <div class="delta">of population affected</div>
    </div>""", unsafe_allow_html=True)

with k2:
    st.markdown(f"""
    <div class="metric-card">
      <div class="label">Avg Cereal Yield</div>
      <div class="value">{avg_yld:,.0f}</div>
      <div class="delta">kg / hectare</div>
    </div>""", unsafe_allow_html=True)

with k3:
    st.markdown(f"""
    <div class="metric-card">
      <div class="label">Price Volatility Index</div>
      <div class="value">{avg_vol:.0f}<span style="font-size:1rem">/100</span></div>
      <div class="delta">avg market instability</div>
    </div>""", unsafe_allow_html=True)

with k4:
    st.markdown(f"""
    <div class="metric-card">
      <div class="label">Countries in Crisis</div>
      <div class="value" style="color:#dc2626">{n_crisis}</div>
      <div class="delta">>25% undernourished</div>
    </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# ── Map + Bar chart ───────────────────────────────────────────────────────────
col_map, col_bar = st.columns([3, 2])

with col_map:
    st.markdown(f"#### {selected_indicator} by Country")
    color_scales = {
        "Undernourishment (%)":    ("Reds",   True),
        "Food Price Volatility":   ("YlOrRd", True),
        "Cereal Yield (kg/ha)":    ("Greens", False),
        "Food Security Score":     ("RdYlGn", False),
    }
    cscale, reverse = color_scales[selected_indicator]

    fig_map = px.choropleth(
        df_filtered,
        locations="ISO",
        color=selected_indicator,
        hover_name="Country",
        hover_data={"ISO": False, "Region": True,
                    "Undernourishment (%)": True, "Cereal Yield (kg/ha)": True},
        color_continuous_scale=cscale,
        reverse_scale=not reverse,
        projection="natural earth",
    )
    fig_map.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        geo=dict(bgcolor="rgba(0,0,0,0)", showframe=False,
                 showcoastlines=True, coastlinecolor="#d1fae5",
                 landcolor="#f0fdf4", oceancolor="#e0f2fe",
                 showocean=True),
        coloraxis_colorbar=dict(thickness=12, len=0.6),
        height=360,
    )
    st.plotly_chart(fig_map, use_container_width=True)

with col_bar:
    st.markdown(f"#### Top 10 — {selected_indicator}")
    ascending = selected_indicator in ["Undernourishment (%)", "Food Price Volatility"]
    top10 = df_filtered.nlargest(10, selected_indicator) if not ascending \
            else df_filtered.nsmallest(10, selected_indicator)
    top10 = top10.sort_values(selected_indicator, ascending=True)

    bar_color = "#dc2626" if ascending else "#2d6a4f"
    fig_bar = px.bar(
        top10, x=selected_indicator, y="Country",
        orientation="h",
        color_discrete_sequence=[bar_color],
    )
    fig_bar.update_layout(
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis_title=None, xaxis_title=None,
        height=360,
        font=dict(family="DM Sans"),
        xaxis=dict(gridcolor="#e8f5e9"),
    )
    st.plotly_chart(fig_bar, use_container_width=True)


# ── Country deep-dive ─────────────────────────────────────────────────────────
st.divider()
st.markdown("#### 🔍 Country Intelligence")

country_list = sorted(df_filtered["Country"].tolist())
selected_country = st.selectbox("Select a country for a detailed insight", country_list)

if selected_country:
    row = df_filtered[df_filtered["Country"] == selected_country].iloc[0]
    c1, c2, c3 = st.columns(3)

    with c1:
        un_val = row["Undernourishment (%)"]
        color = "#dc2626" if un_val > 25 else "#d97706" if un_val > 10 else "#16a34a"
        st.markdown(f"""
        <div class="metric-card" style="border-left-color:{color}">
          <div class="label">Undernourishment</div>
          <div class="value" style="color:{color}">{un_val}%</div>
        </div>""", unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="metric-card">
          <div class="label">Cereal Yield</div>
          <div class="value">{row['Cereal Yield (kg/ha)']:,}</div>
          <div class="delta">kg per hectare</div>
        </div>""", unsafe_allow_html=True)

    with c3:
        vol_val = row["Food Price Volatility"]
        vol_color = "#dc2626" if vol_val > 70 else "#d97706" if vol_val > 45 else "#16a34a"
        st.markdown(f"""
        <div class="metric-card" style="border-left-color:{vol_color}">
          <div class="label">Price Volatility</div>
          <div class="value" style="color:{vol_color}">{vol_val}/100</div>
        </div>""", unsafe_allow_html=True)

    # Radar chart
    categories = ["Food Security Score", "Yield Efficiency", "Price Stability",
                  "Access Index", "Resilience Score"]
    vals = [
        min(row["Food Security Score"], 100),
        min(row["Cereal Yield (kg/ha)"] / 80, 100),
        100 - row["Food Price Volatility"],
        100 - row["Undernourishment (%)"] * 2,
        max(0, 80 - row["Undernourishment (%)"] - row["Food Price Volatility"] * 0.3),
    ]
    vals = [max(0, min(v, 100)) for v in vals]

    fig_radar = go.Figure(go.Scatterpolar(
        r=vals + [vals[0]],
        theta=categories + [categories[0]],
        fill="toself",
        fillcolor="rgba(45, 106, 79, 0.2)",
        line=dict(color="#2d6a4f", width=2),
    ))
    fig_radar.update_layout(
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(visible=True, range=[0, 100], gridcolor="#d1fae5"),
            angularaxis=dict(gridcolor="#d1fae5"),
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=30, r=30, t=30, b=30),
        height=280,
        showlegend=False,
    )
    st.plotly_chart(fig_radar, use_container_width=True)

    # Insight
    insight_text = generate_insight(row)
    st.markdown(f"""
    <div class="insight-box">
      <span class="tag">🤖 AgriWatch Insight</span>
      <p>{insight_text}</p>
    </div>
    """, unsafe_allow_html=True)


# ── Scatter: yield vs undernourishment ───────────────────────────────────────
st.divider()
st.markdown("#### Yield vs Undernourishment — The Productivity Gap")
st.caption("Countries in the top-left quadrant have high yields but still face hunger — a market access problem, not a production problem.")

fig_scatter = px.scatter(
    df_filtered,
    x="Cereal Yield (kg/ha)",
    y="Undernourishment (%)",
    color="Region",
    size="Food Price Volatility",
    hover_name="Country",
    color_discrete_sequence=px.colors.qualitative.Set2,
    size_max=30,
)
fig_scatter.add_hline(y=15, line_dash="dot", line_color="#6b7280",
                      annotation_text="15% threshold (SDG 2 alert level)")
fig_scatter.update_layout(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(gridcolor="#e8f5e9"),
    yaxis=dict(gridcolor="#e8f5e9"),
    height=380,
    font=dict(family="DM Sans"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
)
st.plotly_chart(fig_scatter, use_container_width=True)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="footer">
  AgriWatch · Built by Nahom Melkamu Worku · Economics & Data Science, University of Cassino<br>
  Data: FAOSTAT / World Bank 2022–2024 estimates · Inspired by experience at the FAO World Food Forum, Science & Innovation Track, October 2025
</div>
""", unsafe_allow_html=True)
