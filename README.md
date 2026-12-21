# x_automation

A daily Python automation that searches for recent Kenya/AI technology coverage, drafts source-grounded content, summarizes it, and can optionally publish one post to X. The bot runs as a Vercel Cron-triggered FastAPI function; no persistent worker is required.

## Vercel deployment and safety

The production route is `/api/cron`, scheduled for 04:00 UTC (07:00 East Africa Time) in `vercel.json`. On the Vercel Hobby plan, daily Cron jobs run within the scheduled UTC hour, not necessarily at the exact minute. The Python function is configured for the plan's 300-second maximum duration.

The deployment is designed to remain **dormant by default**. The route skips work unless all three Vercel Production variables are explicitly set:

- `BOT_ENABLED=true`
- `POST_TO_X=true`
- `X_AUTOMATION_PUBLISH_APPROVAL=APPROVED`

When publishing is enabled, the route additionally requires `Authorization: Bearer <CRON_SECRET>`. Vercel Cron supplies that header using the `CRON_SECRET` environment variable. The function rejects missing or invalid authorization. It publishes at most one post per invocation and intentionally does not retry an ambiguous X response to reduce duplicate-post risk.

The repo has a direct Vercel source deployment because Vercel's GitHub Login Connection was not authorized. Future GitHub pushes will not auto-deploy to Vercel until the GitHub connection is authorized and the project is linked.

## Vercel environment variables

Add these under **Vercel Dashboard → x-automation → Settings → Environment Variables**, targeting **Production**. Do not add credential values to GitHub or commit them to the repository.

Sensitive credentials (store as encrypted/sensitive variables):

- `TAVILY_API_KEY`
- `GROQ_API_KEY`
- `TWITTER_API_KEY`
- `TWITTER_API_SECRET`
- `TWITTER_ACCESS_TOKEN`
- `TWITTER_ACCESS_SECRET`
- `CRON_SECRET` — generate a random alphanumeric value of at least 32 characters; Vercel sends it as the bearer token to the cron handler.

Non-secret switches (leave publishing disabled until you are ready):

- `BOT_ENABLED=false`
- `POST_TO_X=false`
- `X_AUTOMATION_PUBLISH_APPROVAL=NOT_APPROVED` (change to `APPROVED` only when explicitly opting into public posts)
- Optional: `GROQ_MODEL=llama-3.3-70b-versatile`

Vercel environment-variable changes take effect on a new deployment, so redeploy after updating them. Vercel Cron does not automatically retry failed invocations; inspect the project's Cron Logs when troubleshooting.

## Local setup

Use Python 3.12 or newer:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Fill TAVILY_API_KEY and GROQ_API_KEY in .env
python bot.py --dry-run
```

Local execution defaults to dry-run. To publish locally, configure all four X credentials and set `POST_TO_X=true`.

## Tests

```bash
python -m unittest discover -s tests -v
```

GitHub Actions runs the tests for pushes and pull requests. The separate GitHub bot workflow is manual-only; the scheduled deployment is owned by Vercel to avoid duplicate daily runs.
