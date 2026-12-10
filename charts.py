"""
The five charts and the interaction (callbacks).

Data and settings are in config.py, small shared functions in helpers.py.
Parts of this file:
  1. The five charts   (each function returns one Plotly figure)
  2. Callbacks         (what happens when the user clicks or changes a filter)

app.py imports this file; importing it registers the callbacks.
"""
import numpy as np
import pandas as pd
import plotly.express as px
from dash import Input, Output, State, callback, ctx, no_update

from config import (BAR_BLUE, BLUE_SCALE, GDP_LAST_YEAR, INDICATORS, INK, NAMES, NO_DATA,
                    RED_BLUE_SCALE, SELECTED, SOURCES, WARN, YEAR_MAX, YEAR_MIN, data)
from helpers import color_range, countries_in, is_change, mark_selected, tidy

TOP_N = 5          # the ranking shows the TOP_N highest and the TOP_N lowest countries
MAX_FACETS = 2     # the energy mix shows at most this many countries side by side


# 1. CHARTS
def fig_map(d, indicator, selected):
    """World map. Colour = value of the indicator. Selected countries get a dark outline."""
    change = is_change(indicator)
    fig = px.choropleth(d, locations="iso_code", color=indicator, hover_name="country", custom_data=["iso_code"],
                        color_continuous_scale=RED_BLUE_SCALE if change else BLUE_SCALE,   # diverging for change
                        range_color=color_range(indicator), labels={indicator: INDICATORS[indicator]})
    fig.update_geos(fitbounds="locations", showframe=False, showcoastlines=False, projection_type="natural earth")
    if d["continent"].nunique() == 6:      # whole world: countries without data grey, Antarctica cut off
        fig.update_geos(showland=True, landcolor=NO_DATA, fitbounds=False,
                        lataxis_range=[-56, 84], lonaxis_range=[-170, 190])
    selected_rows = d["iso_code"].isin(selected)
    fig.update_traces(marker_line_color=np.where(selected_rows, SELECTED, "white").tolist(),
                      marker_line_width=np.where(selected_rows, 2.5, 0.4).tolist(),
                      hovertemplate="<b>%{hovertext}</b><br>%{z:,.1f}<extra></extra>")
    fig.update_layout(coloraxis_colorbar=dict(orientation="h", y=0, len=0.4, thickness=10, title=""), dragmode="pan")
    return fig


def fig_bar(d, indicator, selected):
    """Ranking: the TOP_N highest and TOP_N lowest countries. All bars blue, selected countries dark."""
    ranked = d.dropna(subset=[indicator]).sort_values(indicator, ascending=False)
    shown = pd.concat([ranked.head(TOP_N), ranked.tail(TOP_N)]).drop_duplicates("iso_code")
    fig = px.bar(shown, x=indicator, y="country", orientation="h", custom_data=["iso_code"], text_auto=".1f",
                 labels={indicator: INDICATORS[indicator], "country": ""})
    fig.update_traces(marker_color=np.where(shown["iso_code"].isin(selected), SELECTED, BAR_BLUE).tolist(),
                      textposition="outside", cliponaxis=False)
    fig.update_yaxes(autorange="reversed")            # highest at the top
    return fig


def fig_area(selected, year):
    """Energy mix over time as a share of total energy (100% stacked area), one small chart per country."""
    chosen_countries = selected[:MAX_FACETS] or ["WORLD"]          # nothing selected -> show the world
    chosen = data[data["iso_code"].isin(chosen_countries)]
    mix = chosen[["country", "year"]].copy()
    for source, (columns, _) in SOURCES.items():                   # one column per energy source
        mix[source] = chosen[columns].sum(axis=1, min_count=1)
    mix = mix.melt(id_vars=["country", "year"], var_name="source", value_name="twh")   # long format for Plotly
    fig = px.area(mix, x="year", y="twh", color="source", facet_col="country", groupnorm="percent",
                  color_discrete_map={source: color for source, (_, color) in SOURCES.items()},
                  category_orders={"country": [NAMES[iso] for iso in chosen_countries]},
                  labels={"twh": "Share of energy (%)", "year": ""})
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1], font_color=INK))   # "country=Austria" -> "Austria"
    fig.add_vline(x=year, line_dash="dot", line_color=SELECTED)                               # the chosen year
    fig.update_xaxes(tickvals=list(range(YEAR_MIN, YEAR_MAX + 1, 10)))
    fig.update_traces(line_width=0.5, hovertemplate="%{x}: %{y:.1f}%<extra>%{fullData.name}</extra>")
    fig.for_each_trace(lambda trace: trace.update(fillcolor=trace.line.color))        # solid colours, not pale
    fig.update_layout(legend=dict(orientation="h", y=-0.2, x=0, title=""))
    return fig


