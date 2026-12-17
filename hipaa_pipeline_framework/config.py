"""Pipeline config templates with secure defaults.

A governed pipeline should fail closed: encryption at rest on, audit
logging on, failed records quarantined (never silently dropped), and
no PHI in logs. validate_config reports every insecure setting so a
caller can refuse to start an unsafe pipeline instead of guessing.
It also refuses a non-dict config and any unknown key: a typo'd key
("governed_export_mod") must not silently fall back to the default
mode while the caller believes Safe Harbor export is on.
"""

# Secure defaults. Callers copy and override known keys only;
# validate_config rejects any override that would weaken a security
# default, and any key it does not recognize.
DEFAULT_CONFIG = {
    "encryption_at_rest": True,
    "audit_enabled": True,
    "quarantine_on_failure": True,
    "log_phi": False,
    # Governed-output date granularity. "full" (default) keeps the
    # validated service_date; "year_only" replaces it with
    # service_year in governed records (Safe Harbor year-only dates).
    # Dedupe and quarantine still see the full date either way.
    "governed_date_mode": "full",
    # Quarantine-export date granularity. "full" (default) keeps the
    # full service_date for reviewer follow-up inside the pipeline
    # boundary; "year_only" replaces it with service_year in the
    # exported quarantine CSV, for sharing outside that boundary.
    # The in-memory quarantined records are untouched either way.
    "quarantine_date_mode": "full",
    # Governed-export shape. "standard" (default) is the fixed
    # governed record; "safe_harbor" additionally carries the
    # optional state / ZIP / age / admission / discharge / birth
    # fields through safe_harbor_record, so ZIPs are ZIP-3, ages
    # over 89 are "90+", and every date is year-only.
    "governed_export_mode": "standard",
    # Safe Harbor value scan. False (default) generalizes by column
    # name only; True additionally scans the generalized record's
    # remaining string values for identifier-shaped patterns (SSN,
    # email, phone, URL, IP, MAC) and quarantines any hit as
    # deidentification_failed. Only applies in safe_harbor export
    # mode; the standard governed record carries no free text.
    "safe_harbor_value_scan": False,
    # Quarantine-export shape. "standard" (default) is the fixed
    # quarantine columns; "safe_harbor" additionally carries the
    # optional state / ZIP / age / admission / discharge / birth
    # fields generalized per-field on export (blank when a field
    # cannot be generalized, never raw) and always writes
    # service_year, matching the governed safe_harbor shape. Like
    # quarantine_date_mode it changes only the exported CSV, never
    # the in-memory quarantined records.
    "quarantine_export_mode": "standard",
}

KNOWN_CONFIG_KEYS = frozenset(DEFAULT_CONFIG)

GOVERNED_DATE_MODES = ("full", "year_only")
QUARANTINE_DATE_MODES = ("full", "year_only")
GOVERNED_EXPORT_MODES = ("standard", "safe_harbor")
QUARANTINE_EXPORT_MODES = ("standard", "safe_harbor")


def default_pipeline_config():
    """Return a fresh copy of the secure-default config."""
    return dict(DEFAULT_CONFIG)


def validate_config(config):
    """Return a list of problems; empty list means secure to run."""
    if not isinstance(config, dict):
        # A non-dict config (None, a string, a list from a malformed
        # config file) is one clear problem, not an AttributeError
        # out of .get that callers cannot tell from a bug.
        return ["config must be a dict of known settings"]
    errors = []
    for key in sorted(config, key=repr):
        if key not in KNOWN_CONFIG_KEYS:
            # Unknown keys fail closed: silently ignoring one turns
            # a typo ("governed_export_mod", "log_phii") into a run
            # in the default mode the caller never asked for.
            errors.append(f"unknown config key {key!r}")
    if config.get("encryption_at_rest") is not True:
        errors.append("encryption_at_rest must be True")
    if config.get("audit_enabled") is not True:
        errors.append("audit_enabled must be True")
    if config.get("quarantine_on_failure") is not True:
        errors.append("quarantine_on_failure must be True")
    if config.get("log_phi") is not False:
        errors.append("log_phi must be False (never log PHI)")
    if config.get("governed_date_mode", "full") not in GOVERNED_DATE_MODES:
        errors.append(
            "governed_date_mode must be 'full' or 'year_only'")
    if config.get("quarantine_date_mode", "full") not in QUARANTINE_DATE_MODES:
        errors.append(
            "quarantine_date_mode must be 'full' or 'year_only'")
    if config.get("governed_export_mode", "standard") not in GOVERNED_EXPORT_MODES:
        errors.append(
            "governed_export_mode must be 'standard' or 'safe_harbor'")
    if config.get("quarantine_export_mode", "standard") not in QUARANTINE_EXPORT_MODES:
        errors.append(
            "quarantine_export_mode must be 'standard' or 'safe_harbor'")
    if not isinstance(config.get("safe_harbor_value_scan", False), bool):
        errors.append("safe_harbor_value_scan must be True or False")
    return errors


def is_secure(config):
    """True only when validate_config finds no problems."""
    return validate_config(config) == []
