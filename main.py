### main.py
"""
Dash app: CSV/XLSX Visualizer with Dash Ag-Grid
- Allows only CSV/XLSX uploads
- Restricts file size to 5 MB
- Preview data in Ag-Grid
- Create simple charts (line, scatter, histogram, bar)
"""

import base64
import io
import pandas as pd

import dash
from dash import dcc, html, Input, Output, State
import dash_bootstrap_components as dbc
import dash_ag_grid as dag
import plotly.express as px

# ---------- App setup ----------
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
app.title = "Data Visualizer"
server = app.server

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB in bytes


# ---------- Helpers ----------
def parse_contents(contents, filename):
    content_type, content_string = contents.split(',')
    decoded = base64.b64decode(content_string)

    # File size check
    if len(decoded) > MAX_FILE_SIZE:
        return None, f"File too large ({len(decoded)/1024/1024:.2f} MB). Max allowed size is 5 MB."

    # File type check
    if not filename.lower().endswith(('.csv', '.xls', '.xlsx')):
        return None, "Unsupported file type. Upload only .csv or .xlsx files."

    try:
        if filename.lower().endswith('.csv'):
            df = pd.read_csv(io.StringIO(decoded.decode('utf-8')))
        else:  # .xls or .xlsx
            df = pd.read_excel(io.BytesIO(decoded))
    except Exception as e:
        return None, f"Error parsing file: {e}"

    return df, None


# ---------- Layout ----------
app.layout = dbc.Container(
    [
        html.H2("CSV / XLSX Visualizer", className="my-3"),

        dcc.Upload(
            id='upload-data',
            children=dbc.Button("Upload CSV / XLSX", color="primary"),
            multiple=False,
            style={'marginBottom': '10px'}
        ),

        html.Div(id='file-info', className='mb-2'),

        dbc.Row(
            [
                dbc.Col(
                    [
                        html.H6('Data Preview'),
                        dag.AgGrid(
                            id="data-grid",
                            columnDefs=[],
                            rowData=[],
                            defaultColDef={
                                "resizable": True,
                                "sortable": True,
                                "filter": True,
                            },
                            dashGridOptions={"pagination": True, "paginationPageSize": 20},
                            style={"height": "400px", "width": "100%"},
                        ),
                    ],
                    md=12,
                ),
            ]
        ),

        html.Hr(),

        dbc.Row(
            [
                dbc.Col(
                    [
                        html.Label('Chart type'),
                        dcc.Dropdown(
                            id='chart-type',
                            options=[
                                {'label': 'Line', 'value': 'line'},
                                {'label': 'Scatter', 'value': 'scatter'},
                                {'label': 'Bar', 'value': 'bar'},
                                {'label': 'Histogram', 'value': 'hist'},
                            ],
                            value='line'
                        ),

                        html.Br(),

                        html.Label('X column'),
                        dcc.Dropdown(id='x-col', placeholder='Select X column'),

                        html.Br(),

                        html.Label('Y column (for line/scatter/bar)'),
                        dcc.Dropdown(id='y-col', placeholder='Select Y column'),
                    ], md=4
                ),

                dbc.Col(
                    [
                        dcc.Graph(id='graph-output')
                    ], md=8
                )
            ]
        ),

        # Hidden store for dataframe
        dcc.Store(id='stored-data')
    ],
    fluid=True,
)


# ---------- Callbacks ----------
@app.callback(
    Output('file-info', 'children'),
    Output('stored-data', 'data'),
    Output('data-grid', 'columnDefs'),
    Output('data-grid', 'rowData'),
    Input('upload-data', 'contents'),
    State('upload-data', 'filename'),
)
def handle_upload(contents, filename):
    if contents is None:
        return '', None, [], []

    df, err = parse_contents(contents, filename)
    if err:
        return dbc.Alert(err, color='danger'), None, [], []

    # Store full dataframe as JSON
    try:
        store = df.to_json(date_format='iso', orient='split')
    except Exception:
        store = df.to_csv(index=False)

    info = html.Div([
        html.Strong(filename), html.Span(f' — {df.shape[0]:,} rows × {df.shape[1]:,} columns')
    ])

    columnDefs = [{"headerName": c, "field": c} for c in df.columns]
    rowData = df.to_dict("records")

    return info, store, columnDefs, rowData


@app.callback(
    Output('x-col', 'options'),
    Output('y-col', 'options'),
    Input('stored-data', 'data')
)
def update_columns(store_json):
    if not store_json:
        return [], []

    try:
        df = pd.read_json(store_json, orient='split')
    except Exception:
        df = pd.read_csv(io.StringIO(store_json))

    cols = [{'label': c, 'value': c} for c in df.columns]
    return cols, cols


@app.callback(
    Output('graph-output', 'figure'),
    Input('chart-type', 'value'),
    Input('x-col', 'value'),
    Input('y-col', 'value'),
    State('stored-data', 'data')
)
def create_graph(chart_type, x_col, y_col, store_json):
    empty_fig = {
        'data': [], 'layout': {
            'xaxis': {'visible': False}, 'yaxis': {'visible': False},
            'annotations': [{'text': 'Upload a file and select columns to see a chart',
                             'xref': 'paper', 'yref': 'paper',
                             'showarrow': False, 'font': {'size': 14}}]
        }
    }

    if not store_json:
        return empty_fig

    try:
        df = pd.read_json(store_json, orient='split')
    except Exception:
        df = pd.read_csv(io.StringIO(store_json))

    try:
        if chart_type == 'hist':
            if x_col is None:
                return empty_fig
            fig = px.histogram(df, x=x_col, marginal='rug', nbins=30, title=f'Histogram of {x_col}')
            return fig

        if chart_type in ('line', 'scatter', 'bar'):
            if x_col is None or y_col is None:
                return empty_fig

            if chart_type == 'line':
                fig = px.line(df, x=x_col, y=y_col, title=f'{y_col} by {x_col}')
            elif chart_type == 'scatter':
                fig = px.scatter(df, x=x_col, y=y_col, title=f'{y_col} vs {x_col}', trendline='ols')
            else:  # bar
                fig = px.bar(df, x=x_col, y=y_col, title=f'{y_col} by {x_col}')

            return fig
    except Exception as e:
        return {
            'data': [],
            'layout': {'annotations': [{'text': f'Error creating chart: {e}', 'showarrow': False}]}}

    return empty_fig


# ---------- Run ----------
if __name__ == '__main__':
    app.run(host="0.0.0.0", port=8050, debug=False)
