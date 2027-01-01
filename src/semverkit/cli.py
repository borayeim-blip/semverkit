"""SemverKit command-line interface."""
from __future__ import annotations

import argparse
import sys

from . import __version__
from .version import InvalidVersion, bump, compare, parse


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="semverkit", description="Strict SemVer 2.0 version utilities")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", help="Validate a version string")
    validate.add_argument("version")
    precedence = sub.add_parser("compare", help="Print -1, 0 or 1 according to precedence")
    precedence.add_argument("left")
    precedence.add_argument("right")
    increment = sub.add_parser("bump", help="Calculate a release version without editing files")
    increment.add_argument("version")
    increment.add_argument("kind", choices=("major", "minor", "patch", "release"))
    args = parser.parse_args(argv)
    try:
        if args.command == "validate":
            parse(args.version)
            print("valid")
        elif args.command == "compare":
            print(compare(parse(args.left), parse(args.right)))
        else:
            print(bump(parse(args.version), args.kind))
    except InvalidVersion as exc:
        print(f"SemverKit: {exc}", file=sys.stderr)
        return 1 if args.command == "validate" else 2
    return 0
