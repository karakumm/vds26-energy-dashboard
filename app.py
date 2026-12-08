"""
The page layout and the start of the dashboard.     python app.py

The charts and the interaction are in charts.py. This file only says WHERE things are on the page:
a header with page buttons, a filter bar and three pages (map & ranking, energy mix, compare countries).
"""
import socket
import threading
import webbrowser

from dash import Dash, Input, Output, callback, clientside_callback, ctx, dcc, html

import charts 
from config import CONTINENTS, DEFAULT_YEAR, INDICATORS, NAMES, YEAR_MAX, YEAR_MIN, folder

def card(*children, grow=1, extra="", **style):
    """A rounded white box (look in assets/style.css). `grow` = relative size next to the other boxes."""
    return html.Div(children, className=f"card {extra}", style={"flex": grow if grow else "0 0 auto", **style})


def graph(graph_id):
    """A chart. It fills its card, and the cards fill the page, so everything fits on one screen."""
    return dcc.Graph(id=graph_id, style={"flex": "1 1 0", "minHeight": 0}, config={"displaylogo": False, "scrollZoom": True})


def head(eyebrow, text, right=None):
    """Small grey label + one sentence above a chart; `right` = optional widget on the right."""
    return html.Div([html.Div([html.Div(eyebrow, className="eyebrow"), html.Div(text, className="card-note")]), right],
                    className="card-head")


def control(width, label, widget):
    return html.Div([html.Div(label, className="label"), widget], className="f", style={"flex": width})


HIGHLIGHTS = [
    ("1 · Where is electricity clean?", "Map & ranking", "Indicator = Low-carbon share of electricity", "24 of 195",
     "countries get at least 90% of their electricity from low-carbon sources, while 44 get under 10%. The median country in Europe "
     "(71%) and South America (66%) is far ahead of Asia (21%) and North America (13%). Worldwide the share rose from 33% (2010) to 41% (2024)."),
    ("1 · Who is changing fastest?", "Map & ranking", "Indicator = Change in low-carbon share, 10 years", "+54 points",
     "Liberia gained most over ten years among countries with 5M+ people, ahead of Lebanon (+43), Palestine (+39), the Netherlands (+38) "
     "and Belarus (+37). Big falls: Mali (-39), Congo (-34), Ghana (-27) and Cambodia (-26). The ranking shows the top and bottom 8 of these countries."),
    ("2 · Is the world's energy mix changing?", "Energy mix", "Countries to compare: none = World",  "87% fossil",
     "Coal, oil and gas still supply 87% of world energy in 2024 (90% in 1990). Oil fell from 41% to 34% and gas grew from 21% to 25%; "
     "wind and solar grew from almost 0 to 2.8%. Austria is different: coal 18% to 9%, hydro 15%, wind and solar 5.6%."),
    ("3 · Do richer countries use more energy?", "Wealth and energy use", "Hover Iceland, Switzerland, Qatar", "r = 0.94",
     "GDP and energy per person rise together (correlation of the logs, 165 countries, 2022). Exceptions: Iceland, Trinidad and Tobago and "
     "Turkmenistan use far more than their income suggests; Switzerland and Sri Lanka far less. Qatar: $132k and 197,000 kWh per person."),
    ("4 · Do renewables cut carbon intensity?", "Renewables and carbon intensity", "Hover Turkey, Vietnam, Norway", "86 vs 643 g",
     "Countries with 80%+ renewable electricity emit a median 86 gCO2e/kWh, those under 10% emit 643 (correlation -0.88). No country below "
     "20% renewables gets under 150 g. Bosnia, Turkey, Vietnam, Myanmar and Madagascar have 40-60% renewables but still over 400 g, so the rest of their electricity must be carbon-heavy."),
]


def highlight(title, chart, tip, number, text):
    """One finding: research question, big number, explanation, and where in the dashboard to see it."""
    return card(html.Div(title, className="eyebrow"), html.Div(number, className="hl-number"), html.Div(text, className="hl-text"),
                html.Div([html.B("See it: "), f"{chart} · {tip}"], className="card-note", style={"marginTop": "auto"}), justifyContent="flex-start")


country_options = sorted(({"label": name, "value": iso} for iso, name in NAMES.items() if iso != "WORLD"),
                         key=lambda option: option["label"])

# the three pages (each fits on the screen) and the buttons that switch between them
PAGES = [("overview", "Map & ranking"), ("trends", "Trends & relationships"), ("highlights", "Highlights")]

