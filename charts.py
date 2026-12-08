"""
five charts and the interaction (callbacks).

Data and settings are in config.py, small shared functions in helpers.py.
Parts of this file:
  1. The five charts      (each is a small function that returns a Plotly figure)
  2. Callbacks            (what happens when the user clicks or changes a control)

app.py imports this file; importing it registers the callbacks.
"""
import numpy as np
import pandas as pd
import plotly.express as px
from dash import Input, Output, State, callback, ctx, html, no_update

from config import (BAR_BLUE, BLUE_SCALE, GDP_LAST_YEAR, INDICATORS, INK, NAMES,
                    RED_BLUE_SCALE, SELECTED, SOURCES, WARN, YEAR_MAX, YEAR_MIN, data, world)
from helpers import (SCATTER_GROUPS, color_range, countries_in, is_change, mark_selected,
                     number, style_scatter, tidy)


# CHARTS
def fig_map(d, indicator, selected):
    fig = px.choropleth(d, locations="iso_code", color=indicator, hover_name="country", custom_data=["iso_code"],
                        color_continuous_scale=RED_BLUE_SCALE if is_change(indicator) else BLUE_SCALE,
                        range_color=color_range(indicator), labels={indicator: INDICATORS[indicator]})
    fig.update_geos(fitbounds="locations", showframe=False, showcoastlines=False, projection_type="natural earth")
    fig.update_layout(coloraxis_colorbar=dict(orientation="h", y=0, len=0.4, thickness=10, title=""), dragmode="pan")
    # selected countries: thick dark outline
    is_selected = d["iso_code"].isin(selected).to_numpy()
    fig.update_traces(marker_line_color=np.where(is_selected, SELECTED, "white").tolist(),
                      marker_line_width=np.where(is_selected, 2.5, 0.4).tolist(),
                      hovertemplate="<b>%{hovertext}</b><br>" + INDICATORS[indicator] + ": %{z:,.1f}<extra></extra>")
    return fig


def fig_bar(d, indicator, selected):
    """The 8 highest and the 8 lowest countries. All bars blue, selected countries dark."""
    ranked = d.dropna(subset=[indicator]).sort_values(indicator, ascending=False)
    shown = pd.concat([ranked.head(8), ranked.tail(8)]).drop_duplicates("iso_code")
    fig = px.bar(shown, x=indicator, y="country", orientation="h", custom_data=["iso_code"],
                 labels={indicator: INDICATORS[indicator]}, text_auto=".1f")
    fig.update_traces(marker_color=np.where(shown["iso_code"].isin(selected), SELECTED, BAR_BLUE).tolist(),
                      textposition="outside", cliponaxis=False, textfont_size=10,      # numbers at the end of the bars
                      hovertemplate="<b>%{y}</b><br>" + INDICATORS[indicator] + ": %{x:,.1f}<extra></extra>")
    fig.update_yaxes(autorange="reversed", title="", dtick=1, tickfont_size=10)         # show every country name
    return fig


def fig_area(selected, year, mode):
    """Energy mix over time: one small chart per selected country (the world if none is selected)."""
    chosen = data[data["iso_code"].isin(selected[:4] or ["WORLD"])]
    mix = chosen[["country", "year"]].copy()
    for name, (columns, _) in SOURCES.items():                       # one column per energy source
        mix[name] = chosen[columns].sum(axis=1, min_count=1)
    mix = mix.melt(id_vars=["country", "year"], var_name="source", value_name="twh")
    share = mode == "share"
    fig = px.area(mix, x="year", y="twh", color="source", facet_col="country", facet_col_wrap=2, facet_row_spacing=0.18,
                  groupnorm="percent" if share else None,
                  color_discrete_map={name: color for name, (_, color) in SOURCES.items()},
                  category_orders={"country": [NAMES[iso] for iso in selected[:4]]},   # facets in selection order
                  labels={"twh": "Share of energy (%)" if share else "Energy supply (TWh)", "year": ""})
    for trace in fig.data:                                          # thin white edge, fill keeps the source colour
        trace.update(line=dict(width=0.5, color="white"), fillcolor=SOURCES[trace.name][1])
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1], font_color=INK))   # "country=Austria" -> "Austria"
    fig.add_vline(x=year, line_dash="dot", line_color=SELECTED, row="all", col="all")        # the chosen year
    fig.update_xaxes(tickvals=list(range(YEAR_MIN, YEAR_MAX + 1, 15)))                        # few year labels: no overlap
    fig.update_traces(hovertemplate="%{x}: %{y:,.1f}<extra>%{fullData.name}</extra>")
    fig.update_layout(legend=dict(orientation="h", y=-0.25, x=0))                             # legend below the charts
    return fig


