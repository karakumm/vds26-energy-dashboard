import numpy as np

from config import FONT, GRID, INK, OTHER, SELECTED, SOFT_INK, countries


def countries_in(year, continents):
    """The countries of one year (only the chosen continents; none chosen = all)."""
    d = countries[countries["year"] == year]
    return d[d["continent"].isin(continents)] if continents else d


def is_change(column):
    return column.endswith(("_5y", "_10y"))


def color_range(column):
    """Fixed colour range per indicator, so colours mean the same in every year."""
    values = countries[column].dropna()
    if is_change(column):                                # changes: symmetric, 0 = neutral colour
        limit = values.abs().quantile(0.98)
        return [-limit, limit]
    return [0, 100 if column.endswith("_pct") else values.quantile(0.99)]


def number(value):
    """1234.5 -> '1,235'   12.34 -> '12.3'"""
    return f"{value:,.0f}" if abs(value) >= 1000 else f"{value:,.1f}"


def tidy(fig, title, note, controls, top=62, right=10):
    """Same look for every chart: left-aligned title, one grey line saying how to read the chart
    and which controls change it, same fonts, light grid."""
    heading = f"<b>{title}</b><br><span style='font-size:11px;color:{SOFT_INK}'>{note} · Controls: {controls}</span>"
    fig.update_layout(
        title=dict(text=heading, x=0.01, xanchor="left", xref="container", y=1, yref="container", yanchor="top",
                   pad=dict(t=14), font=dict(size=14, color=INK)),
        margin=dict(l=10, r=right, t=top, b=10), template="plotly_white", legend_title_text="",
        font=dict(family=FONT, size=12, color=INK), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_xaxes(gridcolor=GRID, linecolor=GRID, tickfont_color=SOFT_INK, title_font_color=SOFT_INK)
    fig.update_yaxes(gridcolor=GRID, linecolor=GRID, tickfont_color=SOFT_INK, title_font_color=SOFT_INK)
    return fig


def mark_selected(d, selected):
    """Two new columns for the scatter plots: group ('Selected' / 'Other countries') and label
    (country name for selected countries, empty for all others)."""
    chosen = d["iso_code"].isin(selected)
    return d.assign(group=np.where(chosen, "Selected", "Other countries"), label=d["country"].where(chosen, ""))


def style_scatter(fig):
    """Grey dots for all countries, dark dots with a name for the selected ones."""
    fig.update_traces(marker_line_color="white", marker_line_width=0.6, textposition="top center")
    fig.update_traces(selector=dict(name="Other countries"), opacity=0.6)
    fig.update_traces(selector=dict(name="Selected"), opacity=1, textfont_color=SELECTED)
    fig.update_layout(showlegend=False)


SCATTER_GROUPS = dict(color="group", color_discrete_map={"Other countries": OTHER, "Selected": SELECTED},
                      category_orders={"group": ["Other countries", "Selected"]})   # selected drawn on top
