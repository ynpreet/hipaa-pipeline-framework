"""Command-line entry point: run a claims CSV through the pipeline.

Usage: python3 -m hipaa_pipeline_framework input.csv \
    --governed governed.csv --quarantine quarantine.csv \
    --audit audit.jsonl [--audit-csv audit.csv] \
    [--summary-json summary.json]

Or verify an existing audit trail's hash chain, without running
the pipeline (exit 0 when valid, 1 when broken, 2 when the trail
cannot be read):

    python3 -m hipaa_pipeline_framework --verify-audit audit.jsonl

Or tally an existing audit trail by action and quarantine reason,
without running the pipeline (exit 0 on success, 2 when the trail
is missing or unreadable):

    python3 -m hipaa_pipeline_framework --audit-summary audit.jsonl

Or preview the effective pipeline config — secure defaults plus any
mode flags given — without running the pipeline, so a reviewer can
confirm encryption/audit/quarantine defaults and the export modes
before a run (exit 0 when the config validates, 1 when it does
not):

    python3 -m hipaa_pipeline_framework --show-config \
        [--governed-export-mode safe_harbor] [--safe-harbor-value-scan]

Or print the package version, so a reviewer can record exactly
which build produced an output or audit trail (exit 0):

    python3 -m hipaa_pipeline_framework --version

Or preflight an input CSV without running the pipeline or writing
any output — row count, extra-column count, and how many rows are
missing a required field, never any record value (exit 0 when the
file reads cleanly, 2 when it is missing or its header lacks a
required column):

    python3 -m hipaa_pipeline_framework --check-input claims.csv

Reads raw claims rows, runs them through run_pipeline under the
secure defaults (fail closed: any insecure config override refuses
to run), and writes the de-identified outputs via the io module —
governed records, the quarantine report, and the audit trail — so
no raw identifier ever reaches an output file. Prints only the run
summary (counts, quarantine rate, per-reason tallies), never record
data. Missing parent directories of the output files are created
before the run starts, so a nested output path works without a
prior mkdir; an unwritable output path still returns 2, with an
error line instead of a traceback. An output path that resolves to
the input file, or two output paths that resolve to the same file,
are refused before anything is read or written (exit 2): pointing
--governed at the input would otherwise destroy the raw claims
file, and duplicate outputs would silently clobber each other.
Returns 2 on a usage or input error.
"""

import argparse
import csv
import os
import sys
from pathlib import Path

from . import __version__
from .audit import AuditLog
from .config import default_pipeline_config, validate_config
from .io import (REQUIRED_COLUMNS, read_claims_csv, write_audit_csv, write_governed_csv,
                 write_quarantine_csv, write_summary_json)
from .pipeline import run_pipeline, summarize_run
from .quality import QuarantineReason

_KNOWN_ACTIONS = ("governed", "quarantined")
_KNOWN_REASONS = (
    QuarantineReason.MISSING_FIELD, QuarantineReason.BAD_DATE,
    QuarantineReason.BAD_AMOUNT, QuarantineReason.DUPLICATE,
    QuarantineReason.DEIDENTIFICATION_FAILED)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="hipaa_pipeline_framework",
        description="Run a claims CSV through the governed pipeline.")
    parser.add_argument("input", nargs="?", default=None,
                        help="input claims CSV (raw rows)")
    parser.add_argument("--verify-audit", default=None,
                        metavar="AUDIT_JSONL",
                        help="verify an existing audit trail's hash "
                             "chain and exit (0 valid, 1 broken, "
                             "2 unreadable); runs no pipeline")
    parser.add_argument("--audit-summary", default=None,
                        metavar="AUDIT_JSONL",
                        help="tally an existing audit trail by "
                             "action and quarantine reason and "
                             "exit (0 ok, 2 unreadable); runs no "
                             "pipeline and prints no entry contents")
    parser.add_argument("--show-config", action="store_true",
                        help="print the effective pipeline config "
                             "(secure defaults plus any mode flags) "
                             "and exit (0 valid, 1 invalid); runs "
                             "no pipeline")
    parser.add_argument("--check-input", default=None,
                        metavar="INPUT_CSV",
                        help="preflight an input CSV and exit "
                             "(0 readable, 2 missing or bad "
                             "header); runs no pipeline, writes "
                             "no output, prints no record values")
    parser.add_argument("--version", action="store_true",
                        help="print the package version and exit "
                             "(0); runs no pipeline")
    parser.add_argument("--governed", default=None,
                        help="output CSV for governed records")
    parser.add_argument("--quarantine", default=None,
                        help="output CSV for the quarantine report")
    parser.add_argument("--audit", default=None,
                        help="output JSONL audit trail")
    parser.add_argument("--audit-csv", default=None,
                        help="optional CSV export of the audit trail")
    parser.add_argument("--summary-json", default=None,
                        help="optional JSON export of the run summary")
    parser.add_argument("--governed-date-mode", default="full",
                        choices=("full", "year_only"),
                        help="governed-output date granularity: full "
                             "service_date (default) or Safe Harbor "
                             "year-only service_year")
    parser.add_argument("--governed-export-mode", default="standard",
                        choices=("standard", "safe_harbor"),
                        help="governed-output shape: standard "
                             "(default) or safe_harbor (optional "
                             "state/ZIP-3/age/year-only-date fields "
                             "generalized, service_year always)")
    parser.add_argument("--safe-harbor-value-scan",
                        action="store_true",
                        help="with --governed-export-mode safe_harbor, "
                             "also scan generalized records' string "
                             "values for identifier-shaped patterns "
                             "(SSN/email/phone/URL/IP) and quarantine "
                             "any hit as deidentification_failed")
    parser.add_argument("--quarantine-export-mode", default="standard",
                        choices=("standard", "safe_harbor"),
                        help="quarantine-export shape: standard "
                             "(default) or safe_harbor (optional "
                             "state/ZIP-3/age/year-only-date fields "
                             "generalized per-field, blank when "
                             "ungeneralizable, service_year always)")
    parser.add_argument("--quarantine-date-mode", default="full",
                        choices=("full", "year_only"),
                        help="quarantine-export date granularity: "
                             "full service_date (default, for "
                             "reviewer follow-up) or year-only "
                             "service_year for external sharing")
    return parser


