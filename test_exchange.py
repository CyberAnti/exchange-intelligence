
import requests
import re
import json
from html.parser import HTMLParser

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept-Language": "en-US,en;q=0.9"
}


class LinkParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):

        if tag == "a":
            href = dict(attrs).get("href", "")

            if "/article/" in href:
                self.links.append(href)


print("=" * 55)
print("EXCHANGE Intelligence V1.0")
print("Advanced Source Test")
print("=" * 55)


# BYBIT

try:

    r = requests.get(
        "https://announcements.bybit.com/en/",
        headers=HEADERS,
        timeout=20
    )

    print("\n[BYBIT PUBLIC WEB]")
    print("HTTP:", r.status_code)
    print("HTML size:", len(r.text))

    parser = LinkParser()
    parser.feed(r.text)

    links = list(dict.fromkeys(parser.links))

    print("Article links:", len(links))

    for link in links[:10]:
        print(link)

    match = re.search(
        r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>',
        r.text,
        re.S
    )

    if match:

        data = json.loads(match.group(1))

        print("NEXT_DATA: FOUND")
        print("Data preview:")
        print(json.dumps(
            data,
            ensure_ascii=False
        )[:6000])

    else:
        print("NEXT_DATA: NOT FOUND")

except Exception as e:

    print("BYBIT ERROR:", type(e).__name__)


# OKX

for language in ["en-US", "en-GB", "en"]:

    try:

        r = requests.get(
            "https://www.okx.com/api/v5/support/announcements",
            headers={
                **HEADERS,
                "Accept-Language": language
            },
            timeout=20
        )

        print("\n[OKX]", language)
        print("HTTP:", r.status_code)

        if r.status_code == 200:

            data = r.json()

            for page in data.get("data", []):

                details = page.get("details", [])

                print("Articles:", len(details))

                for article in details[:5]:

                    print("TITLE:", article.get("title"))
                    print("URL:", article.get("url"))
                    print("TIME:", article.get("pTime"))

    except Exception as e:

        print("OKX ERROR:", type(e).__name__)


print("\n" + "=" * 55)
print("Advanced source test complete")
