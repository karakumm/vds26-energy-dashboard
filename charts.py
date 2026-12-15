"""
The five charts and what happens when the user clicks or changes a filter.

The file has two parts:
  1. One function per chart. Each one gets the data and returns a Plotly figure.
  2. The callbacks. Dash runs them by itself whenever a filter changes or someone clicks a chart.
"""
import numpy as np
import pandas as pd
import plotly.express as px
from dash import Input, Output, State, callback, ctx, no_update

from config import (BAR_BLUE, BLUE_SCALE, CONTINENT_OF, GDP_LAST_YEAR, HAS_ENERGY_MIX, INDICATORS, INK, NAMES,
                    NO_DATA, RED_BLUE_SCALE, SELECTED, SOURCES, WARN, data)
from helpers import color_range, countries_in, is_change, mark_selected, tidy

TOP_N = 5                   # how many countries the ranking shows at the top and at the bottom
MIN_POPULATION = 1_000_000  # the ranking leaves out very small places like Gibraltar or Montserrat
MAX_COUNTRIES = 2           # how many countries the energy mix shows next to each other


# 1. THE CHARTS

def fig_map(d, indicator, selected):
    """World map. The colour shows the chosen indicator, selected countries get a dark border."""
    if is_change(indicator):
        colors = RED_BLUE_SCALE     # change: red = went down, white = no change, blue = went up
    else:
        colors = BLUE_SCALE         # normal values: the darker, the higher
    has_value = d[indicator].notna()
    fig = px.choropleth(d[has_value], locations="iso_code", color=indicator, hover_name="country",
                        custom_data=["iso_code"], color_continuous_scale=colors,
                        range_color=color_range(indicator), labels={indicator: INDICATORS[indicator]})
    fig.update_traces(hovertemplate="<b>%{hovertext}</b><br>%{z:,.1f}<extra></extra>")

    # Plotly does not draw countries without a value at all, so we add them as a second, grey layer.
    # This way they can still be seen and clicked.
    missing = d[~has_value]
    fig.add_choropleth(locations=missing["iso_code"], z=[0] * len(missing), colorscale=[[0, NO_DATA], [1, NO_DATA]],
                       showscale=False, hovertext=missing["country"], customdata=missing[["iso_code"]].values,
                       hovertemplate="<b>%{hovertext}</b><br>no data<extra></extra>")
    fig.update_geos(fitbounds="locations", showframe=False, showcoastlines=False, projection_type="natural earth")

    # With all continents we show the whole world: places that are not in the data at all stay grey too,
    # and we cut off Antarctica because it has no data anyway.
    if d["continent"].nunique() == 6:
        fig.update_geos(showland=True, landcolor=NO_DATA, fitbounds=False,
                        lataxis_range=[-56, 84], lonaxis_range=[-170, 190])

    # Selected countries get a thick dark border, all others a thin white one, in both layers
    for layer in fig.data:
        is_selected = np.isin(layer.locations, selected)
        layer.marker.line.color = np.where(is_selected, SELECTED, "white").tolist()
        layer.marker.line.width = np.where(is_selected, 2.5, 0.4).tolist()
    fig.update_layout(coloraxis_colorbar=dict(orientation="h", y=0, len=0.4, thickness=10, title=""),
                      dragmode="pan")
    return fig


