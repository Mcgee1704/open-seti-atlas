import json
import unittest
from unittest.mock import patch

import numpy as np

from atlas import review


class CandidateReviewTest(unittest.TestCase):
    def setUp(self):
        self.model = {"name": "local-test:1"}
        self.candidate = {
            "frequency_mhz": 2062.5, "score": 0.99, "measurements": {},
            "off_target_matches": [], "also_in_reference": False,
        }

    def verdict(self, label, focus, **candidate_fields):
        row = dict(self.candidate, **candidate_fields)
        model_reply = {"message": {"content": json.dumps({"label": label, "focus": focus})}}
        with patch.object(review, "ollama", return_value=model_reply):
            return review.review_group([row], self.model, 4, ["target", "reference"], ["gbt_paper"])

    def test_strong_rfi_label_requires_measured_off_target_recurrence(self):
        accepted = self.verdict("likely_rfi_or_instrumental", "off_recurrence",
                                off_target_matches=["reference", "reference_2"])
        self.assertTrue(accepted["model_output_valid"])
        self.assertEqual(accepted["label"], "likely_rfi_or_instrumental")
        rejected = self.verdict("likely_rfi_or_instrumental", "off_recurrence",
                                also_in_reference=True)
        self.assertFalse(rejected["model_output_valid"])
        self.assertEqual(rejected["label"], "unresolved")

    def test_weak_flag_keeps_its_actual_source(self):
        result = self.verdict("possible_rfi", "paired_model_match", also_in_reference=True)
        self.assertTrue(result["model_output_valid"])
        self.assertEqual(result["source_ids"], ["target", "reference", "gbt_paper"])
        self.assertEqual(result["focus"], "paired_model_match")

    def test_persistent_excess_and_transient_remain_distinct(self):
        scan = np.ones((100, 33))
        scan[:, 16] = 2
        self.assertTrue(review.measurement(scan, 16)["persistent_excess"])
        scan[30:, 16] = 1
        self.assertFalse(review.measurement(scan, 16)["persistent_excess"])
        scan[30:, 16] = np.nan
        self.assertIsNone(review.measurement(scan, 16))