def fig_wealth(year, continents, selected):
    """GDP per person vs. energy per person (GDP ends earlier, so the last year with GDP is used)."""
    shown_year = min(year, GDP_LAST_YEAR)
    d = countries_in(shown_year, continents).dropna(
        subset=["gdp_per_capita", "total_energy_per_capita_kwh", "population"])
    fig = px.scatter(mark_selected(d, selected), x="gdp_per_capita", y="total_energy_per_capita_kwh",
                     size="population", size_max=32, hover_name="country", custom_data=["iso_code"], text="label",
                     log_x=True, log_y=True, **SCATTER_GROUPS,
                     labels={"gdp_per_capita": "GDP per person ($)", "total_energy_per_capita_kwh": "kWh per person"})
    style_scatter(fig)
    fig.update_traces(hovertemplate="<b>%{hovertext}</b><br>GDP per person: $%{x:,.0f}<br>Energy per person: %{y:,.0f} kWh<extra></extra>")
    fig.update_xaxes(dtick=1)               # log axes: one tick per power of ten (1k, 10k, 100k)
    fig.update_yaxes(dtick=1)
    if shown_year != year:
        fig.add_annotation(text=f"GDP data end in {GDP_LAST_YEAR}: showing {GDP_LAST_YEAR}", x=1, y=0,
                           xref="paper", yref="paper", xanchor="right", showarrow=False, font_color=WARN)
    return fig


def fig_renewables(d, selected):
    """Renewables share vs. carbon intensity of electricity. Dot size = nuclear share."""
    d = d.dropna(subset=["renewables_electricity_share_pct", "electricity_carbon_intensity_gco2eq_per_kwh"])
    d = mark_selected(d, selected).assign(nuclear=d["nuclear_electricity_share_pct"].fillna(0) + 2)
    fig = px.scatter(d, x="renewables_electricity_share_pct", y="electricity_carbon_intensity_gco2eq_per_kwh",
                     size="nuclear", size_max=18, hover_name="country", custom_data=["iso_code"], text="label",
                     **SCATTER_GROUPS,
                     labels={"renewables_electricity_share_pct": "Renewables share of electricity (%)",
                             "electricity_carbon_intensity_gco2eq_per_kwh": "gCO2e per kWh"})
    style_scatter(fig)
    fig.update_traces(hovertemplate="<b>%{hovertext}</b><br>Renewables: %{x:.1f}% of electricity<br>Carbon intensity: %{y:,.0f} gCO2e/kWh<extra></extra>")
    return fig


# CALLBACKS
# Dash runs automatically when an Input changes;
# its return value goes into the Output (State = only read, does not trigger).
CLICK_CHARTS = ["map", "bar", "wealth", "renewables"]    # the charts where a click selects a country


# click on a country in the map, the bars or a scatter plot (or clear) -> change the selection
@callback(
    Output("selected", "value"),
    *[Output(chart, "clickData") for chart in CLICK_CHARTS],
    *[Input(chart, "clickData") for chart in CLICK_CHARTS],
    Input("clear", "n_clicks"),
    State("selected", "value"),
    prevent_initial_call=True,
)
def select_country(*args):
    *clicks, _clear, selected = args
    reset = (None,) * len(CLICK_CHARTS)       # clickData is reset, otherwise a second click would do nothing
    if ctx.triggered_id == "clear":
        return ([], *reset)
    click = dict(zip(CLICK_CHARTS, clicks))[ctx.triggered_id]
    if not click or not click.get("points"):
        return (no_update,) * (len(CLICK_CHARTS) + 1)
    iso = click["points"][0]["customdata"][0]           # the country code stored in the chart
    selected = list(selected or [])
    if iso in selected:
        selected.remove(iso)                            # clicked again = deselect
    else:
        selected.append(iso)
    return (selected, *reset)


