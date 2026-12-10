# Deploying ARBITRAGE

Status on 2026-12-09: ready, but **not deployed**. The repository is private.

## Before going public
1. **Read Zillow's current terms** in a browser:
   https://www.zillow.com/corporate/terms-of-use/. Check that the section on aggregate data
   still allows displaying it with credit.
2. **Ask the instructor** whether reading rents from the course repository is acceptable.
3. **Make the repository public** on GitHub: Settings, General, Danger Zone, Change
   visibility. The rubric requires it, and Streamlit then needs fewer GitHub permissions.

Licensing is **not fully resolved**. Zillow allows displaying derived data with credit, but
whether its terms cover this rent file, and reading it from the course's copy, is unclear.
That copy is not evidence of permission. [DATA.md](DATA.md) has the details.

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
| Zillow or the instructor objects | Delete the app in Streamlit and make the repository private |

Testing so far was on a Mac with Python 3.13 and 3.14, not on Streamlit's Linux servers.
