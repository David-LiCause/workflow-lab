"""Run the digest: ``uv run python -m irl_events_digest.digest`` (from the workspace root).

Add ``--no-send`` to save the digest without emailing it, and ``--scheduled`` for runs that nobody
watches (see ``scheduled.py``).
"""

from __future__ import annotations

import argparse
import os
from typing import Any

from dotenv import find_dotenv, load_dotenv

from ..context import Context
from .graph import graph
from .scheduled import describe, quiet_libraries, settings_problem
from .sources import SOURCES


def main(argv: list[str] | None = None) -> int:
    """Run the digest and print what it did. Returns the exit code."""
    parser = argparse.ArgumentParser(prog="python -m irl_events_digest.digest")
    parser.add_argument(
        "--no-send", action="store_true", help="save the digest without emailing it"
    )
    parser.add_argument(
        "--scheduled",
        action="store_true",
        help="for runs nobody watches: stop if a setting is missing, fail if the email isn't "
        "sent, and print nothing private",
    )
    args = parser.parse_args(argv)
    load_dotenv(find_dotenv(usecwd=True))
    send_email = not args.no_send

    if not args.scheduled:
        context = Context(send_email=send_email)
        _report(context, graph.invoke({}, context=context), public=False)
        return 0

    if problem := settings_problem(os.environ, send_email):
        print(f"Nothing was run. {problem}")
        return 1
    try:
        with quiet_libraries():
            context = Context(send_email=send_email)
            state = graph.invoke({}, context=context)
    except Exception as exc:  # noqa: BLE001 - a traceback would be public
        print(f"Failed: {describe(exc)}")
        return 1
    _report(context, state, public=True)
    return 1 if send_email and state["email_status"] != "sent" else 0


def _report(context: Context, state: dict[str, Any], *, public: bool) -> None:
    """Print a run's summary. A ``public`` one leaves out where files are kept and the detail of
    why a calendar wasn't read; both are in the email and the saved digest."""
    metrics = state.get("metrics", [])
    print(f"Events from {context.run_date.isoformat()} through the next 7 days:")
    for source in SOURCES:
        status = state["sources"][source.name]
        if status["read"]:
            print(f"  {source.title}: {len(state['source_events'][source.name])}")
    unread = [s for s in SOURCES if not state["sources"][s.name]["read"]]
    if unread:
        print("Unread:")
        for source in unread:
            status = state["sources"][source.name]
            # The reason starts with the step that failed: "scraping failed: <detail>".
            reason = status["reason"].partition(":")[0] if public else status["reason"]
            print(f"  {source.title}: {reason} ({status['url']})")
    print(
        f"Events: {len(state.get('events', []))} ({state.get('inserted', 0)} new, "
        f"{state.get('updated', 0)} updated)"
    )
    if not public:
        name = f"digests/digest_{context.run_date.isoformat()}.html"
        print(f"Digest: {name} under {context.storage_root}")
    print(f"Email: {state['email_status']}")
    print(f"Review queue: {len(state.get('review_queue', []))}")
    cost = sum(m.cost_usd for m in metrics)
    print(f"Cost: ${cost:.4f}, {sum(m.llm_calls for m in metrics)} LLM calls")


if __name__ == "__main__":
    raise SystemExit(main())
