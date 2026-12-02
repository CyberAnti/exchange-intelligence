
import os
import json
import time
import hashlib

from datetime import datetime, timezone, timedelta
from pathlib import Path

from sources import collect_all
from notifier import build_message, send_message

KST = timezone(timedelta(hours=9))

STATE_FILE = Path("state.json")

TARGETS = [
    "TELEGRAM_CHAT_ID",
    "TELEGRAM_GROUP_CHAT_ID"
]

TEST_MODE = (
    os.environ.get("TEST_MODE", "false").lower()
    == "true"
)


def load_state():

    if STATE_FILE.exists():

        with STATE_FILE.open(
            "r", encoding="utf-8"
        ) as file:

            return json.load(file)

    return {
        "version": "1.0",
        "initialized": [],
        "seen": {},
        "pending": {},
        "health": {}
    }


def save_state(state):

    temporary = STATE_FILE.with_suffix(".tmp")

    with temporary.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            state,
            file,
            ensure_ascii=False,
            indent=2
        )

    temporary.replace(STATE_FILE)


def article_key(article):

    return (
        article["exchange"] + ":" +
        str(article["id"])
    )


def fingerprint(article):

    content = (
        article["title"] + "|" +
        article.get("modified", "")
    )

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


def main():

    started = time.monotonic()

    print("=" * 55)
    print("EXCHANGE INTELLIGENCE V1.0")
    print(datetime.now(KST).isoformat())
    print("=" * 55)

    state = load_state()

    results = collect_all()

    if TEST_MODE:

        print("TEST MODE ENABLED")

        failed = False

        for name, articles, error in results:

            if error or not articles:
                failed = True
                continue

            latest = max(
                articles,
                key=lambda x: x["published"]
            )

            message = build_message(
                latest, test=True
            )

            for target in TARGETS:

                if not send_message(
                    message, target
                ):
                    failed = True

                time.sleep(0.5)

        print("Test mode complete")

        if failed:
            raise SystemExit(1)

        return

    new_count = 0
    update_count = 0
    failure_count = 0

    for name, articles, error in results:

        if error:

            state["health"][name] = {
                "status": "FAILED",
                "error": error,
                "checked": datetime.now(KST).isoformat()
            }

            failure_count += 1

            print(f"{name}: COLLECTION FAILED")

            continue

        state["health"][name] = {
            "status": "SUCCESS",
            "articles": len(articles),
            "checked": datetime.now(KST).isoformat()
        }

        if name not in state["initialized"]:

            for article in articles:

                state["seen"][
                    article_key(article)
                ] = fingerprint(article)

            state["initialized"].append(name)

            print(
                f"{name}: INITIALIZED | "
                f"{len(articles)} existing notices"
            )

            continue

        for article in articles:

            key = article_key(article)
            revision = fingerprint(article)

            previous = state["seen"].get(key)

            if previous == revision:
                continue

            updated = previous is not None

            event_id = key + ":" + revision

            state["pending"][event_id] = {
                "article": article,
                "updated": updated,
                "delivered": []
            }

            state["seen"][key] = revision

            if updated:
                update_count += 1
            else:
                new_count += 1

    save_state(state)

    queue = sorted(
        list(state["pending"].items()),
        key=lambda item: item[1]["article"]["published"]
    )

    sent_count = 0

    for event_id, event in queue:

        article = event["article"]

        message = build_message(article)

        if event["updated"]:

            message = (
                "🔄 <b>기존 공지 변경 감지</b>\n\n"
                + message
            )

        for target in TARGETS:

            if target in event["delivered"]:
                continue

            success = send_message(
                message, target
            )

            if success:

                event["delivered"].append(target)

                sent_count += 1

                save_state(state)

            else:

                failure_count += 1

            time.sleep(0.5)

        if all(
            target in event["delivered"]
            for target in TARGETS
        ):

            del state["pending"][event_id]

            save_state(state)

    save_state(state)

    print("=" * 55)
    print("MONITOR SUMMARY")
    print("New announcements:", new_count)
    print("Updated announcements:", update_count)
    print("Successful deliveries:", sent_count)
    print("Pending:", len(state["pending"]))
    print("Failures:", failure_count)
    print("Tracked notices:", len(state["seen"]))
    print(
        "Runtime:",
        round(time.monotonic() - started, 2),
        "seconds"
    )
    print("=" * 55)

    if failure_count:
        raise SystemExit(1)


if __name__ == "__main__":

    main()
