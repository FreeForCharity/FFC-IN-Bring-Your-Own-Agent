"""Read-only volunteer-set reset window guard. No provider calls or scheduling."""
import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

FIVE_HOURS = timedelta(hours=5)
RECHECK_AGE = timedelta(minutes=5)
HANDOFF_SECONDS = 600
MAX_PASS_SECONDS = 1800


def stamp(value):
    if not isinstance(value, str):
        raise ValueError("missing timestamp")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.utcoffset() is None:
        raise ValueError("offset required")
    return dt.astimezone(timezone.utc)


def gate(config, now):
    """Return permitted local planning budget only; not permission to claim or spend."""
    def stop(reason):
        return {"status": "stop", "reason": reason, "max_work_seconds": 0}

    if not isinstance(config, dict) or type(config.get("version")) is not int or config["version"] != 1:
        return stop("invalid-config")
    # Explicit, current evidence, not defaults. Credit balances or reset times
    # are never printed or sent anywhere.
    for key, expected in (
        ("opted_in", True), ("included_only_verified", True),
        ("included_limit_available", True), ("stop_requested", False),
        ("other_run_active", False)
    ):
        if config.get(key) is not expected:
            return stop("control-or-allowance-not-confirmed")
    try:
        observed = stamp(config.get("checked_at"))
        reset = stamp(config.get("weekly_reset_at"))
        volunteer_stop = stamp(config.get("volunteer_stop_at"))
        if now.utcoffset() is None:
            return stop("clock-not-utc-aware")
        if not timedelta(0) <= now - observed <= RECHECK_AGE:
            return stop("stale-or-future-evidence")
        if not reset - FIVE_HOURS <= now < reset:
            return stop("outside-current-weekly-window")
        # A late run never rolls automatically into the next cycle.
        deadline = min(reset, volunteer_stop)
        limit = int((deadline - now).total_seconds()) - HANDOFF_SECONDS
        if limit <= 0:
            return stop("handoff-buffer-or-deadline")
        requested = config.get("max_pass_seconds")
        if type(requested) is not int or not 1 <= requested <= MAX_PASS_SECONDS:
            return stop("invalid-pass-cap")
        return {"status": "preflight-only", "reason": "window-and-controls-confirmed",
                "max_work_seconds": min(limit, requested), "handoff_buffer_seconds": HANDOFF_SECONDS}
    except (ValueError, TypeError, OverflowError):
        return stop("missing-or-invalid-clock-evidence")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("config", type=Path)
    p.add_argument("--now", help="Test fixture clock only. Never override the live clock.")
    args = p.parse_args()
    try:
        now = stamp(args.now) if args.now else datetime.now(timezone.utc)
        config = json.loads(args.config.read_text(encoding="utf-8"))
        result = gate(config, now)
    except (OSError, ValueError, TypeError, OverflowError):
        result = {"status": "stop", "reason": "unreadable-config-or-clock", "max_work_seconds": 0}
    print(json.dumps(result))
    return 0 if result["status"] == "preflight-only" else 2


if __name__ == "__main__":
    raise SystemExit(main())
