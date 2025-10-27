import streamlit as st
import pandas as pd
from millify import millify
import altair as alt


@st.cache_data
def load_data(data):
    """
    Loads the Superstore dataset, performs data cleaning and preprocessing,
    and returns a grouped dataframe with year and month columns.
    """
    excel_file_path = data
    df = pd.read_excel(excel_file_path)

    # Convert 'Order Date' to datetime
    df['Order Date'] = pd.to_datetime(df['Order Date'])

    # Keep only specified columns
    columns_to_keep = ['Row ID', 'Order Date', 'Ship Mode', 'Segment', 'Country/Region', 'State/Province', 'Category', 'Sub-Category', 'Sales']
    df = df[columns_to_keep]

    # Drop sales data outside of two year period of interest (2023-01-01 - 2024-12-31)
    start_date = '2023-01-01'
    end_date = '2024-12-31'
    df_filtered = df[(df['Order Date'] >= start_date) & (df['Order Date'] <= end_date)].copy()


    # Group sales by year-month across category, sub-category, state/province, segment and ship mode
    df_filtered['Month_Date'] = df_filtered['Order Date'].dt.to_period('M').dt.to_timestamp()
    grouped_sales = df_filtered.groupby(['Month_Date', 'Category', 'Sub-Category', 'State/Province', 'Segment', 'Ship Mode'])['Sales'].sum().reset_index()

    return grouped_sales


def filter_data(df, segment='All', state='All', ship_mode='All'):
    """
    Filters the dataframe based on the selected segment, state/province, and ship mode,
    and identifies the top 4 subcategories by category based on 2024 sales.

    Args:
        df: The input pandas DataFrame.
        segment: The selected segment value (default is 'All').
        state: The selected state/province value (default is 'All').
        ship_mode: The selected ship mode value (default is 'All').

    Returns:
        A tuple containing:
            - df_filtered (pandas DataFrame): The filtered dataframe.
            - subcategory_dict (dict): A dictionary of top 4 subcategories by category.
    """
    df_filtered = df.copy()

    if segment != 'All':
        df_filtered = df_filtered[df_filtered['Segment'] == segment]

    if state != 'All':
        df_filtered = df_filtered[df_filtered['State/Province'] == state]

    if ship_mode != 'All':
        df_filtered = df_filtered[df_filtered['Ship Mode'] == ship_mode]

    # Identify top 4 subcategories by category based on 2024 sales in the filtered data
    subcategory_dict = {}
    for category in df_filtered['Category'].unique():
        category_df = df_filtered[df_filtered['Category'] == category]
        category_df['Year'] = category_df['Month_Date'].dt.year
        sales_2024 = category_df[category_df['Year'] == 2024].groupby('Sub-Category')['Sales'].sum().reset_index()
        top_subcategories_df = sales_2024.sort_values(by='Sales', ascending=False).head(4)
        top_subcategories = top_subcategories_df['Sub-Category'].tolist()
        subcategory_dict[category] = top_subcategories

    # Filter the dataframe to only include items from the top_subcategories lists
    all_top_subcategories = [item for subcategories in subcategory_dict.values() for item in subcategories]
    df_filtered = df_filtered[df_filtered['Sub-Category'].isin(all_top_subcategories)].copy()

    return df_filtered, subcategory_dict


