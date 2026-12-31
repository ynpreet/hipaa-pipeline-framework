"""HIPAA-oriented pipeline building blocks (synthetic-data demos only).

Generic patterns distilled from 'Data Engineering for Healthcare:
Building HIPAA-Ready Data Pipelines'. No employer data, no client
details, no real patient data anywhere in this repo.
"""

__version__ = "0.1.0"

from .audit import AuditLog
from .config import default_pipeline_config, is_secure, validate_config
from .deidentification import (IDENTIFIER_VALUE_CATEGORIES,
                               SAFE_HARBOR_STRIP_COLUMNS, date_to_year,
                               find_identifier_values, generalize_age,
                               generalize_zip, hash_member_id,
                               safe_diagnosis_code, safe_harbor_record,
                               strip_identifiers)
from .io import (AUDIT_COLUMNS, GOVERNED_COLUMNS,
                 GOVERNED_SAFE_HARBOR_EXTRA_COLUMNS,
                 GOVERNED_YEAR_ONLY_COLUMNS, QUARANTINE_COLUMNS,
                 QUARANTINE_SAFE_HARBOR_EXTRA_COLUMNS,
                 QUARANTINE_YEAR_ONLY_COLUMNS,
                 REQUIRED_COLUMNS, read_claims_csv, write_audit_csv,
                 write_governed_csv, write_quarantine_csv,
                 write_summary_json)
from .pipeline import run_pipeline, summarize_run
from .quality import QuarantineReason, validate_record

__all__ = [
    "__version__",
    "AUDIT_COLUMNS",
    "AuditLog",
    "GOVERNED_COLUMNS",
    "GOVERNED_SAFE_HARBOR_EXTRA_COLUMNS",
    "GOVERNED_YEAR_ONLY_COLUMNS",
    "IDENTIFIER_VALUE_CATEGORIES",
    "QUARANTINE_COLUMNS",
    "QUARANTINE_SAFE_HARBOR_EXTRA_COLUMNS",
    "QUARANTINE_YEAR_ONLY_COLUMNS",
    "REQUIRED_COLUMNS",
    "QuarantineReason",
    "SAFE_HARBOR_STRIP_COLUMNS",
    "date_to_year",
    "generalize_age",
    "generalize_zip",
    "default_pipeline_config",
    "find_identifier_values",
    "hash_member_id",
    "is_secure",
    "read_claims_csv",
    "run_pipeline",
    "safe_diagnosis_code",
    "safe_harbor_record",
    "strip_identifiers",
    "summarize_run",
    "validate_config",
    "validate_record",
    "write_audit_csv",
    "write_governed_csv",
    "write_quarantine_csv",
    "write_summary_json",
]
