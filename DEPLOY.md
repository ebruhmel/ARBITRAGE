# Deploying ARBITRAGE

The site is live at https://arbitrage-finance.streamlit.app. To deploy it again, the
repository must be public first: on GitHub, choose Settings, General, Danger Zone,
Change visibility.

The course instructor approved how the site loads rents. Some questions about Zillow's terms
remain open; see [DATA.md](DATA.md).

## Streamlit Community Cloud settings
Sign in at https://share.streamlit.io with the GitHub account that owns the repository,
choose **Create app**, then say you already have an app.

| Setting | Value |
|---|---|
| Repository | `ebruhmel/ARBITRAGE` |
| Branch | `main` |
| Main file path | `streamlit_app.py` |
| App URL | Any available name, such as `arbitrage-counties` |
| Advanced settings: Python version | 3.14, or 3.13 if 3.14 is not offered |
| Advanced settings: Secrets | Leave empty |

Streamlit reads `requirements.txt` and `.streamlit/config.toml` by itself. No data files
need uploading.

## After deploying, check
- [ ] Open the app in a private window, signed out.
- [ ] All six sections load.
- [ ] Investor Profile's top five starts with Hennepin County, MN at 91.2.
- [ ] Market Screener's map appears. Its table toolbar has no download button, and
      the downloaded CSV has no rent columns.
- [ ] The Zillow credit is at the bottom of every section.
- [ ] Add the app's address to `README.md`.

**Before grading:** open the app. Streamlit puts it to sleep after 12 hours without
visitors, and waking it takes a click.

## If something goes wrong
| Problem | What to do |
|---|---|
| "Rent data is unavailable" | Press Try again. If it persists, check that the address in `arbitrage/data.py` still opens |
| "The map hasn't loaded" | Plotly's outline file is unreachable. The rest of the site still works |
| "Oh no" | Open Manage app, read the log, and reboot |
| Zillow objects to the rent data | Delete the app in Streamlit and make the repository private |

Tested on a Mac with Python 3.13 and 3.14, and on Streamlit's servers with Python 3.14.
