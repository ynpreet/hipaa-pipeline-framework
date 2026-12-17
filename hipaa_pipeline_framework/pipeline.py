"""End-to-end governed pipeline runner.

run_pipeline ties the building blocks together: it refuses to start
on an insecure config (fail closed), runs every record through the
quality gates, quarantines failures with a reason (never silently
drops them), and writes one audit entry per record when an AuditLog
is supplied. Returns a dict with governed records, quarantined
(record, reason) pairs, per-reason counts, and governed /
quarantined counts so callers need not recompute them.

With config governed_date_mode="year_only", governed records carry
service_year (int) instead of the full service_date, Safe Harbor
style; validation and dedupe still use the full date, so two claims
for one member in the same year on different days both govern.
Quarantined records are untouched (they stay inside the pipeline
boundary for review); config quarantine_date_mode="year_only" only
changes the exported quarantine CSV (service_year, no full date),
never the in-memory records; config
quarantine_export_mode="safe_harbor" likewise only changes that
export, adding the optional fields generalized per-field. The default "full" modes are unchanged.

With config governed_export_mode="safe_harbor", governed records
additionally carry the optional fields in SAFE_HARBOR_PASSTHROUGH
(state, ZIP, age, admission/discharge dates, date of birth) when the
raw record has them, generalized by safe_harbor_record: ZIP-3,
"90+" above 89, and every date year-only (so service_year replaces
service_date regardless of governed_date_mode). A record whose
optional fields cannot be generalized (bad ZIP/date/age) is
quarantined as deidentification_failed instead of governing with
ungeneralized values, and its dedupe key is released so an identical
repeat quarantines the same way rather than as a duplicate. With
config safe_harbor_value_scan=True, the generalized record's
remaining string values are also scanned for identifier-shaped
patterns (SSN, email, phone, URL, IP); a hit quarantines the same
way, so an identifier hiding in a passthrough field's value cannot
govern just because its column name was allowed.

summarize_run turns that result into a plain, log-friendly summary
dict: counts, quarantine rate (fraction quarantined; 0.0 when
nothing ran), and the per-reason tallies. Rounding is left to the
caller so the summary stays exact.
"""

from collections import Counter

from .config import default_pipeline_config, validate_config
from .deidentification import date_to_year, safe_harbor_record
from .quality import QuarantineReason, validate_record

# Optional raw fields a safe_harbor governed record may carry, after
# generalization. Anything else on the raw record (names, city,
# contact details, record numbers, ...) never reaches governed
# output in either mode.
SAFE_HARBOR_PASSTHROUGH = ("state", "zip_code", "postal_code", "zip",
                           "age", "admission_date", "discharge_date",
                           "dob", "date_of_birth")


def run_pipeline(records, config=None, audit_log=None):
    """Run records through the governed pipeline.

    records: iterable of claims-like dicts.
    config: pipeline config; defaults to secure defaults. Raises
        ValueError if the config fails validation.
    audit_log: optional AuditLog; governed entries carry the member
        hash, quarantined entries carry "redacted" (never raw PHI).
    """
    cfg = default_pipeline_config() if config is None else config
    problems = validate_config(cfg)
    if problems:
        raise ValueError(
            "refusing to run pipeline with insecure config: "
            + "; ".join(problems)
        )
    seen = set()
    governed, quarantined, reasons = [], [], Counter()
    records_in = 0
    for record in records:
        records_in += 1
        clean, reason = validate_record(record, seen)
        if reason:
            reasons[reason] += 1
            quarantined.append((record, reason))
            if audit_log is not None:
                audit_log.write("quarantined", "redacted", reason)
        else:
            if cfg.get("governed_export_mode", "standard") == "safe_harbor":
                candidate = dict(clean)
                for field in SAFE_HARBOR_PASSTHROUGH:
                    if record.get(field) not in (None, ""):
                        candidate[field] = record[field]
                try:
                    clean = safe_harbor_record(
                        candidate,
                        scan_values=cfg.get(
                            "safe_harbor_value_scan", False))
                except ValueError:
                    reason = QuarantineReason.DEIDENTIFICATION_FAILED
                    reasons[reason] += 1
                    quarantined.append((record, reason))
                    # clean carries the canonical service_date the
                    # dedupe key was built from; the raw record may
                    # hold an unpadded form ("2026-3-15").
                    seen.discard((clean["member_hash"],
                                  clean["service_date"],
                                  clean["claim_amount"]))
                    if audit_log is not None:
                        audit_log.write("quarantined", "redacted", reason)
                    continue
            elif cfg.get("governed_date_mode", "full") == "year_only":
                clean = dict(clean)
                clean["service_year"] = date_to_year(
                    clean.pop("service_date"))
            governed.append(clean)
            if audit_log is not None:
                audit_log.write("governed", clean["member_hash"])
    return {
        "records_in": records_in,
        "governed": governed,
        "quarantined": quarantined,
        "governed_count": len(governed),
        "quarantined_count": len(quarantined),
        "reasons": dict(reasons),
    }


def summarize_run(result):
    """Summarize a run_pipeline result as a plain dict.

    result: the dict returned by run_pipeline. Returns records_in,
    governed_count, quarantined_count, quarantine_rate (fraction
    quarantined, 0.0 when no records ran), and reasons. Contains
    no record data, so it is safe to log or paste into a report.
    """
    records_in = result.get("records_in", 0) or 0
    quarantined_count = result.get("quarantined_count", 0) or 0
    return {
        "records_in": records_in,
        "governed_count": result.get("governed_count", 0) or 0,
        "quarantined_count": quarantined_count,
        "quarantine_rate": (quarantined_count / records_in
                            if records_in else 0.0),
        "reasons": dict(result.get("reasons", {})),
    }
