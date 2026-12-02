
import requests
import json
import re

from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin

KST = timezone(timedelta(hours=9))

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept-Language": "en-US,en;q=0.9"
}


def fetch(url, params=None):

    response = requests.get(
        url,
        params=params,
        headers=HEADERS,
        timeout=20
    )

    response.raise_for_status()

    return response


def timestamp(value):

    value = float(value)

    if value > 100000000000:
        value /= 1000

    return datetime.fromtimestamp(
        value, KST
    ).isoformat()


def binance():

    data = fetch(
        "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query",
        {
            "type": 1,
            "pageNo": 1,
            "pageSize": 20
        }
    ).json()

    results = []

    for catalog in data["data"]["catalogs"]:

        for article in catalog["articles"]:

            results.append({
                "exchange": "BINANCE",
                "id": str(article["id"]),
                "title": article["title"],
                "category": catalog["catalogName"],
                "published": timestamp(
                    article["releaseDate"]
                ),
                "url": (
                    "https://www.binance.com/en/support/announcement/"
                    + article["code"]
                )
            })

    return results


def bybit():

    response = fetch(
        "https://announcements.bybit.com/en/"
    )

    match = re.search(
        r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>',
        response.text,
        re.S
    )

    if not match:
        raise ValueError("BYBIT JSON not found")

    data = json.loads(match.group(1))

    articles = data["props"]["pageProps"][
        "articleInitEntity"
    ]["list"]

    results = []

    for article in articles:

        results.append({
            "exchange": "BYBIT",
            "id": article["objectID"],
            "title": article["title"],
            "category": article["category"]["title"],
            "published": timestamp(
                article["publish_time"]
            ),
            "url": urljoin(
                "https://announcements.bybit.com/en/",
                article["url"].lstrip("/")
            )
        })

    return results


def bithumb():

    data = fetch(
        "https://api.bithumb.com/v1/notices"
    ).json()

    results = []

    for article in data:

        published = datetime.fromisoformat(
            article["published_at"]
        )

        if published.tzinfo is None:
            published = published.replace(tzinfo=KST)

        results.append({
            "exchange": "BITHUMB",
            "id": article["pc_url"].rstrip("/").split("/")[-1],
            "title": article["title"],
            "category": ", ".join(
                article.get("categories", [])
            ),
            "published": published.astimezone(KST).isoformat(),
            "modified": article.get("modified_at", ""),
            "url": article["pc_url"]
        })

    return results


SOURCES = {
    "BINANCE": binance,
    "BYBIT": bybit,
    "BITHUMB": bithumb
}


def collect_one(item):

    name, function = item

    try:

        articles = function()

        if not articles:
            raise ValueError("Empty announcement list")

        unique = {
            article["id"]: article
            for article in articles
        }

        articles = list(unique.values())

        print(f"{name}: SUCCESS | {len(articles)} articles")

        return name, articles, None

    except Exception as error:

        print(f"{name}: FAILED | {type(error).__name__}")

        return name, [], type(error).__name__


def collect_all():

    with ThreadPoolExecutor(max_workers=3) as executor:

        return list(executor.map(
            collect_one,
            SOURCES.items()
        ))


if __name__ == "__main__":

    print("=" * 55)
    print("EXCHANGE INTELLIGENCE V1.0")
    print("Announcement Collection Test")
    print("=" * 55)

    for name, articles, error in collect_all():

        if error:
            continue

        articles.sort(
            key=lambda x: x["published"],
            reverse=True
        )

        for article in articles[:3]:

            print("-" * 55)
            print("EXCHANGE:", article["exchange"])
            print("TITLE:", article["title"])
            print("CATEGORY:", article["category"])
            print("PUBLISHED:", article["published"])
            print("URL:", article["url"])

    print("=" * 55)
    print("Collection test complete")
