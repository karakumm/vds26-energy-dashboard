"""
Recalculates every number in the "Key findings" panel.     python insights.py

The findings in app.py are written by hand. This script shows where each number comes from,
so we can check them again if the data change.
"""
import numpy as np

from config import countries, world

YEAR = 2024          # the newest year where almost all countries have electricity data
GDP_YEAR = 2022      # the GDP data stop here

PARTS = ["coal", "oil", "gas", "nuclear", "hydro", "wind", "solar", "biofuels", "other_renewables_including_bioenergy"]


def share(row, sources):
    """Share of total energy in percent for the given sources, for example wind and solar."""
    total = sum(row[f"{part}_energy_twh"] for part in PARTS)
    return 100 * sum(row[f"{source}_energy_twh"] for source in sources) / total


# Question 1: where is electricity clean?
d = countries[countries["year"] == YEAR].dropna(subset=["low_carbon_electricity_share_pct"])
low_carbon = d["low_carbon_electricity_share_pct"]
print(f"1a) {YEAR}: {(low_carbon >= 90).sum()} of {len(d)} countries have 90%+ low-carbon electricity, "
      f"{(low_carbon < 10).sum()} have under 10%")
print("    median per continent:", d.groupby("continent")["low_carbon_electricity_share_pct"].median().round().to_dict())
print(f"    world: {world.loc[2010, 'low_carbon_electricity_share_pct']:.0f}% in 2010, "
      f"{world.loc[YEAR, 'low_carbon_electricity_share_pct']:.0f}% in {YEAR}")

# Question 1: who is changing fastest? Change over 10 years, only countries with 5M+ people
change = "low_carbon_electricity_share_pct_change_10y"
big = countries[(countries["year"] == YEAR) & (countries["population"] >= 5_000_000)].dropna(subset=[change])
big = big.sort_values(change)
print("1b) biggest gains:", big.tail(5)[["country", change]].round().values.tolist()[::-1])
print("    biggest falls:", big.head(4)[["country", change]].round().values.tolist())

# Question 2: is the world's energy mix changing?
for year in (1990, YEAR):
    w = world.loc[year]
    print(f"2)  world {year}: fossil {share(w, ['coal', 'oil', 'gas']):.0f}%, oil {share(w, ['oil']):.0f}%, "
          f"gas {share(w, ['gas']):.0f}%, wind and solar {share(w, ['wind', 'solar']):.1f}%")
for year in (1990, YEAR):
    a = countries[(countries["country"] == "Austria") & (countries["year"] == year)].iloc[0]
    print(f"    Austria {year}: coal {share(a, ['coal']):.0f}%, hydro {share(a, ['hydro']):.0f}%, "
          f"wind and solar {share(a, ['wind', 'solar']):.1f}%")

# Question 3: do richer countries use more energy?
g = countries[countries["year"] == GDP_YEAR].dropna(subset=["gdp_per_capita", "total_energy_per_capita_kwh"])
x, y = np.log(g["gdp_per_capita"]), np.log(g["total_energy_per_capita_kwh"])
print(f"3)  {GDP_YEAR}: correlation on log scales r = {np.corrcoef(x, y)[0, 1]:.2f} ({len(g)} countries)")
g = g.assign(distance=y - np.polyval(np.polyfit(x, y, 1), x))     # how far a country is above or below the trend line
print("    far above the trend:", g.nlargest(4, "distance")["country"].tolist())
print("    far below the trend:", g.nsmallest(4, "distance")["country"].tolist())

# Question 4: do renewables cut carbon intensity?
r = countries[countries["year"] == YEAR].dropna(subset=["renewables_electricity_share_pct",
                                                        "electricity_carbon_intensity_gco2eq_per_kwh"])
renewables = r["renewables_electricity_share_pct"]
intensity = r["electricity_carbon_intensity_gco2eq_per_kwh"]
print(f"4)  {YEAR}: median {intensity[renewables >= 80].median():.0f} g with 80%+ renewables, "
      f"{intensity[renewables < 10].median():.0f} g with under 10%, r = {np.corrcoef(renewables, intensity)[0, 1]:.2f}")
print("    40-60% renewables but over 400 g:",
      r[(renewables >= 40) & (renewables <= 60) & (intensity > 400)]["country"].tolist())
france = r[r["country"] == "France"].iloc[0]
print(f"    France: {france['renewables_electricity_share_pct']:.0f}% renewables, "
      f"{france['nuclear_electricity_share_pct']:.0f}% nuclear, "
      f"{france['electricity_carbon_intensity_gco2eq_per_kwh']:.0f} g")