def fig_wealth(year, continents, selected):
    """GDP per person vs. energy per person, both on log scales. Size = population."""
    shown_year = min(year, GDP_LAST_YEAR)                           # GDP data end in 2022
    d = countries_in(shown_year, continents).dropna(subset=["gdp_per_capita", "total_energy_per_capita_kwh"])
    d = mark_selected(d, selected)                                  # adds the columns "color" and "label"
    fig = px.scatter(d, x="gdp_per_capita", y="total_energy_per_capita_kwh", size="population", size_max=30,
                     hover_name="country", custom_data=["iso_code"], text="label", log_x=True, log_y=True,
                     labels={"gdp_per_capita": "GDP per person ($, log scale)",
                             "total_energy_per_capita_kwh": "Energy per person (kWh, log scale)"})
    fig.update_traces(marker_color=d["color"], marker_opacity=0.7, textposition="top center",
                      hovertemplate="<b>%{hovertext}</b><br>GDP per person: $%{x:,.0f}<br>Energy: %{y:,.0f} kWh<extra></extra>")
    fig.update_xaxes(dtick=1)                                       # log axes: one label per power of ten
    fig.update_yaxes(dtick=1)
    if shown_year != year:
        fig.add_annotation(text=f"GDP data end in {GDP_LAST_YEAR}", x=1, y=0, xref="paper", yref="paper",
                           xanchor="right", showarrow=False, font_color=WARN)
    return fig


def fig_renewables(d, selected):
    """Renewables share vs. carbon intensity of electricity. Size = nuclear share."""
    d = d.dropna(subset=["renewables_electricity_share_pct", "electricity_carbon_intensity_gco2eq_per_kwh"])
    d = d.assign(nuclear=d["nuclear_electricity_share_pct"].fillna(0) + 2)   # +2: countries without nuclear stay visible
    d = mark_selected(d, selected)
    fig = px.scatter(d, x="renewables_electricity_share_pct", y="electricity_carbon_intensity_gco2eq_per_kwh",
                     size="nuclear", size_max=18, hover_name="country", custom_data=["iso_code"], text="label",
                     labels={"renewables_electricity_share_pct": "Renewables share of electricity (%)",
                             "electricity_carbon_intensity_gco2eq_per_kwh": "Carbon intensity (gCO2e per kWh)"})
    fig.update_traces(marker_color=d["color"], marker_opacity=0.7, textposition="top center",
                      hovertemplate="<b>%{hovertext}</b><br>Renewables: %{x:.0f}%<br>%{y:,.0f} gCO2e/kWh<extra></extra>")
    return fig


# 2. CALLBACKS
# Dash calls a callback function when one of its Inputs changes, and puts the return value into the Output.
# State is only read; it does not start the callback.

@callback(
    Output("map", "figure"), Output("bar", "figure"), Output("area", "figure"),
    Output("wealth", "figure"), Output("renewables", "figure"),
    Input("indicator", "value"), Input("year", "value"), Input("continents", "value"), Input("selected", "value"),
)
def draw_charts(indicator, year, continents, selected):
    """Any filter changed -> draw all five charts again (so all views stay linked)."""
    selected = selected or []
    d = countries_in(year, continents)                 # the countries of the chosen year and continents
    legend = "blue = increase, red = decrease" if is_change(indicator) else "darker = higher"
    return (
        tidy(fig_map(d, indicator, selected), f"{INDICATORS[indicator]}, {year}", f"{legend}, grey = no data"),
        tidy(fig_bar(d, indicator, selected), f"Highest and lowest {TOP_N} countries, {year}", "dark = selected"),
        tidy(fig_area(selected, year), "Energy mix over time", "dotted line = chosen year"),
        tidy(fig_wealth(year, continents, selected), f"Wealth and energy use, {min(year, GDP_LAST_YEAR)}",
             "size = population"),
        tidy(fig_renewables(d, selected), f"Renewables and carbon intensity, {year}", "size = nuclear share"),
    )


@callback(
    Output("selected", "value"),
    Output("map", "clickData"), Output("bar", "clickData"), Output("wealth", "clickData"), Output("renewables", "clickData"),
    Input("map", "clickData"), Input("bar", "clickData"), Input("wealth", "clickData"), Input("renewables", "clickData"),
    Input("clear", "n_clicks"),
    State("selected", "value"),
    prevent_initial_call=True,
)
def select_country(map_click, bar_click, wealth_click, renewables_click, clear_clicks, selected):
    """A click on a country in any chart adds it to the selection (or removes it if it was already selected).
    The four clickData outputs are set back to None, so that clicking the same country again also works."""
    no_clicks = (None, None, None, None)
    if ctx.triggered_id == "clear":
        return [], *no_clicks
    click = ctx.triggered[0]["value"]                  # the clickData of the chart that was clicked
    if not click:
        return no_update, *no_clicks
    iso = click["points"][0]["customdata"][0]          # the country code stored in the clicked point
    selected = list(selected or [])
    if iso in selected:
        selected.remove(iso)
    else:
        selected.append(iso)
    return selected, *no_clicks
