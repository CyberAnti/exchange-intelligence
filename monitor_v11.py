
import time
import hashlib

from datetime import datetime

from monitor import (
    load_state,
    save_state,
    article_key,
    fingerprint,
    TARGETS,
    TEST_MODE,
    KST
)

from sources import collect_all
from notifier_v11 import build_reports, send_message


def main():

    started = time.monotonic()

    print("=" * 55)
    print("EXCHANGE INTELLIGENCE V1.1")
    print(datetime.now(KST).isoformat())
    print("=" * 55)

    state = load_state()

    results = collect_all()

    active = [
        name
        for name, articles, error in results
        if not error and articles
    ]

    failures = sum(
        1 for name, articles, error in results
        if error or not articles
    )

    # TEST MODE

    if TEST_MODE:

        print("TEST MODE ENABLED")

        samples = []

        for name, articles, error in results:

            if error or not articles:
                continue

            latest = max(
                articles,
                key=lambda x: x["published"]
            )

            samples.append(latest)

        reports = build_reports(
            samples,
            active=active,
            test=True
        )

        for report in reports:

            for target in TARGETS:

                if not send_message(report, target):
                    failures += 1

                time.sleep(0.5)

        print("Test mode complete")
        print("Reports:", len(reports))
        print("Failures:", failures)

        if failures:
            raise SystemExit(1)

        return

    # LIVE MONITORING

    state.setdefault("report_queue", {})

    new_count = 0
    update_count = 0
    sent_count = 0

    for name, articles, error in results:

        if error or not articles:

            state["health"][name] = {
                "status": "FAILED",
                "error": error or "Empty response",
                "checked": datetime.now(KST).isoformat()
            }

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

    # BUILD REPORT QUEUE

    grouped = {}

    for event_id, event in state["pending"].items():

        remaining = tuple(
            target for target in TARGETS
            if target not in event["delivered"]
        )

        if not remaining:
            continue

        article = dict(event["article"])

        article["updated"] = event["updated"]

        grouped.setdefault(remaining, []).append(
            (event_id, article)
        )

    for targets, entries in grouped.items():

        event_ids = [
            event_id for event_id, article in entries
        ]

        articles = [
            article for event_id, article in entries
        ]

        reports = build_reports(
            articles,
            active=active
        )

        batch_id = hashlib.sha256(
            "|".join(
                sorted(event_ids) + list(targets)
            ).encode("utf-8")
        ).hexdigest()

        state["report_queue"][batch_id] = {
            "events": event_ids,
            "reports": reports,
            "targets": list(targets),
            "progress": {
                target: 0 for target in targets
            }
        }

        for event_id in event_ids:
            del state["pending"][event_id]

        save_state(state)

    # SEND REPORTS

    for batch_id, batch in list(
        state["report_queue"].items()
    ):

        reports = batch["reports"]

        for target in batch["targets"]:

            position = batch["progress"][target]

            while position < len(reports):

                success = send_message(
                    reports[position],
                    target
                )

                if not success:

                    failures += 1
                    break

                position += 1

                batch["progress"][target] = position

                sent_count += 1

                save_state(state)

                time.sleep(0.5)

        completed = all(
            batch["progress"][target] >= len(reports)
            for target in batch["targets"]
        )

        if completed:

            del state["report_queue"][batch_id]

            save_state(state)

    save_state(state)

    print("=" * 55)
    print("V1.1 MONITOR SUMMARY")
    print("Active exchanges:", len(active))
    print("New announcements:", new_count)
    print("Updated announcements:", update_count)
    print("Successful deliveries:", sent_count)
    print("Pending events:", len(state["pending"]))
    print("Pending reports:", len(state["report_queue"]))
    print("Tracked notices:", len(state["seen"]))
    print("Failures:", failures)
    print(
        "Runtime:",
        round(time.monotonic() - started, 2),
        "seconds"
    )
    print("=" * 55)

    if failures:
        raise SystemExit(1)


if __name__ == "__main__":

    main()
