import unittest

from audit_dashboard import render_dashboard
from audit_summary import summarize_events


class AuditDashboardTests(unittest.TestCase):

    def setUp(self):
        self.report = summarize_events([
            {"event": "profile_access", "outcome": "allowed"},
            {"event": "record_read", "outcome": "denied"},
            {"event": "visibility_change", "outcome": "rejected"}
        ])

    def test_branding(self):
        html = render_dashboard(self.report)
        self.assertIn("Mad Hatter Edition", html)
        self.assertIn("SPOT API Audit Dashboard", html)

    def test_embedded_emblem(self):
        html = render_dashboard(self.report)
        self.assertIn("data:image/png;base64,", html)

    def test_embedded_stylesheet(self):
        html = render_dashboard(self.report)
        self.assertIn("<style>", html)
        self.assertIn("#a3ff12", html)

    def test_event_labels(self):
        html = render_dashboard(self.report)
        self.assertIn("Profile Access", html)
        self.assertIn("Record Read", html)
        self.assertIn("Visibility Change", html)

    def test_empty_report(self):
        html = render_dashboard(summarize_events([]))
        self.assertIn("<h2>0</h2>", html)

    def test_authenticity_warning(self):
        html = render_dashboard(self.report)
        self.assertIn(
            "does not establish authenticity", html
        )
