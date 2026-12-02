#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Nov 24 19:33:35 2026

@author: dina.deifallah
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path


# Page configuration, title and data source
st.set_page_config(page_title="World Happiness Report", page_icon="🌐", layout='wide')
st.title("🌍 World Happiness Dashboard")
st.caption("Source: World Happiness Report 2023 | Kaggle")

# Data Ingestion
DATA = Path(__file__).parent.parent /"week09" /"data"/"world_happiness_2023.csv"
df = pd.read_csv(DATA)

df.columns = ['Country','Region','Score','GDP','Social_Support',
              'Life_Expectancy','Freedom','Generosity','Corruption']

# Side bar filters
with st.sidebar:
    st.header("Filters")
    regions = ['All Regions'] + sorted(df['Region'].unique().tolist())
    selected_region = st.selectbox("Region", regions)
    top_n = st.slider("Show top N", 5, 25, 15)
    

# filter data by region and top_n
filtered = df if selected_region == 'All Regions' else df[df['Region'] == selected_region]
top = filtered.nlargest(top_n, 'Score').sort_values('Score')

# KPI row 
col1, col2, col3 = st.columns(3)
col1.metric("Countries", len(filtered))
col2.metric("Avg Score", f"{filtered['Score'].mean():.2f}",
            f"{filtered['Score'].mean()-df['Score'].mean():+.2f} vs global")
col3.metric("Happiest", filtered.nlargest(1,'Score')['Country'].values[0])

st.divider()

# create top bar chart
fig = px.bar(top, x='Score', y='Country', orientation='h',
             labels={'Score': 'Happiness Score (0–10)', 'Country': ''},
             template='plotly_white', title=f'Happiest {top_n} Countries in 2023 - {selected_region}')

fig.update_layout(title_font=dict(family='Arial', size=13, color='slategrey'),
                  xaxis=dict(range=[0, 8.0]))


st.plotly_chart(fig, width='stretch', height=600) 

st.divider()

# ── Diverging chart: how far above / below the global average? ──────────────
# The midpoint is the global average (the mean of all countries, unfiltered)
global_avg = df['Score'].mean()

if selected_region == 'All Regions':
    # overview: one bar per region (simple average of its countries)
    gap_df = df.groupby('Region', as_index=False)['Score'].mean()
    label_col = 'Region'
    gap_title = 'Regional averages vs the global average'
else:
    # drill-down: every country in the region (not only the top N)
    gap_df = filtered.copy()
    label_col = 'Country'
    gap_title = f'Countries vs the global average - {selected_region}'

gap_df['Gap'] = gap_df['Score'] - global_avg
gap_df = gap_df.sort_values('Gap')

# symmetric limit, so the neutral colour and the zero line sit exactly in the middle.
# Country views share one limit, so different regions can be compared fairly.
if selected_region == 'All Regions':
    limit = gap_df['Gap'].abs().max()
else:
    limit = (df['Score'] - global_avg).abs().max()

fig_gap = px.bar(gap_df, x='Gap', y=label_col, orientation='h',
                 color='Gap',
                 color_continuous_scale=['#b2182b', '#d9d9d9', '#2166ac'],  # red - grey - blue
                 range_color=[-limit, limit],
                 text='Gap',
                 hover_data={'Score': ':.2f', 'Gap': ':+.2f'},
                 labels={'Gap': 'Difference from global average (points)',
                         'Score': 'Happiness Score', label_col: ''},
                 template='plotly_white', title=gap_title)

# value at the end of each bar
fig_gap.update_traces(texttemplate='%{x:+.2f}', textposition='outside', cliponaxis=False)

# mark the midpoint and label it
fig_gap.add_vline(x=0, line_dash='dash', line_color='dimgray')
fig_gap.add_annotation(x=0, y=1, yref='paper', yanchor='bottom', showarrow=False,
                       text=f'Midpoint: global average = {global_avg:.2f}')

fig_gap.update_layout(title_font=dict(family='Arial', size=13, color='slategrey'),
                      xaxis=dict(range=[-limit * 1.2, limit * 1.2]),  # room for labels
                      yaxis=dict(dtick=1),                            # show every name
                      coloraxis_colorbar=dict(title='Gap'),
                      margin=dict(t=90),
                      height=max(400, 28 * len(gap_df) + 150))

st.plotly_chart(fig_gap, width='stretch')
st.caption("Blue = above the global average, red = below. "
           "The Top N slider does not apply to this chart.")

st.divider()
st.caption("Built with Streamlit + Plotly")