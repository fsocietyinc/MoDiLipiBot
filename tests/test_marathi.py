import unittest
from unittest.mock import patch

from modilipi_bot import indicxlit
from modilipi_bot.marathi import roman_to_marathi


class MarathiTests(unittest.TestCase):
    def test_name_variants(self):
        for name in ("prasad", "PRASAD", "Prasaad", "Prasād", "Prasa\u0304d"):
            with self.subTest(name=name):
                self.assertEqual(roman_to_marathi(name), "प्रसाद")

    def test_phonetic_spelling_for_unlisted_words(self):
        self.assertEqual(
            roman_to_marathi("Sneha, Amit & Sachin!"), "स्नेहा, अमित & सचिन!"
        )

    def test_phrases_preserve_punctuation_spaces_and_line_breaks(self):
        self.assertEqual(
            roman_to_marathi("Namaskar!  Majhe naav Prasad aahe.\n\nPrasad Patil"),
            "नमस्कार!  माझे नाव प्रसाद आहे.\n\nप्रसाद पाटील",
        )

    def test_repeated_words_and_roman_vowel_length(self):
        self.assertEqual(
            roman_to_marathi("shivaji maharaj, Marathi modi lipi, lipi"),
            "शिवाजी महाराज, मराठी मोडी लिपी, लिपी",
        )

    def test_prediction_is_reused_only_within_one_message(self):
        with patch("modilipi_bot.marathi.model") as loader:
            predict = loader.return_value.predict
            predict.return_value = "प्रसाद"
            self.assertEqual(roman_to_marathi("Prasad PRASAD"), "प्रसाद प्रसाद")
            predict.assert_called_once_with("prasad")
            roman_to_marathi("prasad")
            self.assertEqual(predict.call_count, 2)

    def test_unavailable_model_uses_offline_fallback(self):
        with (
            patch("modilipi_bot.marathi.model", side_effect=OSError("private")),
            self.assertLogs("modilipi_bot.marathi", level="WARNING") as logs,
        ):
            self.assertEqual(roman_to_marathi("Prasad & Amit"), "प्रसाद & अमित")
        self.assertNotIn("private", "".join(logs.output))


class IndicXlitTests(unittest.TestCase):
    def test_real_marathi_predictions_without_fallback(self):
        model = indicxlit.model()
        self.assertEqual(model.marathi, 44)
        self.assertEqual(model.predict("prasad"), "प्रसाद")
        self.assertEqual(model.predict("namaskar"), "नमस्कार")
        words = "maajhe naav prasad aahe".split()
        self.assertEqual(" ".join(map(model.predict, words)), "माझे नाव प्रसाद आहे")

    def test_invalid_or_oversized_tokens_skip_inference(self):
        for token in ("", "123", "prāsad", "a" * 4096):
            self.assertIsNone(indicxlit.model().predict(token))

    def test_model_integrity_check_rejects_replaced_file(self):
        with (
            patch("pathlib.Path.read_bytes", return_value=b"changed"),
            self.assertRaisesRegex(ValueError, "checksum mismatch"),
        ):
            indicxlit._verified("indicxlit-encoder.int8.onnx")
