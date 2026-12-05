"""Build identity: the single source for the version shown in the page footer and reported by /health.

VERSION is the calendar version (CalVer, `YYYY.MM.DD.N`, `+<sha7>` on a non-release build) computed once by
`scripts/calver.sh` where the image is built and passed in as `APP_VERSION`; REF is the full commit it was
built from (`APP_REF`). Without git information at build time the version is `dev` and REF is empty.
"""
import os

VERSION = os.environ.get("APP_VERSION", "").strip() or "dev"
REF = os.environ.get("APP_REF", "").strip()

TAG = "v2-p5"                      # last tagged phase of the 2.0 build plan
STATE = "all phases complete; 2.0 serves https://sfplanner.kenningfamily.org (docker04 nginx -> 127.0.0.1:8042); 1.x retired to legacy/ (tag v1-final)"


def short_ref() -> str:
    return REF[:7]
