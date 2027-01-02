# Lane 3 — HIPAA-ready data pipeline framework (Preet's own project)

Started Oct 20, 2026 on Preet's "research and act / start", following the
EB-1A criteria research: an owned artifact is the only Criterion 5 asset
fully under his control. Patterns derive from his book manuscript
"Data Engineering for Healthcare" (generic patterns only — no employer
data, no client details, no Adobe mentions).

## What it is
A small, genuinely useful open-source Python framework of reusable,
HIPAA-oriented pipeline building blocks for healthcare data engineering:
- de-identification helpers (Safe Harbor identifier handling)
- PHI access audit logging patterns
- data-quality gates for clinical datasets
- pipeline config templates with encryption/access-control defaults

## Status
- PUBLISHED v0.1, Oct 21, 2026: https://github.com/ynpreet/hipaa-pipeline-framework
  (public, main, commit eb293dfebcf1ba8c5e6d99f48ee9ffe541aa6e12, author
  Preet Mehta <preetmehta1995@gmail.com>). Repo created via browser
  (connector create failed 403), files pushed via connector and verified
  on GitHub. Generated demo outputs and __pycache__ are NOT in the repo.
- Next steps: PyPI packaging, README quickstart (done in-repo), adoption
  evidence tracking from day one.
- Oct 21, 2026 build block: stdlib test suite added
  (tests/test_framework.py, 9 tests, all passing) covering hash,
  identifier stripping, all quality gates, and audit logging; demo
  re-verified same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; governed output contains no raw member IDs or
  patient names).
- Oct 21, 2026 build block (10:30 AM run): secure-default pipeline
  config module (hipaa_pipeline_framework/config.py) — encryption at
  rest, audit on, quarantine on failure, no PHI in logs, with
  validation refusing insecure overrides; 3 new tests (suite now 12,
  all passing); README + PLAN updated. Demo re-verified same run
  (numbers below, unchanged).
- Oct 21, 2026 build block (11:00 AM run): pipeline orchestrator
  (hipaa_pipeline_framework/pipeline.py, `run_pipeline`) — fail-closed
  on insecure configs, runs records through the quality gates,
  quarantines failures with reasons, writes one audit entry per
  record when given an AuditLog; 3 new tests (suite now 15, all
  passing); README + PLAN updated. Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged).
- Oct 21, 2026 build block (11:30 AM run): timestamped audit trail
  (hipaa_pipeline_framework/audit.py) — every entry now carries a UTC
  timestamp, and AuditLog.entries() reads the trail back in order
  ([] before any entry exists); 1 new test (suite now 16, all
  passing); README + PLAN updated. Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged:
  missing_required_field 3557, unparseable_date 3198,
  invalid_amount 1646, duplicate 10; runtime 0.486s).
- Oct 21, 2026 build block (12:00 PM run): run_pipeline result counts
  (`governed_count`, `quarantined_count` alongside `records_in`, so
  callers need not recompute them); 1 new test (suite now 17, all
  passing); README + PLAN updated. Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.726s).
- Oct 21, 2026 build block (12:30 PM run): demo now runs through the
  `run_pipeline` orchestrator instead of hand-rolling the same loop
  (examples/run_demo.py) — the orchestrator is now dogfooded by its
  own demo; outputs byte-identical to the pre-refactor run (governed
  and quarantine CSV SHA-256s unchanged, audit 1,589 governed +
  8,411 quarantined entries); README test count corrected to 17.
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.362s).
- Oct 21, 2026 build block (1:30 PM run): audit-trail summary
  (`AuditLog.summary()` in hipaa_pipeline_framework/audit.py) —
  totals the trail by action and by quarantine reason, all zeros
  for an empty/missing trail; 1 new test (suite now 18, all
  passing); README + PLAN updated. Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.894s; audit summary matches the pipeline counts).
- Oct 21, 2026 build block (2:00 PM run): CSV I/O module
  (hipaa_pipeline_framework/io.py) — `read_claims_csv` feeds raw
  claims rows into run_pipeline, `write_governed_csv` writes only
  the fixed de-identified columns and drops any raw identifier
  that slipped into a governed record dict; 3 new tests (suite
  now 21, all passing); README + PLAN updated. Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.755s; audit 1,589 governed + 8,411
  quarantined entries; governed CSV has no raw member IDs).
- Oct 21, 2026 build block (2:30 PM run): de-identified quarantine
  CSV (`write_quarantine_csv` in hipaa_pipeline_framework/io.py) —
  quarantine reports now write member hash + reason per row,
  dropping patient names and raw member IDs (the demo previously
  wrote raw member IDs into quarantine.csv); demo now dogfoods
  both io writers; 2 new tests (suite now 23, all passing);
  README + PLAN updated. Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.558s; audit 1,589 governed + 8,411 quarantined entries;
  quarantine.csv verified: zero raw member IDs, zero patient
  names).
- Oct 21, 2026 build block (3:00 PM run): run summary
  (`summarize_run` in hipaa_pipeline_framework/pipeline.py) —
  turns a run_pipeline result into a plain dict (records_in,
  governed_count, quarantined_count, quarantine rate, per-reason
  tallies) with no record data, safe to log or report; rate is
  0.0 for an empty run; exported from the package; 1 new test
  (suite now 24, all passing); README + PLAN updated. Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.607s; governed and
  quarantine CSVs byte-identical to pre-run outputs; audit
  summary matches the pipeline counts).
- Oct 21, 2026 build block (3:30 PM run): audit-trail CSV export
  (`write_audit_csv` in hipaa_pipeline_framework/io.py) —
  exports an AuditLog's trail under fixed audit columns for
  spreadsheet reviewers; trail stores only hashes and "redacted"
  markers, so the export carries no raw identifiers; empty or
  missing trail still writes the header; exported from the
  package; demo now dogfoods it as audit.csv; 2 new tests
  (suite now 26, all passing); README + PLAN updated. Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.699s; governed and
  quarantine CSVs byte-identical to pre-run outputs; audit.csv
  10,001 lines — header + 10,000 entries — zero raw member IDs,
  zero patient names).
- Oct 21, 2026 build block (4:00 PM run): command-line entry point
  (`hipaa_pipeline_framework/__main__.py`) — `python3 -m
  hipaa_pipeline_framework input.csv --governed … --quarantine …
  --audit … [--audit-csv …]` runs any claims CSV through
  run_pipeline under the secure defaults (fail closed) and prints
  only the run summary; missing input exits 2 with an error, never
  a traceback; 2 new tests (suite now 28, all passing); CLI
  smoke-tested on the 10,000-row synthetic CSV (same demo numbers:
  1,589 governed, 8,411 quarantined, reasons unchanged; zero raw
  member IDs in all three outputs). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.993s).
- Oct 21, 2026 build block (10:05 PM run): run-summary JSON
  export (`write_summary_json` in hipaa_pipeline_framework/io.py)
  — writes a summarize_run dict to sorted, diff-friendly JSON
  (counts, quarantine rate, per-reason tallies, no record data),
  exported from the package; demo now dogfoods it as
  summary.json; 2 new tests (suite now 30, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.575s; governed and
  quarantine CSVs byte-identical to pre-run outputs; audit.csv
  10,001 lines, governed 1,589 + quarantined 8,411; summary.json
  matches the pipeline counts, quarantine rate 0.8411, zero raw
  member IDs).
- Oct 22, 2026 build block (4:05 AM run): CLI `--summary-json`
  flag (hipaa_pipeline_framework/__main__.py) — the command line
  now writes the run summary to JSON via write_summary_json, so
  the summary export is reachable without writing Python; 2 new
  tests (suite now 32, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.576s; audit.csv 10,001 lines; zero raw
  member IDs, zero patient names in all outputs).
- Oct 22, 2026 build block (10:05 AM run): CSV header validation
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a claims
  CSV missing any REQUIRED_COLUMNS (member_id, service_date,
  claim_amount) raises ValueError naming the missing columns
  instead of silently quarantining every row as
  missing_required_field; the CLI turns that into exit 2 with no
  outputs written; empty files raise the same way. 3 new tests
  (suite now 35, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.754s; audit.csv 10,001 lines; zero raw
  member IDs, zero patient names in all outputs).
- Oct 22, 2026 build block (4:05 PM run): CLI output parent
  directories (hipaa_pipeline_framework/__main__.py) — the CLI
  creates missing parent directories for all its outputs before
  the run starts, so nested output paths work without a prior
  mkdir; an unwritable output path exits 2 with an error line,
  never a traceback. 2 new tests (suite now 37, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.775s; audit.csv
  10,001 lines; governed and quarantine CSVs byte-identical to
  pre-run outputs; zero raw member IDs, zero patient names in
  all outputs; CLI smoke-tested into fresh nested output
  directories with the same numbers).
- Oct 22, 2026 build block (10:05 PM run): CSV input tolerance
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a claims
  CSV with a UTF-8 byte-order mark and whitespace around headers
  and values now reads cleanly (BOM stripped via utf-8-sig,
  headers and values trimmed) instead of failing a quality gate,
  while a padded header still missing a required column raises
  ValueError naming that column; 2 new tests (suite now 39, all
  passing). Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 1.029s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a BOM-marked,
  padded 2-row CSV: 1 governed, 1 quarantined).
- Oct 28, 2026 build block (4:05 AM run): weekday-prefixed
  compact dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  with a weekday label in front of a compact date
  ("Sunday, 20260315" or "Mon, 20260316", the way
  email-style timestamps write dates) now has the weekday
  label stripped on read and normalizes to ISO form
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date, while an impossible weekday-prefixed
  compact date ("Monday, 20260230") or a bogus weekday label
  ("Funday, 20260315") is left untouched so the gates
  quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite
  now 81, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.675s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a
  weekday-prefixed-compact-date 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Oct 28, 2026 build block (10:05 AM run): weekday-prefixed
  numeric hyphen dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  with a weekday label in front of a numeric hyphen date
  ("Sunday, 03-15-2026" or "Mon, 15-03-2026", the way
  email-style timestamps write dates) now has the weekday
  label stripped on read and normalizes to ISO form
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date, with the same US-first order ("Tues,
  03-04-2026" still reads as 2026-03-04), while an impossible
  weekday-prefixed numeric hyphen date ("Monday, 02-30-2026")
  or a bogus weekday label ("Funday, 03-15-2026") is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 83, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 1.080s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a
  weekday-prefixed-numeric-hyphen-date 2-row CSV: 2 in,
  1 governed, 1 quarantined).
- Oct 28, 2026 build block (4:05 PM run): weekday-prefixed
  underscore-separated dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  with a weekday label in front of an underscore-separated
  date ("Sunday, 2026_03_15" or "Mon, 2026_03_16", the way
  email-style timestamps write dates) now has the weekday
  label stripped on read and normalizes to ISO form
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date, while an impossible weekday-prefixed
  underscore date ("Monday, 2026_02_30") or a bogus weekday
  label ("Funday, 2026_03_15") is left untouched so the
  gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 85, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 1.016s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a
  weekday-prefixed-underscore-date 2-row CSV: 2 in,
  1 governed, 1 quarantined).
- Oct 28, 2026 build block (10:05 PM run): dot-separated
  datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  as a dot-separated date carrying a time stamp
  ("2026.03.15 10:30:00" or "2026.03.15T09:00:00", the way
  some exports write dot dates with a time stamp) now
  normalizes to its date part (YYYY-MM-DD) on read and
  governs instead of quarantining as unparseable_date,
  while an impossible dot datetime ("2026.02.30 10:00:00")
  or a garbage time part is left untouched so the gates
  quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite
  now 87, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.775s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a
  dot-separated-datetime 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Oct 29, 2026 build block (10:05 AM run):
  timezone-suffixed month-name datetimes (read_claims_csv
  in hipaa_pipeline_framework/io.py) — a service_date
  written as a month-name datetime carrying a timezone
  suffix ("Mar 15, 2026 10:30:00Z",
  "15 Mar 2026T09:00:00-04:00", or a weekday-prefixed
  "Sunday, Mar 15, 2026 10:30:00+05:00", the way exports
  write month-name datetimes with a zone) now has the
  suffix stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date, while an impossible timezone-suffixed
  month-name datetime ("Feb 30, 2026 10:00:00Z") or a
  malformed suffix ("Mar 15, 2026 10:30:00+99:99") is left
  untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized
  value; 2 new tests (suite now 91, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.965s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001
  lines; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a timezone-suffixed
  month-name-datetime 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Oct 29, 2026 build block (4:05 AM run): month-name
  datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  as a month-name date carrying a time stamp
  ("Mar 15, 2026 10:30:00", "15 Mar 2026T09:00:00", or a
  hyphenated month-name datetime "17-Mar-2026 10:30:00",
  the way some exports write month-name dates with a time
  stamp) now normalizes to its date part (YYYY-MM-DD) on
  read and governs instead of quarantining as
  unparseable_date, including weekday-prefixed forms
  ("Sunday, Mar 15, 2026 10:30:00"), while an impossible
  month-name datetime ("Feb 30, 2026 10:00:00") or a
  garbage time part is left untouched so the gates
  quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite
  now 89, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.742s; governed, quarantine, and
  summary.json outputs stable across a repeat run;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a
  month-name-datetime 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Oct 27, 2026 build block (10:05 PM run): weekday-prefixed
  dot-separated dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  with a weekday label in front of a dot-separated date
  ("Sunday, 2026.03.15" or "Mon, 2026.03.16", the way
  email-style timestamps write dates) now has the weekday
  label stripped on read and normalizes to ISO form
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date, while an impossible weekday-prefixed
  dot date ("Monday, 2026.02.30") or a bogus weekday label
  ("Funday, 2026.03.15") is left untouched so the gates
  quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite
  now 79, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.546s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a
  weekday-prefixed-dot-date 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Oct 27, 2026 build block (4:05 PM run): weekday-prefixed
  slash dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  with a weekday label in front of a slash date or slash
  datetime ("Sunday, 03/15/2026", "Mon, 15/03/2026", or
  "Tues, 03/16/2026 10:30:00", the way email-style
  timestamps write dates) now has the weekday label
  stripped on read and normalizes to ISO form (YYYY-MM-DD)
  and governs instead of quarantining as unparseable_date,
  with the same US-first order ("Sun, 03/04/2026" still
  reads as 2026-03-04), while an impossible weekday-
  prefixed slash date ("Monday, 02/30/2026") or a bogus
  weekday label ("Funday, 03/15/2026") is left untouched
  so the gates quarantine it normally; the quality gates
  stay strict and see only the normalized value; 2 new
  tests (suite now 77, all passing). Demo re-verified same
  run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.567s; governed, quarantine,
  and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  weekday-prefixed-slash-date 2-row CSV: 2 in, 1 governed,
  1 quarantined). This push also carries the Oct 27 10:05
  AM run's PLAN.md update (weekday-prefixed ISO dates),
  whose push had stalled on a stuck connector write.
- Oct 27, 2026 build block (10:05 AM run): weekday-prefixed
  ISO dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  with a weekday label in front of an ISO date or datetime
  ("Sunday, 2026-03-15", "Mon, 2026-03-16", or
  "Tues, 2026-03-17 10:30:00", the way email-style
  timestamps write dates) now has the weekday label
  stripped on read and normalizes to ISO form (YYYY-MM-DD)
  and governs instead of quarantining as unparseable_date;
  the weekday itself is not validated against the calendar
  date, while an impossible weekday-prefixed ISO date
  ("Monday, 2026-02-30") or a bogus weekday label
  ("Funday, 2026-03-15") is left untouched so the gates
  quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite
  now 75, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.449s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a weekday-
  prefixed-ISO-date 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Oct 27, 2026 build block (4:05 AM run): weekday-prefixed
  month-name dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  with a weekday label in front of a month-name date
  ("Sunday, March 15, 2026", "Mon, 16 Mar 2026", or a
  weekday-prefixed ordinal date "Sunday, March 15th, 2026",
  the way human-readable exports and email-style
  timestamps write dates) now has the weekday label
  stripped on read and normalizes to ISO form (YYYY-MM-DD)
  and governs instead of quarantining as unparseable_date;
  the weekday itself is not validated against the calendar
  date (it is a label, not the date), while an impossible
  weekday-prefixed date ("Monday, Feb 30, 2026") or a bogus
  weekday label ("Funday, March 15, 2026") is left untouched
  so the gates quarantine it normally; the quality gates
  stay strict and see only the normalized value; 2 new
  tests (suite now 73, all passing). Demo re-verified same
  run (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.586s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a weekday-
  prefixed-date 2-row CSV: 2 in, 1 governed, 1 quarantined).
- Oct 26, 2026 build block (10:05 PM run): ordinal month-name
  dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  with an ordinal day suffix ("March 15th, 2026" or "15th Mar
  2026", the way human-written exports spell the day) now
  normalizes to ISO form (YYYY-MM-DD) on read and governs
  instead of quarantining as unparseable_date, while an
  impossible ordinal date ("Feb 30th, 2026") is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 71, all passing). Demo re-verified same
  run (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.676s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on an ordinal-
  date 2-row CSV: 2 in, 1 governed, 1 quarantined).
- Oct 26, 2026 build block (4:05 PM run): slash datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  in slash form carrying a time stamp ("03/15/2026 10:30:00"
  or "03/15/2026T09:00:00", the way spreadsheet exports
  write slash datetimes) now normalizes to its date part
  (YYYY-MM-DD) on read and governs instead of quarantining
  as unparseable_date, with the same US-first order
  ("15/03/2026T09:00:00" governs as 2026-03-15), while an
  impossible slash datetime ("02/30/2026 10:00:00") is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 69, all passing). Demo re-verified same
  run (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.434s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a slash-
  datetime 2-row CSV: 2 in, 1 governed, 1 quarantined).
- Oct 26, 2026 build block (10:05 AM run): underscore-separated
  dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written in
  underscore-separated form (YYYY_MM_DD, the way some exports
  and file-naming conventions write dates) now normalizes to
  ISO form (YYYY-MM-DD) on read and governs instead of
  quarantining as unparseable_date, while an impossible
  underscore-separated date ("2026_02_30") is left untouched
  so the gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 67, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.391s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on an underscore-
  separated-date 2-row CSV: 2 in, 1 governed, 1 quarantined).
- Oct 26, 2026 build block (4:05 AM run): numeric hyphen
  dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  in numeric hyphen form ("03-15-2026", the way some
  exports write the US date with hyphens instead of
  slashes) now normalizes to ISO form (YYYY-MM-DD) on read
  and governs instead of quarantining as unparseable_date,
  with the US form keeping priority ("03-04-2026" still
  reads as 2026-03-04, while an unambiguous day-first form
  "15-03-2026" governs as 2026-03-15), while an impossible
  numeric hyphen date ("02-30-2026") is left untouched so
  the gates quarantine it normally; an already-ISO date is
  not touched by this form, and the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 65, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.639s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a numeric-
  hyphen 2-row CSV: 2 in, 1 governed, 1 quarantined).
- Oct 25, 2026 build block (10:05 PM run): hyphenated
  month-name dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  in hyphenated month-name form ("15-Mar-2026" or
  "Mar-15-2026", abbreviated or full month name, the way
  some exports write dates without spaces) now normalizes
  to ISO form (YYYY-MM-DD) on read and governs instead of
  quarantining as unparseable_date, while an impossible
  hyphenated month-name date ("30-Feb-2026") is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 63, all passing). Demo re-verified same
  run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.789s; governed, quarantine,
  and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  hyphenated month-name 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Oct 25, 2026 build block (4:05 PM run): compact dates
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written in compact form (YYYYMMDD, the basic
  ISO 8601 form, another export convention) now normalizes
  to ISO form (YYYY-MM-DD) on read and governs instead of
  quarantining as unparseable_date, while an impossible
  compact date ("20260230") is left untouched so the gates
  quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  61, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.634s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv
  10,001 lines; zero raw member IDs, zero patient names in
  all outputs; CLI smoke-tested on a compact-date 2-row
  CSV: 2 in, 1 governed, 1 quarantined).
- Oct 25, 2026 build block (10:05 AM run): day-first slash
  dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  DD/MM/YYYY (the non-US healthcare-export convention) now
  normalizes to ISO form (YYYY-MM-DD) on read and governs
  instead of quarantining as unparseable_date, but only when
  it is unambiguous: the US MM/DD/YYYY form is tried first, so
  "03/04/2026" still reads as 2026-03-04, while "15/03/2026"
  governs as 2026-03-15; an impossible day-first date
  ("32/03/2026" or "15/13/2026") is left untouched so the
  gates quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  59, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.684s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a day-first slash-date 2-row
  CSV: 2 in, 1 governed, 1 quarantined).
- Oct 25, 2026 build block (4:05 AM run): month-name dates
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  with a month name ("Mar 15, 2026" or "15 Mar 2026",
  abbreviated or full month name, another export convention)
  now normalizes to ISO form (YYYY-MM-DD) on read and governs
  instead of quarantining as unparseable_date, while an
  impossible month-name date ("Feb 30, 2026") or an unknown
  month name is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 57, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.629s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  month-name-date 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Oct 24, 2026 build block (10:05 PM run): dot-separated
  dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  YYYY.MM.DD (another export convention) now normalizes to ISO
  form (YYYY-MM-DD) on read and governs instead of quarantining
  as unparseable_date, while an impossible dot-separated date
  ("2026.02.30") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 55, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.533s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  dot-separated-date 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Oct 24, 2026 build block (4:05 PM run): timezone-suffixed
  datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date carrying a
  timezone suffix (a trailing "Z" for UTC, or a numeric offset
  such as "+05:30" or "-0500", the way API and EHR exports write
  timestamps) now has that suffix stripped before parsing and
  normalizes to its date part (YYYY-MM-DD) on read and governs
  instead of quarantining as unparseable_date, while an impossible
  date with a valid suffix ("2026-02-30T09:00:00Z") or a
  malformed offset ("+99:99") is left untouched so the gates
  quarantine it normally; the offset is not converted (the gate
  needs the service date as written, not a shifted one), and the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 53, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.517s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a timezone-suffixed
  2-row CSV: 2 in, 1 governed, 1 quarantined).
- Oct 24, 2026 build block (10:05 AM run): year-first slash
  dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  YYYY/MM/DD (another export convention) now normalizes to ISO
  form (YYYY-MM-DD) on read and governs instead of quarantining
  as unparseable_date, while an impossible year-first date
  ("2026/02/30") is left untouched so the gates quarantine it
  normally; the MM/DD/YYYY form keeps priority, and the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 51, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.628s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a year-first
  slash-date 2-row CSV: 2 in, 1 governed, 1 quarantined).
- Oct 24, 2026 build block (4:05 AM run): datetime-stamped
  service dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date carrying a
  time stamp (space- or "T"-separated, e.g. "2026-03-15 10:30:00"
  or "2026-03-15T09:00:00", the way spreadsheet exports write
  datetimes) now normalizes to its date part (YYYY-MM-DD) on
  read and governs instead of quarantining as unparseable_date,
  while an impossible datetime ("2026-02-30 10:00:00") or a
  garbage time part is left untouched so the gates quarantine
  it normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 49, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.524s; governed,
  quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested on
  a datetime-stamped 2-row CSV: 2 in, 1 governed, 1 quarantined).
- Oct 23, 2026 build block (10:05 PM run): case-insensitive CSV
  headers (read_claims_csv in hipaa_pipeline_framework/io.py) —
  headers are now matched without regard to letter case, so an
  export headed "Member_ID,SERVICE_DATE,Claim_Amount" reads as
  member_id, service_date, claim_amount and governs instead of
  failing closed as missing columns, while a mixed-case header
  still missing a required column raises ValueError naming that
  column; 2 new tests (suite now 47, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 1.546s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  mixed-case-header 2-row CSV: 2 in, 1 governed, 1 quarantined).
- Oct 23, 2026 build block (4:05 PM run): US slash-date
  normalization (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  MM/DD/YYYY (the US healthcare-export convention) now
  normalizes to ISO form (YYYY-MM-DD) on read and governs
  instead of quarantining as unparseable_date, while a slash
  date that is not a real calendar date ("02/30/2026") is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 45, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.735s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a slash-date
  2-row CSV: 2 in, 1 governed, 1 quarantined).
- Oct 23, 2026 build block (10:05 AM run): currency-formatted
  amounts (read_claims_csv in hipaa_pipeline_framework/io.py) —
  a claim_amount written as "$1,200.50" now reads as 1200.50 and
  governs instead of quarantining as invalid_amount, while
  "$abc" still quarantines normally; the quality gates stay
  strict and see only the stripped value; 2 new tests (suite
  now 43, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.387s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  currency-formatted 2-row CSV: 2 in, 1 governed, 1 quarantined).
- Oct 23, 2026 build block (4:05 AM run): blank-row skipping
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  commas-only line or whitespace-only line in a claims CSV is
  now skipped outright instead of inflating the quarantine tally
  as missing_required_field, while a partially filled row still
  quarantines normally; 2 new tests (suite now 41, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.488s; governed
  1,590 lines, quarantine 8,412 lines, audit.csv 10,001 lines;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a blank-row 2-row CSV: 2 in, 2 governed,
  0 quarantined).

- Oct 29, 2026 build block (4:05 PM run):
  timezone-suffixed slash datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  as a slash date carrying a time stamp and a timezone
  suffix ("03/15/2026 10:30:00Z",
  "03/15/2026T09:00:00-04:00", or a weekday-prefixed
  "Sunday, 03/16/2026 10:30:00+05:30", the way API and EHR
  exports write slash datetimes with a zone) now has the
  suffix stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date, with the same US-first order
  ("15/03/2026 10:30:00Z" governs as 2026-03-15), while an
  impossible timezone-suffixed slash datetime
  ("02/30/2026 10:00:00Z") or a malformed suffix
  ("03/15/2026 10:30:00+99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 93, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.583s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a
  timezone-suffixed slash-datetime 2-row CSV: 2 in,
  1 governed, 1 quarantined).

- Oct 29, 2026 build block (10:05 PM run):
  timezone-suffixed dot datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  as a dot-separated date carrying a time stamp and a
  timezone suffix ("2026.03.15 10:30:00Z",
  "2026.03.15T09:00:00-04:00", or a weekday-prefixed
  "Sunday, 2026.03.17 10:30:00+05:30", the way API and EHR
  exports write dot datetimes with a zone) now has the
  suffix stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date, while an impossible timezone-suffixed
  dot datetime ("2026.02.30 10:00:00Z") or a malformed
  suffix ("2026.03.15 10:30:00+99:99") is left untouched
  so the gates quarantine it normally; the quality gates
  stay strict and see only the normalized value; 2 new
  tests (suite now 95, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.683s; governed, quarantine,
  and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on
  a timezone-suffixed dot-datetime 2-row CSV: 2 in,
  1 governed, 1 quarantined).

- Oct 30, 2026 build block (4:05 AM run):
  timezone-suffixed compact datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  as a compact date carrying a time stamp and a timezone
  suffix ("20260315 10:30:00Z",
  "20260315T09:00:00-04:00", or a weekday-prefixed
  "Sunday, 20260316 10:30:00+05:30", the way API and EHR
  exports write compact datetimes with a zone) now has the
  suffix stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date, while an impossible timezone-suffixed
  compact datetime ("20260230 10:00:00Z") or a malformed
  suffix ("20260315 10:30:00+99:99") is left untouched so
  the gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 97, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.635s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a
  timezone-suffixed compact-datetime 2-row CSV: 2 in,
  1 governed, 1 quarantined).

- Oct 30, 2026 build block (10:05 AM run):
  timezone-suffixed underscore datetimes (read_claims_csv
  in hipaa_pipeline_framework/io.py) — a service_date
  written as an underscore-separated date carrying a time
  stamp and a timezone suffix ("2026_03_15 10:30:00Z",
  "2026_03_15T09:00:00-04:00", or a weekday-prefixed
  "Sunday, 2026_03_16 10:30:00+05:30", the way API and EHR
  exports write underscore datetimes with a zone) now has
  the suffix stripped on read and normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining
  as unparseable_date, as does a plain underscore datetime
  without a suffix ("2026_03_19 10:30:00"); while an
  impossible timezone-suffixed underscore datetime
  ("2026_02_30 10:00:00Z") or a malformed suffix
  ("2026_03_15 10:30:00+99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 99, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.390s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a
  timezone-suffixed underscore-datetime 2-row CSV: 2 in,
  1 governed, 1 quarantined).

- Oct 30, 2026 build block (4:05 PM run):
  timezone-suffixed numeric hyphen datetimes (read_claims_csv
  in hipaa_pipeline_framework/io.py) — a service_date written
  as a numeric hyphen date carrying a time stamp and a
  timezone suffix ("03-15-2026 10:30:00Z",
  "15-03-2026T09:00:00-04:00", or a weekday-prefixed
  "Sunday, 03-16-2026 10:30:00+05:30", the way API and EHR
  exports write hyphen datetimes with a zone) now has the
  suffix stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date, with the same US-first order
  ("03-04-2026 10:30:00Z" governs as 2026-03-04), as does a
  plain numeric hyphen datetime without a suffix
  ("03-19-2026 10:30:00"); while an impossible
  timezone-suffixed numeric hyphen datetime
  ("02-30-2026 10:00:00Z") or a malformed suffix
  ("03-15-2026 10:30:00+99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 101, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 1.013s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a
  timezone-suffixed numeric-hyphen-datetime 2-row CSV: 2 in,
  1 governed, 1 quarantined).

- Oct 30, 2026 build block (10:05 PM run):
  fractional-second numeric hyphen datetimes (read_claims_csv
  in hipaa_pipeline_framework/io.py) — a service_date written
  as a numeric hyphen datetime carrying fractional seconds
  ("03-15-2026 10:30:00.123Z",
  "15-03-2026T09:00:00.5-04:00", or a weekday-prefixed
  "Sunday, 03-16-2026 10:30:00.123456+05:30", the way
  high-resolution API and EHR exports write hyphen datetimes)
  now normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date, with the same
  US-first order ("03-04-2026T08:00:00.25Z" governs as
  2026-03-04), as does a plain fractional-second hyphen
  datetime without a suffix ("03-18-2026 10:30:00.999");
  while an impossible fractional-second hyphen datetime
  ("02-30-2026 10:00:00.123Z") or a malformed suffix
  ("03-15-2026 10:30:00.123+99:99") is left untouched so the
  gates quarantine it normally. The fix also narrowed the
  dot-separated branch to year-first dot dates only, so a
  fractional second in another family no longer gets claimed
  by the dot branch and left unparseable — ISO fractional
  datetimes ("2026-03-15T09:00:00.123Z") now govern through
  the generic datetime branch as a side effect, verified, not
  claimed as a separate feature; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 103, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.989s; governed and quarantine outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  differing only in its timestamp column; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested
  on a fractional-second numeric-hyphen-datetime 2-row CSV:
  2 in, 1 governed, 1 quarantined).

- Oct 31, 2026 build block (4:05 AM run):
  fractional-second compact datetimes (read_claims_csv
  in hipaa_pipeline_framework/io.py) — a service_date written
  as a compact datetime carrying fractional seconds
  ("20260315 10:30:00.123Z",
  "20260315T09:00:00.5-04:00", or a weekday-prefixed
  "Sunday, 20260316 10:30:00.123456+05:30", the way
  high-resolution API and EHR exports write compact
  datetimes) now normalizes to its date part (YYYY-MM-DD)
  and governs instead of quarantining as unparseable_date,
  as does a plain fractional-second compact datetime
  without a suffix ("20260315 10:30:00.999"); while an
  impossible fractional-second compact datetime
  ("20260230 10:00:00.123Z") or a malformed suffix
  ("20260315 10:30:00.123+99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 105, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.457s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, differing only in its timestamp
  column; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a fractional-second
  compact-datetime 2-row CSV: 2 in, 1 governed,
  1 quarantined).

- Oct 31, 2026 build block (10:05 AM run):
  fractional-second underscore datetimes (read_claims_csv
  in hipaa_pipeline_framework/io.py) — a service_date written
  as an underscore datetime carrying fractional seconds
  ("2026_03_15 10:30:00.123Z",
  "2026_03_15T09:00:00.5-04:00", or a weekday-prefixed
  "Sunday, 2026_03_16 10:30:00.123456+05:30", the way
  high-resolution API and EHR exports write underscore
  datetimes) now normalizes to its date part (YYYY-MM-DD)
  and governs instead of quarantining as unparseable_date,
  as does a plain fractional-second underscore datetime
  without a suffix ("2026_03_15 10:30:00.999"); while an
  impossible fractional-second underscore datetime
  ("2026_02_30 10:00:00.123Z") or a malformed suffix
  ("2026_03_15 10:30:00.123+99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 107, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.477s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, differing only in its timestamp
  column; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a fractional-second
  underscore-datetime 2-row CSV: 2 in, 1 governed,
  1 quarantined).

- Oct 31, 2026 build block (4:05 PM run):
  fractional-second month-name datetimes (read_claims_csv
  in hipaa_pipeline_framework/io.py) — a service_date written
  as a month-name datetime carrying fractional seconds
  ("Mar 15, 2026 10:30:00.123Z",
  "15 Mar 2026T09:00:00.5-04:00", or a weekday-prefixed
  "Sunday, March 16, 2026 10:30:00.123456+05:30", the way
  high-resolution exports write month-name datetimes) now
  normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date, as does a
  plain fractional-second month-name datetime without a
  suffix ("Mar 18, 2026 10:30:00.999") and a hyphenated
  month-name fractional datetime ("15-Mar-2026
  08:00:00.25Z"); while an impossible fractional-second
  month-name datetime ("Feb 30, 2026 10:00:00.123Z") or a
  malformed suffix ("Mar 15, 2026 10:30:00.123+99:99") is
  left untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized
  value; 2 new tests (suite now 109, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.453s; governed,
  quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines and audit.jsonl
  differing only in their timestamp columns; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested
  on a fractional-second month-name-datetime 2-row CSV: 2
  in, 1 governed, 1 quarantined).

- Oct 31, 2026 build block (10:05 PM run):
  fractional-second slash datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  as a slash datetime carrying fractional seconds
  ("03/15/2026 10:30:00.123Z",
  "15/03/2026T09:00:00.5-04:00", or a weekday-prefixed
  "Sunday, 03/16/2026 10:30:00.123456+05:30", the way
  high-resolution API and EHR exports write slash
  datetimes) now normalizes to its date part (YYYY-MM-DD)
  and governs instead of quarantining as unparseable_date,
  with the same US-first order ("16/03/2026
  10:30:00.123Z" governs as 2026-03-16), as does a plain
  fractional-second slash datetime without a suffix
  ("03/18/2026 10:30:00.999") and a year-first fractional
  slash datetime ("2026/03/15 08:00:00.25Z"); the US
  fractional form already governed through the existing
  slash branch, and this block closes the day-first,
  year-first, and weekday-prefixed fractional gaps; while
  an impossible fractional-second slash datetime
  ("02/30/2026 10:00:00.123Z") or a malformed suffix
  ("03/15/2026 10:30:00.123+99:99") is left untouched so
  the gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 111, all passing). This push also carries the
  Oct 31 4:05 PM run's fractional-second month-name
  datetime block (suite 109), which had not been pushed
  before — remote head before this push was still the
  107-test commit 5384cee5. Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.432s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, differing only in its timestamp
  column; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a fractional-second
  slash-datetime 2-row CSV: 2 in, 1 governed,
  1 quarantined).

- Nov 1, 2026 build block (3:05 AM run):
  T-separated hyphenated month-name datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a hyphenated month-name datetime
  with a T separator ("15-Mar-2026T09:00:00" or
  "Mar-15-2026T09:00:00.123Z", the way exports write
  hyphenated month-name datetimes with a T separator) now
  normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date, with the same
  timezone-suffix stripping ("Mar-15-2026T09:00:00Z",
  "15-Mar-2026T09:00:00.5-04:00") and fractional-second
  handling, including weekday-prefixed ("Sunday,
  16-Mar-2026T09:00:00.123Z") and full-month ("March-15-2026T09:00:00")
  forms; the space-separated hyphenated datetimes already
  governed, this block closes the T-separated gap; while an
  impossible T-separated hyphenated month-name datetime
  ("30-Feb-2026T10:00:00.123Z") or a malformed suffix
  ("Mar-15-2026T10:30:00.123+99:99") is left untouched so
  the gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 113, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.450s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a
  T-separated hyphenated month-name-datetime 2-row CSV: 2
  in, 1 governed, 1 quarantined).

- Nov 1, 2026 build block (9:05 AM run):
  AM/PM month-name datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  as a month-name datetime on a 12-hour clock
  ("Mar 15, 2026 10:30:00 AM", "15 Mar 2026 02:30 PM", or a
  fractional-second "March 15, 2026 10:30:00.123 AM", the way
  exports write month-name datetimes with an AM/PM marker)
  now has the marker dropped on read and normalizes to its
  date part (YYYY-MM-DD) and governs instead of quarantining
  as unparseable_date, with the same marker handling for
  weekday-prefixed ("Sunday, Mar 16, 2026 09:00:00 pm"),
  hyphenated ("15-Mar-2026 10:30:00 AM"), and ordinal
  ("Mar 15th, 2026 2:30pm", spaced or attached marker)
  forms, since the marker is stripped as a candidate before
  the ordinal and timezone steps run; while an impossible
  AM/PM datetime ("Feb 30, 2026 10:00:00 AM") or a
  malformed marker ("Mar 15, 2026 10:30:00 XM") is left
  untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized
  value; 2 new tests (suite now 115, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.405s; governed,
  quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines, differing only
  in its timestamp column; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on an
  AM/PM month-name-datetime 2-row CSV: 2 in, 1 governed,
  1 quarantined).

- Nov 1, 2026 build block (3:05 PM run):
  AM/PM slash datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a slash datetime on a 12-hour clock
  ("03/15/2026 10:30:00 AM", "15/03/2026 02:30 PM", or a
  fractional-second "03/15/2026 10:30:00.123 AM", the way
  exports write slash datetimes with an AM/PM marker)
  now has the marker dropped on read and normalizes to its
  date part (YYYY-MM-DD) and governs instead of quarantining
  as unparseable_date, with the same marker handling for
  year-first ("2026/03/15 10:30:00 AM"), weekday-prefixed
  ("Sunday, 03/16/2026 09:00:00 pm"), and attached-marker
  ("03/15/2026 2:30pm") forms, since the marker is stripped
  as a candidate before the slash datetime formats run; while
  an impossible AM/PM slash datetime ("02/30/2026 10:00:00
  AM") or a malformed marker ("03/15/2026 10:30:00 XM") is
  left untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized
  value; 2 new tests (suite now 117, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.457s; governed,
  quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested
  on an AM/PM slash-datetime 2-row CSV: 2 in, 1 governed,
  1 quarantined).

- Nov 1, 2026 build block (9:05 PM run):
  AM/PM dot datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a dot-separated datetime on a 12-hour clock
  ("2026.03.15 10:30:00 AM", "2026.03.15T09:00:00 PM", or a
  fractional-second "2026.03.15 10:30:00.123 AM", the way
  exports write dot datetimes with an AM/PM marker)
  now has the marker dropped on read and normalizes to its
  date part (YYYY-MM-DD) and governs instead of quarantining
  as unparseable_date, with the same marker handling for
  weekday-prefixed ("Sunday, 2026.03.16 09:00:00 pm") and
  attached-marker ("2026.03.15 2:30pm") forms, since the
  marker is stripped as a candidate before the dot datetime
  formats run; while an impossible AM/PM dot datetime
  ("2026.02.30 10:00:00 AM") or a malformed marker
  ("2026.03.15 10:30:00 XM") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 119,
  all passing; README count updated to 119, which also
  corrects the 115 figure left by the prior run). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.475s; governed,
  quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested
  on an AM/PM dot-datetime 2-row CSV: 2 in, 1 governed,
  1 quarantined).

- Nov 2, 2026 build block (3:05 AM run):
  AM/PM compact datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a compact datetime on a 12-hour clock
  ("20260315 10:30:00 AM", "20260315T09:00:00 PM", or a
  fractional-second "20260315 10:30:00.123 AM", the way
  exports write compact datetimes with an AM/PM marker)
  now has the marker dropped on read and normalizes to its
  date part (YYYY-MM-DD) and governs instead of quarantining
  as unparseable_date, with the same marker handling for
  weekday-prefixed ("Sunday, 20260316 09:00:00 pm") and
  attached-marker ("20260315 2:30pm") forms, since the
  marker is stripped as a candidate before the compact datetime
  formats run; while an impossible AM/PM compact datetime
  ("20260230 10:00:00 AM") or a malformed marker
  ("20260315 10:30:00 XM") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 121,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.465s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines;
  zero raw member IDs, zero patient names in all outputs;
  CLI smoke-tested on an AM/PM compact-datetime 2-row CSV:
  2 in, 1 governed, 1 quarantined).

- Nov 2, 2026 build block (9:05 AM run):
  AM/PM underscore datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an underscore datetime on a 12-hour clock
  ("2026_03_15 10:30:00 AM", "2026_03_15T09:00:00 PM", or a
  fractional-second "2026_03_15 10:30:00.123 AM", the way
  exports write underscore datetimes with an AM/PM marker)
  now has the marker dropped on read and normalizes to its
  date part (YYYY-MM-DD) and governs instead of quarantining
  as unparseable_date, with the same marker handling for
  weekday-prefixed ("Sunday, 2026_03_16 09:00:00 pm") and
  attached-marker ("2026_03_15 2:30pm") forms, since the
  marker is stripped as a candidate before the underscore
  datetime formats run; while an impossible AM/PM underscore
  datetime ("2026_02_30 10:00:00 AM") or a malformed marker
  ("2026_03_15 10:30:00 XM") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 123,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.459s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines;
  zero raw member IDs, zero patient names in all outputs;
  CLI smoke-tested on an AM/PM underscore-datetime 2-row CSV:
  2 in, 1 governed, 1 quarantined).

- Nov 2, 2026 build block (3:05 PM run):
  AM/PM numeric hyphen datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a numeric hyphen datetime on a 12-hour clock
  ("03-15-2026 10:30:00 AM", "15-03-2026T09:00:00 PM", or a
  fractional-second "03-15-2026 10:30:00.123 AM", the way
  exports write hyphen datetimes with an AM/PM marker)
  now has the marker dropped on read and normalizes to its
  date part (YYYY-MM-DD) and governs instead of quarantining
  as unparseable_date, with the same US-first order
  ("03-04-2026 10:30:00 AM" governs as 2026-03-04), and the
  same marker handling for weekday-prefixed
  ("Sunday, 03-16-2026 09:00:00 pm") and attached-marker
  ("03-15-2026 2:30pm") forms, since the marker is stripped
  before the hyphen datetime formats run; while an
  impossible AM/PM hyphen datetime ("02-30-2026 10:00:00
  AM") or a malformed marker ("03-15-2026 10:30:00 XM") is
  left untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized
  value; 2 new tests (suite now 125, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.438s; governed,
  quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested
  on an AM/PM numeric-hyphen-datetime 2-row CSV: 2 in,
  1 governed, 1 quarantined).

- Nov 3, 2026 build block (9:05 AM run):
  AM/PM timezone-suffixed ISO datetimes (read_claims_csv
  in hipaa_pipeline_framework/io.py) — a service_date written
  as an ISO datetime on a 12-hour clock carrying a timezone
  suffix AFTER the AM/PM marker ("2026-03-15 10:30:00 AM Z",
  "2026-03-15T09:00:00 PM -04:00", or a fractional-second
  "2026-03-15 10:30:00.123 AM +05:30", the way exports write
  zoned 12-hour timestamps) now has the suffix dropped first
  so the marker strips normally, then normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date, with the same handling for
  weekday-prefixed ("Sunday, 2026-03-16 09:00:00 pm Z")
  forms; the suffix-before-marker order ("2026-03-15
  10:30:00Z AM") already governed and still does; while an
  impossible AM/PM timezone-suffixed ISO datetime
  ("2026-02-30 10:00:00 AM Z") or a malformed suffix
  ("2026-03-15 10:30:00 AM +99:99") is left untouched so
  the gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 129, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.462s; audit.csv 10,001 lines; zero raw
  member IDs, zero patient names in all outputs; CLI
  smoke-tested on an AM/PM timezone-suffixed ISO-datetime
  2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 3, 2026 build block (3:05 AM run):
  AM/PM ISO datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ISO datetime on a 12-hour clock
  ("2026-03-15 10:30:00 AM", "2026-03-15T09:00:00 PM", or a
  fractional-second "2026-03-15 10:30:00.123 AM", the way
  exports write ISO datetimes with an AM/PM marker)
  now has the marker dropped on read and normalizes to its
  date part (YYYY-MM-DD) and governs instead of quarantining
  as unparseable_date, with the same marker handling for
  weekday-prefixed ("Sunday, 2026-03-16 09:00:00 pm") and
  attached-marker ("2026-03-15 2:30pm") forms, since the
  marker is stripped in the generic ISO-datetime branch
  before the ISO datetime formats run; while an
  impossible AM/PM ISO datetime ("2026-02-30 10:00:00 AM")
  or a malformed marker ("2026-03-15 10:30:00 XM") is
  left untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized
  value; 2 new tests (suite now 127, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.443s; governed,
  quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested
  on an AM/PM ISO-datetime 2-row CSV: 2 in,
  1 governed, 1 quarantined).

- Nov 3, 2026 build block (3:05 PM run):
  AM/PM timezone-suffixed slash datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  slash datetime on a 12-hour clock carrying a timezone suffix
  AFTER the AM/PM marker ("03/15/2026 10:30:00 AM Z",
  "03/15/2026T09:00:00 PM -04:00", or a fractional-second
  "03/15/2026 10:30:00.123 AM +05:30", the way exports write
  zoned 12-hour slash timestamps) now has the suffix dropped
  first so the marker strips normally, then normalizes to its
  date part (YYYY-MM-DD) and governs instead of quarantining
  as unparseable_date, with the same US-first order
  ("15/03/2026 10:30:00 AM Z" governs as 2026-03-15), and the
  same handling for weekday-prefixed
  ("Sunday, 03/16/2026 09:00:00 pm Z") forms; the
  suffix-before-marker order ("03/15/2026 10:30:00Z AM")
  already governed and still does; while an impossible
  AM/PM timezone-suffixed slash datetime
  ("02/30/2026 10:00:00 AM Z") or a malformed suffix
  ("03/15/2026 10:30:00 AM +99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 131, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.415s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on an AM/PM
  timezone-suffixed slash-datetime 2-row CSV: 2 in,
  1 governed, 1 quarantined).

- Nov 4, 2026 build block (3:05 AM run):
  AM/PM timezone-suffixed dot datetimes (read_claims_csv
  in hipaa_pipeline_framework/io.py) — a service_date written
  as a dot-separated datetime on a 12-hour clock carrying a
  timezone suffix AFTER the AM/PM marker ("2026.03.15
  10:30:00 AM Z", "2026.03.15T09:00:00 PM -04:00", or a
  fractional-second "2026.03.15 10:30:00.123 AM +05:30",
  the way exports write zoned 12-hour dot timestamps) now
  has the suffix dropped first so the marker strips
  normally, then normalizes to its date part (YYYY-MM-DD)
  and governs instead of quarantining as
  unparseable_date, with the same handling for
  weekday-prefixed ("Sunday, 2026.03.17 10:30:00 am
  +05:30") forms; the suffix-before-marker order
  ("2026.03.15 10:30:00Z AM") already governed and still
  does; while an impossible AM/PM timezone-suffixed dot
  datetime ("2026.02.30 10:00:00 AM Z") or a malformed
  suffix ("2026.03.15 10:30:00 AM +99:99") is left
  untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized
  value; 2 new tests (suite now 133, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.517s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001
  lines; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on an AM/PM
  timezone-suffixed dot-datetime 2-row CSV: 2 in,
  1 governed, 1 quarantined).

- Nov 4, 2026 build block (9:05 AM run):
  AM/PM timezone-suffixed compact datetimes (read_claims_csv
  in hipaa_pipeline_framework/io.py) — a service_date written
  as a compact datetime on a 12-hour clock carrying a
  timezone suffix AFTER the AM/PM marker ("20260315
  10:30:00 AM Z", "20260315T09:00:00 PM -04:00", or a
  fractional-second "20260315 10:30:00.123 AM +05:30",
  the way exports write zoned 12-hour compact timestamps) now
  has the suffix dropped first so the marker strips
  normally, then normalizes to its date part (YYYY-MM-DD)
  and governs instead of quarantining as
  unparseable_date, with the same handling for
  weekday-prefixed ("Sunday, 20260316 10:30:00 am
  +05:30") forms; the suffix-before-marker order
  ("20260315 10:30:00Z AM") governs too, via the suffix
  strip after the marker strip; while an impossible AM/PM
  timezone-suffixed compact datetime ("20260230 10:00:00
  AM Z") or a malformed suffix ("20260315 10:30:00 AM
  +99:99") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 135, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged;
  runtime 0.410s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv
  10,001 lines; zero raw member IDs, zero patient names in
  all outputs; CLI smoke-tested on an AM/PM
  timezone-suffixed compact-datetime 2-row CSV: 2 in,
  1 governed, 1 quarantined).

- Nov 4, 2026 build block (3:05 PM run):
  AM/PM timezone-suffixed underscore datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as an underscore datetime on a
  12-hour clock carrying a timezone suffix AFTER the AM/PM
  marker ("2026_03_15 10:30:00 AM Z",
  "2026_03_15T09:00:00 PM -04:00", or a fractional-second
  "2026_03_15 10:30:00.123 AM +05:30", the way exports write
  zoned 12-hour underscore timestamps) now has the suffix
  dropped first so the marker strips normally, then
  normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date, with the same
  handling for weekday-prefixed ("Sunday, 2026_03_16
  10:30:00 am +05:30") forms; the suffix-before-marker order
  ("2026_03_15 10:30:00Z AM") governs too, via the suffix
  strip after the marker strip; while an impossible AM/PM
  timezone-suffixed underscore datetime ("2026_02_30
  10:00:00 AM Z") or a malformed suffix ("2026_03_15
  10:30:00 AM +99:99") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 137,
  all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.444s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv
  10,001 lines; zero raw member IDs, zero patient names in
  all outputs; CLI smoke-tested on an AM/PM
  timezone-suffixed underscore-datetime 2-row CSV: 2 in,
  1 governed, 1 quarantined).

- Nov 4, 2026 build block (9:05 PM run):
  AM/PM timezone-suffixed numeric hyphen datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a numeric hyphen datetime on a
  12-hour clock carrying a timezone suffix ("03-15-2026
  10:30:00 AM Z", "15-03-2026T09:00:00 PM -04:00", or a
  weekday-prefixed "Sunday, 03-16-2026 10:30:00 am +05:30",
  the way exports write zoned 12-hour hyphen timestamps)
  now has the suffix trailing the marker dropped first so
  the marker strips normally, and normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining
  as unparseable_date, with the same US-first order and
  the same suffix-before-marker handling ("03-15-2026
  10:30:00Z AM" governs too); while an impossible AM/PM
  timezone-suffixed hyphen datetime ("02-30-2026 10:00:00
  AM Z") or a malformed suffix ("03-15-2026 10:30:00 AM
  +99:99") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only
  the normalized value; 2 new tests (suite now 139, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.538s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001
  lines; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on an AM/PM timezone-suffixed
  numeric-hyphen-datetime 2-row CSV: 2 in, 1 governed,
  1 quarantined).

- Nov 5, 2026 build block (3:05 AM run):
  AM/PM timezone-suffixed month-name datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a month-name datetime on a
  12-hour clock carrying a timezone suffix ("Mar 15, 2026
  10:30:00 AM Z", "15 Mar 2026T09:00:00 PM -04:00", or a
  weekday-prefixed "Sunday, Mar 16, 2026 10:30:00 am
  +05:30", the way exports write zoned 12-hour month-name
  timestamps) now has the suffix trailing the marker
  dropped first so the marker strips normally, and
  normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date, with the
  same suffix-before-marker handling ("Mar 15, 2026
  10:30:00Z AM" governs too); while an impossible AM/PM
  timezone-suffixed month-name datetime ("Feb 30, 2026
  10:00:00 AM Z") or a malformed suffix ("Mar 15, 2026
  10:30:00 AM +99:99") is left untouched so the gates
  quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite
  now 141, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.497s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on an
  AM/PM timezone-suffixed month-name-datetime 2-row CSV:
  2 in, 1 governed, 1 quarantined).

- Nov 5, 2026 build block (9:05 AM run):
  two-digit-year slash dates and datetimes (read_claims_csv
  in hipaa_pipeline_framework/io.py) — a service_date written
  in legacy two-digit-year slash form ("03/15/26" or
  "15/03/26", the way legacy exports write dates) now
  normalizes to ISO form (YYYY-MM-DD) on read and governs
  instead of quarantining as unparseable_date; the two-digit
  year follows Python's strptime %y pivot (00-68 read as
  2000-2068, 69-99 as 1969-1999), so "03/15/99" governs as
  1999-03-15; the same US-first order holds ("03/04/26"
  reads as 2026-03-04), and a leading component above 12
  reads day-first ("26/03/15" governs as 2015-03-26), so
  there is no separate year-first two-digit form;
  two-digit-year slash datetimes ("03/15/26 10:30:00",
  fractional and timezone-suffixed forms, and
  weekday-prefixed AM/PM forms such as "Sunday, 03/16/26
  10:30:00 am +05:30") normalize to their date part the same
  way; while an impossible two-digit-year date ("02/30/26")
  or a malformed suffix ("03/15/26 10:30:00+99:99") is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 143, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.459s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a two-digit-year
  slash-date 2-row CSV: 2 in, 1 governed, 1 quarantined).
  This push also carries the Nov 5 3:05 AM run's AM/PM
  timezone-suffixed month-name datetime block (suite 141),
  which had not been pushed before — remote head before this
  push was still the 139-test commit f8f6cc53.

- Nov 5, 2026 build block (3:05 PM run):
  two-digit-year dot-separated dates and datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written in legacy two-digit-year dot form
  ("03.15.26" or "15.03.26", the way legacy exports write
  dates) now normalizes to ISO form (YYYY-MM-DD) on read and
  governs instead of quarantining as unparseable_date; the
  two-digit year follows Python's strptime %y pivot (00-68
  read as 2000-2068, 69-99 as 1969-1999), so "03.15.99"
  governs as 1999-03-15; the same US-first order holds
  ("03.04.26" reads as 2026-03-04), and a leading component
  above 12 reads day-first ("26.03.15" governs as
  2015-03-26), so there is no separate year-first two-digit
  form; two-digit-year dot datetimes ("03.15.26 10:30:00",
  fractional and timezone-suffixed forms, and weekday-prefixed
  AM/PM forms such as "Sunday, 03.16.26 10:30:00 am +05:30")
  normalize to their date part the same way; while an
  impossible two-digit-year date ("02.30.26") or a malformed
  suffix ("03.15.26 10:30:00+99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  145, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.556s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a two-digit-year dot-date
  2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 5, 2026 build block (9:05 PM run):
  two-digit-year numeric hyphen dates and datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written in legacy two-digit-year hyphen form
  ("03-15-26" or "15-03-26", the way legacy exports write
  dates) now normalizes to ISO form (YYYY-MM-DD) on read and
  governs instead of quarantining as unparseable_date; the
  two-digit year follows Python's strptime %y pivot (00-68
  read as 2000-2068, 69-99 as 1969-1999), so "03-15-99"
  governs as 1999-03-15; the same US-first order holds
  ("03-04-26" reads as 2026-03-04), and a leading component
  above 12 reads day-first ("26-03-15" governs as
  2015-03-26), so there is no separate year-first two-digit
  form; two-digit-year hyphen datetimes ("03-15-26 10:30:00",
  fractional and timezone-suffixed forms, and weekday-prefixed
  AM/PM forms such as "Sunday, 03-16-26 10:30:00 am +05:30")
  normalize to their date part the same way; while an
  impossible two-digit-year date ("02-30-26") or a malformed
  suffix ("03-15-26 10:30:00+99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  147, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.499s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a two-digit-year hyphen-date
  2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 6, 2026 build block (3:05 AM run):
  two-digit-year underscore dates and datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written in legacy two-digit-year underscore
  form ("03_15_26" or "15_03_26", the way legacy exports
  write dates) now normalizes to ISO form (YYYY-MM-DD) on
  read and governs instead of quarantining as
  unparseable_date; the two-digit year follows Python's
  strptime %y pivot (00-68 read as 2000-2068, 69-99 as
  1969-1999), so "03_15_99" governs as 1999-03-15; the same
  US-first order holds ("03_04_26" reads as 2026-03-04),
  and a leading component above 12 reads day-first
  ("26_03_15" governs as 2015-03-26), so there is no
  separate year-first two-digit form; two-digit-year
  underscore datetimes ("03_15_26 10:30:00", fractional and
  timezone-suffixed forms, and weekday-prefixed AM/PM forms
  such as "Sunday, 03_16_26 10:30:00 am +05:30") normalize
  to their date part the same way; while an impossible
  two-digit-year date ("02_30_26") or a malformed suffix
  ("03_15_26 10:30:00+99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  149, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.522s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines, differing only in its timestamp column; zero raw
  member IDs, zero patient names in all outputs; CLI
  smoke-tested on a two-digit-year underscore-date 2-row CSV:
  2 in, 1 governed, 1 quarantined).

- Nov 6, 2026 build block (9:05 PM run):
  two-digit-year month-name dates and datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written in legacy two-digit-year month-name
  form ("Mar 15, 26" or "15 Mar 26", "15-Mar-26" or
  "Mar-15-26", the way legacy exports write dates) now
  normalizes to ISO form (YYYY-MM-DD) on read and governs
  instead of quarantining as unparseable_date; the
  two-digit year follows Python's strptime %y pivot (00-68
  read as 2000-2068, 69-99 as 1969-1999), so "Mar 15, 99"
  governs as 1999-03-15; the four-digit-year formats are
  tried first, so a four-digit year never reaches a %y
  format; two-digit-year month-name datetimes ("Mar 15, 26
  10:30:00", fractional and timezone-suffixed forms
  included) and weekday-prefixed and ordinal forms
  ("Sunday, March 16, 26 10:30:00 am +05:30",
  "March 15th, 26") normalize to their date part the same
  way, through the same candidate stripping; while an
  impossible two-digit-year month-name date ("Feb 30, 26")
  or a malformed suffix ("Mar 15, 26 10:30:00+99:99") is
  left untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized
  value; 2 new tests (suite now 151, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.522s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001
  lines, differing only in its timestamp column; zero raw
  member IDs, zero patient names in all outputs; CLI
  smoke-tested on a two-digit-year month-name-date 2-row
  CSV: 2 in, 1 governed, 1 quarantined).

- Nov 7, 2026 build block (3:05 AM run):
  two-digit-year compact dates and datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written in legacy two-digit-year compact
  form ("031526" or "150326", the way legacy mainframe
  exports write dates) now normalizes to ISO form
  (YYYY-MM-DD) on read and governs instead of quarantining
  as unparseable_date; the two-digit year follows Python's
  strptime %y pivot (00-68 read as 2000-2068, 69-99 as
  1969-1999), so "031599" governs as 1999-03-15; the same
  US-first order holds ("030426" reads as 2026-03-04),
  and a leading component above 12 reads day-first
  ("260315" governs as 2015-03-26), so there is no
  separate year-first two-digit form; two-digit-year
  compact datetimes ("031526 10:30:00Z", fractional and
  timezone-suffixed forms, and weekday-prefixed AM/PM
  forms such as "Sunday, 031626 10:30:00 am +05:30")
  normalize to their date part the same way; while an
  impossible two-digit-year compact date ("023026") or a
  malformed suffix ("031526 10:30:00+99:99") is left
  untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized
  value; 2 new tests (suite now 153, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.601s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001
  lines, differing only in its timestamp column; zero raw
  member IDs, zero patient names in all outputs; CLI
  smoke-tested on a two-digit-year compact-date 2-row
  CSV: 2 in, 1 governed, 1 quarantined).

- Nov 7, 2026 build block (9:05 AM run):
  Unix epoch timestamps (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  as a bare Unix epoch — a nine- or ten-digit count of
  seconds since 1970-01-01 UTC ("1710460800") or a twelve-
  or thirteen-digit count of milliseconds
  ("1710460800000"), the way API and database exports
  write timestamps — now converts to its UTC date
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; only epochs whose UTC date falls in
  2000-01-01..2100-01-01 are accepted, so an epoch outside
  that window ("9999999999" reads as 2286, "0000000000"
  as 1970) is left untouched so the gates quarantine it
  normally, as is an eleven-digit bare number, which is
  ambiguous between seconds and milliseconds, and a bare
  number of any other length ("12345"); a non-midnight
  epoch still governs as its UTC date part; the quality
  gates stay strict and see only the normalized value; 2
  new tests (suite now 155, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.473s; governed, quarantine,
  and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on
  an epoch-timestamp 2-row CSV: 2 in, 1 governed,
  1 quarantined).

- Nov 7, 2026 build block (3:05 PM run):
  Unix microsecond epoch timestamps (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a bare Unix epoch in microseconds — a fifteen- or
  sixteen-digit count since 1970-01-01 UTC
  ("1710460800000000"), the way API and database exports
  write timestamps — now converts to its UTC date
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; only epochs whose UTC date falls in
  2000-01-01..2100-01-01 are accepted, so a microsecond
  epoch outside that window ("9999999999999999" reads as
  2286, "171046080000000" reads as 1975) is left untouched
  so the gates quarantine it normally, as is a
  fourteen-digit bare number, which can only be
  microseconds before 2000, and a seventeen-digit bare
  number, which no branch claims; a non-midnight
  microsecond epoch still governs as its UTC date part;
  the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 157, all
  passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.389s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv
  10,001 lines; zero raw member IDs, zero patient names
  in all outputs; CLI smoke-tested on a microsecond-epoch
  2-row CSV: 2 in, 1 governed, 1 quarantined).
- Nov 7, 2026 build block (9:05 PM run):
  Unix nanosecond epoch timestamps (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a bare Unix epoch in nanoseconds — an eighteen- or
  nineteen-digit count since 1970-01-01 UTC
  ("1710460800000000000"), the way API and database exports
  write timestamps — now converts to its UTC date
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; only epochs whose UTC date falls in
  2000-01-01..2100-01-01 are accepted, so a nanosecond epoch
  outside that window ("9999999999999999999" reads as 2286,
  "171046080000000000" reads as 1975) is left untouched so
  the gates quarantine it normally, as is a seventeen-digit
  bare number, which can only be nanoseconds before 2000,
  and a twenty-digit bare number, which no branch claims; a
  non-midnight nanosecond epoch still governs as its UTC date
  part; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 159, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.390s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001
  lines, differing only in its timestamp column; zero raw
  member IDs, zero patient names in all outputs; CLI
  smoke-tested on a nanosecond-epoch 2-row CSV: 2 in, 1
  governed, 1 quarantined).
- Nov 8, 2026 build block (9:05 AM run):
  Ordinal (Julian) dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a seven-digit YYYYDDD day-of-year form ("2026074", the way
  mainframe exports write dates) or the ISO 8601 ordinal form
  ("2026-074") now converts to its calendar date (YYYY-MM-DD)
  and governs instead of quarantining as unparseable_date;
  weekday-prefixed ("Sunday, 2026075"), timezone-suffixed
  ("2026074 10:30:00Z"), fractional-second, and AM/PM ordinal
  datetimes normalize to their date part the same way; a
  day-of-year that is not a real day of that year ("2026366"
  in 2026, which has 365 days, or "2026000") is left untouched
  so the gates quarantine it normally, as is a weekday-prefixed
  ordinal date with a bogus label ("Funday, 2026074") or a
  malformed suffix ("2026074 10:30:00+99:99"); the parsed year
  is checked against the written year because strptime's %j
  rolls a too-large day into the next year instead of failing
  (verified: "2026366" parses to 2027-01-01, so the check is
  what rejects it); the quality gates stay strict and see only
  the normalized value; 2 new tests (suite now 161, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.489s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  differing only in its timestamp column; audit.jsonl identical
  ignoring timestamps; zero raw member IDs, zero patient names
  in all outputs; CLI smoke-tested on an ordinal-date 2-row
  CSV: 2 in, 1 governed, 1 quarantined).
- Nov 8, 2026 build block (9:05 PM run):
  ISO week dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ISO 8601 week date ("2026-W11-1", the way scheduling
  exports write dates) or the compact form ("2026W111") or the
  week alone ("2026-W11", its Monday) now converts to its
  calendar date (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date; weekday-prefixed ("Sunday,
  2026-W11-2"), timezone-suffixed ("2026-W11-1 10:30:00Z"),
  and fractional-second week-date datetimes normalize to their
  date part the same way; a week that does not exist in that
  year ("2025-W53-1", a 52-week year) or a weekday outside 1-7
  ("2026-W11-8") is left untouched so the gates quarantine it
  normally, as is a weekday-prefixed week date with a bogus
  label ("Funday, 2026-W11-1") or a malformed suffix
  ("2026-W11-1 10:30:00+99:99"); the week-only form parses via
  fromisocalendar because strptime's %G needs a weekday
  directive (verified: "%G-W%V" without one raises
  ValueError), and the parsed ISO year and week are checked
  against the written ones; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 163,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.504s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  differing only in its timestamp column; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on an
  ISO-week-date 2-row CSV: 2 in, 1 governed, 1 quarantined).
- Nov 9, 2026 build block (9:05 AM run):
  space-separated timezone suffixes on month-name datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a month-name datetime carrying its
  zone after a space ("Mar 15, 2026 10:30:00 +05:00", "15 Mar
  2026 10:30:00 -0400", or "Mar 15, 2026 10:30:00 Z", the way
  API and EHR exports write zoned month-name timestamps) now
  has the suffix and its separating space stripped on read and
  normalizes to its date part (YYYY-MM-DD) and governs instead
  of quarantining as unparseable_date; a named RFC 2822 zone
  ("Sun, 15 Mar 2026 10:30:00 GMT", "15 Mar 2026 10:30:00
  EST", "Mar 15, 2026 10:30:00 UTC", the way email headers
  write zoned month-name timestamps) strips the same way, but
  only from the RFC 2822 obsolete-zone list plus UTC (UT, GMT,
  UTC, EST, EDT, CST, CDT, MST, MDT, PST, PDT), and the
  AM/PM marker step drops a named zone trailing a marker
  ("Mar 15, 2026 10:30:00 AM GMT"); weekday-prefixed,
  fractional-second, hyphenated, and AM/PM forms normalize
  the same way. This also fixes a latent gap: stripping an
  attached suffix left no trailing space, but stripping a
  space-separated one left "10:30:00 " behind, which strptime
  rejects — the space-separated form quarantined until now
  while the attached form governed (verified by probe before
  the fix; the same latent trailing-space issue was probed in
  the slash, dot, compact, underscore, and numeric-hyphen
  families and still stands there for a later run). An unknown
  zone ("15 Mar 2026 10:30:00 XYZ"), an attached named zone
  with no space ("15 Mar 2026 10:30:00GMT"), a malformed
  numeric suffix ("Mar 15, 2026 10:30:00 +99:99"), an
  impossible date carrying a valid suffix ("Feb 30, 2026
  10:00:00 GMT"), or a bogus weekday label ("Funday, 15 Mar
  2026 10:30:00 GMT") is left untouched so the gates
  quarantine it normally; only the date part governs, so no
  zone is ever converted; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 165,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.400s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines;
  zero raw member IDs, zero patient names in all outputs;
  CLI smoke-tested on a space-separated-tz 2-row CSV: 2 in,
  1 governed, 1 quarantined).
- Nov 9, 2026 build block (3:05 PM run):
  space-separated timezone suffixes on slash datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a slash datetime carrying its zone
  after a space ("03/15/2026 10:30:00 +05:00", "03/15/2026
  10:30:00 -0400", or "03/15/2026 10:30:00 Z", the way API and
  EHR exports write zoned slash timestamps) now has the suffix
  and its separating space stripped on read and normalizes to
  its date part (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date; weekday-prefixed,
  fractional-second, day-first, year-first, two-digit-year,
  T-separated, and AM/PM forms (suffix before the marker,
  "03/15/2026 10:30:00 +05:00 AM") normalize the same way.
  This closes the latent trailing-space gap the 9:05 AM run
  probed in this family: stripping a space-separated suffix
  left "10:30:00 " behind, which strptime rejects — the
  space-separated form quarantined until now while the
  attached form governed (verified by probe before the fix;
  the same latent issue still stands in the dot, compact,
  underscore, and numeric-hyphen families for a later run).
  A malformed numeric suffix ("03/15/2026 10:30:00 +99:99"),
  an out-of-range offset ("+25:00", "+05:60"), a malformed
  marker ("03/15/2026 10:30:00 +05:00 XM"), an impossible
  date carrying a valid suffix ("02/30/2026 10:30:00
  +05:00"), or a bogus weekday label ("Funday, 03/15/2026
  10:30:00 +05:00") is left untouched so the gates
  quarantine it normally; only the date part governs, so no
  zone is ever converted; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 167,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.479s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  differing only in its timestamp column; audit.jsonl
  identical ignoring timestamps; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  space-separated-tz 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Nov 10, 2026 build block (3:05 AM run):
  space-separated timezone suffixes on dot datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a dot datetime carrying its zone
  after a space ("2026.03.15 10:30:00 +05:00", "2026.03.15
  10:30:00 -0400", or "2026.03.15 10:30:00 Z", the way API and
  EHR exports write zoned dot timestamps) now has the suffix
  and its separating space stripped on read and normalizes to
  its date part (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date; weekday-prefixed,
  fractional-second, two-digit-year (US and day-first),
  T-separated, and AM/PM forms (suffix before the marker,
  "2026.03.15 10:30:00 +05:00 AM") normalize the same way.
  This closes the latent trailing-space gap the Nov 9 3:05 PM
  run probed in this family: stripping a space-separated suffix
  left "10:30:00 " behind, which strptime rejects — the
  space-separated form quarantined until now while the
  attached form governed (verified by probe before the fix;
  the same latent issue still stands in the compact,
  underscore, and numeric-hyphen families for a later run).
  A malformed numeric suffix ("2026.03.15 10:30:00 +99:99"),
  an out-of-range offset ("+25:00", "+05:60"), a malformed
  marker ("2026.03.15 10:30:00 +05:00 XM"), an impossible
  date carrying a valid suffix ("2026.02.30 10:00:00
  +05:00"), or a bogus weekday label ("Funday, 2026.03.15
  10:30:00 +05:00") is left untouched so the gates
  quarantine it normally; only the date part governs, so no
  zone is ever converted; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 169,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.454s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  identical ignoring its timestamp column; audit.jsonl
  identical ignoring timestamps; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  space-separated-tz 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Nov 10, 2026 build block (9:05 AM run):
  space-separated timezone suffixes on compact datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a compact datetime carrying its zone
  after a space ("20260315 10:30:00 +05:00", "20260315
  10:30:00 -0400", or "20260315 10:30:00 Z", the way API and
  EHR exports write zoned compact timestamps) now has the suffix
  and its separating space stripped on read and normalizes to
  its date part (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date; weekday-prefixed,
  fractional-second, no-seconds, no-colon-offset, T-separated,
  and AM/PM forms (suffix before the marker,
  "20260315 10:30:00 +05:00 AM") normalize the same way.
  Unlike the slash and dot families, the compact guards are
  strict fullmatches, so the fix also widens the guard arms to
  accept an optional space before the trailing zone — the
  trailing-space strip alone would never have been reached.
  This closes the latent gap the Nov 10 3:05 AM run probed in
  this family: the space-separated form quarantined until now
  while the attached form governed (verified by probe before
  the fix; the same latent issue still stands in the
  two-digit-year compact, underscore, and numeric-hyphen
  families for a later run). A malformed numeric suffix
  ("20260315 10:30:00 +99:99"), an out-of-range offset
  ("+25:00", "+05:60"), a malformed marker ("20260315
  10:30:00 +05:00 XM"), an impossible date carrying a valid
  suffix ("20260230 10:00:00 +05:00"), or a bogus weekday
  label ("Funday, 20260315 10:30:00 +05:00") is left untouched
  so the gates quarantine it normally; only the date part
  governs, so no zone is ever converted; the quality gates stay
  strict and see only the normalized value; 2 new tests (suite
  now 171, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.496s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  identical ignoring its timestamp column; audit.jsonl
  identical ignoring timestamps; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  space-separated-tz 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Nov 10, 2026 build block (9:05 PM run):
  space-separated timezone suffixes on underscore datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as an underscore datetime carrying its zone
  after a space ("2026_03_15 10:30:00 +05:00", "2026_03_15
  10:30:00 -0400", or "2026_03_15 10:30:00 Z", the way API and
  EHR exports write zoned underscore timestamps) now has the suffix
  and its separating space stripped on read and normalizes to
  its date part (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date; weekday-prefixed,
  fractional-second, two-digit-year, no-seconds, no-colon-offset,
  T-separated, and AM/PM forms (suffix before the marker,
  "2026_03_15 10:30:00 +05:00 AM") normalize the same way.
  Like the compact family, the underscore guards are strict
  fullmatches, so the fix also widens the guard arms to accept an
  optional space before the trailing zone — the trailing-space
  strip alone would never have been reached. This closes the
  latent gap the Nov 10 3:05 AM run probed in this family: the
  space-separated form quarantined until now while the attached
  form governed (verified by probe before the fix; the same latent
  issue still stands in the two-digit-year compact and
  numeric-hyphen families for a later run). A malformed numeric
  suffix ("2026_03_15 10:30:00 +99:99"), an out-of-range offset
  ("+25:00", "+05:60"), a malformed marker ("2026_03_15
  10:30:00 +05:00 XM"), an impossible date carrying a valid
  suffix ("2026_02_30 10:00:00 +05:00"), or a bogus weekday
  label ("Funday, 2026_03_15 10:30:00 +05:00") is left untouched
  so the gates quarantine it normally; only the date part
  governs, so no zone is ever converted; the quality gates stay
  strict and see only the normalized value; 2 new tests (suite
  now 173, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.447s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  identical ignoring its timestamp column; audit.jsonl
  identical ignoring timestamps; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  space-separated-tz 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Nov 11, 2026 build block (3:05 AM run):
  space-separated timezone suffixes on numeric hyphen datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a numeric hyphen datetime carrying its
  zone after a space ("03-15-2026 10:30:00 +05:00", "03-15-2026
  10:30:00 -0400", or "03-15-2026 10:30:00 Z", the way API and EHR
  exports write zoned hyphen timestamps) now has the suffix and
  its separating space stripped on read and normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; weekday-prefixed, fractional-second,
  two-digit-year, day-first, no-seconds, no-colon-offset,
  T-separated, and AM/PM forms (suffix before the marker,
  "03-15-2026 10:30:00 +05:00 AM") normalize the same way.
  Like the compact and underscore families, the hyphen guards are
  strict fullmatches, so the fix also widens the guard arms to
  accept an optional space before the trailing zone — the
  trailing-space strip alone would never have been reached.
  This closes the latent gap the Nov 10 3:05 AM run probed in this
  family: the space-separated form quarantined until now while the
  attached form governed (verified by probe before the fix; the
  same latent issue now stands only in the two-digit-year compact
  family for a later run). A malformed numeric suffix
  ("03-15-2026 10:30:00 +99:99"), an out-of-range offset
  ("+25:00", "+05:60"), a malformed marker ("03-15-2026
  10:30:00 +05:00 XM"), an impossible date carrying a valid
  suffix ("02-30-2026 10:00:00 +05:00"), or a bogus weekday
  label ("Funday, 03-15-2026 10:30:00 +05:00") is left untouched
  so the gates quarantine it normally; only the date part
  governs, so no zone is ever converted; the quality gates stay
  strict and see only the normalized value; 2 new tests (suite
  now 175, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.424s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines and
  audit.jsonl identical ignoring their timestamp columns; zero
  raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a space-separated-tz numeric-hyphen 2-row CSV:
  2 in, 1 governed, 1 quarantined).

- Nov 11, 2026 build block (9:05 AM run):
  space-separated timezone suffixes on two-digit-year compact
  datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a two-digit-year compact datetime carrying its zone after a
  space ("031526 10:30:00 +05:00", "031526 10:30:00 -0400",
  or "031526 10:30:00 Z", the way API and EHR exports write
  zoned compact timestamps) now has the suffix and its
  separating space stripped on read and normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; weekday-prefixed, fractional-second,
  day-first, no-seconds, T-separated, and AM/PM forms (suffix
  before the marker, "031526 10:30:00 +05:00 AM") normalize
  the same way. Like the compact, underscore, and
  numeric-hyphen families, the guards are strict fullmatches,
  so the fix widens the guard arms to accept an optional space
  before the trailing zone, and adds the trailing-space strip
  after the suffix strip that the short-compact branch was
  missing — the strip alone would never have been reached.
  This closes the last latent trailing-space gap: the
  month-name, slash, dot, compact, underscore, and
  numeric-hyphen families were all closed by earlier runs. A
  malformed numeric suffix ("031526 10:30:00 +99:99"), an
  out-of-range offset ("+25:00"), an impossible date carrying
  a valid suffix ("023026 10:30:00 +05:00"), or a bogus
  weekday label ("Funday, 031526 10:30:00 +05:00") is left
  untouched so the gates quarantine it normally; only the date
  part governs, so no zone is ever converted; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 177, all passing). Demo re-verified same
  run (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.415s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, identical ignoring its timestamp
  column; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a space-separated-tz
  two-digit-year-compact 2-row CSV: 2 in, 1 governed,
  1 quarantined).

- Nov 11, 2026 build block (3:05 PM run):
  space-separated timezone suffixes on ISO week-date
  datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ISO week-date datetime carrying its zone after a space
  ("2026-W11-1 10:30:00 +05:00", "2026-W11-1 10:30:00 -0400",
  or "2026-W11-1 10:30:00 Z", the way API and EHR exports write
  zoned week-date timestamps) now has the suffix and its
  separating space stripped on read and normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; weekday-prefixed, fractional-second,
  T-separated, compact-form, and no-seconds forms normalize
  the same way. Like the compact, underscore, and
  numeric-hyphen families, the week-date guards are strict
  fullmatches, so the fix widens the guard arm to accept an
  optional space before the trailing zone, and adds the
  trailing-space strip after the suffix strip that the
  week-date branch was missing — the strip alone would never
  have been reached. This closes a gap the Nov 11 3:05 PM
  probe found: the space-separated form quarantined until now
  while the attached form governed (verified by probe before
  the fix; the same latent issue now stands only in the
  ordinal-date family, and named zones such as GMT/EST are
  still unhandled outside the month-name family, for later
  runs). A malformed numeric suffix ("2026-W11-1 10:30:00
  +99:99"), an out-of-range offset ("+25:00", "+05:60"), an
  impossible week carrying a valid suffix ("2025-W53-1
  10:30:00 +05:00"), or a bogus weekday label ("Funday,
  2026-W11-1 10:30:00 +05:00") is left untouched so the
  gates quarantine it normally; only the date part governs,
  so no zone is ever converted; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 179, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.660s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs in all outputs; CLI
  smoke-tested on a space-separated-tz week-date 2-row CSV:
  2 in, 1 governed, 1 quarantined).

- Nov 11, 2026 build block (9:05 PM run):
  space-separated timezone suffixes on ordinal-date
  datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ordinal-date datetime carrying its zone after a space
  ("2026074 10:30:00 +05:00", "2026-074 10:30:00 -0400",
  or "2026074 10:30:00 Z", the way API and EHR exports write
  zoned ordinal timestamps) now has the suffix and its
  separating space stripped on read and normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; weekday-prefixed, fractional-second,
  T-separated, no-seconds, and AM/PM forms (suffix before the
  marker, "2026074 10:30:00 +05:00 AM") normalize the same
  way. Like the compact, underscore, numeric-hyphen, and
  week-date families, the ordinal guards are strict
  fullmatches, so the fix widens the guard arms to accept an
  optional space before the trailing zone (the attached-tz,
  fractional, and suffix-before-marker AM/PM arms), and adds
  the trailing-space strip after the suffix strip that the
  ordinal branch was missing — the strip alone would never
  have been reached. This closes a gap the Nov 11 9:05 PM
  probe found: the space-separated form quarantined until now
  while the attached form governed (verified by probe before
  the fix; the ordinal family was the last one standing with
  this latent issue — month-name, slash, dot, compact,
  underscore, numeric-hyphen, two-digit-year compact, and
  week-date are all closed; named zones such as GMT/EST are
  still unhandled outside the month-name family, for later
  runs). A malformed numeric suffix ("2026074 10:30:00
  +99:99"), an out-of-range offset ("+25:00", "+05:60"), an
  impossible day carrying a valid suffix ("2026366 10:30:00
  +05:00"), or a bogus weekday label ("Funday, 2026074
  10:30:00 +05:00") is left untouched so the gates quarantine
  it normally; only the date part governs, so no zone is ever
  converted; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 181, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 0.457s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  audit counts match the pipeline counts; zero raw member IDs
  in all outputs; CLI smoke-tested on a space-separated-tz
  ordinal 2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 12, 2026 build block (3:05 AM run):
  named RFC 2822 timezone zones on ISO datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ISO datetime carrying a named zone ("2026-03-15 10:30:00
  GMT", "2026-03-15T09:00:00 EST", or a weekday-prefixed
  "Sunday, 2026-03-15 10:30:00 GMT", the way email headers
  write zoned ISO timestamps) now has the zone stripped on
  read and normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date; fractional-second,
  no-seconds, lowercase ("utc"), and AM/PM forms normalize the
  same way, in both orders — suffix trailing the marker
  ("2026-03-15 10:30:00 AM GMT") and suffix before the marker
  ("2026-03-15 10:30:00 GMT AM"). The ISO branch strips zones
  in two places (before the marker strip, and again after it),
  so the fix adds the named-zone alternative to both: only the
  RFC 2822 obsolete-zone list plus UTC is accepted — UT, GMT,
  UTC, EST, EDT, CST, CDT, MST, MDT, PST, PDT — mirroring the
  month-name family, which was the only family handling named
  zones until now. This closes a gap the Nov 12 3:05 AM probe
  found: the named-zone form quarantined until now while the
  attached "Z" and numeric-offset forms governed (verified by
  probe before the fix; named zones still stand in the slash,
  dot, compact, underscore, numeric-hyphen, two-digit-year,
  ordinal, and week-date families, for later runs). An unknown
  zone ("2026-03-15 10:30:00 XYZ"), a zone-like tail that is
  not a zone ("2026-03-15 10:30:00 WEST"), an impossible date
  carrying a valid zone ("2026-02-30 10:00:00 GMT"), an unknown
  zone trailing a marker ("2026-03-15 10:30:00 AM XYZ"), or a
  bogus weekday label ("Funday, 2026-03-15 10:30:00 GMT") is
  left untouched so the gates quarantine it normally; only the
  date part governs, so no zone is ever converted; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 183, all passing). Demo re-verified same
  run (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.438s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a named-zone ISO
  2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 12, 2026 build block (9:05 AM run):
  named RFC 2822 timezone zones on slash datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a slash datetime carrying a named zone ("03/15/2026 10:30:00
  GMT", "03/15/2026T09:00:00 EST", or a weekday-prefixed
  "Sunday, 03/15/2026 10:30:00 GMT", the way email headers
  write zoned slash timestamps) now has the zone stripped on
  read and normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date; fractional-second,
  no-seconds, lowercase ("utc"), day-first, year-first,
  two-digit-year, and AM/PM forms normalize the same way, in
  both orders — suffix trailing the marker ("03/15/2026
  10:30:00 AM GMT") and suffix before the marker ("03/15/2026
  10:30:00 GMT AM"). The slash branch strips zones in two
  places (the AM/PM suffix step, and the timezone branch after
  the marker strip), so the fix adds the named-zone alternative
  to both: only the RFC 2822 obsolete-zone list plus UTC is
  accepted — UT, GMT, UTC, EST, EDT, CST, CDT, MST, MDT, PST,
  PDT — mirroring the ISO and month-name families. This closes
  a gap the Nov 12 9:05 AM probe found: the named-zone form
  quarantined until now while the attached "Z" and numeric-offset
  forms governed (verified by probe before the fix; named zones
  still stand in the dot, compact, underscore, numeric-hyphen,
  two-digit-year compact, ordinal, and week-date families, for
  later runs). An unknown zone ("03/15/2026 10:30:00 XYZ"), a
  zone-like tail that is not a zone ("03/15/2026 10:30:00
  WEST"), an impossible date carrying a valid zone
  ("02/30/2026 10:00:00 GMT"), an unknown zone trailing a
  marker ("03/15/2026 10:30:00 AM XYZ"), or a bogus weekday
  label ("Funday, 03/15/2026 10:30:00 GMT") is left untouched
  so the gates quarantine it normally; only the date part
  governs, so no zone is ever converted; the quality gates stay
  strict and see only the normalized value; 2 new tests (suite
  now 185, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.623s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  audit counts match the pipeline counts; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  named-zone slash 2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 12, 2026 build block (3:05 PM run):
  named RFC 2822 timezone zones on dot datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a dot datetime carrying a named zone ("2026.03.15 10:30:00
  GMT", "2026.03.15T09:00:00 EST", or a weekday-prefixed
  "Sunday, 2026.03.15 10:30:00 GMT", the way email headers
  write zoned dot timestamps) now has the zone stripped on
  read and normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date;
  fractional-second, no-seconds, lowercase ("utc"),
  two-digit-year, day-first two-digit-year, and AM/PM forms
  normalize the same way, in both orders — suffix trailing the
  marker ("2026.03.15 10:30:00 AM GMT") and suffix before the
  marker ("2026.03.15 10:30:00 GMT AM"). The dot branch strips
  zones in two places (the AM/PM suffix step, and the timezone
  branch after the marker strip), so the fix adds the
  named-zone alternative to both: only the RFC 2822
  obsolete-zone list plus UTC is accepted — UT, GMT, UTC, EST,
  EDT, CST, CDT, MST, MDT, PST, PDT — mirroring the ISO,
  month-name, and slash families. This closes a gap the Nov 12
  3:05 PM probe found: the named-zone form quarantined until
  now while the attached "Z" and numeric-offset forms governed
  (verified by probe before the fix; named zones still stand in
  the compact, underscore, numeric-hyphen, two-digit-year
  compact, ordinal, and week-date families, for later runs). An
  unknown zone ("2026.03.15 10:30:00 XYZ"), a zone-like tail
  that is not a zone ("2026.03.15 10:30:00 WEST"), an
  impossible date carrying a valid zone ("2026.02.30 10:00:00
  GMT"), an unknown zone trailing a marker ("2026.03.15
  10:30:00 AM XYZ"), or a bogus weekday label ("Funday,
  2026.03.15 10:30:00 GMT") is left untouched so the gates
  quarantine it normally; only the date part governs, so no
  zone is ever converted; the quality gates stay strict and see
  only the normalized value; 2 new tests (suite now 187, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.496s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  audit counts match the pipeline counts; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  named-zone dot 11-row CSV: 11 in, 10 governed,
  1 quarantined).

- Nov 12, 2026 build block (9:05 PM run):
  named RFC 2822 timezone zones on compact datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a compact datetime carrying a named zone ("20260315 10:30:00
  GMT", "20260315T09:00:00 EST", or a weekday-prefixed
  "Sunday, 20260315 10:30:00 GMT", the way email headers
  write zoned compact timestamps) now has the zone stripped on
  read and normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date;
  fractional-second, no-seconds, lowercase ("utc"),
  and AM/PM forms normalize the same way, in both orders —
  suffix trailing the marker ("20260315 10:30:00 AM GMT") and
  suffix before the marker ("20260315 10:30:00 GMT AM"). The
  compact branch strips zones in two places (the AM/PM suffix
  step, and the suffix strip after the marker strip), so the fix
  adds the named-zone alternative to both, and to the four
  timezone-carrying guard arms: only the RFC 2822 obsolete-zone
  list plus UTC is accepted — UT, GMT, UTC, EST, EDT, CST, CDT,
  MST, MDT, PST, PDT — mirroring the ISO, month-name, slash,
  and dot families. This closes a gap the Nov 12 9:05 PM probe
  found: the named-zone form quarantined until now while the
  attached "Z" and numeric-offset forms governed (verified by
  probe before the fix; named zones still stand in the
  underscore, numeric-hyphen, two-digit-year compact, ordinal,
  and week-date families, for later runs). An unknown zone
  ("20260315 10:30:00 XYZ"), a zone-like tail that is not a zone
  ("20260315 10:30:00 WEST"), an impossible date carrying a
  valid zone ("20260230 10:00:00 GMT"), an unknown zone trailing
  a marker ("20260315 10:30:00 AM XYZ"), or a bogus weekday
  label ("Funday, 20260315 10:30:00 GMT") is left untouched so
  the gates quarantine it normally; only the date part governs,
  so no zone is ever converted; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  189, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.599s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  audit counts match the pipeline counts; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  named-zone compact 11-row CSV: 11 in, 10 governed,
  1 quarantined).

- Nov 13, 2026 build block (3:05 AM run):
  named RFC 2822 timezone zones on underscore datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an underscore datetime carrying a named zone ("2026_03_15
  10:30:00 GMT", "2026_03_15T09:00:00 EST", or a
  weekday-prefixed "Sunday, 2026_03_15 10:30:00 GMT", the way
  email headers write zoned underscore timestamps) now has the
  zone stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; fractional-second, no-seconds, lowercase
  ("utc"), two-digit-year, day-first two-digit-year, and AM/PM
  forms normalize the same way, in both orders — suffix
  trailing the marker ("2026_03_15 10:30:00 AM GMT") and suffix
  before the marker ("2026_03_15 10:30:00 GMT AM"). The
  underscore branch strips zones in two places (the AM/PM
  suffix step, and the suffix strip after the marker strip), so
  the fix adds the named-zone alternative to both, and to the
  six timezone-carrying guard arms (four-digit and
  two-digit-year forms each): only the RFC 2822 obsolete-zone
  list plus UTC is accepted — UT, GMT, UTC, EST, EDT, CST, CDT,
  MST, MDT, PST, PDT — mirroring the ISO, month-name, slash,
  dot, and compact families. This closes a gap the Nov 13 3:05
  AM probe found: the named-zone form quarantined until now
  while the attached "Z" and numeric-offset forms governed
  (verified by probe before the fix; named zones still stand in
  the numeric-hyphen, two-digit-year compact, ordinal, and
  week-date families, for later runs). An unknown zone
  ("2026_03_15 10:30:00 XYZ"), a zone-like tail that is not a
  zone ("2026_03_15 10:30:00 WEST"), an impossible date carrying
  a valid zone ("2026_02_30 10:00:00 GMT"), an unknown zone
  trailing a marker ("2026_03_15 10:30:00 AM XYZ"), or a bogus
  weekday label ("Funday, 2026_03_15 10:30:00 GMT") is left
  untouched so the gates quarantine it normally; only the date
  part governs, so no zone is ever converted; the quality gates
  stay strict and see only the normalized value; 2 new tests
  (suite now 191, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.445s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a named-zone underscore 11-row
  CSV: 11 in, 10 governed, 1 quarantined).

- Nov 13, 2026 build block (9:05 AM run):
  named RFC 2822 timezone zones on numeric hyphen datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a numeric hyphen datetime carrying a named zone ("03-15-2026
  10:30:00 GMT", "15-03-2026T09:00:00 EST", or a
  weekday-prefixed "Sunday, 03-15-2026 10:30:00 GMT", the way
  email headers write zoned hyphen timestamps) now has the
  zone stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; fractional-second, no-seconds, lowercase
  ("utc"), two-digit-year, day-first two-digit-year, and AM/PM
  forms normalize the same way, in both orders — suffix
  trailing the marker ("03-15-2026 10:30:00 AM GMT") and suffix
  before the marker ("03-15-2026 10:30:00 GMT AM"). The
  hyphen branch strips zones in two places (the AM/PM
  suffix step, and the suffix strip after the marker strip), so
  the fix adds the named-zone alternative to both, and to the
  three timezone-carrying guard arms: only the RFC 2822
  obsolete-zone list plus UTC is accepted — UT, GMT, UTC, EST,
  EDT, CST, CDT, MST, MDT, PST, PDT — mirroring the ISO,
  month-name, slash, dot, compact, and underscore families.
  This closes a gap the Nov 13 9:05 AM probe found: the
  named-zone form quarantined until now while the attached "Z"
  and numeric-offset forms governed (verified by probe before
  the fix; named zones still stand in the two-digit-year
  compact, ordinal, and week-date families, for later runs).
  An unknown zone ("03-15-2026 10:30:00 XYZ"), a zone-like tail
  that is not a zone ("03-15-2026 10:30:00 WEST"), an impossible
  date carrying a valid zone ("02-30-2026 10:00:00 GMT"), an
  unknown zone trailing a marker ("03-15-2026 10:30:00 AM XYZ"),
  or a bogus weekday label ("Funday, 03-15-2026 10:30:00 GMT")
  is left untouched so the gates quarantine it normally; only
  the date part governs, so no zone is ever converted; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 193, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.435s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a named-zone hyphen 11-row CSV:
  11 in, 10 governed, 1 quarantined).

- Nov 13, 2026 build block (3:05 PM run):
  named RFC 2822 timezone zones on two-digit-year compact
  datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a two-digit-year compact datetime carrying a named zone
  ("031526 10:30:00 GMT", "031526T09:00:00 EST", or a
  weekday-prefixed "Sunday, 031526 10:30:00 GMT", the way
  email headers write zoned compact timestamps) now has the
  zone stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; fractional-second, no-seconds, lowercase
  ("utc"), two-digit-year ("031599" governs as 1999-03-15),
  day-first, and AM/PM forms normalize the same way, in both
  orders — suffix trailing the marker ("031526 10:30:00 AM
  GMT") and suffix before the marker ("031526 10:30:00 GMT
  AM"). The two-digit-year compact branch strips zones in two
  places (the AM/PM suffix step, and the suffix strip after
  the marker strip), so the fix adds the named-zone
  alternative to both, and to the four timezone-carrying guard
  arms (plain, fractional-second, AM/PM-trailing, and
  suffix-before-marker): only the RFC 2822 obsolete-zone list
  plus UTC is accepted — UT, GMT, UTC, EST, EDT, CST, CDT,
  MST, MDT, PST, PDT — mirroring the ISO, month-name, slash,
  dot, compact, underscore, and numeric-hyphen families.
  This closes a gap the Nov 13 3:05 PM probe found: the
  named-zone form quarantined until now while the attached "Z"
  and numeric-offset forms governed (verified by probe before
  the fix; named zones still stand in the ordinal and
  week-date families, for later runs).
  An unknown zone ("031526 10:30:00 XYZ"), a zone-like tail
  that is not a zone ("031526 10:30:00 WEST"), an impossible
  date carrying a valid zone ("023026 10:00:00 GMT"), an
  unknown zone trailing a marker ("031526 10:30:00 AM XYZ"),
  or a bogus weekday label ("Funday, 031526 10:30:00 GMT")
  is left untouched so the gates quarantine it normally; only
  the date part governs, so no zone is ever converted; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 195, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.600s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a named-zone two-digit-year
  compact 11-row CSV: 11 in, 10 governed, 1 quarantined).

- Nov 13, 2026 build block (9:05 PM run):
  named RFC 2822 timezone zones on ordinal (Julian) datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ordinal datetime carrying a named zone ("2026074
  10:30:00 GMT", "2026-074T09:00:00 EST", or a
  weekday-prefixed "Sunday, 2026075 10:30:00 GMT", the way
  email headers write zoned ordinal timestamps) now has the
  zone stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; fractional-second, no-seconds, lowercase
  ("utc"), ISO-ordinal ("2026-074"), day 075, and AM/PM forms
  normalize the same way, in both orders — suffix trailing
  the marker ("2026074 10:30:00 AM GMT") and suffix before
  the marker ("2026074 10:30:00 GMT AM"). The ordinal branch
  strips zones in two places (the AM/PM suffix step, and the
  suffix strip after the marker strip), so the fix adds the
  named-zone alternative to both, and to the four
  timezone-carrying guard arms (plain, fractional-second,
  AM/PM-trailing, and suffix-before-marker): only the RFC
  2822 obsolete-zone list plus UTC is accepted — UT, GMT,
  UTC, EST, EDT, CST, CDT, MST, MDT, PST, PDT — mirroring
  the ISO, month-name, slash, dot, compact, underscore,
  numeric-hyphen, and two-digit-year compact families. This
  closes a gap the Nov 13 9:05 PM probe found: the named-zone
  form quarantined until now while the attached "Z" and
  numeric-offset forms governed (verified by probe before
  the fix; named zones still stand in the week-date family,
  for a later run). An unknown zone ("2026074 10:30:00 XYZ"),
  a zone-like tail that is not a zone ("2026074 10:30:00
  WEST"), an impossible date carrying a valid zone ("2026366
  10:00:00 GMT"), an unknown zone trailing a marker
  ("2026074 10:30:00 AM XYZ"), or a bogus weekday label
  ("Funday, 2026074 10:30:00 GMT") is left untouched so the
  gates quarantine it normally; only the date part governs,
  so no zone is ever converted; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  197, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.518s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv
  10,001 lines, audit counts match the pipeline counts;
  zero raw member IDs, zero patient names in all outputs;
  CLI smoke-tested on a named-zone ordinal 11-row CSV: 11
  in, 11 governed, 0 quarantined).

- Nov 14, 2026 build block (3:05 AM run):
  named RFC 2822 timezone zones on ISO week-date datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ISO week-date datetime carrying a named zone ("2026-W11-1
  10:30:00 GMT", "2026-W11-1T09:00:00 EST", or a
  weekday-prefixed "Sunday, 2026-W11-2 10:30:00 GMT", the way
  email headers write zoned week-date timestamps) now has the
  zone stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; fractional-second, no-seconds, lowercase
  ("utc"), and compact ("2026W111") forms normalize the same
  way. Only the RFC 2822 obsolete-zone list plus UTC is
  accepted — UT, GMT, UTC, EST, EDT, CST, CDT, MST, MDT, PST,
  PDT — mirroring the ordinal family. This closes the gap the
  Nov 13 9:05 PM run left open: the named-zone form quarantined
  until now while the attached "Z" and numeric-offset forms
  governed (verified by probe before the fix). An unknown zone
  ("2026-W11-1 10:30:00 XYZ"), a zone-like tail that is not a
  zone ("2026-W11-1 10:30:00 WEST"), an impossible week
  carrying a valid zone ("2025-W53-1 10:00:00 GMT"), a weekday
  outside 1-7 carrying a valid zone ("2026-W11-8 10:30:00
  GMT"), or a bogus weekday label ("Funday, 2026-W11-1
  10:30:00 GMT") is left untouched so the gates quarantine it
  normally; only the date part governs, so no zone is ever
  converted; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 199, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 0.534s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  audit counts match the pipeline counts; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  named-zone week-date 2-row CSV: 2 in, 1 governed,
  1 quarantined). Remaining gap noted: AM/PM week-date
  datetimes ("2026-W11-1 10:30:00 AM", with or without a
  trailing named zone) still quarantine — the week-date branch
  has no AM/PM handling yet — for a later run.

- Nov 14, 2026 build block (9:05 AM run):
  AM/PM ISO week-date datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ISO week-date datetime on a 12-hour clock ("2026-W11-1
  10:30:00 AM", "2026-W11-1T09:00:00 PM", or a
  weekday-prefixed "Sunday, 2026-W11-2 09:00:00 pm", the way
  exports write week-date datetimes with a 12-hour clock) now
  has its marker dropped on read and normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; fractional-second, no-seconds, lowercase
  ("am"), and compact ("2026W111") forms normalize the same
  way, as does an AM/PM form carrying a zone after the marker
  ("2026-W11-1 10:30:00 PM GMT") or before it ("2026-W11-1
  10:30:00Z AM", "2026-W11-1 10:30:00+05:30 PM"). This closes
  the gap the Nov 14 3:05 AM run left open: the AM/PM form
  quarantined until now while the 24-hour forms governed
  (verified by probe before the fix). A malformed marker
  ("2026-W11-1 10:30:00 XM"), an unknown zone after the
  marker ("2026-W11-1 10:30:00 AM XYZ"), a malformed offset
  after the marker ("2026-W11-1 10:30:00 AM +99:99"), an
  impossible week carrying a valid marker and zone
  ("2025-W53-1 10:00:00 AM Z"), a weekday outside 1-7
  carrying a valid marker ("2026-W11-8 10:30:00 AM"), or a
  bogus weekday label ("Funday, 2026-W11-1 10:30:00 AM") is
  left untouched so the gates quarantine it normally; only the
  date part governs, so the hour needs no conversion; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 201, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.671s; governed, quarantine,
  and summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on an AM/PM week-date 2-row CSV:
  2 in, 1 governed, 1 quarantined).

- Nov 14, 2026 build block (3:05 PM run):
  plain 24-hour compact datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a compact datetime with no zone or marker ("20260315
  10:30:00", "20260315T09:00:00", or a weekday-prefixed
  "Sunday, 20260316 10:30:00", the way exports write compact
  datetimes) now normalizes to its date part (YYYY-MM-DD)
  and governs instead of quarantining as unparseable_date;
  no-seconds forms ("20260315 10:30", "20260315T09:00")
  normalize the same way. This closes the gap the probe
  found: every suffixed and marked compact variant governed
  while the plain form quarantined (verified by probe before
  the fix). An impossible plain compact datetime ("20260230
  10:00:00"), an unknown zone ("20260315 10:30:00 XYZ"), or
  a bogus weekday label ("Funday, 20260315 10:30:00") is left
  untouched so the gates quarantine it normally; only the
  date part governs, so the hour needs no conversion; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 203, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.609s; governed, quarantine,
  and summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a plain compact-datetime
  2-row CSV: 2 in, 1 governed, 1 quarantined). Remaining
  gaps noted: the plain 24-hour form in the two-digit-year
  compact family ("260315 10:30:00" still quarantines) and
  colon-less basic ISO times ("20260315T103000", with or
  without a trailing "Z") — for later runs.

- Nov 14, 2026 build block (9:05 PM run):
  plain 24-hour two-digit-year compact datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a two-digit-year compact datetime
  with no zone or marker ("031526 10:30:00", "031526T09:00:00",
  or a weekday-prefixed "Sunday, 031626 10:30:00", the way
  exports write compact datetimes) now normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; no-seconds forms ("031526 10:30",
  "031526T09:00") normalize the same way, and a leading
  component above 12 reads day-first ("260315 10:30:00"
  governs as 2015-03-26). This closes the gap the probe
  found: every suffixed and marked two-digit-year compact
  variant governed while the plain form quarantined (verified
  by probe before the fix) — the guard had no plain
  alternative, so the plain form never reached the parsers.
  An impossible plain two-digit-year compact datetime
  ("023026 10:00:00"), an unknown zone ("031526 10:30:00
  XYZ"), or a bogus weekday label ("Funday, 031526 10:30:00")
  is left untouched so the gates quarantine it normally; only
  the date part governs, so the hour needs no conversion; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 205, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.421s; governed, quarantine,
  and summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a plain two-digit-year
  compact-datetime 2-row CSV: 2 in, 1 governed,
  1 quarantined). Remaining gap noted: colon-less basic ISO
  times ("20260315T103000", with or without a trailing "Z") —
  for a later run.

- Nov 15, 2026 build block (3:05 AM run):
  colon-less basic ISO times (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  compact datetime with a colon-less basic ISO time
  ("20260315T103000", with or without a trailing "Z", the way
  some API exports write compact datetimes with no colons in the
  time) now normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date; a no-seconds form
  ("20260315T1030"), a fractional-second form
  ("20260315T103000.123"), a timezone-suffixed form
  ("20260315T103000+05:30", a colon-less offset
  "20260315T103000+0530", or a named RFC 2822 zone
  "20260315T103000 GMT"), and a weekday-prefixed form ("Sunday,
  20260315T103000") normalize the same way. This closes the gap
  the Nov 14 9:05 PM run noted: every colon form governed while
  the colon-less form quarantined (verified by probe before the
  fix) — the guard had no colon-less alternative, so the value
  never reached the parsers. An impossible basic ISO datetime
  ("20260230T103000"), an out-of-range time ("20260315T256000"),
  or a malformed suffix ("20260315T103000+99:99") is left
  untouched so the gates quarantine it normally; only the date
  part governs, so the hour needs no conversion; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 207, all passing). This push also carries the
  Nov 14 9:05 PM run's plain 24-hour two-digit-year compact
  datetime block (suite 205), which had not been pushed before
  — remote head before this push was still the 203-test commit
  72a1f963. Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.436s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  identical ignoring its timestamp column; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  colon-less basic ISO-time 2-row CSV: 2 in, 1 governed,
  1 quarantined). Remaining gaps noted: a space-separated
  basic ISO time ("20260315 103000"), an AM/PM basic ISO time
  ("20260315T103000 AM"), and a two-digit-year compact basic
  ISO time ("031526T103000") — for later runs.

- Nov 15, 2026 build block (9:05 AM run):
  space-separated basic ISO times (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  compact datetime with a space-separated colon-less basic ISO
  time ("20260315 103000", the way some exports write a compact
  datetime with a space instead of the "T" separator) now
  normalizes to its date part (YYYY-MM-DD) and governs instead
  of quarantining as unparseable_date; a no-seconds form
  ("20260315 1030"), a fractional-second form
  ("20260315 103000.123"), a timezone-suffixed form
  ("20260315 103000Z", "20260315 103000+05:30", a colon-less
  offset "20260315 103000+0530", or a named RFC 2822 zone
  "20260315 103000 GMT"), and a weekday-prefixed form ("Sunday,
  20260316 103000") normalize the same way. This closes the gap
  the Nov 15 3:05 AM run noted: every T-separated form governed
  while the space-separated form quarantined (verified by probe
  before the fix) — the guard had no space-separated
  alternative, so the value never reached the parsers. An
  impossible space-separated basic ISO datetime
  ("20260230 103000"), an out-of-range time ("20260315 256000"),
  or a malformed suffix ("20260315 103000+99:99") is left
  untouched so the gates quarantine it normally; only the date
  part governs, so the hour needs no conversion; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 209, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.389s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a space-separated basic ISO-time
  2-row CSV: 2 in, 1 governed, 1 quarantined). Remaining gaps
  noted: an AM/PM basic ISO time ("20260315T103000 AM") and a
  two-digit-year compact basic ISO time ("031526T103000") — for
  later runs.

- Nov 15, 2026 build block (3:05 PM run):
  AM/PM basic ISO times (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  compact datetime with an AM/PM marker on a colon-less basic ISO
  time ("20260315T103000 AM", the way some exports write a compact
  datetime on a 12-hour clock with no colons in the time) now
  normalizes to its date part (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date; a no-seconds form
  ("20260315T1030 AM"), a fractional-second form
  ("20260315T103000.123 AM"), a timezone-suffixed form
  ("20260315T103000 AM Z", "20260315T103000 AM +05:30", a named
  RFC 2822 zone "20260315T103000 AM GMT", or the
  suffix-before-marker order "20260315T103000Z AM"), a
  space-separated form ("20260315 103000 AM", "20260315 1030
  PM"), an attached-marker form ("20260315T103000am"), and a
  weekday-prefixed form ("Sunday, 20260315T103000 AM") normalize
  the same way; only the date part governs, so the hour needs no
  conversion. This closes the gap the Nov 15 9:05 AM run noted:
  every 24-hour basic ISO form governed while the AM/PM form
  quarantined (verified by probe before the fix) — the guard had
  no AM/PM alternative for a colon-less time, so the value never
  reached the parsers; the existing marker/suffix strips and
  strptime formats already handled the form once the guard let
  it in. An impossible AM/PM basic ISO datetime
  ("20260230T103000 AM"), an out-of-range time
  ("20260315T256000 AM"), a malformed suffix
  ("20260315T103000 AM +99:99"), an unknown zone
  ("20260315T103000 AM XYZ"), or a malformed marker
  ("20260315T103000 XM") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and see
  only the normalized value; 2 new tests (suite now 211, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.738s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  identical ignoring its timestamp column; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on an
  AM/PM basic ISO-time 2-row CSV: 2 in, 1 governed,
  1 quarantined). Remaining gap noted: a two-digit-year compact
  basic ISO time ("031526T103000") — for a later run.

- Nov 15, 2026 build block (9:05 PM run):
  two-digit-year compact basic ISO datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  two-digit-year compact datetime with a colon-less basic ISO time
  ("031526T103000", the basic ISO 8601 form on a two-digit-year
  date, the way some API exports write legacy compact datetimes
  with no colons in the time) now normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; a no-seconds form ("031526T1030"), a
  fractional-second form ("031526T103000.123"), a
  timezone-suffixed form ("031526T103000Z",
  "031526T103000+05:30", a colon-less offset "031526T103000+0530",
  or a named RFC 2822 zone "031526T103000 GMT"), a
  space-separated form ("031526 103000"), an AM/PM form
  ("031526T103000 AM", including suffix-before-marker
  "031526T103000Z AM" and marker-before-suffix "031526T103000 AM
  Z"), a day-first form ("150326T103000" governs as 2026-03-15),
  and a weekday-prefixed form ("Sunday, 031626T103000") normalize
  the same way; the two-digit year follows Python's %y pivot, so
  "031599T103000" governs as 1999-03-15; only the date part
  governs, so the hour needs no conversion. This closes the gap
  the Nov 15 3:05 PM run noted: every colon form governed while
  the colon-less form quarantined (verified by probe before the
  fix — 23 valid forms quarantined) — the guard had no colon-less
  alternative, so the value never reached the parsers; the
  existing marker/suffix strips and strptime formats already
  handled the form once the guard let it in, with 12 new basic
  ISO formats added to the parse list. An impossible basic ISO
  datetime ("023026T103000"), an out-of-range time
  ("031526T256000"), a malformed suffix ("031526T103000+99:99"),
  an unknown zone ("031526T103000 XYZ"), or a malformed marker
  ("031526T103000 XM") is left untouched so the gates quarantine
  it normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 213, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.594s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines, differing only in its
  timestamp column; zero raw member IDs, zero patient names in
  all outputs; CLI smoke-tested on a two-digit-year compact
  basic ISO-time 2-row CSV: 2 in, 1 governed, 1 quarantined).
  Remaining gap noted: ordinal basic ISO times ("2026074T103000")
  are unprobed — for a later run.

- Nov 16, 2026 build block (3:05 AM run):
  ordinal basic ISO datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as an
  ordinal datetime with a colon-less basic ISO time
  ("2026074T103000", the basic ISO 8601 form on an ordinal date,
  the way some API exports write ordinal datetimes with no colons
  in the time) now normalizes to its date part (YYYY-MM-DD) and
  governs instead of quarantining as unparseable_date; a
  no-seconds form ("2026074T1030"), a fractional-second form
  ("2026074T103000.123"), a timezone-suffixed form
  ("2026074T103000Z", "2026074T103000+05:30", a colon-less offset
  "2026074T103000+0530", or a named RFC 2822 zone
  "2026074T103000 GMT"), a space-separated form ("2026074
  103000"), an AM/PM form ("2026074T103000 AM", including
  suffix-before-marker "2026074T103000Z AM" and
  marker-before-suffix "2026074T103000 AM Z"), an attached-marker
  form ("2026074T103000am"), and a weekday-prefixed form
  ("Sunday, 2026074T103000") normalize the same way, as does the
  ISO ordinal spelling ("2026-074T103000"); only the date part
  governs, so the hour needs no conversion. This closes the gap
  the Nov 15 9:05 PM run noted: every colon form governed while
  the colon-less form quarantined (verified by probe before the
  fix — 20 valid forms quarantined) — the guard had no colon-less
  alternative, so the value never reached the parsers; the
  existing marker/suffix strips and strptime formats already
  handled the form once the guard let it in, with 12 new basic
  ISO formats added to the parse list. An impossible basic ISO
  ordinal datetime ("2026366T103000"), an out-of-range time
  ("2026074T256000"), a malformed suffix
  ("2026074T103000+99:99"), an unknown zone
  ("2026074T103000 XYZ"), or a malformed marker
  ("2026074T103000 XM") is left untouched so the gates quarantine
  it normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 215, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.455s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines, differing only in its
  timestamp column; zero raw member IDs, zero patient names in
  all outputs; CLI smoke-tested on an ordinal basic ISO-time
  2-row CSV: 2 in, 1 governed, 1 quarantined).
  Remaining gap noted: week-date basic ISO times
  ("2026-W11-1T103000") are unprobed — for a later run.

- Nov 16, 2026 build block (9:05 AM run):
  week-date basic ISO datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  week-date datetime with a colon-less basic ISO time
  ("2026-W11-1T103000", the basic ISO 8601 form on a week date,
  the way some API exports write week-date datetimes with no
  colons in the time) now normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; a no-seconds form ("2026-W11-1T1030"), a
  fractional-second form ("2026-W11-1T103000.123"), a
  timezone-suffixed form ("2026-W11-1T103000Z",
  "2026-W11-1T103000+05:30", a colon-less offset
  "2026-W11-1T103000+0530", or a named RFC 2822 zone
  "2026-W11-1T103000 GMT"), a space-separated form
  ("2026-W11-1 103000"), an AM/PM form
  ("2026-W11-1T103000 AM", including suffix-before-marker
  "2026-W11-1T103000Z AM" and marker-before-suffix
  "2026-W11-1T103000 AM Z"), an attached-marker form
  ("2026-W11-1T103000am"), and a weekday-prefixed form
  ("Sunday, 2026-W11-1T103000") normalize the same way, as does
  the compact week-date spelling ("2026W111T103000"); only the
  date part governs, so the hour needs no conversion. This
  closes the gap the Nov 16 3:05 AM run noted: every colon form
  governed while the colon-less form quarantined (verified by
  probe before the fix — 19 valid forms quarantined) — the guard
  had no colon-less alternative, so the value never reached the
  parsers; the existing marker/suffix strips and strptime formats
  already handled the form once the guard let it in, with 12 new
  basic ISO formats added to the parse list. An impossible basic
  ISO week-date datetime ("2025-W53-1T103000"), an out-of-range
  time ("2026-W11-1T256000"), a malformed suffix
  ("2026-W11-1T103000+99:99"), an unknown zone
  ("2026-W11-1T103000 XYZ"), or a malformed marker
  ("2026-W11-1T103000 XM") is left untouched so the gates
  quarantine it normally, as is a week-only form carrying a
  basic ISO time ("2026-W11T103000", no weekday — the same as
  the colon form); the quality gates stay strict and see only
  the normalized value; 2 new tests (suite now 217, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.501s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  differing only in its timestamp column; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  week-date basic ISO-time 2-row CSV: 2 in, 1 governed,
  1 quarantined).

- Nov 16, 2026 build block (9:05 PM run):
  week-only datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  week alone carrying a time ("2026-W11 10:30:00", the way
  scheduling exports write a week with a timestamp) now
  normalizes to the Monday of that week (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date; a no-seconds form
  ("2026-W11 10:30"), a fractional-second form
  ("2026-W11 10:30:00.123"), a timezone-suffixed form
  ("2026-W11 10:30:00Z", "2026-W11 10:30:00 +05:30", or a named
  RFC 2822 zone "2026-W11 10:30:00 GMT"), an AM/PM form
  ("2026-W11 10:30:00 AM", including suffix-before-marker
  "2026-W11 10:30:00Z AM" and marker-before-suffix
  "2026-W11 10:30:00 PM GMT"), a weekday-prefixed form
  ("Sunday, 2026-W11 10:30:00"), and the compact week-only
  spelling ("2026W11 10:30:00", "2026W11T10:30:00") normalize
  the same way, as does the colon-less basic ISO form
  ("2026-W11T103000", including no-seconds, fractional-second,
  timezone-suffixed, space-separated, AM/PM in both orders, and
  attached-marker "2026-W11T103000am" variants); only the date
  part governs, so the hour needs no conversion. This closes the
  gap the Nov 16 9:05 AM run noted: the bare week-only date
  governed while a week carrying a time quarantined (verified by
  probe before the fix — 32 valid forms quarantined) — the guard
  had no week-only datetime alternative, so the value never
  reached the parsers; the time part is now parsed only to
  validate it, and the Monday comes from fromisocalendar. An
  impossible week-only datetime ("2025-W53 10:30:00"), an
  out-of-range time ("2026-W11 25:60:00"), a malformed suffix
  ("2026-W11 10:30:00+99:99"), an unknown zone
  ("2026-W11 10:30:00 XYZ"), or a malformed marker
  ("2026-W11 10:30:00 XM") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and see
  only the normalized value; 3 new tests (suite now 220, all
  passing), and the earlier negative test no longer lists
  "2026-W11T103000" as quarantining — it now governs. Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.580s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  each differing only in its timestamp column; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested on a
  week-only datetime 2-row CSV: 2 in, 1 governed, 1 quarantined).
  Remaining gap noted: the bare compact week-only date
  ("2026W11", no hyphen, no time) still quarantines while the
  hyphenated form ("2026-W11") governs — for a later run.

- Nov 17, 2026 build block (3:05 AM run):
  compact week-only dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  bare compact week alone ("2026W11", the way some scheduling
  exports write a week with no hyphen and no time) now normalizes
  to the Monday of that week (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date, as does a weekday-prefixed
  compact week-only date ("Sunday, 2026W11"); a 53-week year
  ("2020W53") governs as 2020-12-28 and a week 1 that starts in
  the prior year ("2026W01") governs as 2025-12-29. This closes
  the gap the Nov 16 9:05 PM run noted: the bare compact week-only
  date quarantined while the hyphenated form ("2026-W11") governed
  (verified by probe before the fix — 5 valid forms quarantined)
  — the guard had no compact week-only alternative and the parser
  only took the hyphenated form, so the value never reached
  fromisocalendar. An impossible compact week-only date
  ("2025W53", a 52-week year), a week outside 1-53 ("2026W00",
  "2026W54"), a weekday-prefixed compact week-only date with a
  bogus label ("Funday, 2026W11"), or a short week ("2026W1") is
  left untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new tests
  (suite now 222, all passing). Demo re-verified same run (10,000
  in → 1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.484s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines and
  audit.jsonl 10,000 lines, each identical ignoring the timestamp
  column across repeat runs; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a compact week-only
  2-row CSV: 2 in, 1 governed, 1 quarantined).
  Remaining gap noted: two-digit-year week dates ("26W111",
  "26-W11-1", "26W11", "26-W11") still quarantine — probed this
  run, 0 of 6 two-digit-year week forms govern — for a later run.

- Nov 17, 2026 build block (9:05 AM run):
  two-digit-year week dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  week date with a two-digit year ("26W111", "26-W11-1", the week
  alone "26W11" or "26-W11", the way legacy exports write week
  dates) now normalizes to its calendar date (YYYY-MM-DD) and
  governs instead of quarantining as unparseable_date, as does a
  weekday-prefixed form ("Sunday, 26-W11-1"); a week alone is its
  Monday, like "2026-W11". The two-digit year follows Python's %y
  pivot (00-68 read as 2000-2068, 69-99 as 1969-1999), so
  "99-W01-1" governs as 1999-01-04 and "69W111" as 1969-03-10;
  the pivot is taken from strptime itself so it cannot drift from
  the other two-digit-year forms. This closes the gap the Nov 17
  3:05 AM run noted: two-digit-year week dates quarantined while
  the four-digit forms governed (verified by probe before the fix
  — 0 of 6 forms governed) — no branch claimed the two-digit
  spellings, so the values never reached fromisocalendar. An
  impossible two-digit-year week date ("25-W53-1", a 52-week
  year), a weekday outside 1-7 ("26-W11-8"), a week outside 1-53
  ("26-W00", "26-W54"), a short week ("26-W1"), or a
  weekday-prefixed week date with a bogus label ("Funday,
  26-W11-1") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 224, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.596s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  each identical ignoring the timestamp column across repeat runs;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a two-digit-year week-date 2-row CSV: 2 in, 1
  governed, 1 quarantined).
  Remaining gap noted: two-digit-year week-date datetimes
  ("26-W11-1 10:30:00", "26W111T103000", "26-W11 10:30:00") still
  quarantine — probed this run, 0 of 6 forms govern — for a later
  run.

- Nov 17, 2026 build block (3:05 PM run):
  two-digit-year week-date datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  week-date datetime with a two-digit year ("26-W11-1 10:30:00",
  the colon form, or the colon-less basic form "26W111T103000",
  the way legacy exports write week-date datetimes) now
  normalizes to its date part (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date, as do fractional-second,
  timezone-suffixed, space-separated, and AM/PM forms (including
  suffix-before-marker "26-W11-1 10:30:00Z AM" and
  marker-before-suffix "26-W11-1 10:30:00 PM GMT"), attached-marker
  forms ("26W111T103000am"), and weekday-prefixed forms
  ("Sunday, 26-W11-1 10:30:00"), in both week-date spellings; a
  week-only datetime ("26-W11 10:30:00" or "26W11 10:30:00")
  governs as its Monday the same way. The two-digit year follows
  Python's %y pivot (00-68 read as 2000-2068, 69-99 as
  1969-1999), taken from strptime itself so it cannot drift from
  the other two-digit-year forms, and the date part parses via
  fromisocalendar, so no %y/%G strptime mix is needed. This closes
  the gap the Nov 17 9:05 AM run noted: two-digit-year week-date
  datetimes quarantined while the four-digit forms governed
  (verified by probe before the fix — 0 of 6 forms governed) —
  the guard had no two-digit-year datetime alternatives, so the
  values never reached the parser. An impossible two-digit-year
  week-date datetime ("25-W53-1 10:00:00", a 52-week year), an
  out-of-range time ("26-W11-1 25:60:00", "26W111T256000"), a
  malformed suffix ("26-W11-1 10:30:00+99:99"), an unknown zone
  ("26-W11-1 10:30:00 XYZ"), a malformed marker ("26-W11-1
  10:30:00 XM"), or a weekday-prefixed week-date datetime with a
  bogus label ("Funday, 26-W11-1 10:30:00") is left untouched so
  the gates quarantine it normally; the date-only fallback is
  gated on the value still being a bare date after stripping, so
  a datetime whose time failed validation cannot fall through
  and govern as a bare date; the quality gates stay strict and see
  only the normalized value; 2 new tests (suite now 226, all
  passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.488s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  each identical ignoring the timestamp column across repeat runs;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a two-digit-year week-date datetime 2-row CSV:
  2 in, 1 governed, 1 quarantined).
  Remaining gap noted: two-digit-year ordinal dates ("26-074",
  "26074") and their datetimes ("26-074 10:30:00") still
  quarantine — probed this run, 0 of 3 forms govern — for a later
  run.

- Nov 17, 2026 build block (9:05 PM run):
  two-digit-year ordinal (Julian) dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  YYDDD ordinal date ("26074") or the ISO 8601 ordinal form with
  a two-digit year ("26-074"), the way legacy mainframe exports
  write dates, now normalizes to its calendar date (YYYY-MM-DD)
  and governs instead of quarantining as unparseable_date, as do
  weekday-prefixed forms ("Sunday, 26074", "Mon, 26-074") and
  pivot examples ("99074" governs as 1999-03-15, "69074" as
  1969-03-15, "68074" as 2068-03-14). Two-digit-year ordinal
  datetimes ("26-074 10:30:00", the colon form, or the colon-less
  basic form "26074T103000", the way legacy exports write ordinal
  datetimes with a two-digit year) normalize the same way — the
  time part is dropped and only the date part governs — as do
  fractional-second, timezone-suffixed (attached and
  space-separated), named RFC 2822 zone, and AM/PM forms (in both
  orders, attached markers included), and weekday-prefixed forms,
  in both ordinal spellings. The two-digit year follows Python's
  %y pivot (00-68 read as 2000-2068, 69-99 as 1969-1999), taken
  from strptime itself so it cannot drift from the other
  two-digit-year forms. This closes the gap the Nov 17 3:05 PM run
  noted: two-digit-year ordinal dates quarantined while the
  four-digit forms governed (verified by probe before the fix — 0
  of 18 forms governed) — the guard had no two-digit-year ordinal
  alternatives, so the values never reached the parsers. Collision
  resolved and documented: a bare five-digit number now reads as a
  YYDDD ordinal date, so "12345" governs as 2012-12-10 rather than
  quarantining as a bad epoch timestamp — the bad-epoch test now
  uses an eleven-digit ambiguous number ("12345678901") instead,
  and the epoch docstrings note the five-digit exception. An
  impossible two-digit-year ordinal date ("26366" in 2026, which
  has 365 days, or "26000"), an impossible datetime ("26366
  10:00:00 AM"), an out-of-range time ("26-074 25:60:00",
  "26074T256000"), a malformed suffix ("26074 10:30:00+99:99",
  "26-074 10:30:00 AM +99:99"), an unknown zone ("26074 10:30:00
  XYZ"), a malformed marker ("26074 10:30:00 XM"), or a
  weekday-prefixed date with a bogus label ("Funday, 26074") is
  left untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new tests
  (suite now 228, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.531s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  each identical ignoring the timestamp column across repeat runs;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a two-digit-year ordinal-date 2-row CSV:
  2 in, 1 governed, 1 quarantined).
  Adjacent forms probed same run (12 forms — attached
  single-digit-hour marker, fractional-plus-offset colon-less,
  short weekday prefix, suffix-before-marker, marker-before-suffix,
  named zone on colon-less, space-separated colon-less — all govern
  as 2026-03-15); no new gap noted in the ordinal family — both
  year widths now complete.

  Nov 18, 2026 build block (3:05 AM run): no-comma month-name
  dates ("March 15 2026", "Mar 15 2026") now normalize on read
  in `read_claims_csv` (io.py) — the month-first form with no
  comma after the day governs as its calendar date, as do
  ordinal-suffix ("March 15th 2026"), weekday-prefixed
  ("Sunday, March 15 2026"), and two-digit-year ("March 15 26",
  "Mar 15 99" → 1999-03-15) forms, and no-comma month-name
  datetimes (space- or T-separated, no-seconds, fractional,
  timezone-suffixed, named zone, AM/PM in both orders,
  weekday-prefixed) normalize to their date part. Probe verified
  before the fix (0 of 18 valid forms governed) and after (18
  govern as 2026-03-15, 6 invalid quarantine). 2 new tests,
  suite now 230, all passing. Demo re-verified: 10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  governed/quarantine/summary.json byte-identical; audit.csv
  10,001 lines and audit.jsonl 10,000 lines, identical ignoring
  the timestamp column across repeat runs; zero raw member IDs /
  patient names in outputs; runtime 0.642s. CLI smoke test on
  no-comma month-name 2-row CSV: 2 in, 1 governed,
  1 quarantined. README test count updated 224 → 230; PLAN.md +
  README changelogs updated. Remaining gap noted: "15th of
  March 2026" still quarantines — for a later run.

  Nov 18, 2026 build block (9:05 AM run): day-of-month-name
  dates ("15th of March 2026", "15 of Mar 2026") now normalize
  on read in `read_claims_csv` (io.py) — the day-of form with
  or without the ordinal suffix, and with an optional leading
  "the", governs as its calendar date, as do weekday-prefixed
  ("Sunday, 15th of March 2026") and two-digit-year ("15th of
  March 26", "15th of Mar 99" → 1999-03-15) forms, and
  day-of month-name datetimes (space- or T-separated,
  no-seconds, fractional, timezone-suffixed, named zone, AM/PM
  in both orders, weekday-prefixed) normalize to their date
  part. Probe verified before the fix (0 of 18 valid forms
  governed) and after (18 govern as 2026-03-15, 6 invalid
  quarantine). 2 new tests, suite now 232, all passing. Demo
  re-verified: 10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; governed/quarantine/summary.json
  byte-identical; audit.csv 10,001 lines and audit.jsonl
  10,000 lines, identical ignoring the timestamp column across
  repeat runs; zero raw member IDs / patient names in outputs;
  runtime 0.459s. CLI smoke test on day-of-month-name 2-row
  CSV: 2 in, 1 governed, 1 quarantined. README test count
  updated 230 → 232; PLAN.md + README changelogs updated.
  Remaining gap noted: space-separated ISO dates ("2026 03 15")
  still quarantine — for a later run.

- Nov 18, 2026 build block (3:05 PM run):
  space-separated ISO dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a year-first date with spaces instead of hyphens ("2026 03
  15", the way some exports write dates) now normalizes to its
  calendar date (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date, as do single-digit month
  and day forms ("2026 3 15", "2026 03 5" → 2026-03-05) and
  weekday-prefixed forms ("Sunday, 2026 03 15"). Space-separated
  ISO datetimes ("2026 03 15 10:30:00", the space- or
  T-separated form, or a no-seconds form "2026 03 15 10:30")
  normalize the same way — the time part is dropped and only
  the date part governs — as do fractional-second,
  timezone-suffixed (attached and space-separated), named RFC
  2822 zone, and AM/PM forms (in both orders), and
  weekday-prefixed forms. This closes the gap the Nov 18 9:05
  AM run left open: day-of month-name dates ("15th of March
  2026") governed while the space-separated ISO form
  quarantined (verified by probe before the fix — 0 of 18
  valid forms governed). An impossible space-separated ISO
  date ("2026 02 30", "2026 13 15", "2026 03 32"), an
  out-of-range time ("2026 03 15 25:60:00"), an unknown zone
  ("2026 03 15 10:30:00 XYZ"), a malformed marker ("2026 03
  15 10:30:00 XM"), a malformed suffix ("2026 03 15
  10:30:00+99:99"), or a weekday-prefixed date with a bogus
  label ("Funday, 2026 03 15") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 234,
  all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.537s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  each identical ignoring the timestamp column across repeat runs;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a space-separated-ISO-date 2-row CSV:
  2 in, 1 governed, 1 quarantined).
  Remaining gap noted: two-digit-year and non-year-first
  space-separated forms ("26 03 15", "03 15 26", "15 03 26",
  "03 15 2026", "15 03 2026") still quarantine — probed this
  run, 0 of 5 forms govern — for a later run.

- Nov 18, 2026 build block (9:05 PM run):
  two-digit-year and non-year-first space-separated dates
  (read_claims_csv in io.py) — "03 15 26", "15 03 26",
  "03 15 2026", and "15 03 2026" now normalize on read and
  govern as their calendar date, as do single-digit month and
  day forms ("3 5 26" → 2026-03-05) and weekday-prefixed forms
  ("Sunday, 03 15 26"). Two-digit-year and non-year-first
  space-separated datetimes ("03 15 26 10:30:00", the space- or
  T-separated form, or a no-seconds form "03 15 26 10:30")
  normalize the same way — the time part is dropped and only
  the date part governs — as do fractional-second,
  timezone-suffixed (attached and space-separated), named RFC
  2822 zone, and AM/PM forms (in both orders), and
  weekday-prefixed forms. The US form is tried first, so only
  an unambiguous day-first date reads day-first ("26 03 15"
  governs as 2015-03-26, "15 03 26" as 2026-03-15) and there
  is no separate year-first two-digit form — the same
  convention as the two-digit-year dot and underscore forms.
  The two-digit year follows Python's strptime %y pivot
  (00-68 read as 2000-2068, 69-99 as 1969-1999), so
  "03 15 99" governs as 1999-03-15 and "03 15 68" as
  2068-03-15. This closes the gap the Nov 18 3:05 PM run left
  open: space-separated ISO dates ("2026 03 15") governed
  while the two-digit-year and non-year-first forms
  quarantined (verified by probe before the fix — 0 of 14
  valid forms governed, 3 of 3 invalid quarantined). An
  impossible two-digit date ("02 30 26", "03 32 26"), a
  day-first read giving an impossible month ("13 15 26"), an
  out-of-range time ("03 15 26 25:60:00"), an unknown zone
  ("03 15 26 10:30:00 XYZ"), a malformed marker ("03 15 26
  10:30:00 XM"), a malformed suffix ("03 15 26 10:30:00+99:99"),
  or a weekday-prefixed date with a bogus label ("Funday,
  03 15 26") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 236, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.127s; CLI governed,
  quarantine, and summary.json outputs byte-identical to a
  pre-change run this run; audit.csv 10,001 lines and audit.jsonl
  10,000 lines, each identical ignoring the timestamp column
  across repeat runs; zero raw member IDs, zero patient names in
  all outputs; CLI smoke-tested on a two-digit-year
  space-separated-date 2-row CSV: 2 in, 1 governed,
  1 quarantined).
  Remaining gap noted: year-month-only ("2026 03") and
  four-digit-year non-year-first dot dates ("03.15.2026")
  still quarantine — probed this run, 0 of 2 forms govern —
  for a later run.

- Nov 19, 2026 build block (3:05 AM run):
  four-digit-year non-year-first dot dates (read_claims_csv in
  io.py) — "03.15.2026" and "15.03.2026" now normalize on read
  and govern as their calendar date, as do single-digit month
  and day forms and weekday-prefixed forms ("Sunday,
  03.16.2026"). Four-digit-year non-year-first dot datetimes
  ("03.15.2026 10:30:00", the space- or T-separated form, or a
  no-seconds form) normalize the same way — the time part is
  dropped and only the date part governs — as do
  fractional-second, timezone-suffixed (attached and
  space-separated), named RFC 2822 zone, and AM/PM forms (in
  both orders), and weekday-prefixed forms. The US form is
  tried first, so only an unambiguous day-first date reads
  day-first ("03.04.2026" governs as 2026-03-04, "15.03.2026"
  as 2026-03-15) and a leading component above 12 reads
  day-first ("26.03.2015" governs as 2015-03-26) — the same
  convention as the two-digit-year dot forms. This closes one
  half of the gap the Nov 18 9:05 PM run left open (verified by
  probe before the fix — 0 of 8 valid forms governed, 5 of 5
  invalid quarantined). The other half is closed by decision,
  not by code: a year-month-only value ("2026 03") carries no
  day, so there is no calendar date to govern — mapping it to
  the 1st of the month would fabricate a service date, which a
  fail-closed governance framework must not do — so it stays
  quarantined as unparseable_date (verified this run: 0
  governed, 1 quarantined). An impossible four-digit-year dot
  date ("02.30.2026"), a malformed suffix ("03.15.2026
  10:30:00+99:99"), an unknown zone ("03.15.2026 10:30:00
  XYZ"), or a weekday-prefixed date with a bogus label
  ("Funday, 03.15.2026") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 238,
  all passing). The fractional-second trap was re-checked:
  "03-15-2026 10:30:00.123Z" and "2026-03-15T09:00:00.123Z"
  still govern through their own branches, not the dot branch.
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.572s; governed,
  quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines and audit.jsonl
  10,000 lines; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a four-digit-year dot-date 2-row
  CSV: 2 in, 1 governed, 1 quarantined).

- Nov 19, 2026 build block (9:05 AM run):
  four-digit-year non-year-first underscore dates
  (read_claims_csv in io.py) — "03_15_2026" and "15_03_2026"
  now normalize on read and govern as their calendar date, as
  do single-digit month and day forms ("3_5_2026" →
  2026-03-05) and weekday-prefixed forms ("Sunday,
  03_16_2026"). Four-digit-year non-year-first underscore
  datetimes ("03_15_2026 10:30:00", the space- or T-separated
  form, or a no-seconds form) normalize the same way — the
  time part is dropped and only the date part governs — as do
  fractional-second, timezone-suffixed (attached and
  space-separated), named RFC 2822 zone, and AM/PM forms (in
  both orders), and weekday-prefixed forms. The US form is
  tried first, so only an unambiguous day-first date reads
  day-first ("03_04_2026" governs as 2026-03-04, "15_03_2026"
  as 2026-03-15) and a leading component above 12 reads
  day-first ("26_03_2015" governs as 2015-03-26) — the same
  convention as the four-digit-year dot forms. This closes
  the gap the Nov 19 3:05 AM run left open: four-digit-year
  non-year-first dot dates ("03.15.2026") governed while the
  underscore forms quarantined (verified by probe before the
  fix — 0 of 6 valid forms governed). An impossible four-digit-year underscore
  date ("02_30_2026"), a day-first read giving an impossible
  month ("13_15_2026"), an out-of-range time ("03_15_2026
  25:60:00"), an unknown zone ("03_15_2026 10:30:00 XYZ"),
  a malformed suffix ("03_15_2026 10:30:00+99:99"), or a
  weekday-prefixed date with a bogus label ("Funday,
  03_15_2026") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 240, all
  passing). The year-month-only form ("2026_03") carries no
  day, so there is no calendar date to govern — mapping it to
  the 1st of the month would fabricate a service date, which
  a fail-closed governance framework must not do — so it
  stays quarantined as unparseable_date (verified this run:
  0 governed, 1 quarantined), the same decision as the
  "2026 03" form. Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.450s; governed, quarantine, and summary.json
  outputs byte-identical to a pre-run run this run; audit.csv
  10,001 lines and audit.jsonl 10,000 lines; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested
  on a four-digit-year underscore-date 2-row CSV: 2 in, 1
  governed, 1 quarantined).
  Remaining gap noted: compact non-year-first dates
  ("03152026", "15032026") still quarantine — probed this
  run, 0 of 2 forms govern — for a later run.

- Nov 19, 2026 build block (3:05 PM run):
  four-digit-year non-year-first compact dates
  (read_claims_csv in io.py) — "03152026" and "15032026"
  now normalize on read and govern as their calendar date, as
  do weekday-prefixed forms ("Sunday, 03152026").
  Four-digit-year non-year-first compact datetimes
  ("03152026 10:30:00", the space- or T-separated form, or a
  no-seconds form) normalize the same way — the time part is
  dropped and only the date part governs — as do
  fractional-second, timezone-suffixed (attached and
  space-separated), named RFC 2822 zone, and AM/PM forms (in
  both orders, attached-marker included), colon-less basic ISO
  forms ("03152026T103000", "03152026 103000"), and
  weekday-prefixed forms. The US form is tried first, so only
  an unambiguous day-first date reads day-first ("03042026"
  governs as 2026-03-04, "15032026" as 2026-03-15) and a
  leading component above 12 reads day-first ("26032015"
  governs as 2015-03-26) — the same convention as the
  four-digit-year underscore forms; the year-first compact
  form keeps priority, so a value valid both ways ("01120315")
  still takes its year-first reading. This closes the gap the
  Nov 19 9:05 AM run left open (verified by probe before the
  fix — 0 of 8 valid forms governed). An impossible
  four-digit-year compact date ("02302026"), a day-first read
  giving an impossible month ("13152026"), an out-of-range
  time ("03152026 25:60:00"), an unknown zone ("03152026
  10:30:00 XYZ"), a malformed suffix ("03152026
  10:30:00+99:99"), a malformed marker ("03152026 10:30:00
  XM"), or a weekday-prefixed date with a bogus label
  ("Funday, 03152026") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 242,
  all passing). The full probe matrix this run: 22 of 23 valid
  forms govern end-to-end; the 23rd ("01120315") normalizes to
  "112-03-15" on read but the gates then quarantine it, since
  strftime does not zero-pad years below 1000 and the gate's
  %Y expects exactly four digits — pre-existing year-first
  behavior, not a regression from this block. Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.447s; governed, quarantine,
  and summary.json outputs stable across two runs this run;
  audit.csv 10,001 lines and audit.jsonl 10,000 lines; zero
  raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a four-digit-year compact-date 2-row CSV: 2
  in, 1 governed, 1 quarantined).
  Remaining gap noted: a year-first compact date whose year
  is below 1000 ("01120315") normalizes on read as
  "112-03-15" but the gates quarantine it, since the gate's
  %Y expects exactly four digits — a later run must decide
  whether to zero-pad the normalized year or leave the
  fail-closed quarantine in place.

- Nov 19, 2026 build block (9:05 PM run):
  sub-1000-year dates (read_claims_csv in io.py) — a
  normalized date in a year below 1000 now governs instead of
  quarantining: strftime("%Y") does not zero-pad such years,
  so "01120315" came out as "112-03-15" and the gates (which
  need exactly four year digits) quarantined it. The short year
  is now padded back to four digits on read, once, at the point
  rows are collected, so the fix covers every date form at once
  — compact ("01120315" governs as 0112-03-15), slash
  ("0112/03/15", "03/15/0112"), dot ("0112.03.15",
  "03.15.0112"), underscore ("0112_03_15", "03_15_0112"), and
  ISO datetimes ("0112-03-15 10:30:00"); an already-ISO
  "0112-03-15" governed before and still does. This closes the
  gap the Nov 19 3:05 PM run left open (verified by probe
  before the fix — 1 of 11 valid forms governed, the other 10
  quarantined on the short year; after the fix all 11 govern
  end-to-end). An ambiguous compact value ("03150112") keeps
  its year-first reading and governs as 0315-01-12, and a
  compact value whose year-first reading is impossible
  ("01120230") takes the non-year-first fallback and governs
  as 0230-01-12; an impossible date in a sub-1000 year
  ("0112-02-30", "02/30/0112") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 244,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.639s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines
  and audit.jsonl 10,000 lines; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  sub-1000-year 2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 20, 2026 build block (3:05 AM run):
  fractional-second epoch timestamps (read_claims_csv in
  io.py) — a service_date written as a Unix epoch carrying a
  fractional part ("1710460800.5", "1710460800.123"), the way
  high-resolution API and database exports write timestamps
  as a float, now converts to its UTC date (YYYY-MM-DD) and
  governs instead of quarantining as unparseable_date; the
  sub-second part is dropped and only the whole count is
  scaled, so seconds ("1710460800.5"), milliseconds
  ("1710460800000.25"), microseconds
  ("1710460800000000.5"), and nanoseconds
  ("1710460800000000000.5") all govern as 2024-03-15, as does
  a non-midnight fractional epoch ("1710500000.999"), and the
  window bounds are inclusive ("946684800.0" governs as
  2000-01-01, "4102444800000.999" as 2100-01-01). This closes
  a gap found by probe before the fix — 0 of 4 fractional
  epoch forms governed. A fractional epoch outside the
  2000-01-01..2100-01-01 window ("710460800.5" reads as 1992,
  "9999999999999999999.5" as 2286), a fractional number whose
  whole part has an ambiguous length ("17104608000.5",
  eleven digits; "17104608000000.5", fourteen digits;
  "17104608000000000.5", seventeen digits), or a value that
  is not plain digits-dot-digits ("1710460800.",
  "1710460800.5x", ".5") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 246,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.544s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines
  and audit.jsonl 10,000 lines, differing only in their
  timestamp columns; zero raw member IDs, zero patient names
  in all outputs; CLI smoke-tested on a fractional-epoch
  3-row CSV: 3 in, 2 governed, 1 quarantined).

- Nov 20, 2026 build block (9:05 AM run):
  lowercase ISO datetimes (read_claims_csv in io.py) — a
  service_date written as an ISO 8601 datetime in lowercase
  ("2026-03-15t10:30:00z", the way some exports write ISO
  timestamps) now normalizes to its date part (YYYY-MM-DD) and
  governs instead of quarantining as unparseable_date: the ISO
  branch guard now also accepts a lowercase "t", and a trailing
  lowercase "z" is stripped as "Z" before parsing (the "T"
  formats already matched case-insensitively, which is why only
  the spaced AM/PM form governed before). This closes the gap
  the 3:05 AM run left open (verified by probe before the fix —
  1 of 9 lowercase forms governed, the spaced AM/PM form only;
  after the fix all 10 forms in the new test govern end-to-end):
  "2026-03-15t10:30:00z", "2026-03-15t10:30:00",
  "2026-03-15T09:00:00z", "2026-03-15 10:30:00z",
  "2026-03-15t10:30:00.123z", "2026-03-15t10:30:00+05:30",
  "2026-03-15t10:30", "2026-03-15t10:30:00am",
  "Sunday, 2026-03-16t10:30:00z", and "2026 03 15t10:30:00".
  An impossible lowercase date ("2026-02-30t10:30:00z"), a
  malformed offset ("2026-03-15t10:30:00+99:99"), an unknown
  zone ("2026-03-15t10:30:00 xyz"), or a malformed marker
  ("2026-03-15t10:30:00 xm") is left untouched so the gates
  quarantine it normally, as is a colon-less time
  ("2026-03-15T103000"); the quality gates stay strict and see
  only the normalized value; 2 new tests (suite now 248, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.530s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines
  and audit.jsonl 10,000 lines, differing only in their
  timestamp columns; zero raw member IDs, zero patient names
  in all outputs; CLI smoke-tested on a lowercase-ISO 3-row
  CSV: 3 in, 2 governed, 1 quarantined).

- Nov 20, 2026 build block (3:05 PM run):
  lowercase-z slash datetimes (read_claims_csv in io.py) — a
  service_date written as a slash datetime carrying a lowercase
  "z" designator ("03/15/2026 10:30:00z", the way some exports
  write slash timestamps) now has the "z" stripped as "Z" in
  the slash timezone branch and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date: the slash branch guard already accepted a
  lowercase "t" separator (strptime literals match
  case-insensitively, which is why "03/15/2026t10:30:00"
  governed before), so only the trailing "z" needed the fix.
  This closes the gap the 9:05 AM run left open (verified by
  probe before the fix — 0 of 6 lowercase-z slash forms
  governed; after the fix all 10 forms in the new test govern
  end-to-end): "03/15/2026 10:30:00z",
  "03/15/2026t10:30:00z", "15/03/2026 10:30:00z",
  "03/15/2026 10:30:00.123z", "03/15/2026 10:30:00 z",
  "03/15/2026T09:00:00z", "2026/03/15 10:30:00z",
  "03/15/26 10:30:00z", "Sunday, 03/16/2026 10:30:00z", and
  "03/15/2026 10:30:00 am z". An impossible lowercase-z date
  ("02/30/2026 10:00:00z"), a malformed offset ("03/15/2026
  10:30:00.123+99:99"), an unknown zone ("03/15/2026 10:30:00
  xyz"), or a bogus weekday label ("Funday, 03/15/2026
  10:30:00z") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 250, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 0.516s;
  governed, quarantine, and summary.json outputs byte-identical
  to pre-run outputs; audit.csv 10,001 lines and audit.jsonl
  10,000 lines, differing only in their timestamp columns;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a lowercase-z slash 3-row CSV: 3 in,
  2 governed, 1 quarantined).

- Nov 20, 2026 build block (9:05 PM run):
  lowercase-z dot datetimes (read_claims_csv in io.py) — a
  service_date written as a dot datetime carrying a lowercase
  "z" designator ("2026.03.15 10:30:00z", the way some exports
  write dot timestamps) now has the "z" stripped as "Z" in
  the dot timezone branch and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date: the dot branch guard already accepted a
  lowercase "t" separator (strptime literals match
  case-insensitively, which is why "2026.03.15t10:30:00"
  governed before), so only the trailing "z" needed the fix.
  This closes the gap the 3:05 PM run left open (verified by
  probe before the fix — 0 of 6 lowercase-z dot forms
  governed; after the fix all 10 forms in the new test govern
  end-to-end): "2026.03.15 10:30:00z",
  "2026.03.15t10:30:00z", "03.15.2026 10:30:00z",
  "2026.03.15 10:30:00.123z", "2026.03.15 10:30:00 z",
  "2026.03.15T09:00:00z", "15.03.2026 10:30:00z",
  "03.15.26 10:30:00z", "Sunday, 2026.03.16 10:30:00z", and
  "2026.03.15 10:30:00 am z". An impossible lowercase-z date
  ("2026.02.30 10:00:00z"), a malformed offset ("2026.03.15
  10:30:00.123+99:99"), an unknown zone ("2026.03.15 10:30:00
  xyz"), or a bogus weekday label ("Funday, 2026.03.15
  10:30:00z") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 252, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 0.459s;
  governed, quarantine, and summary.json outputs byte-identical
  to pre-run outputs; audit.csv 10,001 lines and audit.jsonl
  10,000 lines, differing only in their timestamp columns;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a lowercase-z dot 3-row CSV: 3 in,
  2 governed, 1 quarantined).

- Nov 21, 2026 build block (3:05 AM run):
  lowercase-z underscore datetimes (read_claims_csv in io.py) — a
  service_date written as an underscore datetime carrying a lowercase
  "z" designator ("2026_03_15 10:30:00z", the way some exports
  write underscore timestamps) now has the "z" stripped as "Z" in
  the underscore timezone branch and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date: the underscore branch guard already accepted a
  lowercase "t" separator (strptime literals match
  case-insensitively, which is why "2026_03_15t10:30:00"
  governed before), so only the trailing "z" needed the fix.
  This closes the gap the 9:05 PM run left open (verified by
  probe before the fix — 1 of 10 lowercase-z underscore forms
  governed, the "am z" form only; after the fix all 10 forms in
  the new test govern end-to-end): "2026_03_15 10:30:00z",
  "2026_03_15t10:30:00z", "03_15_2026 10:30:00z",
  "2026_03_15 10:30:00.123z", "2026_03_15 10:30:00 z",
  "2026_03_15T09:00:00z", "15_03_2026 10:30:00z",
  "03_15_26 10:30:00z", "Sunday, 2026_03_16 10:30:00z", and
  "2026_03_15 10:30:00 am z". An impossible lowercase-z date
  ("2026_02_30 10:00:00z"), a malformed offset ("2026_03_15
  10:30:00.123+99:99"), an unknown zone ("2026_03_15 10:30:00
  xyz"), or a bogus weekday label ("Funday, 2026_03_15 10:30:00z")
  is left untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 254, all passing). Demo re-verified same
  run (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.813s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines and audit.jsonl 10,000 lines, differing
  only in their timestamp columns; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
- Nov 21, 2026 build block (9:05 AM run):
  lowercase-z compact datetimes (read_claims_csv in io.py) — a
  service_date written as a compact datetime carrying a lowercase
  "z" designator ("20260315T103000z", the way some API exports
  write compact datetimes) now has the "z" stripped as "Z" in
  the compact timezone branch and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date: the compact branch guard already accepted a
  lowercase "t" separator (strptime literals match
  case-insensitively, which is why "20260315t103000"
  governed before), so only the trailing "z" needed the fix.
  This closes the gap the 3:05 AM run left open (verified by
  probe before the fix — 0 of 10 lowercase-z compact forms
  governed; after the fix all 10 forms in the new test govern
  end-to-end): "20260315T103000z", "20260315t103000z",
  "20260315 10:30:00z", "20260315T103000.123z",
  "20260315 10:30:00 z", "20260315T09:00:00z",
  "20260315T1030z", "20260315 10:30z",
  "Sunday, 20260316T103000z", and "20260315 10:30:00z AM". An
  impossible lowercase-z date ("20260230T103000z"), a malformed
  offset ("20260315T103000+99:99"), an unknown zone
  ("20260315T103000 xyz"), a bogus weekday label ("Funday,
  20260315T103000z"), or an out-of-range time
  ("20260315T256000z") is left untouched so the gates quarantine
  it normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 256, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.970s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  differing only in their timestamp columns; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  lowercase-z compact 3-row CSV: 3 in, 2 governed,
  1 quarantined).

- Nov 21, 2026 build block (3:05 PM run):
  lowercase month names (read_claims_csv in io.py) — a
  service_date written with a month name in lowercase ("mar 15,
  2026" or "15 march 2026", the way some exports write month
  names without capitals) now normalizes to ISO form (YYYY-MM-DD)
  on read and governs instead of quarantining as
  unparseable_date: the month-name dispatch guard matched month
  names case-sensitively, so a lowercase month never reached the
  branch, while strptime %b/%B already matches
  case-insensitively — only the guard needed the fix. Probe
  before the fix: 0 of 11 lowercase month-name forms governed;
  after the fix all 10 forms in the new test govern end-to-end:
  "mar 15, 2026", "15 mar 2026", "march 15, 2026",
  "15 march 2026", "mar-15-2026", "15-mar-2026",
  "march 15 2026", "mar 15, 2026 10:30:00",
  "15th of march 2026", and "sunday, mar 16, 2026". An
  impossible lowercase month-name date ("feb 30, 2026"), an
  unknown zone ("mar 15, 2026 10:30:00 xyz"), a bogus weekday
  label ("funday, mar 15, 2026"), an impossible day
  ("mar 32, 2026"), or a lowercase-z month-name datetime
  ("mar 15, 2026 10:30:00z" — the timezone strip in this branch
  still takes only an uppercase "Z", the next gap) is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 258, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.662s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines and audit.jsonl 10,000 lines; zero raw
  member IDs, zero patient names in all outputs; CLI
  smoke-tested on a lowercase month-name 2-row CSV: 2 in,
  1 governed, 1 quarantined).

- Nov 21, 2026 build block (9:05 PM run):
  lowercase-z month-name datetimes (read_claims_csv in io.py)
  — a service_date written with a month name and a lowercase
  "z" suffix ("mar 15, 2026 10:30:00z" or "15 mar 2026
  10:30:00z", the way some exports write zoned month-name
  timestamps without capitals) now normalizes to ISO form
  (YYYY-MM-DD) on read and governs instead of quarantining as
  unparseable_date: the timezone strip in the month-name branch
  took only an uppercase "Z", so a lowercase "z" was never
  stripped. Probe before the fix: 1 of 12 lowercase-z
  month-name datetime forms governed (only "mar 15, 2026
  10:30:00 am z", via the AM/PM marker-suffix step, which
  already matches case-insensitively); after the fix all 12
  forms in the new test govern end-to-end: "mar 15, 2026
  10:30:00z", "Mar 15, 2026 10:30:00z", "mar 15, 2026
  10:30:00 z", "15 mar 2026 10:30:00z", "mar 15, 2026T10:30:00z",
  "mar 15, 2026 10:30:00.123z", "Mar 15, 2026 10:30:00z AM",
  "mar 15, 2026 10:30:00 am z", "sunday, mar 16, 2026
  10:30:00z", "15th of march 2026 10:30:00z",
  "mar-15-2026 10:30:00z", and "mar 15, 26 10:30:00z". An
  impossible lowercase-z month-name datetime ("feb 30, 2026
  10:00:00z"), a malformed suffix ("mar 15, 2026 10:30:00+99:99"),
  an out-of-range time ("mar 15, 2026 25:30:00z"), a doubled
  suffix ("mar 15, 2026 10:30:00zz"), or a bogus weekday label
  ("funday, mar 15, 2026 10:30:00z") is left untouched so the
  gates quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  260, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.701s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines and audit.jsonl 10,000 lines, differing only in their
  timestamp columns; zero raw member IDs, zero patient names
  in all outputs; CLI smoke-tested on a lowercase-z
  month-name 2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 22, 2026 build block (3:05 AM run):
  lowercase-w ISO week dates (read_claims_csv in io.py) — a
  service_date written with a lowercase "w" week designator
  ("2026-w11-1", "2026w111", "2026-w11", "2026w11", or the
  two-digit-year "26-w11-1", "26w111", "26-w11", "26w11", the way
  some exports write ISO week dates without capitals) now
  normalizes to its calendar date and governs instead of
  quarantining as unparseable_date: the bare-date guard
  alternatives matched the designator case-sensitively, so a
  lowercase "w" never reached the parsers, while the datetime
  alternatives already matched either case — which is why
  week-date datetimes such as "2026-w11-1 10:30:00" governed
  while every bare lowercase-w form quarantined. Probe before
  the fix: 0 of 7 bare lowercase-w forms governed; after the
  fix all 17 forms in the new test govern end-to-end:
  "2026-w11-1", "2026w111", "2026-w11", "2026w11",
  "2026-w11 10:30:00", "2026-w11T103000", "2026-w11 10:30:00
  AM", "Sunday, 2026-w11-1", "26-w11-1", "26w111", "26-w11",
  "26w11", "26-w11 10:30:00", "26-w11-1 10:30:00",
  "26w111T103000", "99-w01-1" (1999-01-04), and "69w111"
  (1969-03-10). The week-only datetimes needed the same
  case-insensitive match in the body (their fullmatch checks
  took only an uppercase "W"), and the two-digit-year body
  needed it on its datetime, week-only datetime, and bare-date
  checks too, since it parses via fromisocalendar with
  position-based slicing rather than strptime. An impossible
  lowercase-w week date ("2025-w53-1", "25-w53-1"), a weekday
  outside 1-7 ("2026-w11-8", "26-w11-8"), a week outside 1-53
  ("2026-w00", "26-w00"), a bogus weekday label ("Funday,
  2026-w11-1"), an out-of-range time ("2026-w11-1 25:60:00"),
  a malformed marker ("2026-w11-1 10:30:00 XM"), or a malformed
  suffix ("2026-w11-1 10:30:00+99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  262, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.455s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines and audit.jsonl 10,000 lines, differing only in their
  timestamp columns; zero raw member IDs, zero patient names
  in all outputs; CLI smoke-tested on a lowercase-w week-date
  3-row CSV: 3 in, 2 governed, 1 quarantined). Next gap noted:
  lowercase-z week-date datetimes ("2026-W11-1 10:30:00z")
  still quarantine — the trailing-"Z" strip in the week-date
  bodies takes only an uppercase "Z".

- Nov 22, 2026 build block (9:05 AM run):
  lowercase-z ISO week-date datetimes (read_claims_csv in io.py) — a
  week-date datetime carrying a lowercase "z" zone designator
  ("2026-W11-1 10:30:00z", "2026-W11-1T103000z", "2026-W11 10:30:00z",
  "2026-W11-1 10:30:00 z", "2026-W11-1 10:30:00z AM", "Sunday,
  2026-W11-1 10:30:00z", or the two-digit-year "26-W11-1 10:30:00z",
  "26W111T103000z", "26-W11 10:30:00z", "26-W11-1 10:30:00z AM", the
  way some exports write the UTC designator without capitals) now
  normalizes to its calendar date and governs instead of quarantining
  as unparseable_date: the trailing-"Z" strip in both week-date bodies
  (four-digit and two-digit year) took only an uppercase "Z", while
  the guards and the AM/PM-suffix strip already matched either case —
  which is why "2026-W11-1 10:30:00 AM z" already governed while every
  other lowercase-z week-date datetime quarantined. Probe before the
  fix: 1 of 12 forms governed; after the fix all 12 forms in the new
  test govern end-to-end, all to 2026-03-09, including the combined
  lowercase-w + lowercase-z form "2026-w11-1 10:30:00z". An impossible
  lowercase-z week date ("2025-W53-1 10:30:00z", "25-W53-1 10:30:00z"),
  a weekday outside 1-7 ("2026-W11-8 10:30:00z", "26-W11-8 10:30:00z"),
  a week outside 1-53 ("2026-W00 10:30:00z", "26-W00 10:30:00z"), a
  bogus weekday label ("Funday, 2026-W11-1 10:30:00z"), an out-of-range
  time ("2026-W11-1 25:60:00z"), a malformed marker ("2026-W11-1
  10:30:00z XM"), or a doubled suffix ("2026-W11-1 10:30:00zz") is left
  untouched so the gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests (suite now
  264, all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime 0.557s;
  governed, quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  differing only in their timestamp columns; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a lowercase-z
  week-date 3-row CSV: 3 in, 2 governed, 1 quarantined). Next gap noted:
  lowercase-z ordinal datetimes ("2026-074 10:30:00z",
  "2026074T103000z", "2026-074T103000z") and lowercase-z day-first /
  month-first hyphen datetimes ("15-03-2026 10:30:00z",
  "03-15-2026 10:30:00z") still quarantine — the trailing-"Z" strips
  in the ordinal and hyphen bodies take only an uppercase "Z"
  (verified by probe: the uppercase forms govern to 2026-03-15).

- Nov 22, 2026 build block (9:05 PM run):
  lowercase-z ordinal, hyphen, and two-digit compact datetimes
  (read_claims_csv in io.py) — an ordinal datetime carrying a
  lowercase "z" zone designator ("2026-074 10:30:00z",
  "2026074T103000z", "2026-074T103000z", "2026-074 10:30:00 z",
  "2026-074 10:30:00z AM", "Sunday, 2026-074 10:30:00z", or the
  two-digit-year "26-074 10:30:00z", "26074T103000z",
  "26-074T103000z", "26074 10:30:00z AM"), a day-first /
  month-first hyphen datetime ("15-03-2026 10:30:00z",
  "03-15-2026 10:30:00z", "03-15-2026 10:30:00 z",
  "03-15-2026 10:30:00z AM", "Sunday, 03-15-2026 10:30:00z", or
  the two-digit-year "15-03-26 10:30:00z", "03-15-26 10:30:00z"),
  and a two-digit compact datetime ("031526 10:30:00z",
  "031526T103000z", "031526 10:30:00 z", "031526 10:30:00z AM",
  "Sunday, 031526 10:30:00z", "150326 10:30:00z", the way some
  exports write the UTC designator without capitals) now
  normalizes to its calendar date and governs instead of
  quarantining as unparseable_date: the trailing-"Z" strips in
  the ordinal bodies (four-digit and two-digit year), the hyphen
  body, and the two-digit compact body took only an uppercase
  "Z", while the guards and the AM/PM-suffix strips already
  matched either case. Probe before the fix: 0 of 10 ordinal,
  0 of 9 hyphen, and 0 of 6 compact lowercase-z forms governed;
  after the fix all 23 forms in the new test govern end-to-end,
  all to 2026-03-15. An impossible lowercase-z ordinal date
  ("2026-366 10:30:00z", "26-366 10:30:00z"), a doubled suffix
  ("2026074 10:30:00zz", "26074 10:30:00zz", "031526 10:30:00zz"),
  a malformed suffix ("2026-074 10:30:00+99:99", "031526
  10:30:00+99:99"), a bogus weekday label ("Funday, 2026-074
  10:30:00z"), an impossible hyphen date ("02-30-2026 10:30:00z",
  "15-13-2026 10:30:00z"), a malformed marker ("03-15-2026
  10:30:00 XM"), or an impossible compact date ("023026
  10:30:00z") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 266, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.589s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  differing only in their timestamp columns; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  lowercase-z ordinal/hyphen 3-row CSV: 3 in, 2 governed, 1
  quarantined). Next gap noted: colon-less hyphen times without
  seconds ("03-15-2026T1030z") and space-separated colon-less
  times ("03-15-2026 103000z") still quarantine — the guard
  admits six-digit T-separated times only (verified by probe:
  0 of 4 such forms govern).
- Nov 23, 2026 build block (3:05 AM run):
  colon-less T-separated numeric hyphen datetimes
  (read_claims_csv in io.py) — a hyphen datetime whose time has
  no colons ("03-15-2026T103000Z", "15-03-2026T103000z", or the
  two-digit-year "03-15-26T103000z", the way compact-timestamp
  exports write hyphen datetimes) now normalizes to its calendar
  date and governs instead of quarantining as unparseable_date:
  the hyphen guard and format list had no colon-less time
  alternative, so every such form quarantined in either case.
  Four new guard arms admit a T followed by six digits
  (fractional seconds and a zone suffix optional, AM/PM forms
  included), and the %H%M%S formats parse the colon-less time.
  Probe before the fix: 0 of 20 forms governed; after the fix
  20 of the 21 forms in the new test govern to 2026-03-15 and
  the year-first two-digit form "26-03-15T103000z" governs as
  2015-03-26, following the existing no-separate-year-first-form
  rule. An impossible colon-less hyphen date
  ("02-30-2026T103000z", "15-13-2026T103000z"), a doubled suffix
  ("03-15-2026T103000zz", "03-15-2026T103000.123zz"), a
  malformed suffix ("03-15-2026T103000+99:99",
  "03-15-2026T103000 AM +99:99"), a bogus weekday label
  ("Funday, 03-15-2026T103000z"), a malformed marker
  ("03-15-2026T103000 XM"), an unknown zone
  ("03-15-2026T103000 XYZ"), or a wrong-length time
  ("03-15-2026T10300z", "03-15-2026T1030000z") is left untouched
  so the gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests (suite
  now 268, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.488s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines and
  audit.jsonl 10,000 lines, differing only in their timestamp
  columns; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a colon-less T-separated hyphen
  3-row CSV: 3 in, 2 governed, 1 quarantined). Next gap noted:
  colon-less hyphen times without seconds ("03-15-2026T1030z")
  and space-separated colon-less times ("03-15-2026 103000z")
  still quarantine — the guard admits six-digit T-separated
  times only (verified by probe: 0 of 4 such forms govern).
- Nov 23, 2026 build block (9:05 AM run):
  no-seconds colon-less T-separated numeric hyphen datetimes
  and space-separated colon-less numeric hyphen datetimes
  (read_claims_csv in io.py) — a hyphen datetime whose time has
  no seconds and no colons ("03-15-2026T1030z",
  "15-03-2026T1030z", or the two-digit-year "03-15-26T1030z")
  or whose colon-less time is space-separated ("03-15-2026
  103000z", "03-15-2026 1030z", two-digit-year forms included)
  now normalizes to its calendar date and governs instead of
  quarantining as unparseable_date: the hyphen guard admitted
  six-digit T-separated times only, so every no-seconds and
  space-separated colon-less hyphen form quarantined. Twelve
  new guard arms admit a T followed by four digits and a space
  followed by six or four digits (fractional seconds on the
  six-digit space form, zone suffix and AM/PM forms included),
  and the %H%M / %H%M%S formats parse the colon-less times.
  Probe before the fix: 0 of 29 forms governed; after the fix
  28 of the 29 forms in the probe govern to 2026-03-15 and only
  the fractional-second no-seconds form ("03-15-2026T1030.123z")
  still quarantines, by design. An impossible no-seconds or
  space-separated colon-less hyphen date ("02-30-2026T1030z",
  "02-30-2026 103000z"), a doubled suffix
  ("03-15-2026T1030zz", "03-15-2026 103000zz"), a malformed
  suffix ("03-15-2026T1030+99:99",
  "03-15-2026 103000+99:99"), a bogus weekday label ("Funday,
  03-15-2026T1030z"), a malformed marker ("03-15-2026T1030 XM",
  "03-15-2026 103000 XM"), an unknown zone
  ("03-15-2026T1030 XYZ", "03-15-2026 103000 XYZ"), or a
  wrong-length time ("03-15-2026T10300z",
  "03-15-2026T1030000z", "03-15-2026 10300z",
  "03-15-2026 1030000z") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and see
  only the normalized value; 2 new tests (suite now 270, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.421s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines and
  audit.jsonl 10,000 lines, differing only in their timestamp
  columns; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a no-seconds / space-separated
  colon-less hyphen 3-row CSV: 3 in, 2 governed, 1 quarantined).
  No further gap found in this family this run: adjacent variants
  probed after the fix already govern — lowercase-t separator
  ("03-15-2026t103000z", "03-15-2026t1030z", 4 of 4), attached
  markers ("03-15-2026 103000am", "03-15-2026T1030am"), colon-less
  offsets ("03-15-2026T1030+0530", "03-15-2026 103000-0500"), a
  bare fractional six-digit space form ("03-15-2026 103000.123"),
  and AM/PM with a named zone ("03-15-2026 103000 AM GMT",
  "03-15-2026T1030 AM EST"); the fractional no-seconds space form
  ("03-15-2026 1030.123z") still quarantines, by design, matching
  the T-separated form.
- Nov 23, 2026 build block (3:05 PM run):
  Colon-less slash datetimes now normalize on read
  (read_claims_csv in io.py) — a slash datetime whose time has
  no colons ("03/15/2026T103000z", "15/03/2026T103000z", or the
  two-digit-year "03/15/26T103000z", the way compact-timestamp
  exports write slash datetimes) now normalizes to its calendar
  date and governs instead of quarantining as unparseable_date:
  the slash datetime formats had no colon-less alternative, so
  every such form quarantined. Thirty new %H%M%S / %H%M /
  %H%M%S.%f formats (T- and space-separated, in all five slash
  date orders) were added to both the plain and the
  timezone-stripped slash datetime format lists. Probe before
  the fix: 0 of 42 forms governed; after the fix all 42 govern
  to 2026-03-15. An impossible colon-less slash datetime
  ("02/30/2026T103000z"), a doubled suffix
  ("03/15/2026T103000zz"), a malformed suffix
  ("03/15/2026T103000+99:99"), a bogus weekday label ("Funday,
  03/15/2026T103000z"), a malformed marker ("03/15/2026T103000
  XM"), an unknown zone ("03/15/2026T103000 XYZ"), an
  out-of-range time ("03/15/2026T256000z",
  "03/15/2026T106000z", "03/15/2026T103060z"), a time with too
  many digits ("03/15/2026T1030000z"), or a fractional second
  longer than six digits ("03/15/2026T103000.1234567z") is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 272, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.469s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines and audit.jsonl 10,000 lines; zero raw
  member IDs, zero patient names in all outputs; CLI
  smoke-tested on a colon-less slash 3-row CSV: 3 in, 2 governed,
  1 quarantined).
  Found while writing the negative test: strptime reads one- or
  two-digit time components, so a short colon-less time
  ("03/15/2026T10300z", "03/15/2026T103z") and a fractional
  no-seconds form ("03/15/2026T1030.123z") govern — the same
  leniency the colon forms already carry ("03/15/2026 1:30:00"
  governs) — and only the date part governs, so the date is
  still correct; unlike the hyphen family, where the strict
  guard quarantines the fractional no-seconds form by design.
  The negative test asserts out-of-range times, over-long digit
  runs, and over-long fractional seconds instead.
- Nov 23, 2026 build block (9:05 PM run):
  Colon-less dot datetimes now normalize on read
  (read_claims_csv in io.py) — a dot datetime whose time has
  no colons ("2026.03.15T103000z", "03.15.2026T103000z", or the
  two-digit-year "03.15.26T103000z", the way compact-timestamp
  exports write dot datetimes) now normalizes to its calendar
  date and governs instead of quarantining as unparseable_date:
  the dot datetime formats had no colon-less alternative, so
  every such form quarantined. Thirty new %H%M%S / %H%M /
  %H%M%S.%f formats (T- and space-separated, in all five dot
  date orders) were added to both the plain and the
  timezone-stripped dot datetime format lists; the dot branch
  dispatch already claimed colon-less dot datetimes, so no
  guard change was needed. Probe before the fix: 0 of 5 forms
  governed; after the fix all 5 govern to 2026-03-15. An
  impossible colon-less dot datetime ("2026.02.30T103000z"),
  a doubled suffix ("2026.03.15T103000zz"), a malformed suffix
  ("2026.03.15T103000+99:99"), a bogus weekday label ("Funday,
  2026.03.15T103000z"), a malformed marker ("2026.03.15T103000
  XM"), an unknown zone ("2026.03.15T103000 XYZ"), an
  out-of-range time ("2026.03.15T256000z",
  "2026.03.15T106000z", "2026.03.15T103060z"), a time with too
  many digits ("2026.03.15T1030000z"), or a fractional second
  longer than six digits ("2026.03.15T103000.1234567z") is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 274, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.477s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines and audit.jsonl 10,000 lines, differing
  only in their timestamp columns; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  colon-less dot 3-row CSV: 3 in, 2 governed, 1 quarantined).
  Short colon-less times ("2026.03.15T10300z",
  "2026.03.15T103z") and a fractional no-seconds form
  ("2026.03.15T1030.123z") govern, the same strptime leniency
  the colon forms already carry.
  Next gap noted: colon-less datetimes on underscore-separated
  ("2026_03_15T103000z") and month-name ("Mar 15,
  2026T103000z") dates still quarantine — probe: 0 of 5, 0 of
  3 govern. The underscore branch also needs its dispatch
  guards widened (its strict fullmatch guards require a colon
  in the time), unlike the dot branch.
- Nov 24, 2026, 03:05 run: colon-less underscore datetimes now
  normalize on read. "2026_03_15T103000z", "03_15_2026T103000z",
  "15_03_2026T103000z", "03_15_26T103000z" (plus bare, Z/z,
  fractional, numeric-offset, named-zone, weekday-prefixed, and
  AM/PM variants), no-seconds "2026_03_15T1030z" (same variants),
  and space-separated "2026_03_15 103000z" / "2026_03_15 1030z"
  (same variants) govern instead of quarantining as
  unparseable_date. Cause: the underscore dispatch guards were
  strict fullmatches requiring a colon in the time, and the
  format lists had no colon-less alternative. All 12 guard arms
  (24h + AM/PM + AM/PM-with-zone + suffix-before-marker, across
  the year-first, non-year-first, and two-digit-year families)
  widened to accept six-digit and four-digit colon-less times,
  and 30 new %H%M%S / %H%M / %H%M%S.%f formats added across the
  three format lists. Probe before the fix: 0 of 28 colon-less
  underscore forms governed; after: all 28 govern to their
  calendar date, and day-first two-digit-year forms
  ("26_03_15T103000z") govern as 2015-03-26 per the existing
  no-separate-year-first-form rule. Bad forms still quarantine
  (impossible dates, out-of-range times, doubled/malformed
  suffixes, bogus weekday, malformed marker, unknown zone,
  wrong-length times, fractional longer than six digits).
  Attached named zone ("2026_03_15T103000GMT") quarantines,
  matching the colon family exactly. A fractional no-seconds
  form ("2026_03_15T1030.123z") quarantines by design — a
  fractional part follows a seconds-bearing time only, the same
  rule the colon forms already carry; the AM/PM arms were
  tightened to match after a probe showed the widened arm
  admitting it. 2 new tests (suite now 276, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.601s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  differing only in their timestamp columns; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  colon-less underscore 3-row CSV: 3 in, 2 governed, 1
  quarantined).
  Next gap noted: colon-less datetimes on month-name dates
  ("Mar 15, 2026T103000z") still quarantine — probe: 0 of 14
  govern.
- Nov 24, 2026, 09:05 run: colon-less month-name datetimes now
  normalize on read. "Mar 15, 2026T103000z", "March 15,
  2026T103000z", "15 Mar 2026T103000z", "15-Mar-2026T103000z",
  "Mar-15-2026T103000z" (plus bare, Z/z, fractional,
  numeric-offset, named-zone, weekday-prefixed, lowercase-month,
  ordinal, and day-of variants), no-seconds "Mar 15,
  2026T1030z" (same variants), and space-separated "Mar 15, 2026
  103000z" / "Mar 15, 2026 1030z" (same variants) govern instead
  of quarantining as unparseable_date. Cause: the month-name
  format list had no colon-less alternative — the dispatch ("any
  month name in the value") and all candidate stripping (weekday,
  AM/PM, ordinal, day-of, timezone) are time-agnostic, so no
  guard change was needed. 120 new %H%M%S / %H%M / %H%M%S.%f
  formats added across the four-digit and two-digit-year month-name
  lists (month-first, day-first, and hyphenated shapes, T- and
  space-separated alike). Probe before the fix: 0 of 30 colon-less
  month-name forms governed; after: all 30 govern to 2026-03-15.
  Bad forms still quarantine (impossible dates, out-of-range
  times, doubled/malformed suffixes, bogus weekday, malformed
  marker, unknown zone, wrong-length times, fractional longer than
  six digits). A new colon-less time guard runs over the candidates
  before the format loop — strptime reads one- or two-digit time
  components, so without it a five-digit time ("Mar 15,
  2026T10300z") or a fractional no-seconds time ("Mar 15,
  2026T1030.123z") would parse as some other hour/minute/second
  and govern; the guard drops such candidates, so both quarantine,
  matching the underscore and hyphen families. A fractional
  no-seconds form quarantines by design — a fractional part follows
  a seconds-bearing time only, the same rule the colon forms
  already carry. Attached named zone ("Mar 15, 2026T103000GMT")
  quarantines, matching the colon family exactly. Known limitation,
  documented in the code: space-separated malformed colon-less
  times after a two-digit-year day-first or no-comma month-first
  date ("15 Mar 26 10300", "March 15 26 1030.123") are not guarded
  — the trailing token there is indistinguishable from the
  two-digit year itself — so those two shapes still govern on
  strptime leniency. 2 new tests (suite now 278, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.419s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  differing only in their timestamp columns; zero raw member IDs
  in governed output; CLI smoke-tested on a colon-less month-name
  3-row CSV: 3 in, 2 governed, 1 quarantined).
  Next gap noted: space-separated malformed colon-less times after
  two-digit-year day-first / no-comma month-first dates ("15 Mar
  26 10300", "March 15 26 1030.123") still govern on strptime
  leniency — the guard cannot tell the trailing token from the
  two-digit year there.
- Nov 24, 2026, 15:05 run: colon-less time guard extended to
  space-separated malformed colon-less times after two-digit-year
  day-first and no-comma month-first month-name dates. "15 Mar 26
  10300" and "March 15 26 1030.123" (plus z-suffixed, AM/PM,
  weekday-prefixed, and hyphenated variants) now quarantine as
  unparseable_date instead of governing on strptime leniency.
  Cause: the guard's space-separated arms only matched a
  four-digit year or a comma two-digit year before the time, so
  these two shapes were never checked. The new arms anchor the
  time to the month name (day-first spaced and hyphenated,
  month-first no-comma spaced and hyphenated), so a bare
  two-digit-year date ("March 15 26") is never mistaken for a
  date plus a two-digit time — a bare " \d{2} (\d+)$" arm would
  read its day as the year and its year as the time and drop the
  date itself. Probe before the fix: 11 of 33 forms governed that
  should quarantine; after the fix all 33 behave as expected, and
  all 16 extra valid variants probed (AM/PM, weekday, lowercase
  month, day-of, named zone, numeric offset) still govern. 2 new
  tests (suite now 280, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 1.625s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines and audit.jsonl 10,000 lines, differing
  only in their timestamp columns; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a 3-row CSV:
  3 in, 2 governed, 1 quarantined — the malformed "15 Mar 26
  10300" row quarantined as unparseable_date).
- Nov 24, 2026, 21:05 run: "Sept" month-name spelling now
  normalizes in read_claims_csv — "Sept 15, 2026", "15 Sept
  2026", "Sept. 15, 2026" (optional period), hyphenated,
  two-digit-year, lowercase/uppercase, no-comma datetime, AM/PM,
  colon-less, named-zone, weekday-prefixed, and day-of forms
  ("15th of Sept 2026") now govern as 2026-09-15 instead of
  quarantining as unparseable_date. Cause: strptime %b reads
  "Sep" and %B reads "September" but neither reads "Sept".
  Fix: a rewrite step turns a "Sept" token (optional trailing
  period) into "Sep" — the lookahead keeps "September"
  untouched and the word boundary keeps words like "Septimus"
  untouched. Placement matters: the rewrite runs after every
  other candidate step (the weekday step only strips the
  original date, so a rewrite made first left "Sunday, Sept 15,
  2026" quarantined — caught by probe) and before the
  colon-less guard, so a malformed "Sept" time ("Sept 15,
  2026T10300z") is still dropped by the guard instead of
  governing on strptime leniency through its rewritten twin.
  Probe before the fix: 0 of 16 valid forms governed; after:
  all 16 govern, plus all 6 extra valid variants probed
  (named zone, numeric offset, fractional seconds, two-digit
  colon-less, AM/PM zone), while all 10 bad forms probed
  (impossible day, malformed colon-less times, unknown zone,
  malformed marker, bogus weekday, malformed suffix) still
  quarantine. 2 new tests (suite now 282, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.531s; governed,
  quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines and audit.jsonl
  10,000 lines, differing only in their timestamp columns;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a 3-row CSV: 3 in, 2 governed, 1
  quarantined — the malformed "Sept 15, 2026T10300z" row
  quarantined as unparseable_date).

- Nov 25, 2026, 3:05 run: abbreviated month with a trailing
  period now normalizes in read_claims_csv — "Mar. 15, 2026",
  "15 Mar. 2026", "Mar. 15 2026", hyphenated, two-digit-year,
  lowercase/uppercase, no-comma datetime, AM/PM, colon-less,
  named-zone, weekday-prefixed, and day-of forms ("15th of
  Mar. 2026") now govern as 2026-03-15 instead of
  quarantining as unparseable_date. Cause: strptime %b reads
  "Mar" but not "Mar.". Fix: a rewrite step drops the period
  after any of the twelve abbreviated month names, keeping
  the token as written (so "mar." becomes "mar", which %b
  reads case-insensitively), with a lookahead keeping a
  period followed by a letter untouched (a word such as
  "Jan.itor" still quarantines) and full month names never
  matched ("March. 15, 2026" still quarantines). Placement
  matters: the rewrite runs in the same spot as the "Sept"
  rewrite — after every other candidate step and before the
  colon-less guard — so a weekday-prefixed "Mar." date gets
  its weekday stripped and a malformed "Mar." time ("Mar.
  15, 2026T10300z") is still dropped by the guard instead
  of governing through its rewritten twin. Probe before the
  fix: 0 of 4 valid "Mar." forms governed; after: all 16
  valid forms in the new test govern, plus all 13 extra
  variants probed (May., Jun., Oct., Sep., Sept., fractional
  seconds, named zone, no-seconds time), while all 6 bad
  forms in the new test (impossible day, malformed
  colon-less times, unknown zone, bogus weekday) still
  quarantine. 2 new tests (suite now 284, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 0.547s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines
  and audit.jsonl 10,000 lines, differing only in their
  timestamp columns — verified by a repeat run diff;
  zero raw member IDs, zero patient names in all outputs;
  CLI smoke-tested on a period-month 3-row CSV: 3 in,
  2 governed, 1 quarantined — the "Feb. 30, 2026" row
  quarantined as unparseable_date).
  Next gap noted: full month name with a trailing period
  ("March. 15, 2026") still quarantines — only the twelve
  abbreviations are rewritten.

- Nov 25, 2026, 9:05 run: full month name with a trailing
  period now normalizes in read_claims_csv — "March. 15, 2026",
  "15 March. 2026", "March. 15 2026", hyphenated, two-digit-year,
  lowercase/uppercase, no-comma datetime, AM/PM, colon-less,
  named-zone, weekday-prefixed, and day-of forms ("15th of
  March. 2026") now govern as 2026-03-15 instead of
  quarantining as unparseable_date. Cause: strptime %B reads
  "March" but not "March.". Fix: a rewrite step drops the period
  after any of the twelve full month names, keeping the token as
  written (so "march." becomes "march", which %B reads
  case-insensitively), with a lookahead keeping a period
  followed by a letter untouched (a word such as "March.ing"
  still quarantines) and a double period ("March.. 15, 2026")
  rewriting to a single-period form that still fails every
  format and quarantines. Placement matters: the rewrite runs
  in the same spot as the "Sept" and abbreviated-period
  rewrites — after every other candidate step and before the
  colon-less guard — so a weekday-prefixed "March." date gets
  its weekday stripped and a malformed "March." time ("March.
  15, 2026T10300z") is still dropped by the guard instead of
  governing through its rewritten twin. Probe before the fix:
  0 of 16 valid forms governed (the "May." extra already
  governed via the abbreviated-period rewrite); after: all 16
  govern, plus all 12 extra variants probed (September., June.,
  July., February., April., August., October., November.,
  fractional seconds, named zone, no-seconds time), while all
  8 bad forms probed (impossible day, malformed colon-less
  times, unknown zone, bogus weekday, double period,
  letter-after-period) still quarantine. 2 new tests (suite
  now 286, all passing). Demo re-verified same run (10,000 in
  → 1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.636s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines and audit.jsonl 10,000 lines, identical ignoring the
  timestamp column; zero raw member IDs, zero patient names in
  all outputs; CLI smoke-tested on a 3-row CSV: 3 in, 2
  governed, 1 quarantined — the "February. 30, 2026" row
  quarantined as unparseable_date).
  Next gap noted (verified by probe this run): a trailing
  period after the year ("March 15, 2026.") still quarantines
  — a sentence-final period on an otherwise valid date — and
  a missing space after the month period ("March.15, 2026")
  still quarantines. Ordinal + period month ("March. 15th,
  2026", "15th March. 2026") already governs.

- Nov 25, 2026, 15:05 run: a trailing period after the year
  now normalizes in read_claims_csv — "March 15, 2026.",
  "15 March 2026.", "March 15 2026.", hyphenated, two-digit-year,
  lowercase, weekday-prefixed, day-of, Sept, and abbreviated-
  period-month forms now govern as 2026-03-15 instead of
  quarantining as unparseable_date, as do datetimes carrying
  the period after the time ("March 15, 2026 10:30:00.",
  "March 15, 2026T103000.", fractional-second and two-digit-year
  forms included). Cause: strptime reads "2026" but not "2026.".
  Fix: a rewrite step drops a single trailing period, in the
  same spot as the "Sept", abbreviated-period, and full-period
  rewrites — after every other candidate step and before the
  colon-less guard — so a weekday-prefixed "March 15, 2026."
  date gets its weekday stripped first and a malformed "March
  15, 2026T10300." time is still dropped by the guard instead
  of governing through its rewritten twin (the rewrite strips
  the period first, leaving the five-digit time for the guard).
  Probe before the fix: 0 of 16 valid forms governed; after:
  all 16 govern, plus all 3 extra variants probed (T colon-less
  datetime, fractional-second datetime, two-digit-year datetime),
  while all 8 bad forms probed (impossible day, malformed
  colon-less times, unknown zone, bogus weekday, double period,
  period-then-time, period-then-junk) still quarantine. 2 new
  tests (suite now 288, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.458s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  identical ignoring the timestamp column across two
  consecutive runs; zero raw member IDs, zero patient names in
  all outputs; CLI smoke-tested on a 3-row CSV: 3 in, 2
  governed, 1 quarantined — the "March 15, 2026." row governed
  as 2026-03-15 and the "February. 30, 2026." row quarantined
  as unparseable_date).
  Next gap noted (verified by probe this run): a missing space
  after the month period ("March.15, 2026") still quarantines,
  and a trailing period after the year on the other date paths
  still quarantines too ("2026-03-15.", "03/15/2026.") — those
  go through the ISO and slash normalizations, not this
  month-name candidate machinery.

- Nov 25, 2026, 21:05 run: a missing space after the month period
  now normalizes in read_claims_csv — "March.15, 2026",
  "15 March.2026", "Mar.15, 2026", "15 Mar.2026", "March.15 2026",
  two-digit-year, lowercase, weekday-prefixed, day-of, Sept, and
  abbreviated-period-month forms, plus datetimes, AM/PM, named-zone,
  and trailing-period forms, now govern as 2026-03-15 instead of
  quarantining as unparseable_date. Cause: the period-drop rewrites
  turned "March.15, 2026" into "March15, 2026", which no format
  reads. Fix: a rewrite step inserts a space after a month-name
  period directly followed by a digit, in the same spot as the
  "Sept", abbreviated-period, full-period, and trailing-period
  rewrites — after every other candidate step (so weekday-prefixed,
  ordinal, day-of, and timezone-stripped forms get the space too)
  and before the period-drop rewrites (after which the space could
  never be inserted) and the colon-less guard (so a malformed
  "March.15, 2026T10300z" time is still dropped by the guard
  instead of governing through its rewritten twin). The "Sept"
  spelling is included, so "Sept.15, 2026" governs through the
  "Sept" rewrite; a period followed by a letter ("March.ing") is
  untouched. Probe before the fix: 0 of 18 valid forms governed;
  after: 17 govern, plus all 8 bad forms in the new test still
  quarantine (impossible day, malformed colon-less time, bogus
  weekday, letter-after-period, double period, trailing junk,
  period-then-time). 2 new tests (suite now 290, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.391s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  identical ignoring the timestamp column across two consecutive
  runs; zero raw member IDs, zero patient names in all outputs;
  CLI smoke-tested on a 3-row CSV: 3 in, 2 governed,
  1 quarantined — the "March.15, 2026" row governed as
  2026-03-15 and the "Feb.30, 2026" row quarantined as
  unparseable_date).
  Next gap noted (verified by probe this run): a hyphenated form
  with the period before the year ("15-Mar.2026") still
  quarantines — the space insertion leaves mixed separators
  ("15-Mar 2026") that no format reads — and a trailing period
  after the year on the other date paths still quarantines too
  ("2026-03-15.", "03/15/2026.") — those go through the ISO and
  slash normalizations, not this month-name candidate machinery.

- Nov 26, 2026, 03:05 run: a trailing period after the year on the
  ISO and slash paths now normalizes in read_claims_csv — bare ISO
  dates ("2026-03-15.", "2026-3-5."), ISO datetimes (space- and
  T-separated, fractional-second, timezone-suffixed, AM/PM, named
  zone, lowercase-t/z, weekday-prefixed, and space-separated
  "2026 03 15." forms), and slash dates and datetimes ("03/15/2026.",
  "15/03/2026.", "2026/03/15.", two-digit-year "03/15/26.", and
  datetime, AM/PM, named-zone, weekday-prefixed, fractional, and
  colon-less forms) now govern as 2026-03-15 instead of
  quarantining as unparseable_date. Cause: the month-name
  trailing-period rewrite only produced candidates inside the
  month-name machinery, so ISO and slash values never got a
  period-free twin. Fix: a single trailing period is dropped at
  the top of the slash branch (before the AM/PM and timezone
  strips, so a period after a marker or suffix leaves them at the
  end again), at the top of the ISO-datetime branch (before the
  space-separated rewrites and the AM/PM and timezone strips),
  and a dedicated branch drops it on a bare ISO date matched by
  fullmatch (a double period does not match, so it still
  quarantines). A double period, an impossible date, a period
  followed by a time or junk, a bogus weekday, an over-long
  fraction, and a colon-less ISO time ("2026-03-15T103000.")
  still quarantine — the colon-less ISO forms never governed, so
  the strip leaves them unparseable as before. Probe before the
  fix: 0 of 26 valid forms governed; after: all 26 govern, plus
  all 13 bad forms in the new test still quarantine. 2 new tests
  (suite now 292, all passing). Demo re-verified same run (10,000
  in → 1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.424s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv and audit.jsonl
  identical ignoring the timestamp column; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a 3-row
  CSV: 3 in, 2 governed, 1 quarantined — the "2026-03-15." and
  "03/15/2026." rows governed as 2026-03-15 and the
  "February. 30, 2026" row quarantined as unparseable_date).
  Next gap noted (verified by probe this run): a hyphenated form
  with the period before the year ("15-Mar.2026") still
  quarantines, and a trailing period after the year on the
  remaining date paths (dot "2026.03.15.", underscore
  "2026_03_15.", numeric hyphen "03-15-2026.") still quarantines
  too — those go through their own normalizations, not the ISO
  and slash branches touched here.
- Nov 26, 2026 build block (09:05 run): trailing period after the
  year now normalizes on the dot, underscore, and numeric hyphen
  paths in hipaa_pipeline_framework/io.py — bare dates
  ("2026.03.15.", "03.15.2026.", "03.15.26.", "15.03.2026.",
  "2026_03_15.", "03_15_2026.", "03_15_26.", "15_03_2026.",
  "03-15-2026.", "15-03-2026.", "03-15-26."), datetimes (space-
  and T-separated, fractional-second, timezone-suffixed, AM/PM,
  named-zone, weekday-prefixed, colon-less, and lowercase-t/z
  forms), now govern as 2026-03-15 instead of quarantining as
  unparseable_date. Fix: a single trailing period is dropped at
  the top of each of the three branches (after the weekday strip,
  before the AM/PM and timezone strips), and every guard arm
  admits an optional trailing period (18 underscore arms, 22
  numeric hyphen arms; the two non-year-first dot guard arms
  widen the same way). Probe before the fix: 0 of 32 valid forms
  governed; after: all 32 govern, plus all 17 bad forms in the
  new test still quarantine (double period, impossible date,
  period-then-time/junk, bogus weekday, unknown zone, over-long
  fraction). Bare colon-less forms govern on these families (unlike
  ISO, where "2026-03-15T103000" itself quarantines), so their
  trailing-period forms ("2026_03_15T103000.",
  "03-15-2026T103000z.") govern too. 2 new tests (suite now 294,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime 0.104s;
  governed, quarantine, and synthetic_raw outputs byte-identical
  to pre-run outputs; zero raw member IDs and zero patient names
  in the governed output; CLI smoke-tested on a 4-row CSV: 4 in,
  3 governed, 1 quarantined — the "2026.03.15.", "2026_03_15.",
  and "03-15-2026." rows governed as 2026-03-15 and the
  "February. 30, 2026" row quarantined as unparseable_date).
  Next gap noted (verified by probe this run): a hyphenated form
  with the period before the year ("15-Mar.2026") still
  quarantines — the month-name space insertion leaves mixed
  separators ("15-Mar 2026") that no format reads — for a later
  run.

- Nov 26, 2026, 15:05 run: a period before the year in a
  hyphenated month-name date now normalizes in
  read_claims_csv — day-first ("15-Mar.2026", full-month
  "15-March.2026", "Sept" "15-Sept.2026", two-digit-year
  "15-Mar.26", datetimes space- and T-separated,
  fractional-second, timezone-suffixed, AM/PM, named-zone,
  weekday-prefixed, colon-less, lowercase/uppercase, and
  trailing-period "15-Mar.2026.") and month-first
  ("Mar-15.2026", datetime, T-separated, two-digit-year
  "Mar-15.26") now govern as 2026-03-15 instead of
  quarantining as unparseable_date. Cause: the month-name
  space insertion left mixed separators ("15-Mar 2026") that
  no format reads, and the month-first period sat between the
  day and the year where no rewrite touched it. Fix: two
  rewrites after the trailing-period rewrite and before the
  colon-less guard — a day-first join replaces the space
  between the hyphenated day-month part and the year with a
  hyphen, and a month-first rewrite replaces the period
  between the day and the year with a hyphen; both keep the
  year to two or four digits followed by the end, a space, or
  a T. Probe before the fix: 0 of 22 valid forms governed;
  after: all 22 govern, plus all 14 bad forms probed (double
  period, impossible date, period-then-time/junk, bogus
  weekday, malformed colon-less time, over-long year) still
  quarantine. The "15-Mar.2026" row moved out of the bad
  missing-space test into the new valid test. 2 new tests
  (suite now 296, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.389s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv identical ignoring the timestamp column; zero raw
  member IDs and zero patient names in the governed output;
  CLI smoke-tested on a 3-row CSV: 3 in, 2 governed,
  1 quarantined — the "15-Mar.2026" and "Mar-15.2026" rows
  governed as 2026-03-15 and the "February. 30, 2026" row
  quarantined as unparseable_date).
  Next gap noted (verified by probe this run): a period after
  the month in a hyphenated month-first form ("Mar.15-2026",
  "Mar. 15-2026", "Mar.15.2026") still quarantines — the
  period-drop leaves mixed separators ("Mar 15-2026") that no
  format reads — for a later run.

- Nov 26, 2026, 21:05 run: a period after the month in a
  hyphenated month-first date now normalizes in
  read_claims_csv — "Mar.15-2026", "Mar. 15-2026",
  "Mar.15.2026", "Mar. 15.2026", full-month "March.15-2026",
  "March. 15-2026", "March.15.2026", "Sept" "Sept.15-2026",
  two-digit-year "Mar.15-26" and "Mar.15.26", datetimes
  space- and T-separated, fractional-second,
  timezone-suffixed, AM/PM with seconds, named-zone,
  weekday-prefixed, colon-less, lowercase, and trailing-period
  "Mar.15-2026." now govern as 2026-03-15 instead of
  quarantining as unparseable_date. Cause: the month-name
  space insertion and period-drop rewrites left mixed
  separators ("Mar 15-2026" or "Mar 15.2026") that no format
  reads. Fix: one rewrite after the hyphen joins and before
  the colon-less guard — a month-first space join replaces
  the space between the month and the day and the hyphen or
  period between the day and the year with hyphens, keeping
  the year to two or four digits followed by the end, a
  space, or a T. Probe before the fix: 0 of 24 valid forms
  governed; after: all 24 govern, plus all 12 bad forms
  probed (double period, impossible date, period-then-time/
  junk, bogus weekday, malformed colon-less time, over-long
  year, unknown zone, over-long fraction) still quarantine.
  A bare "Mar 15-2026" and "Mar 15.2026" with no period after
  the month govern through the same join as a side effect,
  verified, not claimed as a separate feature. 2 new tests
  (suite now 298, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.428s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv and audit.jsonl identical ignoring the timestamp
  column; zero raw member IDs and zero patient names in all
  outputs; CLI smoke-tested on a 3-row CSV: 3 in, 2 governed,
  1 quarantined — the "Mar.15-2026" and "March.15.2026" rows
  governed as 2026-03-15 and the "February. 30, 2026" row
  quarantined as unparseable_date). README test count
  corrected 296 → 298; module docstring documents the
  hyphenated month-first period forms.
  Next gap noted (verified by probe this run): a no-seconds
  AM/PM time on a hyphenated month-name date ("Mar-15-2026
  10:30 AM", "15-Mar-2026 10:30 AM") still quarantines —
  there is no no-seconds AM/PM format for hyphenated
  month-name dates, while the same form governs on ISO,
  slash, and comma month-name dates — for a later run.

- Nov 27, 2026, 03:05 run: a no-seconds AM/PM time on a
  hyphenated month-name date now normalizes in
  read_claims_csv — "Mar-15-2026 10:30 AM", "15-Mar-2026
  10:30 AM", PM and lowercase markers, full-month
  "March-15-2026" and "15-March-2026", T-separated
  "Mar-15-2026T10:30 AM", timezone-suffixed "10:30 AM Z",
  "10:30 AM GMT", suffix-before-marker "10:30Z AM", offset
  "10:30 AM +05:30", two-digit-year "Mar-15-26 10:30 AM"
  and "15-Mar-26T10:30 PM", weekday-prefixed "Sunday,
  Mar-15-2026 10:30 AM", attached-marker "10:30am", and
  period forms "Mar.15-2026 10:30 AM" and "15-Mar.2026
  10:30 AM" now govern as 2026-03-15 instead of
  quarantining as unparseable_date. Cause: the month-name
  format list carried %H:%M:%S hyphenated forms but no
  %H:%M no-seconds hyphenated forms, while the comma and
  space month-name shapes already had them. Fix: sixteen
  new formats after the hyphenated %H:%M:%S blocks —
  %H:%M space- and T-separated, four- and two-digit-year,
  abbreviated and full month names, both orders. Probe
  before the fix: 0 of 22 valid forms governed; after: all
  22 govern, plus all 8 bad forms probed (impossible date,
  malformed marker, out-of-range hour/minute, unknown zone,
  malformed offset, bogus weekday, fractional no-seconds
  time) still quarantine. The marker, timezone, weekday,
  and period rewrites are time-agnostic, so no candidate
  change was needed and the colon-less guard is untouched
  (a colon time never matches its arms). 2 new tests (suite
  now 300, all passing). Demo re-verified same run (10,000
  in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.380s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv and audit.jsonl identical ignoring the timestamp
  column; zero raw member IDs and zero patient names in all
  outputs; CLI smoke-tested on a 3-row CSV: 3 in, 2 governed,
  1 quarantined — the "Mar-15-2026 10:30 AM" and
  "15-Mar-2026 10:30 AM" rows governed as 2026-03-15 and the
  "February 30, 2026" row quarantined as unparseable_date).
  README test count corrected 298 → 300; module docstring
  documents the no-seconds AM/PM hyphenated month-name
  forms.
  Next gap noted (verified by probe this run): a no-seconds
  AM/PM time on a T-separated comma month-name date
  ("Mar 15, 2026T10:30 AM", "15 Mar 2026T10:30 AM") still
  quarantines — there is no T-separated no-seconds format
  for the comma and space month-name shapes, while the
  space-separated form governs — for a later run.

- Nov 27, 2026, 09:05 run: a T-separated no-seconds AM/PM time on a
  comma or space month-name date now normalizes in
  read_claims_csv — "Mar 15, 2026T10:30 AM", "15 Mar 2026T10:30
  AM", PM and lowercase markers, full-month "March 15,
  2026T10:30 AM" and "15 March 2026T10:30 AM", no-comma "Mar 15
  2026T10:30 AM", two-digit-year "Mar 15, 26T10:30 AM" and "15
  Mar 26T10:30 PM", weekday-prefixed "Sunday, Mar 15,
  2026T10:30 AM", attached-marker "10:30am", period forms "Mar.
  15, 2026T10:30 AM" and "15 Mar. 2026T10:30 AM", "Sept 15,
  2026T10:30 AM", timezone-suffixed "10:30 AM Z", "10:30 AM
  GMT", suffix-before-marker "10:30Z AM", and offset "10:30 AM
  +05:30" now govern as 2026-03-15 (2026-09-15 for the Sept
  form) instead of quarantining as unparseable_date. Cause: the
  month-name format list carried %H:%M:%S T-separated forms for
  the comma and space shapes but no %H:%M no-seconds
  T-separated forms, while the space-separated no-seconds form
  already governed. Fix: twelve new formats after the
  T-separated %H:%M:%S blocks — %H:%M T-separated, four- and
  two-digit-year, abbreviated and full month names, month-first
  comma, month-first no-comma, and day-first shapes. Probe
  before the fix: 0 of 24 valid forms governed; after: all 24
  govern, plus all 8 bad forms probed (impossible date,
  malformed marker, out-of-range hour/minute, unknown zone,
  malformed offset, bogus weekday, fractional no-seconds time)
  still quarantine. The marker, timezone, weekday, and period
  rewrites are time-agnostic, so no candidate change was
  needed and the colon-less guard is untouched (a colon time
  never matches its arms). 2 new tests (suite now 302, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  3.833s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv and audit.jsonl
  identical ignoring the timestamp column; zero raw member IDs
  and zero patient names in all outputs; CLI smoke-tested on a
  3-row CSV: 3 in, 2 governed, 1 quarantined — the "Mar 15,
  2026T10:30 AM" and "15 Mar 2026T10:30 AM" rows governed as
  2026-03-15 and the "February 30, 2026" row quarantined as
  unparseable_date). README test count corrected 300 → 302;
  module docstring documents the T-separated no-seconds AM/PM
  comma/space month-name forms.
  Next gap noted (verified by probe this run): a space before
  the T separator on a comma month-name datetime ("Mar 15, 2026
  T10:30 AM", "15 Mar 2026 T10:30 AM") still quarantines —
  there is no " T" format for the comma and space month-name
  shapes, while the attached-T form now governs — for a later
  run.

- Nov 27, 2026, 15:05 run: a space before the T separator on a
  comma or space month-name datetime now normalizes in
  read_claims_csv — "Mar 15, 2026 T10:30 AM", "15 Mar 2026 T10:30
  AM", PM and lowercase markers, full-month "March 15,
  2026 T10:30 AM" and "15 March 2026 T10:30 AM", no-comma "Mar 15
  2026 T10:30 AM", two-digit-year "Mar 15, 26 T10:30 AM" and "15
  Mar 26 T10:30 PM", weekday-prefixed "Sunday, Mar 15,
  2026 T10:30 AM", attached-marker "10:30am", period forms "Mar.
  15, 2026 T10:30 AM" and "15 Mar. 2026 T10:30 AM", "Sept 15,
  2026 T10:30 AM", timezone-suffixed "10:30 AM Z", "10:30 AM
  GMT", suffix-before-marker "10:30Z AM", and offset "10:30 AM
  +05:30" now govern as 2026-03-15 (2026-09-15 for the Sept
  form) instead of quarantining as unparseable_date. Cause: the
  month-name format list carried %H:%M attached-T forms for the
  comma and space shapes but no %H:%M " T" (space-T) forms,
  while the space-separated no-seconds form already governed.
  Fix: twelve new formats after the T-separated %H:%M blocks —
  %H:%M space-T-separated, four- and two-digit-year, abbreviated
  and full month names, month-first comma, month-first no-comma,
  and day-first shapes. Probe before the fix: 0 of 24 valid forms
  governed; after: all 24 govern, plus all 8 bad forms probed
  (impossible date, malformed marker, out-of-range hour/minute,
  unknown zone, malformed offset, bogus weekday, fractional
  no-seconds time) still quarantine. The marker, timezone,
  weekday, and period rewrites are time-agnostic, so no candidate
  change was needed and the colon-less guard is untouched (a
  colon time never matches its arms). 2 new tests (suite now
  304, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.387s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv and audit.jsonl
  identical ignoring the timestamp column; zero raw member IDs
  and zero patient names in all outputs; CLI smoke-tested on a
  3-row CSV: 3 in, 2 governed, 1 quarantined — the "Mar 15, 2026
  T10:30 AM" and "15 Mar 2026 T10:30 AM" rows governed as
  2026-03-15 and the "February 30, 2026" row quarantined as
  unparseable_date). README test count corrected 302 → 304;
  module docstring documents the space-T no-seconds AM/PM
  comma/space month-name forms.
  Next gap noted (verified by probe this run): a space before
  the T separator on a comma month-name datetime carrying
  seconds ("Mar 15, 2026 T10:30:00", "Mar 15, 2026 T10:30:00
  AM") still quarantines — there is no " T%H:%M:%S" format for
  the comma and space month-name shapes, while the attached-T
  seconds form governs — for a later run.

- Nov 27, 2026, 21:05 run: a space before the T separator on a
  comma or space month-name datetime carrying seconds now
  normalizes in read_claims_csv — "Mar 15, 2026 T10:30:00",
  "15 Mar 2026 T10:30:00", PM and lowercase markers, full-month
  "March 15, 2026 T10:30:00" and "15 March 2026 T10:30:00",
  no-comma "Mar 15 2026 T10:30:00", two-digit-year "Mar 15, 26
  T10:30:00" and "15 Mar 26 T10:30:00 PM", weekday-prefixed
  "Sunday, Mar 15, 2026 T10:30:00", attached-marker
  "10:30:00am", period forms "Mar. 15, 2026 T10:30:00" and
  "15 Mar. 2026 T10:30:00", "Sept 15, 2026 T10:30:00",
  timezone-suffixed "10:30:00 Z", "10:30:00 GMT",
  suffix-before-marker "10:30:00Z", and offset "10:30:00 AM
  +05:30" now govern as 2026-03-15 (2026-09-15 for the Sept
  form) instead of quarantining as unparseable_date. Cause: the
  month-name format list carried %H:%M " T" forms for the comma
  and space shapes but no %H:%M:%S " T" forms, while the
  attached-T seconds form governs. Fix: twelve new formats
  after the T-separated %H:%M blocks — %H:%M:%S space-T-separated,
  four- and two-digit-year, abbreviated and full month names,
  month-first comma, month-first no-comma, and day-first shapes.
  Probe before the fix: 0 of 24 valid forms governed; after: all
  24 govern, plus all 8 bad forms probed (impossible date,
  malformed marker, out-of-range hour/minute/second, unknown
  zone, malformed offset, bogus weekday) still quarantine. The
  marker, timezone, weekday, and period rewrites are
  time-agnostic, so no candidate change was needed and the
  colon-less guard is untouched (a colon time never matches its
  arms). 2 new tests (suite now 306, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.442s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a 3-row CSV:
  3 in, 2 governed, 1 quarantined — the "Mar 15, 2026 T10:30:00"
  and "15 Mar 2026 T10:30:00" rows governed as 2026-03-15 and
  the "February 30, 2026" row quarantined as unparseable_date).
  README test count corrected 304 → 306; module docstring
  documents the space-T seconds comma/space month-name forms.
  Next gap noted (verified by probe this run): a space before
  the T separator on a comma month-name datetime carrying
  fractional seconds ("Mar 15, 2026 T10:30:00.123",
  "15 Mar 2026 T10:30:00.123 AM") still quarantines — there is
  no " T%H:%M:%S.%f" format for the comma and space month-name
  shapes, while the attached-T and space-separated fractional
  forms govern — for a later run.

- Nov 28, 2026, 03:05 run: a space before the T separator on a
  comma or space month-name datetime carrying fractional seconds now
  normalizes in read_claims_csv — "Mar 15, 2026 T10:30:00.123",
  "15 Mar 2026 T10:30:00.123", PM and lowercase markers, full-month
  "March 15, 2026 T10:30:00.123" and "15 March 2026 T10:30:00.123",
  no-comma "Mar 15 2026 T10:30:00.123", two-digit-year "Mar 15, 26
  T10:30:00.123" and "15 Mar 26 T10:30:00.123 PM", weekday-prefixed
  "Sunday, Mar 15, 2026 T10:30:00.123", attached-marker
  "10:30:00.123am", period forms "Mar. 15, 2026 T10:30:00.123" and
  "15 Mar. 2026 T10:30:00.123", "Sept 15, 2026 T10:30:00.123",
  timezone-suffixed "10:30:00.123 Z", "10:30:00.123 GMT",
  suffix-before-marker "10:30:00.123Z", and offset "10:30:00.123 AM
  +05:30" now govern as 2026-03-15 (2026-09-15 for the Sept
  form) instead of quarantining as unparseable_date, and one- and
  six-digit fractions ("10:30:00.1", "10:30:00.123456") govern too.
  Cause: the month-name format list carried %H:%M:%S " T" forms for
  the comma and space shapes but no %H:%M:%S.%f " T" forms, while
  the attached-T and space-separated fractional forms govern. Fix:
  twelve new formats after the space-T %H:%M:%S blocks —
  %H:%M:%S.%f space-T-separated, four- and two-digit-year,
  abbreviated and full month names, month-first comma, month-first
  no-comma, and day-first shapes. Probe before the fix: 0 of 26
  valid forms governed; after: all 26 govern, plus all 9 bad forms
  probed (impossible date, malformed marker, out-of-range
  hour/minute/second, unknown zone, malformed offset, bogus
  weekday, seven-digit fraction) still quarantine. The marker,
  timezone, weekday, and period rewrites are time-agnostic, so no
  candidate change was needed and the colon-less guard is untouched
  (a colon time never matches its arms). One probe note: a trailing
  period after the time ("Mar 15, 2026 T10:30:00.") still governs —
  the trailing-period rewrite drops the period first and the
  remainder governs through the space-T seconds form; pre-existing
  behaviour, not a new-format effect, so it is not counted as a bad
  form. 2 new tests (suite now 308, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.393s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines; audit.csv/audit.jsonl differ
  only by per-run timestamps; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a 3-row CSV: 3 in, 2
  governed, 1 quarantined — the "Mar 15, 2026 T10:30:00.123" and
  "15 Mar 2026 T10:30:00.123" rows governed as 2026-03-15 and the
  "February 30, 2026" row quarantined as unparseable_date).
  README test count corrected 306 → 308; module docstring
  documents the space-T fractional-seconds comma/space month-name
  forms. Next gap noted (verified by probe this run): a space
  before the T separator on a hyphenated month-name datetime
  carrying fractional seconds ("Mar-15-2026 T10:30:00.123",
  "15-Mar-2026 T10:30:00.123 AM") still quarantines — there is
  no " T%H:%M:%S.%f" format for the hyphenated month-name shapes,
  while the attached-T and space-separated fractional forms
  govern — for a later run.

- Nov 28, 2026, 09:05 run: a space before the T separator on a
  hyphenated month-name datetime now normalizes in
  read_claims_csv — "Mar-15-2026 T10:30:00", "15-Mar-2026
  T10:30:00", "March-15-2026 T10:30:00.123", "15-March-2026
  T10:30:00.123", two-digit-year "Mar-15-26 T10:30:00" and
  "15-Mar-26 T10:30:00.123", no-seconds "Mar-15-2026 T10:30" and
  "15-Mar-2026 T10:30", AM/PM "Mar-15-2026 T10:30:00 AM" and
  "15-Mar-2026 T10:30:00.123 PM", weekday-prefixed "Sunday,
  Mar-15-2026 T10:30:00.123" and "Sunday, 15-Mar-2026
  T10:30:00", timezone-suffixed "10:30:00.123 Z",
  "10:30:00.123 +05:30", suffix-before-marker "10:30:00.123Z",
  and offset "10:30:00.123 AM +05:30" now govern as 2026-03-15
  instead of quarantining as unparseable_date, and one- and
  six-digit fractions ("10:30:00.1", "10:30:00.123456") govern
  too. Cause: the hyphenated month-name shapes carried no
  space-T formats at all — no " T%H:%M", " T%H:%M:%S", or
  " T%H:%M:%S.%f" — while the attached-T and space-separated
  forms govern, so the gap was wider than the 03:05 run's note
  (which named only the fractional form); the probe showed 0 of
  24 valid hyphenated space-T forms governing before the fix.
  Fix: 24 new formats after the hyphenated attached-T no-seconds
  blocks — space-T no-seconds, seconds, and fractional seconds,
  four- and two-digit-year, abbreviated and full month names,
  month-first and day-first hyphenated shapes. Probe before the
  fix: 0 of 24 valid forms governed; after: all 24 govern, plus
  all 9 bad forms probed (impossible date, malformed marker,
  out-of-range hour/minute/second, unknown zone, malformed
  offset, bogus weekday, seven-digit fraction) still quarantine.
  The marker, timezone, weekday, and period rewrites are
  time-agnostic, so no candidate change was needed and the
  colon-less guard is untouched (a colon time never matches its
  arms). 2 new tests (suite now 310, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.818s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  differing only in their timestamp columns; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a 3-row
  CSV: 3 in, 2 governed, 1 quarantined — the "Mar-15-2026
  T10:30:00.123" and "15-Mar-2026 T10:30:00" rows governed as
  2026-03-15 and the "February 30, 2026" row quarantined as
  unparseable_date). README test count corrected 308 → 310;
  module docstring documents the space-T hyphenated month-name
  forms. Next gap noted (verified by probe this run): a space
  before the T separator on a hyphenated month-name datetime
  carrying a colon-less time ("Mar-15-2026 T103000",
  "15-Mar-2026 T103000.123") still quarantines — there is no
  " T%H%M%S" format for the hyphenated month-name shapes, while
  the attached-T colon-less forms govern — for a later run.

- Nov 28, 2026, 15:05 run: a space before the T separator on a
  hyphenated month-name datetime carrying a colon-less time now
  normalizes in read_claims_csv — "Mar-15-2026 T103000",
  "15-Mar-2026 T103000", "March-15-2026 T103000.123",
  "15-March-2026 T103000.123", two-digit-year "Mar-15-26 T103000"
  and "15-Mar-26 T103000.123", no-seconds "Mar-15-2026 T1030" and
  "15-Mar-2026 T1030", AM/PM "Mar-15-2026 T103000 AM" and
  "15-Mar-2026 T103000.123 PM", weekday-prefixed "Sunday,
  Mar-15-2026 T103000" and "Sunday, 15-Mar-2026 T103000.123",
  timezone-suffixed "Mar-15-2026 T103000Z" and "Mar-15-2026
  T103000.123+05:30" now govern as 2026-03-15 instead of
  quarantining as unparseable_date, and one- and six-digit
  fractions ("10:30:00.1", "10:30:00.123456" colon-less
  "T103000.1", "T103000.123456") govern too. Cause: the
  hyphenated month-name shapes carried attached-T and
  space-separated colon-less formats but no " T%H%M%S" /
  " T%H%M" / " T%H%M%S.%f" space-T colon-less formats, while the
  attached-T colon-less forms govern. Fix: 24 new formats — 12
  four-digit-year and 12 two-digit-year, space-T no-seconds,
  seconds, and fractional seconds, abbreviated and full month
  names, month-first and day-first hyphenated shapes — placed
  after the colon-less space %H%M%S.%f blocks of each year width.
  Probe before the fix: 0 of 26 valid forms governed; after: all
  26 govern, plus all 9 bad forms probed (impossible date,
  out-of-range hour/minute/second, five-digit time, seven-digit
  fraction, bogus weekday, unknown zone, malformed offset) still
  quarantine. The marker, timezone, weekday, and period rewrites
  are time-agnostic, so no candidate change was needed and the
  colon-less guard is untouched (no guard arm matches a space-T
  colon-less time, so the candidates pass through to the new
  formats). 2 new tests (suite now 312, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.393s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  identical across two runs ignoring the timestamp column, trail
  1,589 governed + 8,411 quarantined; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a 3-row CSV:
  3 in, 2 governed, 1 quarantined — the "Mar-15-2026 T103000"
  and "15-Mar-2026 T103000.123" rows governed as 2026-03-15 and
  the "February 30, 2026" row quarantined as unparseable_date).
  README test count corrected 310 → 312; module docstring
  documents the space-T colon-less hyphenated month-name forms.
  Next gap noted (verified by probe this run): a space before
  the T separator on a comma or space month-name datetime
  carrying a colon-less time ("Mar 15, 2026 T103000",
  "15 Mar 2026 T103000.123") still quarantines — there is no
  " T%H%M%S" format for the comma and space month-name shapes,
  while the attached-T colon-less form ("Mar 15, 2026T103000")
  governs — for a later run.

- Nov 28, 2026, 21:05 run: a space before the T separator on a
  comma or space month-name datetime carrying a colon-less time now
  normalizes in read_claims_csv — "Mar 15, 2026 T103000",
  "March 15, 2026 T103000", "Mar 15 2026 T103000",
  "15 Mar 2026 T103000", "15 March 2026 T103000.123",
  two-digit-year "Mar 15, 26 T103000" and "15 Mar 26 T103000.123",
  no-seconds "Mar 15, 2026 T1030" and "15 Mar 2026 T1030", AM/PM
  "Mar 15, 2026 T103000 AM" and "15 Mar 2026 T103000.123 PM",
  weekday-prefixed "Sunday, Mar 15, 2026 T103000" and "Sunday,
  15 Mar 2026 T103000.123", timezone-suffixed "Mar 15, 2026 T103000Z"
  and "Mar 15, 2026 T103000.123+05:30" now govern as 2026-03-15
  instead of quarantining as unparseable_date, and one- and
  six-digit fractions ("T103000.1", "T103000.123456") govern too.
  Cause: the comma and space month-name shapes carried attached-T
  and space-separated colon-less formats but no " T%H%M%S" /
  " T%H%M" / " T%H%M%S.%f" space-T colon-less formats, while the
  attached-T colon-less forms govern. Fix: 36 new formats — 18
  four-digit-year and 18 two-digit-year, space-T no-seconds,
  seconds, and fractional seconds, abbreviated and full month
  names, month-first comma, month-first space, and day-first
  shapes — placed after the space-T colon-less hyphenated blocks
  of each year width. Probe before the fix: 0 of 29 valid forms
  governed; after: all 29 govern, plus all 9 bad forms probed
  (impossible date, out-of-range hour/minute/second, five-digit
  time, seven-digit fraction, bogus weekday, unknown zone,
  malformed offset) still quarantine. The marker, timezone,
  weekday, and period rewrites are time-agnostic, so no candidate
  change was needed and the colon-less guard is untouched (no guard
  arm matches a space-T colon-less time, so the candidates pass
  through to the new formats). 2 new tests (suite now 314, all
  passing). Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 0.494s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  identical across two runs ignoring the timestamp column, trail
  1,589 governed + 8,411 quarantined; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a 3-row CSV:
  3 in, 2 governed, 1 quarantined — the "Mar 15, 2026 T103000"
  and "15 Mar 2026 T103000.123" rows governed as 2026-03-15 and
  the "February 30, 2026" row quarantined as unparseable_date).
  README test count corrected 312 → 314; module docstring
  documents the space-T colon-less comma/space month-name forms.
  Next gap noted (verified by probe this run): a space before
  the T separator on a numeric datetime carrying a colon-less
  time is now closed — see the Nov 29, 2026, 03:05 run below.

- Nov 29, 2026, 03:05 run: a space before the T separator on a
  numeric datetime carrying a colon-less time now normalizes in
  read_claims_csv — "03-15-2026 T103000", "15-03-2026 T103000",
  two-digit-year "03-15-26 T103000", fractional "03-15-2026
  T103000.123" (one- and six-digit fractions too), no-seconds
  "03-15-2026 T1030", timezone-suffixed "03-15-2026 T103000Z"
  and "03-15-2026 T103000.123+05:30", AM/PM "03-15-2026 T103000
  AM" and "03-15-2026 T103000.123 PM", weekday-prefixed "Sunday,
  03-15-2026 T103000", ISO "2026-03-15 T103000" (fractional,
  no-seconds, zone, AM/PM, and weekday-prefixed forms included),
  slash "03/15/2026 T103000" (day-first "15/03/2026 T103000",
  year-first "2026/03/15 T103000", two-digit-year "03/15/26
  T103000", fractional, no-seconds, zone, AM/PM, and
  weekday-prefixed forms included), dot "2026.03.15 T103000"
  (non-year-first, day-first, two-digit-year, fractional,
  no-seconds, zone, AM/PM, and weekday-prefixed forms included),
  and underscore "2026_03_15 T103000" (non-year-first,
  day-first, two-digit-year, fractional, no-seconds, zone, AM/PM,
  and weekday-prefixed forms included) now govern as 2026-03-15
  instead of quarantining as unparseable_date. Cause: the five
  numeric families carried attached-T and space-separated
  colon-less formats but no " T%H%M%S" / " T%H%M" /
  " T%H%M%S.%f" space-T colon-less formats, and the hyphen and
  underscore guards had no " T" colon-less arms, while the
  attached-T colon-less forms govern. Fix: 90 new formats and 20
  new guard arms — slash 30 formats (15 per format list),
  dot 30 formats (15 per list), underscore 12 guard arms (4 per
  date shape) plus 15 formats (3 year-first, 6 non-year-first,
  6 two-digit-year), hyphen 8 guard arms (four six-digit, four
  no-seconds) plus 12 formats (6 per year width), ISO 3 formats.
  The marker, timezone, weekday, and period rewrites are
  time-agnostic, so no candidate change was needed in the slash,
  dot, or ISO branches. Probe before the fix: 0 of 17 colon-less
  space-T forms governed (11 hyphen, 6 ISO); after: all 17
  govern, plus all 48 valid forms in the new test and all 10 bad
  forms probed (impossible dates, out-of-range hour/minute/
  second, five-digit time, seven-digit fraction, bogus weekday,
  unknown zone, malformed offset) still quarantine. 2 new tests
  (suite now 316, all passing). Demo re-verified same run (10,000
  in → 1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.404s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines and
  audit.jsonl 10,000 lines, identical across two runs ignoring
  the timestamp column, trail 1,589 governed + 8,411 quarantined;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a 3-row CSV: 3 in, 2 governed, 1 quarantined —
  the "03-15-2026 T103000" and "2026-03-15 T103000.123" rows
  governed as 2026-03-15 and the "2026-02-30 T103000" row
  quarantined as unparseable_date). README test count corrected
  314 → 316; module docstring documents the space-T colon-less
  numeric forms (slash, dot, hyphen, underscore, ISO).
  Next gap noted (verified by probe this run): a space before
  the T separator on a numeric datetime carrying a colon time
  ("03-15-2026 T10:30:00", "2026-03-15 T10:30:00",
  "03-15-2026 T10:30", "2026-03-15 T10:30") still quarantines
  — 0 of 4 such forms probed govern — while the space-T
  colon-less form ("03-15-2026 T103000") now governs — for a
  later run.

- Nov 29, 2026, 15:05 run: a space before the T separator on a
  numeric datetime carrying a colon time now normalizes in
  read_claims_csv — "03-15-2026 T10:30:00", "15-03-2026 T10:30:00",
  two-digit-year "03-15-26 T10:30:00", no-seconds "03-15-2026
  T10:30", fractional "03-15-2026 T10:30:00.123", timezone-suffixed
  "03-15-2026 T10:30:00Z" and "03-15-2026 T10:30:00+05:30", AM/PM
  "03-15-2026 T10:30 AM", weekday-prefixed "Sunday, 03-15-2026
  T10:30:00", ISO "2026-03-15 T10:30:00" (no-seconds, fractional,
  zone, AM/PM, and weekday-prefixed forms included), slash
  "03/15/2026 T10:30:00" (day-first, year-first, two-digit-year,
  no-seconds, fractional, zone, AM/PM, and weekday-prefixed forms
  included), dot "2026.03.15 T10:30:00" (non-year-first, day-first,
  two-digit-year, no-seconds, fractional, zone, AM/PM, and
  weekday-prefixed forms included), and underscore "2026_03_15
  T10:30:00" (non-year-first, day-first, two-digit-year,
  no-seconds, fractional, zone, AM/PM, and weekday-prefixed forms
  included) now govern as 2026-03-15 instead of quarantining as
  unparseable_date. Cause: the five numeric families carried
  space-T colon-less formats but no " T%H:%M:%S" / " T%H:%M" /
  " T%H:%M:%S.%f" space-T colon-time formats, and the hyphen and
  underscore guards' "[ T]" colon arms consume the space and then
  need digits, so a literal " T" matched no arm at all. Fix: 105
  new formats and 16 new guard arms — slash 30 formats (15 per
  format list), dot 30 formats (15 per list), underscore 12 guard
  arms (4 per date shape) plus 15 formats (3 year-first, 6
  non-year-first, 6 two-digit-year), hyphen 4 guard arms plus 12
  formats (6 per year width), ISO 3 formats. The marker,
  timezone, weekday, and period rewrites are time-agnostic, so no
  candidate change was needed in any branch. Probe before the
  fix: 0 of 39 space-T colon-time forms governed; after: all 39
  govern, plus all 44 valid forms in the new test and all 10 bad
  forms probed (impossible dates, out-of-range hour/minute,
  seven-digit fraction, malformed time, bogus weekday, unknown
  zone, malformed offset) still quarantine. 2 new tests (suite
  now 318, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.121s; governed, quarantine, and synthetic_raw outputs
  byte-identical to pre-run outputs; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a 3-row CSV:
  3 in, 2 governed, 1 quarantined — the "03-15-2026 T10:30:00"
  and "2026_03_15 T10:30 AM" rows governed as 2026-03-15 and the
  "02-30-2026 T10:30:00" row quarantined as unparseable_date).
  README test count corrected 316 → 318; module docstring
  documents the space-T colon-time numeric forms (slash, dot,
  hyphen, underscore, ISO).
  Next gap noted (verified by probe this run): a one-digit hour
  on a space-T colon-time hyphen or underscore datetime
  ("03-15-2026 T1:30:00", "2026_03_15 T1:30:00") still
  quarantines — 0 of 2 probed govern — while the same one-digit
  hour governs on slash, dot, and ISO space-T forms, and the
  two-digit-hour space-T forms now govern on all five families.
  Cause: the hyphen and underscore guard arms require a
  two-digit hour ("\d{2}:\d{2}"), while strptime itself reads
  one- or two-digit components — for a later run.

- Nov 29, 2026, 21:05 run: a one-digit hour on a hyphen or
  underscore colon-time datetime now normalizes in
  read_claims_csv — "03-15-2026 T1:30:00", "15-03-2026 T1:30:00",
  two-digit-year "03-15-26 T1:30:00", no-seconds "03-15-2026
  T1:30", fractional "03-15-2026 T1:30:00.123", timezone-suffixed
  "03-15-2026 T1:30:00Z" and "03-15-2026 T1:30:00+05:30", AM/PM
  "03-15-2026 T1:30 AM" and "03-15-2026 T1:30:00.123 PM",
  weekday-prefixed "Sunday, 03-15-2026 T1:30:00", attached-T
  "03-15-2026T1:30:00" and "03-15-2026T1:30", plain-space
  "03-15-2026 1:30:00", and underscore "2026_03_15 T1:30:00"
  (non-year-first "03_15_2026 T1:30:00" and "15_03_2026 T1:30:00",
  two-digit-year "03_15_26 T1:30:00", no-seconds, fractional,
  zone, AM/PM, and weekday-prefixed forms included, plus
  attached-T "2026_03_15T1:30:00" and plain-space
  "2026_03_15 1:30:00") now govern as 2026-03-15 instead of
  quarantining as unparseable_date. Cause: the hyphen and
  underscore guard arms required a two-digit hour
  ("\d{2}:\d{2}"), while strptime %H reads one- or two-digit
  hours, so the formats already parsed these forms and only the
  guards blocked them. Fix: 8 guard arms widened from
  "\d{2}:\d{2}" to "\d{1,2}:\d{2}" in the hour position — hyphen
  2 arms ([ T] and space-T), underscore 6 arms (year-first,
  non-year-first, and two-digit-year shapes, [ T] and space-T
  each); no format-list change was needed, and the AM/PM arms
  already admitted one-digit hours. The colon-less alternatives
  ("\d{4}") are untouched — a five-digit colon-less time stays
  out of scope. Probe before the fix: 0 of 21 hyphen/underscore
  one-digit-hour colon-time forms governed (11 hyphen, 10
  underscore); after: all 21 govern, plus all 24 valid forms in
  the new test and all 10 bad forms probed (impossible dates,
  out-of-range hour/minute, seven-digit fraction, bogus weekday,
  unknown zone, malformed offset) still quarantine. 2 new tests
  (suite now 320, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.413s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines; zero raw member IDs, zero patient names in all outputs;
  CLI smoke-tested on a 3-row CSV: 3 in, 2 governed,
  1 quarantined — the "03-15-2026 T1:30:00" and
  "2026_03_15 T1:30:00" rows governed as 2026-03-15 and the
  "02-30-2026 T1:30:00" row quarantined as unparseable_date).
  README test count corrected 318 → 320; module docstring
  documents the one-digit-hour hyphen and underscore forms.
  Next gap noted (verified by probe this run): a one-digit hour
  on a compact, six-digit, or ordinal-day colon-time datetime
  ("20260315 T1:30:00", "260315 T1:30:00", "2026074 T1:30:00",
  "2026-074 T1:30:00") still quarantines — 0 of 6 probed govern
  — while the same one-digit hour now governs on hyphen,
  underscore, slash, dot, and ISO forms and already governed on
  month-name forms ("Mar 15, 2026 1:30:00"). Cause: the compact,
  six-digit, and ordinal-day guard arms still require a
  two-digit hour ("\d{2}:\d{2}") — for a later run.

- Nov 30, 2026, 03:05 run: a one-digit hour on a compact,
  six-digit, or ordinal-day colon-time datetime now normalizes in
  read_claims_csv — "20260315 T1:30:00", "20260315 T1:30",
  attached-T "20260315T1:30:00", plain-space "20260315 1:30:00",
  fractional "20260315 T1:30:00.123", timezone-suffixed
  "20260315 T1:30:00Z", AM/PM "20260315 T1:30 AM" and
  "20260315T1:30 AM", weekday-prefixed "Sunday, 20260315
  T1:30:00", six-digit "031526 T1:30:00" (MMDDYY) and "150326
  T1:30:00" (DDMMYY, same forms), ordinal "2026074 T1:30:00" and
  "2026-074 T1:30:00", and two-digit-year ordinal "26074 T1:30:00"
  and "26-074 T1:30:00" now govern as 2026-03-15 instead of
  quarantining as unparseable_date. Correction to the Nov 29
  21:05 run's diagnosis: the gap was NOT only the two-digit-hour
  guard. The compact, six-digit, and ordinal-day families had NO
  space-T (" T") guard arms at all — "[ T]" matches one separator
  character, while " T" is two — and no " T%H:%M" formats, so even
  two-digit-hour space-T forms quarantined (baseline probe this
  run: 10 of 37 two-digit-hour forms governed; the 7 "260315"
  forms govern as 2015-03-26, the correct DDMMYY reading, so the
  true two-digit baseline was 37 of 37 across the attached-T and
  plain-space forms, with every space-T form failing). Fix: 10
  guard arms widened from "\d{2}:\d{2}" to "\d{1,2}:\d{2}" in the
  hour position (compact 3, six-digit 3, ordinal 2, two-digit-year
  ordinal 2); 22 new " T" mirror guard arms (compact 6, six-digit
  6, ordinal 5, two-digit-year ordinal 5), one mirroring each
  "[ T]" colon-time arm; and 27 new " T%H:%M:%S.%f" / " T%H:%M:%S"
  / " T%H:%M" formats (compact %Y%m%d 3, non-year-first compact
  %m%d%Y/%d%m%Y 6, six-digit %m%d%y/%d%m%y 6, ordinal %Y%j/%Y-%j
  6, two-digit-year ordinal %y%j/%y-%j 6). A first mirror-insert
  pass duplicated the compact and six-digit date-only weekday arms
  (its block parser missed the split "date," / "flags=" ending);
  the duplicates were deleted and the guard re-verified arm by
  arm. Probe before the fix: 5 of 45 valid forms governed (only
  the attached-T and plain-space AM/PM one-digit forms, whose
  guards already admitted "\d{1,2}"); after: all 45 govern, plus
  all 24 valid forms in the new test and all 10 bad forms probed
  (impossible dates, out-of-range hour/minute, seven-digit
  fraction, bogus weekday, malformed offset, ordinal day out of
  range, unknown zone) still quarantine. 2 new tests (suite now
  322, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.383s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines; zero
  raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a 3-row CSV: 3 in, 2 governed, 1 quarantined —
  the "20260315 T1:30:00" and "2026074 T1:30:00" rows governed as
  2026-03-15 and the "20260230 T1:30:00" row quarantined as
  unparseable_date). README test count corrected 320 → 322;
  module docstring documents the space-T one-digit-hour compact,
  six-digit, and ordinal forms.
  This run also retried the Nov 29 21:05 run's push first (3
  attempts, each cut by a service restart; remote HEAD verified
  still de5ece99 after each attempt — nothing landed). This run's
  files carry both blocks (suite 320 + suite 322) for a combined
  push; see the run note for the outcome.
- Nov 30, 2026, 09:05 run: a space before the T on a compact,
  six-digit, or ordinal-day COLON-LESS datetime now normalizes in
  read_claims_csv — "20260315 T103000", "20260315 T1030",
  fractional "20260315 T103000.123", timezone-suffixed "20260315
  T103000Z", "20260315 T103000+05:30", colon-less offset "20260315
  T103000+0530", named zone "20260315 T103000 GMT", AM/PM "20260315
  T103000 AM", weekday-prefixed "Sunday, 20260315 T103000",
  six-digit "031526 T103000" (MMDDYY) and "150326 T103000"
  (DDMMYY, same forms), ordinal "2026074 T103000" and "2026-074
  T103000", two-digit-year ordinal "26074 T103000" and "26-074
  T103000", and four-digit-year non-year-first compact "03152026
  T103000" and "15032026 T103000" now govern as 2026-03-15 instead
  of quarantining as unparseable_date. Same root cause as the
  03:05 run's colon-time gap: the families had no " T" guard arms
  for colon-less times at all — "[T ]" matches one separator
  character, while " T" is two — and no " T%H%M" formats, so even
  the plain space-T colon-less forms quarantined (probe before the
  fix: 0 of 31 valid forms governed; the plain-space colon-less
  baseline governed 7 of 7). Fix: 20 new " T" mirror guard arms
  (compact 5, six-digit 5, ordinal 5, two-digit-year ordinal 5),
  one mirroring each plain-space colon-less arm and each "[T ]"
  colon-less AM/PM arm; and 27 new " T%H%M%S.%f" / " T%H%M%S" /
  " T%H%M" formats (compact %Y%m%d 3, non-year-first compact
  %m%d%Y/%d%m%Y 6, six-digit %m%d%y/%d%m%y 6, ordinal %Y%j/%Y-%j
  6, two-digit-year ordinal %y%j/%y-%j 6). The mirror-insert edit
  script asserted every anchor count before writing (a first
  draft's too-naive "already present" check tripped on the
  colon-time arms sharing the " T" prefix and was fixed before
  any write). Probe after the fix: all 31 valid forms govern
  ("260315 T103000" governs as 2015-03-26, the correct DDMMYY
  reading, as does "26032015 T103000"), plus all 7 extra
  four-digit-year non-year-first forms; all 10 bad forms probed
  (impossible date, out-of-range hour/minute/second,
  seven-digit fraction, bogus weekday, unknown zone, malformed
  offset, ordinal day out of range) still quarantine. 2 new tests
  (suite now 324, all passing). Demo re-verified same run (10,000
  in → 1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.453s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines; zero
  raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a 3-row CSV: 3 in, 2 governed, 1 quarantined —
  the "20260315 T103000" and "2026074 T103000" rows governed as
  2026-03-15 and the "20260230 T103000" row quarantined as
  unparseable_date). README test count corrected 322 → 324;
  module docstring documents the space-T colon-less compact,
  six-digit, and ordinal forms.
  Next gap noted (verified by probe in the 03:05 run, still open):
  ISO week-date datetimes lack " T" arms entirely ("2026-W11-1
  T10:30:00" and "2026W111 T10:30:00" quarantine while
  plain-space "2026-W11-1 10:30:00" governs) and their
  one-digit-hour forms quarantine too (0 of 6 probed govern).
- Nov 30, 2026, 15:05 run: a space before the T, and a one-digit
  hour, on an ISO week-date datetime now normalizes in
  read_claims_csv — "2026-W11-1 T10:30:00", "2026W111 T10:30:00",
  "2026-W11-1 T10:30", fractional "2026-W11-1 T10:30:00.123",
  timezone-suffixed "2026-W11-1 T10:30:00Z" and "2026-W11-1
  T10:30:00+05:30", named zone "2026-W11-1 T10:30:00 GMT",
  weekday-prefixed "Sunday, 2026-W11-1 T10:30:00", week-only
  "2026-W11 T10:30:00" and "2026W11 T10:30:00" (its Monday),
  two-digit-year "26-W11-1 T10:30:00", "26W111 T10:30:00",
  "26-W11 T10:30:00", and "26W11 T10:30:00", one-digit-hour
  "2026-W11-1 1:30:00" and "2026-W11-1 T1:30:00" (plain-space and
  space-T, both year lengths, week-date and week-only),
  "2026-W11-1 1:30:00Z", colon-less "2026-W11-1 T103000",
  "2026W111 T103000", "2026-W11-1 T1030", "2026-W11-1
  T103000.123", "2026-W11-1 T103000Z", "2026-W11-1 T103000 AM",
  week-only "2026-W11 T103000", two-digit-year "26-W11-1
  T103000", "26W111 T103000", "26-W11 T103000", AM/PM "2026-W11-1
  T10:30:00 AM", "2026-W11-1 T10:30 AM", one-digit AM/PM
  "2026-W11-1 T1:30 AM", "2026-W11-1 T10:30:00 AM GMT",
  "2026-W11-1 T10:30:00Z AM", week-only AM/PM "2026-W11
  T10:30:00 AM", and lowercase-w "2026-w11-1 T10:30:00" and
  "26-w11-1 T1:30:00" now govern as 2026-03-09 (2026-W11-3
  T10:30:00 governs as 2026-03-11) instead of quarantining as
  unparseable_date. Same root cause as the 03:05 and 09:05 runs'
  gaps: the week-date families had no " T" guard arms at all —
  "[ T]" matches one separator character, while " T" is two — and
  no " T%H:%M" formats, and the plain colon-time arms admitted a
  two-digit hour only. Fix: 40 new " T" mirror guard arms (20 per
  year-length block: week-date 10 + week-only 10, colon-time,
  zone-suffixed, AM/PM in all three zone orders, colon-less in
  the same shapes); 8 plain colon-time arms widened from
  "\\d{2}:\\d{2}" to "\\d{1,2}:\\d{2}" in the hour position (the
  AM/PM arms already admitted "\\d{1,2}"); 12 new " T%H:%M:%S.%f"
  / " T%H:%M:%S" / " T%H:%M" / " T%H%M%S.%f" / " T%H%M%S" /
  " T%H%M" strptime formats (four-digit year, both spellings);
  and the 5 week separator regexes widened from "[ T]" to
  "(?:[ T]| T)" (four-digit week-only, two-digit-year week-date
  x2, two-digit-year week-only x2). The mirror-insert edit script
  asserted every anchor count before writing (a first draft's
  arm-count assertion tripped on the date-only arms' split
  "date,\\n flags=" ending and was fixed before any write, and a
  docstring anchor with a stray backslash was fixed the same
  way). Probe before the fix: 0 of 41 valid forms governed (the
  plain-space baseline governed 8 of 8); after: all 41 govern,
  plus all 12 bad forms probed (nonexistent week, out-of-range
  hour/minute, seven-digit fraction, bogus weekday, unknown zone,
  malformed offset, weekday 8, malformed marker, bad hour on a
  plain-space form) still quarantine. 2 new tests (suite now 326,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.391s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines and
  audit.jsonl 10,000 lines, differing only in their timestamp
  columns; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a 3-row CSV: 3 in, 2 governed, 1
  quarantined — the "2026-W11-1 T10:30:00" and "2026-W11-1
  T103000" rows governed as 2026-03-09 and the "2025-W53-1
  T10:30:00" row quarantined as unparseable_date). README test
  count corrected 324 → 326; module docstring documents the
  space-T and one-digit-hour week-date forms.
  Next gap noted (verified by probe this run, still open):
  comma month-name datetimes lack " T" arms ("March 15, 2026
  T10:30:00" and "March 15, 2026 T103000" quarantine while the
  day-first "15 Mar 2026 T10:30:00" governs; numeric hyphen,
  slash, dot, underscore, and ISO families with " T" already
  govern).

- Nov 30, 2026 build block (9:05 PM run):
  hour-only AM/PM month-name datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a month-name date carrying only an hour on a 12-hour clock
  ("Mar 15, 2026 10 AM", "15 Mar 2026 2 PM", or a T- or
  space-T-separated "Mar 15, 2026T10 AM" / "Mar 15, 2026 T10
  AM", the way human-written exports write month-name
  datetimes) now has the hour rewritten to a minutes-bearing
  time ("10:00 AM") before the marker strip, so it governs
  instead of quarantining as unparseable_date, across the
  comma month-first, no-comma month-first, day-first, and
  hyphenated shapes and both year widths, with the same
  weekday-prefix, ordinal, day-of, "Sept", period, and
  timezone-suffix handling (marker-before-suffix "10 AM Z"
  reaches the rewrite already stripped; suffix-before-marker
  "10Z AM", "10 +05:30 AM", "10 GMT AM" is kept with the
  hour, spacing preserved); the separator before the hour must
  be a space or a T, so a minutes component ("10:30 AM") is
  never rewritten, and an impossible hour-only datetime ("Feb
  30, 2026 10 AM", "March 15, 2026 25 AM") or a malformed
  marker ("10 XM") or suffix ("10 AM +99:99") is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; no new
  formats were needed — the existing %H:%M formats parse the
  rewritten time; 2 new tests (suite now 328, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 0.384s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines
  and audit.jsonl 10,000 entries, differing only in their
  timestamp columns — verified by stripping timestamps and
  comparing across two runs; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on an hour-only
  month-name-datetime 2-row CSV: 2 in, 1 governed, 1
  quarantined — the "Mar 15, 2026 10 AM" row governed as
  2026-03-15 and the "Feb 30, 2026 10 AM" row quarantined as
  unparseable_date). README test count corrected 326 → 328;
  module docstring documents the hour-only AM/PM forms.
  Correction (verified by probe this run): the Nov 30 15:05
  run's "next gap" is CLOSED, not open — comma month-name
  space-T datetimes govern already (28/28 valid forms and
  31/31 edge combos govern, all bad forms still quarantine;
  one-digit-hour space-T also governs 22/22 across the slash,
  dot, underscore, numeric-hyphen, ISO, compact, and
  month-name families, and colon-less space-T governs 24/24
  across the numeric families). No code changed for those
  families this run; the 15:05 probe note must have run
  against a stale read.
  Note (verified by probe this run, not a bug fixed): the
  slash family's five-digit colon-less time ("03/15/2026
  T10300") governs through strptime %S leniency, as its code
  comment already documents — the month-name and hyphen
  families refuse the same form by design via their strict
  guards, so the difference is intentional, not a defect.
  Next gap noted (verified by probe this run, still open): a
  trailing period after an AM/PM marker in the month-name
  family ("March 15, 2026 10:30:00 AM.", "Mar 15, 2026 10
  AM.") quarantines while the slash family ("03/15/2026
  10:30 AM.") governs — the month-name trailing-period
  rewrite runs after the marker strip, so the stripped
  candidate never gets its marker removed; hour-only AM/PM
  also still quarantines in the ISO (space/T-attached),
  underscore, numeric-hyphen, and compact families (the
  slash, dot, and ISO space-T forms that govern do so only
  through strptime %H%M leniency misreading the hour).

- Dec 1, 2026 build block (3:05 AM run):
  trailing period after an AM/PM marker in month-name
  datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  as a month-name datetime carrying a sentence-final period
  after the 12-hour marker ("Mar 15, 2026 10:30 AM.",
  "March 15, 2026 10:30:00 AM.", or an hour-only "Mar 15,
  2026 10 AM.") now has the single trailing period dropped
  before the marker-suffix step, so the stripped candidate
  flows through the marker-suffix, hour-only, and marker
  strips normally instead of quarantining as
  unparseable_date, across the comma month-first, no-comma
  month-first, day-first, and hyphenated shapes and both
  year widths, with the same weekday-prefix, ordinal,
  day-of, "Sept", period, and timezone-suffix handling
  (the period may trail the marker or its zone suffix,
  "10:30 AM Z.", "10:30 AM +05:30.", "10:30 AM GMT."; a
  suffix before the marker, "10Z AM.", is kept with the
  hour); a double period ("10:30 AM.."), a malformed
  marker ("10:30 XM."), an unknown zone ("10:30 AM XYZ."),
  or a malformed offset ("10:30 AM +99:99.") is left
  untouched so the gates quarantine it normally, as does
  an impossible date carrying a valid trailing period
  ("Feb 30, 2026 10:30 AM."); the quality gates stay
  strict and see only the normalized value; no new formats
  were needed — the existing %H:%M formats parse the
  stripped time; 2 new tests (suite now 330, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 0.388s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines
  and audit.jsonl 10,000 entries, differing only in their
  timestamp columns — verified by stripping timestamps and
  comparing across two runs; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  trailing-period month-name-datetime 2-row CSV: 2 in, 1
  governed, 1 quarantined — the "Mar 15, 2026 10:30 AM."
  row governed as 2026-03-15 and the "Feb 30, 2026 10:30
  AM." row quarantined as unparseable_date). README test
  count corrected 328 → 330; module docstring documents
  the trailing-period-after-marker forms. Correction
  (caught by the suite this run, not a probe): the first
  pass stripped a period only directly after the marker,
  so a period trailing the zone suffix ("10:30 AM Z.")
  still quarantined — one valid test failed, and the strip
  was extended to the marker's optional zone suffix (same
  zone list as the marker-suffix step) before re-running;
  a malformed suffix still does not match and still
  quarantines.
  Next gap noted (verified by probe this run, still open):
  hour-only AM/PM still quarantines in the ISO
  (space/T-attached), underscore, numeric-hyphen, and
  compact families ("2026-03-15 10 AM", "2026-03-15T10
  AM", "2026_03_15 10 AM", "03-15-2026 10 AM", "20260315
  10 AM" — verified 0 of 5 govern, while the slash and dot
  forms "03/15/2026 10 AM" and "2026.03.15 10 AM" govern
  only through strptime %H%M leniency misreading the hour,
  as the earlier note already records).

- Dec 1, 2026 build block (9:05 AM run):
  hour-only AM/PM datetimes in the ISO, underscore,
  numeric-hyphen, and compact families (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  with only the hour on a 12-hour clock ("2026-03-15 10
  AM", "2026-03-15T10 AM", "2026_03_15 10 AM",
  "03-15-2026 10 AM", "20260315 10 AM") now has the hour
  rewritten to a minutes-bearing time ("10:00 AM") between
  the marker-suffix strip and the marker strip, so the
  marker strips and the existing %H:%M formats govern it
  the same way; only the date part governs, so the hour
  itself needs no conversion. The gate admits the new forms
  with two arms per date shape and separator (a combined
  marker-suffix arm covering the plain and
  marker-before-suffix orders, and a suffix-before-marker
  arm) — 12 arms for underscore (year-first, month-first,
  and two-digit-year shapes), 4 for numeric hyphen, 4 for
  compact; the ISO family needs no gate change (it is the
  fallback branch). Probe before the fix: ISO 2 of 20
  governed (the space-T "T10 AM" form and the colon-time
  regression form only), underscore 1 of 25, numeric
  hyphen 1 of 23, compact 1 of 20; after: 20 of 20, 25 of
  25, 23 of 23, 20 of 20, all with the correct date, across
  space- and T-separated, space-T, weekday-prefixed,
  attached-marker, lowercase-marker, single-digit-hour,
  month-first, day-first, and two-digit-year shapes, and
  the marker-suffix and suffix-before-marker orders
  (a suffix before the marker, "10Z AM", is kept with the
  hour, while the marker-before-suffix order, "10 AM Z",
  reaches the rewrite already stripped by the
  marker-suffix step); a malformed marker ("10 XM"), an
  unknown zone ("10 AM XYZ"), a malformed offset ("10 AM
  +99:99"), an impossible hour ("25 AM", rewritten to
  "25:00 AM" and then failing %H), or a double period
  ("10 AM..") is left untouched so the gates quarantine it
  normally, as does an impossible date carrying a valid
  hour-only time ("Feb 30, 2026 10 AM") — all 36 bad forms
  still quarantine. Fixed in the same run, caught by the
  probe: a numeric offset before the marker in the ISO
  branch ("2026-03-15 10 +05:30 AM", and its colon-time
  twin "2026-03-15 10:30:00 +05:30 AM") quarantined while
  the named-zone order governed — the second timezone
  strip dropped the offset without rstripping, leaving a
  trailing space that strptime rejects ("unconverted data
  remains"); the strip now rstrips, matching its sibling
  strip and the underscore/hyphen/compact bodies, and the
  colon-time twins ("10:30:00 +05:30 AM", "10:30 +05:30
  AM", "10:30:00 +0530 AM", "10:30:00 -04:00 AM") were
  verified governing; 8 new tests (suite now 338, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged;
  runtime 0.387s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv
  10,001 lines and audit.jsonl 10,000 entries, differing
  only in their timestamp columns — verified by stripping
  timestamps and comparing across two runs; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested
  on an hour-only ISO-datetime 2-row CSV: 2 in, 1 governed,
  1 quarantined — the "2026-03-15 10 AM" row governed as
  2026-03-15 and the "2026-02-30 10 AM" row quarantined
  as unparseable_date). README test count corrected 330 →
  338; module and function docstrings document the
  hour-only forms. Correction (caught during the edit,
  not a probe): the gate insertion first landed before
  each gate's closing line, which also closes the old
  last arm's fullmatch call — the three gates were repaired
  (missing close restored after the old last arm,
  redundant close removed before the closing line) before
  the suite ran; no other code changed.
  Next gap noted (verified by probe this run, still open):
  trailing period after an AM/PM marker in the compact
  family ("20260315 10:30:00 AM.", "20260315 10 AM." —
  verified 0 of 3 govern) — the compact gate admits no
  trailing period and the compact body has no period strip,
  while the ISO, underscore, and numeric-hyphen families
  already strip one; the hour-only compact forms without
  a period govern.

- Dec 1, 2026 build block (3:05 PM run):
  trailing period after an AM/PM marker in the compact
  family (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  as a compact datetime carrying a sentence-final period
  after the AM/PM marker ("20260315 10:30:00 AM.",
  "20260315 10 AM.", or a marker-suffix form "20260315
  10:30:00 AM Z.", "20260315 10:30:00 AM +05:30.", the way
  a datetime copied out of a sentence carries its period)
  now has the single trailing period dropped before the
  marker-suffix strip and governs instead of quarantining
  as unparseable_date, as do a basic ISO form
  ("20260315T103000 AM."), a fractional-second form
  ("20260315 10:30:00.123 AM."), a no-seconds form
  ("20260315 10:30 AM."), a lowercase marker
  ("20260315 10:30:00 am."), and a weekday-prefixed form
  ("Sunday, 20260315 10:30:00 AM."); 16 compact AM/PM
  guard arms widened with an optional trailing period;
  while a double period ("20260315 10:30:00 AM.."), a
  period after an unknown zone ("20260315 10:30:00 AM
  XYZ."), a malformed marker ("20260315 10:30:00 XM."),
  or an impossible date carrying a valid marker period
  ("20260230 10:30:00 AM.") is left untouched so the
  gates quarantine it normally; a period after the year
  or the time ("20260315.", "20260315 10:30:00.") is
  also left untouched (a separate gap); the quality gates
  stay strict and see only the normalized value; 2 new
  tests (suite now 340, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.384s; governed, quarantine,
  and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000
  entries, identical modulo timestamps; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested
  on a trailing-period 2-row CSV: 2 in, 1 governed,
  1 quarantined).
  Next gap noted (verified by probe this run, still open):
  trailing period after the year or the time in the compact
  family ("20260315.", "20260315 10:30:00." — verified 0 of 3
  govern, including a zone-suffixed "20260315 10:30:00 Z.");
  the two-digit-year compact family has the same AM/PM-period
  gap ("031526 10:30 AM.", "031526 10 AM." — verified 0 of 2
  govern).

- Dec 1, 2026 build block (9:05 PM run):
  trailing period after the year or the time in the
  four-digit-year compact family (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written
  as a compact date or datetime carrying a sentence-final
  period after the year ("20260315.") or after the time
  ("20260315 10:30:00.", "20260315T10:30:00.",
  "20260315 10:30.", a fractional "20260315 10:30:00.999.",
  a colon-less "20260315T103000.", "20260315 103000.",
  "20260315T1030.", or a zone-suffixed "20260315 10:30:00
  Z.", "20260315 10:30:00+05:30.", "20260315 10:30:00
  GMT.", "20260315T10:30:00-04:00.", a fractional-suffixed
  "20260315 10:30:00.123Z.", "20260315 10:30:00.123+05:30.",
  and weekday-prefixed forms) now has the single trailing
  period dropped first in the compact branch, before the
  AM/PM and timezone strips, so the marker and the suffix
  strip normally and only the date part governs; 14 compact
  guard arms widened with an optional trailing period (the
  plain date arm, the weekday-prefixed date arm, 4 colon-time
  arms, 2 fractional arms, 6 colon-less arms — the AM/PM arms
  were already widened by the 3:05 PM run); while a double
  period ("20260315..", "20260315 10:30:00.999.."), a period
  followed by anything else ("20260315.10:30:00"), an
  unknown zone ("20260315 10:30:00 XYZ."), a malformed
  offset ("20260315 10:30:00+99:99."), an out-of-range time
  ("20260315 25:00:00."), a bogus weekday ("Funday,
  20260315."), or an impossible date carrying a valid period
  ("20260230.") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 342, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 0.393s;
  governed, quarantine, and summary.json outputs byte-identical
  to pre-run outputs; audit.csv 10,001 lines and audit.jsonl
  10,000 entries, identical modulo timestamps; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested
  on a trailing-period 2-row CSV: 2 in, 1 governed,
  1 quarantined — the "20260315 10:30:00." row governed as
  2026-03-15 and the "20260230." row quarantined as
  unparseable_date). README test count corrected 340 → 342;
  module and function docstrings document the trailing-period
  year/time forms. Correction (caught during the edit, not a
  probe): the guard-widening script first used raw strings
  with doubled backslashes for the colon-less arms, which
  matched nothing — fixed to single backslashes before any
  file was written; no other code changed.
  Next gap noted (verified by probe this run, still open):
  the two-digit-year compact family has the same
  AM/PM-period gap ("031526 10:30 AM.", "031526 10 AM." —
  verified 0 of 2 govern) and the same trailing-period
  year/time gap (unprobed); the four-digit-year non-year-first
  compact family ("03152026.") is unprobed too.

- Dec 2, 2026 build block (3:05 AM run):
  trailing period after the year, the time, and the AM/PM
  marker in the two-digit-year compact family
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a two-digit-year compact date or
  datetime carrying a sentence-final period after the year
  ("031526."), after the time ("031526 10:30:00.",
  "031526T10:30:00.", "031526 10:30.", a fractional
  "031526 10:30:00.999.", a colon-less "031526T103000.",
  "031526 103000.", "031526T1030.", or a zone-suffixed
  "031526 10:30:00 Z.", "031526 10:30:00+05:30.",
  "031526 10:30:00 GMT.", "031526T10:30:00-04:00.", a
  fractional-suffixed "031526 10:30:00.123Z.",
  "031526 10:30:00.123+05:30.", and weekday-prefixed forms)
  or after the AM/PM marker ("031526 10:30:00 AM.",
  "031526 10:30 AM.", a marker-suffix form "031526 10:30:00
  AM Z.", "031526 10:30:00 AM +05:30.", a fractional
  "031526 10:30:00.123 AM.", a colon-less "031526T103000
  AM.", "031526 103000 AM.", a lowercase marker "031526
  10:30:00 am.", and a day-first form "150326 10:30 AM.")
  now has the single trailing period dropped first in the
  two-digit-year compact branch, before the AM/PM and
  timezone strips, so the marker and the suffix strip
  normally and only the date part governs; 25 two-digit-year
  compact guard arms widened with an optional trailing
  period plus a dotted plain-date arm (the weekday-prefixed
  date arm, 6 colon-time arms, 6 AM/PM arms, and 12
  colon-less arms); while a double period ("031526..",
  "031526 10:30:00 AM.."), a period followed by anything
  else ("031526.10:30:00"), an unknown zone ("031526
  10:30:00 XYZ."), a malformed offset ("031526
  10:30:00+99:99."), an out-of-range time ("031526
  25:00:00."), a bogus weekday ("Funday, 031526."), or an
  impossible date carrying a valid period ("023026.",
  "023026 10:30:00 AM.") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 4 new tests (suite now 346,
  all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.389s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv
  10,001 lines and audit.jsonl 10,000 entries, identical
  modulo timestamps; zero raw member IDs, zero patient names
  in all outputs; CLI smoke-tested on a trailing-period
  two-digit-year 2-row CSV: 2 in, 1 governed, 1 quarantined
  — the "031526 10:30:00." row governed as 2026-03-15 and
  the "023026." row quarantined as unparseable_date).
  README test count corrected 342 → 346; module and function
  docstrings document the trailing-period two-digit-year
  forms. Correction (caught before any file was written, not
  a probe): the guard-widening script's end line pointed at
  the body comment, not the guard's closing line — fixed
  before applying; no other code changed.
  Next gap noted (verified by probe this run, still open):
  hour-only AM/PM in the two-digit-year compact family
  ("031526 10 AM", "031526T10 AM" — verified 3 of 11 govern,
  only the colon-time forms; the Dec 1 9:05 AM hour-only run
  covered the four-digit-year, non-year-first, underscore,
  and numeric-hyphen families but its 4 compact arms did not
  reach the two-digit-year shapes) — the two-digit-year
  compact body has no hour-only rewrite, so the
  trailing-period hour-only forms ("031526 10 AM.") quarantine
  the same way until it lands.

- Dec 2, 2026 build block (9:05 AM run):
  hour-only AM/PM in the two-digit-year compact family
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a two-digit-year compact datetime
  with only the hour on a 12-hour clock ("031526 10 AM",
  "031526 2 PM", "031526 12 AM", "031526 12 PM", a lowercase
  "031526 10 am", an attached marker "031526 10AM", a
  T-separated "031526T10 AM", a space-T "031526 T10 AM", a
  weekday-prefixed "Sunday, 031526 10 AM", a marker-suffix
  form "031526 10 AM Z", "031526 10 AM +05:30", "031526 10 AM
  GMT", a suffix-before-marker form "031526 10Z AM",
  "031526 10z AM", "031526 10 +05:30 AM", "031526 10 GMT AM",
  a one-digit hour "031526 9 AM", a day-first "150326 10 AM",
  and a trailing-period "031526 10 AM.") now has the hour
  rewritten to a minutes-bearing time ("10:00 AM") in the
  two-digit-year compact branch, between the marker-suffix
  strip and the marker strip, so the marker strip and the
  %H:%M formats govern it the same way; only the date part
  governs. 4 two-digit-year compact guard arms added (plain
  and space-T, each in marker-suffix and suffix-before-marker
  order, each with a single optional trailing period); while
  a malformed marker ("031526 10 XM"), an unknown zone
  ("031526 10 AM XYZ"), a malformed offset ("031526 10 AM
  +99:99", "031526 10+99:99 AM"), an impossible hour
  ("031526 25 AM", "031526 24 AM"), a bogus weekday
  ("Funday, 031526 10 AM"), a double period ("031526 10 AM.."),
  or an impossible date carrying a valid hour-only time
  ("023026 10 AM") is left untouched so the gates quarantine
  it normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 348, all passing).
  Probe before the fix: 1 of 20 valid forms governed (only the
  colon-time control "031526 10:30 AM"), 9 of 9 bad forms
  quarantined; after the fix 20 of 20 govern, 9 of 9 still
  quarantine. Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.398s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines
  and audit.jsonl 10,000 entries, identical modulo timestamps;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on an hour-only two-digit-year 2-row CSV: 2 in,
  1 governed, 1 quarantined — the "031526 10 AM" row governed
  as 2026-03-15 and the "023026 10 AM" row quarantined as
  unparseable_date). README test count corrected 346 → 348;
  module and function docstrings document the hour-only
  two-digit-year forms. Corrections (caught during the edit,
  not probes): the guard-widening script's module-docstring
  anchor quoted the function-docstring wording of the
  trailing-period paragraph — fixed to the shorter module
  wording before any file was written; and the new tests were
  first written with doubled backslashes (\\n and \\\") that
  broke CSV parsing — fixed to single backslashes and both
  tests re-verified before the full suite ran; no other code
  changed.
  Next gap noted (verified by probe this run, still open):
  hour-only AM/PM in the two-digit-year ordinal family
  ("26074 10 AM" — verified 1 of 8 govern, only the
  colon-time control "26074 10:30 AM"; 4 of 4 bad forms
  quarantine). The four-digit-year non-year-first compact
  trailing-period family was also probed this run and is NOT
  a gap: 6 of 6 valid forms govern ("03152026.", "03152026
  10:30:00.", "15032026." and siblings), 3 of 3 bad
  quarantine — the Dec 1 9:05 PM plain-period strip already
  covers it through the shared compact branch.

- Dec 2, 2026 build block (3:05 PM run):
  hour-only AM/PM in the two-digit-year ordinal family
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a two-digit-year ordinal datetime
  with only the hour on a 12-hour clock ("26074 10 AM",
  "26074 2 PM", "26074 12 AM", "26074 12 PM", a lowercase
  "26074 10 am", an attached marker "26074 10AM", a
  T-separated "26074T10 AM", a space-T "26074 T10 AM", a
  weekday-prefixed "Sunday, 26074 10 AM", a marker-suffix
  form "26074 10 AM Z", "26074 10 AM +05:30", "26074 10 AM
  GMT", a suffix-before-marker form "26074 10Z AM",
  "26074 10z AM", "26074 10 +05:30 AM", "26074 10 GMT AM",
  a one-digit hour "26074 9 AM", a hyphen spelling
  "26-074 10 AM", and a T-separated hyphen spelling
  "26-074T10 AM") now has the hour rewritten to a
  minutes-bearing time ("10:00 AM") in the two-digit-year
  ordinal branch, between the marker-suffix strip and the
  marker strip, so the marker strip and the %H:%M formats
  govern it the same way; only the date part governs. 6
  two-digit-year ordinal guard arms added (plain and
  space-T, each in plain, marker-suffix, and
  suffix-before-marker order); while a malformed marker
  ("26074 10 XM"), an unknown zone ("26074 10 AM XYZ"), a
  malformed offset ("26074 10 AM +99:99", "26074 10+99:99
  AM"), an impossible hour ("26074 25 AM", "26074 24 AM"),
  a bogus weekday ("Funday, 26074 10 AM"), a double period
  ("26074 10 AM.."), or an impossible date carrying a valid
  hour-only time ("26366 10 AM") is left untouched so the
  gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 350, all passing). Probe before the fix: 1 of
  20 valid forms governed (only the colon-time control
  "26074 10:30 AM"), 9 of 9 bad forms quarantined; after
  the fix 20 of 20 govern, 9 of 9 still quarantine. Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.394s; governed,
  quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines and audit.jsonl
  10,000 entries, 1,589 governed + 8,411 quarantined,
  identical modulo timestamps; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on an
  hour-only two-digit-year ordinal 2-row CSV: 2 in,
  1 governed, 1 quarantined — the "26074 10 AM" row governed
  as 2026-03-15 and the "26366 10 AM" row quarantined as
  unparseable_date). README test count corrected 348 → 350;
  module and function docstrings document the hour-only
  two-digit-year ordinal forms. Correction (caught during
  the edit, not a probe): the function-docstring edit's
  anchor quoted the line-start wording of the paragraph —
  the sentence continues a prior line — fixed to the full
  continuation wording before applying; no other code
  changed.
  Next gap noted (verified by probe this run, still open):
  trailing period in the two-digit-year ordinal family
  ("26074 10 AM." — verified 0 of 1 govern; the ordinal
  branch has no trailing-period strip, so the period blocks
  both the guard and the marker strip). The hour-only
  trailing-period form quarantines the same way until a
  trailing-period block lands for this family.

- Dec 2, 2026 build block (9:05 PM run):
  trailing period in the two-digit-year ordinal family
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a two-digit-year ordinal date or
  datetime carrying a sentence-final period ("26074.",
  "26-074.", "26074 10:30:00.", "26074 10:30 AM.",
  "26074 10 AM.", "26074T10:30:00.", "26074 10 AM Z.",
  "26074 10:30:00 GMT.", a weekday-prefixed "Sunday, 26074.",
  a fractional-second "26074 10:30:00.123.", a colon-less
  basic "26074T103000.", a one-digit hour "26074 9 AM.", a
  marker-suffix "26074 10 AM +05:30.", a hyphen spelling
  "26-074 10 AM.", a marker-plus-offset
  "26074 10:30:00 AM +05:30.", and a suffix-before-marker
  "26074 10Z AM.") now has the single trailing period dropped
  first in the two-digit-year ordinal branch, before the AM/PM
  and timezone strips, so the marker and suffix strips run
  normally; 31 guard arms widened with an optional trailing
  period (29 multi-line arms, the bare five-digit arm, and
  the hyphen arm); while a double period ("26074..",
  "26074 10 AM.."), an impossible date ("26366.",
  "26366 10 AM."), a malformed marker ("26074 10 XM."),
  an unknown zone ("26074 10 AM XYZ."), a bogus weekday
  ("Funday, 26074."), a non-trailing period
  ("26074.10:30:00"), or an impossible hour ("26074 25 AM.")
  is left untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 352, all passing). Probe before the
  fix: 0 of 16 valid forms governed, 9 of 9 bad forms
  quarantined; after the fix 16 of 16 govern, 9 of 9 still
  quarantine. Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.387s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines
  and audit.jsonl 10,000 entries, identical modulo
  timestamps; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a trailing-period
  two-digit-year ordinal 2-row CSV: 2 in, 1 governed,
  1 quarantined — the "26074 10 AM." row governed as
  2026-03-15 and the "26366 10 AM." row quarantined as
  unparseable_date). README test count corrected 350 → 352;
  module and function docstrings document the trailing-period
  two-digit-year ordinal forms. Correction (caught by the
  probe import, not the suite): the guard-widening script's
  line splice cut one character too few, leaving 29 guard
  arms syntactically broken — repaired the 29 lines and
  re-verified before the suite ran; no other code changed.
  Unlike the compact family, no second marker-specific
  period strip was added — the single plain strip runs first
  and already drops a period after a marker or a suffix.
  Next gap noted (verified by probe this run, still open):
  trailing period in the four-digit-year ordinal family
  ("2026074." — verified 0 of 12 govern, 8 of 8 bad forms
  quarantine; the four-digit ordinal branch has no
  trailing-period strip either).

- Dec 3, 2026 build block (3:05 AM run):
  trailing period + hour-only AM/PM in the four-digit-year
  ordinal family (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a four-digit-year ordinal date or datetime carrying a
  sentence-final period ("2026074.", "2026-074.",
  "2026074 10:30:00.", "2026074 10:30 AM.", "2026074 10 AM.",
  "2026074T10:30:00.", "2026074 10 AM Z.",
  "2026074 10:30:00 GMT.", a weekday-prefixed "Sunday,
  2026074.", a fractional-second "2026074 10:30:00.123.", a
  colon-less basic "2026074T103000.", and a one-digit hour
  "2026074 9 AM.") now has its single trailing period dropped
  first in the four-digit-year ordinal branch, before the AM/PM
  and timezone strips, so the marker and suffix strips run
  normally; 23 multi-line guard arms widened with an optional
  trailing period (22 datetime arms plus the weekday-prefixed
  bare arm), the hyphen bare arm widened the same way, and a
  new "\d{7}\." arm for the bare dotted form, plus 6 new
  hour-only AM/PM guard arms (plain and space-T, each in plain,
  marker-suffix, and suffix-before-marker order) — the probe's
  hour-only forms ("2026074 10 AM.", "2026074 9 AM.") needed
  them, because this branch, unlike the two-digit-year ordinal
  branch, never had an hour-only rewrite: the hour is now
  rewritten to a minutes-bearing time ("10:00 AM") in the
  branch, between the marker-suffix strip and the marker strip,
  so the marker strip and the %H:%M formats govern it the same
  way; only the date part governs. While a double period
  ("2026074..", "2026074 10 AM.."), an impossible date
  ("2026366.", "2026366 10 AM."), a malformed marker
  ("2026074 10 XM."), an unknown zone ("2026074 10 AM XYZ."),
  a bogus weekday ("Funday, 2026074."), a non-trailing period
  ("2026074.10:30:00"), or an impossible hour ("2026074 25 AM.")
  is left untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 354, all passing). Probe before the
  fix: 0 of 12 valid forms governed, 8 of 8 bad forms
  quarantined; after the fix 12 of 12 govern, 8 of 8 still
  quarantine; a broader hour-only check (20 valid forms
  mirroring the two-digit-year ordinal coverage, both spellings
  and both suffix orders) also governs 20 of 20, 9 of 9 bad
  still quarantine. Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.380s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines and audit.jsonl 10,000 entries, 1,589 governed +
  8,411 quarantined, identical modulo timestamps; zero raw
  member IDs, zero patient names in all outputs; CLI
  smoke-tested on a trailing-period four-digit-year ordinal
  2-row CSV: 2 in, 1 governed, 1 quarantined — the "2026074
  10 AM." row governed as 2026-03-15 and the "2026366 10 AM."
  row quarantined as unparseable_date). README test count
  corrected 352 → 354; module and function docstrings document
  the trailing-period and hour-only four-digit-year ordinal
  forms. Correction (caught by the edit script's own
  assertion, not the suite): the guard region ended one line
  earlier than assumed (line 6410, not 6411) — fixed before
  any file was written; no other code changed.
  Next gap noted (verified by probe this run, still open):
  trailing period in the ISO week-date family ("2026-W11-1.",
  "2026W111.", "2026-W11." — verified 1 of 8 govern, only the
  no-period control; 6 of 6 bad forms quarantine; week 11 of
  2026 runs Mon Mar 9 to Sun Mar 15, so -1 forms expect
  2026-03-09 and -7 forms 2026-03-15). Probe saved at
  ~/workspace/eb1a-open-source/probe-trailing-period-iso-week.py.
  Trailing period was also probed this run and is NOT a gap in
  the ISO, month-name, numeric-hyphen, slash, year-first-slash,
  dot-separated, or underscore families (all valid forms govern,
  all bad forms quarantine).

- Dec 3, 2026 build block (9:05 AM run):
  trailing period in the ISO week-date family (read_claims_csv in
  hipaa_pipeline_framework/io.py) — closes the gap the 3:05 AM run
  left open. A service_date written as a four-digit-year ISO week
  date or datetime carrying a sentence-final period
  ("2026-W11-1.", "2026W111.", "2026-W11.", "2026W11.",
  "2026-W11-1 10:30:00.", "2026-W11-1 10:30:00 AM.",
  "2026-W11-1 10:30:00 GMT.", "2026-W11-1T103000.",
  "2026-W11 10:30:00.", a weekday-prefixed "Sunday,
  2026-W11-7.") now has its single trailing period dropped first
  in the ISO week-date branch, before the AM/PM and timezone
  strips, so the marker and suffix strips run normally; all 45
  guard arms widened with an optional trailing period (4
  single-line date-only arms plus 41 multi-line arms covering
  both spellings, week-only forms, and every datetime suffix
  order). 2 new tests (suite now 356, all passing). Probe before
  the fix: 1 of 8 valid forms governed (only the no-period
  control), 6 of 6 bad forms quarantined; after the fix 8 of 8
  govern, 6 of 6 still quarantine; a broader datetime check (20
  valid forms across marker, zone, fractional-second, colon-less,
  and week-only datetime arms, both spellings and lowercase-w)
  also governs 20 of 20, 9 of 9 bad still quarantine. Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.382s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 entries,
  1,589 governed + 8,411 quarantined, identical modulo timestamps;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a trailing-period ISO week-date 2-row CSV: 2 in,
  1 governed, 1 quarantined — the "2026-W11-1." row governed as
  2026-03-09 and the "2026-W54-1." row quarantined as
  unparseable_date). README test count corrected 354 → 356; the
  module docstring documents the trailing-period ISO week-date
  forms (the function docstring has no week-date section).
  Probes saved at
  ~/workspace/eb1a-open-source/probe-trailing-period-iso-week.py
  and
  ~/workspace/eb1a-open-source/probe-trailing-period-iso-week-datetimes.py.
  Next gap noted (verified by probe this run, still open):
  trailing period in the two-digit-year ISO week-date family
  ("26-W11-1.", "26W111.", "26-W11." — verified 1 of 8 govern,
  only the no-period control; 6 of 6 bad forms quarantine; week
  11 of 2026 runs Mon Mar 9 to Sun Mar 15, so -1 forms expect
  2026-03-09 and -7 forms 2026-03-15). Probe saved at
  ~/workspace/eb1a-open-source/probe-trailing-period-2digit-iso-week.py.

- Dec 3, 2026 build block (3:05 PM run):
  trailing period in the two-digit-year ISO week-date family
  (read_claims_csv in hipaa_pipeline_framework/io.py) — closes
  the gap the 9:05 AM run left open. A service_date written as a
  two-digit-year ISO week date or datetime carrying a
  sentence-final period ("26-W11-1.", "26W111.", "26-W11.",
  "26W11.", "26-W11-1 10:30:00.", "26-W11-1 10:30:00 AM.",
  "26-W11-1 10:30:00 GMT.", "26W111T103000.", "26-W11 10:30:00.",
  a weekday-prefixed "Sunday, 26-W11-7.") now has its single
  trailing period dropped first in the two-digit-year ISO
  week-date branch, before the AM/PM and timezone strips, so the
  marker and suffix strips run normally; all 45 guard arms
  widened with an optional trailing period (4 single-line
  date-only arms plus 41 multi-line arms covering both spellings,
  week-only forms, and every datetime suffix order). 2 new tests
  (suite now 358, all passing). Probe before the fix: 1 of 8
  valid forms governed (only the no-period control), 6 of 6 bad
  forms quarantined; after the fix 8 of 8 govern, 6 of 6 still
  quarantine; a broader datetime check (20 valid forms across
  marker, zone, fractional-second, colon-less, and week-only
  datetime arms, both spellings and lowercase-w) also governs 20
  of 20, 9 of 9 bad still quarantine. Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.384s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines and audit.jsonl 10,000 entries, 1,589
  governed + 8,411 quarantined, identical modulo timestamps;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a trailing-period two-digit-year ISO week-date
  2-row CSV: 2 in, 1 governed, 1 quarantined — the "26-W11-1
  10:30:00." row governed as 2026-03-09 and the "26-W54-1." row
  quarantined as unparseable_date). README test count corrected
  356 → 358; the module docstring documents the trailing-period
  two-digit-year ISO week-date forms (the function docstring has
  no week-date section). Probes saved at
  ~/workspace/eb1a-open-source/probe-trailing-period-2digit-iso-week.py
  and
  ~/workspace/eb1a-open-source/probe-trailing-period-2digit-iso-week-datetimes.py.
  Next gap noted (verified by probe this run, still open):
  hour-only AM/PM in the two-digit-year ISO week-date family
  ("26-W11-1 10 AM", "26W111 10 AM", "26-W11 10 AM" — verified 2
  of 11 govern, only the no-period control and the colon-time
  "26-W11-1 10:30 AM"; 6 of 6 bad forms quarantine; week 11 of
  2026 runs Mon Mar 9 to Sun Mar 15, so -1 forms expect
  2026-03-09 and -7 forms 2026-03-15). Probe saved at
  ~/workspace/eb1a-open-source/probe-hour-only-2digit-iso-week.py.

- Dec 3, 2026 build block (9:05 PM run):
  hour-only AM/PM in the two-digit-year ISO week-date family
  (read_claims_csv in hipaa_pipeline_framework/io.py) — closes
  the gap the 3:05 PM run left open. A service_date written as a
  two-digit-year ISO week-date or week-only datetime with only
  the hour on a 12-hour clock ("26-W11-1 10 AM", "26W111 10 AM",
  "26W111T10 AM", "26-W11 10 AM", "26-W11-1 10 AM GMT",
  "26-W11-1 10Z AM", "26-W11 10 GMT AM", a weekday-prefixed
  "Sunday, 26-W11-7 10 AM", a one-digit hour "26-W11-1 1 AM",
  a trailing-period "26-W11-1 10 AM.") now has its hour
  rewritten to a minutes-bearing time ("10:00 AM") in the
  two-digit-year ISO week-date branch, between the marker-suffix
  strip and the marker strip, so the marker strip and the %H:%M
  formats govern it the same way; 12 new guard arms (plain and
  space-T, each in plain, marker-suffix, and suffix-before-marker
  order, for both the week-date and the week-only shapes). 2 new
  tests (suite now 360, all passing). Probe before the fix: 2 of
  11 valid forms governed (only the no-period control and the
  colon-time "26-W11-1 10:30 AM"), 6 of 6 bad forms quarantined;
  after the fix 11 of 11 govern, 6 of 6 still quarantine; a
  broader hour-only check (20 valid forms across T separators,
  attached markers, lowercase-w, both marker orders, week-only
  forms, and the %y pivot years 99/69) also governs 20 of 20,
  9 of 9 bad still quarantine. Correction during the run: the
  probe's bad form "26-W11-1 13 AM" was replaced with
  "26-W11-1 25 AM" — an hour of 13 governs in every other
  hour-only branch (the time is validated as a 24-hour %H
  value, 0-23), and the ordinal probe's convention is the
  impossible hour 25, which fails %H. Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.394s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines and audit.jsonl 10,000 entries, 1,589
  governed + 8,411 quarantined, identical modulo timestamps;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on an hour-only two-digit-year ISO week-date
  2-row CSV: 2 in, 1 governed, 1 quarantined — the "26-W11-1
  10 AM." row governed as 2026-03-09 and the "26-W54-1 10 AM"
  row quarantined as unparseable_date). README test count
  corrected 358 → 360; the module docstring documents the
  hour-only two-digit-year ISO week-date forms (the function
  docstring has no week-date section). Probe saved at
  ~/workspace/eb1a-open-source/probe-hour-only-2digit-iso-week.py.
  Next gap noted (verified by probe this run, still open):
  hour-only AM/PM in the four-digit-year ISO week-date family
  ("2026-W11-1 10 AM", "2026W111 10 AM", "2026-W11 10 AM" —
  verified 1 of 6 govern, only the colon-time "2026-W11-1
  10:30 AM"; the four-digit-year week-date branch never had an
  hour-only rewrite, unlike the ordinal families).

- Dec 4, 2026 build block (3:05 AM run):
  hour-only AM/PM in the four-digit-year ISO week-date family
  (read_claims_csv in hipaa_pipeline_framework/io.py) — closes
  the gap the Dec 3 9:05 PM run left open. A service_date written as a
  four-digit-year ISO week-date or week-only datetime with only
  the hour on a 12-hour clock ("2026-W11-1 10 AM", "2026W111 10 AM",
  "2026W111T10 AM", "2026-W11 10 AM", "2026-W11-1 10 AM GMT",
  "2026-W11-1 10Z AM", "2026-W11 10 GMT AM", a weekday-prefixed
  "Sunday, 2026-W11-7 10 AM", a one-digit hour "2026-W11-1 1 AM",
  a trailing-period "2026-W11-1 10 AM.") now has its hour
  rewritten to a minutes-bearing time ("10:00 AM") in the
  four-digit-year ISO week-date branch, between the marker-suffix
  strip and the marker strip, so the marker strip and the %H:%M
  formats govern it the same way; 12 new guard arms (plain and
  space-T, each in plain, marker-suffix, and suffix-before-marker
  order, for both the week-date and the week-only shapes). 2 new
  tests (suite now 362, all passing). Probe before the fix: 2 of
  11 valid forms governed (only the no-period control and the
  colon-time "2026-W11-1 10:30 AM"), 6 of 6 bad forms quarantined;
  after the fix 11 of 11 govern, 6 of 6 still quarantine; a
  broader hour-only check (20 valid forms across T separators,
  attached markers, lowercase-w, both marker orders, week-only
  forms) also governs 20 of 20, 9 of 9 bad still quarantine; a
  space-T/attached-marker spot check (6 valid forms: "2026-W11-1
  T10 AM", "2026-W11 T10 AM", "2026-W11-1 10AM", "2026W111 10AM",
  "2026-W11-1 10 AM GMT.", "2026-W11-1 10AM GMT") governs 6 of 6,
  and one-digit-hour zone-before-marker forms ("2026-W11-1 1Z AM",
  "2026-W11-1 1 +05:30 AM"), marker-before-offset forms
  ("2026-W11-1 10 AM +05:00", "2026-W11-1 10 AM -04:00"), and
  weekday-prefixed zone forms ("Sunday, 2026-W11-7 10 AM GMT",
  "Sunday, 2026-W11-7 10Z AM", lowercase-w "2026-w11-1 10 am")
  all govern as well. Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.399s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines and audit.jsonl 10,000 entries, 1,589
  governed + 8,411 quarantined, identical modulo timestamps;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on an hour-only four-digit-year ISO week-date
  2-row CSV: 2 in, 1 governed, 1 quarantined — the "2026-W11-1
  10 AM." row governed as 2026-03-09 and the "2026-W54-1 10 AM"
  row quarantined as unparseable_date). README test count
  corrected 360 → 362; the module docstring documents the
  hour-only four-digit-year ISO week-date forms (the function
  docstring has no week-date section). Probes saved at
  ~/workspace/eb1a-open-source/probe-hour-only-4digit-iso-week.py,
  ~/workspace/eb1a-open-source/probe-hour-only-4digit-iso-week-broad.py,
  and ~/workspace/eb1a-open-source/probe-hour-only-4digit-iso-week-spacet.py.
  Next gap: none verified this run — the hour-only series is now
  closed in both ISO week-date year lengths, and space-T hour-only
  spot checks in the ordinal and compact/ISO families
  ("2026068 T10 AM", "2026-068 T10 AM", "26068 T10 AM",
  "26-068 T10 AM", "20260315 T10 AM", "2026-03-15 T10 AM") govern
  as well. Candidate next build block, unverified: the MIE 2027
  call for papers (paper deadline still to verify before drafting
  to it — see PROFILE-BUILD-PLAN.md item 2).
  PUSH LANDED (Dec 4 09:05 run): `github push-files` retried with the
  same paths file; main now at 4892d3c7e3222cb4da67eb8d56bb700f2253b5e5
  (verified via authenticated list_commits: message, author, parent
  c1e35285 all match; unauthenticated blob-SHA check blocked by a
  shared-IP GitHub API rate limit). The hour-only series is now closed
  in both ISO week-date year lengths.

- Dec 4, 2026 build block (3:05 PM run):
  hour-only AM/PM in the slash and dot-separated datetime families
  (read_claims_csv in hipaa_pipeline_framework/io.py) — the last
  two families without the hour-only rewrite the ISO, underscore,
  compact, ordinal, numeric hyphen, and ISO week-date families
  already carry. A service_date written as a slash or dot datetime
  with only the hour on a 12-hour clock ("03/15/2026 10 AM",
  "2026.03.15 10 AM", "03/15/2026 1 AM", "2026.03.15 1 AM",
  attached-marker "10AM", T-separated "03/15/2026T10 AM",
  day-first "15/03/2026 10 AM", year-first "2026/03/15 10 AM",
  two-digit-year "03/15/26 10 AM", weekday-prefixed
  "Sunday, 03/15/2026 10 AM", trailing-period "10 AM.",
  marker-before-suffix "10 AM Z"/"10 AM GMT", suffix-before-marker
  "10Z AM"/"10 GMT AM") now has its hour rewritten to a
  minutes-bearing time ("10:00 AM") in its own branch, between the
  marker-suffix strip and the marker strip, so the marker strip and
  the %H:%M formats govern it the same way; 4 new tests (suite now
  366, all passing). Probe before the fix: 27 of 29 valid forms
  governed, 4 of 6 bad forms quarantined — the two-digit-hour forms
  governed only by accident (the colon-less %H%M formats split "10"
  into hour 1, minute 0), a one-digit hour ("1 AM") had no format at
  all and quarantined, and an impossible hour ("25 AM") split into
  hour 2, minute 5 and governed; after the fix 29 of 29 govern, 6 of
  6 still quarantine; a broader hour-only check (24 valid forms
  across marker orders, zone-before-marker forms, one-digit-hour
  zone forms, weekday-prefixed zone forms, and the %y pivot years
  99/26) also governs 24 of 24, 9 of 9 bad still quarantine. Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.439s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 entries,
  1,589 governed + 8,411 quarantined, identical modulo timestamps;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on an hour-only slash/dot 2-row CSV: 2 in, 1 governed,
  1 quarantined — the "03/15/2026 1 AM" row governed as 2026-03-15
  and the "2026.03.15 25 AM" row quarantined as unparseable_date).
  README test count corrected 362 → 366; the module docstring
  documents the hour-only slash and dot-separated forms. Probe saved
  at ~/workspace/eb1a-open-source/probe-hour-only-slash-dot.py.
  Next gap: none verified this run — the hour-only series is now
  closed in every date family that carries AM/PM datetimes. Note:
  the MIE 2027 full-paper route the Dec 4 09:05 run left as a
  candidate is now verified CLOSED (full-paper deadline Nov 3, 2026;
  see PROFILE-BUILD-PLAN.md item 2) — the remaining MIE 2027 vehicle
  is a 3-page workshop/tutorial proposal by Jan 26, 2027.
  PUSH LANDED (Dec 4 3:05 PM run): `github push-files` (first
  attempt interrupted by a service restart — verified via
  list_commits that it had not landed, then retried with the paths
  file recreated under ~/workspace after /tmp was wiped); main now
  at 0acfe2c5afec0a3366978a0b853ed5fc064114f6 (verified via
  authenticated list_commits: message and author match; all four
  remote blob SHAs match local `git hash-object` output;
  unauthenticated commit API check blocked by a shared-IP GitHub API
  rate limit). The hour-only series is now closed in every date
  family that carries AM/PM datetimes.
- Dec 4, 2026 build block (9:05 PM run):
  single-digit month/day in the year-first ISO and underscore date
  families, plus year-first hyphenated month-name dates
  (read_claims_csv in hipaa_pipeline_framework/io.py). A
  service_date written as a year-first underscore date without
  zero-padding ("2026_3_15", "2026_03_5", "2026_3_5") quarantined
  until now — the guard arms required two-digit month and day —
  while the slash and dot year-first families already read them;
  all 18 year-first guard arms now accept one- or two-digit month
  and day, so bare and datetime forms (fractional, timezone-
  suffixed, AM/PM, hour-only, colon-less, trailing-period, and
  weekday-prefixed) govern; a bare ISO date with a single-digit
  month or day ("2026-3-15", "2026-03-5") governed until now but
  with the unpadded string as its service_date, not the canonical
  "2026-03-15" every other branch produces — a new branch parses
  and re-formats it, so the governed value is canonical (ISO
  datetimes already read single-digit components via strptime);
  and a year-first hyphenated month-name date ("2026-Mar-15",
  "2026-March-15") quarantined until now — the format list had
  only day-first and month-first orders — so "%Y-%b-%d" and
  "%Y-%B-%d" plus their colon, T, space-T, fractional, and
  colon-less datetime variants were added; 6 new tests (suite now
  372, all passing). Probe before the fix: year-first underscore
  single-digit bare and datetime forms quarantined 0 of 6,
  year-first hyphenated month-name bare and datetime forms
  quarantined 0 of 4, bare ISO single-digit forms governed 2 of 2
  but unpadded; after the fix a 15-form probe with correct
  expected dates passes 15 of 15, and the full positive/negative
  test rows (11 underscore, 4 bare ISO, 12 year-first month-name
  valid; 6 + 3 + 6 bad) all behave. Two probe-2 readings were
  artifacts, checked, not gaps: single-digit slash forms govern
  to March 5 ("03/5/2026" -> 2026-03-05) and week-only forms
  govern to Monday ("2026-W11" -> 2026-03-09) — the probe had
  expected March 15 for both. Demo re-verified same run (10,000
  in → 1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.409s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines and
  audit.jsonl 10,000 entries, 1,589 governed + 8,411 quarantined,
  identical modulo timestamps; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a single-digit /
  year-first-month-name 2-row CSV: 2 in, 1 governed,
  1 quarantined — the "2026-3-15" row governed as 2026-03-15 and
  the "2026-Mar-15 25 AM" row quarantined as unparseable_date).
  README test count corrected 366 → 372; the module docstring
  documents the single-digit year-first underscore dates, the
  single-digit bare ISO dates, and the year-first hyphenated
  month-name dates. Probes saved at
  ~/workspace/eb1a-open-source/probe-next-families-2026-12-04-2105.py,
  probe-next-families-2-2026-12-04-2105.py, and
  probe-single-digit-2026-12-04-2105.py.
  Next gap: none verified this run — month-name, RFC 2822, epoch,
  24-hour slash/dot, fractional-second, numeric-offset,
  space-separated, ordinal, and week-only forms were all probed
  and govern; single-digit forms now govern in every year-first
  family (slash, dot, ISO, underscore) and in the month-name
  family.
  PUSH LANDED (Dec 4 9:05 PM run): `github push-files` (first
  attempt, no restart); main now at
  4485d5d5a5426dcc7158171972072e00641c06d3 (verified via
  authenticated list_commits: message and author match; all four
  remote blob SHAs match local `git hash-object` output). Sync
  record advanced to the new commit (prior entries had stopped at
  c99aaf98, Dec 1 — the Dec 2–4 pushes were never recorded).

- Dec 5, 2026 build block (3:05 AM run): single-digit week
  number in bare ISO week-only dates, both year lengths
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a short week ("2026-W1", "2026W1",
  "26-W1", "26W1", a one-digit week number, the way some
  exports drop the leading zero) now governs as the Monday of
  that week instead of quarantining as unparseable_date, in
  both spellings, with a lowercase "w" designator ("2026-w1",
  "26-w1"), a trailing period ("2026-W1.", "26-W1."), and
  weekday-prefixed ("Sunday, 2026-W1", "Sunday, 26-W1")
  included; the week is read as an integer, so no padding is
  needed, and fromisocalendar still rejects a week outside
  1-53 ("2026-W0", "2026-W54", "26-W0", "26-W54") and a week
  that does not exist in that year ("2025-W54") so the gates
  quarantine them normally, as does a bogus weekday label
  ("Funday, 2026-W1", "Funday, 26-W1"). The code itself had
  flagged the gap: the two-digit-year branch comment read 'a
  short week ("26-W1"), which the guard does not match'. 1 new
  test (suite now 373, all passing); the two existing bad tests
  that asserted "2026W1" and "26-W1" quarantine were updated
  (rows now "2026W0" and "26-W0"), and both bad tests gained a
  "2026-W1-1" / "26-W1-1" row pinning the remaining gap.
  Probes: ~/workspace/eb1a-open-source/probe-week-and-more-2026-12-05-0305.py
  (iso-week 7/7 after the fix; the two "of-forms" mismatches are
  a separate gap, below), probe-single-digit-2-2026-12-05-0305.py
  (the two "5.03" mismatches are the documented US-first order,
  not a bug). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.393s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  audit.jsonl 10,000 entries; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a 2-row CSV:
  "2026-W1" governed to 2025-12-29, "2026-W54" quarantined).
  Next gap: single-digit week with a weekday digit
  ("2026-W1-1", "26-W1-1") and week-only single-digit-week
  datetimes ("2026-W1 10:30:00", "26-W1 10:30:00") still
  quarantine — the guard's weekday and datetime alternatives
  still require a two-digit week; also "of" month-name forms
  ("15th of March, 2026", "March 15th of 2026") still
  quarantine (probed this run, 0/2 govern).
  PUSH LANDED (Dec 5 9:05 AM run, retry of the 3:05 AM
  block): `github push-files` (first attempt, no restart);
  main now at 33f392c413f9c03b85933a0945e74ad036a59af9
  (verified via authenticated list_commits: head matched the
  sync record 4485d5d5 before the push; all four remote blob
  SHAs match local `git hash-object` output). Sync record
  advanced to the new commit.

- Dec 5, 2026 build block (9:05 AM run): single-digit week
  with a weekday digit and week-only single-digit-week
  datetimes, both year lengths (read_claims_csv in
  hipaa_pipeline_framework/io.py) — the gap the 3:05 AM run
  left pinned in two bad tests. A short week with a weekday
  digit ("2026-W1-1", "26-W1-1", lowercase "w" and trailing
  period and weekday-prefixed forms included) now governs as
  that weekday instead of quarantining as unparseable_date,
  and a short week carrying a time ("2026-W1 10:30:00",
  "2026W1 10:30:00", the colon-less basic forms
  "2026-W1T103000" / "2026W1T103000", no-seconds,
  fractional-second, timezone-suffixed, AM/PM, hour-only,
  lowercase-"w", weekday-prefixed, and trailing-period forms
  included) governs as its Monday, as do short-week weekday
  datetimes ("2026-W1-1 10:30:00", "2026-W1-1T103000",
  "2026-W1-7 10:30:00 AM", hour-only "2026-W1-1 10 AM",
  weekday-prefixed included), in both year lengths. The fix
  is guard widening plus designator-based parsing: 54 guard
  arms widened in each year-length family (26 hyphenated
  weekday-datetime arms, 26/25 week-only datetime arms, the
  bare hyphenated weekday arm, and the weekday-prefixed bare
  arm), the in-branch week_time / week_datetime /
  week_only_datetime regexes widened the same way, and the
  week/weekday extraction switched from fixed-position
  slicing to a "W" designator search — a short week puts a
  "-" or a "T" where the second week digit used to sit, so
  position slicing read "1-" or "1T" and int() raised, and
  the two-digit-year date-only fallback's length check read
  a seven-character "26-W1-1" weekday as 1 whatever the
  digit said. strptime's %G-W%V-%u already parsed a
  one-digit %V, so no format changes were needed. The compact
  short-week weekday form ("2026W11") is NOT admitted: it is
  ambiguous with the week-only reading (week 11), which
  already governs, so it stays read as the week alone. 6 new
  tests (suite now 379, all passing); the two bad tests that
  pinned the gap now assert "2026-W1-8" / "26-W1-8"
  quarantine instead. Probe before the fix: valid short-week
  weekday forms governed 0 of 5 in each year length,
  week-only short-week datetimes 0 of 12, short-week weekday
  datetimes 0 of 5 (bad-form controls already quarantined);
  after the fix the 62-form probe passes 62 of 62. Demo
  re-verified same run (10,000 in -> 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.393s; governed,
  quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines and audit.jsonl
  10,000 entries, identical modulo timestamps; zero raw
  member IDs, zero patient names in all outputs; CLI
  smoke-tested on a 2-row CSV: "2026-W1-1" governed as
  2025-12-29 and "2026-W54-1" quarantined as
  unparseable_date). README test count corrected 373 -> 379;
  the module docstring documents the short-week weekday
  dates, the short-week datetimes, and the compact ambiguity.
  Probes and edit scripts saved at
  ~/workspace/eb1a-open-source/probe-short-week-weekday-2026-12-05-0905.py,
  edit-short-week-weekday-2026-12-05-0905.py, and
  edit-short-week-weekday-tests-2026-12-05-0905.py.
  Next gap: "of" month-name forms ("15th of March, 2026",
  "March 15th of 2026") still quarantine (probed Dec 5
  3:05 AM run, 0/2 govern).

- Dec 5, 2026 build block (3:05 PM run): 'of' month-name forms
  with a comma after the month and month-first 'of' forms, both
  year lengths (read_claims_csv in
  hipaa_pipeline_framework/io.py) — the gap the Dec 5 9:05 AM run
  left pinned. A day-first 'of' date with a comma after the month
  ("15th of March, 2026", "15 of March, 2026", abbreviated
  "15th of Mar, 2026", leading-"the", two-digit-year "15th of
  March, 26", lowercase "15th of march, 2026", full "15th of
  September, 2026", "Sept" spelling, single-digit day, and
  weekday-prefixed forms included) now governs instead of
  quarantining as unparseable_date, and a month-first 'of' date
  ("March 15th of 2026", "Mar 15 of 2026", two-digit-year
  "March 15 of 26", lowercase, single-digit day, and
  weekday-prefixed forms included) governs as a no-comma
  month-first date, as do their datetimes ("15th of March,
  2026 10:30:00", fractional-second timezone-suffixed, AM/PM,
  T-separated, colon-less "15th of March, 2026T103000" and
  "March 15th of 2026 1030", weekday-prefixed, and trailing-period
  forms included). The fix is candidate-rewrite only: the day-first
  of-strip regex now consumes the full month name plus an optional
  trailing comma (the old strip matched only the three-letter
  prefix and left the comma behind, so "15 March, 2026" matched
  no format — there is no "%d %B, %Y"), and a new rewrite drops
  the "of" before a numeric year in month-first form. Only a real
  month name after "of" is rewritten, and only a numeric year
  after "of" in month-first form, so "15th of Foo, 2026" and
  "March 15th of Foo" are left untouched and the gates quarantine
  them normally, as are impossible dates ("30th of February,
  2026", "March 32nd of 2026"), bad times, bogus weekday labels,
  and unknown zones. 2 new tests (suite now 381, all passing);
  one test-file fix during the run: dates containing a comma must
  be CSV-quoted in the test rows, or the comma splits the row and
  the date is truncated. Probe before the fix: day-first-of-comma
  0 of 11, month-first-of 0 of 7, of-datetimes 0 of 10 (bad forms
  already quarantined 8 of 8); after the fix the 36-form probe
  passes 36 of 36. Demo re-verified same run (10,000 in -> 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.845s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines and
  audit.jsonl 10,000 entries; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a 3-row CSV:
  "15th of March, 2026" and "March 15th of 2026" governed to
  2026-03-15, "30th of February, 2026" quarantined). README test
  count corrected 379 -> 381; the module and function docstrings
  document the comma and month-first 'of' forms. Probe and edit
  scripts saved at
  ~/workspace/eb1a-open-source/probe-of-forms-comma-2026-12-05-1505.py,
  edit-of-forms-comma-2026-12-05-1505.py,
  edit-of-forms-comma-tests-2026-12-05-1505.py, and
  fix-of-forms-comma-tests-quoting-2026-12-05-1505.py.
  Next gap: none pinned — the 'of' family is now closed; the
  next run probes a fresh date family.
  PUSH LANDED (Dec 5 3:05 PM run): `github push-files` (second
  attempt — the first was interrupted by a service restart and
  did not apply; remote head was still 79d48855 when checked via
  the public API before the retry); main now at
  cc1092cb76ce83954900d73ca7f4258d9d24e0e3 (verified via the
  public API tree: all four remote blob SHAs match local
  `git hash-object` output). Sync record advanced to the new
  commit.

- Dec 5, 2026 build block (9:05 PM run): slash-separated month-name
  dates, both year lengths (read_claims_csv in
  hipaa_pipeline_framework/io.py) — the gap the Dec 5 3:05 PM run
  left unpinned ("next run probes a fresh date family"). A slash
  month-name date ("15/Mar/2026", "Mar/15/2026", year-first
  "2026/Mar/15", abbreviated or full month name, two-digit-year
  "15/Mar/26" / "Mar/15/26", lowercase, "Sept" spelling,
  single-digit day, ordinal "15th/Mar/2026", and "Mar." period
  forms included) now governs instead of quarantining as
  unparseable_date, as do its datetimes ("15/Mar/2026 10:30:00",
  fractional-second timezone-suffixed, AM/PM, hour-only AM/PM,
  T-separated, space-T, colon-less "15/Mar/2026T103000" and
  "15/Mar/2026 103000", weekday-prefixed, and trailing-period
  forms included). The fix is two parts: new strptime formats for
  the slash orders (mirroring the hyphenated month-name groups,
  bare and datetime, both year lengths), and a dispatch fix — the
  slash branch claimed every date containing "/" and its numeric
  regexes failed month-name forms, so the elif chain never reached
  the month-name branch; the branch now excludes dates carrying a
  month name, using the same trigram test as the month-name
  dispatch, so the exclusion is exact (no numeric slash form can
  contain a month trigram). Two new colon-less-guard arms cover
  space-separated colon-less times after two-digit-year slash
  month-name dates, mirroring the existing day-first and
  month-first arms. Bad forms still quarantine: impossible dates
  ("30/Feb/2026"), bogus months ("15/Foo/2026"), bad times,
  bogus weekday labels, unknown zones, a seven-digit colon-less
  time, a five-digit T-separated time, a four-digit time with a
  fraction, and a five-digit space-separated time after a
  two-digit-year date. 2 new tests (suite now 383, all passing).
  Probe before the fix: slash bare 0 of 16, slash datetimes 0 of
  10 (bad forms already quarantined 9 of 9); after the fix the
  26-form probe passes 26 of 26 and the 40-form verification
  probe passes 40 of 40. Two probe lessons from this run: a
  five-digit space-separated colon-less time quarantines via
  strptime itself (%H%M%S needs exactly six digits), in the
  hyphen family too, so the year-first slash form matches it;
  and a six-digit time with a fraction governs in both families.
  Demo re-verified same run (10,000 in -> 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.397s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 entries;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a 3-row CSV: "15/Mar/2026" and "Mar/15/2026"
  governed to 2026-03-15, "30/Feb/2026" quarantined). README test
  count corrected 381 -> 383; the module and function docstrings
  document the slash month-name forms and the dispatch rule.
  Probe and edit scripts saved at
  ~/workspace/eb1a-open-source/probe-fresh-families-2026-12-05-2105.py,
  probe-slash-verify-2026-12-05-2105.py,
  edit-slash-month-name-2026-12-05-2105.py,
  edit-slash-dispatch-2026-12-05-2105.py, and
  edit-slash-month-name-tests-2026-12-05-2105.py.
  Next gap: dot-separated month-name dates (day-first and
  year-first still quarantine; month-first "Mar.15.2026" already
  governs via the missing-space rewrite) and underscore-separated
  month-name dates (0 of 10) — the next run probes one of those.
  PUSH LANDED (Dec 5 9:05 PM run): `github push-files` (third
  attempt — the first two were interrupted by service restarts
  and did not apply; remote head was still cc1092cb when checked
  via the public API before the retry); main now at
  e48f9bd86d46d32c8309f2730b90cf9479e22ee5 (verified via the
  public API tree: all four remote blob SHAs match local
  `git hash-object` output). Sync record advanced to the new
  commit.

- Dec 6, 2026 build block (3:05 AM run): dot-separated month-name
  dates, both year lengths (read_claims_csv in
  hipaa_pipeline_framework/io.py) — the gap the Dec 5 9:05 PM run
  left open ("next run probes one of those"). A dot month-name date
  ("15.Mar.2026", "Mar.15.2026", year-first "2026.Mar.15",
  abbreviated or full month name, two-digit-year "15.Mar.26" /
  "Mar.15.26", lowercase, "Sept" spelling, single-digit day, and
  trailing-period forms included) now governs instead of
  quarantining as unparseable_date, as do its datetimes
  ("15.Mar.2026 10:30:00", fractional-second timezone-suffixed,
  AM/PM, hour-only AM/PM, T-separated, space-T, colon-less
  "15.Mar.2026T103000" and "15.Mar.2026 103000", weekday-prefixed,
  and trailing-period forms included). The fix is two parts: two
  new dot-join rewrites in the month-name branch (day-first
  "15.Mar 2026" -> "15-Mar-2026" and year-first "2026.Mar 15" ->
  "2026-Mar-15", mirroring the existing hyphen and month-first
  joins, same lookahead keeping the year/day to two or four digits
  followed by the end, a space, or a T), and a dispatch fix — the
  dot branch's year-first guard arm claimed every value starting
  with four digits and a dot, including "2026.Mar.15", and its
  numeric formats then failed it, so the elif chain never reached
  the month-name branch; the arm now excludes dates carrying a
  month name, using the same trigram test as the month-name
  dispatch, so the exclusion is exact (no numeric dot form can
  contain a month trigram) — the same class of dispatch bug the
  Dec 5 run fixed in the slash branch. A two-digit-year year-first
  form ("26.Mar.15") joins to "26-Mar-15" and reads day-first
  (2015-03-26), the same reading the hyphenated and slash families
  already give it. Bad forms still quarantine: impossible dates
  ("30.Feb.2026"), bogus months ("15.Foo.2026"), bad times, bogus
  weekday labels, unknown zones, a seven-digit colon-less time, a
  five-digit T-separated time, a five-digit space-separated time
  after a two-digit-year date, an over-long year ("15.Mar.202610"),
  a period followed by a time ("15.Mar.2026.10:30:00"), and a
  double period ("15.Mar..2026"). 2 new tests (suite now 385, all
  passing).
  Probe before the fix: dot bare 5 of 20 (only the month-first
  forms governed), dot datetimes 3 of 14 (bad forms already
  quarantined 13 of 13); after the first edit the day-first forms
  governed but all 6 year-first forms still quarantined, which is
  what exposed the dot-branch dispatch claim; after the dispatch
  fix the 47-form probe passes 47 of 47, and a final verification
  probe re-passes 47 of 47. Two probe lessons from this run: a
  five-digit space-separated colon-less time quarantines via
  strptime itself in the dot family too, and a four-digit
  space-separated colon-less time ("15.Mar.2026 1030") governs,
  matching the hyphen family exactly. Demo re-verified same run
  (10,000 in -> 1,589 governed, 8,411 quarantined, reasons
  unchanged: 3,557 / 3,198 / 1,646 / 10; runtime 0.415s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 entries,
  differing only in per-run timestamps, as expected; zero raw
  member IDs, zero patient names in all outputs; CLI smoke-tested
  on a 3-row CSV: "15.Mar.2026" and "2026.Mar.15" governed to
  2026-03-15, "30.Feb.2026" quarantined). README test count
  corrected 383 -> 385; the module and function docstrings
  document the dot month-name forms and the dispatch rule.
  Probe and edit scripts saved at
  ~/workspace/eb1a-open-source/probe-dot-month-name-2026-12-06-0305.py,
  edit-dot-month-name-2026-12-06-0305.py,
  edit-dot-dispatch-2026-12-06-0305.py, and
  edit-dot-month-name-tests-2026-12-06-0305.py.
  Next gap: underscore-separated month-name dates (0 of 10) — the
  next run probes those; the underscore branch's year-first guard
  arm likely claims "2026_Mar_15" the same way the dot arm claimed
  "2026.Mar.15", so check its dispatch first.
  PUSH LANDED (Dec 6 3:05 AM run): `github push-files` (fourth
  attempt — the first three were interrupted by service restarts
  and did not apply; remote head was still e48f9bd when checked
  via an authenticated read before the retry, and the public API
  was rate-limited at that check); main now at
  1cacdc3fb2175720e603042baca7e5441463445e (verified via the
  authenticated get_commit read: message matches, 4 files
  modified, +303/-5; and via raw.githubusercontent.com, which
  serves the new PLAN.md entry, the 385-test README count, the
  year_first_dot_joined code, and the dot_month_name tests).
  Sync record advanced to the new commit.

- Dec 6, 2026 build block (9:05 AM run): underscore-separated
  month-name dates, both year lengths (read_claims_csv in
  hipaa_pipeline_framework/io.py) — the gap the Dec 6 3:05 AM run
  left open ("next gap: underscore-separated month-name dates (0 of
  10)"). An underscore month-name date ("15_Mar_2026",
  "Mar_15_2026", year-first "2026_Mar_15", abbreviated or full month
  name, two-digit-year "15_Mar_26" / "Mar_15_26", lowercase, "Sept"
  spelling, single-digit day) now governs instead of quarantining
  as unparseable_date, as do its datetimes ("15_Mar_2026 10:30:00",
  fractional-second timezone-suffixed, AM/PM, hour-only AM/PM,
  T-separated, space-T, colon-less "15_Mar_2026T103000" and
  "15_Mar_2026 103000", weekday-prefixed forms included). The fix
  is three new underscore-join rewrites in the month-name branch
  (day-first "15_Mar_2026" -> "15-Mar-2026", month-first
  "Mar_15_2026" -> "Mar-15-2026", year-first "2026_Mar_15" ->
  "2026-Mar-15", mirroring the existing dot joins, same lookahead
  keeping the year/day to two or four digits followed by the end, a
  space, or a T), plus a one-line boundary fix in the "Sept"
  rewrite: its \b never fires after an underscore ("_" is a word
  character), so "15_Sept_2026" and "2026_Sept_15" stayed "Sept"
  forms; the leading \b is now a negative letter lookbehind, which
  keeps "Septimus" and "XSept" untouched while catching a "Sept"
  after a digit, an underscore, a space, or at the start. No
  dispatch fix was needed — unlike the dot branch, the underscore
  branch's arms are fullmatch with numeric components only and the
  dot branch requires dots, so neither claims a month-name form and
  the values already reached the month-name branch (the 3:05 run's
  "likely claims" guess about the underscore year-first guard arm
  was wrong; the probe showed the forms simply had no rewrite). A
  two-digit-year year-first form ("26_Mar_15") joins to "26-Mar-15"
  and reads day-first (2015-03-26), the same reading the
  hyphenated, slash, and dot families already give it. Bad forms
  still quarantine: impossible dates ("30_Feb_2026"), bogus months
  ("15_Foo_2026"), bad times, bogus weekday labels, unknown zones,
  a seven-digit colon-less time, a five-digit T-separated time, a
  five-digit space-separated time after a two-digit-year date, an
  over-long year ("15_Mar_202610"), an underscore followed by a
  time ("15_Mar_2026_10:30:00"), a double underscore
  ("15_Mar__2026"), and a trailing underscore ("15_Mar_2026_",
  "2026_Mar_15_" — the numeric underscore family has no
  trailing-underscore strip, so this fix does not invent one). 2 new
  tests (suite now 387, all passing).
  Probe before the fix: underscore bare 0 of 20, datetimes 0 of 14
  (bad forms already quarantined 13 of 13); after the join edit the
  probe passed 45 of 47, with only the two "Sept" forms still
  failing, which is what exposed the \b boundary bug; after the
  "Sept" boundary fix the 47-form probe passes 47 of 47, and a
  final verification probe re-passes 47 of 47. Probe lessons from
  this run: colon-less space forms behave identically to the dot
  family ("15_Mar_2026 103000", "15_Mar_26 103000", "2026_Mar_15
  103000", "15_Mar_2026 1030" all govern; "15_Mar_26 10300" and
  "15_Mar_2026T10300" quarantine via the guard). Demo re-verified
  same run (10,000 in -> 1,589 governed, 8,411 quarantined, reasons
  unchanged: 3,557 / 3,198 / 1,646 / 10; runtime 0.583s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 entries,
  differing only in per-run timestamps, as expected; zero raw
  member IDs, zero patient names in all outputs; CLI smoke-tested
  on a 3-row CSV: "15_Mar_2026" and "2026_Mar_15" governed to
  2026-03-15, "30_Feb_2026" quarantined). README test count
  corrected 385 -> 387; the module and function docstrings document
  the underscore month-name forms and the "Sept" lookbehind rule.
  Probe and edit scripts saved at
  ~/workspace/eb1a-open-source/probe-underscore-month-name-2026-12-06-0905.py,
  edit-underscore-month-name-2026-12-06-0905.py,
  edit-underscore-sept-2026-12-06-0905.py, and
  edit-underscore-month-name-tests-2026-12-06-0905.py.
  Next gap: mixed-separator month-name dates (0 of 7 probed this
  run) — "15_Mar-2026", "15-Mar_2026", "Mar_15-2026",
  "15/Mar_2026", "2026_Mar-15", "15 Mar_2026", "Mar 15_2026" all
  still quarantine; only the already-covered "15 Mar 2026" governs.
  The next run probes that family.
  PUSH LANDED (Dec 6 9:05 AM run): `github push-files` (second
  attempt — the first was interrupted by a service restart and did
  not apply, verified via raw.githubusercontent.com still serving
  the old 385-test README and no underscore joins before the retry;
  the public API was rate-limited at that check); main now at
  7f84319be486f166ecb9b0e8cf9724bdf64ba094 (verified via the
  authenticated get_commit read: message matches, 4 files
  modified, +339/-9; and via raw.githubusercontent.com, which
  serves the new PLAN.md entry, the 387-test README count, the
  underscore_joined code, and the underscore_month_name tests).
  Sync record advanced to the new commit.

- Dec 6, 2026 build block (3:05 PM run): mixed-separator
  month-name dates, both year lengths (read_claims_csv in
  hipaa_pipeline_framework/io.py) — the gap the Dec 6 9:05 AM run
  left open ("next gap: mixed-separator month-name dates (0 of 7
  probed this run)"). A mixed-separator month-name date
  ("15_Mar-2026", "15-Mar_2026", "15/Mar_2026", "15 Mar_2026",
  "Mar_15-2026", "Mar-15_2026", "Mar 15_2026", year-first
  "2026_Mar-15", "2026-Mar_15", "2026/Mar_15", abbreviated or full
  month name, two-digit-year "15_Mar-26" / "Mar_15-26", lowercase,
  "Sept" spelling, single-digit day) now governs instead of
  quarantining as unparseable_date, as do its datetimes
  ("15_Mar-2026 10:30:00", fractional-second timezone-suffixed,
  AM/PM, hour-only AM/PM, T-separated, space-T, colon-less
  "15_Mar-2026T103000" and "15_Mar-2026 103000", weekday-prefixed
  forms included). The fix is three new mixed-join rewrites in the
  month-name branch (day-first "15_Mar-2026" -> "15-Mar-2026",
  month-first "Mar_15-2026" -> "Mar-15-2026", year-first
  "2026_Mar-15" -> "2026-Mar-15", mirroring the existing dot and
  underscore joins, same lookahead keeping the year/day to two or
  four digits followed by the end, a space, or a T). Each separator
  position accepts any of hyphen, slash, underscore, or space; a
  dot is deliberately NOT in the class — the period-drop rewrites
  turn a doubled period ("15.Mar..2026") into a single-dot
  candidate ("15.Mar.2026") that no format reads on its own, and a
  dot in this class let that deliberately-invalid form govern
  through the dropped-period twin (first full-suite run with a dot
  in the class: 389 tests, 3 failures — one row each in the bad
  dot month-name, bad period-after-month, and bad
  period-before-year tests: "15.Mar..2026", "Mar..15-2026", and
  "15-Mar..2026"); with the dot removed the suite is green and
  those forms still quarantine. A two-digit-year year-first form
  ("26_Mar-15") joins to "26-Mar-15" and reads day-first
  (2015-03-26), the same reading the hyphenated, slash, dot, and
  underscore families already give it. Bad forms still quarantine:
  impossible dates ("30_Feb-2026"), bogus months ("15_Foo-2026"),
  bad times, bogus weekday labels, unknown zones, a seven-digit
  colon-less time, a five-digit T-separated time, a five-digit
  space-separated time after a two-digit-year date, an over-long
  year ("15_Mar-202610"), a separator followed by a time
  ("15_Mar-2026_10:30:00"), a double separator ("15_Mar--2026"),
  and a trailing separator ("15_Mar-2026_"). 2 new tests (suite
  now 389, all passing).
  Probe before the fix: mixed bare 0 of 21, datetimes 0 of 14
  (bad forms already quarantined 14 of 14); after the fix the
  49-form probe passes 49 of 49, and a final verification probe
  re-passes 49 of 49 after the dot was removed from the class.
  Probe lessons from this run: colon-less space forms behave
  identically to the dot family ("15_Mar-2026 103000",
  "15_Mar-26 103000", "2026_Mar-15 103000", "15_Mar-2026 1030"
  all govern; "15_Mar-26 10300" and "15_Mar-2026T10300"
  quarantine via the guard). Demo re-verified same run (10,000 in
  -> 1,589 governed, 8,411 quarantined, reasons unchanged: 3,557 /
  3,198 / 1,646 / 10; runtime 0.389s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs; audit.csv
  10,001 lines and audit.jsonl 10,000 entries, identical across
  two consecutive runs except per-run timestamps, as expected;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a 3-row CSV: "15_Mar-2026" and "2026_Mar-15"
  governed to 2026-03-15, "30_Feb-2026" quarantined). README test
  count corrected 387 -> 389; the module docstring documents the
  mixed-separator month-name forms and the dot exclusion.
  Probe script saved at
  ~/workspace/eb1a-open-source/probe-mixed-month-name-2026-12-06-1505.py.
  Next gap: dot-mixed month-name dates ("15.Mar-2026",
  "Mar.15_2026", "2026.Mar-15") still quarantine — a dot in the
  mixed class breaks the double-dot bad tests, so the next run
  needs a join that runs before the period-drop rewrites. The
  next run probes that family.
  PUSH LANDED (Dec 6 3:05 PM run): `github push-files` (first
  attempt, no restart interruption); main now at
  73dba9082ed16f6d86526ee86c2c9e220cd10712 (verified via the
  authenticated get_commit read: message matches, 4 files
  modified, +356/-4; and via raw.githubusercontent.com, which
  serves the new PLAN.md entry, the 389-test README count, and
  the mixed_joined code). Sync record advanced to the new commit.
- Dec 6, 2026 build block (9:05 PM run): dot-mixed month-name
  dates (read_claims_csv in hipaa_pipeline_framework/io.py) — the
  gap the Dec 6 3:05 PM run left open ("next gap: dot-mixed
  month-name dates ('15.Mar-2026', 'Mar.15_2026', '2026.Mar-15')
  still quarantine — a dot in the mixed class breaks the double-dot
  bad tests, so the next run needs a join that runs before the
  period-drop rewrites"). A dot-mixed month-name date ("15.Mar-2026",
  "15.Mar_2026", "15.Mar/2026", "15.Mar 2026", "15.March-2026",
  "Mar.15_2026", "Mar.15/2026", "Mar.15 2026", year-first
  "2026.Mar-15", "2026.Mar_15", "2026.Mar/15", "2026_Mar.15",
  abbreviated or full month name, two-digit-year "15.Mar-26" /
  "Mar.15-26", lowercase, "Sept" spelling, single-digit day) now
  governs instead of quarantining as unparseable_date, as do its
  datetimes ("15.Mar-2026 10:30:00", fractional-second
  timezone-suffixed, AM/PM, hour-only AM/PM, T-separated, space-T,
  colon-less "15.Mar-2026T103000" and "15.Mar-2026 103000" forms
  included via the same paths as the dot family, weekday-prefixed
  forms included). The fix is three new dot-mixed joins in the
  month-name branch (day-first "15.Mar-2026" -> "15-Mar-2026",
  month-first "Mar.15_2026" -> "Mar-15-2026", year-first
  "2026.Mar-15" -> "2026-Mar-15"), each separator position
  accepting any of hyphen, slash, underscore, space, or dot, with
  the lookahead also allowing a single trailing period
  ("15.Mar-2026."), whose joined twin the trailing-period rewrite
  then strips. The joins run right after the "Sept" rewrite and
  BEFORE the period-drop rewrites — that placement is the whole
  fix: the period-drop rewrites turn a doubled period
  ("15.Mar..2026") into a single-dot candidate ("15.Mar.2026")
  that a dot-inclusive join placed after them would let govern, but
  here the raw form still carries its doubled period and the regex
  needs exactly one separator character in each position, so
  "15.Mar..2026", "Mar..15-2026", "2026.Mar..15", "Mar-15..2026",
  and "15-Mar..2026" never match and still quarantine, as do a
  double trailing period ("15.Mar-2026.."), a period followed by a
  time ("15.Mar-2026.10:30:00"), and a malformed colon-less time
  ("15.Mar.2026T10300", dropped by the guard through its joined
  twin). A two-digit-year year-first form ("26.Mar-15") joins to
  "26-Mar-15" and reads day-first (2015-03-26), the same reading
  the hyphenated, slash, dot, and underscore families already give
  it. Bad forms still quarantine: impossible dates
  ("30.Feb-2026"), bogus months ("15.Foo-2026"), bad times, bogus
  weekday labels, unknown zones, an over-long year
  ("15.Mar-202610"), a separator followed by a time
  ("15.Mar-2026_10:30:00"), a double separator ("15.Mar--2026"),
  and a trailing separator ("15.Mar-2026_"). 2 new tests (suite
  now 391, all passing).
  Probe before the fix: dot-mixed bare 6 of 21, datetimes 3 of 14
  (bad forms already quarantined 24 of 24); after the fix the
  62-form probe passes 62 of 62. Probe lessons from this run: the
  month-first dot-mixed forms ("Mar.15_2026", "Mar.15/2026",
  "Mar.15 2026") already governed before the fix, through the
  space-insertion + period-drop + mixed-join path, and so did
  "15.Mar 2026" (strptime reads it directly) — only the dot-first
  day-first and year-first forms were the real gap. Demo
  re-verified same run (10,000 in -> 1,589 governed, 8,411
  quarantined, reasons unchanged: 3,557 / 3,198 / 1,646 / 10;
  runtime 0.564s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines; zero
  raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a dot-mixed 2-row CSV: "15.Mar-2026" governed to
  2026-03-15, "30.Feb-2026" quarantined). README test count
  corrected 389 -> 391; the module docstring documents the
  dot-mixed month-name forms and the before-period-drop placement.
  Probe script saved at
  ~/workspace/eb1a-open-source/probe-dot-mixed-month-name-2026-12-06-2105.py.
  Next gap: day-first month-name dates with a comma after the
  month ("15.Mar, 2026", "15.March, 2026", "15_Mar, 2026",
  "15-Mar, 2026", "15/Mar, 2026", two-digit-year and datetime
  forms included) still quarantine — 0 of 11 probed this run,
  while the month-first twin ("Mar.15, 2026") already governs.
  The next run probes that family.
  PUSH FAILED (Dec 6 9:05 PM run): three `github push-files`
  attempts, each interrupted by a service restart before
  completing; remote HEAD verified still 73dba9082ed16f6d86526ee
  86c2c9e220cd10712 (Dec 6 3:05 PM commit) after every attempt,
  so nothing landed and the same 4 files are safe to retry —
  the next run retries the push with
  hipaa-push-paths-2026-12-06-2105-nul.txt (io.py, tests,
  README, PLAN.md).
  Dec 7 3:05 AM run — comma month-name fix LANDED locally
  (this run): day-first month-name dates with a comma after the
  month ("15.Mar, 2026", "15.March, 2026", "15_Mar, 2026",
  "15-Mar, 2026", "15/Mar, 2026", "15 Mar, 2026") now govern
  through a comma join placed right after the day-first
  dot-mixed join, before the period-drop rewrites — the comma
  plus any spaces after it are replaced with hyphens, so the
  remainder parses as a hyphenated month-name date. A doubled
  comma ("15.Mar,, 2026"), a comma in the wrong place
  ("15., Mar 2026"), a trailing comma after the year
  ("15.Mar, 2026,"), a leading comma (",15.Mar, 2026"), and a
  doubled period before the comma ("15.Mar., 2026") still
  quarantine, as do an over-long year ("15.Mar, 202610"), a
  separator followed by a time ("15.Mar, 2026_10:30:00"), a
  period followed by a time ("15.Mar, 2026.10:30:00"), and junk
  after the year ("15.Mar, 2026 XYZ"). 2 new tests (suite now
  393, all passing in 570.3s).
  Probe before the fix: comma bare 0 of 11, datetimes 0 of 8
  (bad forms already quarantined 16 of 16); after the fix the
  40-form probe passes 40 of 40. Probe lessons from this run:
  the month-first twin ("Mar.15, 2026") already governed, and
  the period-drop rewrites would have turned "15.Mar, 2026"
  into the unreadable "15Mar, 2026", so the join had to run
  before them — the same placement lesson as the dot-mixed
  fix. Demo re-verified same run (10,000 in -> 1,589 governed,
  8,411 quarantined, reasons unchanged: 3,557 / 3,198 / 1,646 /
  10; runtime 0.454s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines, audit files differ only by per-run timestamps; zero
  raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a comma 2-row CSV: "15.Mar, 2026" governed
  to 2026-03-15, "30.Feb, 2026" quarantined). README test count
  corrected 391 -> 393; the module docstring documents the
  comma month-name forms and the before-period-drop placement.
  Probe script saved at
  ~/workspace/eb1a-open-source/probe-comma-month-name-2026-12-07-0305.py.
  Next gap: month-first comma month-name dates ("Mar 15, 2026"
  already governs, but "Mar.15, 2026" governs only through the
  dot-mixed join — verify the plain "Mar 15, 2026" family is
  complete) and year-first comma forms ("2026.Mar, 15",
  "2026, Mar 15") are unprobed — the next run probes them.
  PUSHED Dec 7 3:05 AM run (this run): first `github
  push-files` attempt died on a service restart with remote HEAD
  still 73dba908 (nothing landed); the retry landed as commit
  7629a4d79fcf04e65db6457b11cae4b0f515ee1f ("Dot-mixed and comma
  month-name dates govern (suite 393)") — this commit carries
  BOTH the Dec 6 dot-mixed fix (never landed Dec 6) and today's
  comma fix. Verified by remote blob SHA vs local git
  hash-object: io.py, tests, README, PLAN.md all match.
  Dec 7 9:05 AM run — year-first comma month-name fix LANDED
  locally (this run): year-first comma month-name dates
  ("2026.Mar, 15", "2026.March, 15", "2026-Mar, 15",
  "2026/Mar, 15", "2026_Mar, 15") and the comma-after-year
  shape ("2026, Mar 15", "2026, March 15", "2026,Mar 15")
  now govern through two comma joins placed right after the
  year-first dot-mixed join, before the period-drop rewrites —
  the comma plus any spaces after it are replaced with
  hyphens, so the remainder parses as a hyphenated month-name
  date. A doubled comma ("2026.Mar,, 15"), a comma after both
  the year and the month ("2026, Mar, 15"), a trailing comma
  after the day ("2026.Mar, 15,"), a leading comma
  (",2026.Mar, 15"), and a doubled period before the comma
  ("2026.Mar., 15") still quarantine, as do an over-long day
  ("2026.Mar, 1510"), a separator followed by a time
  ("2026.Mar, 15_10:30:00"), and a period followed by a time
  ("2026.Mar, 15.10:30:00"). Only a four-digit year joins
  here — a two-digit-year form ("26.Mar, 15") keeps the
  day-first reading (2015-03-26) the dot-mixed join already
  gives it. Month-first comma dates with no space after the
  comma ("Mar 15,2026", "Mar 15,26") now govern through a
  no-space join in the same spot. 2 new tests (suite now 395,
  all passing in 601.9s — the first suite run this morning was
  interrupted by a runtime restart with its piped output lost,
  so the suite was re-run writing to a log file).
  Probe before the fix: year-first comma bare 2 of 15
  (the two passes were "26.Mar, 15" via the existing
  day-first reading and "2026, Mar, 15" correctly
  quarantining), datetimes 1 of 8 (same day-first pass),
  month-first comma family 14 of 16 ("Mar 15,26" and
  "Mar 15,2026" failing), bad forms already quarantined
  20 of 20; after the fix the 59-form probe passes 59 of 59.
  Probe lessons from this run: the month-first family was
  nearly complete — only the no-space-after-comma forms
  failed — and the year-first comma family was entirely
  ungoverned despite the day-first twin governing since the
  3:05 AM run. Demo re-verified same run (10,000 in -> 1,589
  governed, 8,411 quarantined, reasons unchanged: 3,557 /
  3,198 / 1,646 / 10; runtime 0.407s; governed, quarantine,
  and summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, 1,589 governed + 8,411 quarantined
  entries, audit files differ only by per-run timestamps;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a year-first-comma 4-row CSV: "2026.Mar,
  15", "2026, Mar 15", and "Mar 15,2026" governed to
  2026-03-15, "2026.Feb, 30" quarantined). README test count
  corrected 393 -> 395; the module docstring documents the
  year-first comma forms and the no-space month-first form.
  Probe script saved at
  ~/workspace/eb1a-open-source/probe-year-first-comma-2026-12-07-0905.py.
  Next gap: dot-mixed month-first dates with a no-space comma
  ("Mar.15,2026", "Mar.15,26") and the two-digit-year
  comma-after-year form ("26, Mar 15") still quarantine — 0 of
  3 checked this run; the next run probes that family.
  PUSHED Dec 7 9:05 AM run (this run): `github push-files`
  landed as commit
  10a8b1e2a1a421427fb4fbfaab621d670a5ff4a9 ("Year-first comma
  month-name dates govern (suite 395)"). Verified by remote
  blob SHA vs local git hash-object: io.py, tests, README,
  PLAN.md all match.
  Dec 7 3:05 PM run — dot-mixed month-first no-space comma
  and two-digit-year comma-after-year fix LANDED locally
  (this run): dot-mixed month-first dates with a no-space
  comma ("Mar.15,2026", "Mar.15,26", "March.15,2026",
  "Mar.5,2026", "mar.15,2026", and the hyphen/slash/
  underscore twins "Mar-15,2026", "Mar/15,2026",
  "Mar_15,2026", plus the period-space form "Mar.
  15,2026") now govern through the month-first comma
  no-space join, whose month-day separator widened from a
  literal space to [-./_ ] with a second loop for the
  period-space form — the dot-mixed join could not reach
  them (it needs a separator where the comma sits) and the
  old join needed a space where the dot sits, and the
  period-space form needed its own loop because the
  abbreviated-period rewrite runs after the joins. The
  two-digit-year comma-after-year form ("26, Mar 15",
  "26,Mar 15", "26, March 15") now governs as 2026-03-15
  through a REORDER join to "Mar 15, 26" ("%b %d, %y") —
  the comma marks the leading number as the year, exactly
  as in the four-digit twin, and a plain separator join to
  "26-Mar-15" would have misparsed it day-first as
  2015-03-26 ("%d-%b-%y" precedes "%b-%d-%y"); without the
  comma, "26 Mar 15" still reads day-first (2015-03-26),
  verified. 2 new tests (suite now 397, all passing in
  646.8s).
  Probe before the fix: dot-mixed nospace bare 3 of 10
  (only the spaced "Mar.15, 2026", the double-spaced
  "Mar.15,  2026", and "Sept.15,2026" governed), datetimes
  0 of 6; two-digit-year
  comma-after-year bare 1 of 7 (only the "26-Mar-15"
  day-first control), datetimes 0 of 5; bad forms already
  quarantined 22 of 22; after the fix the 50-form probe
  passes 50 of 50. Probe lessons from this run: the comma
  is the disambiguator for a two-digit leading number —
  with it the form is year-first, without it day-first —
  so the fix had to reorder rather than join separators,
  and the period-space form needed its own loop because
  the period rewrite runs after the joins. Demo re-verified
  same run (10,000 in -> 1,589 governed, 8,411 quarantined,
  reasons unchanged: 3,557 / 3,198 / 1,646 / 10; runtime
  0.403s; governed, quarantine, and summary.json outputs
  byte-identical across re-runs; audit.csv 10,001 lines,
  zero raw member IDs, zero patient names in all outputs;
  CLI smoke-tested on a 4-row CSV: "Mar.15,2026", "26, Mar
  15", and "Mar.15,2026" governed to 2026-03-15, "26, Feb
  30" quarantined). README test count corrected 395 ->
  397; the module docstring documents the dot-mixed
  no-space forms, the period-space form, and the
  two-digit-year reorder. Probe script saved at
  ~/workspace/eb1a-open-source/probe-dot-mixed-nospace-comma-2026-12-07-1505.py.
  Next gap: unprobed — the "Sept" no-space comma twin
  ("Sept.15,2026" already governs; check "Sept 15,2026"
  spacing variants) and the two-digit-year comma-after-month
  datetime family ("26.Mar, 15 10:30:00" governs day-first
  today — verify the full datetime set) are the next
  families to probe.
  PUSHED Dec 7 3:05 PM run (this run): `github push-files`
  landed as commit
  19fdaff494d3e0d7eec87320013ea09b9e812c98 ("Dot-mixed
  no-space comma and two-digit-year comma-after-year dates
  govern (suite 397)"). Verified by remote blob SHA vs
  local git hash-object: io.py, tests, README, PLAN.md all
  match.
  Dec 7 9:05 PM run: probed the two families the 3:05 PM run
  left open — the "Sept" no-space comma twin ("Sept 15,2026"
  spacing variants) and the two-digit-year comma-after-month
  family ("26.Mar, 15" bare and datetimes). Probe before the
  fix: sept-nospace-comma bare 9 of 10 (only "Sept  15,2026"
  quarantined — the month-first comma nospace join needed a
  single-character separator where the double space sits),
  datetimes 6 of 6; two-digit-year comma-after-month bare
  0 of 8 and datetimes 0 of 6 against year-first
  expectations — but those expectations were wrong, and
  checking them is what this run settled: the family reads
  DAY-FIRST, as the module docstring already said. The comma
  sits after the month, not after the leading number, so it
  does not mark the leading number as the year the way
  "26, Mar 15" does, and the same "NN.Mon, NN" shape
  resolves day-first in "15.Mar, 26" (2026-03-15), so
  "26.Mar, 15" reading 2015-03-26 is consistent, not a bug
  — every separator (dot, hyphen, slash, underscore, space)
  reads the same day-first way, bare and datetime alike;
  under that reading "26.Mar, 32" (2032-03-26) and
  "26.Feb, 30" (2030-02-26) are valid dates, and the
  single-digit year "26.Mar, 5" still quarantines since %y
  needs two digits. Two real gaps the probe found and this
  run fixed: (1) more than one space between the month and
  the day in a no-space-comma date ("Sept  15,2026",
  "Mar  15,2026", and "Sept.  15,2026" through the "Sept"
  rewrite) — the join separator is now one of -./_ or one
  or more spaces, so a doubled period ("Mar..15,2026")
  still never matches and still quarantines; (2) a doubled
  period after "Sept" ("Sept..15,2026") governed, because
  the "Sept" rewrite ate one period and left "Sep.15,2026"
  while the plain twin "Mar..15,2026" quarantined — the
  rewrite lookahead now also excludes a following period,
  so the form is never rewritten and still quarantines.
  After the fix the 59-form probe passes 59 of 59. 2 new
  tests (suite now 399, all passing in 663.5s). Demo
  re-verified same run (10,000 in -> 1,589 governed, 8,411
  quarantined, reasons unchanged: 3,557 / 3,198 / 1,646 /
  10; runtime 0.430s; governed, quarantine, and summary.json
  outputs byte-identical across re-runs; audit.csv 10,001
  lines, zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a 4-row CSV: "Sept  15,2026"
  and "Mar  15,2026" governed to 2026-09-15 / 2026-03-15,
  "Sept..15,2026" quarantined, "26.Mar, 15" governed
  day-first to 2015-03-26). README test count corrected
  397 -> 399; the module docstring now records the
  day-first verification, the multi-space join, and the
  double-period guard. Probe script saved at
  ~/workspace/eb1a-open-source/probe-sept-nospace-comma-2026-12-07-2105.py.
  Note: the first edit of the two new tests landed with
  tripled backslashes before the quotes and doubled
  backslashes before the line-ending n (the suite caught
  it: "missing required columns: claim_amount"); fixed with
  a chr(92) replace script and the tests pass — always run
  new tests immediately after adding them. Next gap:
  unprobed — the same single-character separator in the
  other joins (day-first, month-first, and year-first
  dot-mixed joins and the year-first comma join use
  [-./_ ] too, so a double space there, e.g.
  "15.  Mar-2026" or "2026.  Mar, 15", likely still
  quarantines) and the single-digit-year forms
  ("15.Mar, 5", "26.Mar, 5") that %y still refuses.
  PUSHED Dec 7 9:05 PM run (this run): `github push-files`
  landed as commit
  f0516d93519baf174d6ec0bb962e7f7d143bf9c2 ("Sept
  multi-space no-space-comma dates govern; Sept
  double-period quarantines; comma-after-month day-first
  verified (suite 399)"). Verified by remote blob SHA vs
  local git hash-object: io.py, tests, README, PLAN.md all
  match.

  Dec 8 3:05 AM run: closed the double-space gap the Dec 7
  9:05 PM run left open. Probe before the fix: 26 of 48 forms
  governed — the month-first family already governed through
  the space-insertion path, but day-first ("15.  Mar-2026",
  "15  Mar, 2026"), year-first ("2026.  Mar-15", "2026  Mar.15",
  "2026.  Mar, 15", "2026, Mar  15"), and mixed ("15  Mar-2026",
  "Mar-15  2026", "2026-Mar  15") double-space forms all
  quarantined, because those joins still used a
  single-character separator class. Fix: the eight
  pre-period-drop join separators (day-first / month-first /
  year-first dot-mixed, day-first comma, year-first comma)
  widened from [-./_ ] to (?:[-./_]|\. +| +) — a dot followed
  by spaces, or one or more spaces — the six mixed-join
  separators (after the period-drop rewrites, dot still
  deliberately excluded) widened from [-/_ ] to (?:[-/_]| +),
  and the comma-after-year joins' month-day space widened to
  one or more spaces. A doubled period with spaces
  ("15..  Mar-2026", "15.  .Mar-2026", "Mar..  15-2026")
  still never matches and still quarantines, as do an
  impossible "30.  Feb-2026", a doubled comma
  ("2026,,  Mar 15"), and a bad time. After the fix the
  48-form probe passes 48 of 48. 2 new tests (suite now 401,
  all passing in 655.7s; new tests run immediately after
  adding, per the Dec 7 note). Demo re-verified same run
  (10,000 in -> 1,589 governed, 8,411 quarantined, reasons
  unchanged: 3,557 / 3,198 / 1,646 / 10; runtime 0.386s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run, audit files differ only by
  per-run timestamps; audit.csv 10,001 lines, zero raw
  member IDs in governed/quarantine outputs; CLI
  smoke-tested on a 3-row CSV: "15.  Mar-2026" and
  "2026, Mar  15" governed to 2026-03-15, "30.  Feb-2026"
  quarantined). README test count corrected 399 -> 401; the
  module docstring now records the double-space family.
  Probe script saved at
  ~/workspace/eb1a-open-source/probe-double-space-joins-2026-12-08-0305.py.
  Next gap: single-digit-year forms ("15.Mar, 5",
  "26.Mar, 5") that %y still refuses, and tab separators in
  the same joins (unprobed).
  PUSHED Dec 8 3:05 AM run (this run): `github push-files`
  landed as commit
  855e898d0ee7bf920262784ed48eaf249614b721 ("Double-space
  month-name dates govern (suite 401)") after two attempts
  died on service restarts with remote HEAD verified still
  ac9d4e1a each time. Verified by remote blob SHA vs local
  git hash-object: io.py, tests, README, PLAN.md all match.
  This push note was added after the push, so it rides on
  the next run's push.


  Dec 8 3:05 PM run: pivoted off the saturated date-parser
  increments to the thinnest core module — de-identification
  had only hashing + identifier stripping for a HIPAA
  framework. Added Safe Harbor generalization helpers
  (45 CFR 164.514(b)(2)): generalize_zip (first three digits;
  "000" for the 13 HHS-restricted prefixes; ZIP+4 accepted),
  date_to_year (year only, real-calendar validated),
  generalize_age (over 89 aggregated to "90+"), and
  safe_harbor_record applying all of them plus identifier
  stripping to a copy, never mutating the input. Invalid
  inputs raise ValueError (fail closed) instead of passing
  through ungeneralized. Docstring and README state plainly
  that these implement individual Safe Harbor rules and do
  not by themselves certify a dataset as de-identified.
  Exported from the package __init__. 6 new tests (suite now
  407, all passing in 664.8s; new tests run immediately
  after adding). Demo re-verified same run (10,000 in ->
  1,589 governed, 8,411 quarantined, reasons unchanged:
  3,557 / 3,198 / 1,646 / 10; runtime 0.400s). README test
  count corrected 401 -> 407 and the de-identification
  module line now describes the helpers. Next gap:
  safe_harbor_record covers zip/date/age only — other Safe
  Harbor categories (geography below state, phone/fax,
  URLs/IPs, device/account numbers) are stripped only if
  named in IDENTIFIER_COLUMNS, and the governed pipeline
  output still carries full service_date, so a year-only
  governed-output mode is the natural follow-on.

  PUSHED Dec 8 3:05 PM run (this run): `github push-files`
  landed as commit
  d6704ec2a46bfb04b25db4df7e59606590d59456 ("Safe Harbor
  generalization helpers: ZIP-3, year-only dates, 90+ age
  (suite 407)"). Verified byte-identical remote vs local
  for all five pushed files (deidentification.py,
  __init__.py, tests, README, PLAN.md). This push note was
  added after the push, so it rides on the next run's push.

  Dec 8 9:05 PM run: closed the year-only governed-output gap
  the Dec 8 3:05 PM run left open. New config key
  governed_date_mode ("full" default, "year_only" opt-in; any
  other value fails validate_config, so run_pipeline refuses to
  start). In year_only mode governed records carry service_year
  (int) instead of service_date; validation and dedupe still use
  the full date, so same-member same-amount claims on different
  days of one year both govern while an exact repeat still
  quarantines as duplicate. write_governed_csv writes a
  service_year header (GOVERNED_YEAR_ONLY_COLUMNS) for year-only
  records and raises ValueError on a mixed list rather than
  guessing; CLI gained --governed-date-mode {full,year_only}.
  7 new tests (suite now 414, all passing in 674.3s; new tests
  run immediately after adding). Demo re-verified both modes:
  default 10,000 in -> 1,589 governed / 8,411 quarantined,
  reasons unchanged (3,557 / 3,198 / 1,646 / 10), governed /
  quarantine / summary outputs byte-identical to pre-run, zero
  raw member IDs; year-only run on the same synthetic data:
  same counts and reasons, every governed record year-only
  (2026), governed CSV header member_hash,service_year,... with
  no full date and no raw member ID anywhere in the file.
  README test count 407 -> 414, config/pipeline/io/CLI lines
  updated. Next gap: quarantine output still carries the full
  service_date (deliberate for reviewer follow-up inside the
  pipeline boundary — a year-only quarantine export for external
  sharing is the natural follow-on), and safe_harbor_record
  still covers zip/date/age only.

  PUSHED Dec 8 9:05 PM run (this run): `github push-files`
  landed as commit 7128684cd1c95b18d7080ce684b7171e1dae3668
  ("Year-only governed-output mode: service_year replaces
  service_date (suite 414)"). Verified byte-identical remote vs
  local (sha256 at that commit) for all eight pushed files
  (config.py, pipeline.py, io.py, __init__.py, __main__.py,
  tests, README, PLAN.md). This push note was added after the
  push, so it rides on the next run's push.

  Dec 9, 2026 3:05 AM run: closed the year-only quarantine-export
  gap the Dec 8 9:05 PM run left open. New config key
  quarantine_date_mode ("full" default, "year_only" opt-in; any
  other value fails validate_config). write_quarantine_csv gained
  date_mode="year_only": QUARANTINE_YEAR_ONLY_COLUMNS header
  (member_hash,service_year,...), only a calendar-valid ISO date
  contributes its year, and a missing/unparseable date exports
  blank — the raw value is never passed through, since it could
  carry a full date in another format. In-memory quarantined
  records keep the full date for reviewer follow-up; only the
  export changes. CLI gained --quarantine-date-mode {full,year_only}.
  6 new tests (suite now 420, all passing in 651.4s). Demo
  re-verified: default 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 / 1,646 / 10),
  governed/quarantine/summary outputs byte-identical to pre-run;
  year-only quarantine export on the same synthetic data: 8,411
  rows, 2,476 with service_year 2026 and 5,935 blank, zero
  full-date-pattern, raw member ID, or patient-name hits. README
  test count 414 -> 420, config/io/CLI lines updated. Next gap:
  safe_harbor_record still covers zip/date/age only (the other
  Safe Harbor identifier categories are not yet generalized).

  PUSH PENDING Dec 9 3:05 AM run: two `github push-files` attempts
  were cut off by service restarts; verified after each via
  list_commits that remote HEAD was still 7128684 (suite 414), so
  nothing landed and no duplicate was created. The eight changed
  files are intact locally; next run should retry the push first
  (paths file at ~/workspace/eb1a-paths.bin) before new work.

  PUSHED Dec 9 9:05 AM run: retried the pending push first, after
  re-verifying remote HEAD was still 7128684 and the 13 year-only
  governed/quarantine tests passed locally. `github push-files`
  landed as commit 0459bcc75c5524cc168f1dd50ffbadd65403a086
  ("Year-only quarantine export: service_year replaces
  service_date (suite 420)"); list_commits confirmed it as HEAD.
  Sync record appended for 7128684 and 0459bcc.

  Dec 9, 2026 9:05 AM run: closed the safe_harbor_record gap.
  It now strips the other Safe Harbor identifier categories under
  their usual column names (SAFE_HARBOR_STRIP_COLUMNS, exported:
  names, geography below state, phone/fax, email, SSN,
  medical-record / health-plan / account / certificate / license
  numbers, vehicle and device identifiers, URLs, IP addresses,
  biometric and full-face-photo fields), matched
  case-insensitively, with state kept; and reduces every date
  field (any *_date column, plus dob/date_of_birth -> birth_year)
  to its year. Blank dates are dropped, an invalid date raises,
  and a record carrying both a date and its year field is refused
  rather than guessed. Docstring/README state plainly that an
  unlisted column name is not detected. 6 new tests (suite now
  426, all passing in 672.4s). Demo re-verified same run (10,000
  in -> 1,589 governed, 8,411 quarantined, reasons unchanged:
  3,557 / 3,198 / 1,646 / 10; runtime 0.463s; governed and
  quarantine outputs byte-identical to pre-run). README test
  count 420 -> 426, de-identification line updated. Next gap:
  safe_harbor_record is not yet wired into the pipeline/CLI as an
  export mode, and identifier detection is by column name only.

  PUSHED Dec 9 9:05 AM run (this run): `github push-files` landed
  as commit b0830fc64ba74685079c9a8000f488f5de314544 ("Safe
  Harbor record: strip other identifier categories, all dates to
  year (suite 426)"); list_commits confirmed it as HEAD above
  0459bcc. This push note was added after the push, so it rides
  on the next run's push.

  Dec 9, 2026 3:05 PM run: wired safe_harbor_record into the
  pipeline/CLI as governed_export_mode="safe_harbor" (config key,
  invalid values refused; CLI --governed-export-mode). Governed
  records additionally carry the optional state / ZIP / age /
  admission / discharge / birth fields when present, generalized
  (ZIP-3, "90+", every date year-only, so service_year always
  replaces service_date); names, city, contact details and record
  numbers never reach governed output in either mode. A record
  whose optional fields cannot be generalized quarantines as
  deidentification_failed (new QuarantineReason) with its dedupe
  key released, so an identical repeat quarantines the same way
  instead of as a duplicate. write_governed_csv appends the
  generalized extra columns (GOVERNED_SAFE_HARBOR_EXTRA_COLUMNS)
  when present and still drops every other key. 6 new tests
  (suite now 432, all passing in 654.6s). Demo re-verified:
  10,000 in -> 1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10), governed / quarantine /
  summary outputs byte-identical to pre-run. README updated
  (config/pipeline/CLI lines, test count 426 -> 432). Next gap:
  identifier detection is still by column name only, and the
  quarantine export has no safe_harbor shape for its optional
  fields.

  PUSHED Dec 9 3:05 PM run (this run): `github push-files` landed
  as commit ed1f0f9412c5f357b3091b8ce60eb37bf48ea24c ("Safe
  Harbor governed export mode wired into pipeline and CLI (suite
  432)"); list_commits confirmed it as HEAD above b0830fc. This
  push note was added after the push, so it rides on the next
  run's push.

  Dec 9, 2026 9:05 PM run: closed the column-name-only detection
  gap. Probe first confirmed an SSN/phone/email/URL/IP inside a
  free-text notes field passed safe_harbor_record untouched. New
  find_identifier_values scans string values for identifier-shaped
  patterns (ssn, email, phone, url, ip_address — conservative
  shapes: SSN needs 3-2-4 grouping, phone needs separators or
  parentheses, IP needs four valid octets) and reports field +
  category only, never the matched text, so results are safe to
  log. safe_harbor_record(scan_values=True) fails closed on any
  hit; wired into the pipeline as config safe_harbor_value_scan
  (bool, default False, non-bool refused) and CLI
  --safe-harbor-value-scan: in safe_harbor export mode a hit
  quarantines as deidentification_failed with the dedupe key
  released, same as an ungeneralizable record. Exported
  find_identifier_values + IDENTIFIER_VALUE_CATEGORIES. 7 new
  tests (suite now 439, all passing in 648.2s), including no
  false positives on governed values (codes, ZIP-3, "90+", bare
  digit runs, decimals). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged (3,557 / 3,198
  / 1,646 / 10). README updated (deidentification/config/
  pipeline/CLI lines, test count 432 -> 439). Next gap: the
  quarantine export still has no safe_harbor shape for its
  optional fields; value scan is pattern-only (split/obfuscated
  identifiers do not match).

  PUSHED Dec 9 9:05 PM run (this run): first `github push-files`
  attempt was cut off by a service restart; remote HEAD verified
  still ed1f0f9 before retrying, retry landed as commit
  516f89095ce7a4945de20fc5c435156ac0963a0e ("Identifier value
  scan: find_identifier_values + safe_harbor_value_scan config/CLI
  (suite 439)"); all 8 pushed files verified byte-identical
  remote vs local (blob SHAs). This push note was added after the
  push, so it rides on the next run's push.

  Dec 10, 2026 3:05 AM run: closed the quarantine safe_harbor
  shape gap. Probe first confirmed write_quarantine_csv had no
  export_mode. New export_mode="safe_harbor" (config
  quarantine_export_mode, CLI --quarantine-export-mode; invalid
  values refused before writing): service_year always (overrides
  date_mode — more restrictive wins), plus optional state / ZIP /
  age / admission / discharge / birth fields generalized
  per-field via _quarantine_safe_harbor_extras (ZIP-3 incl.
  restricted "000", "90+", year-only dates) in
  QUARANTINE_SAFE_HARBOR_EXTRA_COLUMNS order before reason. A
  field that cannot be generalized (bad ZIP/age/date,
  identifier-shaped state value, conflicting dob/date_of_birth
  years) exports blank, never raw, while well-formed neighbours
  still export; already-generalized values pass through
  (idempotent). Standard default unchanged. 8 new tests (suite
  now 447, all passing in 646.2s). Demo re-verified: 10,000 in
  -> 1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), governed / quarantine / summary
  outputs byte-identical to pre-run. README updated (config/io/
  CLI lines, test count 439 -> 447). Next gap: value scan is
  pattern-only (split/obfuscated identifiers do not match);
  single-digit-year and tab-separator date forms still unprobed.

  PUSH PENDING Dec 10 3:05 AM run: three `github push-files`
  attempts cut off by service restarts; remote HEAD verified
  still 516f8909 (suite 439) after each attempt — nothing
  landed, no duplicate. Next run retries this push first
  (8 files: README.md, PLAN.md, __init__.py, __main__.py,
  config.py, io.py, pipeline.py, tests/test_framework.py;
  paths manifest at ~/workspace/eb1a-open-source/.eb1a-paths.bin).

  PUSHED Dec 10 9:05 AM run: remote HEAD verified still
  516f8909 before retrying; the pending quarantine safe_harbor
  push landed as commit
  1593085ac6c4cc987b74e92c4a741556ee7ed7d5 ("Quarantine
  safe_harbor export mode: generalized optional fields (suite
  447)"); all 8 pushed files verified byte-identical remote
  vs local (blob SHAs). This push note rides on this run's
  push below.

  Dec 10, 2026 9:05 AM run: closed the tab-separator date gap.
  Probe first confirmed tab-separated numeric dates
  ("2026\t03\t15", "03\t15\t2026", two-digit-year forms),
  tab-joined ISO datetimes ("2026-03-15\t10:30:00", AM/PM
  form), year-first month-name ("2026\tMar\t15"), and
  weekday-prefixed tab forms all quarantined while every
  space-separated equivalent governed. read_claims_csv now
  reads each tab inside service_date as a space before the
  normalization chain, so a tabbed value normalizes exactly
  like its space form; if the space form does not normalize
  to a real ISO calendar date, the original tabbed value is
  restored untouched, so impossible tabbed dates quarantine
  as they arrived (verified: 17/17 valid probe forms govern,
  8/8 bad forms quarantine with the raw value preserved).
  2 new tests (suite now 449, all passing in 663.4s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 / 1,646 /
  10), governed / quarantine / summary outputs
  byte-identical to pre-run. README updated (io.py line,
  test count 447 -> 449). Next gap: value scan is
  pattern-only (split/obfuscated identifiers do not match);
  single-digit trailing-year forms ("3/15/6", "15-Mar-6",
  "Mar 15, 6") still quarantine — probed Dec 10, 0 govern;
  whether a single digit should follow the %y pivot (6 ->
  2006) is a semantics call, not yet taken.

  Dec 10, 2026 3:05 PM run: closed the value-scan IP/SSN gap.
  Probe first confirmed IPv6 addresses (full, "::"-compressed,
  loopback, link-local) and dot/en-dash/em-dash-separated SSNs
  ("123.45.6789") all passed find_identifier_values undetected,
  even though IP addresses are Safe Harbor category (xiv) in
  either family. The scan now candidate-extracts IPv6 substrings
  and validates them with ipaddress.IPv6Address, so colon
  lookalikes that are not addresses (times "10:30:00", ratios
  "1:2:3", MAC addresses) still pass, and the SSN pattern accepts
  dot/en-dash/em-dash separators alongside hyphen/space. 2 new
  tests (suite now 451, all passing in 654.9s). Demo re-verified:
  10,000 in -> 1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10), governed / quarantine /
  summary outputs byte-identical to pre-run. README updated
  (deidentification line, test count 449 -> 451). Next gap: value
  scan is still pattern-only (spaced/obfuscated emails such as
  "john @ example . com" do not match; MAC addresses are not
  scanned as device identifiers); single-digit trailing-year
  semantics still an open call.


  Dec 10, 2026 9:05 PM run: closed the MAC device-identifier
  value-scan gap. Probe first confirmed MAC addresses in colon,
  hyphen, and Cisco dotted forms all passed find_identifier_values
  undetected, even though device identifiers are Safe Harbor
  category (xii). The scan now reports a sixth category,
  device_identifier, for six hex pairs with one consistent
  separator (colon, hyphen, or Cisco 4-4-4 dotted), either case,
  including at sentence end; lookarounds keep a match from being
  carved out of a longer run, so 5-/7-pair and mixed-separator
  forms pass, a bare 12-hex run passes (too often a code/hash
  fragment), and an 8-pair EUI-64 form still fails closed as
  IPv6-shaped. mac_address/mac added to SAFE_HARBOR_STRIP_COLUMNS.
  2 new tests (suite now 453, all passing in 664.6s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411 quarantined,
  reasons unchanged (3,557 / 3,198 / 1,646 / 10), governed /
  quarantine / summary outputs byte-identical to pre-run. README
  updated (deidentification/CLI lines, test count 451 -> 453).
  Next gap: value scan is still pattern-only (spaced/obfuscated
  emails such as "john @ example . com" do not match);
  single-digit trailing-year semantics still an open call.

  Dec 11, 2026 3:05 AM run: closed the spaced/obfuscated-email
  value-scan gap. Probe first confirmed spaced ("jane.doe @
  example . com"), bracketed ("[at]"/"[dot]", "(at)", "{at}"),
  and word-form ("jane dot doe at example dot com") emails all
  passed find_identifier_values undetected, even though email is
  Safe Harbor category (v). The scan now matches all three
  families: "@"/bracket forms with any final TLD of 2+ letters,
  and the weaker word form restricted to common TLDs with a
  letter-first domain label, so doses/times/prose ("at 3.5 mg",
  "seen at Boston. Come back") pass; a word-form address on an
  uncommon TLD still passes by design. 2 new tests (suite now
  455, all passing in 652.3s). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), governed / quarantine / summary
  outputs byte-identical to pre-run. README updated
  (deidentification line, test count 453 -> 455). Next gap:
  value scan is still pattern-only (other split/encoded
  identifiers, e.g. reversed or HTML-entity forms, do not
  match); single-digit trailing-year semantics still an open
  call.


  Dec 11, 2026 9:05 AM run: closed the HTML-entity-encoded
  identifier value-scan gap. Probe first confirmed entity-encoded
  email ("jane&#64;example.com", hex "&#x40;", named "&commat;"),
  SSN ("123&#45;45&#45;6789"), phone, URL, IPv4, and MAC forms all
  passed find_identifier_values undetected. The scan now also
  checks HTML-entity-decoded variants of each value (repeated
  until stable, capped at three passes, so double-encoded
  "jane&amp;#64;example.com" matches too); decoded text is scanned
  only, never reported. Ordinary encoded prose/prices/ratios/
  times still pass; percent-encoding ("jane%40example.com") is
  deliberately not decoded yet. 2 new tests (suite now 457).
  Demo re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 / 1,646 / 10),
  governed / quarantine / summary outputs byte-identical to
  pre-run. README updated (deidentification line, test count
  455 -> 457). Next gap: value scan is still pattern-only
  (percent-encoded or reversed identifiers do not match);
  single-digit trailing-year semantics still an open call.


  PUSHED Dec 11 9:05 AM run: remote HEAD verified still f1b4759
  (suite 453 — the Dec 11 3:05 AM suite-455 block had not landed
  remotely, so this push carries it too); push landed as commit
  21ffb9909cb88c98f150080ae639ea3a86611fde ("Value scan:
  HTML-entity-encoded identifiers incl. double-encoded (suite
  457)"); all 4 pushed files verified byte-identical remote vs
  local (blob SHAs). This push note rides on the next run's push.

  Dec 11, 2026 3:05 PM run: closed the percent-encoded
  identifier value-scan gap. Probe first confirmed percent-encoded
  email ("jane%40example.com"), SSN ("123%2D45%2D6789"), phone,
  URL, IPv4, and MAC forms all passed find_identifier_values
  undetected. _decoded_variants now percent-decodes (unquote,
  not unquote_plus, so "+" stays literal and invalid "%"
  sequences pass through) before entity-decoding each pass, so
  double-encoded ("jane%2540...") and mixed entity/percent
  ("jane%26%2364%3B...", "jane&#37;40...") forms match too;
  decoded text is scanned only, never reported. Ordinary
  percents/doses/ratios ("50% off", "100%25 coverage",
  "3%2E5 mg") still pass. 2 new tests (suite now 459, all
  passing in 662.8s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged (3,557 /
  3,198 / 1,646 / 10), governed / quarantine / summary outputs
  byte-identical to pre-run. README updated (deidentification
  line, test count 457 -> 459). Next gap: value scan is still
  pattern-only (reversed identifiers do not match);
  single-digit trailing-year semantics still an open call.

  Dec 11, 2026 9:05 PM run: closed the Unicode-folded
  identifier value-scan gap. Probe first confirmed fullwidth
  email/SSN/phone/URL/IP/MAC forms, circled-digit SSN, and
  zero-width/soft-hyphen-split email/SSN all passed
  find_identifier_values undetected. Each decode pass now
  NFKC-folds and strips invisible/format characters before
  percent/entity decoding, so fullwidth, circled-digit,
  zero-width-split, and mixed fullwidth-percent
  ("ｊａｎｅ％４０example.com") forms match; folded text is
  scanned only, never reported. Ordinary fullwidth prose,
  fractions, superscripts, short circled codes, ligatures, and
  zero-width characters in words still pass. 2 new tests
  (suite now 461, all passing in 670.2s). Demo re-verified:
  10,000 in -> 1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10), governed /
  quarantine / summary outputs byte-identical to pre-run.
  README updated (deidentification line, test count 459 ->
  461). Next gap: value scan is still pattern-only (reversed
  identifiers do not match); single-digit trailing-year
  semantics still an open call.

  Dec 12, 2026 3:05 AM run: closed the reversed-identifier
  value-scan gap. Probe first confirmed reversed email
  ("moc.elpmaxe@enaj", word-form, percent-encoded, and
  fullwidth forms), SSN ("9876-54-321"), phone
  ("7654-321-555"), URL ("moc.elpmaxe//:sptth"), and IPv4
  ("1.0.0.721") all passed find_identifier_values undetected
  (a MAC address already matched in either orientation). The
  decode chain now also runs on the reversed value, so a
  reversed identifier — including reversed encoded/fullwidth
  forms — scans as the identifier it reverses to, and a value
  whose reversal is identifier-shaped quarantines for review;
  transformed text is scanned only, never reported. Ordinary
  prose, dates, amounts, ZIP+4, codes, and governed values
  whose reversal has no identifier shape still pass. 2 new
  tests (suite now 463, all passing in 651.4s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 / 1,646 /
  10), governed / quarantine / summary outputs byte-identical
  to pre-run. README updated (deidentification line, test
  count 461 -> 463). Next gap: value scan is still
  pattern-only (base64/ROT13-encoded identifiers do not
  match); single-digit trailing-year semantics still an open
  call.

  PUSH PENDING Dec 12 3:05 AM run: three `github push-files`
  attempts cut off by service restarts; remote HEAD verified
  still a47110c (suite 461) after each attempt — nothing
  landed, no duplicate. Next run retries this push first
  (4 files: hipaa_pipeline_framework/deidentification.py,
  tests/test_framework.py, README.md, PLAN.md; paths manifest
  at ~/workspace/eb1a-open-source/.eb1a-paths.bin).


  PUSHED Dec 12 9:05 AM run: the pending suite-463 push landed
  as commit 3cc1ba52d31edd913ad10ccb65a6a6e75c255e8f ("Value
  scan: reversed identifiers incl. reversed encoded/fullwidth
  forms (suite 463)"); all 4 pushed files verified byte-identical
  remote vs local (blob SHAs). This push note rides on the next
  push.

  Dec 12, 2026 9:05 AM run: closed the base64/ROT13-encoded
  identifier value-scan gap. Probe first confirmed base64 email
  ("amFuZUBleGFtcGxlLmNvbQ==", URL-safe unpadded, double-encoded,
  percent-encoded-inside), SSN, phone, URL, IPv4, and MAC forms,
  plus ROT13 URL ("uggcf://rknzcyr.pbz"), MAC
  ("00:1n:2o:3p:4q:5r"), and word-form email all passed
  find_identifier_values undetected (a ROT13 email already
  matched as email-shaped, since "@" and "." do not shift). The
  scan now also seeds its decode chain with ROT13 forms and with
  printable texts that base64 candidate tokens strictly decode
  to (standard/URL-safe, padding repaired, reversed tokens and
  one nesting level for double-encoding included), plus
  ROT13/reversed combinations of decoded texts; decoded text is
  scanned only, never reported, and still has to match an
  identifier pattern to count. Ordinary prose, long words, hash
  fragments, codes, base64 of harmless text, and ROT13 of
  harmless prose still pass. 2 new tests (suite now 465, all
  passing in 662.0s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged (3,557 /
  3,198 / 1,646 / 10), governed / quarantine / summary outputs
  byte-identical to pre-run. README updated (deidentification
  line, test count 463 -> 465). Next gap: value scan is still
  pattern-only (hex-encoded or other-Caesar-shift identifiers do
  not match); single-digit trailing-year semantics still an open
  call.


  PUSHED Dec 12 9:05 AM run: the suite-465 push landed as
  commit a7e9193b715df8a84b43c9a7c3a6f4a96f142f96 ("Value
  scan: base64/ROT13-encoded identifiers incl. double-encoded
  (suite 465)"); remote HEAD verified still a7e9193 before this
  run's push. This push note rides on this run's push below.

  Dec 12, 2026 3:05 PM run: closed the hex-encoded identifier
  value-scan gap. Probe first confirmed hex email (continuous
  either case, spaced/colon/hyphen byte pairs, "\x" escapes,
  double-encoded, hex-of-base64, base64-of-hex, reversed-token,
  in prose), SSN, phone, URL, IPv4, and MAC forms all passed
  find_identifier_values undetected. The scan now also seeds
  its decode chain with printable texts that hex candidate
  tokens strictly decode to (continuous runs, byte pairs with
  one consistent separator, "\x" escapes, reversed tokens, one
  nesting level for double-encoding, and one hex/base64 cross
  level), plus ROT13/reversed combinations of decoded texts;
  decoded text is scanned only, never reported, and still has
  to match an identifier pattern to count. Ordinary prose,
  hash fragments, long hex codes, hex of harmless text, dates,
  amounts, and ZIP+4 still pass. 2 new tests (suite now 467,
  all passing in 674.5s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged (3,557 /
  3,198 / 1,646 / 10), governed / quarantine / summary outputs
  byte-identical to pre-run. README updated (deidentification
  line, test count 465 -> 467). Next gap: value scan is still
  pattern-only (other-Caesar-shift identifiers do not match);
  single-digit trailing-year semantics still an open call.


  PUSHED Dec 12 3:05 PM run: the suite-467 push landed as
  commit f11a8c2163b948ba76c5ce2b5d1f47ed3d340082 ("Value
  scan: hex-encoded identifiers incl. byte-pair/escape/
  double-encoded forms (suite 467)"); remote HEAD verified
  still f11a8c2 before this run's push. This push note rides
  on this run's push below.

  Dec 12, 2026 9:05 PM run: closed the other-Caesar-shift
  identifier value-scan gap. Probe first confirmed Caesar
  shifts 1/3/7/25 of URL ("kwwsv://hadpsoh.frp"), www, MAC
  ("00:1d:2e:3f:4g:5h", colon/hyphen/Cisco forms), and
  word-form/bracket email all passed find_identifier_values
  undetected (shift 13/ROT13 already matched; a shifted "@"
  email already matched as email-shaped, since "@" and "."
  do not shift; digits do not shift, so SSN/phone/IP already
  matched). The scan now seeds its decode chain with all 25
  Caesar shifts of the value and its reversal, plus
  Caesar/reversed combinations of base64/hex-decoded texts,
  so base64-of-Caesar and hex-of-Caesar unfold too; shifted
  text is scanned only, never reported, and still has to
  match an identifier pattern to count. The MAC lookarounds
  widened from hex to alphanumeric so a shift cannot carve a
  six-pair match out of a seven-pair lookalike
  ("AA:BB:CC:DD:EE:FF:00" briefly matched, caught by the
  existing lookalike test). Ordinary prose, dates, amounts,
  ZIP+4, codes, and ratios/times still pass; a value like
  "gg:gg:gg:gg:gg:gg" now quarantines, since one shift makes
  it MAC-shaped — the same fail-closed rule as reversed
  forms. 2 new tests (suite now 469, all passing in 649.8s).
  Demo re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 / 1,646 /
  10), governed / quarantine / summary outputs byte-identical
  to pre-run. README updated (deidentification line, test
  count 467 -> 469). Next gap: value scan is still
  pattern-only (a Caesar shift applied to a base64/hex token
  after encoding does not decode); single-digit
  trailing-year semantics still an open call.



  Dec 13, 2026 3:05 AM run: closed the Caesar-after-encoding
  identifier value-scan gap (the Dec 12 9:05 PM next gap).
  Probe first confirmed Caesar shifts 1/3/7/25 applied to a
  base64 or hex token after encoding (email, SSN, URL, MAC)
  all passed find_identifier_values undetected; shift 13
  already matched because the ROT13 form was seeded. The
  base64/hex decode now runs on every Caesar shift of the
  value, so exactly one shift restores the token and
  Caesar-after-base64/hex — incl. byte-pair and "\x"-escape
  hex, whose "x" shifts too — scans as the identifier it
  encodes; decoded text is scanned only, never reported, and
  still has to match an identifier pattern to count. The
  now-redundant ROT13 seed/helper was removed (shift 13 is
  one of the 25). Caesar-shifted encodings of harmless text,
  ordinary prose, codes, and hash fragments still pass.
  2 new tests (suite now 471). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), governed / quarantine /
  summary outputs byte-identical to pre-run. README updated
  (deidentification line, test count 469 -> 471). Next gap:
  value scan is still pattern-only (Atbash or keyboard-shift
  transforms do not match); single-digit trailing-year
  semantics still an open call.


  PUSHED Dec 13 3:05 AM run: the suite-471 push landed as
  commit 9988fa2ffd5bb7b6e0a0f846f956d5e47ed63368 ("Value
  scan: Caesar shift applied after base64/hex encoding
  (suite 471)") after two service-restart cutoffs verified
  nothing landed (remote HEAD still 12197d6, suite 469);
  remote HEAD verified at 9988fa2 after the push. This push
  note rides on the next run's push.


  Dec 13, 2026 9:05 AM run: closed the Atbash identifier
  value-scan gap (the Dec 13 3:05 AM next gap, Atbash half).
  Probe first confirmed Atbash-mirrored URL
  ("sggkh://vcznkov.xln") and word-form/bracket email
  ("qzmv wlg wlv zg vcznkov wlg xln", "qzmv [zg] vcznkov
  [wlg] xln") passed find_identifier_values undetected
  (digits and "@"/"." do not mirror, so SSN/phone/IP and
  "@" email already matched; a mirrored MAC already
  quarantined via the Caesar seeds). The scan now seeds
  its decode chain with the Atbash mirror of the value and
  its reversal, plus mirror/reversed-mirror combinations
  of base64/hex-decoded texts, so base64-of-Atbash and
  hex-of-Atbash unfold too, and the base64/hex decode also
  runs on the mirror of the value, so a mirror applied to
  a base64/hex token after encoding
  ("znUfAFYovTUgxTcoOnMeyJ==") unfolds — mirroring is its
  own inverse. Mirrored text is scanned only, never
  reported, and still has to match an identifier pattern
  to count. Ordinary prose, dates, amounts, codes,
  ratios/times, and mirrored encodings of harmless text
  still pass. 2 new tests (suite now 473, all passing in
  659.0s). Demo re-verified: 10,000 in -> 1,589 governed /
  8,411 quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), governed / quarantine / summary outputs
  byte-identical to pre-run. README updated
  (deidentification line, test count 471 -> 473). Next
  gap: value scan is still pattern-only (keyboard-shift
  transforms do not match); single-digit trailing-year
  semantics still an open call.


  PUSHED Dec 13 9:05 AM run: the suite-473 push landed as
  commit e56fbda70954c3e6f34496760575f0680bafb4a9 ("Value
  scan: Atbash-mirrored identifiers incl. mirror after
  base64/hex encoding (suite 473)"); all four pushed files
  verified byte-identical to local by blob SHA at that
  commit. This push note rides on the next run's push.

  Dec 13, 2026 3:05 PM run: closed the keyboard-shift
  identifier value-scan gap (the Dec 13 9:05 AM next gap).
  Probe first confirmed QWERTY one-key shifts left and right
  of URL ("jyy[d://rcs,[;r/vp,", "grroa:..wzanokw,xin"),
  word-form/bracket email, and MAC all passed
  find_identifier_values undetected. The scan now seeds its
  decode chain with both keyboard shifts of the value and
  its reversal, plus shift/reversed-shift combinations of
  base64/hex-decoded texts, so base64-of-shifted and
  hex-of-shifted unfold too, and the base64/hex decode also
  runs on the shifts of the value, so a shift applied to a
  hex token after encoding unfolds (the hex alphabet shifts
  reversibly). Each shift is scanned strictly and keeping
  row-edge characters in place, since a "/" or "=" that had
  no right neighbour stayed put when shifted right and a
  row-start "a" likewise when shifted left — strict decoding
  alone corrupted those. A shift after base64 encoding is
  NOT claimed: it is lossy at punctuation boundaries ("l"
  and "L" both shift to ";"), so no single decode restores
  the token. Shifted text is scanned only, never reported,
  and still has to match an identifier pattern to count.
  Ordinary prose, dates, amounts, codes, ratios/times, and
  shifted encodings of harmless text still pass. 2 new tests
  (suite now 475, all passing in 673.8s). Demo re-verified:
  10,000 in -> 1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10). README updated
  (deidentification line, test count 473 -> 475). Next gap:
  value scan is still pattern-only (other keyboard layouts,
  e.g. Dvorak transforms, do not match); single-digit
  trailing-year semantics still an open call.

  Dec 13, 2026 9:05 PM run: closed the Dvorak-layout
  identifier value-scan gap (the Dec 13 3:05 PM next gap).
  Probe first confirmed Dvorak transforms in both
  directions of URL ("dyylo:zz.qamln.vjrm",
  "jkkr;:[[dbamrpdeism"), word-form/bracket email, MAC,
  and SSN all passed find_identifier_values undetected.
  The scan now seeds its decode chain with both layout
  mappings (QWERTY->Dvorak and Dvorak->QWERTY, same
  physical key positions) of the value and its reversal,
  plus layout/reversed-layout combinations of
  base64/hex-decoded texts, so base64-of-layout and
  hex-of-layout unfold too, and the base64/hex decode
  also runs on both mappings of the value, so a layout
  transform applied to a hex token after encoding
  unfolds (the hex alphabet maps reversibly). A layout
  transform after base64 encoding is NOT claimed: it is
  lossy at case boundaries (an uppercase letter whose
  layout target is punctuation, e.g. "Z", stays put while
  "z" moves to ";"), so no single decode restores the
  token -- probe-confirmed before narrowing the claim.
  Mapped text is scanned only, never reported, and still
  has to match an identifier pattern to count. Ordinary
  prose, dates, amounts, codes, ratios/times, and
  transformed encodings of harmless text still pass.
  2 new tests (suite now 477, all passing in 661.7s).
  Demo re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 / 1,646 /
  10), governed/quarantine/summary outputs byte-identical.
  README updated (deidentification line, test count
  475 -> 477). Next gap: value scan is still pattern-only
  (other keyboard layouts, e.g. Colemak transforms, do
  not match); single-digit trailing-year semantics still
  an open call.

  PUSHED Dec 13, 2026 9:05 PM run: the suite-477 push landed
  as commit 3371149bed9ac06e29e4ddc07e43f32dd6d52812
  ("Value scan: Dvorak-layout identifiers incl. layout after
  hex encoding (suite 477)"); remote files at that commit
  verified against local Dec 14 (only the Dec 14 Colemak
  edits differ; PLAN.md identical). This push note rides on
  the next run's push.

  Dec 14, 2026 3:05 AM run: closed the Colemak-layout
  identifier value-scan gap (the Dec 13 9:05 PM next gap).
  Probe first confirmed Colemak transforms in both
  directions of URL ("hgg;r://fxam;if.cym",
  "hffrd://kxamruk.c;m"), word-form/bracket email, "@"
  email ("nakf@fxam;if.cym" -- the ";" on the "p" key
  breaks the domain), and MAC all passed
  find_identifier_values undetected. The scan now seeds its
  decode chain with both layout mappings (QWERTY->Colemak
  and Colemak->QWERTY, same physical key positions) of the
  value and its reversal, plus layout/reversed-layout
  combinations of base64/hex-decoded texts, so
  base64-of-layout and hex-of-layout unfold too, and the
  base64/hex decode also runs on both mappings of the
  value, so a layout transform applied to a hex token after
  encoding unfolds (the hex alphabet maps reversibly). A
  layout transform after base64 encoding is NOT claimed: it
  is lossy at case boundaries ("P" stays put while "p"
  moves to ";"), so no single decode restores the token --
  probe-confirmed before narrowing the claim. Mapped text
  is scanned only, never reported, and still has to match
  an identifier pattern to count. Ordinary prose, dates,
  amounts, codes, ratios/times, and transformed encodings
  of harmless text still pass. 2 new tests (suite now 479,
  all passing in 646.1s). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), governed/quarantine/summary
  outputs byte-identical. README updated (deidentification
  line, test count 477 -> 479). Next gap: value scan is
  still pattern-only (other keyboard layouts, e.g. Workman
  transforms, do not match); single-digit trailing-year
  semantics still an open call.

  PUSHED Dec 14, 2026 3:05 AM run: the suite-479 push landed
  as commit e218bdf1af6e7f9dd401609f5be1b4dcbbdafc1c
  (push client timed out but commit landed; all 4 files
  verified byte-identical at that commit). This push note
  rides on the next run's push.

  Dec 14, 2026 9:05 AM run: closed the Workman-layout
  identifier value-scan gap (the Dec 14 3:05 AM next gap).
  Probe first confirmed Workman transforms in both
  directions of URL ("ybb;s://rxal;or.mpl",
  "dffos://kxacomk.vlc"), word-form/bracket email, "@"
  email ("nakr@rxal;or.mpl" -- the ";" on the "p" key
  breaks the domain), and MAC all passed
  find_identifier_values undetected. The scan now seeds its
  decode chain with both layout mappings (QWERTY->Workman
  and Workman->QWERTY, same physical key positions) of the
  value and its reversal, plus layout/reversed-layout
  combinations of base64/hex-decoded texts, so
  base64-of-layout and hex-of-layout unfold too, and the
  base64/hex decode also runs on both mappings of the
  value, so a layout transform applied to a hex token after
  encoding unfolds (the hex alphabet maps reversibly). A
  layout transform after base64 encoding is NOT claimed: it
  is lossy at case boundaries ("P" stays put while "p"
  moves to ";"), so no single decode restores the token --
  probe-confirmed before narrowing the claim. Mapped text
  is scanned only, never reported, and still has to match
  an identifier pattern to count. Ordinary prose, dates,
  amounts, codes, ratios/times, and transformed encodings
  of harmless text still pass. 2 new tests (suite now 481,
  all passing in 652.9s). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), governed/quarantine/summary
  outputs byte-identical. README updated (deidentification
  line, test count 479 -> 481). Next gap: value scan is
  still pattern-only (other keyboard layouts, e.g. QWERTZ
  transforms, do not match); single-digit trailing-year
  semantics still an open call.

  PUSHED Dec 14, 2026 9:05 AM run: the suite-481 push
  landed as commit c80793bc254cbc89d78115064e156706bff45a28
  (all 4 files verified byte-identical at that commit).
  This push note rides on the next run's push.

  Dec 14, 2026 3:05 PM run: closed the QWERTZ-layout
  identifier value-scan gap (the Dec 14 9:05 AM next gap).
  Probe first confirmed QWERTZ transforms in both
  directions of SSN ("123ß45ß6789", "123/45/6789"), phone
  ("617ß555ß0142", "617/555/0142"), hyphenated email
  ("janeßdoe@example.com"), URL
  ("https:--mzßclinic.example.org-visit"), and hyphen MAC
  all passed find_identifier_values undetected, as did
  base64/hex-of-QWERTZ. Unlike Dvorak/Colemak/Workman,
  QWERTZ does not permute the same character set ("y"/"z"
  swap, "-" lands as "ß" or "/", bracket/semicolon/quote
  keys carry "ü"/"+"/"#"/"ö"/"ä"), but the two row sets
  are exact inverses on their own characters, so the scan
  now seeds its decode chain with both mappings of the
  value and its reversal, plus layout/reversed-layout
  combinations of base64/hex-decoded texts, so
  base64-of-layout and hex-of-layout unfold too, and the
  base64/hex decode also runs on both mappings of the
  value. A layout transform after base64 encoding is NOT
  claimed: it is lossy at "+" (it stays put going
  QWERTY->QWERTZ while the inverse mapping sends "+" to
  "]"). The hex alphabet is unchanged by QWERTZ, so a
  transform after hex encoding is already plain hex and
  needs no claim. Mapped text is scanned only, never
  reported, and still has to match an identifier pattern
  to count. Ordinary prose (incl. German umlaut/ß text),
  dates, amounts, codes, ratios/times, and transformed
  encodings of harmless text still pass. 2 new tests
  (suite now 483, all passing in 659.9s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 / 1,646 /
  10), governed/quarantine/summary outputs
  byte-identical. README updated (deidentification line,
  test count 481 -> 483). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g. AZERTY
  transforms, do not match); single-digit trailing-year
  semantics still an open call.

  PUSHED Dec 14, 2026 3:05 PM run: the suite-483 push
  landed as commit 0bad17f709b9ae79b23ca74665d691198fb15033
  (all 4 files verified byte-identical at that commit).
  This push note rides on the next run's push.

  Dec 14, 2026 9:05 PM run: closed the AZERTY-layout
  identifier value-scan gap (the Dec 14 3:05 PM next
  gap). Probe first confirmed AZERTY transforms in both
  directions of SSN ("&é\")'()-è_ç", "12364566789"),
  phone, hyphenated/dotted email, URL, hyphen MAC,
  word-form email, and IP all passed
  find_identifier_values undetected, as did
  base64/hex-of-AZERTY and a QWERTY->AZERTY transform
  after base64/hex encoding. AZERTY does not permute the
  same character set ("a"/"q" and "z"/"w" swap, "m" on
  the ";" key, number row accented unshifted), and the
  two directions restore differently: QWERTY->AZERTY is
  restored by the inverse row mapping (plus a
  colon-preserving inverse variant, since ":" is
  ambiguous between an original "." and an original
  ":"), while AZERTY->QWERTY needs a third restore table
  (digits and "/" stay put going that way, "-" lands as
  "6"). An original "6" is therefore indistinguishable
  from a hyphen, so AZERTY->QWERTY digit forms
  containing "6" are NOT claimed; the reverse transform
  after base64/hex encoding is lossy at digits and "/"
  and is not claimed either, while QWERTY->AZERTY after
  encoding is exactly reversible on both alphabets and
  unfolds. Two false positives surfaced and were fixed
  with anti-carving lookarounds in the same style as the
  MAC pattern: IPv4 carved out of colon-hex an inverse
  mapping turned dotted, and SSN carved out of a
  double-hex token the restore table hyphenated at
  every "6". Mapped text is scanned only, never
  reported, and still has to match an identifier pattern
  to count. Ordinary prose (incl. French accented text),
  dates, amounts, codes, and ratios/times still pass.
  2 new tests (suite now 485, all passing in 660.9s).
  Demo re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 / 1,646 /
  10), governed/quarantine/summary outputs
  byte-identical. README updated (deidentification line,
  test count 483 -> 485). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g. Norman
  transforms, do not match); single-digit trailing-year
  semantics still an open call.

  Dec 15, 2026 3:05 AM run: adoption-readiness block
  instead of another identifier transform. The repo had
  no CI and no .gitignore, so an outside user or
  reviewer had no machine-checked signal that the
  suite passes anywhere but the author's machine.
  Prepared `.github/workflows/tests.yml` (push to main +
  pull requests, Python 3.9 and 3.12 matrix matching
  `requires-python >=3.9`, read-only token, 30-minute
  step timeout because the 485-test suite takes ~11
  minutes locally, then the synthetic demo) and added a
  `.gitignore` for caches/build artefacts. The workflow
  file itself could NOT be pushed from this job: GitHub
  returned 403 "Resource not accessible by integration"
  on tree creation — the Muse GitHub App lacks the
  workflows permission. The file is ready locally at
  `.github/workflows/tests.yml`; Preet needs to add it
  via the GitHub web UI (or grant the App workflows
  access) for CI to go live. `.gitignore`, README, and
  this PLAN note pushed as commit
  475aff0b8741ea524c73570cdecfccaae2e01848. All package,
  test, and demo sources parse under Python 3.9 grammar
  (checked with `ast.parse(feature_version=(3,9))`);
  workflow YAML validated locally. Demo re-verified:
  10,000 in -> 1,589 governed / 8,411 quarantined,
  reasons unchanged (3,557 / 3,198 / 1,646 / 10),
  governed/quarantine/summary outputs byte-identical.
  Still open, and deliberately NOT decided by this
  job: the repo has no LICENSE file, so it is not yet
  legally open source for adopters — licence choice
  (e.g. MIT vs Apache-2.0) is Preet's call. Next gap:
  Norman/other layouts; single-digit trailing-year
  semantics still an open call.

  Dec 15, 2026 9:05 AM run: closed the Norman-layout
  identifier value-scan gap (the Dec 14 9:05 PM next gap).
  Probe first confirmed Norman transforms in both
  directions of URL ("ykk;s://mj-corprc.dxam;od.lfg/vrsrk",
  ";ffns://mh-cokjkc.dxamnod.lig/vkskf"), word-form email
  ("napd elk eld ak dxam;od elk clm"), and MAC
  ("aa:bb:cc:ee:dd:tt") all passed find_identifier_values
  undetected, as did base64/hex-of-Norman and a Norman
  transform applied to a hex token after encoding. The
  scan now seeds its decode chain with both layout
  mappings (QWERTY->Norman and Norman->QWERTY, same
  physical key positions; rows verified against a public
  layout reference) of the value and its reversal, plus
  layout/reversed-layout combinations of base64/hex-decoded
  texts, so base64-of-layout and hex-of-layout unfold too,
  and the base64/hex decode also runs on both mappings of
  the value, so a layout transform applied to a hex token
  after encoding unfolds (the hex alphabet maps
  reversibly). A layout transform after base64 encoding
  is NOT claimed: it is lossy at case boundaries ("P"
  stays put while "p" moves to ";"), so no single decode
  restores the token. Mapped text is scanned only, never
  reported, and still has to match an identifier pattern
  to count. Ordinary prose, dates, amounts, codes,
  ratios/times, and transformed encodings of harmless
  text still pass. 2 new tests (suite now 487, all
  passing in 672.1s). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), governed/quarantine/summary
  outputs byte-identical. README updated (deidentification
  line, test count 485 -> 487). Next gap: value scan is
  still pattern-only (other keyboard layouts, e.g. Halmak
  transforms, do not match); single-digit trailing-year
  semantics still an open call; CI workflow still blocked
  on the GitHub App workflows permission and licence
  choice still Preet's call (both Dec 15 3:05 AM).

  Dec 15, 2026 3:05 PM run: quality-gate hardening
  instead of another identifier transform. Probe first
  confirmed real holes in validate_record: claim_amount
  "nan"/"inf" governed (NaN is not <= 0, so the positive-
  amount check passed it; a governed NaN/inf poisons
  downstream sums and JSON), True governed as 1.0, and a
  non-string service_date (e.g. int 20260101 from a JSON
  feed) raised TypeError out of strptime, crashing the
  whole run instead of quarantining the one record. Fix:
  amounts must be finite and non-bool (math.isfinite);
  date parsing also catches TypeError -> unparseable_date.
  2 new tests (suite now 489, all passing in 658.5s; first
  suite attempt was cut by a runtime restart at ~6 min
  with no result, re-run in full). Demo re-verified:
  10,000 in -> 1,589 governed / 8,411 quarantined,
  reasons unchanged (3,557 / 3,198 / 1,646 / 10),
  governed/quarantine/summary outputs byte-identical.
  README updated (quality line, test count 487 -> 489).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Halmak transforms, do not
  match); single-digit trailing-year semantics still an
  open call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still Preet's
  call (both Dec 15 3:05 AM).

  Dec 15, 2026 9:05 PM run: quality-gate hardening
  continued. Probe first confirmed member_id type holes:
  an int/list/dict/bytes member_id (routine from JSON
  feeds) crashed the whole run with AttributeError in
  hash_member_id, a whitespace-only ID governed under a
  hash of spaces, and a non-dict row (None/list) crashed
  validate_record. Fix: an int ID governs, hashed as its
  decimal string form so 123 and "123" dedupe together;
  blank or bool/float/list/dict/bytes IDs and non-dict
  rows quarantine as missing_required_field;
  hash_member_id raises ValueError (fail closed) on
  unusable types; the quarantine CSV export (both modes)
  writes such rows with a blank member_hash instead of
  crashing. 2 new tests (suite now 491, all passing in
  672.8s; first suite attempt was cut by a runtime
  restart, re-run in full). Demo re-verified: 10,000 in
  -> 1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10),
  governed/quarantine/summary outputs byte-identical.
  README updated (quality line, test count 489 -> 491).
  Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g. Halmak
  transforms, do not match); single-digit trailing-year
  semantics still an open call; CI workflow still blocked
  on the GitHub App workflows permission and licence
  choice still Preet's call (both Dec 15 3:05 AM).

  Dec 16, 2026 3:05 AM run: diagnosis-code gate
  (safe_diagnosis_code in deidentification.py, wired into
  quality.validate_record and both CSV writers). Probe
  first confirmed diagnosis_code — the one free-text-ish
  field governed output keeps — governed verbatim even
  when it carried an SSN ("SSN 123-45-6789"), an email, or
  a phone, and non-string codes (dict/list/bool) governed
  too; the quarantine CSV, claimed share-safe in every
  export mode, exported the same values raw. Fix: an
  identifier-shaped or unusable (bool/list/dict/bytes/
  float) code quarantines as deidentification_failed,
  checked before dedupe so an identical repeat
  quarantines with the same reason; an int code governs
  as its decimal string form, missing/None/empty as "";
  write_governed_csv and write_quarantine_csv blank an
  unsafe code even in hand-built records that bypassed
  the gates. 2 new tests (suite now 493, all passing in
  654.5s). Demo re-verified: 10,000 in -> 1,589 governed /
  8,411 quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), governed/quarantine/summary outputs
  byte-identical; demo runtime 3.64s (up from ~0.6s —
  the per-record identifier scan of diagnosis_code).
  README updated (quality line, test count 491 -> 493).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Halmak transforms, do not
  match); single-digit trailing-year semantics still an
  open call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still Preet's
  call (both Dec 15 3:05 AM).
  PUSH BLOCKED Dec 16, 2026 3:05 AM run: three
  push-files attempts each died in a service restart;
  remote head verified unchanged after each
  (61e1376, suite 491). The verified suite-493 change
  is local only; the next run should re-push these
  files (deidentification/quality/io/__init__, tests,
  README, PLAN) before or with its own block.
  Dec 16, 2026 9:05 AM run: re-push of the suite-493
  change. Remote head re-verified at 61e1376 (suite
  491); local-vs-remote blob comparison showed exactly
  the 7 expected files differ, all other tracked files
  identical. Diagnosis-gate tests re-run locally (2/2
  passing) and demo re-verified (10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged,
  runtime 3.74s) before pushing.

  Dec 16, 2026 3:05 PM run: Halmak-layout value scan
  (_halmak_variants in deidentification.py, wired into
  _decoded_variants seeds, decoded-text combinations, and
  the base64/hex decode sources, mirroring Norman).
  Halmak rows verified against two published sources
  (thetypingcat.com layout page; kaievns/halmak Karabiner
  mapping) before coding. Probe first confirmed
  Halmak-transformed identifiers governed undetected in
  both directions: URL
  (".zzjh:yypf-vouguvkrmspjorkdb,ycuhuz"), word-form
  email ("asgr ndz ndr sz rmspjor ndz vdp"), MAC
  ("ss:vv:nn:rr:tt:11"), reversed layout, base64/hex of
  the Halmak word-form email, and a Halmak transform
  applied to the hex token after encoding; an SSN is
  unchanged by Halmak (digits and "-" stay) and already
  matched. Fix: both layout mappings scan as seeds; the
  layouts permute the same character set, so each
  direction is the other's exact inverse on lowercase
  text including hex tokens; a Halmak transform after
  base64 encoding is lossy ("Y" stays put while "y"
  moves to ";") and is not claimed. Module docstring's
  not-claimed example moved from Halmak to Engram.
  2 new tests (suite now 495, all passing in 670.8s).
  Demo re-verified same run (10,000 in -> 1,589 governed,
  8,411 quarantined, reasons unchanged 3,557 / 3,198 /
  1,646 / 10; runtime 3.91s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv and audit.jsonl identical ignoring the
  timestamp column; zero SSN-shaped and zero
  email-shaped strings in all outputs). README updated
  (Halmak clause, test count 493 -> 495).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Engram transforms, do not
  match); single-digit trailing-year semantics still an
  open call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still Preet's
  call (both Dec 15 3:05 AM).

  Dec 16, 2026 9:05 PM run: config fail-closed hardening
  (validate_config in config.py) instead of another
  identifier transform. Probe first confirmed two holes:
  a typo'd key ("governed_export_mod" = "safe_harbor",
  "safe_harbor_value_scann", "log_phii") validated clean
  and is_secure returned True, so the pipeline silently
  ran standard mode while the caller believed Safe
  Harbor export and its value scan were on; and a
  non-dict config (None/"secure"/42/[]) crashed with
  AttributeError out of .get instead of refusing. Fix:
  validate_config refuses any unknown key by name and
  returns one clear problem for a non-dict config, so
  run_pipeline raises its usual ValueError refusal;
  config=None at the pipeline entry point still means
  secure defaults, unchanged. 2 new tests (suite now
  497, all passing in 648.0s). Demo re-verified:
  10,000 in -> 1,589 governed / 8,411 quarantined,
  reasons unchanged (3,557 / 3,198 / 1,646 / 10),
  runtime 3.63s, governed/quarantine/summary outputs
  byte-identical, zero SSN-shaped strings in outputs.
  README updated (config line, test count 495 -> 497).
  Next gap: claim_amount as a huge int (10**400) raises
  OverflowError out of float() in validate_record
  instead of quarantining as invalid_amount (probed
  this run, not yet fixed); value scan is still
  pattern-only (other keyboard layouts, e.g. Engram
  transforms, do not match); single-digit trailing-year
  semantics still an open call; CI workflow still
  blocked on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15
  3:05 AM).

  Dec 17, 2026 3:05 AM run: huge-amount overflow
  hardening (validate_record in quality.py). Probe
  first confirmed claim_amount as a huge int
  (10**400, either sign) or Fraction raised
  OverflowError out of float() and crashed
  run_pipeline, while "1e400"/Decimal overflow
  already quarantined as invalid_amount via inf.
  Fix: OverflowError joins ValueError/TypeError in
  the amount gate, so an unrepresentable amount
  quarantines as invalid_amount and the run
  continues. 2 new tests (suite now 499, all
  passing in 652.9s). Demo re-verified: 10,000 in
  -> 1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10), runtime
  3.67s, governed/quarantine/summary outputs
  byte-identical, zero SSN-shaped strings in
  outputs. README updated (quality line, test
  count 497 -> 499). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g.
  Engram transforms, do not match); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

  Dec 17, 2026 9:05 AM run: Engram-layout value scan
  (_engram_variants in deidentification.py, wired into
  _decoded_variants seeds, decoded-text combinations, and
  the base64/hex decode sources, mirroring Halmak).
  Original Engram v2.0 (2021) rows verified against two
  published sources (binarybottle/engram-2021 layout
  diagram; sunaku.github.io Engram 2.0 page) before
  coding; the 2025 Engram-en rebuild is a different
  layout and is not claimed. Probe first confirmed
  Engram-transformed identifiers governed undetected in
  both directions: URL
  (".''vi:pprg]jsd?djfoxcrvsofwu,pkdid'"), word-form
  email ("hc?o ew' ewo c' oxcrvso ew' jwr"), "@" email,
  MAC ("cc:--:jj:ee:oo:aa"), SSN ("123]45]6789",
  "123b45b6789"), reversed layout, base64/hex-of-layout,
  and a layout transform applied to a hex token after
  encoding; a layout transform after base64 encoding is
  lossy ("B" stays put while "b" moves to "-") and is not
  claimed. Engram does not permute the QWERTY character
  set ("@" is a base key; QWERTY-only "`", "=", "\\", ";"
  vs Engram-only '"', "#", "@", "?"), so two extra tables
  keep the other layout's only-characters untouched,
  mirroring the AZERTY colon variant. First full-suite
  run caught one manufactured hit: an Engram variant of
  decoded gibberish ("hTk-B::") carved a "B::" IPv6
  candidate out of a hyphenated run; the IPv6 candidate
  lookarounds now exclude hyphen adjacency, like the
  SSN/IPv4/MAC anti-carving lookarounds, with all claimed
  IPv6 forms re-verified. Also fixed the stale
  find_identifier_values docstring (still named Halmak as
  not matching). 2 new tests (suite now 501, all passing
  in 672.8s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 3.90s,
  governed/quarantine/summary outputs byte-identical,
  zero SSN-shaped strings in outputs. README updated
  (Engram clause, test count 499 -> 501). Next gap: value
  scan is still pattern-only (other keyboard layouts,
  e.g. Graphite or the 2025 Engram-en rebuild, do not
  match); single-digit trailing-year semantics still an
  open call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still Preet's
  call (both Dec 15 3:05 AM).

  Dec 17, 2026 3:05 PM run: canonical service_date
  at the quality gate (validate_record in quality.py;
  dedupe-key release in pipeline.py). Probe first
  confirmed direct-API records bypassing the CSV
  reader's normalization governed with an unpadded
  service_date verbatim ("2026-3-15"), and the same
  claim written padded and unpadded deduped
  separately, so both governed. Fix: the gate
  canonicalizes the parsed date once (manual
  zero-padding, since strftime("%Y") does not pad
  years below 1000 -- "0112-3-5" governs as
  "0112-03-05") and the dedupe key, governed record,
  and Safe Harbor key release all use the canonical
  form, so an identical unpadded Safe Harbor failure
  repeat still quarantines as
  deidentification_failed, not duplicate. 2 new
  tests (suite now 503, all passing in 665.2s).
  Demo re-verified: 10,000 in -> 1,589 governed /
  8,411 quarantined, reasons unchanged (3,557 /
  3,198 / 1,646 / 10), runtime 4.07s,
  governed/quarantine/summary outputs
  byte-identical, zero SSN-shaped strings in
  outputs. README updated (quality line, test
  count 501 -> 503). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g.
  Graphite or the 2025 Engram-en rebuild, do not
  match); single-digit trailing-year semantics still
  an open call; CI workflow still blocked on the
  GitHub App workflows permission and licence choice
  still Preet's call (both Dec 15 3:05 AM).

  Dec 17, 2026 9:05 PM run: Graphite-layout value
  scan (deidentification.py). Rows verified against
  the rdavison/graphite-layout repo ASCII diagram and
  the xkeyboard-config Graphite variant before coding.
  Probe first confirmed Graphite-transformed identifiers
  governed undetected in both directions: URL
  ("yzzjr://p'[meokom-dxnpjed-uwg/coroz"), word-form
  email ("hnkd tuz tud nz dxnpjed tuz mup"), MAC
  ("nn:vv:mm:tt:dd:11"), IPv4 ("192-168-1-1"), and
  reversed layout; "@" email and SSN forms were already
  caught by existing patterns. Graphite permutes the
  same character set as QWERTY, so two tables suffice,
  mirroring Halmak; reversed, base64/hex-of-layout, and
  layout-after-hex forms unfold, layout-after-base64 is
  lossy ("Y" stays put while "y" moves to "'") and is
  not claimed. 2 new tests (suite now 505, all passing
  in 651.8s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 4.04s,
  governed/quarantine/summary outputs byte-identical,
  zero SSN-shaped strings in outputs. README updated
  (Graphite clause, test count 503 -> 505). Next gap:
  value scan is still pattern-only (other keyboard
  layouts, e.g. the 2025 Engram-en rebuild, do not
  match); single-digit trailing-year semantics still an
  open call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still Preet's
  call (both Dec 15 3:05 AM).


  Dec 18, 2026 3:05 AM run: tamper-evident audit trail
  (hash chain in audit.py). Probe first confirmed an
  edited audit entry (action and member_hash rewritten)
  read back clean through entries() and summary() --
  the trail had no integrity check at all. Fix: every
  entry now carries prev_hash and entry_hash (SHA-256
  over canonical JSON, genesis prev_hash for the first
  entry); AuditLog.verify_chain() returns valid /
  entries / broken_at and reports the first edited,
  deleted, or reordered entry; pre-chain legacy entries
  are accepted only as a prefix and chain forward from
  their digest, so tampering with them after chaining
  is detected; appending to a corrupt trail (last line
  not a JSON object) is refused. Append stays O(1) in
  trail size via a tail read (10,000 writes in 1.29s
  probed). Documented as tamper-evidence, not
  tamper-proofing. 2 new tests (suite now 507, all
  passing in 656.9s). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10), runtime
  5.27s (up from 4.04s -- per-entry chaining),
  governed/quarantine/summary outputs byte-identical,
  demo audit chain valid over 10,000 entries, zero
  SSN-shaped strings in outputs. README updated
  (audit line, test count 505 -> 507). Next gap:
  value scan is still pattern-only (other keyboard
  layouts, e.g. the 2025 Engram-en rebuild, do not
  match); single-digit trailing-year semantics still
  an open call; CI workflow still blocked on the
  GitHub App workflows permission and licence choice
  still Preet's call (both Dec 15 3:05 AM).

  Dec 18, 2026 9:05 AM run: canonical member ID at
  the hash (hash_member_id in deidentification.py).
  Probe first confirmed a direct-API record bypassing
  the CSV reader's value trimming governed under a
  different member hash when its ID was padded
  (" M1 " vs "M1"), so the same claim governed twice
  instead of deduping; hash_member_id("") and
  hash_member_id("   ") also hashed an empty identity
  instead of failing closed. Fix: string IDs are
  stripped before hashing (interior whitespace stays
  part of the ID), blank IDs raise ValueError like
  every other unusable identity, and the quarantine
  export now writes a blank member_hash for a
  spaces-only ID instead of a hash of spaces. 2 new
  tests (suite now 509, all passing in 653.9s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 5.50s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain valid over 10,000 entries, zero
  SSN-shaped strings and zero raw member IDs in
  outputs. README updated (member-ID line, test count
  507 -> 509). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g. the 2025
  Engram-en rebuild, do not match); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App workflows
  permission and licence choice still Preet's call
  (both Dec 15 3:05 AM).

  Dec 18, 2026 3:05 PM run: present-but-falsy
  required fields (validate_record in quality.py).
  Probe first confirmed member_id 0 quarantined as
  missing_required_field while "0" governed (falsy
  missing-field check), so the same claim's fate
  depended on the feed's JSON typing, and
  claim_amount 0/False and service_date 0/False
  were mislabelled missing instead of
  invalid_amount / unparseable_date. Fix: missing
  means absent, None, or "" only; present-but-falsy
  values reach their own gate -- member_id 0
  governs and dedupes with "0" like 123/"123",
  zero/False amounts quarantine as invalid_amount,
  zero/False dates as unparseable_date. 2 new tests
  (suite now 511, all passing in 654.7s; the bool-
  amount test now covers False as invalid_amount).
  Demo re-verified: 10,000 in -> 1,589 governed /
  8,411 quarantined, reasons unchanged (3,557 /
  3,198 / 1,646 / 10), runtime 5.54s,
  governed/quarantine/summary outputs
  byte-identical, demo audit chain valid over
  10,000 entries, zero SSN-shaped strings and zero
  raw member IDs in outputs. README updated
  (quality line, test count 509 -> 511). Next gap:
  value scan is still pattern-only (other keyboard
  layouts, e.g. the 2025 Engram-en rebuild, do not
  match); single-digit trailing-year semantics
  still an open call; CI workflow still blocked on
  the GitHub App workflows permission and licence
  choice still Preet's call (both Dec 15 3:05 AM).


  Dec 18, 2026 9:05 PM run: padded direct-API fields
  (validate_record in quality.py, safe_diagnosis_code
  in deidentification.py). Probe first confirmed a
  padded service_date (" 2026-03-15 ") quarantined as
  unparseable_date while the CSV reader trims every
  value and member_id/claim_amount already tolerate
  padding, so the same claim governed from CSV and
  quarantined from a padding feed; a padded
  diagnosis_code governed verbatim (" E11.9" plus
  newline) and a spaces-only code governed as three
  spaces instead of the empty code. Fix: the date is
  trimmed before parsing (spaces-only still
  unparseable_date) and dedupes with its unpadded
  form; the diagnosis code is trimmed (interior
  whitespace kept, spaces-only becomes "", a padded
  identifier-shaped code still quarantines). 2 new
  tests (suite now 513, all passing in 661.3s).
  Demo re-verified: 10,000 in -> 1,589 governed /
  8,411 quarantined, reasons unchanged (3,557 /
  3,198 / 1,646 / 10), runtime 5.86s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain valid over 10,000 entries, zero
  SSN-shaped strings and zero raw member IDs in
  outputs. README updated (quality/diagnosis lines,
  test count 511 -> 513). Next gap: value scan is
  still pattern-only (other keyboard layouts, e.g.
  the 2025 Engram-en rebuild, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

  Dec 19, 2026 3:05 AM run: blank Safe Harbor optional
  fields (safe_harbor_record in deidentification.py,
  _quarantine_safe_harbor_extras in io.py). Probe first
  confirmed a spaces-only ZIP/age/admission-date/dob
  quarantined the whole claim as
  deidentification_failed on the direct API, while the
  CSV reader trims values so the same claim governed
  with the field omitted; a padded state governed
  verbatim (" MA ") and a spaces-only state governed
  as spaces; and a falsy non-blank ZIP (0/False)
  passed through ungeneralized behind a truthiness
  gate. Fix: whitespace-only optional fields are
  blank and omitted everywhere (governed record,
  direct safe_harbor_record, quarantine safe_harbor
  export, where a blank raw date now falls back to
  its already-generalized year), state is trimmed,
  and ZIP generalization no longer has a truthiness
  gate so 0/False fails closed like any bad ZIP.
  2 new tests (suite now 515, all passing in 646.0s).
  Demo re-verified: 10,000 in -> 1,589 governed /
  8,411 quarantined, reasons unchanged (3,557 /
  3,198 / 1,646 / 10), runtime 5.33s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain valid over 10,000 entries, zero
  SSN-shaped strings and zero raw member IDs in
  outputs. README updated (safe_harbor line, test
  count 513 -> 515). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g. the 2025
  Engram-en rebuild, do not match); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App workflows
  permission and licence choice still Preet's call
  (both Dec 15 3:05 AM).

  Dec 19, 2026 9:05 AM run: first landed the pending
  Dec 19 3:05 AM blank Safe Harbor push (commit 3f4abf8,
  verified HEAD moved from 3028ec9), then Engram-en
  (2025 rebuild) layout forms in the identifier value
  scan (_engram_en_variants in deidentification.py; rows
  byou'"dngvq#@ / hiae,.trscz / kjxw-?mlfp, punctuation
  in the centre columns like Engram v2.0, same
  only-character keep tables). Probe first confirmed an
  Engram-en word-form email and MAC in either direction
  and an Engram-en->QWERTY URL matched nothing; now URL,
  word-form and "@" email, MAC, SSN, reversed layout,
  base64/hex-of-layout, and an Engram-en transform after
  hex encoding all match (base64-after-transform lossy,
  not claimed). 2 new tests (suite now 517, all passing
  in 676.5s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 5.57s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain valid over 10,000 entries, zero
  SSN-shaped strings and zero raw member IDs in outputs.
  README updated (Engram-en line, test count 515 -> 517).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Canary, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still Preet's
  call (both Dec 15 3:05 AM).


  Dec 19, 2026 3:05 PM run: Canary layout forms in the
  identifier value scan (_canary_variants in
  deidentification.py; standard row-staggered Canary,
  angle-mod bottom row, rows wlypkzxou;[]\ / crstbfneia' /
  jvdgqmh/,. -- same character set as QWERTY, so both
  directions are exact inverses on lowercase/hex text).
  Probe first confirmed a Canary word-form email and MAC in
  either direction, a Canary URL in either direction, the
  inverse-direction IPv4 ("192/168/1/1"), and a Canary
  transform after hex encoding all matched nothing; now
  URL, word-form email, MAC, IPv4, reversed layout,
  base64/hex-of-layout, and a Canary transform after hex
  encoding all match (base64-after-transform lossy, not
  claimed). 2 new tests (suite now 519, all passing in
  654.6s). Demo re-verified: 10,000 in -> 1,589 governed /
  8,411 quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 5.68s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain valid over 10,000 entries, zero
  SSN-shaped strings and zero raw member IDs in outputs.
  README updated (Canary line, test count 517 -> 519).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. APT, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still Preet's
  call (both Dec 15 3:05 AM).

  Dec 19, 2026 9:05 PM run: APT layout forms in the
  identifier value scan (_apt_variants in
  deidentification.py; APT v3, official angle-mod form,
  rows wgdfbqluoy[]\ / rsthkjneai; / cmpvxz,.'/ -- same
  character set as QWERTY, so both directions are exact
  inverses on lowercase/hex text). Probe first confirmed
  an APT word-form email and MAC in either direction, an
  APT URL in either direction, the forward-direction
  IPv4 ("192'168'1'1"), and an APT transform after hex
  encoding all matched nothing (the inverse IPv4 comma
  form already matched via Canary); now URL, word-form
  email, MAC, IPv4, reversed layout, base64/hex-of-layout,
  and an APT transform after hex encoding all match
  (base64-after-transform lossy, not claimed). 2 new
  tests (suite now 521, all passing in 650.1s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 / 1,646 /
  10), runtime 5.78s, governed/quarantine/summary outputs
  byte-identical, demo audit chain valid over 10,000
  entries, zero SSN-shaped strings and zero raw member
  IDs in outputs. README updated (APT line, test count
  519 -> 521). Next gap: value scan is still pattern-only
  (other keyboard layouts, e.g. Colemak-DH, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still Preet's
  call (both Dec 15 3:05 AM).


  Dec 20, 2026 3:05 AM run: Colemak-DH layout forms in
  the identifier value scan (_colemak_dh_variants in
  deidentification.py; unified Colemak-DH, ANSI angle-mod
  bottom row, rows qwfpbjluy;[]\ / arstgmneio' /
  xcdvzkh,./ -- same character set as QWERTY, so both
  directions are exact inverses on lowercase/hex text).
  Probe first confirmed a Colemak-DH word-form email and
  MAC in either direction, a Colemak-DH URL in either
  direction, the reversed URL, and base64/hex-of-layout
  and the inverse-direction layout-after-hex forms all
  matched nothing (the forward layout-after-hex form
  already matched via Colemak overlap; digits, "-",
  and "." stay put, so SSN/IPv4 forms are already
  plain); now URL, word-form email, MAC, reversed
  layout, base64/hex-of-layout, and a Colemak-DH
  transform after hex encoding all match
  (base64-after-transform lossy, not claimed). 2 new
  tests (suite now 523, all passing in 657.1s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 5.87s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain valid over 10,000 entries, zero
  SSN-shaped strings and zero raw member IDs in
  outputs. README updated (Colemak-DH line, test count
  521 -> 523). Note: remote HEAD was still the Dec 19
  Canary commit (519 tests) at run start, so the
  Dec 19 9:05 PM APT change had not landed remotely;
  this run's push of APT + Colemak-DH together was
  attempted twice and did not land (service restart
  during dispatch both times, remote HEAD unchanged
  at 9f63648) -- pending, paths file at
  ../.colemak-dh-paths.bin, next run lands it first.
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Neo, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).


  Dec 20, 2026 9:05 AM run: Neo layout forms in the
  identifier value scan (_neo_variants in
  deidentification.py; Neo 2 letter rows xvlcwkhgfqß /
  uiaeosnrtdy / üöäpzbm,.j aligned to ANSI QWERTY key
  positions, "]" and "\\" stay). Probe first confirmed a
  Neo URL, word-form email, and MAC in the QWERTY->Neo
  direction, word-form email and MAC in the Neo->QWERTY
  direction, the reversed URL, base64/hex-of-layout in
  both directions, a Neo transform after hex encoding in
  either direction, and a QWERTY->Neo transform after
  base64 encoding all matched nothing; all match now.
  The Neo->QWERTY direction is lossy where the plain
  text contains ";", "'", "[", or "/" (each stays put
  while "d", "y", "ß", "j" land on it), so a Neo->QWERTY
  URL and a Neo->QWERTY transform after base64 encoding
  are not claimed; digits, "-", and "." stay put, so
  SSN/IPv4 forms are already plain. 2 new tests (suite
  now 525, all passing in 650.2s). Demo re-verified:
  10,000 in -> 1,589 governed / 8,411 quarantined,
  reasons unchanged (3,557 / 3,198 / 1,646 / 10),
  runtime 5.93s, governed/quarantine/summary outputs
  byte-identical, demo audit chain valid over 10,000
  entries, zero SSN-shaped strings and zero raw member
  IDs in outputs. README updated (Neo line, test count
  523 -> 525). This run pushes APT + Colemak-DH + Neo
  together (remote HEAD was still the Dec 19 Canary
  commit 9f63648, 519 tests, at run start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts do not match); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App workflows
  permission and licence choice still Preet's call
  (both Dec 15 3:05 AM).

  Dec 20, 2026 3:05 PM run: Sturdy layout forms in the
  identifier value scan (_sturdy_variants in
  deidentification.py; Sturdy rows vmlcpxfouj /
  strdy.naei/ / kqgwzbh';, -- angle-mod bottom row,
  "." on the home row). Probe first confirmed a Sturdy
  URL, word-form email, and MAC in either direction,
  the reversed URL, base64/hex-of-layout in both
  directions, and a Sturdy transform after hex encoding
  in either direction all matched nothing; all match
  now. A Sturdy transform after base64 encoding is
  lossy ("H" stays put while "h" moves to "."), so that
  form is not claimed; digits, "-", and ":" stay put,
  so SSN/IPv4 forms are already plain. Also fixed the
  module/find_identifier_values docstrings, which still
  listed Neo as an unmatched layout after the 9:05 AM
  run. 2 new tests (suite now 527, all passing in
  655.4s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 6.22s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries, zero SSN-shaped strings in outputs. README
  updated (Sturdy line, test count 525 -> 527). This
  run pushes Sturdy (remote HEAD was the Dec 20 9:05 AM
  Neo commit e8558aa, 525 tests, at run start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. BÉPO, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

  Dec 20, 2026 9:05 PM run: BÉPO layout forms in the
  identifier value scan (_bepo_variants in
  deidentification.py; BÉPO rows bépoè^vdljzwç /
  auie,ctsrnm / àyx.k'qghf with the symbol number row
  $"«»()@+-/*=% aligned to ANSI QWERTY positions,
  AZERTY-style inverse-plain and restore tables).
  Probe first confirmed a BÉPO URL, word-form email,
  and MAC in either direction, "@" email in the
  BÉPO->QWERTY direction, SSN, phone, and IPv4 in the
  QWERTY->BÉPO direction, the reversed URL,
  base64/hex-of-layout in both directions, and a BÉPO
  transform after hex encoding in either direction
  all matched nothing; all match now. A BÉPO
  transform after base64 encoding is lossy ("Y"/"V"
  stay put going forward, "Z" in reverse) and
  BÉPO->QWERTY digit forms are ambiguous where a
  hyphen lands as "8", so those forms are not claimed.
  2 new tests (suite now 529, all passing in
  658.4s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 6.30s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries, zero SSN-shaped strings in outputs. README
  updated (BÉPO line, test count 527 -> 529). This
  run pushes BÉPO (remote HEAD was the Dec 20 3:05 PM
  Sturdy commit dae57827, 527 tests, at run start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. QGMLWY, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).


  Dec 21, 2026 3:05 AM run: QGMLWY layout forms in the
  identifier value scan (_qgmlwy_variants in
  deidentification.py; Carpalx QGMLWY rows qgmlwyfub; /
  dstnriaeoh' / zxcvjkp,./ -- ZXCV shortcuts preserved,
  same character set as QWERTY, so both directions are
  exact inverses on lowercase/hex text). Probe first
  confirmed a QGMLWY URL, word-form email, and MAC in
  either direction, the reversed URL, base64/hex-of-layout
  in both directions, and a QGMLWY transform after hex
  encoding in either direction all matched nothing; all
  match now. A QGMLWY transform after base64 encoding is
  lossy ("P" stays put while "p" moves to ";"), so that
  form is not claimed; digits, "-", and "." stay put, so
  SSN/IPv4 forms are already plain. 2 new tests (suite
  now 531, all passing in 670.3s). Demo re-verified:
  10,000 in -> 1,589 governed / 8,411 quarantined,
  reasons unchanged (3,557 / 3,198 / 1,646 / 10),
  runtime 6.43s, governed/quarantine/summary outputs
  byte-identical, demo audit chain prev-links valid over
  10,000 entries, zero SSN-shaped strings in outputs.
  README updated (QGMLWY line, test count 529 -> 531).
  Push of QGMLWY attempted twice Dec 21 3:05 AM run and
  did not land (service restart during dispatch both
  times, remote HEAD unchanged at the Dec 20 9:05 PM
  BÉPO commit 2f40e5f, 529 tests) -- pending, paths file
  at ../hipaa-push-paths-2026-12-21-0305-nul.txt, next
  run lands it first.
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. QFMLWY, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

  Dec 21, 2026 9:05 AM run: QFMLWY layout forms in the
  identifier value scan (_qfmlwy_variants in
  deidentification.py; Carpalx QFMLWY rows qfmlwyuobj /
  dstnriaeh;' / zvgcxpk,./ -- only letter keys move,
  digits and punctuation stay, so "@" email, SSN, and
  IPv4 forms stay plain-shaped and already match).
  Probe first confirmed a QFMLWY URL, word-form email,
  and MAC in either direction, the reversed URL,
  base64/hex-of-layout in both directions, and a QFMLWY
  transform after base64 or hex encoding in either
  direction all matched nothing; all match now (only
  letters move, so uppercase maps to uppercase and the
  transform is reversible on encoded tokens, unlike
  QGMLWY-after-base64). 2 new tests (suite now 533, all
  passing in 658.2s). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 6.45s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries, zero SSN-shaped strings in outputs. README
  updated (QFMLWY line, test count 531 -> 533). This
  run pushes QGMLWY + QFMLWY together (remote HEAD was
  the Dec 20 9:05 PM BÉPO commit 2f40e5f, 529 tests, at
  run start; the Dec 21 3:05 AM QGMLWY push and one
  retry this run did not land -- service restart during
  dispatch).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. QGMLWB, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

  Dec 21, 2026 3:05 PM run: QGMLWB layout forms in the
  identifier value scan (_qgmlwb_variants in
  deidentification.py; Carpalx QGMLWB rows qgmlwbyuv; /
  dstnriaeoh' / zxcfjkp,./ -- the Colemak-like full
  optimization, ";" on the "p" key). Probe first
  confirmed the QGMLWB word-form email, reverse MAC,
  base64/hex-of-layout, and reverse transform-after-hex
  forms matched nothing (a few forms already matched
  through QGMLWY, which shares QGMLWB's home row); all
  match now. A QGMLWB transform after base64 encoding
  is lossy ("P" stays put while "p" moves to ";"), so
  that form is not claimed; digits, "-", and "." stay
  put, so SSN/IPv4 forms are already plain. 2 new tests
  (suite now 535, all passing in 673.6s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 6.50s, governed/quarantine/
  summary outputs byte-identical, demo audit chain
  prev-links valid over 10,000 entries, zero SSN-shaped
  strings in outputs. README updated (QGMLWB line, test
  count 533 -> 535). This run pushes QGMLWB (remote
  HEAD was the Dec 21 9:05 AM QGMLWY + QFMLWY commit
  1b6cbc9, 533 tests, at run start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. MTGAP, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

  Dec 21, 2026 9:05 PM run: MTGAP layout forms in the
  identifier value scan (_mtgap_variants in
  deidentification.py; Michael Dickens's MTGAP rows
  ypoujkdlcw / inea,mhtsr' / qz/.:bfgvx -- punctuation
  optimized too, "," on "g", "/" on "c", "." on "v",
  ":" on "b", ";" only as shift of the comma key).
  Probe first confirmed the MTGAP URL, word-form email,
  reverse MAC, reversed URL, base64/hex-of-layout, and
  transform-after-hex forms matched nothing; all match
  now (URL forward via a second inverse-plain table
  with ":" dropped, since a plain ":" stays put going
  forward while the inverse sends it to "b"). An MTGAP
  transform after base64 encoding is lossy ("G" stays
  put while "g" moves to ","), and the QWERTY->MTGAP
  MAC form is ambiguous (":" is both separator and the
  image of "b"), so those forms are not claimed; SSN
  digits and "-" stay put, so SSN forms are already
  plain. The new mapping also manufactured a bare
  "::" IPv6 hit from hex "bb" (quarantining an
  ordinary member hash under the value scan), so
  _contains_ipv6 now ignores hex-less candidates --
  bare "::" carries no identifier; "::1" and
  compressed forms with hex still match. 2 new tests
  (suite now 537, all passing in 657.3s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 6.80s, governed/quarantine/
  summary outputs byte-identical, demo audit chain
  prev-links valid over 10,000 entries, zero SSN-shaped
  strings in outputs. README updated (MTGAP line, test
  count 535 -> 537). This run pushes MTGAP (remote
  HEAD was the Dec 21 3:05 PM QGMLWB commit 38e90a2,
  535 tests, at run start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. BEAKL, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

  Dec 22, 2026 3:05 AM run: BEAKL layout forms in the
  identifier value scan (_beakl_variants in
  deidentification.py; BEAKL 15 rows qhouxgcrfz /
  yiea.dstnb; / j/,k'wmlpv -- vowels left, consonants
  right, punctuation on letter keys too, "." on "g",
  ";" on "'", "/" on "x", "," on "c", "'" on "b").
  Probe first confirmed the BEAKL URL, word-form email,
  and MAC in either direction, reversed URL,
  base64-of-layout, hex-of-layout forward, and
  transform-after-hex forms matched nothing (hex-of-
  layout inverse already matched through another
  layout's overlap); all match now. A BEAKL transform
  after base64 encoding is lossy ("G" stays put while
  "g" moves to "."), so that form is not claimed; SSN
  digits and "-" stay put, so SSN forms are already
  plain. 2 new tests (suite now 539, all passing in
  650.4s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 6.91s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries, zero SSN-shaped strings in outputs. README
  updated (BEAKL line, test count 537 -> 539). This
  run pushes BEAKL (remote HEAD was the Dec 21 9:05 PM
  MTGAP commit bf4f7c2, 537 tests, at run start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Capewell, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).


  Dec 22, 2026 9:05 AM run: Capewell layout forms in
  the identifier value scan (_capewell_variants in
  deidentification.py; Michael Capewell's evolved
  Capewell 0.9.3 rows .ywdfjpluq/= / aersgbtnio- /
  xzcv;kmh,' with "[" / "]" on the number row, ZXCV
  shortcuts kept near their QWERTY spots). Probe first
  confirmed the Capewell URL, word-form email, MAC, and
  SSN in either direction, reversed URL,
  base64-of-layout, hex-of-layout, and
  transform-after-hex forms matched nothing; all match
  now. A Capewell transform after base64 encoding is
  lossy ("Q" stays put while "q" moves to "."), so that
  form is not claimed; SSN digits stay put but "-"
  moves, so transformed SSNs land with "[" or "'"
  separators and a mapping restores them. 2 new tests
  (suite now 541, all passing in 670.4s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 6.95s, governed/quarantine/
  summary outputs byte-identical, demo audit chain
  prev-links valid over 10,000 entries, zero SSN-shaped
  strings in outputs. README updated (Capewell line,
  test count 539 -> 541). This run pushes Capewell
  (remote HEAD was the Dec 22 3:05 AM BEAKL commit
  d9169bf, 539 tests, at run start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Arensito, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).


  Dec 22, 2026 3:05 PM run: Arensito layout forms in
  the identifier value scan (_arensito_variants in
  deidentification.py; Håkon Hallingstad's Arensito,
  named for its home row, ANSI adaptation rows
  ql,p;/fudk / arenbgsito' / zw.hjvcymx). Probe first
  confirmed the Arensito URL, word-form email, and MAC
  in either direction, reversed URL, base64-of-layout,
  hex-of-layout, and transform-after-hex forms matched
  nothing; all match now. An Arensito transform after
  base64 encoding is lossy ("E" stays put while "e"
  moves to ","), so that form is not claimed; SSN
  digits and "-" stay put, so SSN forms are already
  plain. 2 new tests (suite now 543, all passing in
  663.9s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 7.41s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries, zero SSN-shaped strings in outputs. README
  updated (Arensito line, test count 541 -> 543). This
  run pushes Arensito (remote HEAD was the Dec 22
  9:05 AM Capewell commit 9838b2b, 541 tests, at run
  start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Klausler, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

  Dec 22, 2026 9:05 PM run: Klausler layout forms in
  the identifier value scan (_klausler_variants in
  deidentification.py; Peter M. Klausler's Evolved
  layout, a.k.a. K,UYP, rows k,uypwlmfc / oaeidrnths /
  q.';zxvgbj, with "[" / "]" / "\\" left in their
  QWERTY spots and "/" on the remaining home-row key
  so the layouts permute the same character set).
  Probe first confirmed the Klausler URL, word-form
  email, and MAC in either direction, reversed URL,
  base64-of-layout, hex-of-layout, and
  transform-after-hex forms matched nothing; all match
  now. A Klausler transform after base64 encoding is
  lossy ("W" stays put while "w" moves to ","), so
  that form is not claimed; SSN digits and "-" stay
  put, so SSN forms are already plain. 2 new tests
  (suite now 545, all passing in 661.8s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 7.35s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries, zero SSN-shaped strings in outputs. README
  updated (Klausler line, test count 543 -> 545). This
  run pushes Klausler (remote HEAD was the Dec 22
  3:05 PM Arensito commit f1bf973, 543 tests, at run
  start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. ISRT, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

  Dec 23, 2026 3:05 AM run: ISRT layout forms in the
  identifier value scan (_isrt_variants in
  deidentification.py; ISRT, named for its home row,
  ANSI no-angle-mod rows yclmkzfu,' / isrtgpneao; /
  qvwdjbh/.x, with "[" / "]" / "\\" left in their
  QWERTY spots so the layouts permute the same
  character set). Probe first confirmed the ISRT URL,
  word-form email, and MAC in either direction,
  reversed URL, base64-of-layout, hex-of-layout, and
  transform-after-hex forms matched nothing; all match
  now. An ISRT transform after base64 encoding is
  lossy ("O" stays put while "o" moves to ","), so
  that form is not claimed; SSN digits and "-" stay
  put, so SSN forms are already plain. 2 new tests
  (suite now 547, all passing in 653.3s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 7.34s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries, zero SSN-shaped strings in outputs. README
  updated (ISRT line, test count 545 -> 547). Push
  did NOT land this run: three push-files attempts
  were each interrupted by a service restart during
  dispatch, and remote HEAD was verified still the
  Dec 22 9:05 PM Klausler commit 3ee2751 (545 tests)
  after each attempt. The ISRT change is complete
  and verified locally; the next run pushes it
  (together with its own block if it adds one).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Gallium, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

  Dec 23, 2026 9:05 AM run: Gallium layout forms in
  the identifier value scan (_gallium_variants in
  deidentification.py; Gallium v2 / row-staggered form
  by GalileoBlues, rows bldcvjfou, / nrtsgyhaei/ /
  xqmwzkp';. with "[" / "]" / "\\" left in their
  QWERTY spots so the layouts permute the same
  character set). Probe first confirmed the Gallium
  URL, word-form email, and MAC in either direction,
  reversed URL, base64-of-layout, hex-of-layout, and
  transform-after-hex (Gallium->QWERTY direction)
  forms matched nothing; all match now (the
  QWERTY->Gallium transform-after-hex form was already
  caught by an existing variant). A Gallium transform
  after base64 encoding is lossy ("P" stays put while
  "p" moves to ","), so that form is not claimed; SSN
  digits and "-" stay put, so SSN forms are already
  plain. 2 new tests (suite now 549, all passing in
  658.7s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 7.40s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries, zero SSN-shaped strings in outputs. README
  updated (Gallium line, test count 547 -> 549). This
  run pushes ISRT + Gallium together (remote HEAD was
  the Dec 22 9:05 PM Klausler commit 3ee2751, 545
  tests, at run start; the Dec 23 3:05 AM ISRT push
  did not land).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Semimak, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

  Dec 23, 2026 3:05 PM run: Semimak JQ layout forms
  in the identifier value scan (_semimak_jq_variants
  in deidentification.py; Semimak by Semi, JQ variant
  rows flhvz'wuoy / srntkcdeai; / xjbmqpg,./ with
  "[" / "]" / "\\" left in their QWERTY spots so the
  layouts permute the same character set, "'" and ";"
  swapping rows). Probe first confirmed the Semimak
  JQ URL, word-form email, and MAC in either
  direction, reversed URL, base64-of-layout,
  hex-of-layout, and transform-after-hex forms
  matched nothing; all match now. A Semimak JQ
  transform after base64 encoding is lossy ("Y"
  stays put while "y" moves to "'"), so that form is
  not claimed; SSN digits and "-" stay put, so SSN
  forms are already plain. 2 new tests (suite now
  551, all passing in 656.2s). Demo re-verified:
  10,000 in -> 1,589 governed / 8,411 quarantined,
  reasons unchanged (3,557 / 3,198 / 1,646 / 10),
  runtime 7.89s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries, zero SSN-shaped strings in outputs. README
  updated (Semimak JQ line, test count 549 -> 551).
  This run pushes Semimak JQ (remote HEAD was the
  Dec 23 9:05 AM ISRT + Gallium commit ac651876, 549
  tests, at run start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Semimak original / Recurva,
  do not match); single-digit trailing-year semantics
  still an open call; CI workflow still blocked on
  the GitHub App workflows permission and licence
  choice still Preet's call (both Dec 15 3:05 AM).

  Dec 23, 2026 9:05 PM run: Recurva layout forms in
  the identifier value scan (_recurva_variants in
  deidentification.py; Recurva by GalileoBlues, 2023,
  row-staggered rows frdpvqjuoy / sntcb.heai/ /
  zxkgwml;', full stop on the home row, with "[" /
  "]" / "\\" left in their QWERTY spots so the
  layouts permute the same character set). Probe
  first confirmed the Recurva URL, word-form email,
  and MAC in either direction, reversed URL,
  base64-of-layout, hex-of-layout, and
  transform-after-hex forms matched nothing; all
  match now. A Recurva transform after base64
  encoding is lossy ("G" stays put while "g" moves
  to "."), so that form is not claimed; SSN digits
  and "-" stay put, so SSN forms are already plain.
  Also fixed docstring lag: module, _decoded_variants,
  and find_identifier_values docstrings now name the
  Gallium and Semimak JQ forms added in the two prior
  runs (the "another layout, such as Gallium" example
  is now Soul). 2 new tests (suite now 553, all
  passing in 657.6s). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10), runtime
  7.66s, governed/quarantine/summary outputs
  byte-identical, demo audit chain prev-links valid
  over 10,000 entries, zero SSN-shaped strings in
  outputs. README updated (Recurva line, test count
  551 -> 553). This run pushes Recurva (remote HEAD
  was the Dec 23 3:05 PM Semimak JQ commit 034a481,
  551 tests, at run start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Semimak original / Soul, do
  not match); single-digit trailing-year semantics
  still an open call; CI workflow still blocked on
  the GitHub App workflows permission and licence
  choice still Preet's call (both Dec 15 3:05 AM).

  Dec 24, 2026 3:05 AM run: Soul layout forms in the
  identifier value scan (_soul_variants in
  deidentification.py; Soul, formerly Solemak, by
  kennetchaz of the Symmetric Typing Project, rows
  qwldpkmuy; / asrtgfneio' / zxcvjbh,./, with "[" /
  "]" / "\\" left in their QWERTY spots so the
  layouts permute the same character set). Probe
  first confirmed the Soul URL, word-form email, and
  MAC in either direction, reversed URL,
  base64-of-layout, hex-of-layout, and
  transform-after-hex (Soul->QWERTY) forms matched
  nothing (the QWERTY->Soul transform-after-hex form
  was already caught via another layout transform);
  all match now. A Soul transform after base64
  encoding is lossy ("P" stays put while "p" moves
  to ";"), so that form is not claimed; SSN digits
  and "-" stay put, so SSN forms are already plain.
  2 new tests (suite now 555, all passing in
  664.3s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 7.88s,
  governed/quarantine/summary outputs
  byte-identical, demo audit chain prev-links valid
  over 10,000 entries, zero SSN-shaped strings in
  outputs. README updated (Soul line, test count
  553 -> 555). This run pushes Soul (remote HEAD
  was the Dec 23 9:05 PM Recurva commit f804b493,
  553 tests, at run start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Semimak original, do not
  match); single-digit trailing-year semantics
  still an open call; CI workflow still blocked on
  the GitHub App workflows permission and licence
  choice still Preet's call (both Dec 15 3:05 AM).


  Dec 24, 2026 9:05 AM run: Semimak original layout
  forms in the identifier value scan
  (_semimak_variants in deidentification.py; Semimak
  by Semi, released 2021-07-01, rows flhvzqwuoy /
  srntkcdeai; / x'bmjpg,./ with "[" / "]" / "\\"
  left in their QWERTY spots so the layouts permute
  the same character set). It differs from Semimak JQ
  only by the 3-key '/j/q cycle the JQ mod later
  made, so probe first found most canonical forms
  (URL, word-form email, MAC reverse, reversed URL,
  base64/hex-of-layout, transform-after-hex in either
  direction) already caught through the JQ mapping;
  the forward MAC "00:1s:2j:3b:4n:5h" matched
  nothing and matches now, with the full mapping
  seeded like every other layout. A Semimak transform
  after base64 encoding is lossy ("X" stays put while
  "x" moves to "'"), so that form is not claimed; SSN
  digits and "-" stay put, so SSN forms are already
  plain. 2 new tests (suite now 557, all passing in
  669.4s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 8.36s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain valid over 10,000 entries, zero
  SSN-shaped strings in outputs. README updated
  (Semimak original line, test count 555 -> 557).
  This run pushes Semimak original (remote HEAD was
  the Dec 24 3:05 AM Soul commit 6da560f0, 555
  tests, at run start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Minimak, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).


  Dec 24, 2026 3:05 PM run: Minimak layout forms in
  the identifier value scan (_minimak_variants in
  deidentification.py; Ted Lilley's Minimak, 2012, in
  its 4-, 8-, and 12-key variants -- rows
  qwdrkyuiop / astfghjel;' / zxcvbnm,./,
  qwdrkyuilp / astfghneo;' / zxcvbjm,./, and
  qwdfkyuil; / astrghneop' / zxcvbjm,./ with "[" /
  "]" / "\\" left in their QWERTY spots so each
  variant permutes the same character set). Probe
  first: URL, word-form email, reversed, and
  transform-after-hex forms matched nothing for any
  variant in either direction (the "@" email and MAC
  forms already match plain patterns; SSN digits and
  "-" stay put). All six mappings are seeded like
  every other layout, so URL / word-form email /
  reversed / base64-of-layout / hex-of-layout /
  transform-after-hex forms match for every variant
  in either direction; the 4- and 8-key variants
  move only letters, so a transform after base64
  encoding is reversible and claimed there too,
  while the 12-key variant moves ";" onto the "p"
  key ("P" stays put while "p" moves to ";"), so
  that form is not claimed. 2 new tests (suite now
  559, all passing in 661.7s). Demo re-verified:
  10,000 in -> 1,589 governed / 8,411 quarantined,
  reasons unchanged (3,557 / 3,198 / 1,646 / 10),
  runtime 8.34s, governed/quarantine/summary outputs
  byte-identical, demo audit chain valid over 10,000
  entries, zero raw member IDs, patient names, or
  SSN-shaped strings in outputs; a Minimak word-form
  email in diagnosis_code quarantines as
  deidentification_failed while a clean code governs.
  README updated (Minimak line, test count 557 ->
  559). This run pushes Minimak (remote HEAD was the
  Dec 24 9:05 AM Semimak-original commit bc0813e7,
  557 tests, at run start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Asset, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).


  Dec 24, 2026 9:05 PM run: Asset layout forms in
  the identifier value scan (_asset_variants in
  deidentification.py; David Piepgrass's Asset, 2006,
  named for its ASET home row, rows qwjfgypul; /
  asetdhnior' / zxcvbkm,./ with "[" / "]" / "\\"
  left in their QWERTY spots so the layouts permute
  the same character set). Probe first confirmed the
  Asset URL, word-form email, and MAC in either
  direction, reversed URL, base64-of-layout,
  hex-of-layout, and Asset->QWERTY transform-after-hex
  forms matched nothing (the QWERTY->Asset
  transform-after-hex form was already caught via
  another layout); all match now. An Asset transform
  after base64 encoding is lossy ("P" stays put while
  "p" moves to ";"), so that form is not claimed; SSN
  digits and "-" stay put, so SSN forms are already
  plain. 2 new tests (suite now 561, all passing in
  667.2s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 7.98s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries, zero SSN-shaped strings in outputs; an
  Asset word-form email in diagnosis_code quarantines
  (safe_diagnosis_code returns None) while a clean
  code governs. README updated (Asset line, test
  count 559 -> 561). This run pushes Asset (remote
  HEAD was the Dec 24 3:05 PM Minimak commit 2f3659cc,
  559 tests, at run start).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Niro, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

- Dec 25, 2026 3:05 AM run: Asset push retried at run
  start and the combined Asset+Niro push once more
  at run end; all three push-files attempts were cut off
  by service restarts during approval and remote HEAD
  verified still the Dec 24 Minimak commit 2f3659cc
  (559 tests) after each attempt -- nothing landed, no
  duplicate. Rather than loop on approval, this run
  advanced the next block locally so Asset + Niro land
  in one push: Niro layout forms in the identifier
  value scan (_niro_variants in deidentification.py;
  Niro from kennetchaz's Symmetric Typing Project,
  Asset- and Colemak-inspired, rows qwudpjfyl; /
  asetghniro' / zxcvbkm,./ read from the project's
  official layout diagram and cross-checked against
  its unchanged-keys list, with "[" / "]" / "\\" left
  in their QWERTY spots so the layouts permute the
  same character set). Probe first confirmed the Niro
  URL and word-form email in either direction, the
  QWERTY->Niro MAC, reversed URL, base64-of-layout,
  hex-of-layout, and Niro->QWERTY transform-after-hex
  forms matched nothing (the Niro->QWERTY MAC and
  QWERTY->Niro transform-after-hex forms were already
  caught via other layouts); all match now. A Niro
  transform after base64 encoding is lossy ("P" stays
  put while "p" moves to ";"), so that form is not
  claimed; SSN digits and "-" stay put, so SSN forms
  are already plain. 2 new tests (suite now 563, all
  passing in 671.4s). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 8.05s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries, zero raw member IDs in governed/quarantine
  outputs, zero SSN-shaped strings; a Niro word-form
  email in diagnosis_code quarantines
  (safe_diagnosis_code returns None) while a clean
  code governs. README updated (Niro line, test count
  561 -> 563). PUSH STILL PENDING: local tree now
  carries Asset (561) + Niro (563) over remote Minimak
  2f3659cc; next run pushes the combined 4 files
  (paths file ~/workspace/eb1a-open-source/asset-paths.bin,
  same 4 paths) as one commit before new work.
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. RSTHD, do not match);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

- Dec 25, 2026 9:05 AM run: the pending Asset+Niro
  push LANDED first (commit dcdf6188, remote HEAD
  verified; approval granted this run after the Dec 24
  timeouts and Dec 25 3:05 AM restart cut-offs). Then
  the next block: RSTHD layout forms in the identifier
  value scan (_rsthd_variants in deidentification.py;
  Simon Zeng's RSTHD, 2016, computer-optimised for
  split keyboards with E on a thumb key; the author's
  ANSI version for standard keyboards returns E to the
  home row, rows jcyfkzlou;-=\ / rsthdmneia' /
  qvgpbxw,./ with "[" / "]" on the number row where
  QWERTY has "-" / "=", read from the author's ANSI
  version as published). Probe first confirmed the
  RSTHD URL and word-form email in either direction,
  MAC in either direction, SSN with "[" separators
  ("-" moves to "["), reversed URL, base64-of-layout,
  hex-of-layout, and transform-after-hex/base64 forms
  in either direction all matched nothing; all match
  now (letters map to letters, so neither encoding
  transform is lossy). 2 new tests (suite now 565, all
  passing in 687.4s). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 8.17s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries (audit files differ only in timestamps and
  the hashes chained over them), zero SSN-shaped
  strings; an RSTHD word-form email in diagnosis_code
  quarantines (safe_diagnosis_code returns None) while
  a clean code governs. README updated (RSTHD line,
  test count 563 -> 565). Next gap: value scan is
  still pattern-only (other keyboard layouts, e.g.
  Malt, do not match); single-digit trailing-year
  semantics still an open call; CI workflow still
  blocked on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15
  3:05 AM).

- Dec 25, 2026 3:05 PM run: Malt checked first and
  skipped -- its E sits on a thumb key with no
  standard-keyboard form, so mapping it onto QWERTY
  rows would mean inventing positions. Next block
  instead: AdNW layout forms in the identifier value
  scan (_adnw_variants in deidentification.py; AdNW,
  "Aus der Neo-Welt", German/English optimised, rows
  for normal keyboards kuq.jvgclf / hieaodtrns /
  xy-,/bpwmz with "[" / "]" / "\\" / "'" and the number
  row left in their QWERTY spots). Probe first
  confirmed the AdNW URL and word-form email in either
  direction, MAC in either direction, reversed URL,
  base64-of-layout, hex-of-layout, and
  transform-after-hex in either direction all matched
  nothing (transform-after-hex forward was already
  caught via another layout); all match now. A
  transform after base64 encoding is lossy (uppercase
  letters whose target is punctuation stay put) and is
  not claimed; SSN digits and "-" stay put, so SSN
  forms are already plain. First full-suite run caught
  one manufactured hit: layout mapping plus
  percent-decoding turned "discount 50%40 stores" into
  "50@ ijl.qi", so a numeric-only email local part now
  counts only on a common TLD ("12345@example.com"
  still matches; letter locals match on any TLD as
  before). Also fixed the stale
  find_identifier_values docstring (still named RSTHD
  as not matching). 2 new tests (suite now 567, all
  passing in 699.2s). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10),
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries, zero SSN-shaped strings; an AdNW word-form
  email in diagnosis_code quarantines
  (safe_diagnosis_code returns None) while a clean
  code governs. README updated (AdNW line, test count
  565 -> 567). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g. Qwpr, do
  not match; Malt has no standard-keyboard form);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

- Dec 25, 2026 9:05 PM run: Qwpr layout forms added
  to the identifier value scan (_qwpr_variants in
  deidentification.py; Jameson Quinn's Qwpr, 2013,
  named for its first four keys, only 11 letter keys
  move from QWERTY and only p and e switch fingers;
  rows qwprfyukl;[]\ / asdtghnioe' / zxcvbjm,./ with
  the number row left in its QWERTY spots, read from
  the author's layout diagram). Probe first confirmed
  the Qwpr URL and word-form email in either
  direction, MAC in either direction, reversed URL,
  base64-of-layout, hex-of-layout, and
  transform-after-hex in either direction all matched
  nothing; all match now. A transform after base64
  encoding is lossy (uppercase "P" stays put while
  "p" moves to ";") and is not claimed; SSN digits
  and "-" stay put, so SSN forms are already plain.
  First full-suite run caught two manufactured hits:
  Qwpr mapping plus base64 decoding turned harmless
  encoded prose into "iukkus@br.rkv" and "x@lg.bo",
  so an uncommon TLD now counts only when the domain
  label before it has 3+ characters (a common TLD
  matches at any label length, and
  "jane@example.xyz" still matches). 2 new tests
  (suite now 569, all passing in 697.7s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 9.70s,
  governed/quarantine/summary outputs byte-identical,
  demo audit chain prev-links valid over 10,000
  entries, zero raw member IDs and zero SSN-shaped
  strings in governed/quarantine outputs; a Qwpr
  word-form email in diagnosis_code quarantines
  (safe_diagnosis_code returns None) while a clean
  code governs. README updated (Qwpr line, test count
  567 -> 569). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g. Whorf,
  do not match; Malt has no standard-keyboard form);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

- Dec 26, 2026 3:05 AM run: pending Qwpr push
  LANDED first (commit 6ff627c0, 569 tests, remote
  HEAD verified; approval took until midday). Then
  Whorf layout forms added to the identifier value
  scan (_whorf_variants in deidentification.py;
  Whorf, 2021, by whorf / NotGate; rows
  flhdmvwou,/ / srntkgyaei- / xjbzqpc';. read from
  the layout registries that carry it, with "]" and
  "\\" left in their QWERTY spots). Probe first
  confirmed the Whorf URL and word-form email in
  either direction, reversed URL, base64-of-layout,
  hex-of-layout, and inverse transform-after-hex
  all matched nothing; all match now (forward MAC
  and forward transform-after-hex already matched
  via a neighbouring layout and are regression
  cases only). A transform after base64 encoding
  is lossy (uppercase "P" stays put while "p"
  moves to ",") and is not claimed; "-" sits both
  on the number row and at the home-row end, so
  SSN forms are not claimed beyond the plain
  forward form. 2 new tests (suite now 571, all
  passing in 855.0s). Demo re-verified: 10,000 in
  -> 1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10),
  governed/quarantine/summary outputs
  byte-identical, demo audit chain prev-links
  valid over 10,000 entries, zero SSN-shaped
  strings in governed/quarantine outputs; a Whorf
  word-form email in diagnosis_code quarantines
  (safe_diagnosis_code returns None) while a clean
  code governs. README updated (Whorf line, test
  count 569 -> 571). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g. Boo,
  do not match; Malt has no standard-keyboard
  form); single-digit trailing-year semantics
  still an open call; CI workflow still blocked
  on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15
  3:05 AM).

- Dec 26, 2026 9:05 AM run: Boo layout forms added
  to the identifier value scan (_boo_variants in
  deidentification.py; Boo, developed spring-summer
  2021 by Discord user Boo; 30-key rows ,.ucvqfdly /
  aoesgbntri / ;x'wzphmkj read from the layout
  registries that carry it, with the author's
  punctuation: "?" on the "[" key ("/" shifted), "="
  on "]", "-" next to Enter on the "'" key, "[" / "]"
  on the number-row "-" / "=" keys, and "\\" left in
  its QWERTY spot). Probe first confirmed the Boo URL
  and word-form email in either direction, MAC in
  either direction, reversed URL, base64-of-layout,
  hex-of-layout, and transform-after-hex in either
  direction all matched nothing; all match now. "/"
  is the shift of Boo's "?" key, so a second
  forward-plain variant with "/" dropped restores
  the reverse URL form, whose slashes stay put. A
  transform after base64 encoding is lossy (uppercase
  "Q" stays put while "q" moves to ",") and is not
  claimed; SSN separators move ("123[45[6789",
  "123'45'6789") but already match the plain
  separator pattern, so they are regression cases
  only. 2 new tests (suite now 573, all passing in
  788.8s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10),
  governed/quarantine/summary outputs
  byte-identical, demo audit chain valid over 10,000
  entries, zero raw member IDs and zero SSN-shaped
  strings in governed/quarantine outputs; a Boo
  word-form email in diagnosis_code quarantines
  (safe_diagnosis_code returns None) while a clean
  code governs. README updated (Boo line, test count
  571 -> 573). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g. Hands
  Down, do not match; Malt has no standard-keyboard
  form); single-digit trailing-year semantics still
  an open call; CI workflow still blocked on the
  GitHub App workflows permission and licence choice
  still Preet's call (both Dec 15 3:05 AM).

- Dec 26, 2026 3:05 PM run: Hands Down Neu layout
  forms added to the identifier value scan
  (_hands_down_neu_variants in deidentification.py;
  Alan Reiser's Hands Down family, Neu released early
  summer 2021, the version for standard keyboards;
  rows wfmpv/.q"'z() / rsntg,aeihj / xcldb-uoyk with
  "=" / "\\" on the number-row "-" / "=" keys,
  punctuation in the right hand's centre column and
  Z and J at the right edge). Probe first confirmed
  the Neu URL and word-form email in either
  direction, MAC in either direction, reversed URL,
  base64-of-layout, hex-of-layout, and
  transform-after-hex in either direction all matched
  nothing; all match now. A transform after base64
  encoding is lossy (uppercase "Y" stays put while
  "y" moves to "/") and is not claimed. 2 new tests
  (suite now 575, all passing in 704.3s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 10.89s,
  governed/quarantine/summary outputs
  byte-identical, demo audit chain prev-links valid
  over 10,000 entries, zero raw member IDs and zero
  SSN-shaped strings in governed/quarantine outputs;
  a Hands Down Neu word-form email in diagnosis_code
  quarantines (safe_diagnosis_code returns None)
  while a clean code governs. README updated (Hands
  Down Neu line, test count 573 -> 575). Next gap:
  value scan is still pattern-only (other keyboard
  layouts, e.g. Nerps, do not match; Malt has no
  standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App workflows
  permission and licence choice still Preet's call
  (both Dec 15 3:05 AM).

- Dec 26, 2026 9:05 PM run: Nerps layout
  value-scan (find_identifier_values in
  hipaa_pipeline_framework/deidentification.py) --
  identifiers typed on Nerps (AKL registries, under
  Smudge; rows xldpvzkou; / nrtsgyheia/ / qjmcwbf',.,
  number row and []\\ left in QWERTY spots) while the
  system was set to QWERTY, or the reverse, now scan
  through both layout mappings, incl. reversed,
  base64/hex-of-layout, and layout-after-hex forms;
  a transform after base64 encoding is lossy
  (uppercase "P" stays put while "p" moves to ";")
  and is not claimed. Probe before the fix: Nerps URL,
  word-form email, and MAC in both directions all
  returned no hit; after: all detect with the right
  category. 2 new tests (suite now 577, all passing,
  707.8s). Demo re-verified same run: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10), runtime
  10.42s, governed/quarantine/summary outputs
  byte-identical; a Nerps word-form email in
  diagnosis_code quarantines (safe_diagnosis_code
  returns None) while a clean code governs. README
  updated (Nerps line, test count 575 -> 577). Next
  gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Nerts, do not match; Malt
  has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App workflows
  permission and licence choice still Preet's call
  (both Dec 15 3:05 AM).


- Dec 27, 2026 3:05 AM run: pending Nerps push
  retried first and again did not land (service
  restart during push-files; remote main verified
  still at Hands Down Neu commit ef2d435, 575 tests).
  Then Nerts layout forms added to the identifier
  value scan (_nerts_variants in deidentification.py;
  Nerts, in the AKL layout registries under Smudge,
  Nerps' sibling; rows pldvxzkou; / nrtsgyheia/ /
  qjmcwbf',. -- same home/bottom rows as Nerps, p/v/x
  rotated on the top row -- with the number row and
  []\\ left in QWERTY spots). Probe first confirmed
  the Nerts URL in either direction, forward word-form
  email, reversed form, and forward base64/hex-of-
  layout all matched nothing; all match now (inverse
  email, MAC, and transform-after-hex already matched
  via the neighbouring Nerps mapping and are regression
  cases only). A transform after base64 encoding is
  lossy (uppercase "P" stays put while "p" moves to
  ";") and is not claimed; SSN digits and "-" stay
  put, so SSN forms are already plain. 2 new tests
  (suite now 579, all passing in 713.8s). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10), runtime
  10.65s, governed/quarantine/summary outputs
  byte-identical, demo audit chain prev-links valid
  over 10,000 entries, zero raw member IDs and zero
  SSN-shaped strings in governed/quarantine outputs;
  a Nerts word-form email in diagnosis_code
  quarantines (safe_diagnosis_code returns None)
  while a clean code governs. README updated (Nerts
  line, test count 577 -> 579). Next gap: value scan
  is still pattern-only (other keyboard layouts, e.g.
  Megamak, do not match; Malt has no
  standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App workflows
  permission and licence choice still Preet's call
  (both Dec 15 3:05 AM). Push of Nerps+Nerts
  (deidentification.py, tests, README, PLAN) to be
  attempted after the full suite passes; if it again
  does not land, remote stays at 575 and the next run
  retries the push first.


- Dec 27, 2026 9:05 AM run: Megamak layout forms in
  the identifier value scan (_megamak_variants in
  deidentification.py; Megamak, in the AKL layout
  registries under Smudge, after Nerps/Nerts; rows
  xlywkzfou; / crstgbneia' / jvdmqph/,. with the
  number row and []\\ left in QWERTY spots). Probe
  first confirmed the Megamak URL in either
  direction, inverse word-form email, and inverse
  base64/hex-of-layout all matched nothing; all
  match now (forward email, MAC, reversed form,
  forward base64/hex-of-layout, and
  transform-after-hex already matched via
  neighbouring layout mappings and are regression
  cases only). A transform after base64 encoding is
  lossy (uppercase "P" stays put while "p" moves to
  ";") and is not claimed; SSN digits and "-" stay
  put, so SSN forms are already plain. 2 new tests
  (suite now 581, all passing in 728.2s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 11.56s,
  governed/quarantine/summary outputs
  byte-identical, demo audit chain prev-links valid
  over 10,000 entries, zero raw member IDs and zero
  SSN-shaped strings in governed/quarantine outputs;
  a Megamak word-form email in diagnosis_code
  quarantines (safe_diagnosis_code returns None)
  while a clean code governs. README updated
  (Megamak line, test count 579 -> 581). Next gap:
  value scan is still pattern-only (other keyboard
  layouts, e.g. Sertain, do not match; Malt has no
  standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App workflows
  permission and licence choice still Preet's call
  (both Dec 15 3:05 AM).


- Dec 27, 2026 3:05 PM run: Sertain layout forms in
  the identifier value scan (_sertain_variants in
  deidentification.py; Sertain, in the AKL layout
  registries under Smudge, after Megamak; rows
  xldkvzwou; / srtnfgyeia/ / qjmhbpc',. with the
  number row and []\\ left in QWERTY spots). Probe
  first confirmed the Sertain URL in either direction,
  word-form email in either direction, MAC in either
  direction, reversed form, base64/hex-of-layout in
  either direction, and inverse transform-after-hex
  all matched nothing; all match now (forward
  transform-after-hex already matched via a
  neighbouring layout mapping and is a regression
  case only). A transform after base64 encoding is
  lossy (uppercase "P" stays put while "p" moves to
  ";") and is not claimed; SSN digits and "-" stay
  put, so SSN forms are already plain. 2 new tests
  (suite now 583, all passing in 715.3s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 10.81s,
  governed/quarantine/summary outputs
  byte-identical, demo audit chain valid over 10,000
  entries, zero SSN-shaped strings in
  governed/quarantine outputs; a Sertain word-form
  email in diagnosis_code quarantines
  (safe_diagnosis_code returns None) while a clean
  code governs. README updated (Sertain line, test
  count 581 -> 583). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g. Aest,
  do not match; Malt has no standard-keyboard
  form); single-digit trailing-year semantics still
  an open call; CI workflow still blocked on the
  GitHub App workflows permission and licence choice
  still Preet's call (both Dec 15 3:05 AM).

- Dec 27, 2026 9:05 PM run: Aest layout forms in
  the identifier value scan (_aest_variants in
  deidentification.py; Aest, in the AKL layout
  registries under Smudge, after Sertain; rows
  .,;irhwgpq / 'ayesntmvj/ / xoubldcfkz, with the
  number row and []\\ left in QWERTY spots). Probe
  first confirmed the Aest URL in either direction,
  word-form email in either direction, MAC in either
  direction, reversed form, base64/hex-of-layout in
  either direction, and transform-after-hex in
  either direction all matched nothing; all match
  now. A transform after base64 encoding is lossy
  (uppercase "Q" stays put while "q" moves to ".")
  and is not claimed; SSN digits and "-" stay put,
  so SSN forms are already plain. 2 new tests
  (suite now 585, all passing in 716.8s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 10.78s,
  governed/quarantine/summary outputs
  byte-identical, demo audit chain valid over
  10,000 entries, zero SSN-shaped strings in
  governed/quarantine outputs; an Aest word-form
  email in diagnosis_code quarantines
  (safe_diagnosis_code returns None) while a clean
  code governs. README updated (Aest line, test
  count 583 -> 585). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g.
  Calemog, do not match; Malt has no
  standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).


- Dec 28, 2026 3:05 AM run: Calemog layout forms in
  the identifier value scan (_calemog_variants in
  deidentification.py; Calemog, in the AKL layout
  registries under Smudge, after Aest; rows
  xlcwkzfuy; / orstmbneia/ / qjvdgph',. with the
  number row and []\\ left in QWERTY spots). Probe
  first confirmed the Calemog inverse URL, word-form
  email in either direction, MAC in either direction,
  reversed form, base64/hex-of-layout in either
  direction, and transform-after-hex in either
  direction all matched nothing; all match now (the
  forward URL already matched via a neighbouring
  layout mapping and is a regression case only). A
  transform after base64 encoding is lossy (uppercase
  "P" stays put while "p" moves to ";") and is not
  claimed; SSN digits and "-" stay put, so SSN forms
  are already plain. 2 new tests (suite now 587, all
  passing in 717.8s). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10), runtime
  11.00s, governed/quarantine/summary outputs
  byte-identical, demo audit chain valid over 10,000
  entries, zero raw member IDs and zero SSN-shaped
  strings in governed/quarantine outputs; a Calemog
  word-form email in diagnosis_code quarantines
  (safe_diagnosis_code returns None) while a clean
  code governs. README updated (Calemog line, test
  count 585 -> 587). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g. Crest,
  do not match; Malt has no standard-keyboard
  form); single-digit trailing-year semantics still
  an open call; CI workflow still blocked on the
  GitHub App workflows permission and licence choice
  still Preet's call (both Dec 15 3:05 AM).


- Dec 28, 2026 3:05 PM run: Crest layout forms in
  the identifier value scan (_crest_variants in
  deidentification.py; Crest, in the AKL layout
  registries under Oxey, after Sturdy; rows
  wlfdkzjuoy / crstgpneai / 'xvmqbh,.; with the
  number row, []\\ and / left in QWERTY spots).
  Probe first confirmed the Crest URL in either
  direction, word-form email in either direction,
  MAC in either direction, reversed form,
  base64-of-layout inverse, hex-of-layout in either
  direction, and inverse transform-after-hex all
  matched nothing; all match now (forward
  base64-of-layout and forward transform-after-hex
  already matched via a neighbouring layout mapping
  and are regression cases only). A transform after
  base64 encoding is lossy (uppercase "Z" stays put
  while "z" moves to "'") and is not claimed; SSN
  digits and "-" stay put, so SSN forms are already
  plain. 2 new tests (suite now 589, all passing in
  736.9s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 11.07s,
  governed/quarantine/summary outputs
  byte-identical, demo audit chain valid over 10,000
  entries, zero raw member IDs and zero SSN-shaped
  strings in governed/quarantine outputs; a Crest
  word-form email in diagnosis_code quarantines
  (safe_diagnosis_code returns None) while a clean
  code governs. README updated (Crest line, test
  count 587 -> 589). Next gap: value scan is still
  pattern-only (other keyboard layouts, e.g. Dvarf,
  do not match; Malt has no standard-keyboard
  form); single-digit trailing-year semantics still
  an open call; CI workflow still blocked on the
  GitHub App workflows permission and licence choice
  still Preet's call (both Dec 15 3:05 AM).

- Dec 28, 2026 9:05 PM run: Dvarf layout forms in
  the identifier value scan (_dvarf_variants in
  deidentification.py; Dvarf, in the AKL layout
  registries under Oxey, after Crest; rows
  'uowpqvdrf / aieyglhtns / ,.;cjkmbxz, with the
  number row, []\\ and / left in QWERTY spots).
  Probe first confirmed the Dvarf URL in either
  direction, word-form email in either direction,
  MAC in either direction, reversed form,
  base64/hex-of-layout in either direction, and
  transform-after-hex in either direction all
  matched nothing; all match now. A transform after
  base64 encoding is lossy (uppercase "Q" stays put
  while "q" moves to "'") and is not claimed; SSN
  digits and "-" stay put, so SSN forms are already
  plain. 2 new tests (suite now 591, all passing in
  725.3s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 11.25s,
  governed/quarantine/summary outputs
  byte-identical, demo audit chain valid over
  10,000 entries, zero raw member IDs and zero
  SSN-shaped strings in governed/quarantine
  outputs; a Dvarf word-form email in
  diagnosis_code quarantines (safe_diagnosis_code
  returns None) while a clean code governs. README
  updated (Dvarf line, test count 589 -> 591).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Hands right, do not match;
  Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

- Dec 29, 2026 3:05 AM run: Hands right layout
  forms in the identifier value scan
  (_hands_right_variants in deidentification.py;
  Hands right, in the AKL layout registries under
  Oxey, after Dvarf; rows vlcdkz'uoy / nrstgpheai /
  qxwmjbf,.;, with the number row, []\\ and / left
  in QWERTY spots). Probe first confirmed the
  inverse URL, word-form email in either direction,
  forward MAC, reversed form, base64/hex-of-layout
  in either direction, and transform-after-hex in
  either direction all matched nothing; all match
  now (forward URL and inverse MAC already matched
  via neighbouring layout mappings and are
  regression cases only). A transform after base64
  encoding is lossy (uppercase "U" stays put while
  "u" moves to "'") and is not claimed; SSN digits
  and "-" stay put, so SSN forms are already plain.
  2 new tests (suite now 593, all passing in
  735.3s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 11.48s,
  governed/quarantine/summary outputs
  byte-identical, demo audit chain prev-links valid
  over 10,000 entries, zero SSN-shaped strings in
  governed/quarantine outputs; a Hands right
  word-form email in diagnosis_code quarantines
  (safe_diagnosis_code returns None) while a clean
  code governs. README updated (Hands right line,
  test count 591 -> 593). Next gap: value scan is
  still pattern-only (other keyboard layouts, e.g.
  Hands up, do not match; Malt has no
  standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).


- Dec 29, 2026 9:05 AM run: Hands up layout
  forms in the identifier value scan
  (_hands_up_variants in deidentification.py;
  Hands up, in the AKL layout registries under
  Oxey, after Hands right; rows fyou,kwclp /
  hiea.dtsrn / bj'z;vmgxq, with the number row,
  []\\ and / left in QWERTY spots). Probe first
  confirmed the URL in either direction, word-form
  email in either direction, MAC in either
  direction, reversed form, base64/hex-of-layout
  in either direction, and inverse
  transform-after-hex all matched nothing; all
  match now (forward transform-after-hex already
  matched via a neighbouring layout mapping and is
  a regression case only). A transform after base64
  encoding is lossy (uppercase "T" stays put while
  "t" moves to ",") and is not claimed; SSN digits
  and "-" stay put, so SSN forms are already plain.
  The first full-suite run caught a manufactured
  IPv6 hit: a Hands up mapping of decoded gibberish
  ("tSz;F::") carved an "F::" address out of a
  longer token, so _contains_ipv6 now rejects
  candidates joined to a longer token by a letter
  (including non-ASCII letters layout mappings
  produce) or joining punctuation, and
  single-hex-digit "::" forms other than loopback
  "::1"; a semicolon as list punctuation
  ("host ::1; seen") still counts. 2 new tests
  (suite now 595, all passing in 739.2s). Demo
  re-verified: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 11.95s,
  governed/quarantine/summary outputs
  byte-identical, demo audit chain valid over
  10,000 entries, zero raw member IDs and zero
  SSN-shaped strings in governed/quarantine
  outputs; a Hands up word-form email in
  diagnosis_code quarantines (safe_diagnosis_code
  returns None) while a clean code governs. README
  updated (Hands up line, test count 593 -> 595).
  Next gap: value scan is still pattern-only (other
  keyboard layouts, e.g. Sunntig, do not match;
  Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

- Dec 29, 2026 3:05 PM run: Sunntig layout forms in
  the identifier value scan (_sunntig_variants in
  deidentification.py; Sunntig, in the AKL layout
  registries under Oxey, after Hands up, made for
  Swiss German; rows zmlbp',ouü / hsntg.reia /
  kfwdvjcäyö, with the number row, []\\ and / left
  in QWERTY spots). Probe first confirmed the URL in
  either direction, word-form email in either
  direction, MAC in either direction, reversed form,
  base64/hex-of-layout in either direction, and
  transform-after-hex in either direction all matched
  nothing; all match now. The reverse direction is
  lossy where plain text contains "q"/"x"/";" (no
  Sunntig key) and is not claimed for such forms; a
  transform after base64 encoding is lossy (uppercase
  "Y" stays put while "y" moves to "'") and is not
  claimed; SSN digits and "-" stay put, so SSN forms
  are already plain. 2 new tests (suite now 597, all
  passing in 744.8s). Demo re-verified: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10), runtime
  12.31s, governed/quarantine/summary outputs
  byte-identical, audit.csv 10,001 lines, zero raw
  member IDs in governed/quarantine/audit outputs;
  a Sunntig word-form email in diagnosis_code
  quarantines (safe_diagnosis_code returns None)
  while a clean code governs. README updated
  (Sunntig line, test count 595 -> 597). Next gap:
  value scan is still pattern-only (other keyboard
  layouts, e.g. CTGAP, do not match; Malt has no
  standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

- Dec 29, 2026 9:05 PM run: CTGAP layout forms in
  the identifier value scan (_ctgap_variants in
  deidentification.py; CTGAP, in the AKL layout
  registries under Colby, after Sunntig; rows
  qplcjxfou/ / rntsgyheia / zbmwvkd',., with the
  number row, []\\ and ";" on the apostrophe key).
  Probe first confirmed the URL in either direction,
  word-form email in either direction, forward MAC,
  reversed form, and base64/hex-of-layout in either
  direction all matched nothing; all match now
  (inverse MAC and forward transform-after-hex
  already matched via neighbouring layout mappings
  and are regression cases only). A transform after
  base64 encoding is lossy (uppercase "P" stays put
  while "p" moves to "/") and is not claimed; SSN
  digits and "-" stay put, so SSN forms are already
  plain. 2 new tests (suite now 599, all passing in
  748.9s). Demo re-verified: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 12.19s,
  governed/quarantine/summary outputs
  byte-identical, audit.csv 10,001 lines, zero raw
  member IDs in governed/quarantine/audit outputs;
  a CTGAP word-form email in diagnosis_code
  quarantines (safe_diagnosis_code returns None)
  while a clean code governs. README updated (CTGAP
  line, test count 597 -> 599). Next gap: value scan
  is still pattern-only (other keyboard layouts, e.g.
  Boo, do not match; Malt has no standard-keyboard
  form); single-digit trailing-year semantics still
  an open call; CI workflow still blocked on the
  GitHub App workflows permission and licence choice
  still Preet's call (both Dec 15 3:05 AM).

- Dec 30, 2026 3:05 AM run: audit-chain verification
  from the command line (`--verify-audit` in
  hipaa_pipeline_framework/__main__.py) — a reviewer can
  now check an existing audit trail's hash chain without
  writing Python: prints only audit_valid / entries /
  broken_at, never entry contents; exit 0 valid, 1
  broken, 2 missing or unreadable (a missing trail is an
  error, never a valid empty verdict, unlike the
  library-level verify_chain); combining it with a
  pipeline run, or a pipeline run missing its required
  outputs, is a usage error (exit 2). Probe first
  confirmed the flag did not exist (required-args
  error). 2 new tests (suite now 601). Demo re-verified
  same run: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 / 1,646
  / 10), runtime 12.15s, governed/quarantine/summary
  outputs byte-identical to pre-run outputs, audit.csv
  10,001 lines, zero raw member IDs in
  governed/quarantine/audit outputs; the demo's own
  10,000-entry audit trail verifies clean through the
  new flag (audit_valid=True, exit 0). README updated
  (verify-audit quickstart, test count 599 -> 601).
  Next gap: value scan is still pattern-only (other
  keyboard layouts do not match; Malt has no
  standard-keyboard form); single-digit trailing-year
  semantics still an open call; CI workflow still
  blocked on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15
  3:05 AM).

- Dec 30, 2026 9:05 AM run: audit-trail summary from
  the command line (`--audit-summary` in
  hipaa_pipeline_framework/__main__.py) — a reviewer can
  now tally an existing audit trail by action and
  quarantine reason without writing Python: prints only
  audit_total / by_action / by_reason counts, with
  action/reason values outside the known allowlists
  folded into "other" so a tampered trail cannot smuggle
  arbitrary strings or member hashes into the output;
  exit 0 on success, 2 missing/malformed/non-object
  (a missing trail is an error, never an all-zero tally);
  combining it with a pipeline run or with
  --verify-audit is a usage error (exit 2). Probe first
  confirmed the flag did not exist (unrecognized-arguments
  error). 2 new tests (suite now 603, all passing in
  747.8s). Demo re-verified same run: 10,000 in ->
  1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 12.41s,
  governed/quarantine/summary outputs byte-identical to
  pre-run outputs, audit.csv 10,001 lines, zero raw
  member IDs in governed/quarantine/audit outputs; the
  demo's own 10,000-entry audit trail tallies through
  the new flag (audit_total=10000, governed 1,589,
  quarantined 8,411, reasons matching the run summary)
  and still verifies clean (audit_valid=True, exit 0).
  README updated (audit-summary quickstart, test count
  601 -> 603). Next gap: value scan is still
  pattern-only (other keyboard layouts do not match;
  Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

- Dec 30, 2026 3:05 PM run: effective-config preview from
  the command line (`--show-config` in
  hipaa_pipeline_framework/__main__.py) — a reviewer can now
  confirm the secure defaults (encryption/audit/quarantine on,
  log_phi off) and the export modes a run would use, before
  running it: prints sorted key=value config lines plus a
  config_valid verdict from the same validate_config gate
  run_pipeline fails closed on; exit 0 valid, 1 invalid;
  mode flags flow into the preview, and preview and run now
  share one _effective_config builder so they cannot drift;
  combining it with a pipeline run, --verify-audit, or
  --audit-summary is a usage error (exit 2). Probe first
  confirmed the flag did not exist (unrecognized-arguments
  error). 2 new tests (suite now 605, all passing in
  746.8s). Demo re-verified same run: 10,000 in -> 1,589
  governed / 8,411 quarantined, reasons unchanged (3,557 /
  3,198 / 1,646 / 10), runtime 12.37s,
  governed/quarantine/summary outputs byte-identical to
  pre-run outputs, audit.csv 10,001 lines, zero raw member
  IDs in governed/quarantine/audit outputs; the demo's own
  10,000-entry audit trail still verifies clean
  (audit_valid=True, exit 0). README updated (show-config
  quickstart, test count 603 -> 605). Next gap: value scan
  is still pattern-only (other keyboard layouts do not
  match; Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI workflow
  still blocked on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15 3:05 AM).


- Dec 30, 2026 9:05 PM run: package version from the
  command line (`--version` in
  hipaa_pipeline_framework/__main__.py, `__version__` in
  hipaa_pipeline_framework/__init__.py) — a reviewer can now
  record exactly which build produced an output or audit
  trail: prints `hipaa-pipeline-framework 0.1.0`, exit 0;
  combining it with a pipeline run or another standalone
  mode (--verify-audit, --audit-summary, --show-config) is
  a usage error (exit 2), matching the other standalone
  modes; a test pins `__version__` to pyproject.toml's
  version so the two cannot drift. Probe first confirmed
  the flag did not exist (unrecognized-arguments error).
  2 new tests (suite now 607, all passing in 746.0s).
  Demo re-verified same run: 10,000 in -> 1,589 governed /
  8,411 quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), wall time 12.75s,
  governed/quarantine/summary outputs byte-identical to
  pre-run outputs, audit.csv 10,001 lines, zero raw member
  IDs in governed/quarantine/audit outputs; the demo's own
  10,000-entry audit trail still verifies clean
  (audit_valid=True, exit 0). README updated (version
  quickstart, test count 605 -> 607). Next gap: value scan
  is still pattern-only (other keyboard layouts do not
  match; Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI workflow
  still blocked on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15 3:05 AM).

- Dec 31, 2026 3:05 AM run: input preflight from the
  command line (`--check-input` in
  hipaa_pipeline_framework/__main__.py) — a reviewer can now
  check a claims CSV before a run without writing outputs:
  prints only input_rows / extra_columns /
  rows_missing_required counts, never record values or
  extra-column names; uses the same reader a run uses, so a
  clean preflight means the run's input gate passes; exit 0
  readable, 2 missing or header lacking a required column;
  combining it with a pipeline run or another standalone mode
  is a usage error (exit 2). Probe first confirmed the flag
  did not exist (unrecognized-arguments error). 2 new tests
  (suite now 609, all passing in 744.8s). Demo re-verified
  same run: 10,000 in -> 1,589 governed / 8,411 quarantined,
  reasons unchanged (3,557 / 3,198 / 1,646 / 10), wall time
  12.38s, governed/quarantine/summary outputs byte-identical
  to pre-run outputs, audit.csv 10,001 lines, zero raw member
  IDs in governed/quarantine/audit outputs; the demo's own
  10,000-entry audit trail still verifies clean
  (audit_valid=True, exit 0). README updated (check-input
  quickstart, test count 607 -> 609). Next gap: value scan is
  still pattern-only (other keyboard layouts do not match;
  Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI workflow
  still blocked on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15 3:05 AM).

- Dec 31, 2026 9:05 AM run: CLI output-path collision guard
  (`_path_collision` / `_same_file` in
  hipaa_pipeline_framework/__main__.py) — a pipeline run now
  refuses (exit 2, nothing read or written) when an output
  path names the input file or two output paths name the same
  file, aliases (`./claims.csv`), symlinks, and hard links
  included. Probe first confirmed the destructive gap:
  `--governed` pointing at the input ran clean (exit 0) and
  replaced the raw claims file with the governed output, and
  `--governed` == `--quarantine` silently clobbered one
  output with the other. 2 new tests (suite now 611, all
  passing in 782.5s). Demo re-verified same run: 10,000 in
  -> 1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10),
  governed/quarantine/summary outputs byte-identical to
  pre-run outputs, audit.csv 10,001 lines, zero raw member
  IDs in governed/quarantine/audit outputs; the demo's own
  10,000-entry audit trail still verifies clean
  (audit_valid=True, exit 0). README updated (collision-guard
  note, test count 609 -> 611). Next gap: value scan is
  still pattern-only (other keyboard layouts do not match;
  Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI workflow
  still blocked on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15 3:05 AM).

- Dec 31, 2026 3:05 PM run: Siuol layout forms in
  the identifier value scan (_siuol_variants in
  deidentification.py; Siuol, in the AKL layout
  registries under Boo, after Boo itself; rows
  xclgkqjuoy / rsthdbneai / 'wvmzpf.,; with "/" on
  the apostrophe key) -- URL and word-form email in
  either direction, MAC, reversed layout,
  base64/hex-of-layout combinations, and a Siuol
  transform applied to a hex token after encoding
  now match; a transform after base64 encoding is
  lossy (uppercase "Z" stays put while "z" moves to
  "'") and is not claimed. Probe first confirmed
  the gap: Siuol URL/email/MAC forms in both
  directions returned no hit and a Siuol word-form
  email passed safe_diagnosis_code unchanged; after
  the change it returns None (quarantines) while a
  clean code governs. 2 new tests (suite now 613,
  all passing in 744.4s). Demo re-verified same
  run: 10,000 in -> 1,589 governed / 8,411
  quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 12.30s,
  governed/quarantine/summary outputs byte-identical
  to pre-run outputs, audit.csv 10,001 lines, zero
  raw member IDs or patient names in
  governed/quarantine/audit outputs; the demo's own
  10,000-entry audit trail still verifies clean
  (audit_valid=True, exit 0). README updated (Siuol
  line, test count 611 -> 613). Next gap: value scan
  is still pattern-only (other keyboard layouts do
  not match; Malt has no standard-keyboard form);
  single-digit trailing-year semantics still an open
  call; CI workflow still blocked on the GitHub App
  workflows permission and licence choice still
  Preet's call (both Dec 15 3:05 AM).

- Dec 31, 2026 build block (9:05 PM run): base32-encoded
  identifiers in the value scan (find_identifier_values /
  safe_diagnosis_code in
  hipaa_pipeline_framework/deidentification.py). Probe first:
  base32 and base32hex forms of an email, word-form email,
  URL, SSN, and MAC all passed the scan undetected, and a
  base32 email passed safe_diagnosis_code unchanged. The scan
  now decodes canonical base32 candidate tokens (RFC 4648
  standard and base32hex alphabets, either case, padding
  optional; a token must carry a digit, padding, or 24+
  characters and re-encode to itself, so ordinary words are
  not decoded), including lowercase, unpadded, reversed-token,
  and double-encoded forms, one cross level with base64/hex
  in both directions, and a Caesar shift applied to a base32
  token after encoding. 2 new tests (suite now 615, all
  passing in 748.4s). Demo re-verified same run: 10,000 in
  -> 1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 13.08s,
  governed/quarantine/summary outputs byte-identical to
  pre-run outputs, audit.csv 10,001 lines, zero raw member
  IDs or patient names in governed/quarantine/audit outputs;
  the demo's own 10,000-entry audit trail still verifies
  clean (audit_valid=True, exit 0). README updated (base32
  line, test count 613 -> 615). Probe saved at
  ~/workspace/eb1a-open-source/probe-base32-2026-12-31-2105.py.
  Next gap: value scan is still pattern-only (other keyboard
  layouts and other encodings, e.g. base58, do not match;
  Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI workflow
  still blocked on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15 3:05 AM).


- Jan 1, 2027 build block (3:05 AM run): base58-encoded
  identifiers in the value scan (find_identifier_values /
  safe_diagnosis_code in
  hipaa_pipeline_framework/deidentification.py). Probe first:
  base58 forms of an email, word-form email, URL, SSN, MAC,
  and phone, plus double-encoded and reversed-token forms,
  all passed the scan undetected, and a base58 email passed
  safe_diagnosis_code unchanged. The scan now decodes
  canonical base58 candidate tokens (Bitcoin alphabet,
  re-encode check, bounded length/count), including
  reversed-token and double-encoded forms, one cross level
  with base64/hex/base32 in both directions, and a Caesar
  shift applied to a base58 token after encoding. 2 new
  tests (suite now 617, all passing in 753.7s). Demo
  re-verified same run: 10,000 in -> 1,589 governed /
  8,411 quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 13.36s,
  governed/quarantine/summary outputs byte-identical to
  pre-run outputs, audit.csv 10,001 lines, zero raw member
  IDs or patient names in governed/quarantine/audit outputs;
  the demo's own 10,000-entry audit trail still verifies
  clean (audit_valid=True, exit 0). README updated (base58
  line, test count 615 -> 617). Probe saved at
  ~/workspace/eb1a-open-source/probe-base58-2027-01-01-0305.py.
  Next gap: value scan is still pattern-only (other keyboard
  layouts and other encodings, e.g. base45/base85, do not
  match; Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI workflow
  still blocked on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15 3:05 AM).

- Jan 1, 2027 build block (9:05 AM run): base85-encoded
  identifiers in the value scan (find_identifier_values /
  safe_diagnosis_code in
  hipaa_pipeline_framework/deidentification.py). Probe first:
  base85 forms in both alphabets (RFC 1924 and Ascii85) of
  an email, word-form email, URL, SSN, MAC, and phone, plus
  double-encoded and reversed-token forms, all passed the
  scan undetected, and a base85 email passed
  safe_diagnosis_code unchanged. The scan now decodes
  canonical base85 candidate tokens (both alphabets,
  re-encode check, whitespace-delimited, bounded
  length/count), including reversed-token and
  double-encoded forms, one cross level with
  base64/hex/base32/base58 in both directions, and a
  Caesar shift applied to a base85 token after encoding.
  2 new tests (suite now 619, all passing in 762.3s). Demo
  re-verified same run: 10,000 in -> 1,589 governed /
  8,411 quarantined, reasons unchanged (3,557 / 3,198 /
  1,646 / 10), runtime 13.95s,
  governed/quarantine/summary outputs byte-identical to
  pre-run outputs, audit.csv 10,001 lines, zero raw member
  IDs or patient names in governed/quarantine/audit outputs;
  the demo's own 10,000-entry audit trail still verifies
  clean (audit_valid=True, exit 0). README updated (base85
  line, test count 617 -> 619). Probe saved at
  ~/workspace/eb1a-open-source/probe-base85-2027-01-01-0905.py.
  Next gap: value scan is still pattern-only (other keyboard
  layouts and other encodings, e.g. base45, do not match;
  Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI workflow
  still blocked on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15 3:05 AM).


- Jan 1, 2027 build block (3:05 PM run): base45-encoded
  identifiers in the value scan (find_identifier_values /
  safe_diagnosis_code in
  hipaa_pipeline_framework/deidentification.py). Probe first:
  base45 forms (RFC 9285 alphabet, which includes a space)
  of an email, word-form email, URL, SSN, MAC, and phone,
  plus double-encoded and reversed-token forms, all passed
  the scan undetected, and a base45 email passed
  safe_diagnosis_code unchanged. The scan now decodes
  canonical base45 candidate runs (maximal alphabet runs,
  triplet/pair range checks, re-encode check, bounded
  length/count), including reversed-token and
  double-encoded forms, one cross level with
  base64/hex/base32/base58/base85 in both directions, and
  a Caesar shift applied to a base45 token after encoding.
  2 new tests (suite now 621, all passing in 759.8s). Demo
  re-verified same run: 10,000 in -> 1,589 governed /
  8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 14.02s,
  governed/quarantine/summary outputs byte-identical to
  pre-run outputs, audit.csv 10,001 lines, zero raw member
  IDs or patient names in governed/quarantine/audit outputs;
  the demo's own 10,000-entry audit trail still verifies
  clean (audit_valid=True, exit 0). README updated (base45
  line, test count 619 -> 621). Probe saved at
  ~/workspace/eb1a-open-source/probe-base45-2027-01-01-1505.py.
  Next gap: value scan is still pattern-only (other keyboard
  layouts and other encodings, e.g. base62, do not match;
  Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI workflow
  still blocked on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15 3:05 AM).

- Jan 1, 2027 build block (9:05 PM run): base62-encoded
  identifiers in the value scan (find_identifier_values /
  safe_diagnosis_code in
  hipaa_pipeline_framework/deidentification.py). Probe first:
  base62 forms in both common alphabet orderings
  (digits/uppercase/lowercase and
  uppercase/lowercase/digits) of an email, word-form email,
  URL, SSN, MAC, and phone, plus double-encoded and
  reversed-token forms, all passed the scan undetected, and
  a base62 email passed safe_diagnosis_code unchanged. The
  scan now decodes canonical base62 candidate tokens (both
  orderings, re-encode check, bounded length/count),
  including reversed-token and double-encoded forms, one
  cross level with base64/hex/base32/base58/base85/base45
  in both directions, and a Caesar shift applied to a
  base62 token after encoding. 2 new tests (suite now 623,
  all passing in 777.3s). Demo re-verified same run: 10,000
  in -> 1,589 governed / 8,411 quarantined, reasons
  unchanged (3,557 / 3,198 / 1,646 / 10), runtime 15.46s,
  governed/quarantine/summary outputs byte-identical to
  pre-run outputs, audit.csv 10,001 lines, zero raw member
  IDs or patient names in governed/quarantine/audit outputs;
  the demo's own 10,000-entry audit trail still verifies
  clean (audit_valid=True, exit 0). README updated (base62
  line, test count 621 -> 623). Probe saved at
  ~/workspace/eb1a-open-source/probe-base62-2027-01-01-2105.py.
  Next gap: value scan is still pattern-only (other keyboard
  layouts and other encodings, e.g. base36/base26, do not
  match; Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI workflow
  still blocked on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15 3:05 AM).

- Jan 2, 2027 build block (3:05 AM run): base36-encoded
  identifiers in the value scan (find_identifier_values /
  safe_diagnosis_code in
  hipaa_pipeline_framework/deidentification.py). Probe first:
  base36 forms (digits/lowercase alphabet, lower and upper
  case) of an email, word-form email, URL, SSN, MAC, and
  phone, plus double-encoded and reversed-token forms, all
  passed the scan undetected, and a base36 email passed
  safe_diagnosis_code unchanged. The scan now decodes
  canonical base36 candidate tokens (case-insensitive,
  re-encode check, bounded length/count), including
  reversed-token and double-encoded forms, one cross level
  with base64/hex/base32/base58/base85/base45/base62 in
  both directions, and a Caesar shift applied to a base36
  token after encoding. 2 new tests (suite now 625, all
  passing in 783.4s). Demo re-verified same run: 10,000 in
  -> 1,589 governed / 8,411 quarantined, reasons unchanged
  (3,557 / 3,198 / 1,646 / 10), runtime 14.82s,
  governed/quarantine/summary outputs byte-identical to
  pre-run outputs, audit.csv 10,001 lines, zero raw member
  IDs or patient names in governed/quarantine/audit outputs;
  the demo's own 10,000-entry audit trail still verifies
  clean (audit_valid=True, exit 0). README updated (base36
  line, test count 623 -> 625). Probe saved at
  ~/workspace/eb1a-open-source/probe-base36-2027-01-02-0305.py.
  Next gap: value scan is still pattern-only (other keyboard
  layouts and other encodings, e.g. base26, do not match;
  Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI workflow
  still blocked on the GitHub App workflows permission and
  licence choice still Preet's call (both Dec 15 3:05 AM).

- Jan 2, 2027 build block (9:05 AM run): base26-encoded
  identifier detection added to the value scan
  (hipaa_pipeline_framework/deidentification.py). Probe
  first: base26 forms (letters-only alphabet, lower and
  upper case) of an email, word-form email, URL, SSN,
  MAC, and phone, plus double-encoded and reversed-token
  forms, all passed the scan undetected. The scan now
  decodes canonical base26 candidate tokens
  (case-insensitive, re-encode check, bounded
  length/count), including reversed-token and
  double-encoded forms, one cross level with
  base64/hex/base32/base58/base85/base45/base62/base36
  in both directions, and a Caesar shift applied to a
  base26 token after encoding. 2 new tests (suite now
  627, all passing in 797.4s). Demo re-verified same
  run: 10,000 in -> 1,589 governed / 8,411 quarantined,
  reasons unchanged (3,557 / 3,198 / 1,646 / 10),
  runtime 16.14s, governed/quarantine/summary outputs
  byte-identical to pre-run outputs, audit.csv 10,001
  lines, zero raw member IDs in governed/quarantine/
  audit outputs; the demo's own 10,000-entry audit
  trail still verifies clean (audit_valid=True, exit
  0). README updated (base26 line, test count 625 ->
  627). Probe saved at
  ~/workspace/eb1a-open-source/probe-base26-2027-01-02-0905.py.
  Next gap: value scan is still pattern-only (other
  keyboard layouts and other encodings do not match;
  Malt has no standard-keyboard form); single-digit
  trailing-year semantics still an open call; CI
  workflow still blocked on the GitHub App workflows
  permission and licence choice still Preet's call
  (both Dec 15 3:05 AM).

## Adoption evidence plan (from day one — adoption must predate filing)
- PyPI download stats tracked monthly (trend, not snapshot)
- GitHub dependents / "used by" watched; named adopters logged with links
- Issues/PRs from outside users welcomed and logged
- Write-ups (his Substack/LinkedIn series) driving real users to it
- Letter writers: adopters and healthcare-data experts who actually used it

## Guardrails
- Generic patterns only; nothing from EXL/Adobe work product.
- No invented metrics, ever. Numbers enter the evidence log only from
  PyPI/GitHub dashboards with dates and screenshots (URL visible).
