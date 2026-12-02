
import requests
from concurrent.futures import ThreadPoolExecutor

SOURCES = {
    "BYBIT API": (
        "https://api.bybit.com/v5/announcements/index",
        {"locale": "en-US", "limit": 20}
    ),
    "BYBIT PUBLIC WEB": (
        "https://announcements.bybit.com/en/",
        {}
    ),
    "UPBIT API": (
        "https://api-manager.upbit.com/api/v1/announcements",
        {
            "os": "web",
            "page": 1,
            "per_page": 20,
            "category": "all"
        }
    ),
    "UPBIT PUBLIC WEB": (
        "https://upbit.com/service_center/notice",
        {}
    ),
    "BINANCE CHECK": (
        "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query",
        {"type": 1, "pageNo": 1, "pageSize": 20}
    ),
    "OKX CHECK": (
        "https://www.okx.com/api/v5/support/announcements",
        {}
    )
}

HEADERS = {
    "User-Agent": "ExchangeIntelligence/1.0",
    "Accept": "*/*"
}


def check(item):

    name, (url, params) = item

    try:

        r = requests.get(
            url,
            params=params,
            headers=HEADERS,
            timeout=20
        )

        print(f"\n{name}: HTTP {r.status_code}")
        print(f"Content-Type: {r.headers.get('Content-Type')}")

        try:

            data = r.json()

            if name == "BINANCE CHECK":
                catalogs = data.get("data", {}).get("catalogs", [])

                for catalog in catalogs:
                    print(
                        catalog.get("catalogName"),
                        "Articles:",
                        len(catalog.get("articles", []))
                    )

            else:
                print(str(data)[:2000])

        except ValueError:

            print(r.text[:1500])

    except Exception as error:

        print(f"{name}: {type(error).__name__}")


print("=" * 55)
print("EXCHANGE Intelligence V1.0")
print("Secondary Connection Test")
print("=" * 55)

with ThreadPoolExecutor(max_workers=3) as executor:
    list(executor.map(check, SOURCES.items()))

print("\nSecondary test complete")
