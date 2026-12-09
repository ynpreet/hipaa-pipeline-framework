"""Pipeline config templates with secure defaults.

A governed pipeline should fail closed: encryption at rest on, audit
logging on, failed records quarantined (never silently dropped), and
no PHI in logs. validate_config reports every insecure setting so a
caller can refuse to start an unsafe pipeline instead of guessing.
"""

# Secure defaults. Callers copy and override only non-security fields
# (e.g. audit path); validate_config rejects any override that would
# weaken a security default.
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
}

GOVERNED_DATE_MODES = ("full", "year_only")
QUARANTINE_DATE_MODES = ("full", "year_only")
GOVERNED_EXPORT_MODES = ("standard", "safe_harbor")


def default_pipeline_config():
    """Return a fresh copy of the secure-default config."""
    return dict(DEFAULT_CONFIG)


def validate_config(config):
    """Return a list of problems; empty list means secure to run."""
    errors = []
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
    return errors


def is_secure(config):
    """True only when validate_config finds no problems."""
    return validate_config(config) == []
