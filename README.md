# SemverKit

**Strict version tools for release workflows.** A small Python CLI for
validating [Semantic Versioning 2.0](https://semver.org/spec/v2.0.0.html),
comparing precedence and calculating stable release versions without touching
project files. Python 3.10+, no runtime dependencies.

## Install

```sh
python -m pip install git+https://github.com/borayeim-blip/semverkit.git
semverkit --version
```

From a local checkout: `python -m pip install .`.

## Validate

```sh
semverkit validate 1.2.3-rc.1+build.002
# valid
```

Strict SemVer syntax: three ASCII decimal components with no leading zeros;
optional dot-separated prerelease and build identifiers containing ASCII
alphanumerics or hyphens. Numeric prerelease identifiers cannot have leading
zeros; build identifiers can. Prefixes (`v1.2.3`), whitespace and missing
components are invalid. This CLI caps input/output at 512 characters for
practical use; the SemVer specification itself has no length cap.

## Compare

```sh
semverkit compare 1.0.0-rc.1 1.0.0
# -1
semverkit compare 1.2.3+build.1 1.2.3+build.2
# 0
semverkit compare 2.0.0 1.99.0
# 1
```

The result is printed to stdout: `-1` if left precedes right, `0` if equal
in precedence, `1` if left follows right. Success exit status is always 0.
Build metadata does not affect precedence, so different version strings may
compare as equal. Numeric prerelease identifiers sort numerically, before
nonnumeric identifiers; nonnumeric identifiers use ASCII lexical ordering;
a shorter identical prefix sorts first. Final releases follow prereleases.

## Bump

```sh
semverkit bump 1.2.3 major       # 2.0.0
semverkit bump 1.2.3 minor       # 1.3.0
semverkit bump 1.2.3 patch       # 1.2.4
semverkit bump 1.2.3-rc.1 release # 1.2.3
```

All results are printed, not written to files. Major/minor/patch operations
require a stable source version; build metadata is discarded. For a
prerelease, explicitly choose `release` to remove prerelease and build
metadata. The command intentionally refuses automatic core bumps from
prerelease versions, and refuses `release` on an already stable version.
Deciding a compatibility-appropriate version is the developer's job;
SemverKit does not analyze code changes, edit package metadata, commit, tag,
or publish releases.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | Command succeeded |
| 1 | `validate` found an invalid version |
| 2 | Invalid arguments, invalid comparison input or refused/invalid bump |

## Development

```sh
python -m pip install .
python -m unittest discover -s tests -v
```

MIT © YEIM BORA.
