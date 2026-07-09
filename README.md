# NMD Free Discord Project Ideas

This repo runs a daily Discord project-ideas digest from GitHub Actions without paid hosting and without paid AI APIs.

## What It Posts

- `ideas`: practical project ideas from `config/ideas.json`.

The previous Slack automation is no longer used by the GitHub Actions workflow.

## Discord Setup

Create one Discord webhook in the already-created server channel for project ideas.

In Discord:

1. Open the target channel for project ideas.
2. Open `Edit Channel`.
3. Go to `Integrations`.
4. Open `Webhooks`.
5. Create a webhook and copy its URL.

Then add the webhook URL to GitHub repository secrets:

- `DISCORD_WEBHOOK_IDEAS`

## GitHub Setup

1. Create a GitHub repository, for example `nmd-slack-digests`.
2. Push this folder to the repository.
3. Open repository settings.
4. Go to `Secrets and variables` -> `Actions`.
5. Add the Discord webhook secret.
6. Open `Actions` and enable workflows if GitHub asks.

The workflow is scheduled for `06:17 UTC`, which is `09:17 MSK`. GitHub Actions scheduled workflows can be delayed by GitHub's queue, so this is a target time rather than a hard real-time guarantee.

## Local Dry Run

```bash
python -m unittest discover -v
python -m src.digests ideas --dry-run
```

## Customize Sources

- Ideas: `config/ideas.json`
- The idea rotation is deterministic by date, so each day gets a different block from the local idea bank.

## Free-Mode Tradeoff

This project uses a local idea bank and date-based rotation. It is reliable and free, but not generative. You improve quality by adding better ideas to `config/ideas.json`.
