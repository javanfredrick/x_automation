# x_automation

A run-once Python workflow that searches for recent Kenya/AI technology coverage, drafts a source-grounded article, summarizes it, and can optionally publish one post to X. GitHub Actions is used for the daily run so there is no always-on process to maintain.

## Safety and publishing behavior

The bot defaults to **dry-run**. Importing the module creates no API clients and makes no network calls. A local run only publishes when `POST_TO_X=true` and all four X credentials are present. The GitHub scheduled workflow stays skipped unless the repository Actions variable `X_AUTOMATION_PUBLISH_APPROVAL=APPROVED` is newly added and both `BOT_ENABLED=true` and `POST_TO_X=true` are set.

Do not add API key values to the repository. Configure these GitHub Actions **secrets** to enable generation and publishing:

- `TAVILY_API_KEY`
- `GROQ_API_KEY`
- `TWITTER_API_KEY`
- `TWITTER_API_SECRET`
- `TWITTER_ACCESS_TOKEN`
- `TWITTER_ACCESS_SECRET`

Configure these repository Actions **variables** only when you are ready to enable the daily public posting workflow:

- `BOT_ENABLED=true`
- `POST_TO_X=true`
- `X_AUTOMATION_PUBLISH_APPROVAL=APPROVED` (fresh, explicit opt-in for public posting)
- Optional: `GROQ_MODEL=llama-3.3-70b-versatile`

The workflow runs at 07:00 East Africa Time (04:00 UTC), and can also be manually dispatched. GitHub Actions does not guarantee an exact start time. Leave the approval variable unset to prevent scheduled public publishing.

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

To publish locally, configure all four X credentials and set `POST_TO_X=true`. A post is sent at most once per invocation; the code intentionally does not retry X publishing after an ambiguous response to reduce duplicate-post risk.

## Tests

```bash
python -m unittest discover -s tests -v
```

GitHub Actions runs this suite for pushes and pull requests. The daily bot workflow is separate and remains gated until explicitly enabled.