def _same_file(first, second):
    """True when two paths name the same file.

    Resolved-path equality catches aliases (``./in.csv`` vs
    ``in.csv``, ``..`` segments, symlinks); samefile additionally
    catches hard links, whose resolved paths differ. A path that
    does not exist yet can only collide by resolved name.
    """
    if Path(first).resolve() == Path(second).resolve():
        return True
    try:
        return os.path.samefile(first, second)
    except OSError:
        return False


def _path_collision(named_paths):
    """First pair of (label, path) naming one file, or None."""
    for index, (label, path) in enumerate(named_paths):
        for other_label, other_path in named_paths[index + 1:]:
            if _same_file(path, other_path):
                return label, other_label
    return None


def _ensure_parent_dirs(paths):
    """Create the parent directory of each output path, if needed.

    A path with no parent component (a bare filename in the current
    directory) needs nothing. Anything else is created, nested
    levels included, before any output is written, so the run
    never fails halfway through on a missing directory. Raises
    OSError when a parent cannot be created (e.g. a path component
    is a regular file); the caller turns that into exit code 2.
    """
    for path in paths:
        parent = Path(path).parent
        if str(parent) not in ("", "."):
            parent.mkdir(parents=True, exist_ok=True)


def _verify_audit(path):
    """Verify one audit trail; 0 valid, 1 broken, 2 unreadable.

    A missing trail is an error here, not a valid empty one: a
    reviewer asking to verify a file that is not there must not
    get a clean result. Prints only the verdict, entry count, and
    first broken index — never entry contents.
    """
    if not Path(path).is_file():
        print(f"error: cannot read audit trail: {path} "
              "does not exist", file=sys.stderr)
        return 2
    try:
        result = AuditLog(path).verify_chain()
    except (OSError, ValueError) as exc:
        print(f"error: cannot read audit trail: {exc}",
              file=sys.stderr)
        return 2
    print(f"audit_valid={result['valid']} "
          f"entries={result['entries']} "
          f"broken_at={result['broken_at']}")
    return 0 if result["valid"] else 1


def _audit_summary(path):
    """Tally one audit trail; 0 ok, 2 missing or unreadable.

    Prints only counts. Action/reason values are tallied against
    allowlists, with anything else folded into "other", so a
    tampered trail cannot smuggle arbitrary strings (or member
    hashes) into the output. A missing trail is an error, never
    an all-zero tally, matching --verify-audit.
    """
    if not Path(path).is_file():
        print(f"error: cannot read audit trail: {path} "
              "does not exist", file=sys.stderr)
        return 2
    try:
        entries = AuditLog(path).entries()
    except (OSError, ValueError) as exc:
        print(f"error: cannot read audit trail: {exc}",
              file=sys.stderr)
        return 2
    by_action, by_reason = {}, {}
    for entry in entries:
        if not isinstance(entry, dict):
            print("error: cannot read audit trail: "
                  "entry is not a JSON object", file=sys.stderr)
            return 2
        action = entry.get("action")
        action = action if action in _KNOWN_ACTIONS else "other"
        by_action[action] = by_action.get(action, 0) + 1
        reason = entry.get("reason")
        if reason:
            reason = (reason if reason in _KNOWN_REASONS
                      else "other")
            by_reason[reason] = by_reason.get(reason, 0) + 1
    print(f"audit_total={len(entries)} "
          f"by_action={dict(sorted(by_action.items()))} "
          f"by_reason={dict(sorted(by_reason.items()))}")
    return 0


