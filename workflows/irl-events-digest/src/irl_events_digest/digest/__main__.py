"""Run the digest: ``uv run python -m irl_events_digest.digest`` (from the workspace root)."""

from dotenv import find_dotenv, load_dotenv

from ..context import Context
from .graph import graph
from .sources import SOURCES

load_dotenv(find_dotenv(usecwd=True))

context = Context()
state = graph.invoke({}, context=context)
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
        print(f"  {source.title}: {status['reason']} ({status['url']})")
print(
    f"Events: {len(state.get('events', []))} ({state.get('inserted', 0)} new, "
    f"{state.get('updated', 0)} updated)"
)
print(f"Review queue: {len(state.get('review_queue', []))}")
print(
    f"Cost: ${sum(m.cost_usd for m in metrics):.4f}, {sum(m.llm_calls for m in metrics)} LLM calls"
)
