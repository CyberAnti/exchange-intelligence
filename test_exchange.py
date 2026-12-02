
import requests
from concurrent.futures import ThreadPoolExecutor

SOURCES = {
    "BINANCE": (
        "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query",
        {"type": 1, "pageNo": 1, "pageSize": 20}
    ),
    "BYBIT": (
        "https://api.bybit.com/v5/announcements/index",
        {"locale": "en-US", "limit": 20}
    ),
    "OKX": (
        "https://www.okx.com/api/v5/support/announcements",
        {}
    ),
    "BITHUMB": (
        "https://api.bithumb.com/v1/notices",
        {}
    ),
    "UPBIT": (
        "https://api-manager.upbit.com/api/v1/announcements",
        {"os": "web", "page": 1, "per_page": 20, "category": "all"}
    )
}

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
    "Accept-Language": "en-US,en;q=0.9"
}


def check_exchange(item):

    name, (url, params) = item

    try:

        response = requests.get(
            url,
            params=params,
            headers=HEADERS,
            timeout=20
        )

        status = response.status_code

        if status != 200:
            return f"{name}: FAILED | HTTP {status}"

        try:
            data = response.json()
        except ValueError:
            return f"{name}: FAILED | Not JSON"

        return (
            f"{name}: HTTP 200 | JSON received\n"
            f"Response: {str(data)[:1500]}"
        )

    except Exception as error:

        return f"{name}: FAILED | {type(error).__name__}"


print("=" * 55)
print("EXCHANGE Intelligence V1.0")
print("Exchange Connection Test")
print("=" * 55)

with ThreadPoolExecutor(max_workers=5) as executor:

    results = list(executor.map(
        check_exchange,
        SOURCES.items()
    ))

for result in results:

    print(result)
    print("-" * 55)

print("Connection test complete")