def get_subcategory_sales_data(df, subcategory):
    """
    Queries the dataframe for a specific sub-category and returns sales metrics and monthly data.

    Args:
        df: The input pandas DataFrame (should be the filtered dataframe).
        subcategory: The sub-category to query.

    Returns:
        A tuple containing:
            - current_year_sales (int)
            - previous_year_sales (int)
            - percent_change (float)
            - monthly_sales_df (pandas DataFrame)
    """
    # Filter for the specific sub-category
    subcategory_df = df[df['Sub-Category'] == subcategory].copy()

    # Group by Month and sum sales
    monthly_sales = subcategory_df.groupby(['Month_Date'])['Sales'].sum().reset_index()

    # Create a complete monthly date range (using datetime, not periods)
    full_date_range = pd.date_range(start='2023-01-01', end='2024-12-01', freq='MS')

    # Reindex to include all months
    monthly_sales = monthly_sales.set_index('Month_Date').reindex(full_date_range, fill_value=0).rename_axis('Month_Date').reset_index()

    # Get current and previous year sales
    monthly_sales['Year'] = monthly_sales['Month_Date'].dt.year
    annual_sales = monthly_sales.groupby('Year')['Sales'].sum()
    previous_year_sales = annual_sales.get(2023, 0)
    current_year_sales = annual_sales.get(2024, 0)

    # Calculate percent change
    if previous_year_sales != 0:
        percent_change = ((current_year_sales - previous_year_sales) / previous_year_sales) * 100
    else:
        percent_change = 0

    # Round sales values to zero decimal places
    current_year_sales = int(current_year_sales)
    previous_year_sales = int(previous_year_sales)
    percent_change = round(percent_change,1)
    monthly_sales['Sales'] = monthly_sales['Sales'].astype(int)

    return current_year_sales, previous_year_sales, percent_change, monthly_sales


def display_line_chart(monthly_sales):
    """
        Draws a line chart with the same styling as your current chart.

        Parameters:
            monthly_sales: A dataframe 'Date' (datetime) and 'Sales' (int)

        Returns:
            alt.Chart: Configured Altair line chart
        """
    # Ensure YearMonth is datetime
    df = monthly_sales.copy()
    month_letters = ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D']

    # Build derived fields
    df['Year'] = df['Month_Date'].dt.year
    df['Month'] = df['Month_Date'].dt.month
    df['Month_YY'] = df['Month_Date'].dt.strftime('%b-%y')
    df['Sales_formatted'] = df['Sales'].apply(lambda x: f"${x:,.0f}")

    # Create chart
    chart = (
        alt.Chart(df)
        .mark_line(point=True)
        .encode(
            x=alt.X(
                'Month:O',
                sort=list(range(1, 13)),
                title='',
                axis=alt.Axis(
                    labelExpr=f"{month_letters}[datum.value - 1]",
                    domain=False,
                    ticks=False
                )
            ),
            y=alt.Y(
                'Sales:Q',
                title='',
                axis=alt.Axis(
                    grid=False,
                    domain=False,
                    ticks=False
                )
            ),
            color=alt.Color(
                'Year:N',
                scale=alt.Scale(domain=[2023, 2024], range=['gray', 'black']),
                legend=None
            ),
            tooltip=[alt.Tooltip('Month_YY:N', title='Month'),
                     alt.Tooltip('Sales_formatted:N', title='Sales')]
        )
        .properties(height=200)
        .configure_axis(grid=False)
        .configure_view(stroke=None)
        .interactive()
    )

    return chart

def display_metric_card(df, subcategory):
    """
    Displays a custom metric card for a given subcategory.

    Args:
        df: The input pandas DataFrame (should be the filtered dataframe).
        subcategory: The sub-category to display the metric card for.
    """
    current_sales, previous_sales, pct_change, monthly_df = get_subcategory_sales_data(df, subcategory)

    percentage_change_colour = "blue" if pct_change >= 0 else "orange"
    percentage_change_arrow = "▲" if pct_change >= 0 else "▼"

    with st.container():

        st.html(f"""
            <div>{subcategory}</div>
            <div style="font-size: 2em; font-weight: bold;">${millify(current_sales, precision=0)}</div>
            <div>
                <span style="color: {percentage_change_colour}; font-weight: bold;">{percentage_change_arrow} {abs(pct_change)}%</span> from previous year <span style="color: grey; font-weight: bold;">(${millify(previous_sales, precision=0)})</span>
            </div>
        """)

        chart = display_line_chart(monthly_df)
        st.altair_chart(chart)

