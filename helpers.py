"""Small functions that more than one chart needs."""
import numpy as np

from config import FONT, GRID, INK, OTHER, SELECTED, SOFT_INK, countries


def countries_in(year, continents):
    """All countries of one year. If the user picked continents, only those."""
    d = countries[countries["year"] == year]
    if continents:
        d = d[d["continent"].isin(continents)]
    return d


def is_change(column):
    """True for the two indicators that show a change over 5 or 10 years."""
    return column.endswith("_5y") or column.endswith("_10y")


def color_range(column):
    """The range of the map colours. We keep it fixed for all years,
    so the same colour always means the same value when you move the year slider."""
    values = countries[column].dropna()
    if is_change(column):
        limit = values.abs().quantile(0.98)     # same distance on both sides, so 0 sits in the white middle
        return [-limit, limit]
    if column.endswith("_pct"):
        return [0, 100]                         # shares always go from 0 to 100 percent
    return [0, values.quantile(0.99)]           # ignore the top 1 percent, otherwise most countries look pale


def mark_selected(d, selected):
    """Adds two columns for the scatter plots: the dot colour and a name label.
    Selected countries get a dark dot with their name, all others a grey dot without a name.
    We sort the selected ones to the end, so they are drawn on top of the grey dots."""
    is_selected = d["iso_code"].isin(selected)
    # The label of the other dots is a space, not an empty text: with empty texts Plotly
    # sometimes forgets to draw the names when the selection changes.
    d = d.assign(color=np.where(is_selected, SELECTED, OTHER),
                 label=np.where(is_selected, d["country"], " "),
                 is_selected=is_selected)
    return d.sort_values("is_selected")


def has_points(trace):
    """True if a chart part has at least one value to draw. The map keeps its values in z, all other charts in x."""
    values = trace.z if trace.type == "choropleth" else trace.x
    return values is not None and len(values) > 0


def tidy(fig, title, note):
    """Gives every chart the same look: a bold title, a small grey line that explains
    how to read the chart, the same font and a light grid."""
    fig.update_layout(
        title=dict(text=f"<b>{title}</b><br><span style='font-size:11px;color:{SOFT_INK}'>{note}</span>",
                   x=0.01, y=1, yanchor="top", pad_t=16, font=dict(size=13, color=INK)),   # always at the very top
        margin=dict(l=10, r=40, t=50, b=10),
        template="plotly_white",
        font=dict(family=FONT, size=11, color=INK),
    )
    fig.update_xaxes(gridcolor=GRID, title_font_color=SOFT_INK)
    fig.update_yaxes(gridcolor=GRID, title_font_color=SOFT_INK)

    # Some filters leave nothing to show, for example Africa before 2000 has no carbon intensity data.
    # Then we write that into the chart instead of showing empty axes.
    if not any(has_points(trace) for trace in fig.data):
        fig.add_annotation(text="No data for this year and continent", x=0.5, y=0.5, xref="paper", yref="paper",
                           showarrow=False, font=dict(size=13, color=SOFT_INK))
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False)
    return fig
