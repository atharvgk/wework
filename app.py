import streamlit as st
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.graph_objects as go

# Set page config
st.set_page_config(layout="wide", page_title="WeWork Spatial Analytics")

# --- DATA LOADING ---
@st.cache_data
def load_data():
    try:
        # Load Data
        df = pd.read_csv('planogram_data_case study.csv')
        df['TIMESTAMP'] = pd.to_datetime(df['TIMESTAMP'])
        return df
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None

df = load_data()

if df is not None:
    # --- SIDEBAR ---
    st.sidebar.title("Navigation")
    page = st.sidebar.radio("Go to", ["Home", "Q1: Average Occupancy", "Q2: HotDesk Peaks", "Q3: Design Strategy", "Bonus: Advanced Dynamics"])

    # --- SHARED PREPROCESSING ---
    # Filter Weekdays 8am-8pm
    df_weekdays = df[df['TIMESTAMP'].dt.dayofweek < 5].copy()
    df_business = df_weekdays[(df_weekdays['TIMESTAMP'].dt.hour >= 8) & (df_weekdays['TIMESTAMP'].dt.hour < 20)].copy()

    # --- HOME PAGE ---
    if page == "Home":
        st.title("WeWork Spatial Analytics Dashboard")
        st.markdown("""
        ### Project Overview
        This dashboard provides a comprehensive analysis of WeWork space utilization across three buildings: **PCB, RMZ, and SPC**.
        
        **Objective:**
        1.  Analyze average hourly occupancy for all areas.
        2.  Identify peak occupancy hours for HotDesks.
        3.  Derive actionable design insights.
        """)
        
        st.subheader("Dataset Snapshot")
        st.write(df.head())
        
        st.subheader("Quick Stats")
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Buildings", df['BUILDING'].nunique())
        col2.metric("Total Areas", df['AREA'].nunique())
        col3.metric("Total Snapshots", f"{len(df):,}")

    # --- Q1: AVERAGE OCCUPANCY ---
    elif page == "Q1: Average Occupancy":
        st.header("Q1: Average Hourly Occupancy (Weekdays 8AM - 8PM)")
        st.write("Average occupancy percentage for each Area across Buildings.")
        
        # Calculation
        df_q1 = df_business.copy()
        df_q1['date'] = df_q1['TIMESTAMP'].dt.date
        df_q1['hour'] = df_q1['TIMESTAMP'].dt.hour
        
        # Minutes occupied per seat per hour
        seat_hourly = df_q1.groupby(['BUILDING', 'AREA', 'SEAT_ID', 'date', 'hour']).size().reset_index(name='minutes')
        seat_hourly['occ_pct'] = (seat_hourly['minutes'] / 60) * 100
        
        # Average per Building/Area
        q1_summary = seat_hourly.groupby(['BUILDING', 'AREA'])['occ_pct'].mean().reset_index()
        q1_pivot = q1_summary.pivot(index='AREA', columns='BUILDING', values='occ_pct').fillna(0)
        
        # Plotly Heatmap
        fig = px.imshow(q1_pivot, 
                        labels=dict(x="Building", y="Area", color="Occupancy %"),
                        x=q1_pivot.columns,
                        y=q1_pivot.index,
                        text_auto='.1f',
                        aspect="auto",
                        color_continuous_scale='Blues')
        fig.update_layout(title="Average Hourly Occupancy Heatmap")
        st.plotly_chart(fig, use_container_width=True)
        
        with st.expander("View Source Data"):
            st.dataframe(q1_pivot.style.format("{:.1f}%"))

    # --- Q2: HOTDESK PEAKS ---
    elif page == "Q2: HotDesk Peaks":
        st.header("Q2: HotDesk Peak Occupancy (Weekdays)")
        st.write("Analyzing the hour of highest occupancy for HotDesk Areas.")
        
        # Filter HotDesk
        df_q2 = df_weekdays.copy() # Utilize full 24h weekday data as requested by Q2 prompt mostly implies "day"
        hotdesk_areas = [a for a in df_q2['AREA'].unique() if isinstance(a, str) and 'hotdesk' in a.lower()]
        df_q2 = df_q2[df_q2['AREA'].isin(hotdesk_areas)]
        
        # Capacity
        capacity_q2 = df_q2.groupby('BUILDING')['SEAT_ID'].nunique()
        
        # Occupancy
        snapshots = df_q2.groupby(['TIMESTAMP', 'BUILDING']).size().reset_index(name='OccupiedCount')
        snapshots['Hour'] = snapshots['TIMESTAMP'].dt.hour
        snapshots = snapshots.merge(capacity_q2.reset_index(name='Capacity'), on='BUILDING')
        snapshots['OccupancyPct'] = (snapshots['OccupiedCount'] / snapshots['Capacity']) * 100
        
        # Average per Hour
        q2_result = snapshots.groupby(['BUILDING', 'Hour'])['OccupancyPct'].mean().reset_index()
        
        # Plot
        fig = px.line(q2_result, x='Hour', y='OccupancyPct', color='BUILDING', markers=True,
                      title="Average Hourly Occupancy Trend (HotDesks)",
                      labels={'OccupancyPct': 'Occupancy %'})
        st.plotly_chart(fig, use_container_width=True)
        
        # Peaks Table
        st.subheader("Peak Hours")
        peaks = q2_result.loc[q2_result.groupby('BUILDING')['OccupancyPct'].idxmax()]
        st.table(peaks[['BUILDING', 'Hour', 'OccupancyPct']].style.format({'OccupancyPct': '{:.2f}%'}))

    # --- Q3: DESIGN STRATEGY ---
    elif page == "Q3: Design Strategy":
        st.header("Q3: Design Strategy & Conceptual Insights")
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.subheader("Space Utilization Hierarchy")
            # Reuse Q1 data logic
            df_q1 = df_business.copy()
            df_q1['date'] = df_q1['TIMESTAMP'].dt.date
            df_q1['hour'] = df_q1['TIMESTAMP'].dt.hour
            seat_hourly = df_q1.groupby(['BUILDING', 'AREA', 'SEAT_ID', 'date', 'hour']).size().reset_index(name='minutes')
            seat_hourly['occ_pct'] = (seat_hourly['minutes'] / 60) * 100
            q1_summary = seat_hourly.groupby(['BUILDING', 'AREA'])['occ_pct'].mean().reset_index()
            q1_pivot = q1_summary.pivot(index='AREA', columns='BUILDING', values='occ_pct')
            
            # Overall metrics
            df_q3 = q1_pivot.copy()
            df_q3['Overall_Average'] = df_q3.mean(axis=1)
            df_sorted = df_q3.sort_values('Overall_Average', ascending=True)
            
            # Bar Chart
            fig = px.bar(df_sorted, x='Overall_Average', y=df_sorted.index, orientation='h',
                         color='Overall_Average', 
                         color_continuous_scale=['red', 'orange', 'green'],
                         title="Average Utilization by Area Type")
            fig.add_vline(x=20, line_dash="dash", line_color="gray", annotation_text="Underutilized")
            fig.add_vline(x=50, line_dash="dash", line_color="gray", annotation_text="Target")
            st.plotly_chart(fig, use_container_width=True)
            
        with col2:
            st.subheader("Key Recommendations")
            st.markdown("""
            **1. Repurpose Underutilized Zones**
            *   **Problem:** Printers (~10%) and Lounges (~25%) are inefficient.
            *   **Action:** Reduce fixed printer footprint. Convert passive lounges into active collaboration points.
            
            **2. Expand Micro-Spaces**
            *   **Problem:** Phonebooths and Nooks show high demand (~50%+).
            *   **Action:** Increase ratio of private pods/booths in future layouts.
            
            **3. Optimize HotDesk Density**
            *   **Problem:** Open HotDesks peak at only ~30%.
            *   **Action:** Replace some open rows with semi-private 'Activity Based Working' pods.
            """)

    # --- BONUS PAGE ---
    elif page == "Bonus: Advanced Dynamics":
        st.header("Bonus: Advanced Utilization Dynamics")
        
        tab1, tab2 = st.tabs(["Global Pulse (Heatmap)", "Volatility (Box Plot)"])
        
        with tab1:
            st.subheader("Weekly 'Rush Hour' Pulse")
            st.write("Visualizing occupancy intensity across every hour of the week.")
            
            df_bonus = df_business.copy()
            df_bonus['Day'] = df_bonus['TIMESTAMP'].dt.day_name()
            df_bonus['Hour'] = df_bonus['TIMESTAMP'].dt.hour
            
            # Aggregate across all buildings
            global_occ = df_bonus.groupby(['Day', 'Hour']).size().reset_index(name='OccupiedCount')
            heatmap_data = global_occ.pivot(index='Hour', columns='Day', values='OccupiedCount')
            days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
            heatmap_data = heatmap_data[days_order]
            
            fig = px.imshow(heatmap_data, aspect="auto", color_continuous_scale="Inferno",
                            title="Global Office Pulse")
            st.plotly_chart(fig, use_container_width=True)
            
        with tab2:
            st.subheader("Occupancy Volatility Analysis")
            st.write("Distribution of hourly occupancy percentages. Taller boxes = High Unpredictability.")
            
            # Box Plot logic
            df_box = df_business.copy()
            df_box['date'] = df_box['TIMESTAMP'].dt.date
            df_box['hour'] = df_box['TIMESTAMP'].dt.hour
            
            seat_occ = df_box.groupby(['AREA', 'SEAT_ID', 'date', 'hour']).size().reset_index(name='minutes')
            seat_occ['pct'] = (seat_occ['minutes']/60)*100
            
            # Avg per Area per hour
            area_hourly = seat_occ.groupby(['AREA', 'date', 'hour'])['pct'].mean().reset_index()
            
            fig = px.box(area_hourly, x='AREA', y='pct', color='AREA',
                         title="Distribution of Hourly Occupancy %")
            st.plotly_chart(fig, use_container_width=True)
