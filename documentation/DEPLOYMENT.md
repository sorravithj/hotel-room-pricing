# Deployment and verification

## Local review

Use Python 3.13. [Install the app dependencies](../README.md#run-the-application) from the repository root. Test the exact hosted entry point with the local interpreter.

```powershell
.\.appenv\Scripts\python.exe -m streamlit run deployment/streamlit_app.py --server.address=127.0.0.1 --server.port=8502
```

Open [the local deployment preview](http://127.0.0.1:8502/). The entry script resolves the project root and calls app.py, so all eight chapters share the same implementation. It reads the existing theme. No API keys, external databases or remote downloads are required by the app.

## Community Cloud settings

Update the existing [app](https://sorravithj-hotel-room-pricing-deploymentstreamlit-app-4qbz7x.streamlit.app/) from [GitHub](https://github.com/sorravithj/hotel-room-pricing). Keep its URL and the following settings.

| Setting | Value |
|---|---|
| GitHub repository | `sorravithj/hotel-room-pricing` |
| Branch | `main` |
| Entry point | `deployment/streamlit_app.py` |
| Python | 3.13 |
| Runtime dependencies | [deployment/requirements.txt](../deployment/requirements.txt) |
| Credentials | None for application operation |

1. Run the [local checks](LOCAL_REVIEW.md) and inspect `git diff`. Stage only reviewed files. Keep raw bookings, Parquet, environments, secrets and private predictions local.
2. Run `.\.venv\Scripts\python.exe tests/check_release.py` against the staged file list. Check `git diff --cached --check` and `git diff --cached --stat`.
3. Commit with `git commit -m "Update pricing analysis and presentation"`, then `git push origin main`. Compare `git rev-parse HEAD` with `git ls-remote origin refs/heads/main`.
4. Let the existing connected app refresh. Inspect Manage app logs when signed in and verify the public URL in a clean browser. Keep deployment/requirements.txt beside the entry point.

## Acceptance checks

- Navigate all eight chapters at desktop and phone widths. Confirm the introduction shows 119,390 source bookings, the regression count matches model_comparison.csv and model evaluation covers 21,998 later bookings.
- Step 3 should show the aggregate mode notice without private data. Change property and grouping. The published explorer suppresses property groups below 30. Static statistical tables use their own methodological criteria.
- Confirm that Step 7 gives 55.58 and 192.93 for the default scenarios. Change only nights to check that nightly ADR is stable. Check the error warning and an out-of-range lead combination.
- Confirm the six action areas load and the return link reaches the overview.

## Updates and troubleshooting

Review and test the diff locally before pushing an approved update to the connected branch. Check the [Community Cloud update guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/edit-your-app). Repeat the acceptance checks. If an update fails, restore the last verified files in a follow-up commit and confirm recovery.

| Symptom | Check |
|---|---|
| Some pages fail after a module moves | If fresh portable tests pass, check logs for stale imports and reboot the existing app from Manage app. Verify all eight pages again. |
| Module import failure | Confirm the entry point and Python version. Use the adjacent requirements file and inspect the first failing dependency. |
| Missing summary | Verify tracked outputs/metrics and outputs/tables paths with exact capitalization. Never add private booking records to fix a missing summary. |
| Model integrity error | Restore the matching trusted pipeline and selection.json together. Do not bypass the hash check. |
| Model load incompatibility | Match scikit-learn 1.10.0 and the other runtime pins before loading. |
| Slow load or memory pressure | Keep training and Word generation outside the app. Inspect logs and cache sizes, then test again in aggregate mode. |
| Missing public filters | Combined row-level filtering is local only. The portable view intentionally supports one grouping at a time. |

No cloud execution, signed-out access check or live resource benchmark is implied by local verification.
