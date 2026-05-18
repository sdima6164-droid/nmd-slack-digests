# NMD Free Slack Digests

This repo runs daily Slack digests from GitHub Actions without paid hosting and without paid AI APIs.

## What It Posts

- `weather`: weather project news and signals.
- `youtube`: AI agents, official AI product news, practical automation, and AI project monetization digest in RU/EN.
- `ideas`: practical project ideas from `config/ideas.json`.

## Slack Setup

Create one Slack Incoming Webhook per channel:

- `#weather-project-news`
- `#ai-engineering-youtube`
- `#project-ideas`

Then add the webhook URLs to GitHub repository secrets:

- `SLACK_WEBHOOK_WEATHER`
- `SLACK_WEBHOOK_AI_YOUTUBE`
- `SLACK_WEBHOOK_IDEAS`

Slack webhook docs: https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks/

## GitHub Setup

1. Create a GitHub repository, for example `nmd-slack-digests`.
2. Push this folder to the repository.
3. Open repository settings.
4. Go to `Secrets and variables` -> `Actions`.
5. Add the three Slack webhook secrets.
6. Open `Actions` and enable workflows if GitHub asks.

The workflow is scheduled for `06:17 UTC`, which is `09:17 MSK`. GitHub Actions scheduled workflows can be delayed by GitHub's queue, so this is a target time rather than a hard real-time guarantee.

## Local Dry Run

```bash
python -m unittest discover -v
python -m src.digests weather --dry-run
python -m src.digests youtube --dry-run
python -m src.digests ideas --dry-run
```

## Customize Sources

- Weather sources: `config/weather_sources.json`
- AI agents and monetization sources: `config/youtube_sources.json`
- Ideas: `config/ideas.json`
- Weather project note: `project_notes/weather_project.md`

The AI digest is intentionally source-based, not hype-based. It currently watches official/product feeds such as GitHub Changelog, LangChain, Hugging Face, NVIDIA, AWS ML, Microsoft AI, plus Google News RSS searches for practical agents, phone/email/customer-support automation, and AI monetization case studies. It filters out items older than 3 days so the daily post does not keep repeating the same stale links.

You can still add trusted YouTube channels later. YouTube supports channel RSS feeds in this format:

```text
https://www.youtube.com/feeds/videos.xml?channel_id=CHANNEL_ID
```

## Free-Mode Tradeoff

This project uses RSS and keyword scoring. It is reliable and free, but less intelligent than an LLM-based digest. You can improve quality by adding better RSS feeds and more specific keywords.
