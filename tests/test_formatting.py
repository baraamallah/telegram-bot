import unittest

from football_bot.formatting import current_score, format_fixture


class FormattingTests(unittest.TestCase):
    def test_current_score_reads_current_description(self):
        fixture = {
            "scores": [
                {
                    "description": "1ST_HALF",
                    "score": {"goals": 1, "participant": "home"},
                },
                {
                    "description": "CURRENT",
                    "score": {"goals": 2, "participant": "home"},
                },
                {
                    "description": "CURRENT",
                    "score": {"goals": 1, "participant": "away"},
                },
            ]
        }

        self.assertEqual(current_score(fixture), (2, 1))

    def test_format_fixture_includes_core_match_details(self):
        fixture = {
            "participants": [
                {"id": 8, "name": "Liverpool", "meta": {"location": "home"}},
                {"id": 51, "name": "Crystal Palace", "meta": {"location": "away"}},
            ],
            "scores": [
                {
                    "description": "CURRENT",
                    "score": {"goals": 2, "participant": "home"},
                },
                {
                    "description": "CURRENT",
                    "score": {"goals": 1, "participant": "away"},
                },
            ],
            "league": {"name": "Premier League"},
            "periods": [{"minutes": 89, "ticking": True, "sort_order": 2}],
            "venue": {"name": "Anfield", "city_name": "Liverpool"},
            "events": [
                {
                    "id": 1,
                    "participant_id": 8,
                    "type_id": 14,
                    "player_name": "Alexander Isak",
                    "related_player_name": "Alexis Mac Allister",
                    "result": "1-0",
                    "minute": 35,
                }
            ],
        }

        message = format_fixture(fixture)

        self.assertIn("Liverpool 2-1 Crystal Palace", message)
        self.assertIn("Premier League", message)
        self.assertIn("GOAL 35'", message)


if __name__ == "__main__":
    unittest.main()
