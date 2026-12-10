"""Small functions that several charts use."""
import numpy as np

from config import FONT, GRID, INK, OTHER, SELECTED, SOFT_INK, countries


def countries_in(year, continents):
    """The countries of one year (only the chosen continents; none chosen = all)."""
    d = countries[countries["year"] == year]
    return d[d["continent"].isin(continents)] if continents else d


def is_change(column):
    """True for the two 'change over 5 / 10 years' indicators."""
    return column.endswith(("_5y", "_10y"))


def color_range(column):
    """Fixed colour range per indicator, so a colour means the same value in every year."""
    values = countries[column].dropna()
    if is_change(column):                      # change: symmetric around 0, so 0 is the white middle
        limit = values.abs().quantile(0.98)
        return [-limit, limit]
    if column.endswith("_pct"):                # shares always go from 0 to 100 %
        return [0, 100]
    return [0, values.quantile(0.99)]          # other values: cut the extreme 1 % so the colours are not all light


def mark_selected(d, selected):
    """For the scatter plots: dark colour and a name label for selected countries, grey for all others.
    Selected countries are sorted to the end, so they are drawn on top."""
    chosen = d["iso_code"].isin(selected)
    d = d.assign(color=np.where(chosen, SELECTED, OTHER), label=d["country"].where(chosen, ""), chosen=chosen)
    return d.sort_values("chosen")


def tidy(fig, title, note):
    """Same look for every chart: bold title, one grey line that explains the encoding, light grid."""
    fig.update_layout(
        title=dict(text=f"<b>{title}</b><br><span style='font-size:11px;color:{SOFT_INK}'>{note}</span>",
                   x=0.01, y=0.97, font=dict(size=13, color=INK)),
        margin=dict(l=10, r=40, t=50, b=10), template="plotly_white", showlegend=True,
        font=dict(family=FONT, size=11, color=INK),
    )
    fig.update_xaxes(gridcolor=GRID, title_font_color=SOFT_INK)
    fig.update_yaxes(gridcolor=GRID, title_font_color=SOFT_INK)
    return fig
