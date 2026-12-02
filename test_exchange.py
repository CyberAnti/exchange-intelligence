
import requests

print("=" * 55)
print("EXCHANGE Intelligence V1.0")
print("OKX Global API Test")
print("=" * 55)

try:

    response = requests.get(
        "https://openapi.okx.com/api/v5/support/announcements",
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json",
            "Accept-Language": "en-US"
        },
        timeout=20
    )

    print("HTTP:", response.status_code)

    if response.status_code == 200:

        data = response.json()

        print("API Code:", data.get("code"))

        for page in data.get("data", []):

            articles = page.get("details", [])

            print("Total articles:", len(articles))

            for article in articles:

                print("-" * 55)
                print("TITLE:", article.get("title"))
                print("CATEGORY:", article.get("annType"))
                print("URL:", article.get("url"))
                print("TIME:", article.get("pTime"))

    else:

        print(response.text[:1500])

except Exception as e:

    print("ERROR:", type(e).__name__)

print("=" * 55)
print("OKX Global API Test complete")
