import streamlit as st
from utils import load_data, filter_data, get_subcategory_sales_data, display_metric_card


# Get the data for this visualisation
df = load_data("data.xls")

# Set the page configuration to wide mode
st.set_page_config(layout="wide")

# Add the sidebar
st.sidebar.title("Superstore KPI Dashboard")
st.sidebar.markdown("""
This dashboard provides you with an overview of the top four sub-categories within each category.

It shows the value for the most recent year (2024), the prior year (2023), and the percent change from the prior to the most recent.

**Black** represents the most recent year (2024)\\
:gray[**Gray** represents the prior year (2023)]
""")

# Add the filter form to the sidebar
with st.sidebar.form("filter_form", border=False):

    # Get unique values for Segment, State/Province, and Ship Mode
    segments = ['All'] + df['Segment'].unique().tolist()
    states = ['All'] + df['State/Province'].unique().tolist()
    ship_modes = ['All'] + df['Ship Mode'].unique().tolist()

    # Create the selectbox filters
    selected_segment = st.selectbox("Segment", segments)
    selected_state = st.selectbox("State/Province", states)
    selected_ship_mode = st.selectbox("Ship Mode", ship_modes)

    # Add a submit button
    submit_button = st.form_submit_button("Filter Data")

st.sidebar.markdown("Inspiration: [Superstore KPI Dashboard - Kevin Flerlage](https://www.flerlagetwins.com/2025/08/new-viz-superstore-kpi-dashboard-based.html)")

# This ensures the filtered_df is updated based on the selected values when the button is clicked
filtered_df, subcategory_dict = filter_data(df, selected_segment, selected_state, selected_ship_mode)

# Display the metric cards in a grid layout
for category, subcategories in subcategory_dict.items():
    category_col, *cols = st.columns([1] + [4] * 4, vertical_alignment="center") # Create 4 columns for subcategories
    with category_col:
        # Simplified HTML and styling for vertical orientation and centering
        st.html(f"<div style='transform: rotate(-90deg); white-space: nowrap;'><h2>{category}</h2></div>")
    for i in range(4):  # Iterate through 4 columns
        with cols[i]:
            if i < len(subcategories) and subcategories[i] is not None:
                display_metric_card(filtered_df, subcategories[i])
            else:
                # Display a blank space if no subcategory exists for this position
                st.empty()