app = Dash(__name__, assets_folder=str(folder / "assets"), title="Energy dashboard")   # assets/style.css = whole look
app.layout = html.Div(className="app", children=[
    # header with the page buttons
    html.Div(className="top", children=[
        html.Div([html.Div("Interactive dashboard · Our World in Data", className="eyebrow"),
                  html.H1("Energy transition", className="title"),
                  html.Div("How countries generate and use energy. Click countries in any chart to compare them "
                           "(dark = selected).", className="subtitle")]),
        html.Div([html.Button(label, id=f"nav-{key}", n_clicks=0, className="pill") for key, label in PAGES], className="nav"),
    ]),

    # filters that stay on every page
    card(
        control(2, "Indicator (map, ranking)", dcc.Dropdown(id="indicator", clearable=False, value="low_carbon_electricity_share_pct",
                                                            options=[{"label": l, "value": c} for c, l in INDICATORS.items()])),
        control(3, "Year (all charts)", dcc.Slider(id="year", min=YEAR_MIN, max=YEAR_MAX, step=1, value=DEFAULT_YEAR,
                                                   marks={y: str(y) for y in range(YEAR_MIN, YEAR_MAX + 1, 5)})),
        html.Button("▶ Play", id="play", n_clicks=0, className="btn primary"),
        control(2, "Continents (not the energy mix)", dcc.Dropdown(id="continents", multi=True, placeholder="All", options=CONTINENTS)),
        control(3, "Countries to compare", dcc.Dropdown(id="selected", multi=True, value=["AUT"], options=country_options)),
        html.Button("Clear", id="clear", n_clicks=0, className="btn"),
        grow=0, extra="filters",
    ),

    # the pages: only the active one is shown
    html.Div(className="pages", children=[
        html.Div(id="page-overview", className="page", children=[
            card(graph("map"), grow=2.3),
            html.Div(className="col", style={"flex": 1}, children=[
                card(graph("bar"), grow=1.25),
                card(head("Key facts", "For the year and filters above"), html.Div(id="facts", className="tiles"), grow=1.2),
            ]),
        ]),
        html.Div(id="page-trends", className="page hidden", style={"flexDirection": "column"}, children=[
            html.Div(className="page", style={"flex": "0 1 540px"}, children=[
            card(head("Display as", "",
                      dcc.RadioItems(id="area-mode", value="share", inline=True, inputStyle={"marginLeft": "10px", "marginRight": "4px"},
                                     options=[{"label": "Share %", "value": "share"}, {"label": "TWh", "value": "abs"}])),
                 graph("area"), grow=1.15),
            card(graph("wealth"), grow=1),
            card(graph("renewables"), grow=1),
            ]),
            card(html.Div([html.B("Tip: "), "click a dot in either scatter plot (or a country on the map) to add it to the energy mix. "
                           "The wealth chart uses the latest year with GDP data (2022)."], className="card-note"), grow=0),
        ]),
        html.Div(id="page-highlights", className="page grid hidden",
                 children=[highlight(*h) for h in HIGHLIGHTS] + [card(
                     html.Div("Read with care", className="eyebrow"),
                     html.Ul([html.Li("Correlation is not causation: rich countries use more energy, but the data cannot say why."),
                              html.Li("Medians per continent count every country equally, small islands too."),
                              html.Li("Electricity data are sparse before 2000 and for 2025; GDP ends in 2022; Ukraine has no 2024 data."),
                              html.Li("Numbers on this page are fixed text from the 2026-09-10 release.")], className="hl-text"))]),
    ]),
    dcc.Interval(id="timer", interval=1100, disabled=True),     # timer of the play button
    html.Div(id="resize-dummy", style={"display": "none"}),
])


# switch page: show one page, mark its button
@callback(
    *[Output(f"page-{key}", "className") for key, _ in PAGES], *[Output(f"nav-{key}", "className") for key, _ in PAGES],
    *[Input(f"nav-{key}", "n_clicks") for key, _ in PAGES],
)
def switch_page(*_clicks):
    current = ctx.triggered_id.removeprefix("nav-") if ctx.triggered_id else "overview"
    kind = {"highlights": "page grid"}                  # the highlights page is a grid of cards
    return ([(kind.get(key, "page") + ("" if key == current else " hidden")) for key, _ in PAGES]
            + [("pill active" if key == current else "pill") for key, _ in PAGES])


# charts drawn while hidden have no size: after a page switch tell the browser to resize them
clientside_callback("function(a,b,c){ setTimeout(function(){ window.dispatchEvent(new Event('resize')); }, 150); return ''; }",
                    Output("resize-dummy", "children"),
                    *[Input(f"nav-{key}", "n_clicks") for key, _ in PAGES])


def free_port(first=8050):
    """First free port from 8050 on (so the dashboard can run twice at the same time)."""
    for port in range(first, first + 50):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return first


if __name__ == "__main__":
    port = free_port()
    print(f"Dashboard running at http://127.0.0.1:{port}  (close this window to stop it)")
    threading.Timer(1.5, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start() 
    app.run(port=port, debug=False)
