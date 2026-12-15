"""
Loads the clean data and keeps all settings in one place: the indicators, the energy sources,
the colours and the start values. If you want to change how the dashboard looks, start here.
"""
import sys
from pathlib import Path

import pandas as pd

# When the app runs as an EXE, PyInstaller unpacks our files into a temporary folder called sys._MEIPASS.
# When we run it with Python, the files are simply next to this script.
folder = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))

data = pd.read_csv(folder / "data" / "energy_subset.csv")
# A few small islands have 0 kWh of energy per person. That is impossible, so it really means "no data".
data["total_energy_per_capita_kwh"] = data["total_energy_per_capita_kwh"].replace(0, float("nan"))
countries = data[data["iso_code"] != "WORLD"]                  # every country
world = data[data["iso_code"] == "WORLD"].set_index("year")    # the world total, one row per year

NAMES = dict(zip(data["iso_code"], data["country"]))           # e.g. "AUT" gives "Austria"

# The energy mix by source only exists for about 80 countries, the Energy Institute does not cover the rest.
# We remember which ones, so the energy mix chart can say when a country has no data.
HAS_ENERGY_MIX = set(data.loc[data["oil_energy_twh"].notna(), "iso_code"])
CONTINENTS = sorted(countries["continent"].unique())
CONTINENT_OF = dict(zip(countries["iso_code"], countries["continent"]))   # e.g. "AUT" gives "Europe"
YEAR_MIN = int(countries["year"].min())
YEAR_MAX = int(countries["year"].max())

DEFAULT_YEAR = 2024     # the newest year where almost all countries have electricity data
GDP_LAST_YEAR = 2022    # the GDP data stop here

# The indicators in the dropdown: column name in the data, and the text the user sees.
# The last two show a change over time, so the map uses a red, white and blue scale for them.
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

# The energy sources in the energy mix chart, from the bottom of the stack to the top.
# Each source has the data columns we add up and one fixed colour.
# Coal is grey on purpose: red already means "decrease" on the map.
SOURCES = {
    "Coal": (["coal_energy_twh"], "#6b7280"),
    "Oil": (["oil_energy_twh"], "#6a4ce2"),
    "Gas": (["gas_energy_twh"], "#f2a600"),
    "Nuclear": (["nuclear_energy_twh"], "#ee7fac"),
    "Hydro": (["hydro_energy_twh"], "#257de0"),
    "Wind & solar": (["wind_energy_twh", "solar_energy_twh"], "#00b894"),
    "Bioenergy & other": (["biofuels_energy_twh", "other_renewables_including_bioenergy_energy_twh"], "#f47230"),
}

# Our colour rules, the same in every chart:
# blue shows the data, dark marks the countries the user selected, grey is everything else.
BLUE_SCALE = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]   # light = low, dark = high
RED_BLUE_SCALE = ["#ec4647", "#ffffff", "#257de0"]                      # decrease, no change, increase
BAR_BLUE = "#257de0"
SELECTED = "#111827"
OTHER = "#b4bcc8"
NO_DATA = "#c3c8d0"     # countries without data on the map
WARN = "#b3261e"        # the small red note when GDP data are missing
INK = "#1f2933"         # main text colour
SOFT_INK = "#5b6573"    # lighter text for notes and axis titles
GRID = "#e7eaee"
FONT = "system-ui, 'Segoe UI', Roboto, Arial, sans-serif"
