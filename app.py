"""
Starts the dashboard and decides where everything sits on the page.     python app.py

The task says a dashboard has to fit on one screen, so everything is on one page:
    at the top      title, the main message and the "Key findings" button
    below it        the filters
    first row       world map and ranking
    second row      energy mix, wealth and energy, renewables and carbon intensity

The charts and their callbacks are in charts.py. Only the small callback for the findings buttons is here.
"""
import threading
import webbrowser

from dash import ALL, Dash, Input, Output, callback, ctx, dcc, html

# We never call charts here, but importing it is what switches its callbacks on
import charts  # noqa: F401
from config import CONTINENTS, DEFAULT_YEAR, INDICATORS, NAMES, YEAR_MAX, YEAR_MIN, folder

PORT = 8050


def card(*children, grow=1):
    """A white box. grow says how wide it is compared to the other boxes in the same row."""
    return html.Div(children, className="card", style={"flex": grow})


def graph(chart_id):
    """An empty chart. The callback in charts.py fills it."""
    return dcc.Graph(id=chart_id, className="graph", config={"displaylogo": False, "scrollZoom": True})


def control(label, widget, grow):
    """One filter with a small label above it."""
    return html.Div([html.Div(label, className="label"), widget], style={"flex": grow})


# The main message, shown under the title so everyone sees it without opening the panel
HEADLINE = ("Electricity is getting cleaner (41% low-carbon in 2024), "
            "but 87% of the world's energy still comes from fossil fuels.")

# The text of the "Key findings" panel. We checked every number with insights.py.
# Each finding also has a view: the filter settings that show it on the dashboard.
# The "Show on dashboard" button under a finding switches to that view.
FINDINGS = [
    ("1 · Where is electricity clean?",
     "In 2024, 24 of 195 countries get at least 90% of their electricity from low-carbon sources, while 44 get under 10%. "
     "The median country in Europe (71%) and South America (66%) is far ahead of Asia (20%) and North America (13%). "
     "Worldwide the share rose from 33% (2010) to 41% (2024).",
     dict(indicator="low_carbon_electricity_share_pct", year=2024, continents=None, selected=[])),
    ("1 · Who is changing fastest?",
     "Among countries with 5M+ people, Liberia gained most in ten years (+54 points), ahead of Lebanon (+43), Palestine (+39), "
     "the Netherlands (+38) and Belarus (+36). Big falls: Mali (-39), Congo (-34), Ghana (-27) and Cambodia (-25).",
     dict(indicator="low_carbon_electricity_share_pct_change_10y", year=2024, continents=None, selected=["LBR", "NLD", "MLI"])),
    ("2 · Is the world's energy mix changing?",
     "Coal, oil and gas still supply 87% of world energy in 2024 (90% in 1990). Oil fell from 41% to 34%, gas grew from 21% to 25%, "
     "wind and solar grew from almost 0 to 2.8%. Austria: coal 18% to 9%, hydro 15%, wind and solar 5.6%.",
     dict(indicator="fossil_fuels_energy_share_pct", year=2024, continents=None, selected=[])),
    ("3 · Do richer countries use more energy?",
     "Yes: GDP and energy per person rise together (r = 0.94 on log scales, 165 countries, 2022). Iceland, Trinidad and Tobago "
     "and Turkmenistan use far more than their income suggests, Switzerland and Sri Lanka far less.",
     dict(indicator="total_energy_per_capita_kwh", year=2022, continents=None, selected=["ISL", "TKM", "CHE", "LKA"])),
    ("4 · Do renewables cut carbon intensity?",
     "Countries with 80%+ renewable electricity emit a median 86 gCO2e/kWh, those under 10% emit 643 (r = -0.88). "
     "Bosnia, Turkey, Vietnam, Myanmar and Madagascar have 40-60% renewables but still over 400 g. "
     "France has only 27% renewables but just 40 g, because 68% of its electricity is nuclear (big dot).",
     dict(indicator="electricity_carbon_intensity_gco2eq_per_kwh", year=2024, continents=None, selected=["FRA", "TUR"])),
]
CAVEATS = [
    "Correlation is not causation: rich countries use more energy, but the data cannot say why.",
    "Continent medians count every country equally, small islands too.",
    "Electricity data are sparse before 2000 and for 2025. GDP ends in 2022.",
    "The energy mix by source exists only for about 80 countries.",
    "Source: Our World in Data, Energy Dataset, release 2026-09-10.",
]

