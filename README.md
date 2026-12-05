# NewsRadar — Agentic AI classroom lab

A bounded, scheduled news-monitoring web app for college students. Python 3.10+; no pip packages required. Run one copy per student or team. This is a teaching prototype, not a production multi-tenant service.

## 1. Run a no-network demo (Windows PowerShell)

```powershell
cd newsradar
$env:DEMO_MODE = '1'
python app.py
```

macOS/Linux: `DEMO_MODE=1 python3 app.py`. Open **http://127.0.0.1:8000** in your browser. Add a topic, select 5 minutes, and refresh after about 5–10 seconds. Three explicitly synthetic headlines appear; use **Check now** and refresh again to observe zero new items. Wait for the next scheduled check, inspect the log, pause/resume, and delete. Ctrl+C stops the server. Checks continue while the server runs even when the browser closes. For local demo and live modes, the default database filenames are different.

## 2. Search real news (no API key)

Stop the server. On Windows: `$env:DEMO_MODE='0'; python app.py`. On macOS/Linux: `DEMO_MODE=0 python3 app.py`. Add a topic (e.g. `battery recycling`). The backend requests a Google News search RSS feed with a seven-day filter, US English edition, and keeps up to 30 items per response. It records headline, publisher, date, source link, and a relevance note. Read the source; search results may be incomplete, misleading, stale or duplicated across publishers. Google News RSS is an undocumented interface; availability and terms can change. It may return errors or few results depending on query and location. No full articles are fetched, and this is not a comprehensive news search. The search-only baseline is **a deterministic agentic workflow, not an LLM**.

## 3. Enable optional AI reasoning

Create an API key at https://platform.openai.com/api-keys and choose an available model supporting the Responses API and JSON object output. Billing may apply. Never paste keys into source files, browser code or slides.

PowerShell:
```powershell
$env:DEMO_MODE='0'
$env:OPENAI_API_KEY='YOUR_KEY'
$env:OPENAI_MODEL='YOUR_SUPPORTED_MODEL_ID'
python app.py
```
macOS/Linux:
```bash
export DEMO_MODE=0
export OPENAI_API_KEY='YOUR_KEY'
export OPENAI_MODEL='YOUR_SUPPORTED_MODEL_ID'
python3 app.py
```
The agent sends only the topic, headline and publisher for up to 10 new items per run to the Responses API; it requests short relevance notes grounded solely in the provided text and disables response storage (`store: false`). Remaining items receive a search-match note. Malformed outputs, network errors or unsupported models fall back to the deterministic note; the run log indicates fallback. Model output is untrusted, escaped, length-limited, and never executed. Do not enter private or sensitive topics. API providers may retain data under their applicable policies. Demo mode never calls the API. Notes are **not article summaries or verified facts**. Already saved headlines will not be re-annotated; add a different topic or delete/re-create an existing monitor if needed.

## 4. How it works

`app.py` handles browser forms, input validation, CSRF checks, safe HTML, and the dashboard. `agent.py` handles RSS retrieval, deduplication, optional LLM triage, SQLite persistence, and scheduler. Every 5 seconds the single scheduler examines the earliest active due monitor, reserves its next run, checks the source, compares fingerprints against stored entries, saves new results, and logs the outcome. Each monitor has an interval of 5, 15, 30, 60, 360 or 1440 minutes. A manual check queues an immediate check and resumes a paused monitor. A pause prevents future runs (an already-started run can finish). On a failed feed check it waits until the next interval. If offline or shut down, checks do not run; after restart the overdue monitor runs once, not once for each missed interval. One scheduler processes monitors sequentially, so times are approximate. Maximum 10 monitors, 100 stored items and 50 logs per monitor; older forgotten items can reappear. Dashboard shows the latest 100 items and 15 runs across monitors. Duplicate identity is normalized headline + publisher, not semantic story identity.

## 5. Deploy on Render (public HTTPS URL, password protected)

1. Create a Git repository with the **contents of this directory at its root**, including `render.yaml`. Do not commit `.env`, keys, database or private information. Push it to GitHub/GitLab.
2. Sign in to https://dashboard.render.com/ and choose New > Blueprint; connect the repository. Review the configuration and current pricing **before approving**. `render.yaml` selects a paid Starter web service with a 1 GB persistent disk. Render's free service spins down and has no persistent disk, making it unsuitable for unattended checks.
3. Enter `APP_PASSWORD` (at least 12 characters; use a strong unique password). The service binds to `0.0.0.0`, uses Render's injected `PORT`, and persists SQLite at `/var/data/newsradar.sqlite3`.
4. Optional: add `OPENAI_API_KEY` and `OPENAI_MODEL` as secret/environment variables in the service settings; restart/redeploy. Do not use demo and live modes with the same explicit `DATA_PATH`.
5. Apply the Blueprint. After deploy succeeds, copy the service's **actual** `https://...onrender.com` URL from Render. Open it, authenticate as `student` with your configured password, and create a monitor. Close your browser, wait at least one interval, reopen and verify the activity log. Restart the service and confirm data persists. `/health` is a public liveness endpoint, not a scheduler health guarantee.
6. Use one instance only; no autoscaling or additional worker processes with this SQLite scheduler. Shut down the paid service and delete resources when the exercise is over if no longer needed. Password access is shared and does not separate users; deploy a separate copy for each team. Do not expose this teaching HTTP server directly without HTTPS. For production use a hardened web framework, individual auth, per-user quotas, queue/worker, monitoring and a managed database.

Docker alternative: `docker build -t newsradar .` then `docker run --rm -p 127.0.0.1:8000:8000 -e APP_PASSWORD=change-this-to-a-strong-password -e DEMO_MODE=1 -v newsradar-demo:/data newsradar`. For live, use a separate volume and `DEMO_MODE=0`. The image itself is not a hosting service.

## 6. Test and extend

`python -m unittest discover -s tests -v`

Suggested lab: demonstrate the first and second checks, a scheduled check with browser closed, pause/resume, persistence after restart, and a simulated source failure. Record screenshot and log evidence. Compare optional AI notes to the source headlines; identify overclaims and propose a safer prompt. Extend with language/region selection, a vetted source API, source diversity, per-user accounts or email alerts (require explicit consent).

## File map

- `app.py`: web server and dashboard HTML
- `agent.py`: search, memory, optional model, scheduling
- `style.css`: responsive dashboard styling
- `tests/test_agent.py`: automated test suite
- `render.yaml`: deployment blueprint (paid service)
- `Dockerfile`: alternative container deployment
- `requirements.txt`: no external Python dependencies
- `.gitignore`: prevents committing keys/database

## References

- OpenAI Responses API: https://developers.openai.com/api/reference/resources/responses/methods/create
- OpenAI quickstart: https://developers.openai.com/api/docs/quickstart
- Google News RSS search format (third-party documentation): https://feeder.co/knowledge-base/rss-feed-creation/google-news-rss-feeds/
- Render deployment: https://render.com/docs/your-first-deploy
- Render free service limits: https://render.com/docs/free
- Render persistent disks: https://render.com/docs/disks
- Python HTTP server (not recommended for production): https://docs.python.org/3/library/http.server.html
- SQLite: https://docs.python.org/3/library/sqlite3.html

Verification performed during packaging: local automated tests and synthetic browser/dashboard smoke test. Real RSS and paid AI calls, Docker build and hosted deployment were not verified. No public URL has been provisioned yet.
