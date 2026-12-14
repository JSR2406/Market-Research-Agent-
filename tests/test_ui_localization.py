import unittest
from backend.api.localization import _DATA, parse_batch
from backend.core.voice_languages import UI_LANGUAGE_NAMES

class LocalizationTests(unittest.TestCase):
    def test_dictionary_bounds(self):
        self.assertEqual(len(UI_LANGUAGE_NAMES), 11)
        keys = [key for chunk in _DATA["chunks"] for key in chunk]
        self.assertGreater(len(keys), 600)
        self.assertEqual(len(keys), len(set(keys)))
        for chunk in _DATA["chunks"]:
            self.assertLessEqual(len("\n".join(f"{i}. {v}" for i,v in enumerate(chunk.values(),1))), 2000)

    def test_numbering_and_placeholders(self):
        source = {"a": "Hello {name}", "b": "Report"}
        self.assertEqual(parse_batch("1. नमस्कार {name}\n2. अहवाल", source), {"a":"नमस्कार {name}", "b":"अहवाल"})
        self.assertEqual(parse_batch("1. नमस्कार\n2. अहवाल", source), {"b":"अहवाल"})
        self.assertEqual(parse_batch("1. नमस्कार\n1. अहवाल", source), {})