# any control changed -> redraw all five charts
@callback(
    Output("map", "figure"), Output("bar", "figure"), Output("area", "figure"),
    Output("wealth", "figure"), Output("renewables", "figure"),
    Input("indicator", "value"), Input("year", "value"), Input("continents", "value"),
    Input("selected", "value"), Input("area-mode", "value"),
)
def draw_charts(indicator, year, continents, selected, area_mode):
    selected = selected or []
    d = countries_in(year, continents)
    map_note = ("Blue = increase, red = decrease, white = no data" if is_change(indicator)
                else "Darker = higher, white = no data")
    return (
        tidy(fig_map(d, indicator, selected), f"{INDICATORS[indicator]}, {year}", map_note,
             "Indicator, Year, Continents"),
        tidy(fig_bar(d, indicator, selected), f"Highest and lowest 8 countries, {year}",
             "Dark = selected", "Indicator, Year, Continents", right=45),
        tidy(fig_area(selected, year, area_mode), "Energy mix over time",
             "Dotted line = year", "Countries, Energy mix", top=82),
        tidy(fig_wealth(year, continents, selected), f"Wealth and energy use, {min(year, GDP_LAST_YEAR)}",
             "Size = population", "Year, Continents, Countries"),
        tidy(fig_renewables(d, selected), f"Renewables and carbon intensity, {year}",
             "Size = nuclear share", "Year, Continents, Countries"),
    )


# key facts: small tiles (label + big number) in the side panel
def tile(label, value, note=""):
    return html.Div([html.Div(label, className="tile-label"), html.Div(value, className="tile-value"),
                     html.Div(note, className="tile-note")], className="tile")


@callback(
    Output("facts", "children"),
    Input("indicator", "value"), Input("year", "value"), Input("continents", "value"), Input("selected", "value"),
)
def show_facts(indicator, year, continents, selected):
    d = countries_in(year, continents).dropna(subset=[indicator])
    if d.empty:
        return [html.Div("No data for this selection.", className="tile-note")]
    high, low = d.loc[d[indicator].idxmax()], d.loc[d[indicator].idxmin()]
    world_value = world.loc[year, indicator] if year in world.index else None
    facts = [tile("Highest", number(high[indicator]), high["country"]),
             tile("Lowest", number(low[indicator]), low["country"]),
             tile("Median", number(d[indicator].median()), f"{len(d)} countries"),
             tile("World", number(world_value) if pd.notna(world_value) else "–", "global value")]
    for iso in (selected or [])[:4]:                     # value and rank of each selected country
        row = d[d["iso_code"] == iso]
        if row.empty:
            facts.append(tile(NAMES[iso], "no data"))
        else:
            rank = int((d[indicator] > row.iloc[0][indicator]).sum()) + 1
            facts.append(tile(NAMES[iso], number(row.iloc[0][indicator]), f"rank {rank} of {len(d)}"))
    return facts


# play button: a timer moves the year slider forward
@callback(Output("timer", "disabled"), Output("play", "children"), Input("play", "n_clicks"), State("timer", "disabled"))
def play_pause(n_clicks, timer_disabled):
    if not n_clicks:
        return True, "▶ Play"
    return (not timer_disabled), ("▶ Play" if not timer_disabled else "⏸ Pause")


@callback(Output("year", "value"), Input("timer", "n_intervals"), State("year", "value"), prevent_initial_call=True)
def next_year(_n, year):
    return YEAR_MIN if year >= YEAR_MAX else year + 1
