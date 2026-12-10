"""
Compute the numbers shown in the "Key findings" panel.     python insights.py

The "Key findings" panel in app.py is fixed text. This script recalculates every number from
data/energy_subset.csv, so we can check them after a data update and explain where they come from.
"""
import numpy as np

from config import countries, world

YEAR = 2024          # latest year with nearly complete electricity data
GDP_YEAR = 2022      # GDP data end in 2022


def share(row, columns):
    """Share of total energy (%) for one or more energy sources."""
    parts = ["coal", "oil", "gas", "nuclear", "hydro", "wind", "solar", "biofuels",
             "other_renewables_including_bioenergy"]
    total = sum(row[f"{p}_energy_twh"] for p in parts)
    return 100 * sum(row[f"{c}_energy_twh"] for c in columns) / total


# 1. Where is electricity clean?
d = countries[countries["year"] == YEAR].dropna(subset=["low_carbon_electricity_share_pct"])
low_carbon = d["low_carbon_electricity_share_pct"]
print(f"1a) {YEAR}: {(low_carbon >= 90).sum()} of {len(d)} countries have 90%+ low-carbon electricity, "
      f"{(low_carbon < 10).sum()} have under 10%")
print("    median per continent:", d.groupby("continent")["low_carbon_electricity_share_pct"].median().round(0).to_dict())
print(f"    world: {world.loc[2010, 'low_carbon_electricity_share_pct']:.0f}% (2010) -> "
      f"{world.loc[YEAR, 'low_carbon_electricity_share_pct']:.0f}% ({YEAR})")

# 1. Who is changing fastest? (10-year change, countries with 5M+ people)
change = "low_carbon_electricity_share_pct_change_10y"
big = countries[(countries["year"] == YEAR) & (countries["population"] >= 5e6)].dropna(subset=[change])
big = big.sort_values(change)
print("1b) biggest gains:", big.tail(5)[["country", change]].round(0).values.tolist()[::-1])
print("    biggest falls:", big.head(4)[["country", change]].round(0).values.tolist())

# 2. Is the world's energy mix changing?
for year in (1990, YEAR):
    w = world.loc[year]
    print(f"2)  world {year}: fossil {share(w, ['coal', 'oil', 'gas']):.0f}%, oil {share(w, ['oil']):.0f}%, "
          f"gas {share(w, ['gas']):.0f}%, wind and solar {share(w, ['wind', 'solar']):.1f}%")
for year in (1990, YEAR):
    a = countries[(countries["country"] == "Austria") & (countries["year"] == year)].iloc[0]
    print(f"    Austria {year}: coal {share(a, ['coal']):.0f}%, hydro {share(a, ['hydro']):.0f}%, "
          f"wind and solar {share(a, ['wind', 'solar']):.1f}%")

# 3. Do richer countries use more energy?
g = countries[countries["year"] == GDP_YEAR].dropna(subset=["gdp_per_capita", "total_energy_per_capita_kwh", "population"])
x, y = np.log(g["gdp_per_capita"]), np.log(g["total_energy_per_capita_kwh"])
print(f"3)  {GDP_YEAR}: correlation of the logs r = {np.corrcoef(x, y)[0, 1]:.2f} ({len(g)} countries)")
g = g.assign(distance=y - np.polyval(np.polyfit(x, y, 1), x))    # above or below the trend line
print("    far above the trend:", g.nlargest(4, "distance")["country"].tolist())
print("    far below the trend:", g.nsmallest(4, "distance")["country"].tolist())

# 4. Do renewables cut carbon intensity?
r = countries[countries["year"] == YEAR].dropna(subset=["renewables_electricity_share_pct",
                                                        "electricity_carbon_intensity_gco2eq_per_kwh"])
ren, ci = r["renewables_electricity_share_pct"], r["electricity_carbon_intensity_gco2eq_per_kwh"]
print(f"4)  {YEAR}: median {ci[ren >= 80].median():.0f} g (80%+ renewables) vs {ci[ren < 10].median():.0f} g "
      f"(under 10%), r = {np.corrcoef(ren, ci)[0, 1]:.2f}")
print(f"    lowest intensity with under 20% renewables: {ci[ren < 20].min():.0f} g")
print("    40-60% renewables but over 400 g:", r[(ren >= 40) & (ren <= 60) & (ci > 400)]["country"].tolist())
france = r[r["country"] == "France"].iloc[0]
print(f"    France: {france['renewables_electricity_share_pct']:.0f}% renewables, "
      f"{france['nuclear_electricity_share_pct']:.0f}% nuclear, {france['electricity_carbon_intensity_gco2eq_per_kwh']:.0f} g")
