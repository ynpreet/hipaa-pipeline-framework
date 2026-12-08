"""De-identification helpers (Safe Harbor style).

hash_member_id: one-way SHA-256 hash, truncated to 16 hex chars for
readability in demos. A hash is not encryption: treat hashed IDs as
still sensitive and keep them behind the same access controls.
strip_identifiers: removes direct-identifier columns from a record.

Safe Harbor generalization helpers (45 CFR 164.514(b)(2)):
generalize_zip keeps only the first three ZIP digits, and returns
"000" for the restricted three-digit prefixes HHS lists as having
20,000 or fewer residents; date_to_year reduces a full date to its
year (Safe Harbor allows year only); generalize_age aggregates every
age over 89 into "90+". safe_harbor_record applies all of these to a
record dict without mutating the input.

These helpers implement individual Safe Harbor rules; they do not by
themselves certify a dataset as de-identified. All 18 identifier
categories and the actual-knowledge standard still have to be
checked for the dataset as a whole. Invalid inputs raise ValueError
(fail closed) rather than passing through ungeneralized.
"""

import hashlib
import re
from datetime import datetime

IDENTIFIER_COLUMNS = ("patient_name", "member_id", "ssn", "email", "phone")

# Three-digit ZIP prefixes HHS restricts under Safe Harbor because
# their combined population is 20,000 or fewer: these must be shown
# as "000" instead of the real prefix.
RESTRICTED_ZIP3 = frozenset({
    "036", "059", "063", "102", "203", "556", "692",
    "821", "823", "878", "879", "884", "893",
})

_ZIP_RE = re.compile(r"^(\d{5})(?:-(\d{4}))?$")


def hash_member_id(member_id: str) -> str:
    return hashlib.sha256(member_id.encode()).hexdigest()[:16]


def strip_identifiers(record: dict) -> dict:
    return {k: v for k, v in record.items() if k not in IDENTIFIER_COLUMNS}


def generalize_zip(zip_code) -> str:
    """Return the Safe Harbor form of a US ZIP code.

    Accepts "02125" or "02125-1234" (surrounding whitespace ignored)
    and returns the first three digits, or "000" for a restricted
    prefix. Anything else raises ValueError.
    """
    match = _ZIP_RE.match(str(zip_code).strip())
    if not match:
        raise ValueError(f"not a US ZIP code: {zip_code!r}")
    prefix = match.group(1)[:3]
    return "000" if prefix in RESTRICTED_ZIP3 else prefix


def date_to_year(date_str) -> int:
    """Return the year of an ISO date (YYYY-MM-DD), validated against
    the real calendar. Anything else raises ValueError."""
    try:
        return datetime.strptime(str(date_str).strip(), "%Y-%m-%d").year
    except ValueError:
        raise ValueError(f"not an ISO date: {date_str!r}") from None


def generalize_age(age) -> str:
    """Return age as a string, aggregating every age over 89 to
    "90+" as Safe Harbor requires. Negative or non-integer ages
    raise ValueError."""
    if isinstance(age, bool):
        raise ValueError(f"not an age: {age!r}")
    try:
        years = int(str(age).strip())
    except (TypeError, ValueError):
        raise ValueError(f"not an age: {age!r}") from None
    if years < 0:
        raise ValueError(f"not an age: {age!r}")
    return "90+" if years > 89 else str(years)


def safe_harbor_record(record: dict) -> dict:
    """Return a Safe Harbor-generalized copy of a record.

    Direct-identifier columns are stripped, zip_code/postal_code are
    reduced to three digits, service_date is replaced by
    service_year (year only), and age is aggregated above 89. The
    input dict is not mutated. Invalid values raise ValueError.
    """
    out = strip_identifiers(record)
    for field in ("zip_code", "postal_code"):
        if out.get(field):
            out[field] = generalize_zip(out[field])
    if out.get("service_date"):
        out["service_year"] = date_to_year(out.pop("service_date"))
    if out.get("age") not in (None, ""):
        out["age"] = generalize_age(out["age"])
    return out
