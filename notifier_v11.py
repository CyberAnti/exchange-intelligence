
import html
import requests

from datetime import datetime, timezone, timedelta
from notifier import send_message

KST = timezone(timedelta(hours=9))

EXCHANGES = [
    "BINANCE",
    "BYBIT",
    "OKX",
    "BITHUMB",
    "UPBIT"
]

ICONS = {
    "BINANCE": "🟡",
    "BYBIT": "🟠",
    "OKX": "⚫",
    "BITHUMB": "🟠",
    "UPBIT": "🔵"
}


def translate(text):

    if not text:
        return ""

    # Primary translation
    try:
        response = requests.get(
            "https://translate.googleapis.com/translate_a/single",
            params={
                "client": "gtx",
                "sl": "en",
                "tl": "ko",
                "dt": "t",
                "q": text
            },
            timeout=8
        )

        response.raise_for_status()

        result = response.json()

        translated = "".join(
            part[0]
            for part in result[0]
            if part and part[0]
        )

        if translated and translated != text:
            print("TRANSLATION: PRIMARY SUCCESS")
            return translated

    except Exception as error:
        print(
            "TRANSLATION PRIMARY:",
            type(error).__name__
        )

    # Secondary translation
    try:
        response = requests.get(
            "https://api.mymemory.translated.net/get",
            params={
                "q": text,
                "langpair": "en|ko"
            },
            timeout=8
        )

        response.raise_for_status()

        data = response.json()

        if str(data.get("responseStatus")) == "200":

            translated = html.unescape(
                data["responseData"]["translatedText"]
            )

            if translated and translated != text:
                print("TRANSLATION: BACKUP SUCCESS")
                return translated

    except Exception as error:
        print(
            "TRANSLATION BACKUP:",
            type(error).__name__
        )

    print("TRANSLATION: ORIGINAL ONLY")

    return ""


def classify(article):

    text = (
        article["title"] + " " +
        article.get("category", "")
    ).lower()

    rules = [
        (
            ["delist", "상장폐지", "거래지원 종료"],
            "🔴", "거래지원 종료"
        ),
        (
            ["유의종목", "투자유의"],
            "🔴", "투자유의"
        ),
        (
            ["new listing", "will list",
             "new cryptocurrency listing",
             "마켓 추가", "신규 상장"],
            "🟢", "신규 상장"
        ),
        (
            ["airdrop", "에어드랍", "에어드롭"],
            "🟣", "에어드롭"
        ),
        (
            ["deposit", "withdrawal",
             "입출금", "입금", "출금"],
            "🟠", "입출금"
        ),
        (
            ["maintenance", "upgrade", "점검"],
            "🔵", "시스템"
        ),
        (
            ["campaign", "activities", "이벤트"],
            "🎁", "이벤트"
        )
    ]

    for keywords, icon, label in rules:

        if any(word in text for word in keywords):
            return icon, label

    return "⚪", "일반 공지"


def article_block(article):

    exchange = article["exchange"]
    original = article["title"]

    icon, label = classify(article)

    if exchange in ["BITHUMB", "UPBIT"]:
        korean = original
    else:
        korean = translate(original)

    published = datetime.fromisoformat(
        article["published"]
    ).astimezone(KST)

    title = korean or original

    lines = [
        f"{icon} <b>{html.escape(label)}</b>",
        html.escape(title)
    ]

    if korean and korean != original:

        lines.append(
            "<i>" + html.escape(original) + "</i>"
        )

    if not korean:

        lines.append(
            "<i>한글 번역 미제공</i>"
        )

    if article.get("updated"):

        lines.append("🔄 기존 공지 변경")

    url = html.escape(
        article["url"], quote=True
    )

    lines.append(
        published.strftime("%m/%d %H:%M:%S")
        + f' · <a href="{url}">원문 보기</a>'
    )

    return "\n".join(lines)


def build_reports(
    articles,
    active=None,
    test=False
):

    if not articles:
        return []

    active = active or []

    now = datetime.now(KST)

    header = (
        "<b>◆ EXCHANGE INTELLIGENCE V1.1</b>\n"
        + now.strftime("%Y.%m.%d %H:%M KST")
        + "\n━━━━━━━━━━━━━━━━━━━━\n"
        + (
            f"📋 테스트 공지 {len(articles)}건"
            if test else
            f"📋 신규·변경 공지 {len(articles)}건"
        )
        + f"  |  거래소 {len(active)}/5\n"
    )

    inactive = [
        name for name in EXCHANGES
        if name not in active
    ]

    footer = (
        "\n━━━━━━━━━━━━━━━━━━━━\n"
        + "🟢 정상: "
        + (", ".join(active) or "없음")
    )

    if inactive:

        footer += (
            "\n⚪ 미연결·오류: "
            + ", ".join(inactive)
        )

    footer += "\n5 MIN MONITORING | KST"

    if test:
        footer += "\n⚙️ TEST MODE"

    reports = []
    current = header

    for exchange in EXCHANGES:

        group = [
            article for article in articles
            if article["exchange"] == exchange
        ]

        if not group:
            continue

        group.sort(
            key=lambda x: x["published"],
            reverse=True
        )

        section = (
            f"\n<b>{ICONS[exchange]} "
            f"{exchange} · {len(group)}건</b>\n"
        )

        first = True

        for article in group:

            block = article_block(article)

            addition = (
                section if first else "\n"
            ) + "\n" + block + "\n"

            if len(current + addition + footer) > 3800:

                if current != header:
                    reports.append(current + footer)

                current = header

                addition = (
                    section + "\n" + block + "\n"
                )

            if len(current + addition + footer) > 3800:
                raise ValueError(
                    "Announcement exceeds message limit"
                )

            current += addition
            first = False

    if current != header:

        reports.append(current + footer)

    print("REPORT MESSAGES:", len(reports))

    return reports