# The panel uses the HTML <details> tag: the browser opens and closes it by itself.
# Only the "Show on dashboard" buttons need a callback, show_finding at the end of this file.
findings_panel = html.Details(className="findings", children=[
    html.Summary("Key findings"),
    html.Div(className="findings-box", children=[
        *[html.Div([html.B(question), html.P(text),
                    html.Button("Show on dashboard", id={"type": "show", "index": number}, className="show")])
          for number, (question, text, _view) in enumerate(FINDINGS)],
        html.B("Read with care"),
        html.Ul([html.Li(caveat) for caveat in CAVEATS]),
    ]),
])

# All countries for the "Countries to compare" dropdown, sorted by name
country_options = [{"label": name, "value": code} for code, name in NAMES.items() if code != "WORLD"]
country_options.sort(key=lambda option: option["label"])

indicator_options = [{"label": label, "value": column} for column, label in INDICATORS.items()]

app = Dash(__name__, assets_folder=str(folder / "assets"), title="Energy transition dashboard")
app.layout = html.Div(className="app", children=[
    # Title, data source and the findings button
    html.Div(className="top", children=[
        html.Div([
            html.H1("Energy transition: who is moving away from fossil fuels?"),
            html.Div(HEADLINE, className="headline"),
            html.Div("Data: Our World in Data, Energy Dataset (release 2026-09-10). "
                     "Click a country in any chart to select it (dark = selected).", className="note"),
        ]),
        findings_panel,
    ]),

    # The filters. Every chart listens to them.
    html.Div(className="card filters", children=[
        control("Indicator (map and ranking)",
                dcc.Dropdown(id="indicator", options=indicator_options,
                             value="low_carbon_electricity_share_pct", clearable=False), grow=3),
        control("Year",
                dcc.Slider(id="year", min=YEAR_MIN, max=YEAR_MAX, step=1, value=DEFAULT_YEAR,
                           marks={year: str(year) for year in range(YEAR_MIN, YEAR_MAX + 1, 5)}), grow=4),
        control("Continents",
                dcc.Dropdown(id="continents", options=CONTINENTS, multi=True, placeholder="All"), grow=2),
        control("Countries to compare",
                dcc.Dropdown(id="selected", options=country_options, multi=True, value=["AUT"]), grow=3),
        html.Button("Clear", id="clear", className="button"),
    ]),

    # First row: where do countries stand today?
    html.Div(className="row", children=[card(graph("map"), grow=2), card(graph("bar"), grow=1)]),
    # Second row: how did they get there, and what is it connected to?
    html.Div(className="row", children=[card(graph("area")), card(graph("wealth")), card(graph("renewables"))]),
])


@callback(
    Output("indicator", "value"), Output("year", "value"), Output("continents", "value"),
    Output("selected", "value", allow_duplicate=True),   # select_country in charts.py also sets the selection
    Input({"type": "show", "index": ALL}, "n_clicks"),   # ALL = listen to every "Show on dashboard" button
    prevent_initial_call=True,
)
def show_finding(clicks):
    """Runs when someone presses "Show on dashboard" under a finding.
    It sets all four filters to the view of that finding, and draw_charts then redraws the charts by itself.
    The panel is closed by the small script in assets/close_findings.js, so the charts are visible."""
    view = FINDINGS[ctx.triggered_id["index"]][2]
    return view["indicator"], view["year"], view["continents"], view["selected"]


if __name__ == "__main__":
    print(f"Dashboard running at http://127.0.0.1:{PORT}  (close this window to stop it)")
    # Open the browser 1.5 seconds later, when the server is ready
    threading.Timer(1.5, lambda: webbrowser.open(f"http://127.0.0.1:{PORT}")).start()
    app.run(port=PORT, debug=False)
