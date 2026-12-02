import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# set_page_config must be the first Streamlit call
st.set_page_config(page_title="CO2 Emissions Dashboard", page_icon="🌱", layout="wide")


@st.cache_data
def load_data():
    path = Path(__file__).resolve().parent.parent /'week10' / 'data' / 'co2_emissions.csv'
    df = pd.read_csv(path)
    df['Date'] = pd.to_datetime(df['Year'].astype(str) + '-01-01')
    return df


def sparkline(x, y, color):
    """Tiny axis-free line chart used inside KPI cards."""
    fig = go.Figure(go.Scatter(x=x, y=y, mode='lines', line=dict(color=color, width=2),
                               fill='tozeroy', hoverinfo='skip'))
    fig.update_layout(height=60, margin=dict(l=0, r=0, t=0, b=0),
                      xaxis=dict(visible=False), yaxis=dict(visible=False),
                      plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
    return fig


df = load_data()

st.title("🌱 CO2 Emissions Explorer")
st.caption("Source: [Our World in Data — CO₂ emissions](https://ourworldindata.org/co2-emissions)")

# --- Sidebar filters (chained) ------------------------------------------------
with st.sidebar:
    st.header("Filters")
    regions = ['All regions'] + sorted(df['Region'].unique())
    selected_region = st.selectbox("Region", regions)

    if selected_region == 'All regions':
        country_options = sorted(df['Country'].unique())
    else:
        country_options = sorted(df[df['Region'] == selected_region]['Country'].unique())

    selected_countries = st.multiselect("Countries", country_options, default=country_options[:3])
    if not selected_countries:
        st.warning("Select at least one country.")
        st.stop()

    year_range = st.slider("Year range", int(df['Year'].min()), int(df['Year'].max()), (2000, 2022))
    st.divider()
    metric = st.radio("Metric", ["Total CO2 (Mt)", "CO2 per capita"])

filtered = df[df['Country'].isin(selected_countries)].query("@year_range[0] <= Year <= @year_range[1]")
if filtered.empty:
    st.warning("No data for this selection.")
    st.stop()

y_col = 'CO2_Mt' if metric == "Total CO2 (Mt)" else 'CO2_per_capita'
y_label = 'CO2 Emissions (Mt)' if y_col == 'CO2_Mt' else 'CO2 per Capita'

st.caption(f"{len(selected_countries)} countries | {selected_region} | {year_range[0]}–{year_range[1]} | {metric}")

# --- KPI row (always based on total CO2 in Mt, summed across countries) ------
yearly = filtered.groupby('Year', as_index=False)['CO2_Mt'].sum().sort_values('Year')
first_year, last_year = int(yearly['Year'].iloc[0]), int(yearly['Year'].iloc[-1])
first_val, last_val = yearly['CO2_Mt'].iloc[0], yearly['CO2_Mt'].iloc[-1]
pct_change = (last_val - first_val) / first_val * 100 if first_val else None

last_rows = filtered[filtered['Year'] == last_year]
top = last_rows.loc[last_rows['CO2_Mt'].idxmax()]
top_share = top['CO2_Mt'] / last_val if last_val else 0

k1, k2, k3 = st.columns(3)

with k1.container(border=True):
    st.metric(f"Total CO2 in {last_year}", f"{last_val:,.0f} Mt")
    st.plotly_chart(sparkline(yearly['Year'], yearly['CO2_Mt'], '#2E75B6'),
                    use_container_width=True, config={'displayModeBar': False})

with k2.container(border=True):
    if pct_change is None:
        st.metric(f"Change {first_year}→{last_year}", "n/a")
    else:
        st.metric(f"Change {first_year}→{last_year}", f"{pct_change:+.1f}%",
                  delta=f"{last_val - first_val:+,.0f} Mt", delta_color="inverse")  # rising emissions = bad = red
    st.caption("Sum across selected countries")

with k3.container(border=True):
    st.metric(f"Top emitter in {last_year}", top['Country'])
    st.progress(float(min(max(top_share, 0), 1)), text=f"{top_share:.0%} of selected total")

# --- Charts -------------------------------------------------------------------
col1, col2 = st.columns(2)
with col1:
    fig1 = px.line(filtered, x='Year', y=y_col, color='Country', labels={y_col: y_label},
                   title=f'{metric} over time', template='plotly_white',
                   color_discrete_sequence=px.colors.qualitative.Safe)
    fig1.update_layout(font=dict(family='Arial'), xaxis=dict(title=''), showlegend=False)
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    latest = filtered[filtered['Year'] == last_year].sort_values(y_col)
    fig2 = px.bar(latest, x=y_col, y='Country', orientation='h',
                  color_discrete_sequence=['#2E75B6'], labels={y_col: y_label},
                  title=f"{last_year} ranking", template='plotly_white')
    fig2.update_layout(font=dict(family='Arial'), xaxis=dict(range=[0, latest[y_col].max() * 1.15]))
    fig2.update_traces(marker_line_width=0)
    st.plotly_chart(fig2, use_container_width=True)
