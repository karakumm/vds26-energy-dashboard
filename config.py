"""
Load the data and define the settings (indicators, energy sources, colours, start values).

COLOUR THEME (the same in every chart):
  blue = the data (map and bars)     dark = the countries the user selected     grey = all other countries
  The energy mix chart is the only chart with several colours (one fixed colour per energy source).
"""
import sys
from pathlib import Path

import pandas as pd

# LOAD THE DATA
# (inside the EXE the files are unpacked to sys._MEIPASS, otherwise they are next to this file)
folder = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
data = pd.read_csv(folder / "data" / "energy_subset.csv")
countries = data[data["iso_code"] != "WORLD"]                  # real countries
world = data[data["iso_code"] == "WORLD"].set_index("year")    # world totals, a reference value
NAMES = dict(zip(data["iso_code"], data["country"]))           # "AUT" -> "Austria"
CONTINENTS = sorted(countries["continent"].unique())
YEAR_MIN, YEAR_MAX = int(countries["year"].min()), int(countries["year"].max())
GDP_LAST_YEAR = int(countries.dropna(subset=["gdp_per_capita"])["year"].max())   # GDP data end earlier

# SETTINGS
# column in the data: name in the dropdown. (The two "change" columns get a red-blue scale.)
INDICATORS = {
    "low_carbon_electricity_share_pct": "Low-carbon share of electricity (%)",
    "renewables_electricity_share_pct": "Renewables share of electricity (%)",
    "fossil_fuels_electricity_share_pct": "Fossil fuel share of electricity (%)",
    "electricity_carbon_intensity_gco2eq_per_kwh": "Carbon intensity of electricity (gCO2e/kWh)",
    "low_carbon_energy_share_pct": "Low-carbon share of total energy (%)",
    "fossil_fuels_energy_share_pct": "Fossil fuel share of total energy (%)",
    "total_energy_per_capita_kwh": "Energy supply per person (kWh)",
    "low_carbon_electricity_share_pct_change_5y": "Change in low-carbon electricity share, 5 years (points)",
    "low_carbon_electricity_share_pct_change_10y": "Change in low-carbon electricity share, 10 years (points)",
}

# Energy sources, from the bottom of the stack to the top: name: (data columns to add up, colour).
# The colours are a colour-blind-checked palette; neighbouring sources are easy to tell apart.
SOURCES = {
    "Coal": (["coal_energy_twh"], "#6b7280"),        # grey: coal is not confused with red = decrease on the map
    "Oil": (["oil_energy_twh"], "#6a4ce2"),
    "Gas": (["gas_energy_twh"], "#f2a600"),
    "Nuclear": (["nuclear_energy_twh"], "#ee7fac"),
    "Hydro": (["hydro_energy_twh"], "#257de0"),
    "Wind & solar": (["wind_energy_twh", "solar_energy_twh"], "#00b894"),
    "Bioenergy & other": (["biofuels_energy_twh", "other_renewables_including_bioenergy_energy_twh"], "#f47230"),
}

# the colour theme of the whole dashboard
BLUE_SCALE = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]       # light -> dark = low -> high
RED_BLUE_SCALE = [[0, "#ec4647"], [0.5, "#ffffff"], [1, "#257de0"]]        # decrease - none (white) - increase
BAR_BLUE = "#257de0"        # all bars
SELECTED = "#111827"        # the countries you selected (dark ink), in every chart
OTHER = "#b4bcc8"           # all other countries in the scatter plots
WARN = "#b3261e"            # warning note inside a chart (GDP data end in 2022)
NO_DATA = "#c3c8d0"         # countries without data on the map (grey, so not confused with white = no change)
INK, SOFT_INK, GRID = "#1f2933", "#5b6573", "#e7eaee"
FONT = "system-ui, 'Segoe UI', Roboto, Arial, sans-serif"

# start values of the controls
_count = countries.groupby("year")["low_carbon_electricity_share_pct"].count()
DEFAULT_YEAR = int(_count[_count >= 0.8 * _count.max()].index.max())   # latest year with nearly complete data
