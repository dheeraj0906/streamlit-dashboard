import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

st.set_page_config(layout="wide", page_title="World Data Dashboard")

# ---------- LOAD & CACHE DATA ----------
@st.cache_data
def load_data():
    """Load sample gapminder dataset and add a date column."""
    df = px.data.gapminder()
    df['date'] = pd.to_datetime(df['year'].astype(str) + "-01-01")
    return df

df = load_data()

# ---------- SIDEBAR ----------
st.sidebar.title("Filters & Navigation")

page = st.sidebar.radio(
    "Go to page",
    ["Overview", "Time Series", "Distribution", "Categories", "Map", "Drilldown", "Data"]
)

years = sorted(df['year'].unique())
year_range = st.sidebar.slider("Year range", int(years[0]), int(years[-1]), (int(years[-1])-10, int(years[-1])))
continents = sorted(df['continent'].unique())
sel_cont = st.sidebar.multiselect("Continents", continents, default=continents)

filtered = df[(df['year'] >= year_range[0]) &
              (df['year'] <= year_range[1]) &
              (df['continent'].isin(sel_cont))]

# ---------- KPIs ----------
def show_kpis(data):
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Countries", f"{data['country'].nunique()}")
    col2.metric("Avg Life Exp", f"{data['lifeExp'].mean():.1f}")
    col3.metric("Avg GDP/cap", f"{data['gdpPercap'].mean():.0f}")
    col4.metric("Total Pop", f"{int(data['pop'].sum()):,}")

# ---------- PAGES ----------
if page == "Overview":
    st.title("🌍 Overview")
    show_kpis(filtered)

    st.subheader("Life Expectancy vs GDP per Capita")
    latest_year = filtered['year'].max()
    latest_df = filtered[filtered['year'] == latest_year]
    fig1 = px.scatter(latest_df, x='gdpPercap', y='lifeExp', size='pop',
                      color='continent', log_x=True, hover_name='country',
                      size_max=60, title=f"Latest Year {latest_year}")
    st.plotly_chart(fig1, use_container_width=True)

    st.subheader("Life Expectancy by Continent Over Time")
    fig2 = px.line(filtered, x='year', y='lifeExp', color='continent',
                   line_group='country', hover_name='country')
    st.plotly_chart(fig2, use_container_width=True)

elif page == "Time Series":
    st.title("📈 Time Series Analysis")
    st.write("Select a country to see its trends over time.")
    country = st.selectbox("Country", sorted(filtered['country'].unique()))
    country_df = df[df['country'] == country].sort_values('date')

    st.subheader(f"Life Expectancy in {country}")
    fig3 = px.line(country_df, x='date', y='lifeExp', markers=True)
    st.plotly_chart(fig3, use_container_width=True)

    st.subheader("GDP per Capita with Rolling Average")
    ts = country_df.set_index('date').resample('YS').mean().interpolate()
    ts['gdp_roll3'] = ts['gdpPercap'].rolling(window=3, min_periods=1).mean()
    fig4 = px.line(ts.reset_index(), x='date', y=['gdpPercap', 'gdp_roll3'],
                   labels={"value": "GDP per Capita", "variable": "Series"})
    fig4.update_yaxes(type="log")
    st.plotly_chart(fig4, use_container_width=True)

elif page == "Distribution":
    st.title("📊 Distributions")
    st.subheader("Histogram — Life Expectancy")
    fig5 = px.histogram(filtered, x='lifeExp', nbins=30, marginal="box")
    st.plotly_chart(fig5, use_container_width=True)

    st.subheader("Boxplot — Life Expectancy by Continent")
    fig6 = px.box(filtered, x='continent', y='lifeExp', points="all")
    st.plotly_chart(fig6, use_container_width=True)

    st.subheader("Violin — GDP per Capita by Continent (log scale)")
    fig7 = px.violin(filtered, x='continent', y='gdpPercap', box=True, log_y=True)
    st.plotly_chart(fig7, use_container_width=True)

elif page == "Categories":
    st.title("🏆 Category Comparisons")
    st.subheader("Top 15 Countries by Population (latest year)")
    top = (filtered[filtered['year'] == filtered['year'].max()]
           .groupby('country', as_index=False)['pop'].sum()
           .sort_values('pop', ascending=False).head(15))
    fig8 = px.bar(top, x='country', y='pop', text='pop')
    st.plotly_chart(fig8, use_container_width=True)

    st.subheader("Stacked Bar — Population by Continent over Years")
    stacked = filtered.groupby(['year', 'continent'], as_index=False)['pop'].sum()
    fig9 = px.bar(stacked, x='year', y='pop', color='continent')
    st.plotly_chart(fig9, use_container_width=True)

    st.subheader("Treemap — Population by Continent > Country")
    treemap_df = filtered[filtered['year'] == filtered['year'].max()]
    fig10 = px.treemap(treemap_df, path=['continent', 'country'], values='pop')
    st.plotly_chart(fig10, use_container_width=True)

elif page == "Map":
    st.title("🗺️ World Map")
    latest = filtered[filtered['year'] == filtered['year'].max()]

    st.subheader("Choropleth — Life Expectancy")
    fig11 = px.choropleth(latest, locations='country', locationmode='country names',
                          color='lifeExp', hover_name='country',
                          hover_data=['gdpPercap', 'pop'])
    st.plotly_chart(fig11, use_container_width=True)

    st.subheader("Bubble Map — Population")
    fig12 = px.scatter_geo(latest, locations='country', locationmode='country names',
                           size='pop', hover_name='country', projection="natural earth")
    st.plotly_chart(fig12, use_container_width=True)

elif page == "Drilldown":
    st.title("🔎 Drilldown")
    st.write("Select one or more countries to see detailed trends.")
    countries = st.multiselect("Countries", sorted(filtered['country'].unique()), default=["India", "United States"])
    drill_df = df[df['country'].isin(countries)]

    fig13 = px.line(drill_df, x='date', y='lifeExp', color='country', facet_col='country', facet_col_wrap=2)
    st.plotly_chart(fig13, use_container_width=True)

    st.dataframe(drill_df)
    csv = drill_df.to_csv(index=False).encode()
    st.download_button("Download CSV", csv, "drilldown.csv", "text/csv")

elif page == "Data":
    st.title("📂 Raw Data")
    st.dataframe(filtered)
    csv = filtered.to_csv(index=False).encode()
    st.download_button("Download filtered data", csv, "filtered.csv", "text/csv")

st.sidebar.markdown("---")
st.sidebar.markdown("Built with ❤️ using Streamlit & Plotly")