def _check_input(path):
    """Preflight one input CSV; 0 readable, 2 missing/bad header.

    Uses the same reader a run uses, so a clean preflight means
    the run's input gate passes. Prints counts only: rows read,
    columns beyond the required ones (their names are not echoed,
    so a stray header cannot smuggle text into a log), and rows
    with an empty required field, which would quarantine as
    missing_required_field. No record value is ever printed.
    """
    try:
        records = read_claims_csv(path)
    except (OSError, ValueError) as exc:
        print(f"error: cannot read input: {exc}", file=sys.stderr)
        return 2
    # Header names come from the file itself, normalized the
    # same way the reader normalizes them, so a header-only
    # file still reports its extra columns.
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            header = next(csv.reader(f), [])
    except OSError as exc:
        print(f"error: cannot read input: {exc}", file=sys.stderr)
        return 2
    columns = {name.strip().lower() for name in header if name}
    extra = columns.difference(REQUIRED_COLUMNS)
    missing_rows = sum(
        1 for record in records
        if any(record.get(field) in (None, "")
               for field in REQUIRED_COLUMNS))
    print(f"input_rows={len(records)} "
          f"extra_columns={len(extra)} "
          f"rows_missing_required={missing_rows}")
    return 0


def _effective_config(args):
    """Secure defaults plus the mode flags, as a run would use.

    Shared by the pipeline run and --show-config so the preview
    can never drift from what a run with the same flags does.
    """
    config = default_pipeline_config()
    config["governed_date_mode"] = args.governed_date_mode
    config["governed_export_mode"] = args.governed_export_mode
    config["quarantine_date_mode"] = args.quarantine_date_mode
    config["quarantine_export_mode"] = args.quarantine_export_mode
    config["safe_harbor_value_scan"] = args.safe_harbor_value_scan
    return config


def _show_config(args):
    """Print the effective config; 0 valid, 1 invalid.

    Config values only — no record data exists in this mode.
    The verdict line comes from validate_config, the same check
    run_pipeline fails closed on, so a clean preview means the
    same flags would pass the run's config gate.
    """
    config = _effective_config(args)
    for key in sorted(config):
        print(f"{key}={config[key]}")
    problems = validate_config(config)
    print(f"config_valid={not problems}")
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    return 0 if not problems else 1


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    standalone = [flag for flag, active in (
        ("--verify-audit", args.verify_audit is not None),
        ("--audit-summary", args.audit_summary is not None),
        ("--show-config", args.show_config),
        ("--check-input", args.check_input is not None),
        ("--version", args.version)) if active]
    if standalone:
        if len(standalone) > 1:
            parser.error(" and ".join(standalone)
                         + " cannot be combined")
        if any((args.input, args.governed, args.quarantine,
                args.audit, args.audit_csv, args.summary_json)):
            parser.error(f"{standalone[0]} cannot be combined "
                         "with a pipeline run")
        if args.verify_audit is not None:
            return _verify_audit(args.verify_audit)
        if args.audit_summary is not None:
            return _audit_summary(args.audit_summary)
        if args.check_input is not None:
            return _check_input(args.check_input)
        if args.version:
            print(f"hipaa-pipeline-framework {__version__}")
            return 0
        return _show_config(args)
    missing = [name for name, value in (
        ("input", args.input), ("--governed", args.governed),
        ("--quarantine", args.quarantine),
        ("--audit", args.audit)) if value is None]
    if missing:
        parser.error("the following arguments are required: "
                     + ", ".join(missing))
    named_outputs = [("--governed", args.governed),
                     ("--quarantine", args.quarantine),
                     ("--audit", args.audit)]
    if args.audit_csv:
        named_outputs.append(("--audit-csv", args.audit_csv))
    if args.summary_json:
        named_outputs.append(("--summary-json", args.summary_json))
    # Refuse before reading or writing anything: an output that
    # names the input file would destroy the raw claims, and two
    # outputs naming one file would clobber each other (the audit
    # trail appends, the CSV/JSON writers truncate).
    collision = _path_collision(
        [("input", args.input)] + named_outputs)
    if collision:
        print(f"error: {collision[0]} and {collision[1]} name "
              "the same file; refusing to overwrite",
              file=sys.stderr)
        return 2
    try:
        records = read_claims_csv(args.input)
    except (OSError, ValueError) as exc:
        print(f"error: cannot read input: {exc}", file=sys.stderr)
        return 2
    outputs = [path for _label, path in named_outputs]
    try:
        _ensure_parent_dirs(outputs)
        audit = AuditLog(args.audit)
        result = run_pipeline(records,
                              config=_effective_config(args),
                              audit_log=audit)
        write_governed_csv(args.governed, result["governed"])
        write_quarantine_csv(args.quarantine, result["quarantined"],
                             date_mode=args.quarantine_date_mode,
                             export_mode=args.quarantine_export_mode)
        if args.audit_csv:
            write_audit_csv(args.audit_csv, audit)
        summary = summarize_run(result)
        if args.summary_json:
            write_summary_json(args.summary_json, summary)
    except (OSError, ValueError) as exc:
        print(f"error: cannot write output: {exc}", file=sys.stderr)
        return 2
    print(f"records_in={summary['records_in']} "
          f"governed={summary['governed_count']} "
          f"quarantined={summary['quarantined_count']} "
          f"quarantine_rate={summary['quarantine_rate']:.3f}")
    print(f"quarantine_reasons={summary['reasons']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
