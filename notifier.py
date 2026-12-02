
import os
import time
import requests
import html

from datetime import datetime, timezone, timedelta
from deep_translator import GoogleTranslator

KST = timezone(timedelta(hours=9))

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

    try:
        return GoogleTranslator(
            source="en",
            target="ko"
        ).translate(text) or "번역 실패"

    except Exception:
        return "번역 일시 불가"


def classify(article):

    text = (
        article["title"] + " " +
        article["category"]
    ).lower()

    if any(x in text for x in [
        "delist", "상장폐지", "거래지원 종료"
    ]):
        return "🔴 거래지원 종료"

    if any(x in text for x in [
        "유의종목", "투자유의"
    ]):
        return "🔴 투자유의"

    if any(x in text for x in [
        "airdrop", "에어드랍", "에어드롭"
    ]):
        return "🟣 에어드롭"

    if any(x in text for x in [
        "deposit", "withdrawal", "입출금",
        "입금", "출금"
    ]):
        return "🟠 입출금 안내"

    if any(x in text for x in [
        "new listing", "will list",
        "new cryptocurrency listing",
        "마켓 추가", "신규 상장"
    ]):
        return "🟢 신규 상장 관련"

    if any(x in text for x in [
        "maintenance", "upgrade", "점검"
    ]):
        return "🔵 시스템 및 네트워크"

    if any(x in text for x in [
        "campaign", "activities", "이벤트"
    ]):
        return "🟡 이벤트 및 프로모션"

    return "⚪ 일반 공지"


def build_message(article, test=False):

    exchange = article["exchange"]
    original = article["title"]

    if exchange in ["BITHUMB", "UPBIT"]:
        korean = original
    else:
        korean = translate(original)

    published = datetime.fromisoformat(
        article["published"]
    ).astimezone(KST)

    detected = datetime.now(KST)

    delay = int(
        (detected - published).total_seconds()
    )

    if delay < 0:
        delay_text = "게시 시각 확인 필요"
    else:
        hours, remainder = divmod(delay, 3600)
        minutes, seconds = divmod(remainder, 60)
        delay_text = f"{hours}시간 {minutes}분 {seconds}초"

    icon = ICONS.get(exchange, "⚪")

    lines = [
        "<b>◆ EXCHANGE INTELLIGENCE V1.0</b>",
        "━━━━━━━━━━━━━━━━━━━━",
        f"<b>{icon} {exchange}</b>",
        html.escape(classify(article)),
        "",
        f"<b>{html.escape(korean)}</b>",
        ""
    ]

    if exchange not in ["BITHUMB", "UPBIT"]:
        lines.extend([
            "<b>영문 원문</b>",
            html.escape(original),
            ""
        ])

    lines.extend([
        "━━━━━━━━━━━━━━━━━━━━",
        "📂 분류 : " + html.escape(article["category"]),
        "🕒 게시 : " + published.strftime("%m/%d %H:%M:%S"),
        "🔍 감지 : " + detected.strftime("%m/%d %H:%M:%S"),
        "⏱ 경과 : " + delay_text,
        "━━━━━━━━━━━━━━━━━━━━",
        '<a href="' + html.escape(
            article["url"], quote=True
        ) + '">🔗 공식 공지 원문 보기</a>',
        "",
        "시간 기준 : KST"
    ])

    if test:
        lines.append("⚙️ TEST MODE · 기존 공지 테스트")

    return "\n".join(lines)


def send_message(message, target):

    token = os.environ["TELEGRAM_BOT_TOKEN"]

    chat_id = os.environ[target]

    try:

        response = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": message,
                "parse_mode": "HTML",
                "disable_web_page_preview": True
            },
            timeout=20
        )

        success = (
            response.status_code == 200
            and response.json().get("ok") is True
        )

        print(
            f"{target}: "
            f"{'SUCCESS' if success else 'FAILED'}"
        )

        return success

    except Exception:

        print(f"{target}: FAILED")

        return False


def send_all(message):

    results = {}

    for target in [
        "TELEGRAM_CHAT_ID",
        "TELEGRAM_GROUP_CHAT_ID"
    ]:

        results[target] = send_message(
            message, target
        )

        time.sleep(0.5)

    return results
