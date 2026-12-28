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

    def test_chart_present(self):
        html = render_dashboard(self.report)
        self.assertIn("Audit outcome distribution", html)

    def test_chart_percentages(self):
        html = render_dashboard(self.report)
        self.assertEqual(html.count("(33.3%)"), 3)

    def test_chart_total(self):
        html = render_dashboard(self.report)
        self.assertIn("<strong>3</strong>", html)

    def test_chart_empty_state(self):
        html = render_dashboard(summarize_events([]))
        self.assertIn("<strong>0</strong>", html)
        self.assertIn('value="0" max="1"', html)

    def test_chart_single_outcome(self):
        report = summarize_events([
            {"event": "record_read", "outcome": "denied"}
        ])
        html = render_dashboard(report)
        self.assertIn("Denied: 1 (100.0%)", html)
