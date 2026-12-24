import unittest
from safe_errors import format_error


class SafeErrorTests(unittest.TestCase):

    def test_permission_error(self):
        result = format_error(PermissionError("Private details"))
        self.assertEqual(result["message"], "Access denied")

    def test_validation_error(self):
        result = format_error(ValueError("Private details"))
        self.assertEqual(result["message"], "Invalid request")

    def test_internal_error(self):
        result = format_error(RuntimeError("Private details"))
        self.assertEqual(
            result["message"], "Internal server error"
        )

    def test_sensitive_details_removed(self):
        marker = "SYNTHETIC_SECRET_123"
        result = format_error(RuntimeError(marker))
        self.assertNotIn(marker, str(result))

    def test_unique_references(self):
        first = format_error(RuntimeError())
        second = format_error(RuntimeError())
        self.assertNotEqual(
            first["reference"], second["reference"]
        )

    def test_response_fields(self):
        result = format_error(RuntimeError())
        self.assertEqual(
            set(result), {"message", "reference"}
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
