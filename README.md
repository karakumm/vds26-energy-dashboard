# Energy transition dashboard

VU Visual Data Science 2026W, Olena Karaim and Ekin Keskin.

Interactive dashboard built with Plotly Dash on the Our World in Data Energy Dataset, release of 10 September 2026
(https://catalog.ourworldindata.org/energy/owid_energy/readme.md).

## Files

| File | What it does |
|---|---|
| `data_preprocess.py` | Run once. Reads `owid_energy.csv` and writes the small clean file `data/energy_subset.csv` |
| `config.py` | Loads the clean data and holds the settings: indicators, energy sources, colours |
| `helpers.py` | Small shared functions: filtering, colour range, highlighting selected countries, chart styling |
| `charts.py` | The five charts and the two callbacks (redraw all charts, select a country by click) |
| `app.py` | Page layout, the main message, the Key findings with their "Show on dashboard" callback, and the start of the app |
| `insights.py` | Recalculates every number in the Key findings panel from the data |
| `assets/` | `style.css` for the look, `close_findings.js` closes the findings panel after "Show on dashboard", and the world map geometry so the map works offline |
| `energy_dashboard.spec` | PyInstaller settings for building the EXE |

## Run

```
pip install -r requirements.txt
python data_preprocess.py owid_energy.csv   # only needed if the data changes
python app.py                               # opens the dashboard in the browser
python insights.py                          # prints the numbers used in the Key findings panel
```

## Build the EXE (Windows only)

```
pip install pyinstaller
pyinstaller energy_dashboard.spec
```

The EXE is written to `dist/energy_dashboard.exe`. PyInstaller only builds for the system it runs on,
so the EXE has to be built on Windows. Rebuild it after every code change.

## How the dashboard follows the lectures

| Lecture | What we did |
|---|---|
| L02 Dashboards, task description | Everything is on one screen: five linked views, filters on top, the main message under the title, findings in a panel that opens on click. Each finding has a "Show on dashboard" button that sets the filters to the view that shows it. Type: communication dashboard for the general public. |
| L01, L06 Chart types | Map for geographic data, bar chart for ranking (bars instead of colour for exact comparison), stacked area for part of a whole over time, scatter plots for relations between two variables, with size as a third variable. No pie charts, no 3D. |
| L03 Colour | Sequential blue scale for values, diverging red/white/blue scale only for change (decreases are red on the map and in the ranking), grey for missing data. No rainbow scale. One fixed colour per energy source, coal in grey, at most 7 colours per chart. Blue = data, dark = selected, grey = other countries in every chart. |
| L06 Data-ink ratio | Plain white boxes, no background gradients or shadows, light grid lines. |
| L06 Shapes | Point size encodes area (Plotly default), not diameter. |
| L07 Scalability | Semi-transparent points against overplotting, filters for year and continent, ranking limited to 5 + 5 countries with at least 1 million people, plus up to 3 selected countries with their rank, e.g. "Austria (#27)". |
| L07 Interaction | Navigation: zoom and pan on map and scatter plots. Selection: click highlights a country in all views. Details on demand: tooltips. Filter: year, indicator, continents. Brushing and linking: one callback redraws all five views. |
| L08 LLMs | AI tools helped with the code. All findings were checked by us with `insights.py` (human in the loop). |
| L09 Trust | Data source and release in the header, 0 kWh per person on a few small islands treated as missing data, a note when a selected country has no energy mix data (only about 80 countries have it), "No data for this year and continent" instead of empty charts, log scales written in the axis titles, "GDP data end in 2022" note, missing data shown as grey, "Read with care" notes in the findings panel. |

## Typical live changes (exam practice)

| Change | Where |
|---|---|
| Add an indicator to the dropdown | Add the column to `COLUMNS` in `data_preprocess.py` (run it again), then add one line to `INDICATORS` in `config.py` |
| Change a colour | `config.py`: `SOURCES` for the energy mix, `BLUE_SCALE` / `RED_BLUE_SCALE` for the map, `BAR_BLUE`, `SELECTED`, `OTHER` |
| Show more countries in the ranking | `TOP_N` in `charts.py` |
| Let small countries into the ranking | `MIN_POPULATION` in `charts.py` |
| Show more selected countries in the ranking | `head(3)` in `fig_bar` in `charts.py` |
| Show more countries in the energy mix | `MAX_COUNTRIES` in `charts.py` |
| Change the start year or country | `DEFAULT_YEAR` in `config.py`, `value=["AUT"]` of the `selected` dropdown in `app.py` |
| Change the main message or a finding | `HEADLINE` and `FINDINGS` in `app.py` |
| Change what "Show on dashboard" shows | the `dict(...)` after each finding in `FINDINGS` in `app.py` |
| Change a chart type | The `fig_...` function of that chart in `charts.py`, e.g. `px.bar` instead of `px.scatter` |
| Remove the log scale | `log_x=True, log_y=True` in `fig_wealth` in `charts.py` |
