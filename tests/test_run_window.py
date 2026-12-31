import unittest
from datetime import datetime, timezone, timedelta
from tools.run_window import gate

NOW = datetime(2026, 12, 31, 4, tzinfo=timezone.utc)


def inputs():
    return dict(version=1, opted_in=True, included_only_verified=True,
                included_limit_available=True, stop_requested=False,
                other_run_active=False, checked_at=NOW.isoformat(),
                weekly_reset_at="2026-12-31T09:00:00Z",
                volunteer_stop_at="2026-12-31T09:00:00Z", max_pass_seconds=1800)


class RunWindowTests(unittest.TestCase):
    def test_first_second_of_five_hour_window(self):
        self.assertEqual(gate(inputs(), NOW)["max_work_seconds"], 1800)

    def test_before_window(self):
        c = inputs()
        c["weekly_reset_at"] = "2026-12-31T09:00:01Z"
        self.assertEqual(gate(c, NOW)["reason"], "outside-current-weekly-window")

    def test_exact_reset_does_not_roll_over(self):
        c = inputs()
        c["weekly_reset_at"] = NOW.isoformat()
        self.assertEqual(gate(c, NOW)["status"], "stop")

    def test_handoff_buffer(self):
        c = inputs()
        c["weekly_reset_at"] = "2026-12-31T04:20:00Z"
        self.assertEqual(gate(c, NOW)["max_work_seconds"], 600)
        c["weekly_reset_at"] = "2026-12-31T04:10:00Z"
        self.assertEqual(gate(c, NOW)["status"], "stop")

    def test_volunteer_earlier_deadline_wins(self):
        c = inputs()
        c["volunteer_stop_at"] = "2026-12-31T04:15:00Z"
        self.assertEqual(gate(c, NOW)["max_work_seconds"], 300)

    def test_controls_fail_closed(self):
        for field in ("opted_in", "included_only_verified", "included_limit_available",
                      "stop_requested", "other_run_active"):
            for value in (None, not inputs()[field], 1, "true"):
                c = inputs()
                c[field] = value
                self.assertEqual(gate(c, NOW)["status"], "stop", (field, value))

    def test_stale_and_future_observation(self):
        for offset in (-301, 1):
            c = inputs()
            c["checked_at"] = (NOW + timedelta(seconds=offset)).isoformat()
            self.assertEqual(gate(c, NOW)["reason"], "stale-or-future-evidence")

    def test_offset_conversion(self):
        c = inputs()
        c["weekly_reset_at"] = "2026-12-31T04:00:00-05:00"
        self.assertEqual(gate(c, NOW)["max_work_seconds"], 1800)

    def test_unknown_reset_naive_and_bad_pass_cap(self):
        for key, value in (("weekly_reset_at", None), ("weekly_reset_at", "2026-12-31T09:00"),
                           ("max_pass_seconds", 1801), ("max_pass_seconds", True), ("version", True)):
            c = inputs()
            c[key] = value
            self.assertEqual(gate(c, NOW)["status"], "stop")

    def test_budget_does_not_echo_private_times_or_input(self):
        c = inputs()
        c["unrelated_detail"] = "not for output"
        result = gate(c, NOW)
        self.assertNotIn("not for output", str(result))
        self.assertNotIn("2026", str(result))


if __name__ == "__main__":
    unittest.main()
