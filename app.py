import pandas as pd
from dash import Dash, dcc, html, Input, Output
import plotly.express as px

# ------------------------------------------------------------------
# 📂 Load all datasets
# ------------------------------------------------------------------
domestic_df = pd.read_excel(r"C:\Users\koushik\OneDrive\Desktop\KLH\SECOND YEAR\SEM-1\DSV\DSV PROJECT\Domestic data (1).xlsx")
foreign_df = pd.read_excel(r"C:\Users\koushik\OneDrive\Desktop\KLH\SECOND YEAR\SEM-1\DSV\DSV PROJECT\Foreign data (1).xlsx")
tariff_df = pd.read_csv(r"C:\Users\koushik\OneDrive\Desktop\KLH\SECOND YEAR\SEM-1\DSV\DSV PROJECT\Telangana Tourism Hotel Tariff  (2).csv")
packages_df = pd.read_csv(r"C:\Users\koushik\OneDrive\Desktop\KLH\SECOND YEAR\SEM-1\DSV\DSV PROJECT\Telangana Tourism Packages (2).csv")

# ------------------------------------------------------------------
# 🧹 Clean and standardize
# ------------------------------------------------------------------
for df in [domestic_df, foreign_df]:
    df.rename(columns={
        "Source.Name": "year",
        "District": "district",
        "Month": "month",
        "Visitors": "visitors"
    }, inplace=True)

    # keep only rows where year is numeric
    df = df[pd.to_numeric(df["year"], errors="coerce").notna()]
    df["year"] = df["year"].astype(int)

    df["month"] = df["month"].astype(str).str.strip()
    df["visitors"] = pd.to_numeric(df["visitors"], errors="coerce").fillna(0)

    # reassign cleaned data back
    if "Domestic" in df.iloc[0].to_string():
        domestic_df = df
    else:
        foreign_df = df


print("✅ Domestic data shape:", domestic_df.shape)
print("✅ Foreign data shape:", foreign_df.shape)
print("✅ Tariff data shape:", tariff_df.shape)
print("✅ Packages data shape:", packages_df.shape)

# ------------------------------------------------------------------
# 🚀 Initialize app
# ------------------------------------------------------------------
app = Dash(__name__)
app.title = "Telangana Tourism Data Dashboard"

# ------------------------------------------------------------------
# 🎨 Layout
# ------------------------------------------------------------------
app.layout = html.Div([
    html.H1("🌴 Telangana Tourism Data Dashboard", style={'textAlign': 'center', 'marginBottom': 30}),

    html.Div([
        html.Label("Select Dataset:", style={'marginRight': '10px'}),
        dcc.Dropdown(
            id='dataset-selector',
            options=[
                {'label': 'Domestic Data', 'value': 'domestic'},
                {'label': 'Foreign Data', 'value': 'foreign'},
                {'label': 'Hotel Tariffs', 'value': 'tariff'},
                {'label': 'Tour Packages', 'value': 'packages'}
            ],
            value='domestic',
            style={'width': '300px'}
        ),
    ], style={'display': 'flex', 'justifyContent': 'center', 'marginBottom': 30}),

    html.Div(id='filters-container', style={'textAlign': 'center', 'marginBottom': 30}),
    dcc.Graph(id='main-graph'),
    html.Div(id='table-container')
])

# ------------------------------------------------------------------
# 🔁 Dynamic Filters (Year + Month)
# ------------------------------------------------------------------
@app.callback(
    Output('filters-container', 'children'),
    Input('dataset-selector', 'value')
)
def update_filters(dataset):
    if dataset in ['domestic', 'foreign']:
        df = domestic_df if dataset == 'domestic' else foreign_df
        years = sorted(df["year"].unique())
        months = df["month"].unique()
        return html.Div([
            html.Label("Filter by Year:"),
            dcc.Dropdown(
                id='year-filter',
                options=[{'label': str(y), 'value': y} for y in years],
                multi=True,
                placeholder="All years",
                style={'width': '200px', 'display': 'inline-block', 'marginRight': '20px'}
            ),
            html.Label("Filter by Month:"),
            dcc.Dropdown(
                id='month-filter',
                options=[{'label': m, 'value': m} for m in months],
                multi=True,
                placeholder="All months",
                style={'width': '200px', 'display': 'inline-block'}
            )
        ])
    else:
        return html.Div([])

# ------------------------------------------------------------------
# 📊 Main Graph and Table
# ------------------------------------------------------------------
@app.callback(
    [Output('main-graph', 'figure'),
     Output('table-container', 'children')],
    [Input('dataset-selector', 'value'),
     Input('year-filter', 'value'),
     Input('month-filter', 'value')]
)
def update_dashboard(dataset, selected_years, selected_months):
    if dataset == 'domestic':
        df = domestic_df.copy()
        title = "Domestic Visitors"
    elif dataset == 'foreign':
        df = foreign_df.copy()
        title = "Foreign Visitors"
    elif dataset == 'tariff':
        df = tariff_df.copy()
        title = "Hotel Tariff Data"
    else:
        df = packages_df.copy()
        title = "Tour Packages Data"

    # ---- Filters for Domestic / Foreign ----
    if dataset in ['domestic', 'foreign']:
        if selected_years:
            df = df[df['year'].isin(selected_years)]
        if selected_months:
            df = df[df['month'].isin(selected_months)]

        if df.empty:
            fig = px.scatter(title=f"No data available for selected filters.")
        else:
            fig = px.bar(df, x='year', y='visitors', color='district',
                         barmode='group', title=f"{title} Over Years")
    else:
        # ---- Tariff / Packages simple visualization ----
        fig = px.histogram(df, x=df.columns[0], title=f"{title} Overview")

    # ---- Table preview ----
    table = html.Div([
        html.H4("📋 Data Preview", style={'marginTop': 30}),
        html.Table([
            html.Thead(html.Tr([html.Th(col) for col in df.columns])),
            html.Tbody([
                html.Tr([html.Td(df.iloc[i][col]) for col in df.columns])
                for i in range(min(len(df), 10))
            ])
        ], style={'margin': 'auto', 'border': '1px solid #ccc'})
    ])

    return fig, table

# ------------------------------------------------------------------
# ▶️ Run app
# ------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
