# Deployment and verification

## Local review

Use Python 3.13. [Install the app dependencies](../README.md#run-the-application) from the repository root. Test the exact hosted entry point with the local interpreter.

```powershell
.\.appenv\Scripts\python.exe -m streamlit run deployment/streamlit_app.py --server.address=127.0.0.1 --server.port=8502
```

Open [the local deployment preview](http://127.0.0.1:8502/). The entry script resolves the project root and calls app.py, so all eight chapters share the same implementation. It reads the existing theme. No API keys, external databases or remote downloads are required by the app.

## Community Cloud settings

The target is a future public release. Neither the repository nor a live URL is assumed to exist. Use these settings only after the owner approves publication.

| Setting | Value |
|---|---|
| Intended GitHub path | `sorravithj/hotel-room-pricing` |
| Branch | `main` |
| Entry point | `deployment/streamlit_app.py` |
| Python | 3.13 |
| Runtime dependencies | [deployment/requirements.txt](../deployment/requirements.txt) |
| Credentials | None for application operation |

1. After publication approval, create the repository, connect the reviewed local history and verify which files were pushed. Do not include hotel_bookings.csv, parquet files, environments, secrets or private prediction logs.
2. Sign in to [Community Cloud](https://share.streamlit.io/) and authorize access to the intended GitHub account. Select **Create app**, choose the GitHub deployment option and enter the repository, branch and entry point above.
3. Select Python 3.13 in advanced settings. The entry point has an adjacent dependency file to keep Jupyter and Word tooling out of the application runtime. See the [deployment walkthrough](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) and [dependency resolution guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies).
4. Deploy and inspect the build log. Verify the resulting URL while signed out before linking it from the README, CV or LinkedIn profile. Record the deployed commit and actual URL.

## Acceptance checks

- Navigate all eight chapters at desktop and phone widths. Confirm the introduction shows 119,390 source bookings, the regression page uses 48,850 rows and model evaluation covers 21,998 later bookings.
- Step 3 should show the aggregate mode notice without private data. Change property and grouping. The published explorer suppresses property groups below 30. Static statistical tables use their own methodological criteria.
- Confirm that Step 7 gives 55.58 and 192.93 for the default scenarios. Change only nights to check that nightly ADR is stable. Check the error warning and an out-of-range lead combination.
- Confirm the six action areas load and the return link reaches the overview.

## Updates and troubleshooting

Review and test the diff locally before pushing an approved update to the connected branch. Check the [Community Cloud update guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/edit-your-app). Repeat the acceptance checks. If an update fails, restore the last verified files in a follow-up commit and confirm recovery.

| Symptom | Check |
|---|---|
| Module import failure | Confirm the entry point and Python version. Use the adjacent requirements file and inspect the first failing dependency. |
| Missing summary | Verify tracked outputs/metrics and outputs/tables paths with exact capitalization. Never add private booking records to fix a missing summary. |
| Model integrity error | Restore the matching trusted pipeline and selection.json together. Do not bypass the hash check. |
| Model load incompatibility | Match scikit-learn 1.10.0 and the other runtime pins before loading. |
| Slow load or memory pressure | Keep training and Word generation outside the app. Inspect logs and cache sizes, then test again in aggregate mode. |
| Missing public filters | Combined row-level filtering is local only. The portable view intentionally supports one grouping at a time. |

No cloud execution, signed-out access check or live resource benchmark is implied by local verification.
