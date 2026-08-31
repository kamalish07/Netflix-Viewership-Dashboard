import streamlit as st
import pandas as pd
import plotly.express as px

# Setup Page Layout
st.set_page_config(page_title="Netflix - Viewership Analytics", layout="wide")
st.title("Netflix — Viewership Analytics")

# Load Data
@st.cache_data
def load_data():
    df = pd.read_csv(r"C:\Users\kamal\Downloads\netflix_viewership_data.csv")
    return df

df = load_data()

# 5. Interactive Slicers / Filters
st.sidebar.header("Filters")

regions = st.sidebar.multiselect("Region", options=df['region'].unique(), default=df['region'].unique())
genres = st.sidebar.multiselect("Genre", options=df['genre'].unique(), default=df['genre'].unique())
devices = st.sidebar.multiselect("Device", options=df['device'].unique(), default=df['device'].unique())
years = st.sidebar.multiselect("Year", options=df['year'].unique(), default=df['year'].unique())

# Apply Filters
filtered_df = df[
    (df['region'].isin(regions)) &
    (df['genre'].isin(genres)) &
    (df['device'].isin(devices)) &
    (df['year'].isin(years))
]

if filtered_df.empty:
    st.warning("No data available with the selected filters.")
    st.stop()

# Helper to calculate weighted averages
def calc_kpis(data):
    watch_hours = data['watch_hours'].sum()
    watch_hours_m = watch_hours / 1000000
    if watch_hours == 0:
        avg_completion = 0
        avg_churn = 0
    else:
        avg_completion = (data['watch_hours'] * data['completion_rate']).sum() / watch_hours
        avg_churn = (data['watch_hours'] * data['churn_rate']).sum() / watch_hours
    unique_titles = data['title'].nunique()
    return watch_hours_m, avg_completion, avg_churn, unique_titles

# 1. KPI Summary
watch_hours_m, avg_completion, avg_churn, unique_titles = calc_kpis(filtered_df)

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Watch Hours", f"{watch_hours_m:,.2f}M")
with col2:
    st.metric("Avg Completion (Weighted)", f"{avg_completion:,.2f}%")
with col3:
    st.metric("Avg Churn (Weighted)", f"{avg_churn:,.2f}%")
with col4:
    st.metric("Titles", f"{unique_titles}")

st.markdown("---")

# 2x2 Grid Layout
# Row 1
row1_col1, row1_col2 = st.columns(2)

# Watch Hours Trend
with row1_col1:
    trend_df = filtered_df.groupby(['sort_key', 'month_year'])['watch_hours'].sum().reset_index()
    trend_df['Watch Hours (M)'] = trend_df['watch_hours'] / 1000000
    trend_df = trend_df.sort_values('sort_key')
    
    fig_trend = px.area(
        trend_df, x='month_year', y='Watch Hours (M)',
        title="Watch Hours Trend",
        color_discrete_sequence=['#E50914']
    )
    st.plotly_chart(fig_trend, use_container_width=True)

# Completion Rate by Genre
with row1_col2:
    def weighted_completion(x):
        wh = x['watch_hours'].sum()
        if wh == 0: return 0
        return (x['watch_hours'] * x['completion_rate']).sum() / wh
        
    genre_df = filtered_df.groupby('genre').apply(weighted_completion).reset_index()
    genre_df.columns = ['Genre', 'Avg Completion (Weighted)']
    genre_df = genre_df.sort_values('Avg Completion (Weighted)', ascending=True) 
    
    fig_genre = px.bar(
        genre_df, y='Genre', x='Avg Completion (Weighted)',
        title="Completion Rate by Genre",
        orientation='h',
        color='Genre'
    )
    st.plotly_chart(fig_genre, use_container_width=True)

# Row 2
row2_col1, row2_col2 = st.columns(2)

# Churn Rate by Region
with row2_col1:
    def weighted_churn(x):
        wh = x['watch_hours'].sum()
        if wh == 0: return 0
        return (x['watch_hours'] * x['churn_rate']).sum() / wh
        
    region_df = filtered_df.groupby('region').apply(weighted_churn).reset_index()
    region_df.columns = ['Region', 'Avg Churn (Weighted)']
    region_df = region_df.sort_values('Avg Churn (Weighted)', ascending=True)
    
    fig_region = px.bar(
        region_df, x='Region', y='Avg Churn (Weighted)',
        title="Churn Rate by Region",
        color='Region'
    )
    st.plotly_chart(fig_region, use_container_width=True)

# Top 10 Titles
with row2_col2:
    st.markdown("##### Top 10 Titles")
    
    titles_df = filtered_df.groupby(['title', 'genre']).apply(
        lambda x: pd.Series({
            'Watch Hours': x['watch_hours'].sum(),
            'Avg Completion (%)': (x['watch_hours'] * x['completion_rate']).sum() / x['watch_hours'].sum() if x['watch_hours'].sum() > 0 else 0
        })
    ).reset_index()
    
    # Titles Rank
    titles_df['Title Rank'] = titles_df['Watch Hours'].rank(ascending=False, method='min')
    
    titles_df = titles_df[titles_df['Title Rank'] <= 10].sort_values('Watch Hours', ascending=False)
    
    # Format for display
    titles_df['Watch Hours'] = titles_df['Watch Hours'].apply(lambda x: f"{x:,.0f}")
    titles_df['Avg Completion (%)'] = titles_df['Avg Completion (%)'].apply(lambda x: f"{x:,.2f}%")
    titles_df = titles_df[['Title Rank', 'title', 'genre', 'Watch Hours', 'Avg Completion (%)']]
    titles_df.columns = ['Rank', 'Title', 'Genre', 'Watch Hours', 'Avg Completion (%)']
    
    st.dataframe(
        titles_df.set_index('Rank'), 
        use_container_width=True
    )
