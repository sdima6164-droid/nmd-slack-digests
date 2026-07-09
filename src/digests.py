from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import html
import json
import os
import ssl
import sys
import textwrap
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class DigestItem:
    title: str
    url: str
    source: str
    published: dt.datetime | None
    summary: str = ""


def load_json(path: Path) -> dict | list:
    return json.loads(path.read_text(encoding="utf-8"))


def fetch_url(url: str, timeout: int = 20) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "nmd-discord-digests/1.0 (+https://github.com/)",
            "Accept": "application/rss+xml, application/xml, text/xml, */*",
        },
    )
    try:
        return read_response(request, timeout=timeout)
    except ssl.SSLCertVerificationError:
        context = ssl._create_unverified_context()
        return read_response(request, timeout=timeout, context=context)
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, ssl.SSLCertVerificationError):
            context = ssl._create_unverified_context()
            return read_response(request, timeout=timeout, context=context)
        raise


def read_response(request: urllib.request.Request, timeout: int = 20, context: ssl.SSLContext | None = None) -> str:
    kwargs = {"timeout": timeout}
    if context is not None:
        kwargs["context"] = context
    with urllib.request.urlopen(request, **kwargs) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


def text_of(node: ET.Element, tag: str) -> str:
    child = node.find(tag)
    if child is None or child.text is None:
        return ""
    return html.unescape(child.text).strip()


def parse_date(value: str) -> dt.datetime | None:
    if not value:
        return None
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def parse_rss(xml_text: str, source: str) -> list[DigestItem]:
    root = ET.fromstring(xml_text)
    items: list[DigestItem] = []

    for item in root.findall(".//item"):
        title = text_of(item, "title")
        url = text_of(item, "link")
        summary = strip_html(text_of(item, "description"))
        published = parse_date(text_of(item, "pubDate"))
        if title and url:
            items.append(DigestItem(title=title, url=url, source=source, published=published, summary=summary))

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    for entry in root.findall(".//atom:entry", ns):
        title = text_of_ns(entry, "title", ns)
        url = ""
        link = entry.find("atom:link", ns)
        if link is not None:
            url = html.unescape(link.attrib.get("href", "")).strip()
        summary = strip_html(text_of_ns(entry, "summary", ns) or text_of_ns(entry, "content", ns))
        published = parse_date(text_of_ns(entry, "published", ns) or text_of_ns(entry, "updated", ns))
        if title and url:
            items.append(DigestItem(title=title, url=url, source=source, published=published, summary=summary))

    return items


def text_of_ns(node: ET.Element, tag: str, ns: dict[str, str]) -> str:
    child = node.find(f"atom:{tag}", ns)
    if child is None or child.text is None:
        return ""
    return html.unescape(child.text).strip()


def strip_html(value: str) -> str:
    text = []
    in_tag = False
    for char in value:
        if char == "<":
            in_tag = True
            text.append(" ")
        elif char == ">":
            in_tag = False
        elif not in_tag:
            text.append(char)
    return " ".join("".join(text).split())


def score_item(item: DigestItem, keywords: list[str]) -> int:
    haystack = f"{item.title} {item.summary} {item.source}".lower()
    score = 0
    for keyword in keywords:
        needle = keyword.lower()
        if needle and needle in haystack:
            score += 2 if needle in item.title.lower() else 1
    if item.published:
        age_hours = (dt.datetime.now(dt.timezone.utc) - item.published).total_seconds() / 3600
        if age_hours <= 48:
            score += 2
        elif age_hours <= 168:
            score += 1
    return score


def filter_items(
    items: list[DigestItem],
    required_any: list[str] | None = None,
    deny_keywords: list[str] | None = None,
    max_age_days: int | None = None,
    now: dt.datetime | None = None,
    include_undated: bool = False,
) -> list[DigestItem]:
    required_any = required_any or []
    deny_keywords = deny_keywords or []
    now = now or dt.datetime.now(dt.timezone.utc)
    filtered: list[DigestItem] = []
    for item in items:
        haystack = f"{item.title} {item.summary} {item.source}".lower()
        if deny_keywords and any(keyword.lower() in haystack for keyword in deny_keywords):
            continue
        if required_any and not any(keyword.lower() in haystack for keyword in required_any):
            continue
        if max_age_days is not None:
            if item.published is None and not include_undated:
                continue
            if item.published is not None and now - item.published > dt.timedelta(days=max_age_days):
                continue
        filtered.append(item)
    return filtered


def dedupe_items(items: list[DigestItem]) -> list[DigestItem]:
    seen: set[str] = set()
    unique: list[DigestItem] = []
    for item in items:
        key = item.url.split("?")[0].rstrip("/")
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def collect_items(sources: list[dict], keywords: list[str], max_per_source: int = 8) -> list[DigestItem]:
    all_items: list[DigestItem] = []
    for source in sources:
        try:
            xml_text = fetch_url(source["url"])
            items = parse_rss(xml_text, source.get("name", source["url"]))
            all_items.extend(items[:max_per_source])
        except (KeyError, ET.ParseError, urllib.error.URLError, TimeoutError) as exc:
            all_items.append(
                DigestItem(
                    title=f"Не удалось прочитать источник: {source.get('name', source.get('url', 'unknown'))}",
                    url=source.get("url", "https://example.com"),
                    source="system",
                    published=None,
                    summary=str(exc),
                )
            )

    unique = dedupe_items(all_items)
    return sorted(unique, key=lambda item: (score_item(item, keywords), item.published or dt.datetime.min.replace(tzinfo=dt.timezone.utc)), reverse=True)