def fig_bar(d, indicator, selected):
    """Ranking of the highest and the lowest countries. Bars are blue, a decrease is red, selected countries dark.
    We use bars here because length is much easier to compare than the colours on the map.
    Selected countries that are not in the top or bottom group are shown in the middle with their rank."""
    ranked = d[d["population"] >= MIN_POPULATION].dropna(subset=[indicator])

    # Many countries have exactly the same value, for example 100 % or 0 % low carbon electricity.
    # In that case the country with more people comes first, because it matters more.
    ranked = ranked.sort_values([indicator, "population"], ascending=[False, False])
    ranked["rank"] = range(1, len(ranked) + 1)      # 1 = highest value
    top = ranked.head(TOP_N)
    bottom = ranked.sort_values([indicator, "population"], ascending=[True, False]).head(TOP_N)

    # Selected countries go in between, with their rank next to the name. At most 3, so the chart stays readable
    in_between = ranked["iso_code"].isin(selected) & ~ranked["iso_code"].isin(top["iso_code"]) \
        & ~ranked["iso_code"].isin(bottom["iso_code"])
    middle = ranked[in_between].head(3)
    middle = middle.assign(country=middle["country"] + " (#" + middle["rank"].astype(str) + ")")

    shown = pd.concat([top, middle, bottom[::-1]]).drop_duplicates("iso_code")   # the lowest country ends up at the very bottom

    number_format = ",.0f" if shown[indicator].abs().max() >= 1000 else ".1f"   # 207,339 instead of 207339.4
    fig = px.bar(shown, x=indicator, y="country", orientation="h", custom_data=["iso_code"],
                 text_auto=number_format, labels={indicator: INDICATORS[indicator], "country": ""})
    colors = np.where(shown[indicator] < 0, RED_BLUE_SCALE[0], BAR_BLUE)    # a decrease is red, like on the map
    colors = np.where(shown["iso_code"].isin(selected), SELECTED, colors)    # selected countries are dark
    fig.update_traces(marker_color=colors.tolist(), textposition="outside", cliponaxis=False)
    lowest, highest = shown[indicator].min(), shown[indicator].max()
    fig.update_xaxes(range=[min(lowest, 0) * 1.6, max(highest, 0) * 1.2])   # leave room for the numbers next to the bars
    # Keep the order of the table with the highest on top, and show every name. Plotly would hide some on small screens
    fig.update_yaxes(autorange="reversed", tickmode="linear", dtick=1, tickfont_size=10)
    return fig


def fig_area(selected, year):
    """Energy mix over time: what share of a country's energy comes from each source.
    One small chart per selected country. If nobody is selected, or no selected country
    has energy mix data, we show the world."""
    with_data = [code for code in selected if code in HAS_ENERGY_MIX]
    codes = with_data[:MAX_COUNTRIES] or ["WORLD"]
    rows = data[data["iso_code"].isin(codes)]

    # Add up the columns of each source, e.g. wind + solar, so we get one column per source.
    # A missing value counts as 0 here. It is usually a very small source, like biofuels.
    mix = rows[["country", "year"]].copy()
    for source, (columns, _color) in SOURCES.items():
        mix[source] = rows[columns].sum(axis=1)

    # Plotly wants one row per country, year and source, so we turn the source columns into rows
    mix = mix.melt(id_vars=["country", "year"], var_name="source", value_name="twh")

    fig = px.area(mix, x="year", y="twh", color="source", facet_col="country",
                  groupnorm="percent",      # show shares that add up to 100 %, not TWh
                  color_discrete_map={source: color for source, (_columns, color) in SOURCES.items()},
                  category_orders={"country": [NAMES[code] for code in codes]},
                  labels={"twh": "Share of energy (%)", "year": ""})
    fig.for_each_annotation(lambda a: a.update(text=a.text.replace("country=", ""), font_color=INK))
    fig.for_each_trace(lambda trace: trace.update(fillcolor=trace.line.color))   # full colours, not see through
    fig.add_vline(x=year, line_dash="dot", line_color=SELECTED)                  # marks the year on the slider
    fig.update_traces(line_width=0.5, hovertemplate="%{x}: %{y:.1f}%<extra>%{fullData.name}</extra>")
    fig.update_layout(legend=dict(orientation="h", y=-0.2, x=0, title=""))
    return fig


def fig_wealth(year, continents, selected):
    """Scatter plot: GDP per person against energy use per person. The dot size is the population.
    Both axes are on a log scale, because rich and poor countries differ by a factor of 100 or more."""
    year = min(year, GDP_LAST_YEAR)     # GDP stops in 2022, so for later years we show 2022
    d = countries_in(year, continents).dropna(subset=["gdp_per_capita", "total_energy_per_capita_kwh", "population"])
    d = mark_selected(d, selected)
    fig = px.scatter(d, x="gdp_per_capita", y="total_energy_per_capita_kwh", size="population", size_max=30,
                     hover_name="country", custom_data=["iso_code"], text="label", log_x=True, log_y=True,
                     labels={"gdp_per_capita": "GDP per person ($, log scale)",
                             "total_energy_per_capita_kwh": "Energy per person (kWh, log scale)"})
    fig.update_traces(marker_color=d["color"], marker_opacity=0.7, textposition="top center", cliponaxis=False,
                      hovertemplate="<b>%{hovertext}</b><br>GDP per person: $%{x:,.0f}"
                                    "<br>Energy: %{y:,.0f} kWh<extra></extra>")
    fig.update_xaxes(dtick=1)           # on a log axis this means one label for 1k, 10k, 100k
    fig.update_yaxes(dtick=1)
    return fig


