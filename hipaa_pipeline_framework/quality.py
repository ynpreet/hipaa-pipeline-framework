"""Data-quality gates for claims-like records.

validate_record returns (clean_record, reason). A record that fails
any gate is quarantined with a reason — never silently dropped.
Dates are validated against the real calendar (2026-02-30 fails).
"""

import math
from datetime import datetime


class QuarantineReason:
    MISSING_FIELD = "missing_required_field"
    BAD_DATE = "unparseable_date"
    BAD_AMOUNT = "invalid_amount"
    DUPLICATE = "duplicate"
    DEIDENTIFICATION_FAILED = "deidentification_failed"


def validate_record(record, seen):
    """Validate one record. `seen` is a set of dedupe keys, mutated here."""
    if not isinstance(record, dict):
        # A non-dict row (None/list from a malformed JSON feed)
        # quarantines like a record with no fields, not a crash.
        return None, QuarantineReason.MISSING_FIELD
    for field in ("member_id", "service_date", "claim_amount"):
        # Missing means absent, None, or "" -- not merely falsy.
        # A present-but-falsy value reaches its own gate below:
        # member_id 0 is a real int ID (hashes as "0", dedupes with
        # the string form, exactly like 123/"123"), claim_amount
        # 0/False is invalid_amount, and service_date 0/False is
        # unparseable_date. The old falsy check quarantined all of
        # them as missing_required_field, so the same claim
        # governed or not depending on whether a JSON feed wrote
        # the ID as 0 or "0", and zero amounts were mislabelled.
        if field not in record or record[field] is None or (
                record[field] == ""):
            return None, QuarantineReason.MISSING_FIELD
    member_id = record["member_id"]
    if isinstance(member_id, bool) or not isinstance(
            member_id, (str, int)) or (
            isinstance(member_id, str) and not member_id.strip()):
        # A blank or non-string/non-int ID (list/dict/bytes/float
        # from a JSON feed) has no usable identity to hash; it
        # quarantines instead of governing under a hash of spaces
        # or crashing in hash_member_id. An int ID governs, hashed
        # as its decimal string form.
        return None, QuarantineReason.MISSING_FIELD
    raw_date = record["service_date"]
    if isinstance(raw_date, str):
        # The CSV reader trims every value, and member_id /
        # claim_amount already tolerate padding on the direct API,
        # but a padded date (" 2026-03-15 ") quarantined as
        # unparseable_date -- so the same claim governed from CSV
        # and quarantined from a JSON feed that padded the field.
        # Trim before parsing; a spaces-only date still fails
        # strptime and quarantines as unparseable_date.
        raw_date = raw_date.strip()
    try:
        parsed_date = datetime.strptime(raw_date, "%Y-%m-%d")
    except (ValueError, TypeError):
        # TypeError: a non-string date (e.g. an int epoch day from a
        # JSON feed) quarantines like any other bad date instead of
        # crashing the whole run.
        return None, QuarantineReason.BAD_DATE
    # strptime reads single-digit components leniently, so a direct-API
    # record (bypassing the CSV reader's normalization) with
    # "2026-3-15" governed verbatim -- and, worse, deduped separately
    # from the same claim written "2026-03-15", so both governed.
    # Canonicalize once here; the dedupe key and governed record both
    # carry the zero-padded form. Manual padding, not strftime("%Y"),
    # which does not zero-pad years below 1000.
    service_date = (f"{parsed_date.year:04d}-{parsed_date.month:02d}"
                    f"-{parsed_date.day:02d}")
    try:
        if isinstance(record["claim_amount"], bool):
            raise ValueError
        amount = float(record["claim_amount"])
        # NaN compares False to everything, so "amount <= 0" alone
        # lets NaN (and +inf) govern and poison downstream sums/JSON.
        if not math.isfinite(amount) or amount <= 0:
            raise ValueError
    except (ValueError, TypeError, OverflowError):
        # OverflowError: a huge int/Fraction amount (10**400 from a
        # JSON feed) is too large for float(); it quarantines like
        # any other invalid amount instead of crashing the run.
        return None, QuarantineReason.BAD_AMOUNT
    from .deidentification import hash_member_id, safe_diagnosis_code

    # diagnosis_code is the one free-text-ish field governed output
    # keeps, so an identifier hiding in it ("SSN 123-45-6789", an
    # email, a phone) quarantines as deidentification_failed instead
    # of governing verbatim; a non-string/non-int code (list/dict/
    # bool from a JSON feed) quarantines the same way. Checked
    # before dedupe, so an identical repeat quarantines with the
    # same reason rather than as a duplicate.
    diagnosis_code = safe_diagnosis_code(record.get("diagnosis_code", ""))
    if diagnosis_code is None:
        return None, QuarantineReason.DEIDENTIFICATION_FAILED
    key = (hash_member_id(record["member_id"]), service_date, amount)
    if key in seen:
        return None, QuarantineReason.DUPLICATE
    seen.add(key)
    return {
        "member_hash": key[0],
        "service_date": service_date,
        "claim_amount": amount,
        "diagnosis_code": diagnosis_code,
    }, None
