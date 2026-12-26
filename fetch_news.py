#!/usr/bin/env python3
"""Fetch recent AI news from RSS/Atom feeds and write news.json.

Run daily by GitHub Actions (see .github/workflows/daily-news.yml).
Uses only the Python standard library, so there is nothing to install.
"""
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

# Feed name -> feed URL. If a feed stops working, the script skips it and
# keeps going. Edit this list to add or remove sources.
FEEDS = [
    ("TechCrunch", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("The Verge", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
    ("VentureBeat", "https://venturebeat.com/category/ai/feed/"),
    ("MIT Technology Review", "https://www.technologyreview.com/topic/artificial-intelligence/feed"),
    ("Google AI Blog", "https://blog.google/technology/ai/rss/"),
]

MAX_ITEMS = 12                  # stories shown in the app
MAX_AGE = timedelta(hours=48)   # ignore anything older than this
SUMMARY_CHARS = 220             # short excerpt only; the full story is at the link
OUT_FILE = "news.json"
USER_AGENT = "AI-News-Daily/1.0 (personal project)"
IST = timezone(timedelta(hours=5, minutes=30))
GOOGLE_TRANSLATE_URL = "https://translation.googleapis.com/language/translate/v2"  # needs GOOGLE_TRANSLATE_API_KEY
TA_MONTHS = [
    "ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்",
    "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்",
]

ATOM_NS = "{http://www.w3.org/2005/Atom}"
DC_NS = "{http://purl.org/dc/elements/1.1/}"
CONTENT_NS = "{http://purl.org/rss/1.0/modules/content/}"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


def clean(text):
    """Strip HTML tags, decode entities, collapse spaces, shorten."""
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > SUMMARY_CHARS:
        text = text[: SUMMARY_CHARS - 3].rstrip() + "..."
    return text


def parse_date(text):
    """Return a UTC datetime, or None if the date can't be read."""
    if not text:
        return None
    text = text.strip()
    try:
        dt = parsedate_to_datetime(text)  # RSS style: "Thu, 26 Dec 2026 08:00:00 GMT"
    except (TypeError, ValueError):
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))  # Atom style
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def text_of(parent, *paths):
    """Return all text under the first path that exists (handles child tags)."""
    for path in paths:
        node = parent.find(path)
        if node is not None:
            return "".join(node.itertext())
    return ""


def parse_feed(data):
    """Yield (title, link, date_text, summary_text) for RSS 2.0 and Atom feeds."""
    root = ET.fromstring(data)

    for item in root.iter("item"):  # RSS 2.0
        yield (
            text_of(item, "title"),
            text_of(item, "link").strip(),
            text_of(item, "pubDate", DC_NS + "date"),
            text_of(item, "description", CONTENT_NS + "encoded"),
        )

    for entry in root.iter(ATOM_NS + "entry"):  # Atom
        link = ""
        for node in entry.findall(ATOM_NS + "link"):
            if node.get("rel", "alternate") == "alternate":
                link = (node.get("href") or "").strip()
                break
        yield (
            text_of(entry, ATOM_NS + "title"),
            link,
            text_of(entry, ATOM_NS + "published", ATOM_NS + "updated"),
            text_of(entry, ATOM_NS + "summary", ATOM_NS + "content"),
        )


def collect(source, data, cutoff):
    stories = []
    for title_raw, link, date_raw, summary_raw in parse_feed(data):
        title = clean(title_raw)
        when = parse_date(date_raw)
        if not title or not link or when is None or when < cutoff:
            continue
        stories.append({
            "title": title,
            "summary": clean(summary_raw),
            "source": source,
            "url": link,
            "_when": when,
        })
    return stories


def translate_to_tamil(items):
    """Translate title and summary to Tamil with Google Cloud Translation.

    Only runs when the GOOGLE_TRANSLATE_API_KEY secret is set. If the key is
    missing or the call fails, the English text is kept and the daily update
    still works.
    """
    key = os.environ.get("GOOGLE_TRANSLATE_API_KEY", "").strip()
    if not key or not items:
        return items

    # One request: all titles first, then all summaries.
    texts = [s["title"] for s in items] + [s["summary"] for s in items]
    body = json.dumps({"q": texts, "target": "ta", "format": "text"}).encode("utf-8")
    url = GOOGLE_TRANSLATE_URL + "?" + urllib.parse.urlencode({"key": key})
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            reply = json.loads(resp.read().decode("utf-8"))
        translated = [t["translatedText"] for t in reply["data"]["translations"]]
        if len(translated) != len(texts):
            raise ValueError("translation count does not match")
        titles, summaries = translated[: len(items)], translated[len(items):]
        # Build all new values first, so a failed call cannot half-update the list.
        pairs = [(html.unescape(t).strip(), html.unescape(s).strip())
                 for t, s in zip(titles, summaries)]
        for story, (title, summary) in zip(items, pairs):
            story["title"] = title or story["title"]
            story["summary"] = summary or story["summary"]
        print(f"Translated {len(items)} stories to Tamil")
    except Exception as exc:
        print(f"Tamil translation skipped, keeping English ({exc})", file=sys.stderr)
    return items


def main():
    cutoff = datetime.now(timezone.utc) - MAX_AGE
    stories = []

    for source, url in FEEDS:
        try:
            found = collect(source, fetch(url), cutoff)
            print(f"{source}: {len(found)} recent items")
            stories.extend(found)
        except Exception as exc:  # one broken feed should not stop the rest
            print(f"{source}: failed ({exc})", file=sys.stderr)

    stories.sort(key=lambda s: s["_when"], reverse=True)

    seen, unique = set(), []
    for story in stories:
        if story["url"] in seen:
            continue
        seen.add(story["url"])
        story["published"] = story.pop("_when").isoformat(timespec="minutes")
        unique.append(story)
    unique = unique[:MAX_ITEMS]

    if not unique:
        # Keep yesterday's file instead of publishing an empty page.
        print("No stories found. Keeping the existing news.json.", file=sys.stderr)
        return 1

    unique = translate_to_tamil(unique)
    now_ist = datetime.now(IST)
    payload = {
        "updated": f"{now_ist.day} {TA_MONTHS[now_ist.month - 1]} {now_ist.year}",
        "items": unique,
    }
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"Wrote {len(unique)} stories to {OUT_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