def fig_renewables(d, selected):
    """Scatter plot: share of renewable electricity against how much CO2 one kWh of electricity causes.
    The dot size is the nuclear share, so countries like France stand out."""
    d = d.dropna(subset=["renewables_electricity_share_pct", "electricity_carbon_intensity_gco2eq_per_kwh"])
    d = d.assign(nuclear=d["nuclear_electricity_share_pct"].fillna(0) + 2)   # +2 so countries without nuclear still get a small dot
    d = mark_selected(d, selected)
    fig = px.scatter(d, x="renewables_electricity_share_pct", y="electricity_carbon_intensity_gco2eq_per_kwh",
                     size="nuclear", size_max=18, hover_name="country", custom_data=["iso_code"], text="label",
                     labels={"renewables_electricity_share_pct": "Renewables share of electricity (%)",
                             "electricity_carbon_intensity_gco2eq_per_kwh": "Carbon intensity (gCO2e per kWh)"})
    fig.update_traces(marker_color=d["color"], marker_opacity=0.7, textposition="top center", cliponaxis=False,
                      hovertemplate="<b>%{hovertext}</b><br>Renewables: %{x:.0f}%"
                                    "<br>%{y:,.0f} gCO2e/kWh<extra></extra>")
    return fig


# 2. THE CALLBACKS
# A callback is a normal function. Dash calls it when one of its Inputs changes
# and puts what the function returns into the Outputs. A State is only read, it does not start the function.

@callback(
    Output("map", "figure"), Output("bar", "figure"), Output("area", "figure"),
    Output("wealth", "figure"), Output("renewables", "figure"),
    Input("indicator", "value"), Input("year", "value"), Input("continents", "value"), Input("selected", "value"),
)
def draw_charts(indicator, year, continents, selected):
    """Runs whenever any filter changes and draws all five charts again, so they always show the same thing."""
    selected = selected or []
    d = countries_in(year, continents)

    if is_change(indicator):
        map_note = "blue = increase, red = decrease, grey = no data"
    else:
        map_note = "darker = higher, grey = no data"

    # The energy mix follows the continent filter as well: with "Europe" chosen, only European countries
    selected_here = [code for code in selected if not continents or CONTINENT_OF.get(code) in continents]

    # Only about 80 countries have energy mix data. If a selected country is not one of them, we say so.
    no_mix = [NAMES[code] for code in selected_here if code not in HAS_ENERGY_MIX]
    if len(no_mix) > 3:
        area_note = "no energy mix data for " + ", ".join(no_mix[:3]) + f" and {len(no_mix) - 3} more"
    elif no_mix:
        area_note = "no energy mix data for " + ", ".join(no_mix)
    else:
        area_note = "dotted line = chosen year"

    wealth = tidy(fig_wealth(year, continents, selected),
                  f"Wealth and energy use, {min(year, GDP_LAST_YEAR)}", "size = population")
    if year > GDP_LAST_YEAR:
        wealth.add_annotation(text=f"GDP data end in {GDP_LAST_YEAR}", x=1, y=0, xref="paper", yref="paper",
                              xanchor="right", showarrow=False, font_color=WARN)

    return (
        tidy(fig_map(d, indicator, selected), f"{INDICATORS[indicator]}, {year}", map_note),
        tidy(fig_bar(d, indicator, selected), f"Highest and lowest {TOP_N} countries, {year}",
             "countries with 1M+ people, dark = selected, # = rank"),
        tidy(fig_area(selected_here, year), "Energy mix over time", area_note),
        wealth,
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
    """Runs when someone clicks a country in a chart or presses Clear.
    A click adds the country to the selection, a second click on the same country removes it again.
    We also reset the clicks of all four charts to None, otherwise clicking the same country twice does nothing."""
    reset = (None, None, None, None)

    if ctx.triggered_id == "clear":
        return [], *reset

    click = ctx.triggered[0]["value"]        # the click data of the chart that was clicked
    if not click:
        return no_update, *reset

    code = click["points"][0]["customdata"][0]   # every chart stores the country code with each point
    selected = list(selected or [])
    if code in selected:
        selected.remove(code)
    else:
        selected.append(code)
    return selected, *reset
