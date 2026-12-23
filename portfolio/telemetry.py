"""One simulated day of cluster telemetry for the incident timeline.

    python -m portfolio.telemetry /path/to/azure-data-explorer-sla-reporting

Incidents and change events come from the repository's own generator, and the
expected root causes come from its correlation code. The page redoes the join in
JavaScript as the window is dragged; tests/test_telemetry.py checks they agree.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def build(repo: Path, seed: int = 5) -> dict:
    sys.path.insert(0, str(repo / "src"))
    from analysis.correlation import correlate_incidents
    from telemetry.synth import SLA_TARGETS_MINUTES, generate_events, generate_incidents

    end = datetime(2022, 6, 15, tzinfo=timezone.utc)
    incidents = generate_incidents(n=26, days=1, end=end, seed=seed)
    events = generate_events(n=92, days=1, end=end, seed=seed + 1)
    start = end.timestamp() - 86400
    minute = lambda t: round((t.timestamp() - start) / 60, 1)
    clusters = sorted(set(incidents.cluster))
    out = {"clusters": [], "sla": SLA_TARGETS_MINUTES, "expected": {}}
    for c in clusters:
        out["clusters"].append({
            "name": c,
            "incidents": [{"id": r.incident_id, "at": minute(r.opened_at), "sev": r.severity, "title": r.title, "service": r.service,
                           "tta": r.tta_minutes, "ttm": None if r.ttm_minutes is None or r.ttm_minutes != r.ttm_minutes else r.ttm_minutes}
                          for r in incidents[incidents.cluster == c].itertuples()],
            "events": [{"id": r.event_id, "at": minute(r.event_time), "type": r.event_type, "what": r.description, "service": r.service}
                       for r in events[events.cluster == c].sort_values("event_time").itertuples()],
        })
    for look in (15, 30, 60, 120, 180):
        joined = correlate_incidents(incidents, events, lookback_minutes=look)
        out["expected"][str(look)] = {r.incident_id: (r.candidate_event_id if r.has_candidate else None) for r in joined.itertuples()}
    return out


if __name__ == "__main__":
    data = build(Path(sys.argv[1]).resolve(), int(sys.argv[2]) if len(sys.argv) > 2 else 5)
    (HERE / "data" / "telemetry.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
    for c in data["clusters"]:
        print(c["name"], len(c["incidents"]), "incidents", len(c["events"]), "events",
              [(i["id"], i["sev"], data["expected"]["15"][i["id"]] is not None, data["expected"]["60"][i["id"]] is not None) for i in c["incidents"]])