def collect_configured_items(config: dict, max_per_source: int = 8) -> list[DigestItem]:
    items = collect_items(config["sources"], config["keywords"], max_per_source=max_per_source)
    return filter_items(
        items,
        config.get("required_any"),
        config.get("deny_keywords"),
        max_age_days=config.get("max_age_days"),
        include_undated=config.get("include_undated", False),
    )


def markdown_link(url: str, title: str) -> str:
    clean_title = title.replace("[", "(").replace("]", ")").replace("\n", " ").strip()
    return f"[{clean_title}]({url})"


def truncate_for_discord(message: str, limit: int = 2000) -> str:
    if len(message) <= limit:
        return message
    return message[: limit - 1].rstrip() + "…"


def short_summary(value: str, max_len: int = 180) -> str:
    value = " ".join(value.split())
    if len(value) <= max_len:
        return value
    return value[: max_len - 1].rstrip() + "…"


def build_brief_summary(items: list[DigestItem], empty_summary: str) -> str:
    if not items:
        return empty_summary
    titles = [item.title.rstrip(".") for item in items[:3]]
    if len(titles) == 1:
        return f"Главный сигнал: {titles[0]}."
    return "Главные сигналы: " + "; ".join(titles) + "."


def format_items(title: str, items: list[DigestItem], footer: str, limit: int = 6) -> str:
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).strftime("%Y-%m-%d")
    lines = [f"*{title}* — {today}", ""]
    if not items:
        lines.append("Пока нет свежих сигналов. Стоит проверить источники и расширить список RSS.")
    for index, item in enumerate(items[:limit], start=1):
        summary = short_summary(item.summary)
        suffix = f" — {summary}" if summary else ""
        lines.append(f"{index}. {markdown_link(item.url, item.title)}")
        lines.append(f"   Источник: {item.source}{suffix}")
    lines.extend(["", f"*Краткий итог:* {build_brief_summary(items[:limit], 'Свежих материалов по заданным фильтрам сегодня не найдено.')}"])
    lines.append(f"*Что сделать дальше:* {footer}")
    return "\n".join(lines)


def pick_daily_ideas(ideas: list[dict], day: dt.date, count: int = 3) -> list[dict]:
    if not ideas:
        return []
    start = (day.toordinal() * count) % len(ideas)
    return [ideas[(start + offset) % len(ideas)] for offset in range(min(count, len(ideas)))]


def build_ideas_message(ideas: list[dict], day: dt.date) -> str:
    lines = [f"*Идеи проектов* — {day.isoformat()}", ""]
    for index, idea in enumerate(ideas, start=1):
        steps = "; ".join(idea["first_steps"])
        lines.extend(
            [
                f"{index}. *{idea['title']}*",
                f"   *Проблема:* {idea['problem']}",
                f"   *MVP:* {idea['mvp']}",
                f"   *Почему сейчас:* {idea['why_now']}",
                f"   *Зависимости:* {idea['dependencies']}",
                f"   *Первые шаги:* {steps}",
            ]
        )
    if ideas:
        titles = "; ".join(idea["title"] for idea in ideas[:3])
        lines.extend(["", f"*Краткий итог:* Сегодняшние идеи: {titles}."])
    else:
        lines.extend(["", "*Краткий итог:* Сегодня нет идей в конфиге, нужно расширить `config/ideas.json`."])
    return "\n".join(lines)


def post_to_discord(webhook_url: str, message: str) -> None:
    payload = json.dumps({"content": truncate_for_discord(message)}).encode("utf-8")
    request = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        body = response.read().decode("utf-8", errors="replace")
        if response.status >= 300:
            raise RuntimeError(f"Discord webhook failed: {response.status} {body}")


def build_weather_message() -> str:
    config = load_json(ROOT / "config" / "weather_sources.json")
    items = collect_configured_items(config)
    notes_path = ROOT / "project_notes" / "weather_project.md"
    note = notes_path.read_text(encoding="utf-8").strip() if notes_path.exists() else ""
    footer = "обновить проектные заметки и добавить новый источник сигнала."
    if note:
        footer = short_summary(note, 220)
    return format_items("Weather project news", items, footer, limit=6)


def build_youtube_message() -> str:
    config = load_json(ROOT / "config" / "youtube_sources.json")
    items = collect_configured_items(config, max_per_source=5)
    return format_items("AI agents & monetization radar", items, "выбрать 1 практический материал и превратить его в эксперимент для NMD или личной автоматизации.", limit=8)


def build_project_ideas_message() -> str:
    ideas = load_json(ROOT / "config" / "ideas.json")
    day = dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).date()
    return build_ideas_message(pick_daily_ideas(ideas, day, count=3), day)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Build and post free Discord digests.")
    parser.add_argument("digest", choices=["weather", "youtube", "ideas"])
    parser.add_argument("--dry-run", action="store_true", help="Print message instead of posting.")
    args = parser.parse_args(argv)

    builders = {
        "weather": ("DISCORD_WEBHOOK_WEATHER", build_weather_message),
        "youtube": ("DISCORD_WEBHOOK_AI_YOUTUBE", build_youtube_message),
        "ideas": ("DISCORD_WEBHOOK_IDEAS", build_project_ideas_message),
    }
    env_name, builder = builders[args.digest]
    message = builder()

    if args.dry_run:
        print(message)
        return 0

    webhook_url = os.environ.get(env_name)
    if not webhook_url:
        print(f"Missing environment variable: {env_name}", file=sys.stderr)
        return 2

    post_to_discord(webhook_url, message)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
