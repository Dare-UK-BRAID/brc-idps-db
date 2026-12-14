import io
import unittest

from scripts.query_idps import glob_matches, glob_to_like, resolve_idps, write_wide_tsv


class WriteTsvTests(unittest.TestCase):
    def test_writes_wide_rows_and_empty_fields_for_nulls(self):
        output = io.StringIO()
        count = write_wide_tsv(
            output,
            ["IDP_A", "IDP_B"],
            [
                ("subject-1", "IDP_A", 1.25),
                ("subject-1", "IDP_B", None),
                ("subject-2", "IDP_A", None),
                ("subject-2", "IDP_B", -3.0),
            ],
        )
        self.assertEqual(count, 2)
        self.assertEqual(
            output.getvalue(),
            "SubjectID\tIDP_A\tIDP_B\n"
            "subject-1\t1.25\t\n"
            "subject-2\t\t-3.0\n",
        )

    def test_writes_header_for_no_matches(self):
        output = io.StringIO()
        count = write_wide_tsv(output, ["IDP_A"], [])
        self.assertEqual(count, 0)
        self.assertEqual(output.getvalue(), "SubjectID\tIDP_A\n")

    def test_rejects_duplicate_values_for_subject_and_idp(self):
        with self.assertRaisesRegex(ValueError, "Multiple values"):
            write_wide_tsv(
                io.StringIO(),
                ["IDP_A"],
                [("subject-1", "IDP_A", 1.0), ("subject-1", "IDP_A", 2.0)],
            )


class GlobTests(unittest.TestCase):
    def test_glob_matches(self):
        cases = [
            ("005_S_10101", "005_S_10101", True),
            ("005_S_10101", "005_S_101011", False),
            ("005_S_*", "005_S_10101", True),
            ("005_S_*", "006_S_10101", False),
            ("*_10101", "005_S_10101", True),
            ("*", "anything", True),
            ("dMRI_*_ODI_*", "dMRI_TBSS_ODI_45", True),
            ("dMRI_*_ODI_*", "dMRI_TBSS_FA_45", False),
            ("a*b*a", "aba", True),
            ("a*a", "a", False),
            ("IDP_?", "IDP_A", False),  # only * is a wildcard
        ]
        for specifier, name, expected in cases:
            with self.subTest(specifier=specifier, name=name):
                self.assertEqual(glob_matches(specifier, name), expected)

    def test_glob_to_like_escapes_like_wildcards(self):
        self.assertEqual(glob_to_like("005_S_*"), "005\\_S\\_%")
        self.assertEqual(glob_to_like("a%b"), "a\\%b")
        self.assertEqual(glob_to_like("a\\b"), "a\\\\b")
        self.assertEqual(glob_to_like("*x*"), "%x%")

    def test_resolve_idps_keeps_given_order_expands_globs_and_deduplicates(self):
        # in database (ORDER BY idp) order, which glob matches keep
        available = ["dMRI_TBSS_FA_1", "dMRI_TBSS_ODI_1", "dMRI_TBSS_ODI_2", "T1_GM_vol"]
        names, unmatched = resolve_idps(
            ["T1_GM_vol", "dMRI_TBSS_ODI_*", "dMRI_TBSS_ODI_1", "Missing_IDP", "ASL_*"],
            available,
        )
        self.assertEqual(names, ["T1_GM_vol", "dMRI_TBSS_ODI_1", "dMRI_TBSS_ODI_2", "Missing_IDP"])
        self.assertEqual(unmatched, ["ASL_*"])


if __name__ == "__main__":
    unittest.main()
