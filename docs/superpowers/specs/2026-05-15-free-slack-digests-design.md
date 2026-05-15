# Free Slack Digests Design

## Goal

Run daily Slack digests from the cloud even when the laptop is off, without paid AI or paid hosting.

## Approach

Use GitHub Actions as the scheduler and Python standard-library scripts as the digest engine. The scripts fetch public RSS feeds, YouTube channel RSS feeds, and Google News RSS search feeds, then post formatted messages to Slack Incoming Webhook URLs stored as GitHub Secrets.

## Channels

- `#weather-project-news`: weather project signals, weather-market context, project notes, and useful next actions.
- `#ai-engineering-youtube`: RU/EN AI engineering YouTube videos and channel links.
- `#project-ideas`: practical project/MVP ideas rotated from a local idea bank.

## Free-Mode Constraints

This mode does not call OpenAI, YouTube Data API, or paid hosting services. It uses RSS and simple keyword scoring, so the output is reliable and free but less nuanced than LLM-written summaries.

## Secrets

The workflow expects these GitHub repository secrets:

- `SLACK_WEBHOOK_WEATHER`
- `SLACK_WEBHOOK_AI_YOUTUBE`
- `SLACK_WEBHOOK_IDEAS`

## Schedule

GitHub Actions cron runs in UTC. For 09:00 Moscow time, the workflow uses 06:00 UTC.
