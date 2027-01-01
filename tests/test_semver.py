import contextlib
import io
import unittest

from semverkit.cli import main
from semverkit.version import InvalidVersion, bump, compare, parse


class VersionTests(unittest.TestCase):
    def test_valid_roundtrip(self):
        for value in ("0.0.0", "123.456.789", "1.2.3-alpha.1",
                      "1.2.3+001", "1.2.3-a-b.00x+foo.bar.000",
                      "1.2.3--", "1.2.3-0+0"):
            with self.subTest(value=value):
                self.assertEqual(str(parse(value)), value)

    def test_invalid(self):
        for value in ("", "v1.2.3", "1.2", "1.2.3.4", "01.2.3", "1.02.3",
                      "1.2.03", "1.2.3-01", "1.2.3-alpha.00",
                      "1.2.3-", "1.2.3+", "1.2.3-foo..bar", "1.2.3+foo.",
                      "1.2.3-foo_bar", "1.2.3-α", "１.2.3", "1.2.3\n",
                      " 1.2.3", "1.2.3 ", "-1.2.3", "1.2.3+foo+bar"):
            with self.subTest(value=value), self.assertRaises(InvalidVersion):
                parse(value)

    def test_official_precedence_sequence(self):
        versions = list(map(parse, [
            "1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta",
            "1.0.0-beta", "1.0.0-beta.2", "1.0.0-beta.11", "1.0.0-rc.1", "1.0.0",
        ]))
        for i, a in enumerate(versions):
            for j, b in enumerate(versions):
                with self.subTest(a=str(a), b=str(b)):
                    self.assertEqual(compare(a, b), (i > j)-(i < j))

    def test_numeric_core(self):
        self.assertGreater(compare(parse("1.10.0"), parse("1.2.99")), 0)
        self.assertLess(compare(parse("0.99.99"), parse("1.0.0-alpha")), 0)

    def test_ascii_case_and_numeric(self):
        self.assertLess(compare(parse("1.0.0-A"), parse("1.0.0-a")), 0)
        self.assertLess(compare(parse("1.0.0-999"), parse("1.0.0-0a")), 0)
        self.assertLess(compare(parse("1.0.0-2"), parse("1.0.0-11")), 0)

    def test_build_ignored(self):
        self.assertEqual(compare(parse("1.2.3+123"), parse("1.2.3+456")), 0)
        self.assertEqual(compare(parse("1.2.3-rc.1+001"), parse("1.2.3-rc.1+002")), 0)
        self.assertEqual(compare(parse("1.2.3"), parse("1.2.3+001")), 0)

    def test_core_bump(self):
        original = parse("1.2.3+build.9")
        for change, expected in (("major", "2.0.0"), ("minor", "1.3.0"), ("patch", "1.2.4")):
            self.assertEqual(str(bump(original, change)), expected)
        self.assertEqual(str(original), "1.2.3+build.9")

    def test_release_promotion(self):
        self.assertEqual(str(bump(parse("1.2.3-rc.1+build.2"), "release")), "1.2.3")

    def test_rejected_bumps(self):
        for kind in ("major", "minor", "patch"):
            with self.assertRaises(InvalidVersion):
                bump(parse("1.2.3-alpha"), kind)
        with self.assertRaises(InvalidVersion):
            bump(parse("1.2.3"), "release")

    def test_length_limit(self):
        value = "9" * 508 + ".0.0"
        self.assertEqual(str(parse(value)), value)
        with self.assertRaises(InvalidVersion):
            parse(value + "0")
        with self.assertRaises(InvalidVersion):
            bump(parse(value), "major")

    def test_large_numeric(self):
        self.assertGreater(compare(parse("1.0.0-" + "9"*200), parse("1.0.0-" + "1"*200)), 0)


class CommandTests(unittest.TestCase):
    def run_cli(self, args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(args)
        return code, out.getvalue(), err.getvalue()

    def test_cli_validate(self):
        self.assertEqual(self.run_cli(["validate", "1.2.3"]), (0, "valid\n", ""))
        code, out, err = self.run_cli(["validate", "v1.2.3"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("SemverKit", err)

    def test_cli_compare(self):
        self.assertEqual(self.run_cli(["compare", "1.2.3", "2.0.0"]), (0, "-1\n", ""))
        self.assertEqual(self.run_cli(["compare", "1.2.3+foo", "1.2.3+bar"]), (0, "0\n", ""))
        self.assertEqual(self.run_cli(["compare", "2.0.0", "1.2.3"]), (0, "1\n", ""))
        self.assertEqual(self.run_cli(["compare", "invalid", "1.2.3"])[0], 2)

    def test_cli_bump(self):
        self.assertEqual(self.run_cli(["bump", "1.2.3", "minor"]), (0, "1.3.0\n", ""))
        self.assertEqual(self.run_cli(["bump", "1.2.3-rc.1", "release"]), (0, "1.2.3\n", ""))
        self.assertEqual(self.run_cli(["bump", "1.2.3-rc.1", "patch"])[0], 2)

    def test_cli_bad_arguments(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as status:
            main(["bump", "1.2.3", "unknown"])
        self.assertEqual(status.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
