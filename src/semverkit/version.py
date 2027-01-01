"""Parse and compare Semantic Versioning 2.0 strings without side effects."""
from __future__ import annotations

from dataclasses import dataclass
import re

MAX_VERSION_LENGTH = 512
_CORE = r"(0|[1-9][0-9]*)"
_IDENTIFIER = r"[0-9A-Za-z-]+"
_PATTERN = re.compile(
    rf"{_CORE}\.{_CORE}\.{_CORE}"
    rf"(?:-({_IDENTIFIER}(?:\.{_IDENTIFIER})*))?"
    rf"(?:\+({_IDENTIFIER}(?:\.{_IDENTIFIER})*))?",
    re.ASCII,
)


class InvalidVersion(ValueError):
    """Version does not follow supported SemVer syntax."""


@dataclass(frozen=True)
class Version:
    major: int
    minor: int
    patch: int
    prerelease: tuple[str, ...] = ()
    build: tuple[str, ...] = ()

    def __str__(self) -> str:
        core = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            core += "-" + ".".join(self.prerelease)
        if self.build:
            core += "+" + ".".join(self.build)
        return core


def parse(value: str) -> Version:
    if not isinstance(value, str) or not 1 <= len(value) <= MAX_VERSION_LENGTH:
        raise InvalidVersion("version must contain 1 to 512 characters")
    match = _PATTERN.fullmatch(value)
    if match is None:
        raise InvalidVersion("expected strict MAJOR.MINOR.PATCH[-PRERELEASE][+BUILD]")
    major, minor, patch, pre, build = match.groups()
    identifiers = tuple(pre.split(".")) if pre else ()
    if any(part.isdecimal() and len(part) > 1 and part.startswith("0") for part in identifiers):
        raise InvalidVersion("numeric prerelease identifiers cannot have leading zeros")
    return Version(int(major), int(minor), int(patch), identifiers,
                   tuple(build.split(".")) if build else ())


def cmp(a, b) -> int:
    return (a > b) - (a < b)


def compare(left: Version, right: Version) -> int:
    core = cmp((left.major, left.minor, left.patch), (right.major, right.minor, right.patch))
    if core:
        return core
    if not left.prerelease or not right.prerelease:
        # A stable release always has higher precedence than its prerelease.
        return cmp(not left.prerelease, not right.prerelease)
    for a, b in zip(left.prerelease, right.prerelease):
        if a == b:
            continue
        a_numeric = a.isdecimal()
        b_numeric = b.isdecimal()
        if a_numeric and b_numeric:
            return cmp(int(a), int(b))
        if a_numeric != b_numeric:
            return -1 if a_numeric else 1
        return cmp(a, b)  # ASCII lexical ordering, case-sensitive.
    return cmp(len(left.prerelease), len(right.prerelease))


def bump(version: Version, kind: str) -> Version:
    """Calculate a stable version; never change project metadata."""
    major, minor, patch = version.major, version.minor, version.patch
    if kind == "release":
        if not version.prerelease:
            raise InvalidVersion("release requires a prerelease version")
        result = Version(major, minor, patch)
    elif version.prerelease:
        raise InvalidVersion("promote the prerelease using release before a core bump")
    elif kind == "major":
        result = Version(major + 1, 0, 0)
    elif kind == "minor":
        result = Version(major, minor + 1, 0)
    elif kind == "patch":
        result = Version(major, minor, patch + 1)
    else:
        raise InvalidVersion("unsupported bump kind")
    # A valid input near the length cap can expand after incrementing.
    return parse(str(result))
