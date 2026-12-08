"""
Prepare the data (run once).     python prepare_data.py path/to/owid_energy.csv

Reads the big OWID file (130 columns) and writes a small clean file: data/energy_subset.csv
"""
import sys
from pathlib import Path

import pandas as pd
import pycountry_convert as pc          # turns a country code into a continent

# The columns we need from the big file
COLUMNS = [
    "country", "year", "iso_code", "population", "gdp",
    # energy supply per source (TWh), for the stacked area chart
    "coal_energy_twh", "oil_energy_twh", "gas_energy_twh", "nuclear_energy_twh", "hydro_energy_twh",
    "solar_energy_twh", "wind_energy_twh", "biofuels_energy_twh",
    "other_renewables_including_bioenergy_energy_twh",
    # indicators for the map, the ranking and the scatter plots
    "total_energy_per_capita_kwh", "low_carbon_electricity_share_pct", "renewables_electricity_share_pct",
    "fossil_fuels_electricity_share_pct", "nuclear_electricity_share_pct",
    "electricity_carbon_intensity_gco2eq_per_kwh", "low_carbon_energy_share_pct", "fossil_fuels_energy_share_pct",
]
CONTINENTS = {"AF": "Africa", "AS": "Asia", "EU": "Europe", "NA": "North America",
              "SA": "South America", "OC": "Oceania"}
EXTRA = {"TLS": "Asia", "VAT": "Europe", "XKX": "Europe", "ESH": "Africa"}   # codes the package does not know


def continent_of(iso3):
    """'AUT' -> 'Europe' (None if unknown)."""
    try:
        iso2 = pc.country_alpha3_to_country_alpha2(iso3)
        return CONTINENTS[pc.country_alpha2_to_continent_code(iso2)]
    except Exception:
        return EXTRA.get(iso3)


def change_over(df, col, years):
    """Value of `col` minus the value `years` earlier, for the same country (empty if not available).
    Example: Austria 2020 minus Austria 2015."""
    value = df.set_index(["country", "year"])[col]
    earlier = pd.MultiIndex.from_arrays([df["country"], df["year"] - years])
    return df[col].to_numpy() - value.reindex(earlier).to_numpy()


if len(sys.argv) != 2:
    sys.exit(__doc__)

# Leave the columns we need
header = pd.read_csv(sys.argv[1], nrows=0).columns
missing = [c for c in COLUMNS if c not in header]
if missing:
    sys.exit(f"These columns are not in the file: {missing}\nUse the new release from catalog.ourworldindata.org")
data = pd.read_csv(sys.argv[1], usecols=COLUMNS)

# New columns (calculated BEFORE cutting the years, because the change needs older values)
data["gdp_per_capita"] = data["gdp"] / data["population"]
for years in (5, 10):
    data[f"low_carbon_electricity_share_pct_change_{years}y"] = change_over(
        data, "low_carbon_electricity_share_pct", years)

# Countries have an ISO code (regions like "Europe" do not). "World" is kept as a reference row.
is_world = data["country"] == "World"
countries = data[data["iso_code"].notna() & ~is_world].copy()
world = data[is_world].copy()
world["iso_code"] = "WORLD"
world["continent"] = "World"

# Add the continent to every country (countries without one, e.g. Antarctica, are dropped)
countries["continent"] = countries["iso_code"].map(continent_of)
countries = countries.dropna(subset=["continent"])

# Put together, keep 1990 onwards, save
result = pd.concat([countries, world]).drop(columns="gdp")
result = result[result["year"] >= 1990]
out = Path(__file__).resolve().parent / "data" / "energy_subset.csv"
out.parent.mkdir(exist_ok=True)
result.to_csv(out, index=False)
print(f"Wrote {out}: {countries['iso_code'].nunique()} countries, {len(result):,} rows")
