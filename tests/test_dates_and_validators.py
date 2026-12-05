import unittest
from datetime import date, datetime

from src.utils.dates import (
    calculate_duration,
    format_date_display,
    normalize_date_value,
    parse_date,
    validate_date_format,
)
from src.utils.validators import (
    validate_member_count,
    validate_optional_date,
    validate_tags,
    validate_technologies,
    validate_url,
)


class ParseDateTest(unittest.TestCase):
    def test_supported_formats(self) -> None:
        self.assertEqual(parse_date("15-03-2024"), datetime(2024, 3, 15))
        self.assertEqual(parse_date("03-2024"), datetime(2024, 3, 1))
        self.assertEqual(parse_date(2024), datetime(2024, 1, 1))

    def test_yaml_date_objects(self) -> None:
        self.assertEqual(parse_date(date(2024, 3, 15)), datetime(2024, 3, 15))
        self.assertEqual(parse_date(datetime(2024, 3, 15, 8)), datetime(2024, 3, 15, 8))

    def test_invalid_values(self) -> None:
        for value in ("", None, "2024-03-15", "31-02-2024", "13-2024", "abc", True):
            with self.subTest(value=value):
                self.assertIsNone(parse_date(value))

    def test_validate_date_format_allows_empty(self) -> None:
        self.assertTrue(validate_date_format(""))
        self.assertTrue(validate_date_format("03-2024"))
        self.assertFalse(validate_date_format("2024-03"))

    def test_normalize_date_value(self) -> None:
        self.assertEqual(normalize_date_value(date(2024, 3, 5)), "05-03-2024")
        self.assertEqual(normalize_date_value(None), "")
        self.assertEqual(normalize_date_value("03-2024"), "03-2024")

    def test_format_date_display(self) -> None:
        self.assertEqual(format_date_display("15-03-2024"), "03-2024")
        self.assertEqual(format_date_display("unknown"), "unknown")


class DurationTest(unittest.TestCase):
    def test_years_and_months(self) -> None:
        self.assertEqual(calculate_duration("01-2020", "03-2023"), "3 ans et 2 mois")
        self.assertEqual(calculate_duration("01-2020", "01-2021"), "1 an")
        self.assertEqual(calculate_duration("01-2020", "02-2020"), "1 mois")
        self.assertEqual(calculate_duration("01-2020", "01-2020"), "Moins d'un mois")

    def test_invalid_or_reversed(self) -> None:
        self.assertEqual(calculate_duration("", "01-2020"), "")
        self.assertEqual(calculate_duration("01-2021", "01-2020"), "")
        self.assertEqual(calculate_duration("bad", None), "")

    def test_ongoing_uses_today(self) -> None:
        today = datetime.now().strftime("%d-%m-%Y")
        self.assertEqual(calculate_duration("01-2020", None), calculate_duration("01-2020", today))


class ValidatorsTest(unittest.TestCase):
    def test_validate_url(self) -> None:
        self.assertTrue(validate_url(""))
        self.assertTrue(validate_url("https://example.com"))
        self.assertFalse(validate_url("example.com"))

    def test_validate_optional_date(self) -> None:
        self.assertIsNone(validate_optional_date("", "Start date"))
        self.assertIsNone(validate_optional_date(None, "Start date"))
        self.assertIsNotNone(validate_optional_date("2024-01-01", "Start date"))

    def test_member_count(self) -> None:
        self.assertIsNone(validate_member_count(None))
        self.assertIsNone(validate_member_count(3))
        for value in (0, -1, True, "3"):
            with self.subTest(value=value):
                self.assertIsNotNone(validate_member_count(value))

    def test_tags_and_technologies_are_split_and_deduplicated(self) -> None:
        self.assertEqual(validate_tags(["Web, API", "web", " "]), ["web", "api"])
        self.assertEqual(validate_technologies(["Python, Qt", "Python"]), ["Python", "Qt"])


if __name__ == "__main__":
    unittest.main()
