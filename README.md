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
