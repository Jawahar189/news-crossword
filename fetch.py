"""Cache dated Guardian reporting locally for persona reading."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

SECTIONS = {"sports": ["sport", "football"], "entertainment": ["film", "music", "culture"],
            "current_affairs": ["business", "politics", "technology"]}
BASE = "https://www.theguardian.com"


def soup(url):
    response = requests.get(url, timeout=20)
    response.raise_for_status()
    return BeautifulSoup(response.content, "html.parser", from_encoding="utf-8")


def article(pair):
    url, topic = pair
    try:
        page = soup(url)
        published = page.select_one('meta[property="article:published_time"]')["content"][:10]
        title = page.h1.get_text(" ", strip=True)
        body = " ".join(p.get_text(" ", strip=True) for p in page.select("article .article-body-commercial-selector p, article [data-gu-name='body'] p, #maincontent p"))
        if len(body) > 400:
            return dict(title=title, url=url, topic=topic, body=body, published_date=published)
    except (requests.RequestException, AttributeError, TypeError, KeyError) as error:
        print(url, error)


def fetch(day):
    path = Path(f"cache/{day}.json")
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        return
    stamp = day.strftime("%Y/%b/%d").lower()
    links = {}
    for topic, sections in SECTIONS.items():
        for section in sections:
            try:
                page = soup(f"{BASE}/{section}/{stamp}/all")
            except requests.RequestException as error:
                print(error)
                continue
            for a in page.select("a[href]"):
                url = urljoin(BASE, a["href"]).split("?")[0]
                if (url.startswith(BASE + "/") and f"/{stamp}/" in url
                        and not any(x in url for x in ("/live/", "/video/", "/gallery/", "/audio/", "#"))
                        and not url.endswith("/all")):
                    links.setdefault(url, topic)
                if list(links.values()).count(topic) >= 5:
                    break
            if list(links.values()).count(topic) >= 5:
                break
    with ThreadPoolExecutor(4) as pool:
        stories = [s for s in pool.map(article, links.items()) if s and s["published_date"] == str(day)]
    counts = {t: sum(s["topic"] == t for s in stories) for t in SECTIONS}
    print(day, counts, flush=True)
    if min(counts.values()) >= 1:
        path.write_text(json.dumps(stories, ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    for i in range(int(sys.argv[2])):
        fetch(date.fromisoformat(sys.argv[1]) + timedelta(days=i))