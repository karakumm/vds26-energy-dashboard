"""
Prepares the data. We only need to run this once:     python data_preprocess.py owid_energy.csv

It reads the big file from Our World in Data with 130 columns and saves a small, clean file
with only what the dashboard needs: data/energy_subset.csv
"""
import sys
from pathlib import Path

import pandas as pd
import pycountry_convert as pc      # a small package that knows the continent of every country code

# The columns we keep from the big file
COLUMNS = [
    "country", "year", "iso_code", "population", "gdp",
    # energy supply per source in TWh, for the energy mix chart
    "coal_energy_twh", "oil_energy_twh", "gas_energy_twh", "nuclear_energy_twh", "hydro_energy_twh",
    "solar_energy_twh", "wind_energy_twh", "biofuels_energy_twh",
    "other_renewables_including_bioenergy_energy_twh",
    # indicators for the map, the ranking and the scatter plots
    "total_energy_per_capita_kwh", "low_carbon_electricity_share_pct", "renewables_electricity_share_pct",
    "fossil_fuels_electricity_share_pct", "nuclear_electricity_share_pct",
    "electricity_carbon_intensity_gco2eq_per_kwh", "low_carbon_energy_share_pct", "fossil_fuels_energy_share_pct",
]

CONTINENT_NAMES = {"AF": "Africa", "AS": "Asia", "EU": "Europe", "NA": "North America",
                   "SA": "South America", "OC": "Oceania"}
# A few codes the package does not know, so we add them by hand
MISSING_CONTINENTS = {"TLS": "Asia", "VAT": "Europe", "XKX": "Europe", "ESH": "Africa"}


def continent_of(code):
    """Turns a country code into a continent, e.g. "AUT" gives "Europe"."""
    try:
        two_letter_code = pc.country_alpha3_to_country_alpha2(code)
        return CONTINENT_NAMES[pc.country_alpha2_to_continent_code(two_letter_code)]
    except Exception:
        return MISSING_CONTINENTS.get(code)     # None if we really don't know it


def add_change(data, years):
    """Adds a column with the change of the low carbon electricity share over the last `years` years.
    Example for 10 years: Austria 2024 minus Austria 2014. If the older value is missing, the change stays empty."""
    column = "low_carbon_electricity_share_pct"
    earlier = data[["country", "year", column]].copy()
    earlier["year"] = earlier["year"] + years          # move the old value to the row of the later year
    data = data.merge(earlier, on=["country", "year"], how="left", suffixes=("", "_before"))
    data[f"{column}_change_{years}y"] = data[column] - data[f"{column}_before"]
    return data.drop(columns=f"{column}_before")


if len(sys.argv) != 2:
    sys.exit(__doc__)

data = pd.read_csv(sys.argv[1], usecols=COLUMNS)

# New columns. We calculate the changes before we cut the years below, because they need the older values.
data["gdp_per_capita"] = data["gdp"] / data["population"]
data = add_change(data, 5)
data = add_change(data, 10)

# Real countries have a country code, regions like "Europe" or "Asia" do not.
# We keep "World" as well, with its own code, because we use it as a reference.
countries = data[data["iso_code"].notna()].copy()
countries["continent"] = countries["iso_code"].map(continent_of)
countries = countries.dropna(subset=["continent"])     # drops places without a continent, e.g. Antarctica

world = data[data["country"] == "World"].copy()
world["iso_code"] = "WORLD"
world["continent"] = "World"

# Put both together, keep the years from 1990 on and save
result = pd.concat([countries, world]).drop(columns="gdp")
result = result[result["year"] >= 1990]
output = Path(__file__).parent / "data" / "energy_subset.csv"
output.parent.mkdir(exist_ok=True)
result.to_csv(output, index=False)
print(f"Saved {output}: {countries['iso_code'].nunique()} countries, {len(result):,} rows")
