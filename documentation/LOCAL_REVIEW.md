# Local review · Hotel Room Pricing

Open [the overview](http://127.0.0.1:8501/) on the host computer. Use the left sidebar or the next chapter link. On mobile-width screens, open the sidebar using the top-left control.

To restart after shutdown, run in PowerShell from the workspace root.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1 --server.port=8501 --server.headless=true --server.enableAgentApi=false
```

Stop a foreground instance with Ctrl+C. The initial review instance runs in the background. Find its PID with Get-NetTCPConnection -State Listen -LocalPort 8501 and confirm the command line belongs to this project before stopping that process.

## Suggested walkthrough

1. Review the crossover in July and August on the overview. Explore missingness and check the dictionary for lead time.
2. [Filter development bookings](http://127.0.0.1:8501/patterns) by hotel and month. Try January and summer together to check empty results. Reset the controls. Later chapters retain their own fixed samples.
3. Compare mean differences with the adjusted results. Investigate the interaction and why guest mix changes the comparison.
4. Review the May–August 2017 prediction errors. Earlier training data contain seasonal patterns but underestimate later high prices.
5. [Compare two stays](http://127.0.0.1:8501/simulator). The example uses Monday arrivals in January and August 2016 at the resort with 30 days of notice. Change only the number of nights to verify that the accommodation total changes while the nightly estimate stays fixed. The total uses full precision. Currency remains unverified.
6. [Review six decisions](http://127.0.0.1:8501/recommendations) and their validation requirements. Treat them as proposals rather than proven revenue increases.

## Reproduction and verification

The current workspace already has local model and analysis outputs. Steps 1–6 must exist before rebuilding the two new notebooks. From the workspace root use the project interpreter.

```powershell
.\.venv\Scripts\python.exe -m src.scenarios
.\.venv\Scripts\python.exe src/phase5_books.py
.\.venv\Scripts\python.exe tests/check_phase5.py
```

The app uses callable pages in src/chapters.py and st.navigation in app.py. This keeps shared charts and layout conventions in one module. The empty pages directory remains reserved. The app reads precomputed tables, selected Parquet columns, aggregate display data and the verified local pipeline. It never refits or evaluates the test set during interaction. All app inputs remain local. The model and data are currently excluded from Git.

The separate QA runner tests/check_live.py expects a temporary headless Streamlit instance on 127.0.0.1 port 8765 with the agent API enabled for local testing only. The review app does not enable it. Browser QA scripts use headless Edge and playwright-core installed in the temporary hotel-phase5-qa directory. Screenshots are local to outputs/private. The desktop and mobile checks used 1440×960 and 390×844 viewports. These are browser simulations, not physical device or assistive technology certification.
