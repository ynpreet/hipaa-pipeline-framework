"""Tests for hipaa-pipeline-framework (stdlib unittest only, no deps).

Run from the repo root: python3 -m unittest discover -s tests -v
Covers the three modules on synthetic data only — no real patient data.
"""

import csv
import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hipaa_pipeline_framework import (  # noqa: E402
    AUDIT_COLUMNS,
    AuditLog,
    GOVERNED_COLUMNS,
    GOVERNED_SAFE_HARBOR_EXTRA_COLUMNS,
    GOVERNED_YEAR_ONLY_COLUMNS,
    QUARANTINE_COLUMNS,
    QUARANTINE_SAFE_HARBOR_EXTRA_COLUMNS,
    QUARANTINE_YEAR_ONLY_COLUMNS,
    QuarantineReason,
    __version__,
    date_to_year,
    default_pipeline_config,
    find_identifier_values,
    generalize_age,
    generalize_zip,
    hash_member_id,
    is_secure,
    read_claims_csv,
    run_pipeline,
    safe_diagnosis_code,
    safe_harbor_record,
    strip_identifiers,
    summarize_run,
    validate_config,
    validate_record,
    write_audit_csv,
    write_governed_csv,
    write_quarantine_csv,
    write_summary_json,
)
from hipaa_pipeline_framework.__main__ import main as cli_main  # noqa: E402


def good_record(**overrides):
    rec = {
        "member_id": "M-100001",
        "patient_name": "Patient 1",
        "service_date": "2026-03-15",
        "claim_amount": "120.50",
        "diagnosis_code": "E11.9",
    }
    rec.update(overrides)
    return rec


class TestDeidentification(unittest.TestCase):
    def test_hash_is_deterministic_and_16_hex(self):
        h = hash_member_id("M-100001")
        self.assertEqual(h, hash_member_id("M-100001"))
        self.assertEqual(len(h), 16)
        int(h, 16)  # must be valid hex

    def test_hash_distinguishes_members(self):
        self.assertNotEqual(hash_member_id("M-100001"),
                            hash_member_id("M-100002"))

    def test_strip_removes_identifiers_only(self):
        stripped = strip_identifiers(good_record())
        for col in ("patient_name", "member_id", "ssn", "email", "phone"):
            self.assertNotIn(col, stripped)
        self.assertEqual(stripped["service_date"], "2026-03-15")
        self.assertEqual(stripped["diagnosis_code"], "E11.9")

    def test_generalize_zip_keeps_three_digits(self):
        self.assertEqual(generalize_zip("02125"), "021")
        self.assertEqual(generalize_zip(" 02125-1234 "), "021")

    def test_generalize_zip_restricted_prefix_is_000(self):
        for zip_code in ("03601", "10282", "89301-9999"):
            self.assertEqual(generalize_zip(zip_code), "000")

    def test_generalize_zip_rejects_invalid(self):
        for bad in ("0212", "021256", "ABCDE", "", "02125-123"):
            with self.assertRaises(ValueError):
                generalize_zip(bad)

    def test_date_to_year_and_invalid_dates(self):
        self.assertEqual(date_to_year("2026-03-15"), 2026)
        for bad in ("2026-02-30", "03/15/2026", ""):
            with self.assertRaises(ValueError):
                date_to_year(bad)

    def test_generalize_age_aggregates_over_89(self):
        self.assertEqual(generalize_age(89), "89")
        self.assertEqual(generalize_age(90), "90+")
        self.assertEqual(generalize_age("104"), "90+")
        for bad in (-1, "old", True):
            with self.assertRaises(ValueError):
                generalize_age(bad)

    def test_safe_harbor_record_generalizes_without_mutating(self):
        rec = good_record(zip_code="02125", age=94)
        out = safe_harbor_record(rec)
        self.assertNotIn("patient_name", out)
        self.assertNotIn("member_id", out)
        self.assertNotIn("service_date", out)
        self.assertEqual(out["service_year"], 2026)
        self.assertEqual(out["zip_code"], "021")
        self.assertEqual(out["age"], "90+")
        self.assertEqual(rec["service_date"], "2026-03-15")
        self.assertEqual(rec["age"], 94)

    def test_safe_harbor_record_strips_other_categories(self):
        rec = good_record(
            city="Boston", county="Suffolk", street_address="1 Main St",
            state="MA", phone="857-555-0100", fax="857-555-0101",
            email="p@example.com", ssn="123-45-6789", mrn="MRN-1",
            account_number="AC-1", license_number="LIC-1",
            vin="VIN-1", device_serial="DEV-1",
            url="https://example.com/p", ip_address="192.0.2.1",
            fingerprint="FP-1", full_face_photo="photo.jpg",
            zip_code="02125", age=40)
        out = safe_harbor_record(rec)
        for col in ("city", "county", "street_address", "phone", "fax",
                    "email", "ssn", "mrn", "account_number",
                    "license_number", "vin", "device_serial", "url",
                    "ip_address", "fingerprint", "full_face_photo",
                    "patient_name", "member_id"):
            self.assertNotIn(col, out)
        # State, ZIP-3, and clinical fields survive.
        self.assertEqual(out["state"], "MA")
        self.assertEqual(out["zip_code"], "021")
        self.assertEqual(out["diagnosis_code"], "E11.9")
        self.assertEqual(out["service_year"], 2026)
        # Input untouched.
        self.assertEqual(rec["city"], "Boston")
        self.assertEqual(rec["ssn"], "123-45-6789")

    def test_safe_harbor_record_strips_case_insensitively(self):
        out = safe_harbor_record(good_record(SSN="123-45-6789",
                                             City="Boston",
                                             Email="p@example.com"))
        for col in ("SSN", "City", "Email"):
            self.assertNotIn(col, out)

    def test_safe_harbor_record_all_dates_to_year(self):
        rec = good_record(admission_date="2026-03-10",
                          discharge_date="2026-03-12",
                          dob="1931-06-01", age=94)
        out = safe_harbor_record(rec)
        self.assertEqual(out["service_year"], 2026)
        self.assertEqual(out["admission_year"], 2026)
        self.assertEqual(out["discharge_year"], 2026)
        self.assertEqual(out["birth_year"], 1931)
        for col in ("service_date", "admission_date",
                    "discharge_date", "dob"):
            self.assertNotIn(col, out)
        self.assertEqual(out["age"], "90+")

    def test_safe_harbor_record_invalid_other_date_fails_closed(self):
        for bad in ({"admission_date": "03/10/2026"},
                    {"dob": "1931-02-30"}):
            with self.assertRaises(ValueError):
                safe_harbor_record(good_record(**bad))

    def test_safe_harbor_record_blank_date_dropped_not_kept(self):
        out = safe_harbor_record(good_record(admission_date=""))
        self.assertNotIn("admission_date", out)
        self.assertNotIn("admission_year", out)

    def test_safe_harbor_record_date_and_year_conflict_refused(self):
        with self.assertRaises(ValueError):
            safe_harbor_record(good_record(service_year=2025))


class TestQualityGates(unittest.TestCase):
    def test_valid_record_governed_with_hash(self):
        clean, reason = validate_record(good_record(), set())
        self.assertIsNone(reason)
        self.assertEqual(clean["member_hash"],
                         hash_member_id("M-100001"))
        self.assertEqual(clean["claim_amount"], 120.50)
        self.assertNotIn("patient_name", clean)

    def test_missing_field_quarantined(self):
        for field in ("member_id", "service_date", "claim_amount"):
            rec = good_record()
            rec[field] = ""
            _, reason = validate_record(rec, set())
            self.assertEqual(reason, QuarantineReason.MISSING_FIELD)

    def test_impossible_and_non_iso_dates_quarantined(self):
        for bad_date in ("2026-02-30", "05/03/2026", "not-a-date"):
            _, reason = validate_record(
                good_record(service_date=bad_date), set())
            self.assertEqual(reason, QuarantineReason.BAD_DATE)

    def test_invalid_amounts_quarantined(self):
        for bad_amount in ("-40.00", "0", "abc"):
            _, reason = validate_record(
                good_record(claim_amount=bad_amount), set())
            self.assertEqual(reason, QuarantineReason.BAD_AMOUNT)

    def test_non_finite_and_bool_amounts_quarantined(self):
        # NaN/inf parse as floats and NaN is not <= 0, so without a
        # finiteness check they governed; True is float 1.0 and
        # False is a present-but-falsy amount, so both quarantine
        # as invalid_amount, not missing.
        for bad_amount in ("nan", "NaN", "inf", "-inf",
                           float("nan"), float("inf"), True, False):
            clean, reason = validate_record(
                good_record(claim_amount=bad_amount), set())
            self.assertIsNone(clean, bad_amount)
            self.assertEqual(reason, QuarantineReason.BAD_AMOUNT,
                             bad_amount)

    def test_huge_amount_quarantined_not_raised(self):
        # float(10**400) raises OverflowError, not ValueError: a
        # huge int/Fraction amount from a JSON feed must quarantine
        # as invalid_amount, not crash the run.
        from fractions import Fraction
        for bad_amount in (10 ** 400, -(10 ** 400),
                           Fraction(10 ** 400, 1)):
            clean, reason = validate_record(
                good_record(claim_amount=bad_amount), set())
            self.assertIsNone(clean)
            self.assertEqual(reason, QuarantineReason.BAD_AMOUNT)

    def test_huge_amount_does_not_crash_pipeline(self):
        result = run_pipeline(
            [good_record(claim_amount=10 ** 400), good_record()])
        self.assertEqual(result["governed_count"], 1)
        self.assertEqual(result["reasons"],
                         {QuarantineReason.BAD_AMOUNT: 1})

    def test_non_string_date_quarantined_not_raised(self):
        # A JSON feed can hand over an int date; that must quarantine
        # the one record, not crash the run with TypeError.
        for bad_date in (20260101, 2026.0101, ["2026-01-01"]):
            clean, reason = validate_record(
                good_record(service_date=bad_date), set())
            self.assertIsNone(clean, bad_date)
            self.assertEqual(reason, QuarantineReason.BAD_DATE,
                             bad_date)
        result = run_pipeline(
            [good_record(service_date=20260101), good_record()])
        self.assertEqual(result["governed_count"], 1)
        self.assertEqual(result["reasons"],
                         {QuarantineReason.BAD_DATE: 1})

    def test_int_member_id_governs_and_dedupes_with_string_form(self):
        # JSON feeds often carry numeric IDs: an int ID governs,
        # hashed as its decimal string form, so 123 and "123" are
        # the same member for dedupe. hash_member_id fails closed
        # (ValueError) on types with no usable identity.
        self.assertEqual(hash_member_id(123), hash_member_id("123"))
        for bad_id in (True, 1.5, ["M-1"], {"a": 1}, b"M-1", None):
            with self.assertRaises(ValueError):
                hash_member_id(bad_id)
        result = run_pipeline([good_record(member_id=123),
                               good_record(member_id="123")])
        self.assertEqual(result["governed_count"], 1)
        self.assertEqual(result["reasons"],
                         {QuarantineReason.DUPLICATE: 1})

    def test_blank_or_non_string_member_id_and_non_dict_record(self):
        # A blank ID governed under a hash of spaces, and a
        # list/dict/bytes ID or a non-dict row crashed the whole
        # run with AttributeError; all quarantine as missing now,
        # and the quarantine export writes them without crashing.
        for bad_id in ("   ", ["M-1"], {"a": 1}, b"M-1", True, 1.5):
            clean, reason = validate_record(
                good_record(member_id=bad_id), set())
            self.assertIsNone(clean, bad_id)
            self.assertEqual(reason, QuarantineReason.MISSING_FIELD,
                             bad_id)
        result = run_pipeline([None, ["x"], good_record()])
        self.assertEqual(result["governed_count"], 1)
        self.assertEqual(result["reasons"],
                         {QuarantineReason.MISSING_FIELD: 2})
        with tempfile.TemporaryDirectory() as tmp:
            for mode in ("standard", "safe_harbor"):
                path = Path(tmp) / (mode + ".csv")
                write_quarantine_csv(path, result["quarantined"],
                                     export_mode=mode)
                rows = list(csv.DictReader(
                    io.StringIO(path.read_text())))
                self.assertEqual(len(rows), 2)
                self.assertTrue(all(
                    row["member_hash"] == "" for row in rows))

    def test_exact_duplicate_quarantined_second_time(self):
        seen = set()
        clean, reason = validate_record(good_record(), seen)
        self.assertIsNone(reason)
        _, reason2 = validate_record(good_record(), seen)
        self.assertEqual(reason2, QuarantineReason.DUPLICATE)


class TestAuditLog(unittest.TestCase):
    def test_writes_one_json_line_per_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.jsonl"
            log = AuditLog(path)
            log.write("governed", "abc123")
            log.write("quarantined", "redacted",
                      QuarantineReason.BAD_DATE)
            entries = [json.loads(line) for line in
                       path.read_text().splitlines()]
            self.assertEqual(len(entries), 2)
            self.assertEqual(entries[0]["action"], "governed")
            self.assertEqual(entries[1]["reason"],
                             QuarantineReason.BAD_DATE)

    def test_summary_tallies_by_action_and_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.jsonl"
            log = AuditLog(path)
            self.assertEqual(log.summary(), {"total": 0,
                                             "by_action": {},
                                             "by_reason": {}})
            log.write("governed", "abc123")
            log.write("quarantined", "redacted",
                      QuarantineReason.BAD_DATE)
            log.write("quarantined", "redacted",
                      QuarantineReason.BAD_DATE)
            log.write("quarantined", "redacted",
                      QuarantineReason.BAD_AMOUNT)
            self.assertEqual(log.summary(), {
                "total": 4,
                "by_action": {"governed": 1, "quarantined": 3},
                "by_reason": {QuarantineReason.BAD_DATE: 2,
                              QuarantineReason.BAD_AMOUNT: 1},
            })

    def test_entries_carry_utc_timestamp_and_read_back(self):
        from datetime import datetime
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.jsonl"
            log = AuditLog(path)
            self.assertEqual(log.entries(), [])  # no trail yet
            log.write("governed", "abc123")
            entries = log.entries()
            self.assertEqual(len(entries), 1)
            # Timestamp parses and is UTC (offset-aware, +00:00).
            ts = datetime.fromisoformat(entries[0]["timestamp"])
            self.assertIsNotNone(ts.tzinfo)
            self.assertEqual(entries[0]["action"], "governed")

    def test_hash_chain_verifies_and_detects_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.jsonl"
            log = AuditLog(path)
            self.assertEqual(log.verify_chain(),
                             {"valid": True, "entries": 0,
                              "broken_at": None})
            log.write("governed", "abc123")
            log.write("quarantined", "redacted",
                      QuarantineReason.BAD_DATE)
            log.write("governed", "def456")
            self.assertEqual(log.verify_chain(),
                             {"valid": True, "entries": 3,
                              "broken_at": None})
            entries = log.entries()
            self.assertEqual(entries[0]["prev_hash"], "0" * 64)
            self.assertEqual(entries[1]["prev_hash"],
                             entries[0]["entry_hash"])
            # Editing an earlier entry breaks the chain there,
            # instead of reading back clean.
            lines = path.read_text().splitlines()
            edited = json.loads(lines[0])
            edited["action"] = "quarantined"
            lines[0] = json.dumps(edited)
            path.write_text("\n".join(lines) + "\n")
            self.assertEqual(log.verify_chain(),
                             {"valid": False, "entries": 3,
                              "broken_at": 0})
            # Deleting a middle entry breaks it at the next entry.
            log2_path = Path(tmp) / "audit2.jsonl"
            log2 = AuditLog(log2_path)
            for member in ("a", "b", "c"):
                log2.write("governed", member)
            kept = log2_path.read_text().splitlines()
            log2_path.write_text(
                "\n".join([kept[0], kept[2]]) + "\n")
            self.assertEqual(log2.verify_chain(),
                             {"valid": False, "entries": 2,
                              "broken_at": 1})

    def test_chain_extends_legacy_trail_and_refuses_corrupt(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.jsonl"
            # A pre-chain (legacy) entry, then chained appends.
            path.write_text(json.dumps({
                "timestamp": "2026-01-01T00:00:00+00:00",
                "action": "governed", "member_hash": "old",
                "reason": None}) + "\n")
            log = AuditLog(path)
            log.write("governed", "new")
            self.assertEqual(log.verify_chain(),
                             {"valid": True, "entries": 2,
                              "broken_at": None})
            # Tampering with the legacy entry after chaining is
            # detected at the first chained entry.
            lines = path.read_text().splitlines()
            legacy = json.loads(lines[0])
            legacy["member_hash"] = "tampered"
            lines[0] = json.dumps(legacy)
            path.write_text("\n".join(lines) + "\n")
            self.assertEqual(log.verify_chain(),
                             {"valid": False, "entries": 2,
                              "broken_at": 1})
            # A corrupt trail neither verifies nor accepts appends.
            corrupt = Path(tmp) / "corrupt.jsonl"
            corrupt.write_text("not json\n")
            bad_log = AuditLog(corrupt)
            self.assertEqual(bad_log.verify_chain(),
                             {"valid": False, "entries": 1,
                              "broken_at": 0})
            with self.assertRaises(ValueError):
                bad_log.write("governed", "abc123")


class TestConfig(unittest.TestCase):
    def test_defaults_are_secure(self):
        cfg = default_pipeline_config()
        self.assertEqual(validate_config(cfg), [])
        self.assertTrue(is_secure(cfg))

    def test_each_insecure_override_is_flagged(self):
        for bad in ({"encryption_at_rest": False},
                    {"audit_enabled": False},
                    {"quarantine_on_failure": False},
                    {"log_phi": True}):
            cfg = default_pipeline_config()
            cfg.update(bad)
            self.assertFalse(is_secure(cfg))
            self.assertEqual(len(validate_config(cfg)), 1)

    def test_defaults_are_fresh_copies(self):
        a = default_pipeline_config()
        a["log_phi"] = True
        self.assertTrue(is_secure(default_pipeline_config()))


class TestPipeline(unittest.TestCase):
    def test_run_governs_good_and_quarantines_bad(self):
        result = run_pipeline([
            good_record(),
            good_record(service_date="2026-02-30"),
            good_record(claim_amount="-5"),
        ])
        self.assertEqual(result["records_in"], 3)
        self.assertEqual(len(result["governed"]), 1)
        self.assertEqual(len(result["quarantined"]), 2)
        self.assertEqual(result["reasons"],
                         {QuarantineReason.BAD_DATE: 1,
                          QuarantineReason.BAD_AMOUNT: 1})
        self.assertNotIn("patient_name", result["governed"][0])

    def test_run_reports_governed_and_quarantined_counts(self):
        result = run_pipeline([
            good_record(),
            good_record(service_date="2026-02-30"),
            good_record(claim_amount="-5"),
        ])
        self.assertEqual(result["governed_count"], 1)
        self.assertEqual(result["quarantined_count"], 2)
        self.assertEqual(result["governed_count"]
                         + result["quarantined_count"],
                         result["records_in"])

    def test_summarize_run_reports_counts_and_rate(self):
        result = run_pipeline([
            good_record(),
            good_record(service_date="2026-02-30"),
        ])
        summary = summarize_run(result)
        self.assertEqual(summary["records_in"], 2)
        self.assertEqual(summary["governed_count"], 1)
        self.assertEqual(summary["quarantined_count"], 1)
        self.assertAlmostEqual(summary["quarantine_rate"], 0.5)
        self.assertEqual(summary["reasons"],
                         {QuarantineReason.BAD_DATE: 1})
        # Empty run: rate is 0.0, not a division error.
        empty = summarize_run({"records_in": 0, "governed_count": 0,
                               "quarantined_count": 0, "reasons": {}})
        self.assertEqual(empty["quarantine_rate"], 0.0)

    def test_run_refuses_insecure_config(self):
        cfg = default_pipeline_config()
        cfg["log_phi"] = True
        with self.assertRaises(ValueError):
            run_pipeline([good_record()], config=cfg)

    def test_run_writes_one_audit_entry_per_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.jsonl"
            result = run_pipeline([good_record(),
                                   good_record(service_date="")],
                                  audit_log=AuditLog(path))
            entries = [json.loads(line) for line in
                       path.read_text().splitlines()]
            self.assertEqual(len(entries), 2)
            self.assertEqual(entries[0]["action"], "governed")
            self.assertEqual(entries[1]["action"], "quarantined")
            self.assertEqual(entries[1]["member_hash"], "redacted")
            self.assertEqual(len(result["governed"]), 1)


class TestCsvIO(unittest.TestCase):
    def test_csv_rows_feed_run_pipeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text(
                "member_id,patient_name,service_date,claim_amount,"
                "diagnosis_code\n"
                "M-100001,Patient 1,2026-03-15,120.50,E11.9\n"
                "M-100002,Patient 2,2026-02-30,40.00,J45.909\n"
            )
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["claim_amount"], "120.50")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 1)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 1})

    def test_read_claims_csv_missing_column_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text(
                "member_id,service_date\n"
                "M-100001,2026-03-15\n"
            )
            with self.assertRaises(ValueError) as ctx:
                read_claims_csv(path)
            self.assertIn("claim_amount", str(ctx.exception))

    def test_read_claims_csv_empty_file_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty.csv"
            path.write_text("")
            with self.assertRaises(ValueError) as ctx:
                read_claims_csv(path)
            for col in ("member_id", "service_date", "claim_amount"):
                self.assertIn(col, str(ctx.exception))

    def test_read_claims_csv_tolerates_bom_and_padding(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            # Spreadsheet-style export: UTF-8 BOM plus whitespace
            # around headers and values.
            path.write_bytes(
                b"\xef\xbb\xbf member_id , service_date , "
                b"claim_amount , diagnosis_code \n"
                b" M-100001 , 2026-03-15 , 120.50 , E11.9 \n"
            )
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["member_id"], "M-100001")
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 1)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_skips_blank_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            # Trailing spreadsheet-export junk: a commas-only
            # line and a whitespace-only line between real rows.
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-03-15,120.50\n"
                            ",,\n"
                            "   \n"
                            "M-100002,2026-03-16,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["records_in"], 2)
            self.assertEqual(result["governed_count"], 2)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_strips_currency_formatting(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            # Spreadsheet-style amount: quoted because of the comma.
            path.write_text("member_id,service_date,claim_amount\n"
                            'M-100001,2026-03-15,"$1,200.50"\n')
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["claim_amount"], "1200.50")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 1)
            self.assertEqual(result["quarantined_count"], 0)
            self.assertEqual(result["governed"][0]["claim_amount"],
                             1200.50)

    def test_read_claims_csv_currency_garbage_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-03-15,$abc\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_AMOUNT: 1})

    def test_read_claims_csv_partial_row_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-03-15,\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.MISSING_FIELD: 1})

    def test_read_claims_csv_normalizes_slash_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/2026,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 1)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_slash_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02/30/2026,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 1})

    def test_read_claims_csv_normalizes_year_first_slash_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026/03/15,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 1)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_year_first_slash_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026/02/30,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 1})

    def test_read_claims_csv_normalizes_day_first_slash_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15/03/2026,120.50\n"
                            "M-100002,03/04/2026,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            # The US form keeps priority: an ambiguous slash date
            # still reads as MM/DD/YYYY, not DD/MM/YYYY.
            self.assertEqual(rows[1]["service_date"], "2026-03-04")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 2)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_day_first_slash_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,32/03/2026,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 1})

    def test_read_claims_csv_normalizes_slash_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/2026 10:30:00,120.50\n"
                            "M-100002,15/03/2026T09:00:00,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 2)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_slash_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02/30/2026 10:00:00,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 1})

    def test_read_claims_csv_normalizes_dot_separated_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 1)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_dot_separated_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.02.30,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 1})

    def test_read_claims_csv_normalizes_dot_separated_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15 10:30:00,120.50\n"
                            "M-100002,2026.03.16T09:00:00,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 2)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_dot_separated_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.02.30 10:00:00,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 1})

    def test_read_claims_csv_normalizes_tz_suffixed_dot_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15 10:30:00Z,120.50\n"
                            "M-100002,2026.03.16T09:00:00-04:00,200.00\n"
                            "M-100003,\"Sunday, 2026.03.17 10:30:00+05:30\",310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            self.assertEqual(rows[2]["service_date"], "2026-03-17")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 3)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_tz_suffixed_dot_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.02.30 10:00:00Z,120.50\n"
                            "M-100002,2026.03.15 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_space_separated_tz_dot_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15 10:30:00 +05:00,120.50\n"
                            "M-100002,2026.03.15 10:30:00 -0400,200.00\n"
                            "\"M-100003\",\"Sunday, 2026.03.16 10:30:00 Z\",310.00\n"
                            "M-100004,2026.03.15 10:30:00.123 +05:00,410.00\n"
                            "\"M-100005\",\"2026.03.15 10:30:00 +05:00 AM\",510.00\n"
                            "M-100006,2026.03.15T09:00:00 +05:00,610.00\n"
                            "M-100007,03.15.26 10:30:00 +05:00,710.00\n"
                            "M-100008,15.03.26 10:30:00 +05:30,810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-16")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            self.assertEqual(rows[6]["service_date"], "2026-03-15")
            self.assertEqual(rows[7]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 8)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_separated_tz_dot_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15 10:30:00 +99:99,120.50\n"
                            "M-100002,2026.02.30 10:00:00 +05:00,200.00\n"
                            "\"M-100003\",\"2026.03.15 10:30:00 +05:00 XM\",310.00\n"
                            "\"M-100004\",\"Funday, 2026.03.15 10:30:00 +05:00\",410.00\n"
                            "M-100005,2026.03.15 10:30:00 +25:00,510.00\n"
                            "M-100006,2026.03.15 10:30:00 +05:60,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_month_name_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar 15, 2026\",120.50\n"
                            "M-100002,15 March 2026,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 2)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_normalizes_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar 15, 2026 10:30:00\",120.50\n"
                            "M-100002,15 Mar 2026T09:00:00,200.00\n"
                            "M-100003,\"Sunday, Mar 15, 2026 10:30:00\",310.00\n"
                            "M-100004,\"Mon, 17-Mar-2026 10:30:00\",410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-17")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_month_name_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 2026 10:00:00\",120.50\n"
                            "M-100002,\"Mar 15, 2026 not-a-time\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_tz_suffixed_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar 15, 2026 10:30:00Z\",120.50\n"
                            "M-100002,15 Mar 2026T09:00:00-04:00,200.00\n"
                            "M-100003,\"Sunday, Mar 15, 2026 10:30:00+05:00\",310.00\n"
                            "M-100004,\"Mon, 17-Mar-2026 10:30:00Z\",410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-17")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_tz_suffixed_month_name_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 2026 10:00:00Z\",120.50\n"
                            "M-100002,\"Mar 15, 2026 10:30:00+99:99\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_tz_suffixed_slash_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/2026 10:30:00Z,120.50\n"
                            "M-100002,03/15/2026T09:00:00-04:00,200.00\n"
                            "M-100003,\"Sunday, 03/16/2026 10:30:00+05:30\",310.00\n"
                            "M-100004,15/03/2026 10:30:00Z,410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-16")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_tz_suffixed_slash_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02/30/2026 10:00:00Z,120.50\n"
                            "M-100002,03/15/2026 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_bad_month_name_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 2026\",120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 1})

    def test_read_claims_csv_normalizes_compact_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 1)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_compact_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260230,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 1})

    def test_read_claims_csv_normalizes_hyphenated_month_name_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15-Mar-2026,120.50\n"
                            "M-100002,Mar-16-2026,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 2)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_hyphenated_month_name_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,30-Feb-2026,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 1})

    def test_read_claims_csv_normalizes_numeric_hyphen_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-2026,120.50\n"
                            "M-100002,15-03-2026,200.00\n"
                            "M-100003,03-04-2026,310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            # The US form keeps priority: an ambiguous hyphen date
            # still reads as MM-DD-YYYY, not DD-MM-YYYY.
            self.assertEqual(rows[2]["service_date"], "2026-03-04")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 3)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_numeric_hyphen_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02-30-2026,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 1})

    def test_read_claims_csv_normalizes_weekday_prefixed_numeric_hyphen_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Sunday, 03-15-2026\",120.50\n"
                            "M-100002,\"Mon, 15-03-2026\",200.00\n"
                            "M-100003,\"Tues, 03-04-2026\",310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            # The US form keeps priority: an ambiguous hyphen date
            # still reads as MM-DD-YYYY, not DD-MM-YYYY.
            self.assertEqual(rows[2]["service_date"], "2026-03-04")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 3)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_weekday_prefixed_numeric_hyphen_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Monday, 02-30-2026\",120.50\n"
                            "M-100002,\"Funday, 03-15-2026\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_underscore_separated_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_03_15,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 1)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_underscore_separated_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_02_30,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 1})

    def test_read_claims_csv_normalizes_weekday_prefixed_underscore_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Sunday, 2026_03_15\",120.50\n"
                            "M-100002,\"Mon, 2026_03_16\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 2)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_weekday_prefixed_underscore_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Monday, 2026_02_30\",120.50\n"
                            "M-100002,\"Funday, 2026_03_15\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ordinal_month_name_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"March 15th, 2026\",120.50\n"
                            "M-100002,15th Mar 2026,200.00\n"
                            "M-100003,\"March 1st, 2026\",310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-01")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 3)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ordinal_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30th, 2026\",120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 1)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 1})

    def test_read_claims_csv_normalizes_weekday_prefixed_month_name_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Sunday, March 15, 2026\",120.50\n"
                            "M-100002,\"Mon, 16 Mar 2026\",200.00\n"
                            "M-100003,\"Sunday, March 1st, 2026\",310.00\n"
                            "M-100004,\"Tues, 17 Mar 2026\",410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            self.assertEqual(rows[2]["service_date"], "2026-03-01")
            self.assertEqual(rows[3]["service_date"], "2026-03-17")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_weekday_prefixed_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Monday, Feb 30, 2026\",120.50\n"
                            "M-100002,\"Funday, March 15, 2026\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_weekday_prefixed_iso_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Sunday, 2026-03-15\",120.50\n"
                            "M-100002,\"Mon, 2026-03-16\",200.00\n"
                            "M-100003,\"Tues, 2026-03-17 10:30:00\",310.00\n"
                            "M-100004,\"Sun, 2026-03-18T09:00:00\",410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            self.assertEqual(rows[2]["service_date"], "2026-03-17")
            self.assertEqual(rows[3]["service_date"], "2026-03-18")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_weekday_prefixed_iso_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Monday, 2026-02-30\",120.50\n"
                            "M-100002,\"Funday, 2026-03-15\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_weekday_prefixed_slash_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Sunday, 03/15/2026\",120.50\n"
                            "M-100002,\"Mon, 15/03/2026\",200.00\n"
                            "M-100003,\"Tues, 03/16/2026 10:30:00\",310.00\n"
                            "M-100004,\"Sun, 03/04/2026\",410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-16")
            # The US form keeps priority: an ambiguous slash date
            # still reads as MM/DD/YYYY, not DD/MM/YYYY.
            self.assertEqual(rows[3]["service_date"], "2026-03-04")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_weekday_prefixed_slash_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Monday, 02/30/2026\",120.50\n"
                            "M-100002,\"Funday, 03/15/2026\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_weekday_prefixed_dot_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Sunday, 2026.03.15\",120.50\n"
                            "M-100002,\"Mon, 2026.03.16\",200.00\n"
                            "M-100003,\"Tues, 2026.03.17\",310.00\n"
                            "M-100004,\"Sun, 2026.03.18\",410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            self.assertEqual(rows[2]["service_date"], "2026-03-17")
            self.assertEqual(rows[3]["service_date"], "2026-03-18")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_weekday_prefixed_dot_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Monday, 2026.02.30\",120.50\n"
                            "M-100002,\"Funday, 2026.03.15\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_weekday_prefixed_compact_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Sunday, 20260315\",120.50\n"
                            "M-100002,\"Mon, 20260316\",200.00\n"
                            "M-100003,\"Tues, 20260317\",310.00\n"
                            "M-100004,\"Sun, 20260318\",410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            self.assertEqual(rows[2]["service_date"], "2026-03-17")
            self.assertEqual(rows[3]["service_date"], "2026-03-18")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_weekday_prefixed_compact_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Monday, 20260230\",120.50\n"
                            "M-100002,\"Funday, 20260315\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_timezone_suffixed_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315 10:30:00Z,120.50\n"
                            "M-100002,20260316T09:00:00-04:00,200.00\n"
                            "M-100003,\"Sunday, 20260317 10:30:00+05:30\",310.00\n"
                            "M-100004,20260318T08:00:00+0500,410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            self.assertEqual(rows[2]["service_date"], "2026-03-17")
            self.assertEqual(rows[3]["service_date"], "2026-03-18")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_timezone_suffixed_compact_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260230 10:00:00Z,120.50\n"
                            "M-100002,20260315 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_space_separated_tz_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315 10:30:00 +05:00,120.50\n"
                            "M-100002,20260315 10:30:00 -0400,200.00\n"
                            "\"M-100003\",\"Sunday, 20260316 10:30:00 Z\",310.00\n"
                            "M-100004,20260315 10:30:00.123 +05:00,410.00\n"
                            "\"M-100005\",\"20260315 10:30:00 +05:00 AM\",510.00\n"
                            "M-100006,20260315T09:00:00 +05:00,610.00\n"
                            "M-100007,20260315 10:30 +05:00,710.00\n"
                            "M-100008,20260315 10:30:00 +0530,810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-16")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            self.assertEqual(rows[6]["service_date"], "2026-03-15")
            self.assertEqual(rows[7]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 8)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_separated_tz_compact_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315 10:30:00 +99:99,120.50\n"
                            "M-100002,20260230 10:00:00 +05:00,200.00\n"
                            "\"M-100003\",\"20260315 10:30:00 +05:00 XM\",310.00\n"
                            "\"M-100004\",\"Funday, 20260315 10:30:00 +05:00\",410.00\n"
                            "M-100005,20260315 10:30:00 +25:00,510.00\n"
                            "M-100006,20260315 10:30:00 +05:60,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_space_separated_tz_underscore_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_03_15 10:30:00 +05:00,120.50\n"
                            "M-100002,2026_03_15 10:30:00 -0400,200.00\n"
                            "\"M-100003\",\"Sunday, 2026_03_16 10:30:00 Z\",310.00\n"
                            "M-100004,2026_03_15 10:30:00.123 +05:00,410.00\n"
                            "\"M-100005\",\"2026_03_15 10:30:00 +05:00 AM\",510.00\n"
                            "M-100006,2026_03_15T09:00:00 +05:00,610.00\n"
                            "M-100007,2026_03_15 10:30 +05:00,710.00\n"
                            "M-100008,2026_03_15 10:30:00 +0530,810.00\n"
                            "M-100009,03_15_26 10:30:00 +05:00,910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-16")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            self.assertEqual(rows[6]["service_date"], "2026-03-15")
            self.assertEqual(rows[7]["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 9)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_separated_tz_underscore_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_03_15 10:30:00 +99:99,120.50\n"
                            "M-100002,2026_02_30 10:00:00 +05:00,200.00\n"
                            "\"M-100003\",\"2026_03_15 10:30:00 +05:00 XM\",310.00\n"
                            "\"M-100004\",\"Funday, 2026_03_15 10:30:00 +05:00\",410.00\n"
                            "M-100005,2026_03_15 10:30:00 +25:00,510.00\n"
                            "M-100006,2026_03_15 10:30:00 +05:60,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_space_separated_tz_numeric_hyphen_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-2026 10:30:00 +05:00,120.50\n"
                            "M-100002,03-15-2026 10:30:00 -0400,200.00\n"
                            "\"M-100003\",\"Sunday, 03-16-2026 10:30:00 Z\",310.00\n"
                            "M-100004,03-15-2026 10:30:00.123 +05:00,410.00\n"
                            "\"M-100005\",\"03-15-2026 10:30:00 +05:00 AM\",510.00\n"
                            "M-100006,03-15-2026T09:00:00 +05:00,610.00\n"
                            "M-100007,03-15-2026 10:30 +05:00,710.00\n"
                            "M-100008,03-15-2026 10:30:00 +0530,810.00\n"
                            "M-100009,03-15-26 10:30:00 +05:00,910.00\n"
                            "M-100010,15-03-2026 10:30:00 +05:00,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-16")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            self.assertEqual(rows[6]["service_date"], "2026-03-15")
            self.assertEqual(rows[7]["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-15")
            self.assertEqual(rows[9]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 10)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_separated_tz_numeric_hyphen_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-2026 10:30:00 +99:99,120.50\n"
                            "M-100002,02-30-2026 10:00:00 +05:00,200.00\n"
                            "\"M-100003\",\"03-15-2026 10:30:00 +05:00 XM\",310.00\n"
                            "\"M-100004\",\"Funday, 03-15-2026 10:30:00 +05:00\",410.00\n"
                            "M-100005,03-15-2026 10:30:00 +25:00,510.00\n"
                            "M-100006,03-15-2026 10:30:00 +05:60,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_fractional_second_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315 10:30:00.123Z,120.50\n"
                            "M-100002,20260316T09:00:00.5-04:00,200.00\n"
                            "M-100003,\"Sunday, 20260317 10:30:00.123456+05:30\",310.00\n"
                            "M-100004,20260318 10:30:00.999,410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            self.assertEqual(rows[2]["service_date"], "2026-03-17")
            self.assertEqual(rows[3]["service_date"], "2026-03-18")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_fractional_second_compact_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260230 10:00:00.123Z,120.50\n"
                            "M-100002,20260315 10:30:00.123+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_timezone_suffixed_underscore_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_03_15 10:30:00Z,120.50\n"
                            "M-100002,2026_03_16T09:00:00-04:00,200.00\n"
                            "M-100003,\"Sunday, 2026_03_17 10:30:00+05:30\",310.00\n"
                            "M-100004,2026_03_18T08:00:00+0500,410.00\n"
                            "M-100005,2026_03_19 10:30:00,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            self.assertEqual(rows[2]["service_date"], "2026-03-17")
            self.assertEqual(rows[3]["service_date"], "2026-03-18")
            self.assertEqual(rows[4]["service_date"], "2026-03-19")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_timezone_suffixed_underscore_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_02_30 10:00:00Z,120.50\n"
                            "M-100002,2026_03_15 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_fractional_second_underscore_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_03_15 10:30:00.123Z,120.50\n"
                            "M-100002,2026_03_16T09:00:00.5-04:00,200.00\n"
                            "M-100003,\"Sunday, 2026_03_17 10:30:00.123456+05:30\",310.00\n"
                            "M-100004,2026_03_18 10:30:00.999,410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            self.assertEqual(rows[2]["service_date"], "2026-03-17")
            self.assertEqual(rows[3]["service_date"], "2026-03-18")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_fractional_second_underscore_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_02_30 10:00:00.123Z,120.50\n"
                            "M-100002,2026_03_15 10:30:00.123+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_timezone_suffixed_numeric_hyphen_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-2026 10:30:00Z,120.50\n"
                            "M-100002,15-03-2026T09:00:00-04:00,200.00\n"
                            "M-100003,\"Sunday, 03-16-2026 10:30:00+05:30\",310.00\n"
                            "M-100004,03-18-2026T08:00:00+0500,410.00\n"
                            "M-100005,03-19-2026 10:30:00,510.00\n"
                            "M-100006,03-04-2026 10:30:00Z,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-16")
            self.assertEqual(rows[3]["service_date"], "2026-03-18")
            self.assertEqual(rows[4]["service_date"], "2026-03-19")
            # The US form keeps priority: an ambiguous hyphen
            # datetime still reads as MM-DD-YYYY.
            self.assertEqual(rows[5]["service_date"], "2026-03-04")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 6)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_timezone_suffixed_numeric_hyphen_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02-30-2026 10:00:00Z,120.50\n"
                            "M-100002,03-15-2026 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_fractional_second_numeric_hyphen_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-2026 10:30:00.123Z,120.50\n"
                            "M-100002,15-03-2026T09:00:00.5-04:00,200.00\n"
                            "M-100003,\"Sunday, 03-16-2026 10:30:00.123456+05:30\",310.00\n"
                            "M-100004,03-18-2026 10:30:00.999,410.00\n"
                            "M-100005,03-04-2026T08:00:00.25Z,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-16")
            self.assertEqual(rows[3]["service_date"], "2026-03-18")
            # The US form keeps priority: an ambiguous hyphen
            # datetime still reads as MM-DD-YYYY.
            self.assertEqual(rows[4]["service_date"], "2026-03-04")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_fractional_second_numeric_hyphen_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02-30-2026 10:00:00.123Z,120.50\n"
                            "M-100002,03-15-2026 10:30:00.123+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_fractional_second_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar 15, 2026 10:30:00.123Z\",120.50\n"
                            "M-100002,15 Mar 2026T09:00:00.5-04:00,200.00\n"
                            "M-100003,\"Sunday, March 16, 2026 10:30:00.123456+05:30\",310.00\n"
                            "M-100004,\"Mar 18, 2026 10:30:00.999\",410.00\n"
                            "M-100005,15-Mar-2026 08:00:00.25Z,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-16")
            self.assertEqual(rows[3]["service_date"], "2026-03-18")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_fractional_second_month_name_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 2026 10:00:00.123Z\",120.50\n"
                            "M-100002,\"Mar 15, 2026 10:30:00.123+99:99\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_t_separated_hyphenated_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15-Mar-2026T09:00:00,120.50\n"
                            "M-100002,Mar-15-2026T09:00:00Z,200.00\n"
                            "M-100003,15-Mar-2026T09:00:00.5-04:00,310.00\n"
                            "M-100004,Mar-15-2026T10:30:00.123456+05:30,410.00\n"
                            "M-100005,\"Sunday, 16-Mar-2026T09:00:00.123Z\",510.00\n"
                            "M-100006,March-15-2026T09:00:00,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-16")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 6)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_t_separated_hyphenated_month_name_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,30-Feb-2026T10:00:00.123Z,120.50\n"
                            "M-100002,Mar-15-2026T10:30:00.123+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ampm_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar 15, 2026 10:30:00 AM\",120.50\n"
                            "M-100002,\"15 Mar 2026 02:30 PM\",200.00\n"
                            "M-100003,\"March 15, 2026 10:30:00.123 AM\",310.00\n"
                            "M-100004,\"Sunday, Mar 16, 2026 09:00:00 pm\",410.00\n"
                            "M-100005,15-Mar-2026 10:30:00 AM,510.00\n"
                            "M-100006,\"Mar 15th, 2026 2:30pm\",610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 6)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_month_name_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 2026 10:00:00 AM\",120.50\n"
                            "M-100002,\"Mar 15, 2026 10:30:00 XM\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ampm_tz_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar 15, 2026 10:30:00 AM Z\",120.50\n"
                            "M-100002,\"15 Mar 2026T09:00:00 PM -04:00\",200.00\n"
                            "M-100003,\"Mar 15, 2026 10:30:00.123 AM +05:30\",310.00\n"
                            "M-100004,\"Sunday, Mar 16, 2026 10:30:00 am +05:30\",410.00\n"
                            "M-100005,\"Mar 15, 2026 10:30:00Z AM\",510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_tz_month_name_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 2026 10:00:00 AM Z\",120.50\n"
                            "M-100002,\"Mar 15, 2026 10:30:00 AM +99:99\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_two_digit_year_slash_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/26,120.50\n"
                            "M-100002,15/03/26,200.00\n"
                            "M-100003,03/15/26 10:30:00,310.00\n"
                            "M-100004,15/03/26T09:00:00.5-04:00,410.00\n"
                            "M-100005,\"Sunday, 03/16/26 10:30:00 am +05:30\",510.00\n"
                            "M-100006,03/15/99,610.00\n"
                            "M-100007,26/03/15,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-16")
            # The %y pivot reads 69-99 as 1969-1999.
            self.assertEqual(rows[5]["service_date"], "1999-03-15")
            # A leading component above 12 reads day-first under
            # the standing US-first order, so 26/03/15 is
            # 26 Mar 2015 — there is no separate year-first
            # two-digit form.
            self.assertEqual(rows[6]["service_date"], "2015-03-26")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_two_digit_year_slash_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02/30/26,120.50\n"
                            "M-100002,03/15/26 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_two_digit_year_dot_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03.15.26,120.50\n"
                            "M-100002,15.03.26,200.00\n"
                            "M-100003,03.15.26 10:30:00,310.00\n"
                            "M-100004,15.03.26T09:00:00.5-04:00,410.00\n"
                            "M-100005,\"Sunday, 03.16.26 10:30:00 am +05:30\",510.00\n"
                            "M-100006,03.15.99,610.00\n"
                            "M-100007,26.03.15,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-16")
            # The %y pivot reads 69-99 as 1969-1999.
            self.assertEqual(rows[5]["service_date"], "1999-03-15")
            # A leading component above 12 reads day-first under
            # the standing US-first order, so 26.03.15 is
            # 26 Mar 2015 — there is no separate year-first
            # two-digit form.
            self.assertEqual(rows[6]["service_date"], "2015-03-26")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_two_digit_year_dot_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02.30.26,120.50\n"
                            "M-100002,03.15.26 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_four_digit_year_dot_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03.15.2026,120.50\n"
                            "M-100002,15.03.2026,200.00\n"
                            "M-100003,03.15.2026 10:30:00,310.00\n"
                            "M-100004,15.03.2026T09:00:00.5-04:00,410.00\n"
                            "M-100005,\"Sunday, 03.16.2026 10:30:00 am +05:30\",510.00\n"
                            "M-100006,03.15.1999,610.00\n"
                            "M-100007,26.03.2015,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-16")
            self.assertEqual(rows[5]["service_date"], "1999-03-15")
            # A leading component above 12 reads day-first under
            # the standing US-first order, so 26.03.2015 is
            # 26 Mar 2015 — there is no separate year-first
            # four-digit form.
            self.assertEqual(rows[6]["service_date"], "2015-03-26")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_four_digit_year_dot_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02.30.2026,120.50\n"
                            "M-100002,03.15.2026 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_four_digit_year_underscore_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03_15_2026,120.50\n"
                            "M-100002,15_03_2026,200.00\n"
                            "M-100003,03_15_2026 10:30:00,310.00\n"
                            "M-100004,15_03_2026T09:00:00.5-04:00,410.00\n"
                            "M-100005,\"Sunday, 03_16_2026 10:30:00 am +05:30\",510.00\n"
                            "M-100006,03_15_1999,610.00\n"
                            "M-100007,26_03_2015,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-16")
            self.assertEqual(rows[5]["service_date"], "1999-03-15")
            # A leading component above 12 reads day-first under
            # the standing US-first order, so 26_03_2015 is
            # 26 Mar 2015 — there is no separate year-first
            # four-digit form.
            self.assertEqual(rows[6]["service_date"], "2015-03-26")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_four_digit_year_underscore_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02_30_2026,120.50\n"
                            "M-100002,03_15_2026 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_four_digit_year_compact_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03152026,120.50\n"
                            "M-100002,15032026,200.00\n"
                            "M-100003,03152026 10:30:00,310.00\n"
                            "M-100004,15032026T09:00:00.5-04:00,410.00\n"
                            "M-100005,\"Sunday, 03162026 10:30:00 am +05:30\",510.00\n"
                            "M-100006,03151999,610.00\n"
                            "M-100007,26032015,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-16")
            self.assertEqual(rows[5]["service_date"], "1999-03-15")
            # A leading component above 12 reads day-first under
            # the standing US-first order, so 26032015 is
            # 26 Mar 2015 — there is no separate year-first
            # four-digit form.
            self.assertEqual(rows[6]["service_date"], "2015-03-26")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_four_digit_year_compact_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02302026,120.50\n"
                            "M-100002,03152026 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_zero_pads_sub_thousand_year_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,01120315,120.50\n"
                            "M-100002,03150112,200.00\n"
                            "M-100003,0112/03/15,310.00\n"
                            "M-100004,03/15/0112,410.00\n"
                            "M-100005,0112.03.15,510.00\n"
                            "M-100006,03_15_0112,610.00\n"
                            "M-100007,0112-03-15 10:30:00,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "0112-03-15")
            # "03150112" is ambiguous: the year-first compact
            # reading (0315-01-12) is a real date and keeps
            # priority over the non-year-first reading, so the
            # short year is the 0315 one, padded back to four
            # digits the same way.
            self.assertEqual(rows[1]["service_date"], "0315-01-12")
            self.assertEqual(rows[2]["service_date"], "0112-03-15")
            self.assertEqual(rows[3]["service_date"], "0112-03-15")
            self.assertEqual(rows[4]["service_date"], "0112-03-15")
            self.assertEqual(rows[5]["service_date"], "0112-03-15")
            self.assertEqual(rows[6]["service_date"], "0112-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_sub_thousand_year_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,0112-02-30,120.50\n"
                            "M-100002,02/30/0112,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_two_digit_year_hyphen_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-26,120.50\n"
                            "M-100002,15-03-26,200.00\n"
                            "M-100003,03-15-26 10:30:00,310.00\n"
                            "M-100004,15-03-26T09:00:00.5-04:00,410.00\n"
                            "M-100005,\"Sunday, 03-16-26 10:30:00 am +05:30\",510.00\n"
                            "M-100006,03-15-99,610.00\n"
                            "M-100007,26-03-15,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-16")
            # The %y pivot reads 69-99 as 1969-1999.
            self.assertEqual(rows[5]["service_date"], "1999-03-15")
            # A leading component above 12 reads day-first under
            # the standing US-first order, so 26-03-15 is
            # 26 Mar 2015 — there is no separate year-first
            # two-digit form.
            self.assertEqual(rows[6]["service_date"], "2015-03-26")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_two_digit_year_hyphen_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02-30-26,120.50\n"
                            "M-100002,03-15-26 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_two_digit_year_underscore_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03_15_26,120.50\n"
                            "M-100002,15_03_26,200.00\n"
                            "M-100003,03_15_26 10:30:00,310.00\n"
                            "M-100004,15_03_26T09:00:00.5-04:00,410.00\n"
                            "M-100005,\"Sunday, 03_16_26 10:30:00 am +05:30\",510.00\n"
                            "M-100006,03_15_99,610.00\n"
                            "M-100007,26_03_15,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-16")
            # The %y pivot reads 69-99 as 1969-1999.
            self.assertEqual(rows[5]["service_date"], "1999-03-15")
            # A leading component above 12 reads day-first under
            # the standing US-first order, so 26_03_15 is
            # 26 Mar 2015 — there is no separate year-first
            # two-digit form.
            self.assertEqual(rows[6]["service_date"], "2015-03-26")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_two_digit_year_underscore_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02_30_26,120.50\n"
                            "M-100002,03_15_26 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_two_digit_year_month_name_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar 15, 26\",120.50\n"
                            "M-100002,15 Mar 26,200.00\n"
                            "M-100003,15-Mar-26,310.00\n"
                            "M-100004,Mar-15-26 10:30:00,410.00\n"
                            "M-100005,\"Sunday, March 16, 26 10:30:00 am +05:30\",510.00\n"
                            "M-100006,\"Mar 15, 99\",610.00\n"
                            "M-100007,\"March 15th, 26\",710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-16")
            # The %y pivot reads 69-99 as 1969-1999.
            self.assertEqual(rows[5]["service_date"], "1999-03-15")
            # The ordinal suffix is stripped before parsing.
            self.assertEqual(rows[6]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_two_digit_year_month_name_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 26\",120.50\n"
                            "M-100002,\"Mar 15, 26 10:30:00+99:99\",200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_two_digit_year_compact_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,031526,120.50\n"
                            "M-100002,150326,200.00\n"
                            "M-100003,260315,310.00\n"
                            "M-100004,031526 10:30:00Z,410.00\n"
                            "M-100005,\"Sunday, 031626 10:30:00 am +05:30\",510.00\n"
                            "M-100006,031599,610.00\n"
                            "M-100007,031526 10:30:00.123Z,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            # A leading component above 12 reads day-first.
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2015-03-26")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-16")
            # The %y pivot reads 69-99 as 1969-1999.
            self.assertEqual(rows[5]["service_date"], "1999-03-15")
            self.assertEqual(rows[6]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_two_digit_year_compact_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,023026,120.50\n"
                            "M-100002,031526 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_space_separated_tz_two_digit_year_compact(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,031526 10:30:00 +05:00,120.50\n"
                            "M-100002,031526 10:30:00 -0400,200.00\n"
                            "M-100003,031526 10:30:00 Z,310.00\n"
                            "M-100004,150326 10:30:00 +05:00,410.00\n"
                            "M-100005,031526 10:30:00.123 +05:30,510.00\n"
                            "M-100006,031526T10:30:00 +05:00,610.00\n"
                            "M-100007,\"Sunday, 031626 10:30:00 +05:30\",710.00\n"
                            "M-100008,031526 10:30:00 +05:00 AM,810.00\n"
                            "M-100009,031526 10:30 +05:00,910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            # A leading component above 12 reads day-first.
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            self.assertEqual(rows[6]["service_date"], "2026-03-16")
            # The suffix before the marker governs too.
            self.assertEqual(rows[7]["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 9)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_separated_tz_two_digit_year_compact(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,023026 10:30:00 +05:00,120.50\n"
                            "M-100002,031526 10:30:00 +99:99,200.00\n"
                            "M-100003,031526 10:30:00 +25:00,310.00\n"
                            "M-100004,\"Funday, 031526 10:30:00 +05:00\",410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 4)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 4})

    def test_read_claims_csv_normalizes_plain_two_digit_year_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,260315 10:30:00,120.50\n"
                            "M-100002,031526 10:30:00,200.00\n"
                            "M-100003,031526T09:00:00,310.00\n"
                            "M-100004,031526 10:30,410.00\n"
                            "M-100005,\"Sunday, 031626 10:30:00\",510.00\n"
                            "M-100006,031526T09:00,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            # A leading component above 12 reads day-first.
            self.assertEqual(rows[0]["service_date"], "2015-03-26")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-16")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 6)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_plain_two_digit_year_compact_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,023026 10:00:00,120.50\n"
                            "M-100002,031526 10:30:00 XYZ,200.00\n"
                            "M-100003,\"Funday, 031526 10:30:00\",310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 3)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 3)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 3})

    def test_read_claims_csv_normalizes_epoch_timestamps(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,1710460800,120.50\n"
                            "M-100002,1710460800000,200.00\n"
                            "M-100003,1710500000,310.00\n"
                            "M-100004,946684800,410.00\n"
                            "M-100005,4102444800000,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2024-03-15")
            self.assertEqual(rows[1]["service_date"], "2024-03-15")
            # A non-midnight epoch still governs as its UTC date.
            self.assertEqual(rows[2]["service_date"], "2024-03-15")
            # Range bounds are inclusive: 2000-01-01 and 2100-01-01.
            self.assertEqual(rows[3]["service_date"], "2000-01-01")
            self.assertEqual(rows[4]["service_date"], "2100-01-01")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_normalizes_microsecond_epoch_timestamps(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,1710460800000000,120.50\n"
                            "M-100002,1710500000000000,200.00\n"
                            "M-100003,946684800000000,310.00\n"
                            "M-100004,4102444800000000,410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["service_date"], "2024-03-15")
            # A non-midnight epoch still governs as its UTC date.
            self.assertEqual(rows[1]["service_date"], "2024-03-15")
            # Range bounds are inclusive: 2000-01-01 and 2100-01-01.
            # The lower bound is fifteen digits, the upper sixteen.
            self.assertEqual(rows[2]["service_date"], "2000-01-01")
            self.assertEqual(rows[3]["service_date"], "2100-01-01")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_microsecond_epoch_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,9999999999999999,120.50\n"
                            "M-100002,171046080000000,200.00\n"
                            "M-100003,12345678901234,310.00\n"
                            "M-100004,17104608000000000,410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 4)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 4})

    def test_read_claims_csv_normalizes_nanosecond_epoch_timestamps(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,1710460800000000000,120.50\n"
                            "M-100002,1710500000000000000,200.00\n"
                            "M-100003,946684800000000000,310.00\n"
                            "M-100004,4102444800000000000,410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["service_date"], "2024-03-15")
            # A non-midnight epoch still governs as its UTC date.
            self.assertEqual(rows[1]["service_date"], "2024-03-15")
            # Range bounds are inclusive: 2000-01-01 and 2100-01-01.
            # The lower bound is eighteen digits, the upper nineteen.
            self.assertEqual(rows[2]["service_date"], "2000-01-01")
            self.assertEqual(rows[3]["service_date"], "2100-01-01")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_nanosecond_epoch_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,9999999999999999999,120.50\n"
                            "M-100002,171046080000000000,200.00\n"
                            "M-100003,123456789012345678,310.00\n"
                            "M-100004,17104608000000000000,410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 4)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 4})

    def test_read_claims_csv_normalizes_fractional_epoch_timestamps(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,1710460800.5,120.50\n"
                            "M-100002,1710460800000.25,200.00\n"
                            "M-100003,1710500000.999,310.00\n"
                            "M-100004,1710460800000000.5,410.00\n"
                            "M-100005,1710460800000000000.5,510.00\n"
                            "M-100006,946684800.0,610.00\n"
                            "M-100007,4102444800000.999,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2024-03-15")
            self.assertEqual(rows[1]["service_date"], "2024-03-15")
            # A non-midnight fractional epoch still governs as its
            # UTC date; the sub-second part never shifts the date.
            self.assertEqual(rows[2]["service_date"], "2024-03-15")
            self.assertEqual(rows[3]["service_date"], "2024-03-15")
            self.assertEqual(rows[4]["service_date"], "2024-03-15")
            # Range bounds are inclusive: 2000-01-01 and 2100-01-01.
            self.assertEqual(rows[5]["service_date"], "2000-01-01")
            self.assertEqual(rows[6]["service_date"], "2100-01-01")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_fractional_epoch_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,710460800.5,120.50\n"
                            "M-100002,9999999999999999999.5,200.00\n"
                            "M-100003,17104608000.5,310.00\n"
                            "M-100004,17104608000000.5,410.00\n"
                            "M-100005,17104608000000000.5,510.00\n"
                            "M-100006,1710460800.,610.00\n"
                            "M-100007,1710460800.5x,710.00\n"
                            "M-100008,.5,810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_ordinal_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026074,120.50\n"
                            "M-100002,2026-074,200.00\n"
                            "M-100003,2024366,310.00\n"
                            "M-100004,\"Sunday, 2026075\",410.00\n"
                            "M-100005,2026074 10:30:00Z,510.00\n"
                            "M-100006,2026-074T09:00:00-04:00,610.00\n"
                            "M-100007,2026074 10:30:00 AM,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            # Day 366 exists in leap year 2024: Dec 31.
            self.assertEqual(rows[2]["service_date"], "2024-12-31")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            self.assertEqual(rows[6]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ordinal_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026366,120.50\n"
                            "M-100002,2026-366,200.00\n"
                            "M-100003,2026000,310.00\n"
                            "M-100004,2026367,410.00\n"
                            "M-100005,\"Funday, 2026074\",510.00\n"
                            "M-100006,2026074 10:30:00+99:99,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_space_separated_tz_ordinal_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026074 10:30:00 +05:00,120.50\n"
                            "M-100002,2026-074 10:30:00 -0400,200.00\n"
                            "M-100003,2026074 10:30:00 Z,310.00\n"
                            "M-100004,\"Sunday, 2026075 10:30:00 +05:30\",410.00\n"
                            "M-100005,2026074 10:30:00.123 +05:00,510.00\n"
                            "M-100006,2026074 10:30 +05:00,610.00\n"
                            "M-100007,2026074 10:30:00 +05:00 AM,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            self.assertEqual(rows[6]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_separated_tz_ordinal_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026366 10:30:00 +05:00,120.50\n"
                            "M-100002,2026074 10:30:00 +25:00,200.00\n"
                            "M-100003,2026074 10:30:00 +99:99,310.00\n"
                            "M-100004,2026074 10:30:00 +05:60,410.00\n"
                            "M-100005,\"Funday, 2026074 10:30:00 +05:00\",510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_named_zone_iso_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-03-15 10:30:00 GMT,120.50\n"
                            "M-100002,2026-03-15T09:00:00 EST,200.00\n"
                            "M-100003,\"Sunday, 2026-03-15 10:30:00 GMT\",310.00\n"
                            "M-100004,2026-03-15 10:30:00.123 GMT,410.00\n"
                            "M-100005,2026-03-15 10:30 UTC,510.00\n"
                            "M-100006,2026-03-15 10:30:00 AM GMT,610.00\n"
                            "M-100007,2026-03-15 10:30:00 GMT AM,710.00\n"
                            "M-100008,2026-03-15 10:30:00 utc,810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 8)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_named_zone_iso_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-03-15 10:30:00 XYZ,120.50\n"
                            "M-100002,2026-02-30 10:00:00 GMT,200.00\n"
                            "M-100003,\"Funday, 2026-03-15 10:30:00 GMT\",310.00\n"
                            "M-100004,2026-03-15 10:30:00 AM XYZ,410.00\n"
                            "M-100005,2026-03-15 10:30:00 WEST,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_named_zone_slash_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/2026 10:30:00 GMT,120.50\n"
                            "M-100002,03/15/2026T09:00:00 EST,200.00\n"
                            "M-100003,\"Sunday, 03/15/2026 10:30:00 GMT\",310.00\n"
                            "M-100004,03/15/2026 10:30:00.123 GMT,410.00\n"
                            "M-100005,03/15/2026 10:30 GMT,510.00\n"
                            "M-100006,03/15/2026 10:30:00 AM GMT,610.00\n"
                            "M-100007,03/15/2026 10:30:00 GMT AM,710.00\n"
                            "M-100008,03/15/2026 10:30:00 utc,810.00\n"
                            "M-100009,15/03/2026 10:30:00 GMT,910.00\n"
                            "M-100010,2026/03/15 10:30:00 EST,1010.00\n"
                            "M-100011,03/15/26 10:30:00 GMT,1110.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 11)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 11)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_named_zone_slash_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/2026 10:30:00 XYZ,120.50\n"
                            "M-100002,02/30/2026 10:00:00 GMT,200.00\n"
                            "M-100003,\"Funday, 03/15/2026 10:30:00 GMT\",310.00\n"
                            "M-100004,03/15/2026 10:30:00 AM XYZ,410.00\n"
                            "M-100005,03/15/2026 10:30:00 WEST,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_named_zone_dot_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15 10:30:00 GMT,120.50\n"
                            "M-100002,2026.03.15T09:00:00 EST,200.00\n"
                            "M-100003,\"Sunday, 2026.03.15 10:30:00 GMT\",310.00\n"
                            "M-100004,2026.03.15 10:30:00.123 GMT,410.00\n"
                            "M-100005,2026.03.15 10:30 GMT,510.00\n"
                            "M-100006,2026.03.15 10:30:00 AM GMT,610.00\n"
                            "M-100007,2026.03.15 10:30:00 GMT AM,710.00\n"
                            "M-100008,2026.03.15 10:30:00 utc,810.00\n"
                            "M-100009,03.15.26 10:30:00 GMT,910.00\n"
                            "M-100010,2026.03.15 10:30:00 PST,1010.00\n"
                            "M-100011,15.03.26 10:30:00 GMT,1110.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 11)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 11)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_named_zone_dot_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15 10:30:00 XYZ,120.50\n"
                            "M-100002,2026.02.30 10:00:00 GMT,200.00\n"
                            "M-100003,\"Funday, 2026.03.15 10:30:00 GMT\",310.00\n"
                            "M-100004,2026.03.15 10:30:00 AM XYZ,410.00\n"
                            "M-100005,2026.03.15 10:30:00 WEST,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_named_zone_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315 10:30:00 GMT,120.50\n"
                            "M-100002,20260315T09:00:00 EST,200.00\n"
                            "M-100003,\"Sunday, 20260315 10:30:00 GMT\",310.00\n"
                            "M-100004,20260315 10:30:00.123 GMT,410.00\n"
                            "M-100005,20260315 10:30 GMT,510.00\n"
                            "M-100006,20260315 10:30:00 AM GMT,610.00\n"
                            "M-100007,20260315 10:30:00 GMT AM,710.00\n"
                            "M-100008,20260315 10:30:00 utc,810.00\n"
                            "M-100009,20260315T09:00:00 PDT,910.00\n"
                            "M-100010,20260315 10:30:00 PST,1010.00\n"
                            "M-100011,20260315 10:30:00 CST,1110.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 11)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 11)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_named_zone_compact_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315 10:30:00 XYZ,120.50\n"
                            "M-100002,20260230 10:00:00 GMT,200.00\n"
                            "M-100003,\"Funday, 20260315 10:30:00 GMT\",310.00\n"
                            "M-100004,20260315 10:30:00 AM XYZ,410.00\n"
                            "M-100005,20260315 10:30:00 WEST,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_named_zone_two_digit_year_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,031526 10:30:00 GMT,120.50\n"
                            "M-100002,031526T09:00:00 EST,200.00\n"
                            "M-100003,\"Sunday, 031526 10:30:00 GMT\",310.00\n"
                            "M-100004,031526 10:30:00.123 GMT,410.00\n"
                            "M-100005,031526 10:30 GMT,510.00\n"
                            "M-100006,031526 10:30:00 AM GMT,610.00\n"
                            "M-100007,031526 10:30:00 GMT AM,710.00\n"
                            "M-100008,031526 10:30:00 utc,810.00\n"
                            "M-100009,031526T09:00:00 PDT,910.00\n"
                            "M-100010,031526 10:30:00 PST,1010.00\n"
                            "M-100011,150326 10:30:00 GMT,1110.00\n"
                            "M-100012,031599 10:30:00 GMT,1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            for row in rows[:11]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[11]["service_date"], "1999-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_named_zone_two_digit_year_compact_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,031526 10:30:00 XYZ,120.50\n"
                            "M-100002,023026 10:00:00 GMT,200.00\n"
                            "M-100003,\"Funday, 031526 10:30:00 GMT\",310.00\n"
                            "M-100004,031526 10:30:00 AM XYZ,410.00\n"
                            "M-100005,031526 10:30:00 WEST,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_named_zone_ordinal_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026074 10:30:00 GMT,120.50\n"
                            "M-100002,2026-074T09:00:00 EST,200.00\n"
                            "M-100003,\"Sunday, 2026075 10:30:00 GMT\",310.00\n"
                            "M-100004,2026074 10:30:00.123 GMT,410.00\n"
                            "M-100005,2026074 10:30 GMT,510.00\n"
                            "M-100006,2026074 10:30:00 AM GMT,610.00\n"
                            "M-100007,2026074 10:30:00 GMT AM,710.00\n"
                            "M-100008,2026074 10:30:00 utc,810.00\n"
                            "M-100009,2026-074T09:00:00 PDT,910.00\n"
                            "M-100010,2026074 10:30:00 PST,1010.00\n"
                            "M-100011,2026075 10:30:00 GMT,1110.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 11)
            for row in rows:
                self.assertIn(row["service_date"],
                              ("2026-03-15", "2026-03-16"))
            # Day 074 of 2026 is March 15; day 075 is March 16.
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-16")
            self.assertEqual(rows[10]["service_date"], "2026-03-16")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 11)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_named_zone_ordinal_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026074 10:30:00 XYZ,120.50\n"
                            "M-100002,2026366 10:00:00 GMT,200.00\n"
                            "M-100003,\"Funday, 2026074 10:30:00 GMT\",310.00\n"
                            "M-100004,2026074 10:30:00 AM XYZ,410.00\n"
                            "M-100005,2026074 10:30:00 WEST,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_named_zone_underscore_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_03_15 10:30:00 GMT,120.50\n"
                            "M-100002,2026_03_15T09:00:00 EST,200.00\n"
                            "M-100003,\"Sunday, 2026_03_15 10:30:00 GMT\",310.00\n"
                            "M-100004,2026_03_15 10:30:00.123 GMT,410.00\n"
                            "M-100005,2026_03_15 10:30 GMT,510.00\n"
                            "M-100006,2026_03_15 10:30:00 AM GMT,610.00\n"
                            "M-100007,2026_03_15 10:30:00 GMT AM,710.00\n"
                            "M-100008,2026_03_15 10:30:00 utc,810.00\n"
                            "M-100009,03_15_26 10:30:00 GMT,910.00\n"
                            "M-100010,2026_03_15 10:30:00 PST,1010.00\n"
                            "M-100011,15_03_26 10:30:00 GMT,1110.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 11)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 11)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_named_zone_underscore_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_03_15 10:30:00 XYZ,120.50\n"
                            "M-100002,2026_02_30 10:00:00 GMT,200.00\n"
                            "M-100003,\"Funday, 2026_03_15 10:30:00 GMT\",310.00\n"
                            "M-100004,2026_03_15 10:30:00 AM XYZ,410.00\n"
                            "M-100005,2026_03_15 10:30:00 WEST,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_named_zone_hyphen_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-2026 10:30:00 GMT,120.50\n"
                            "M-100002,03-15-2026T09:00:00 EST,200.00\n"
                            "M-100003,\"Sunday, 03-15-2026 10:30:00 GMT\",310.00\n"
                            "M-100004,03-15-2026 10:30:00.123 GMT,410.00\n"
                            "M-100005,03-15-2026 10:30 GMT,510.00\n"
                            "M-100006,03-15-2026 10:30:00 AM GMT,610.00\n"
                            "M-100007,03-15-2026 10:30:00 GMT AM,710.00\n"
                            "M-100008,03-15-2026 10:30:00 utc,810.00\n"
                            "M-100009,15-03-2026 10:30:00 PST,910.00\n"
                            "M-100010,03-15-26 10:30:00 GMT,1010.00\n"
                            "M-100011,15-03-26 10:30:00 GMT,1110.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 11)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 11)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_named_zone_hyphen_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-2026 10:30:00 XYZ,120.50\n"
                            "M-100002,02-30-2026 10:00:00 GMT,200.00\n"
                            "M-100003,\"Funday, 03-15-2026 10:30:00 GMT\",310.00\n"
                            "M-100004,03-15-2026 10:30:00 AM XYZ,410.00\n"
                            "M-100005,03-15-2026 10:30:00 WEST,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_iso_week_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11-1,120.50\n"
                            "M-100002,2026W111,200.00\n"
                            "M-100003,2026-W11,310.00\n"
                            "M-100004,\"Sunday, 2026-W11-2\",410.00\n"
                            "M-100005,2026-W11-1 10:30:00Z,510.00\n"
                            "M-100006,2026-W11-1T09:00:00.123-04:00,610.00\n"
                            "M-100007,2026-W11-3 10:30:00,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2026-03-09")
            self.assertEqual(rows[1]["service_date"], "2026-03-09")
            # Week alone is its Monday.
            self.assertEqual(rows[2]["service_date"], "2026-03-09")
            # Weekday label is a label, not the date: W11-2 is Tuesday.
            self.assertEqual(rows[3]["service_date"], "2026-03-10")
            self.assertEqual(rows[4]["service_date"], "2026-03-09")
            self.assertEqual(rows[5]["service_date"], "2026-03-09")
            self.assertEqual(rows[6]["service_date"], "2026-03-11")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_normalizes_trailing_period_iso_week_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11-1.,120.50\n"
                            "M-100002,2026-W11-7.,200.00\n"
                            "M-100003,2026W111.,310.00\n"
                            "M-100004,2026W117.,410.00\n"
                            "M-100005,2026-W11.,510.00\n"
                            "M-100006,2026W11.,610.00\n"
                            "M-100007,\"Sunday, 2026-W11-7.\",710.00\n"
                            "M-100008,2026-W11-1 10:30:00.,810.00\n"
                            "M-100009,2026-W11-1 10:30:00 AM.,910.00\n"
                            "M-100010,2026-W11-1T103000.,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            self.assertEqual(rows[0]["service_date"], "2026-03-09")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-09")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            # Week alone is its Monday, trailing period included.
            self.assertEqual(rows[4]["service_date"], "2026-03-09")
            self.assertEqual(rows[5]["service_date"], "2026-03-09")
            self.assertEqual(rows[6]["service_date"], "2026-03-15")
            self.assertEqual(rows[7]["service_date"], "2026-03-09")
            self.assertEqual(rows[8]["service_date"], "2026-03-09")
            self.assertEqual(rows[9]["service_date"], "2026-03-09")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 10)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_iso_week_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2025-W53-1,120.50\n"
                            "M-100002,2026-W00-1,200.00\n"
                            "M-100003,2026-W11-8,310.00\n"
                            "M-100004,2026-W54-1,410.00\n"
                            "M-100005,\"Funday, 2026-W11-1\",510.00\n"
                            "M-100006,2026-W11-1 10:30:00+99:99,610.00\n"
                            "M-100007,2026-W1-8,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 7)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 7})

    def test_read_claims_csv_bad_trailing_period_iso_week_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11-1..,120.50\n"
                            "M-100002,2026-W11-8.,200.00\n"
                            "M-100003,2026-W11-0.,310.00\n"
                            "M-100004,2026-W54-1.,410.00\n"
                            "M-100005,\"Funday, 2026-W11-1.\",510.00\n"
                            "M-100006,2026-W11-1.10:30:00,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_trailing_period_two_digit_year_iso_week_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,26-W11-1.,120.50\n"
                            "M-100002,26-W11-7.,200.00\n"
                            "M-100003,26W111.,310.00\n"
                            "M-100004,26W117.,410.00\n"
                            "M-100005,26-W11.,510.00\n"
                            "M-100006,26W11.,610.00\n"
                            "M-100007,\"Sunday, 26-W11-7.\",710.00\n"
                            "M-100008,26-W11-1 10:30:00.,810.00\n"
                            "M-100009,26-W11-1 10:30:00 AM.,910.00\n"
                            "M-100010,26W111T103000.,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            self.assertEqual(rows[0]["service_date"], "2026-03-09")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-09")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            # Week alone is its Monday, trailing period included.
            self.assertEqual(rows[4]["service_date"], "2026-03-09")
            self.assertEqual(rows[5]["service_date"], "2026-03-09")
            self.assertEqual(rows[6]["service_date"], "2026-03-15")
            self.assertEqual(rows[7]["service_date"], "2026-03-09")
            self.assertEqual(rows[8]["service_date"], "2026-03-09")
            self.assertEqual(rows[9]["service_date"], "2026-03-09")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 10)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_trailing_period_two_digit_year_iso_week_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,26-W11-1..,120.50\n"
                            "M-100002,26-W11-8.,200.00\n"
                            "M-100003,26-W11-0.,310.00\n"
                            "M-100004,26-W54-1.,410.00\n"
                            "M-100005,\"Funday, 26-W11-1.\",510.00\n"
                            "M-100006,26-W11-1.10:30:00,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_hour_only_ampm_two_digit_year_iso_week_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,26-W11-1 10 AM,120.50\n"
                            "M-100002,26-W11-7 10 AM,200.00\n"
                            "M-100003,26W111 10 AM,310.00\n"
                            "M-100004,26-W11-1 10 PM,410.00\n"
                            "M-100005,26-W11-1 10 AM GMT,510.00\n"
                            "M-100006,26-W11-1 10 AM.,610.00\n"
                            "M-100007,26-W11 10 AM,710.00\n"
                            "M-100008,\"Sunday, 26-W11-7 10 AM\",810.00\n"
                            "M-100009,26-W11-1 1 AM,910.00\n"
                            "M-100010,26W111T10 AM,1010.00\n"
                            "M-100011,26-W11-1 10Z AM,1110.00\n"
                            "M-100012,26-W11 10 GMT AM,1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            # An hour-only AM/PM week-date datetime governs as its
            # calendar date; a week-only hour-only datetime governs
            # as its Monday; the hour is rewritten to a
            # minutes-bearing time first, so the marker strip and
            # the %H:%M formats govern it the same way.
            self.assertEqual(rows[0]["service_date"], "2026-03-09")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-09")
            self.assertEqual(rows[3]["service_date"], "2026-03-09")
            self.assertEqual(rows[4]["service_date"], "2026-03-09")
            self.assertEqual(rows[5]["service_date"], "2026-03-09")
            self.assertEqual(rows[6]["service_date"], "2026-03-09")
            self.assertEqual(rows[7]["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-09")
            self.assertEqual(rows[9]["service_date"], "2026-03-09")
            self.assertEqual(rows[10]["service_date"], "2026-03-09")
            self.assertEqual(rows[11]["service_date"], "2026-03-09")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_hour_only_ampm_two_digit_year_iso_week_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,26-W11-1 25 AM,120.50\n"
                            "M-100002,26-W11-1 10 XM,200.00\n"
                            "M-100003,26-W11-8 10 AM,310.00\n"
                            "M-100004,26-W54-1 10 AM,410.00\n"
                            "M-100005,25-W53-1 10 AM,510.00\n"
                            "M-100006,26-W11-1 10 AM XYZ,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_hour_only_ampm_four_digit_year_iso_week_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11-1 10 AM,120.50\n"
                            "M-100002,2026-W11-7 10 AM,200.00\n"
                            "M-100003,2026W111 10 AM,310.00\n"
                            "M-100004,2026-W11-1 10 PM,410.00\n"
                            "M-100005,2026-W11-1 10 AM GMT,510.00\n"
                            "M-100006,2026-W11-1 10 AM.,610.00\n"
                            "M-100007,2026-W11 10 AM,710.00\n"
                            "M-100008,\"Sunday, 2026-W11-7 10 AM\",810.00\n"
                            "M-100009,2026-W11-1 1 AM,910.00\n"
                            "M-100010,2026W111T10 AM,1010.00\n"
                            "M-100011,2026-W11-1 10Z AM,1110.00\n"
                            "M-100012,2026-W11 10 GMT AM,1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            # An hour-only AM/PM week-date datetime governs as its
            # calendar date; a week-only hour-only datetime governs
            # as its Monday; the hour is rewritten to a
            # minutes-bearing time first, so the marker strip and
            # the %H:%M formats govern it the same way.
            self.assertEqual(rows[0]["service_date"], "2026-03-09")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-09")
            self.assertEqual(rows[3]["service_date"], "2026-03-09")
            self.assertEqual(rows[4]["service_date"], "2026-03-09")
            self.assertEqual(rows[5]["service_date"], "2026-03-09")
            self.assertEqual(rows[6]["service_date"], "2026-03-09")
            self.assertEqual(rows[7]["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-09")
            self.assertEqual(rows[9]["service_date"], "2026-03-09")
            self.assertEqual(rows[10]["service_date"], "2026-03-09")
            self.assertEqual(rows[11]["service_date"], "2026-03-09")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_hour_only_ampm_four_digit_year_iso_week_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11-1 25 AM,120.50\n"
                            "M-100002,2026-W11-1 10 XM,200.00\n"
                            "M-100003,2026-W11-8 10 AM,310.00\n"
                            "M-100004,2026-W54-1 10 AM,410.00\n"
                            "M-100005,2025-W53-1 10 AM,510.00\n"
                            "M-100006,2026-W11-1 10 AM XYZ,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_hour_only_ampm_slash_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/2026 10 AM,120.50\n"
                            "M-100002,03/15/2026 10AM,200.00\n"
                            "M-100003,03/15/2026 10 am,310.00\n"
                            "M-100004,03/15/2026 1 AM,410.00\n"
                            "M-100005,03/15/2026 10 PM,510.00\n"
                            "M-100006,03/15/2026 10 AM.,610.00\n"
                            "M-100007,03/15/2026 10 AM Z,710.00\n"
                            "M-100008,03/15/2026 10 AM GMT,810.00\n"
                            "M-100009,03/15/2026 10Z AM,910.00\n"
                            "M-100010,03/15/2026T10 AM,1010.00\n"
                            "M-100011,15/03/2026 10 AM,1110.00\n"
                            "M-100012,\"Sunday, 03/15/2026 10 AM\",1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            # An hour-only AM/PM slash datetime governs as its date;
            # the hour is rewritten to a minutes-bearing time first,
            # so the marker strip and the %H:%M formats govern it
            # the same way.
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_hour_only_ampm_slash_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02/30/2026 10 AM,120.50\n"
                            "M-100002,03/15/2026 25 AM,200.00\n"
                            "M-100003,03/15/2026 10 XM,310.00\n"
                            "M-100004,03/15/2026 10 AM XYZ,410.00\n"
                            "M-100005,03/15/2026 10 AM +99:99,510.00\n"
                            "M-100006,03/15/2026 25:30:00 AM,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_hour_only_ampm_dot_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15 10 AM,120.50\n"
                            "M-100002,2026.03.15 10AM,200.00\n"
                            "M-100003,2026.03.15 1 AM,310.00\n"
                            "M-100004,2026.03.15 10 AM.,410.00\n"
                            "M-100005,2026.03.15 10 AM Z,510.00\n"
                            "M-100006,2026.03.15 10 AM GMT,610.00\n"
                            "M-100007,2026.03.15 10Z AM,710.00\n"
                            "M-100008,2026.03.15T10 AM,810.00\n"
                            "M-100009,03.15.2026 10 AM,910.00\n"
                            "M-100010,03.15.26 10 AM,1010.00\n"
                            "M-100011,\"Sunday, 2026.03.15 10 AM\",1110.00\n"
                            "M-100012,2026.03.15 10 AM +05:00,1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            # An hour-only AM/PM dot datetime governs as its date;
            # the hour is rewritten to a minutes-bearing time first,
            # so the marker strip and the %H:%M formats govern it
            # the same way.
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_hour_only_ampm_dot_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.02.30 10 AM,120.50\n"
                            "M-100002,2026.03.15 25 AM,200.00\n"
                            "M-100003,2026.03.15 10 XM,310.00\n"
                            "M-100004,2026.03.15 10 AM XYZ,410.00\n"
                            "M-100005,2026.03.15 10 AM +99:99,510.00\n"
                            "M-100006,2026.03.15 25:30:00 AM,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_space_separated_tz_week_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11-1 10:30:00 +05:00,120.50\n"
                            "M-100002,2026-W11-1 10:30:00 -0400,200.00\n"
                            "M-100003,2026-W11-1 10:30:00 Z,310.00\n"
                            "M-100004,\"Sunday, 2026-W11-2 10:30:00 +05:30\",410.00\n"
                            "M-100005,2026W111T09:00:00.123 +05:00,510.00\n"
                            "M-100006,2026-W11-3 10:30 +05:00,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[0]["service_date"], "2026-03-09")
            self.assertEqual(rows[1]["service_date"], "2026-03-09")
            self.assertEqual(rows[2]["service_date"], "2026-03-09")
            # Weekday label is a label, not the date: W11-2 is Tuesday.
            self.assertEqual(rows[3]["service_date"], "2026-03-10")
            self.assertEqual(rows[4]["service_date"], "2026-03-09")
            self.assertEqual(rows[5]["service_date"], "2026-03-11")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 6)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_separated_tz_week_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2025-W53-1 10:30:00 +05:00,120.50\n"
                            "M-100002,2026-W11-1 10:30:00 +25:00,200.00\n"
                            "M-100003,2026-W11-1 10:30:00 +99:99,310.00\n"
                            "M-100004,2026-W11-1 10:30:00 +05:60,410.00\n"
                            "M-100005,\"Funday, 2026-W11-1 10:30:00 +05:00\",510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_named_zone_week_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11-1 10:30:00 GMT,120.50\n"
                            "M-100002,2026-W11-1T09:00:00 EST,200.00\n"
                            "M-100003,2026-W11-1 10:30:00.123 UTC,310.00\n"
                            "M-100004,\"Sunday, 2026-W11-2 10:30:00 GMT\",410.00\n"
                            "M-100005,2026W111 10:30:00 GMT,510.00\n"
                            "M-100006,2026-W11-1 10:30 GMT,610.00\n"
                            "M-100007,2026-W11-1 10:30:00 utc,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["service_date"], "2026-03-09")
            self.assertEqual(rows[1]["service_date"], "2026-03-09")
            self.assertEqual(rows[2]["service_date"], "2026-03-09")
            # Weekday label is a label, not the date: W11-2 is Tuesday.
            self.assertEqual(rows[3]["service_date"], "2026-03-10")
            self.assertEqual(rows[4]["service_date"], "2026-03-09")
            self.assertEqual(rows[5]["service_date"], "2026-03-09")
            self.assertEqual(rows[6]["service_date"], "2026-03-09")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 7)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_named_zone_week_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11-1 10:30:00 XYZ,120.50\n"
                            "M-100002,2026-W11-1 10:30:00 WEST,200.00\n"
                            "M-100003,2025-W53-1 10:00:00 GMT,310.00\n"
                            "M-100004,2026-W11-8 10:30:00 GMT,410.00\n"
                            "M-100005,\"Funday, 2026-W11-1 10:30:00 GMT\",510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_ampm_week_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11-1 10:30:00 AM,120.50\n"
                            "M-100002,2026-W11-1T09:00:00 PM,200.00\n"
                            "M-100003,2026-W11-1 10:30:00.123 am,310.00\n"
                            "M-100004,\"Sunday, 2026-W11-2 09:00:00 pm\",410.00\n"
                            "M-100005,2026W111 10:30:00 AM,510.00\n"
                            "M-100006,2026-W11-1 10:30 AM,610.00\n"
                            "M-100007,2026-W11-1 10:30:00 PM GMT,710.00\n"
                            "M-100008,2026-W11-1T09:00:00 AM EST,810.00\n"
                            "M-100009,2026-W11-1 10:30:00Z AM,910.00\n"
                            "M-100010,2026-W11-1 10:30:00+05:30 PM,1010.00\n"
                            "M-100011,\"Sunday, 2026-W11-2 10:30:00 AM +05:30\",1110.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 11)
            self.assertEqual(rows[0]["service_date"], "2026-03-09")
            self.assertEqual(rows[1]["service_date"], "2026-03-09")
            self.assertEqual(rows[2]["service_date"], "2026-03-09")
            # Weekday label is a label, not the date: W11-2 is Tuesday.
            self.assertEqual(rows[3]["service_date"], "2026-03-10")
            self.assertEqual(rows[4]["service_date"], "2026-03-09")
            self.assertEqual(rows[5]["service_date"], "2026-03-09")
            self.assertEqual(rows[6]["service_date"], "2026-03-09")
            self.assertEqual(rows[7]["service_date"], "2026-03-09")
            self.assertEqual(rows[8]["service_date"], "2026-03-09")
            self.assertEqual(rows[9]["service_date"], "2026-03-09")
            self.assertEqual(rows[10]["service_date"], "2026-03-10")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 11)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_week_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11-1 10:30:00 XM,120.50\n"
                            "M-100002,2026-W11-1 10:30:00 AM XYZ,200.00\n"
                            "M-100003,2026-W11-1 10:30:00 AM +99:99,310.00\n"
                            "M-100004,2025-W53-1 10:00:00 AM Z,410.00\n"
                            "M-100005,2026-W11-8 10:30:00 AM,510.00\n"
                            "M-100006,\"Funday, 2026-W11-1 10:30:00 AM\",610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_space_separated_tz_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "\"M-100001\",\"Mar 15, 2026 10:30:00 +05:00\",120.50\n"
                            "M-100002,15 Mar 2026 10:30:00 -0400,200.00\n"
                            "\"M-100003\",\"Sunday, 15 Mar 2026 10:30:00 GMT\",310.00\n"
                            "M-100004,15 Mar 2026 10:30:00 EST,410.00\n"
                            "\"M-100005\",\"Mar 15, 2026 10:30:00 UTC\",510.00\n"
                            "\"M-100006\",\"Mar 15, 2026 10:30:00 Z\",610.00\n"
                            "M-100007,15 Mar 2026 10:30:00.123 GMT,710.00\n"
                            "\"M-100008\",\"Mar 15, 2026 10:30:00 AM GMT\",810.00\n"
                            "M-100009,15-Mar-2026 10:30:00 PDT,910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 9)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_separated_tz_month_name_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15 Mar 2026 10:30:00 XYZ,120.50\n"
                            "\"M-100002\",\"Mar 15, 2026 10:30:00 +99:99\",200.00\n"
                            "\"M-100003\",\"Feb 30, 2026 10:00:00 GMT\",310.00\n"
                            "\"M-100004\",\"Mar 15, 2026 10:30:00 AM XYZ\",410.00\n"
                            "M-100005,15 Mar 2026 10:30:00GMT,510.00\n"
                            "\"M-100006\",\"Funday, 15 Mar 2026 10:30:00 GMT\",610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_space_separated_tz_slash_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/2026 10:30:00 +05:00,120.50\n"
                            "M-100002,03/15/2026 10:30:00 -0400,200.00\n"
                            "\"M-100003\",\"Sunday, 03/16/2026 10:30:00 Z\",310.00\n"
                            "M-100004,15/03/2026 10:30:00 +05:30,410.00\n"
                            "M-100005,03/15/2026 10:30:00.123 +05:00,510.00\n"
                            "\"M-100006\",\"03/15/2026 10:30:00 +05:00 AM\",610.00\n"
                            "M-100007,2026/03/15 10:30:00 Z,710.00\n"
                            "M-100008,03/15/26 10:30:00 +05:00,810.00\n"
                            "M-100009,03/15/2026T09:00:00 +05:00,910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-16")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            self.assertEqual(rows[6]["service_date"], "2026-03-15")
            self.assertEqual(rows[7]["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 9)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_separated_tz_slash_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/2026 10:30:00 +99:99,120.50\n"
                            "M-100002,02/30/2026 10:00:00 +05:00,200.00\n"
                            "\"M-100003\",\"03/15/2026 10:30:00 +05:00 XM\",310.00\n"
                            "\"M-100004\",\"Funday, 03/15/2026 10:30:00 +05:00\",410.00\n"
                            "M-100005,03/15/2026 10:30:00 +25:00,510.00\n"
                            "M-100006,03/15/2026 10:30:00 +05:60,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_bad_epoch_timestamp_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,9999999999,120.50\n"
                            "M-100002,0000000000,200.00\n"
                            "M-100003,12345678901,310.00\n"
                            "M-100004,17104608000,410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 4)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 4})

    def test_read_claims_csv_normalizes_fractional_second_slash_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/2026 10:30:00.123Z,120.50\n"
                            "M-100002,15/03/2026T09:00:00.5-04:00,200.00\n"
                            "M-100003,\"Sunday, 03/16/2026 10:30:00.123456+05:30\",310.00\n"
                            "M-100004,03/18/2026 10:30:00.999,410.00\n"
                            "M-100005,2026/03/15 08:00:00.25Z,510.00\n"
                            "M-100006,16/03/2026 10:30:00.123Z,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-16")
            self.assertEqual(rows[3]["service_date"], "2026-03-18")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-16")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 6)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_fractional_second_slash_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02/30/2026 10:00:00.123Z,120.50\n"
                            "M-100002,03/15/2026 10:30:00.123+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ampm_slash_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/2026 10:30:00 AM,120.50\n"
                            "M-100002,15/03/2026 02:30 PM,200.00\n"
                            "M-100003,2026/03/15 10:30:00 AM,310.00\n"
                            "M-100004,03/15/2026 10:30:00.123 AM,410.00\n"
                            "M-100005,\"Sunday, 03/16/2026 09:00:00 pm\",510.00\n"
                            "M-100006,03/15/2026 2:30pm,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-16")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 6)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_slash_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02/30/2026 10:00:00 AM,120.50\n"
                            "M-100002,03/15/2026 10:30:00 XM,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ampm_tz_slash_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/2026 10:30:00 AM Z,120.50\n"
                            "M-100002,03/15/2026T09:00:00 PM -04:00,200.00\n"
                            "M-100003,03/15/2026 10:30:00.123 AM +05:30,310.00\n"
                            "M-100004,\"Sunday, 03/16/2026 09:00:00 pm Z\",410.00\n"
                            "M-100005,15/03/2026 10:30:00 AM Z,510.00\n"
                            "M-100006,03/15/2026 10:30:00Z AM,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 6)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_tz_slash_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02/30/2026 10:00:00 AM Z,120.50\n"
                            "M-100002,03/15/2026 10:30:00 AM +99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ampm_dot_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15 10:30:00 AM,120.50\n"
                            "M-100002,2026.03.15 10:30:00.123 AM,200.00\n"
                            "M-100003,2026.03.15T09:00:00 PM,310.00\n"
                            "M-100004,\"Sunday, 2026.03.16 09:00:00 pm\",410.00\n"
                            "M-100005,2026.03.15 2:30pm,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_dot_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.02.30 10:00:00 AM,120.50\n"
                            "M-100002,2026.03.15 10:30:00 XM,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ampm_tz_dot_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15 10:30:00 AM Z,120.50\n"
                            "M-100002,2026.03.15T09:00:00 PM -04:00,200.00\n"
                            "M-100003,2026.03.15 10:30:00.123 AM +05:30,310.00\n"
                            "M-100004,\"Sunday, 2026.03.17 10:30:00 am +05:30\",410.00\n"
                            "M-100005,2026.03.15 10:30:00Z AM,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-17")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_tz_dot_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.02.30 10:00:00 AM Z,120.50\n"
                            "M-100002,2026.03.15 10:30:00 AM +99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ampm_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315 10:30:00 AM,120.50\n"
                            "M-100002,20260315 10:30:00.123 AM,200.00\n"
                            "M-100003,20260315T09:00:00 PM,310.00\n"
                            "M-100004,\"Sunday, 20260316 09:00:00 pm\",410.00\n"
                            "M-100005,20260315 2:30pm,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_compact_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260230 10:00:00 AM,120.50\n"
                            "M-100002,20260315 10:30:00 XM,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ampm_tz_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315 10:30:00 AM Z,120.50\n"
                            "M-100002,20260315T09:00:00 PM -04:00,200.00\n"
                            "M-100003,20260315 10:30:00.123 AM +05:30,310.00\n"
                            "M-100004,\"Sunday, 20260316 10:30:00 am +05:30\",410.00\n"
                            "M-100005,20260315 10:30:00Z AM,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_tz_compact_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260230 10:00:00 AM Z,120.50\n"
                            "M-100002,20260315 10:30:00 AM +99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_plain_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315 10:30:00,120.50\n"
                            "M-100002,20260315T09:00:00,200.00\n"
                            "M-100003,20260315 10:30,310.00\n"
                            "M-100004,\"Sunday, 20260316 10:30:00\",410.00\n"
                            "M-100005,20260315T09:00,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_plain_compact_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260230 10:00:00,120.50\n"
                            "M-100002,20260315 10:30:00 XYZ,200.00\n"
                            "M-100003,\"Funday, 20260315 10:30:00\",310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 3)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 3)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 3})

    def test_read_claims_csv_normalizes_basic_iso_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315T103000,120.50\n"
                            "M-100002,20260315T103000Z,200.00\n"
                            "M-100003,20260315T103000.123,310.00\n"
                            "M-100004,20260315T103000+05:30,410.00\n"
                            "M-100005,20260315T103000+0530,510.00\n"
                            "M-100006,20260315T103000 GMT,610.00\n"
                            "M-100007,20260315T1030,710.00\n"
                            "M-100008,20260315T1030Z,810.00\n"
                            "M-100009,\"Sunday, 20260316T103000\",910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            self.assertEqual(rows[6]["service_date"], "2026-03-15")
            self.assertEqual(rows[7]["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-16")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 9)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_basic_iso_compact_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260230T103000,120.50\n"
                            "M-100002,20260315T256000,200.00\n"
                            "M-100003,20260315T103000+99:99,310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 3)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 3)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 3})

    def test_read_claims_csv_normalizes_space_separated_basic_iso_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315 103000,120.50\n"
                            "M-100002,20260315 103000Z,200.00\n"
                            "M-100003,20260315 103000.123,310.00\n"
                            "M-100004,20260315 103000+05:30,410.00\n"
                            "M-100005,20260315 103000+0530,510.00\n"
                            "M-100006,20260315 103000 GMT,610.00\n"
                            "M-100007,20260315 1030,710.00\n"
                            "M-100008,20260315 1030Z,810.00\n"
                            "M-100009,\"Sunday, 20260316 103000\",910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-15")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-15")
            self.assertEqual(rows[6]["service_date"], "2026-03-15")
            self.assertEqual(rows[7]["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-16")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 9)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_separated_basic_iso_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260230 103000,120.50\n"
                            "M-100002,20260315 256000,200.00\n"
                            "M-100003,20260315 103000+99:99,310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 3)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 3)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 3})

    def test_read_claims_csv_normalizes_two_digit_year_compact_basic_iso_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,031526T103000,120.50\n"
                            "M-100002,031526T1030,200.00\n"
                            "M-100003,031526T103000.123,310.00\n"
                            "M-100004,031526T103000Z,410.00\n"
                            "M-100005,031526T103000+05:30,510.00\n"
                            "M-100006,031526T103000 GMT,610.00\n"
                            "M-100007,\"Sunday, 031626T103000\",710.00\n"
                            "M-100008,031526 103000,810.00\n"
                            "M-100009,031526 1030,910.00\n"
                            "M-100010,031526 103000.123,1010.00\n"
                            "M-100011,031526 103000Z,1110.00\n"
                            "M-100012,031526T103000 AM,1210.00\n"
                            "M-100013,031526T103000 AM Z,1310.00\n"
                            "M-100014,031526T103000Z AM,1410.00\n"
                            "M-100015,150326T103000,1510.00\n"
                            "M-100016,031599T103000,1610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 16)
            for i in (0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14):
                self.assertEqual(rows[i]["service_date"], "2026-03-15")
            self.assertEqual(rows[6]["service_date"], "2026-03-16")
            self.assertEqual(rows[15]["service_date"], "1999-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 16)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_two_digit_year_compact_basic_iso_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,023026T103000,120.50\n"
                            "M-100002,031526T256000,200.00\n"
                            "M-100003,031526T103000+99:99,310.00\n"
                            "M-100004,031526T103000 XYZ,410.00\n"
                            "M-100005,031526T103000 XM,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_basic_iso_ordinal_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026074T103000,120.50\n"
                            "M-100002,2026074T1030,200.00\n"
                            "M-100003,2026074T103000.123,310.00\n"
                            "M-100004,2026074T103000Z,410.00\n"
                            "M-100005,2026074T103000+05:30,510.00\n"
                            "M-100006,2026074T103000+0530,610.00\n"
                            "M-100007,2026074T103000 GMT,710.00\n"
                            "M-100008,2026074 103000,810.00\n"
                            "M-100009,2026074 1030,910.00\n"
                            "M-100010,2026074 103000.123,1010.00\n"
                            "M-100011,2026074 103000Z,1110.00\n"
                            "M-100012,2026074T103000 AM,1210.00\n"
                            "M-100013,2026074T103000 AM Z,1310.00\n"
                            "M-100014,2026074T103000Z AM,1410.00\n"
                            "M-100015,2026074T103000am,1510.00\n"
                            "M-100016,2026074T103000 PM EST,1610.00\n"
                            "M-100017,\"Sunday, 2026074T103000\",1710.00\n"
                            "M-100018,2026-074T103000,1810.00\n"
                            "M-100019,2026-074 103000.5,1910.00\n"
                            "M-100020,2026075T103000,2010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 20)
            for i in range(19):
                self.assertEqual(rows[i]["service_date"], "2026-03-15")
            self.assertEqual(rows[19]["service_date"], "2026-03-16")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 20)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_basic_iso_ordinal_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026366T103000,120.50\n"
                            "M-100002,2026074T256000,200.00\n"
                            "M-100003,2026074T103000+99:99,310.00\n"
                            "M-100004,2026074T103000 XYZ,410.00\n"
                            "M-100005,2026074T103000 XM,510.00\n"
                            "M-100006,2026000T103000,610.00\n"
                            "M-100007,\"Funday, 2026074T103000\",710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 7)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 7})

    def test_read_claims_csv_normalizes_basic_iso_week_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11-1T103000,120.50\n"
                            "M-100002,2026-W11-1T1030,200.00\n"
                            "M-100003,2026-W11-1T103000.123,310.00\n"
                            "M-100004,2026-W11-1T103000Z,410.00\n"
                            "M-100005,2026-W11-1T103000+05:30,510.00\n"
                            "M-100006,2026-W11-1T103000+0530,610.00\n"
                            "M-100007,2026-W11-1T103000 GMT,710.00\n"
                            "M-100008,2026-W11-1 103000,810.00\n"
                            "M-100009,2026-W11-1 1030,910.00\n"
                            "M-100010,2026-W11-1 103000.123,1010.00\n"
                            "M-100011,2026-W11-1 103000Z,1110.00\n"
                            "M-100012,2026-W11-1T103000 AM,1210.00\n"
                            "M-100013,2026-W11-1T103000 AM Z,1310.00\n"
                            "M-100014,2026-W11-1T103000Z AM,1410.00\n"
                            "M-100015,2026-W11-1T103000am,1510.00\n"
                            "M-100016,2026-W11-1T103000 PM EST,1610.00\n"
                            "M-100017,\"Sunday, 2026-W11-1T103000\",1710.00\n"
                            "M-100018,2026W111T103000,1810.00\n"
                            "M-100019,2026W111 103000.5,1910.00\n"
                            "M-100020,2026-W11-2T103000,2010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 20)
            for i in range(19):
                self.assertEqual(rows[i]["service_date"], "2026-03-09")
            self.assertEqual(rows[19]["service_date"], "2026-03-10")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 20)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_basic_iso_week_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2025-W53-1T103000,120.50\n"
                            "M-100002,2026-W11-8T103000,200.00\n"
                            "M-100003,2026-W11-1T256000,310.00\n"
                            "M-100004,2026-W11-1T103000+99:99,410.00\n"
                            "M-100005,2026-W11-1T103000 XYZ,510.00\n"
                            "M-100006,2026-W11-1T103000 XM,610.00\n"
                            "M-100007,\"Funday, 2026-W11-1T103000\",710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 7)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 7})

    def test_read_claims_csv_normalizes_week_only_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11 10:30:00,120.50\n"
                            "M-100002,2026-W11T10:30:00,200.00\n"
                            "M-100003,2026-W11 10:30,310.00\n"
                            "M-100004,2026-W11 10:30:00.123,410.00\n"
                            "M-100005,2026-W11 10:30:00Z,510.00\n"
                            "M-100006,2026-W11 10:30:00 +05:30,610.00\n"
                            "M-100007,2026-W11 10:30:00 GMT,710.00\n"
                            "M-100008,2026-W11 10:30:00 AM,810.00\n"
                            "M-100009,2026-W11 10:30:00 PM GMT,910.00\n"
                            "M-100010,2026-W11 10:30:00Z AM,1010.00\n"
                            "M-100011,\"Sunday, 2026-W11 10:30:00\",1110.00\n"
                            "M-100012,2026W11 10:30:00,1210.00\n"
                            "M-100013,2026W11T10:30:00,1310.00\n"
                            "M-100014,2026-W11 2:30 PM,1410.00\n"
                            "M-100015,2026-W11T09:00:00.123-04:00,1510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 15)
            for row in rows:
                # A week alone is its Monday; the time is dropped.
                self.assertEqual(row["service_date"], "2026-03-09")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 15)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_normalizes_basic_iso_week_only_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11T103000,120.50\n"
                            "M-100002,2026-W11T1030,200.00\n"
                            "M-100003,2026-W11T103000.123,310.00\n"
                            "M-100004,2026-W11T103000Z,410.00\n"
                            "M-100005,2026-W11T103000+05:30,510.00\n"
                            "M-100006,2026-W11T103000+0530,610.00\n"
                            "M-100007,2026-W11T103000 GMT,710.00\n"
                            "M-100008,2026-W11 103000,810.00\n"
                            "M-100009,2026-W11 1030,910.00\n"
                            "M-100010,2026-W11T103000 AM,1010.00\n"
                            "M-100011,2026-W11T103000 AM Z,1110.00\n"
                            "M-100012,2026-W11T103000Z AM,1210.00\n"
                            "M-100013,2026-W11T103000am,1310.00\n"
                            "M-100014,2026-W11T103000 PM EST,1410.00\n"
                            "M-100015,\"Sunday, 2026-W11T103000\",1510.00\n"
                            "M-100016,2026W11T103000,1610.00\n"
                            "M-100017,2026W11 103000.5,1710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 17)
            for row in rows:
                # A week alone is its Monday; the time is dropped.
                self.assertEqual(row["service_date"], "2026-03-09")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 17)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_week_only_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2025-W53 10:30:00,120.50\n"
                            "M-100002,2025-W53T103000,200.00\n"
                            "M-100003,2026-W11 25:60:00,310.00\n"
                            "M-100004,2026-W11T256000,410.00\n"
                            "M-100005,2026-W11 10:30:00+99:99,510.00\n"
                            "M-100006,2026-W11T103000+99:99,610.00\n"
                            "M-100007,2026-W11 10:30:00 XYZ,710.00\n"
                            "M-100008,2026-W11T103000 XYZ,810.00\n"
                            "M-100009,2026-W11 10:30:00 XM,910.00\n"
                            "M-100010,2026-W11T103000 XM,1010.00\n"
                            "M-100011,\"Funday, 2026-W11 10:30:00\",1110.00\n"
                            "M-100012,\"Funday, 2026-W11T103000\",1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 12)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 12})

    def test_read_claims_csv_normalizes_compact_week_only_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026W11,120.50\n"
                            "M-100002,\"Sunday, 2026W11\",200.00\n"
                            "M-100003,2020W53,310.00\n"
                            "M-100004,2026W01,410.00\n"
                            "M-100005,2026W52,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            # A compact week alone is its Monday, like "2026-W11".
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-09", "2026-03-09", "2020-12-28",
                 "2025-12-29", "2026-12-21"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_normalizes_single_digit_week_only_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W1,120.50\n"
                            "M-100002,2026W1,200.00\n"
                            "M-100003,2026-w1,310.00\n"
                            "M-100004,2026-W1.,410.00\n"
                            "M-100005,\"Sunday, 2026-W1\",510.00\n"
                            "M-100006,2026-W9,610.00\n"
                            "M-100007,26-W1,710.00\n"
                            "M-100008,26W1,810.00\n"
                            "M-100009,26-w1,910.00\n"
                            "M-100010,26-W1.,1010.00\n"
                            "M-100011,\"Sunday, 26-W1\",1110.00\n"
                            "M-100012,26-W9,1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            # A short week is its Monday, like "2026-W11" — a
            # one-digit week number, in either year length and
            # either spelling, lowercase "w" and trailing period
            # included. ISO week 1 of 2026 starts Mon Dec 29, 2025;
            # week 9 starts Mon Feb 23, 2026.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2025-12-29", "2025-12-29", "2025-12-29",
                 "2025-12-29", "2025-12-29", "2026-02-23",
                 "2025-12-29", "2025-12-29", "2025-12-29",
                 "2025-12-29", "2025-12-29", "2026-02-23"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_normalizes_single_digit_week_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W1-1,120.50\n"
                            "M-100002,2026-W1-7,200.00\n"
                            "M-100003,2026-w1-1,310.00\n"
                            "M-100004,2026-W1-1.,410.00\n"
                            "M-100005,\"Sunday, 2026-W1-1\",510.00\n"
                            "M-100006,26-W1-1,610.00\n"
                            "M-100007,26-W1-7,710.00\n"
                            "M-100008,26-w1-1,810.00\n"
                            "M-100009,26-W1-1.,910.00\n"
                            "M-100010,\"Sunday, 26-W1-1\",1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            # A short week with a weekday digit governs as that
            # weekday, in either year length — ISO week 1 of 2026
            # runs Mon Dec 29, 2025 to Sun Jan 4, 2026. A compact
            # short-week weekday ("2026W11") stays ambiguous with
            # the week-only reading (week 11) and is not admitted.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2025-12-29", "2026-01-04", "2025-12-29",
                 "2025-12-29", "2025-12-29", "2025-12-29",
                 "2026-01-04", "2025-12-29", "2025-12-29",
                 "2025-12-29"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 10)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_single_digit_week_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W1-8,120.50\n"
                            "M-100002,2026-W0-1,200.00\n"
                            "M-100003,2026-W54-1,310.00\n"
                            "M-100004,2025-W54-1,410.00\n"
                            "M-100005,\"Funday, 2026-W1-1\",510.00\n"
                            "M-100006,26-W1-8,610.00\n"
                            "M-100007,26-W0-1,710.00\n"
                            "M-100008,26-W54-1,810.00\n"
                            "M-100009,25-W54-1,910.00\n"
                            "M-100010,\"Funday, 26-W1-1\",1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 10)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 10})

    def test_read_claims_csv_normalizes_single_digit_week_only_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W1 10:30:00,120.50\n"
                            "M-100002,2026W1 10:30:00,200.00\n"
                            "M-100003,2026-W1T103000,310.00\n"
                            "M-100004,2026W1T103000,410.00\n"
                            "M-100005,2026-W1 10:30,510.00\n"
                            "M-100006,2026-W1 10:30:00.123,610.00\n"
                            "M-100007,2026-W1 10:30:00Z,710.00\n"
                            "M-100008,2026-W1 10:30:00 AM,810.00\n"
                            "M-100009,2026-W1 10 AM,910.00\n"
                            "M-100010,2026-w1 10:30:00,1010.00\n"
                            "M-100011,\"Sunday, 2026-W1 10:30:00\",1110.00\n"
                            "M-100012,2026-W1 10:30:00.,1210.00\n"
                            "M-100013,26-W1 10:30:00,1310.00\n"
                            "M-100014,26W1 10:30:00,1410.00\n"
                            "M-100015,26-W1T103000,1510.00\n"
                            "M-100016,26W1T103000,1610.00\n"
                            "M-100017,26-W1 10:30,1710.00\n"
                            "M-100018,26-W1 10:30:00.123,1810.00\n"
                            "M-100019,26-W1 10:30:00Z,1910.00\n"
                            "M-100020,26-W1 10:30:00 AM,2010.00\n"
                            "M-100021,26-W1 10 AM,2110.00\n"
                            "M-100022,26-w1 10:30:00,2210.00\n"
                            "M-100023,\"Sunday, 26-W1 10:30:00\",2310.00\n"
                            "M-100024,26-W1 10:30:00.,2410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 24)
            # A short week carrying a time governs as its Monday,
            # in either year length and either spelling; only the
            # date part governs, so the time is dropped.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2025-12-29"] * 24)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 24)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_single_digit_week_only_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W1 25:60:00,120.50\n"
                            "M-100002,2026-W0 10:30:00,200.00\n"
                            "M-100003,2026-W54 10:30:00,310.00\n"
                            "M-100004,26-W1 25:60:00,410.00\n"
                            "M-100005,26-W0 10:30:00,510.00\n"
                            "M-100006,26-W54 10:30:00,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_single_digit_week_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W1-1 10:30:00,120.50\n"
                            "M-100002,2026-W1-1T103000,200.00\n"
                            "M-100003,2026-W1-7 10:30:00 AM,310.00\n"
                            "M-100004,2026-W1-1 10 AM,410.00\n"
                            "M-100005,\"Sunday, 2026-W1-1 10:30:00\",510.00\n"
                            "M-100006,26-W1-1 10:30:00,610.00\n"
                            "M-100007,26-W1-1T103000,710.00\n"
                            "M-100008,26-W1-7 10:30:00 AM,810.00\n"
                            "M-100009,26-W1-1 10 AM,910.00\n"
                            "M-100010,\"Sunday, 26-W1-1 10:30:00\",1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            # A short-week weekday datetime governs as its
            # calendar date, in either year length; only the date
            # part governs, so the time is dropped.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2025-12-29", "2025-12-29", "2026-01-04",
                 "2025-12-29", "2025-12-29", "2025-12-29",
                 "2025-12-29", "2026-01-04", "2025-12-29",
                 "2025-12-29"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 10)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_single_digit_week_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W1-1 25:60:00,120.50\n"
                            "M-100002,2026-W1-8 10:30:00,200.00\n"
                            "M-100003,26-W1-1 25:60:00,310.00\n"
                            "M-100004,26-W1-8 10:30:00,410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 4)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 4})

    def test_read_claims_csv_bad_compact_week_only_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2025W53,120.50\n"
                            "M-100002,2026W00,200.00\n"
                            "M-100003,2026W54,310.00\n"
                            "M-100004,\"Funday, 2026W11\",410.00\n"
                            "M-100005,2026W0,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_two_digit_year_week_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,26W111,120.50\n"
                            "M-100002,26-W11-1,200.00\n"
                            "M-100003,26W11,310.00\n"
                            "M-100004,26-W11,410.00\n"
                            "M-100005,\"Sunday, 26-W11-1\",510.00\n"
                            "M-100006,\"Sunday, 26W11\",610.00\n"
                            "M-100007,99-W01-1,710.00\n"
                            "M-100008,99W011,810.00\n"
                            "M-100009,69W111,910.00\n"
                            "M-100010,68W111,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            # A two-digit-year week date governs as its calendar
            # date; a week alone is its Monday, like "2026-W11".
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-09", "2026-03-09", "2026-03-09",
                 "2026-03-09", "2026-03-09", "2026-03-09",
                 "1999-01-04", "1999-01-04", "1969-03-10",
                 "2068-03-12"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 10)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_two_digit_year_week_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,25-W53-1,120.50\n"
                            "M-100002,26-W11-8,200.00\n"
                            "M-100003,26-W00,310.00\n"
                            "M-100004,26-W54,410.00\n"
                            "M-100005,26-W0,510.00\n"
                            "M-100006,\"Funday, 26-W11-1\",610.00\n"
                            "M-100007,26-W1-8,710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 7)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 7)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 7})

    def test_read_claims_csv_normalizes_two_digit_year_week_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,26-W11-1 10:30:00,120.50\n"
                            "M-100002,26W111T103000,200.00\n"
                            "M-100003,26-W11 10:30:00,310.00\n"
                            "M-100004,26W11 10:30:00,410.00\n"
                            "M-100005,26-W11-1T10:30:00,510.00\n"
                            "M-100006,26-W11-1 10:30:00.123,610.00\n"
                            "M-100007,26-W11-1 10:30:00Z,710.00\n"
                            "M-100008,26-W11-1 10:30:00 +05:00,810.00\n"
                            "M-100009,26-W11-1 10:30:00 GMT,910.00\n"
                            "M-100010,26-W11-1 10:30:00 AM,1010.00\n"
                            "M-100011,26-W11-1 10:30:00 PM GMT,1110.00\n"
                            "M-100012,26-W11-1 10:30:00Z AM,1210.00\n"
                            "M-100013,26W111T103000am,1310.00\n"
                            "M-100014,\"Sunday, 26-W11-1 10:30:00\",1410.00\n"
                            "M-100015,26-W11T103000,1510.00\n"
                            "M-100016,26-W11 10:30,1610.00\n"
                            "M-100017,99-W01-1 10:30:00,1710.00\n"
                            "M-100018,69W111T103000,1810.00\n"
                            "M-100019,26-W11-1T1030,1910.00\n"
                            "M-100020,26-W11 10:30:00.123 +05:30,2010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 20)
            # A two-digit-year week-date datetime governs as its
            # calendar date; a week-only datetime governs as its
            # Monday; the time part is dropped, only the date part
            # governs.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-09", "2026-03-09", "2026-03-09",
                 "2026-03-09", "2026-03-09", "2026-03-09",
                 "2026-03-09", "2026-03-09", "2026-03-09",
                 "2026-03-09", "2026-03-09", "2026-03-09",
                 "2026-03-09", "2026-03-09", "2026-03-09",
                 "2026-03-09", "1999-01-04", "1969-03-10",
                 "2026-03-09", "2026-03-09"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 20)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_two_digit_year_week_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,25-W53-1 10:00:00,120.50\n"
                            "M-100002,26-W11-1 25:60:00,200.00\n"
                            "M-100003,26W111T256000,310.00\n"
                            "M-100004,26-W11-1 10:30:00+99:99,410.00\n"
                            "M-100005,26-W11-1 10:30:00 XYZ,510.00\n"
                            "M-100006,26-W11-1 10:30:00 XM,610.00\n"
                            "M-100007,25-W53 10:30:00,710.00\n"
                            "M-100008,26-W11 25:60:00,810.00\n"
                            "M-100009,\"Funday, 26-W11-1 10:30:00\",910.00\n"
                            "M-100010,26-W11-1 10:30:00 AM +99:99,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 10)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 10})

    def test_read_claims_csv_normalizes_two_digit_year_ordinal_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,26074,120.50\n"
                            "M-100002,26-074,200.00\n"
                            "M-100003,\"Sunday, 26074\",310.00\n"
                            "M-100004,\"Sunday, 26-074\",410.00\n"
                            "M-100005,99074,510.00\n"
                            "M-100006,69074,610.00\n"
                            "M-100007,68074,710.00\n"
                            "M-100008,12345,810.00\n"
                            "M-100009,26-074 10:30:00,910.00\n"
                            "M-100010,26074T103000,1010.00\n"
                            "M-100011,26-074T10:30:00Z,1110.00\n"
                            "M-100012,26074 10:30:00 AM,1210.00\n"
                            "M-100013,26074 10:30:00.123Z,1310.00\n"
                            "M-100014,26074 10:30:00 GMT,1410.00\n"
                            "M-100015,26-074 10:30:00 PM GMT,1510.00\n"
                            "M-100016,26074T103000am,1610.00\n"
                            "M-100017,\"Sunday, 26-074 10:30:00\",1710.00\n"
                            "M-100018,26074 10:30,1810.00\n"
                            "M-100019,26-074T1030,1910.00\n"
                            "M-100020,26074 10:30:00 +05:00,2010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 20)
            # A two-digit-year ordinal date governs as its calendar
            # date; a bare five-digit number reads as YYDDD, so
            # "12345" governs as 2012-12-10 rather than quarantining
            # as a bad epoch timestamp. A two-digit-year ordinal
            # datetime governs as its date part; the time part is
            # dropped, only the date part governs.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "1999-03-15", "1969-03-15",
                 "2068-03-14", "2012-12-10", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 20)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_two_digit_year_ordinal_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,26366,120.50\n"
                            "M-100002,26000,200.00\n"
                            "M-100003,\"Funday, 26074\",310.00\n"
                            "M-100004,26-074 25:60:00,410.00\n"
                            "M-100005,26074T256000,510.00\n"
                            "M-100006,26074 10:30:00+99:99,610.00\n"
                            "M-100007,26074 10:30:00 XYZ,710.00\n"
                            "M-100008,26074 10:30:00 XM,810.00\n"
                            "M-100009,26366 10:00:00 AM,910.00\n"
                            "M-100010,26-074 10:30:00 AM +99:99,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 10)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 10})

    def test_read_claims_csv_normalizes_no_comma_month_name_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,March 15 2026,120.50\n"
                            "M-100002,Mar 15 2026,200.00\n"
                            "M-100003,March 15th 2026,310.00\n"
                            "M-100004,Mar 15th 2026,410.00\n"
                            "M-100005,March 15 2026 10:30:00,510.00\n"
                            "M-100006,Mar 15 2026 10:30:00,610.00\n"
                            "M-100007,March 15 2026T10:30:00,710.00\n"
                            "M-100008,March 15 2026 10:30,810.00\n"
                            "M-100009,March 15 2026 10:30:00.123Z,910.00\n"
                            "M-100010,March 15 2026 10:30:00 AM,1010.00\n"
                            "M-100011,March 15 2026 10:30:00 AM GMT,1110.00\n"
                            "M-100012,March 15 2026 10:30:00Z AM,1210.00\n"
                            "M-100013,March 15 2026 10:30:00 +05:30,1310.00\n"
                            "M-100014,March 15 2026 10:30:00 GMT,1410.00\n"
                            "M-100015,\"Sunday, March 15 2026\",1510.00\n"
                            "M-100016,\"Sunday, March 15 2026 10:30:00\",1610.00\n"
                            "M-100017,March 15 26,1710.00\n"
                            "M-100018,Mar 15 26,1810.00\n"
                            "M-100019,Mar 15 99,1910.00\n"
                            "M-100020,March 15th 26 10:30:00 am +05:30,2010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 20)
            # A month-name date without the comma governs as its
            # calendar date; a no-comma month-name datetime governs
            # as its date part; the time part is dropped, only the
            # date part governs. The two-digit year follows
            # Python's %y pivot, so "Mar 15 99" governs as
            # 1999-03-15.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "1999-03-15", "2026-03-15"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 20)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_no_comma_month_name_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,Feb 30 2026,120.50\n"
                            "M-100002,March 32 2026,200.00\n"
                            "M-100003,Foo 15 2026,310.00\n"
                            "M-100004,\"Funday, March 15 2026\",410.00\n"
                            "M-100005,March 15 2026 25:00:00,510.00\n"
                            "M-100006,March 15 2026 10:30:00 XM,610.00\n"
                            "M-100007,March 15 2026 10:30:00+99:99,710.00\n"
                            "M-100008,March 15 2026 10:30:00 XYZ,810.00\n"
                            "M-100009,Feb 30 26,910.00\n"
                            "M-100010,March 15 2026 10:30:00 AM +99:99,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 10)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 10})

    def test_read_claims_csv_normalizes_day_of_month_name_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15th of March 2026,120.50\n"
                            "M-100002,15 of March 2026,200.00\n"
                            "M-100003,15th of Mar 2026,310.00\n"
                            "M-100004,15 of Mar 2026,410.00\n"
                            "M-100005,the 15th of March 2026,510.00\n"
                            "M-100006,15th of March 26,610.00\n"
                            "M-100007,15th of Mar 99,710.00\n"
                            "M-100008,\"Sunday, 15th of March 2026\",810.00\n"
                            "M-100009,15th of March 2026 10:30:00,910.00\n"
                            "M-100010,15th of March 2026T10:30:00,1010.00\n"
                            "M-100011,15th of March 2026 10:30,1110.00\n"
                            "M-100012,15th of March 2026 10:30:00.123Z,1210.00\n"
                            "M-100013,15th of March 2026 10:30:00+05:30,1310.00\n"
                            "M-100014,15th of March 2026 10:30:00 GMT,1410.00\n"
                            "M-100015,15th of March 2026 10:30:00 AM,1510.00\n"
                            "M-100016,15th of March 2026 10:30:00 AM Z,1610.00\n"
                            "M-100017,15th of March 2026 10:30:00Z AM,1710.00\n"
                            "M-100018,\"Sunday, 15th of March 2026 10:30:00 am +05:30\",1810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 18)
            # A day-of-month-name date governs as its calendar
            # date; a day-of month-name datetime governs as its
            # date part; the time part is dropped, only the date
            # part governs. The two-digit year follows Python's
            # %y pivot, so "15th of Mar 99" governs as
            # 1999-03-15.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "1999-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 18)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_day_of_month_name_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,30th of February 2026,120.50\n"
                            "M-100002,32nd of March 2026,200.00\n"
                            "M-100003,15th of Foo 2026,310.00\n"
                            "M-100004,\"Funday, 15th of March 2026\",410.00\n"
                            "M-100005,15th of March 2026 25:60:00,510.00\n"
                            "M-100006,15th of March 2026 10:30:00 XYZ,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_of_month_name_dates_with_comma_and_month_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"15th of March, 2026\",120.50\n"
                            "M-100002,\"15 of March, 2026\",200.00\n"
                            "M-100003,\"15th of Mar, 2026\",310.00\n"
                            "M-100004,\"the 15th of March, 2026\",410.00\n"
                            "M-100005,\"15th of March, 26\",510.00\n"
                            "M-100006,\"15th of march, 2026\",610.00\n"
                            "M-100007,\"15th of September, 2026\",710.00\n"
                            "M-100008,\"15th of Sept, 2026\",810.00\n"
                            "M-100009,\"1st of March, 2026\",910.00\n"
                            "M-100010,\"15th of March, 99\",1010.00\n"
                            "M-100011,\"Sunday, 15th of March, 2026\",1110.00\n"
                            "M-100012,March 15th of 2026,1210.00\n"
                            "M-100013,Mar 15 of 2026,1310.00\n"
                            "M-100014,March 15 of 26,1410.00\n"
                            "M-100015,march 15th of 2026,1510.00\n"
                            "M-100016,March 15th of 99,1610.00\n"
                            "M-100017,March 1st of 2026,1710.00\n"
                            "M-100018,\"Sunday, March 15th of 2026\",1810.00\n"
                            "M-100019,\"15th of March, 2026 10:30:00\",1910.00\n"
                            "M-100020,March 15th of 2026 10:30:00,2010.00\n"
                            "M-100021,\"15th of March, 2026 10:30:00.123Z\",2110.00\n"
                            "M-100022,March 15th of 2026 10:30 AM,2210.00\n"
                            "M-100023,March 15th of 2026T10:30:00,2310.00\n"
                            "M-100024,\"15th of March, 2026T103000\",2410.00\n"
                            "M-100025,March 15th of 2026 1030,2510.00\n"
                            "M-100026,\"Sunday, March 15th of 2026 10:30:00\",2610.00\n"
                            "M-100027,\"15th of March, 2026.\",2710.00\n"
                            "M-100028,March 15th of 2026.,2810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 28)
            # A day-of date with a comma after the month governs
            # as its calendar date, as does a month-first day-of
            # date; a day-of datetime governs as its date part.
            # The two-digit year follows Python's %y pivot, so
            # "15th of March, 99" and "March 15th of 99" govern
            # as 1999-03-15.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-09-15", "2026-09-15", "2026-03-01",
                 "1999-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "1999-03-15", "2026-03-01", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 28)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_of_month_name_dates_with_comma_and_month_first_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"30th of February, 2026\",120.50\n"
                            "M-100002,\"15th of Foo, 2026\",200.00\n"
                            "M-100003,March 32nd of 2026,310.00\n"
                            "M-100004,March 15th of Foo,410.00\n"
                            "M-100005,\"15th of March, 2026 25:00:00\",510.00\n"
                            "M-100006,\"Funday, 15th of March, 2026\",610.00\n"
                            "M-100007,\"Funday, March 15th of 2026\",710.00\n"
                            "M-100008,March 15th of 2026 10:30:00 XYZ,810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_slash_month_name_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15/Mar/2026,120.50\n"
                            "M-100002,Mar/15/2026,200.00\n"
                            "M-100003,2026/Mar/15,310.00\n"
                            "M-100004,15/March/2026,410.00\n"
                            "M-100005,March/15/2026,510.00\n"
                            "M-100006,2026/March/15,610.00\n"
                            "M-100007,15/Mar/26,710.00\n"
                            "M-100008,Mar/15/26,810.00\n"
                            "M-100009,15/mar/2026,910.00\n"
                            "M-100010,15/Sept/2026,1010.00\n"
                            "M-100011,Sept/15/2026,1110.00\n"
                            "M-100012,5/Mar/2026,1210.00\n"
                            "M-100013,Mar/5/2026,1310.00\n"
                            "M-100014,2026/Mar/5,1410.00\n"
                            "M-100015,15/Sep/2026,1510.00\n"
                            "M-100016,15/Mar/99,1610.00\n"
                            "M-100017,15th/Mar/2026,1710.00\n"
                            "M-100018,15/Mar/69,1810.00\n"
                            "M-100019,15/Mar./2026,1910.00\n"
                            "M-100020,Mar./15/2026,2010.00\n"
                            "M-100021,\"15/Mar/2026 10:30:00\",2110.00\n"
                            "M-100022,\"Mar/15/2026 10:30:00\",2210.00\n"
                            "M-100023,2026/Mar/15T10:30:00,2310.00\n"
                            "M-100024,\"15/Mar/2026 10:30:00.123Z\",2410.00\n"
                            "M-100025,\"Mar/15/2026 10:30 AM\",2510.00\n"
                            "M-100026,15/Mar/2026T103000,2610.00\n"
                            "M-100027,\"Sunday, 15/Mar/2026\",2710.00\n"
                            "M-100028,\"15/Mar/2026.\",2810.00\n"
                            "M-100029,\"15/Mar/2026 10:30:00 GMT\",2910.00\n"
                            "M-100030,\"Mar/15/2026 10 AM\",3010.00\n"
                            "M-100031,\"15/Mar/2026 103000\",3110.00\n"
                            "M-100032,\"15/Mar/26 10:30:00\",3210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 32)
            # A slash month-name date governs as its calendar date
            # in day-first, month-first, and year-first order; a
            # slash month-name datetime governs as its date part.
            # The two-digit year follows Python's %y pivot, so
            # "15/Mar/99" governs as 1999-03-15 and "15/Mar/69"
            # as 1969-03-15. The slash branch does not claim dates
            # carrying a month name, so they reach the month-name
            # branch and its formats.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-09-15", "2026-09-15", "2026-03-05",
                 "2026-03-05", "2026-03-05", "2026-09-15",
                 "1999-03-15", "2026-03-15", "1969-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 32)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_slash_month_name_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,30/Feb/2026,120.50\n"
                            "M-100002,Feb/30/2026,200.00\n"
                            "M-100003,2026/Feb/30,310.00\n"
                            "M-100004,15/Foo/2026,410.00\n"
                            "M-100005,Foo/15/2026,510.00\n"
                            "M-100006,\"15/Mar/2026 25:00:00\",610.00\n"
                            "M-100007,\"Funday, 15/Mar/2026\",710.00\n"
                            "M-100008,\"15/Mar/2026 10:30:00 XYZ\",810.00\n"
                            "M-100009,15/Mar/2026T1030000z,910.00\n"
                            "M-100010,15/Mar/2026T10300,1010.00\n"
                            "M-100011,\"15/Mar/26 10300\",1110.00\n"
                            "M-100012,15/Mar/2026T1030.123,1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 12)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 12})

    def test_read_claims_csv_normalizes_dot_month_name_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15.Mar.2026,120.50\n"
                            "M-100002,Mar.15.2026,200.00\n"
                            "M-100003,2026.Mar.15,310.00\n"
                            "M-100004,15.March.2026,410.00\n"
                            "M-100005,March.15.2026,510.00\n"
                            "M-100006,2026.March.15,610.00\n"
                            "M-100007,15.Mar.26,710.00\n"
                            "M-100008,Mar.15.26,810.00\n"
                            "M-100009,26.Mar.15,910.00\n"
                            "M-100010,15.mar.2026,1010.00\n"
                            "M-100011,15.Sept.2026,1110.00\n"
                            "M-100012,Sept.15.2026,1210.00\n"
                            "M-100013,2026.Sept.15,1310.00\n"
                            "M-100014,5.Mar.2026,1410.00\n"
                            "M-100015,Mar.5.2026,1510.00\n"
                            "M-100016,2026.Mar.5,1610.00\n"
                            "M-100017,15.Sep.2026,1710.00\n"
                            "M-100018,15.Mar.99,1810.00\n"
                            "M-100019,2026.Mar.15.,1910.00\n"
                            "M-100020,15.Mar.2026.,2010.00\n"
                            "M-100021,\"15.Mar.2026 10:30:00\",2110.00\n"
                            "M-100022,\"Mar.15.2026 10:30:00\",2210.00\n"
                            "M-100023,2026.Mar.15T10:30:00,2310.00\n"
                            "M-100024,\"15.Mar.2026 10:30:00.123Z\",2410.00\n"
                            "M-100025,\"Mar.15.2026 10:30 AM\",2510.00\n"
                            "M-100026,\"15.Mar.2026 10 AM\",2610.00\n"
                            "M-100027,\"2026.Mar.15 10:30:00 GMT\",2710.00\n"
                            "M-100028,15.Mar.2026T103000,2810.00\n"
                            "M-100029,\"Sunday, 15.Mar.2026\",2910.00\n"
                            "M-100030,\"Sunday, 2026.Mar.15\",3010.00\n"
                            "M-100031,\"15.Mar.2026 10:30:00 AM Z\",3110.00\n"
                            "M-100032,2026.Mar.15T10:30:00.123Z,3210.00\n"
                            "M-100033,\"15.Mar.2026 10:30\",3310.00\n"
                            "M-100034,Mar.15.2026T10:30,3410.00\n"
                            "M-100035,\"15.Mar.2026 103000\",3510.00\n"
                            "M-100036,\"15.Mar.26 103000\",3610.00\n"
                            "M-100037,\"2026.Mar.15 103000\",3710.00\n"
                            "M-100038,\"15.Mar.2026 1030\",3810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 38)
            # A dot month-name date governs as its calendar date
            # in day-first, month-first, and year-first order; a
            # dot month-name datetime governs as its date part.
            # The two-digit year follows Python's %y pivot, so
            # "15.Mar.99" governs as 1999-03-15. A two-digit-year
            # year-first form ("26.Mar.15") reads day-first
            # ("26-Mar-15"), the same reading the hyphenated and
            # slash families already give it. The dot branch does
            # not claim dates carrying a month name, so they reach
            # the month-name branch and its dot-join rewrites.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2015-03-26",
                 "2026-03-15", "2026-09-15", "2026-09-15",
                 "2026-09-15", "2026-03-05", "2026-03-05",
                 "2026-03-05", "2026-09-15", "1999-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 38)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_dot_month_name_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,30.Feb.2026,120.50\n"
                            "M-100002,Feb.30.2026,200.00\n"
                            "M-100003,2026.Feb.30,310.00\n"
                            "M-100004,15.Foo.2026,410.00\n"
                            "M-100005,Foo.15.2026,510.00\n"
                            "M-100006,\"15.Mar.2026 25:00:00\",610.00\n"
                            "M-100007,\"Funday, 15.Mar.2026\",710.00\n"
                            "M-100008,\"15.Mar.2026 10:30:00 XYZ\",810.00\n"
                            "M-100009,15.Mar.2026T1030000z,910.00\n"
                            "M-100010,15.Mar.202610,1010.00\n"
                            "M-100011,15.Mar.2026.10:30:00,1110.00\n"
                            "M-100012,\"15.Mar.2026 XYZ\",1210.00\n"
                            "M-100013,15.Mar..2026,1310.00\n"
                            "M-100014,\"15.Mar.26 10300\",1410.00\n"
                            "M-100015,15.Mar.2026T10300,1510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 15)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 15)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 15})

    def test_read_claims_csv_normalizes_underscore_month_name_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15_Mar_2026,120.50\n"
                            "M-100002,Mar_15_2026,200.00\n"
                            "M-100003,2026_Mar_15,310.00\n"
                            "M-100004,15_March_2026,410.00\n"
                            "M-100005,March_15_2026,510.00\n"
                            "M-100006,2026_March_15,610.00\n"
                            "M-100007,15_Mar_26,710.00\n"
                            "M-100008,Mar_15_26,810.00\n"
                            "M-100009,26_Mar_15,910.00\n"
                            "M-100010,15_mar_2026,1010.00\n"
                            "M-100011,15_Sept_2026,1110.00\n"
                            "M-100012,Sept_15_2026,1210.00\n"
                            "M-100013,2026_Sept_15,1310.00\n"
                            "M-100014,5_Mar_2026,1410.00\n"
                            "M-100015,Mar_5_2026,1510.00\n"
                            "M-100016,2026_Mar_5,1610.00\n"
                            "M-100017,15_Sep_2026,1710.00\n"
                            "M-100018,15_Mar_99,1810.00\n"
                            "M-100019,\"15_Mar_2026 10:30:00\",1910.00\n"
                            "M-100020,\"Mar_15_2026 10:30:00\",2010.00\n"
                            "M-100021,2026_Mar_15T10:30:00,2110.00\n"
                            "M-100022,\"15_Mar_2026 10:30:00.123Z\",2210.00\n"
                            "M-100023,\"Mar_15_2026 10:30 AM\",2310.00\n"
                            "M-100024,\"15_Mar_2026 10 AM\",2410.00\n"
                            "M-100025,\"2026_Mar_15 10:30:00 GMT\",2510.00\n"
                            "M-100026,15_Mar_2026T103000,2610.00\n"
                            "M-100027,\"Sunday, 15_Mar_2026\",2710.00\n"
                            "M-100028,\"Sunday, 2026_Mar_15\",2810.00\n"
                            "M-100029,\"15_Mar_2026 10:30:00 AM Z\",2910.00\n"
                            "M-100030,2026_Mar_15T10:30:00.123Z,3010.00\n"
                            "M-100031,\"15_Mar_2026 10:30\",3110.00\n"
                            "M-100032,Mar_15_2026T10:30,3210.00\n"
                            "M-100033,\"15_Mar_2026 103000\",3310.00\n"
                            "M-100034,\"15_Mar_26 103000\",3410.00\n"
                            "M-100035,\"2026_Mar_15 103000\",3510.00\n"
                            "M-100036,\"15_Mar_2026 1030\",3610.00\n"
                            "M-100037,\"26_Mar_15 1030\",3710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 37)
            # An underscore month-name date governs as its calendar
            # date in day-first, month-first, and year-first order;
            # an underscore month-name datetime governs as its date
            # part. The two-digit year follows Python's %y pivot,
            # so "15_Mar_99" governs as 1999-03-15. A two-digit-year
            # year-first form ("26_Mar_15") reads day-first
            # ("26-Mar-15"), the same reading the hyphenated,
            # slash, and dot families already give it. Neither the
            # underscore branch (fullmatch, numeric components
            # only) nor the dot branch (requires dots) claims a
            # month-name form, so they reach the month-name branch
            # and its underscore-join rewrites. A "Sept" form
            # after an underscore ("15_Sept_2026") governs through
            # the "Sept" rewrite, whose lookbehind is a letter
            # test rather than a word boundary.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2015-03-26",
                 "2026-03-15", "2026-09-15", "2026-09-15",
                 "2026-09-15", "2026-03-05", "2026-03-05",
                 "2026-03-05", "2026-09-15", "1999-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2015-03-26"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 37)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_underscore_month_name_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,30_Feb_2026,120.50\n"
                            "M-100002,Feb_30_2026,200.00\n"
                            "M-100003,2026_Feb_30,310.00\n"
                            "M-100004,15_Foo_2026,410.00\n"
                            "M-100005,Foo_15_2026,510.00\n"
                            "M-100006,\"15_Mar_2026 25:00:00\",610.00\n"
                            "M-100007,\"Funday, 15_Mar_2026\",710.00\n"
                            "M-100008,\"15_Mar_2026 10:30:00 XYZ\",810.00\n"
                            "M-100009,15_Mar_2026T1030000z,910.00\n"
                            "M-100010,15_Mar_202610,1010.00\n"
                            "M-100011,15_Mar_2026_10:30:00,1110.00\n"
                            "M-100012,\"15_Mar_2026 XYZ\",1210.00\n"
                            "M-100013,15_Mar__2026,1310.00\n"
                            "M-100014,\"15_Mar_26 10300\",1410.00\n"
                            "M-100015,15_Mar_2026T10300,1510.00\n"
                            "M-100016,2026_Mar_15_,1610.00\n"
                            "M-100017,15_Mar_2026_,1710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 17)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 17)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 17})

    def test_read_claims_csv_normalizes_mixed_separator_month_name_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15_Mar-2026,120.50\n"
                            "M-100002,15-Mar_2026,200.00\n"
                            "M-100003,15/Mar_2026,310.00\n"
                            "M-100004,15_Mar/2026,410.00\n"
                            "M-100005,\"15 Mar_2026\",510.00\n"
                            "M-100006,15_March-2026,610.00\n"
                            "M-100007,15_mar-2026,710.00\n"
                            "M-100008,15_Sept-2026,810.00\n"
                            "M-100009,5_Mar-2026,910.00\n"
                            "M-100010,15_Mar-26,1010.00\n"
                            "M-100011,Mar_15-2026,1110.00\n"
                            "M-100012,Mar-15_2026,1210.00\n"
                            "M-100013,\"Mar 15_2026\",1310.00\n"
                            "M-100014,Mar/15_2026,1410.00\n"
                            "M-100015,March_15-2026,1510.00\n"
                            "M-100016,Sept_15-2026,1610.00\n"
                            "M-100017,2026_Mar-15,1710.00\n"
                            "M-100018,2026-Mar_15,1810.00\n"
                            "M-100019,2026/Mar_15,1910.00\n"
                            "M-100020,26_Mar-15,2010.00\n"
                            "M-100021,2026_Sept-15,2110.00\n"
                            "M-100022,\"15_Mar-2026 10:30:00\",2210.00\n"
                            "M-100023,\"Mar_15-2026 10:30:00\",2310.00\n"
                            "M-100024,2026_Mar-15T10:30:00,2410.00\n"
                            "M-100025,\"15-Mar_2026 10:30:00.123Z\",2510.00\n"
                            "M-100026,\"Mar_15-2026 10:30 AM\",2610.00\n"
                            "M-100027,\"15_Mar-2026 10 AM\",2710.00\n"
                            "M-100028,\"2026_Mar-15 10:30:00 GMT\",2810.00\n"
                            "M-100029,15_Mar-2026T103000,2910.00\n"
                            "M-100030,\"Sunday, 15_Mar-2026\",3010.00\n"
                            "M-100031,\"Sunday, 2026_Mar-15\",3110.00\n"
                            "M-100032,\"15_Mar-2026 10:30:00 AM Z\",3210.00\n"
                            "M-100033,2026_Mar-15T10:30:00.123Z,3310.00\n"
                            "M-100034,\"15_Mar-2026 10:30\",3410.00\n"
                            "M-100035,Mar_15-2026T10:30,3510.00\n"
                            "M-100036,\"15_Mar-2026 103000\",3610.00\n"
                            "M-100037,\"15_Mar-26 103000\",3710.00\n"
                            "M-100038,\"2026_Mar-15 103000\",3810.00\n"
                            "M-100039,\"15_Mar-2026 1030\",3910.00\n"
                            "M-100040,\"26_Mar-15 1030\",4010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 40)
            # A mixed-separator month-name date governs as its
            # calendar date in day-first, month-first, and
            # year-first order; a mixed-separator month-name
            # datetime governs as its date part. The two-digit
            # year follows Python's %y pivot, so "15_Mar-26"
            # governs as 2026-03-15. A two-digit-year year-first
            # form ("26_Mar-15") reads day-first ("26-Mar-15"),
            # the same reading the hyphenated, slash, dot, and
            # underscore families already give it. No
            # single-separator join matches a mixed form, so it
            # reaches the month-name branch's mixed joins, which
            # accept any of hyphen, slash, underscore, dot, or
            # space in each separator position. A "Sept" form
            # after an underscore ("15_Sept-2026") governs
            # through the "Sept" rewrite, whose lookbehind is a
            # letter test rather than a word boundary.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-09-15", "2026-03-05",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-09-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2015-03-26", "2026-09-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2015-03-26"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 40)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_mixed_separator_month_name_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,30_Feb-2026,120.50\n"
                            "M-100002,Feb_30-2026,200.00\n"
                            "M-100003,2026_Feb-30,310.00\n"
                            "M-100004,15_Foo-2026,410.00\n"
                            "M-100005,Foo_15-2026,510.00\n"
                            "M-100006,\"15_Mar-2026 25:00:00\",610.00\n"
                            "M-100007,\"Funday, 15_Mar-2026\",710.00\n"
                            "M-100008,\"15_Mar-2026 10:30:00 XYZ\",810.00\n"
                            "M-100009,15_Mar-2026T1030000z,910.00\n"
                            "M-100010,15_Mar-202610,1010.00\n"
                            "M-100011,15_Mar-2026_10:30:00,1110.00\n"
                            "M-100012,\"15_Mar-2026 XYZ\",1210.00\n"
                            "M-100013,15_Mar--2026,1310.00\n"
                            "M-100014,15_Mar-2026_,1410.00\n"
                            "M-100015,\"15_Mar-26 10300\",1510.00\n"
                            "M-100016,15_Mar-2026T10300,1610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 16)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 16)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 16})

    def test_read_claims_csv_normalizes_dot_mixed_month_name_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15.Mar-2026,120.50\n"
                            "M-100002,15.Mar_2026,200.00\n"
                            "M-100003,15.Mar/2026,310.00\n"
                            "M-100004,\"15.Mar 2026\",410.00\n"
                            "M-100005,15.March-2026,510.00\n"
                            "M-100006,15.mar-2026,610.00\n"
                            "M-100007,15.Sept-2026,710.00\n"
                            "M-100008,5.Mar-2026,810.00\n"
                            "M-100009,15.Mar-26,910.00\n"
                            "M-100010,15.Mar-2026.,1010.00\n"
                            "M-100011,Mar.15_2026,1110.00\n"
                            "M-100012,Mar.15/2026,1210.00\n"
                            "M-100013,\"Mar.15 2026\",1310.00\n"
                            "M-100014,March.15_2026,1410.00\n"
                            "M-100015,Mar.15-26,1510.00\n"
                            "M-100016,2026.Mar-15,1610.00\n"
                            "M-100017,2026.Mar_15,1710.00\n"
                            "M-100018,2026.Mar/15,1810.00\n"
                            "M-100019,2026.March-15,1910.00\n"
                            "M-100020,2026.Sept-15,2010.00\n"
                            "M-100021,26.Mar-15,2110.00\n"
                            "M-100022,2026_Mar.15,2210.00\n"
                            "M-100023,\"15.Mar-2026 10:30:00\",2310.00\n"
                            "M-100024,\"Mar.15_2026 10:30:00\",2410.00\n"
                            "M-100025,2026.Mar-15T10:30:00,2510.00\n"
                            "M-100026,\"15.Mar-2026 10:30:00.123Z\",2610.00\n"
                            "M-100027,\"Mar.15_2026 10:30 AM\",2710.00\n"
                            "M-100028,\"15.Mar-2026 10 AM\",2810.00\n"
                            "M-100029,\"2026.Mar-15 10:30:00 GMT\",2910.00\n"
                            "M-100030,15.Mar-2026T103000,3010.00\n"
                            "M-100031,\"Sunday, 15.Mar-2026\",3110.00\n"
                            "M-100032,\"Sunday, 2026.Mar-15\",3210.00\n"
                            "M-100033,\"15.Mar-2026 10:30:00 AM Z\",3310.00\n"
                            "M-100034,2026.Mar-15T10:30:00.123Z,3410.00\n"
                            "M-100035,\"15.Mar-2026 10:30\",3510.00\n"
                            "M-100036,Mar.15_2026T10:30,3610.00\n"
                            "M-100037,\"2026_Mar.15 10:30:00\",3710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 37)
            # A dot-mixed month-name date governs as its
            # calendar date in day-first, month-first, and
            # year-first order; a dot-mixed month-name
            # datetime governs as its date part. The two-digit
            # year follows Python's %y pivot, so "15.Mar-26"
            # governs as 2026-03-15. A two-digit-year year-first
            # form ("26.Mar-15") reads day-first ("26-Mar-15"),
            # the same reading the hyphenated, slash, dot, and
            # underscore families already give it. The
            # dot-mixed joins run before the period-drop
            # rewrites — the period-drop rewrites drop the
            # period after the month and leave "15Mar-2026",
            # which no format reads, so the form reaches the
            # month-name branch's dot-mixed joins instead. A
            # "Sept" form ("15.Sept-2026") governs through the
            # "Sept" rewrite, whose lookbehind is a letter
            # test rather than a word boundary. A single
            # trailing period ("15.Mar-2026.") governs through
            # the trailing-period rewrite after the join.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-09-15", "2026-03-05", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-09-15", "2015-03-26",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 37)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_dot_mixed_month_name_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,30.Feb-2026,120.50\n"
                            "M-100002,Feb.30_2026,200.00\n"
                            "M-100003,2026.Feb-30,310.00\n"
                            "M-100004,15.Foo-2026,410.00\n"
                            "M-100005,Foo.15-2026,510.00\n"
                            "M-100006,\"15.Mar-2026 25:00:00\",610.00\n"
                            "M-100007,\"Funday, 15.Mar-2026\",710.00\n"
                            "M-100008,\"15.Mar-2026 10:30:00 XYZ\",810.00\n"
                            "M-100009,15.Mar-2026T1030000z,910.00\n"
                            "M-100010,15.Mar-202610,1010.00\n"
                            "M-100011,15.Mar-2026_10:30:00,1110.00\n"
                            "M-100012,\"15.Mar-2026 XYZ\",1210.00\n"
                            "M-100013,15.Mar--2026,1310.00\n"
                            "M-100014,15.Mar-2026_,1410.00\n"
                            "M-100015,15.Mar..2026,1510.00\n"
                            "M-100016,Mar..15-2026,1610.00\n"
                            "M-100017,2026.Mar..15,1710.00\n"
                            "M-100018,Mar-15..2026,1810.00\n"
                            "M-100019,15-Mar..2026,1910.00\n"
                            "M-100020,15.Mar-2026..,2010.00\n"
                            "M-100021,15.Mar-2026.10:30:00,2110.00\n"
                            "M-100022,\"15.Mar-2026. 10300\",2210.00\n"
                            "M-100023,Mar.15-2026.10:30:00,2310.00\n"
                            "M-100024,15.Mar.2026T10300,2410.00\n"
                            "M-100025,2026_Mar..15,2510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 25)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 25)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 25})

    def test_read_claims_csv_normalizes_comma_month_name_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"15.Mar, 2026\",120.50\n"
                            "M-100002,\"15.March, 2026\",200.00\n"
                            "M-100003,\"15_Mar, 2026\",310.00\n"
                            "M-100004,\"15-Mar, 2026\",410.00\n"
                            "M-100005,\"15/Mar, 2026\",510.00\n"
                            "M-100006,\"15.mar, 2026\",610.00\n"
                            "M-100007,\"15.Sept, 2026\",710.00\n"
                            "M-100008,\"5.Mar, 2026\",810.00\n"
                            "M-100009,\"15.Mar, 26\",910.00\n"
                            "M-100010,\"15.Mar,2026\",1010.00\n"
                            "M-100011,\"15.Mar,  2026\",1110.00\n"
                            "M-100012,\"15 Mar, 2026\",1210.00\n"
                            "M-100013,\"15.Mar, 2026.\",1310.00\n"
                            "M-100014,\"15.Mar, 2026 10:30:00\",1410.00\n"
                            "M-100015,\"15.Mar, 2026 10:30 AM\",1510.00\n"
                            "M-100016,\"15.Mar, 2026T10:30:00\",1610.00\n"
                            "M-100017,\"15-Mar, 2026 10:30\",1710.00\n"
                            "M-100018,\"Sunday, 15.Mar, 2026\",1810.00\n"
                            "M-100019,\"15.Mar, 26 10:30:00\",1910.00\n"
                            "M-100020,\"15.Mar, 2026 10:30:00.123Z\",2010.00\n"
                            "M-100021,\"15/Mar, 2026T10:30\",2110.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 21)
            # A day-first comma month-name date governs as its
            # calendar date; a comma month-name datetime governs
            # as its date part. The two-digit year follows
            # Python's %y pivot, so "15.Mar, 26" governs as
            # 2026-03-15. A "Sept" form ("15.Sept, 2026")
            # governs through the "Sept" rewrite, and a single
            # trailing period ("15.Mar, 2026.") governs through
            # the trailing-period rewrite after the join. The
            # comma join runs before the period-drop rewrites —
            # the period-drop rewrites drop the period after
            # the month and leave "15Mar, 2026", which no
            # format reads, so the form reaches the comma join
            # instead.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-09-15", "2026-03-05", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 21)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_comma_month_name_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"30.Feb, 2026\",120.50\n"
                            "M-100002,\"15.Foo, 2026\",200.00\n"
                            "M-100003,\"Foo.15, 2026\",310.00\n"
                            "M-100004,\"15.Mar, 2026 25:00:00\",410.00\n"
                            "M-100005,\"Funday, 15.Mar, 2026\",510.00\n"
                            "M-100006,\"15.Mar, 2026 10:30:00 XYZ\",610.00\n"
                            "M-100007,\"15.Mar, 202610\",710.00\n"
                            "M-100008,\"15.Mar,, 2026\",810.00\n"
                            "M-100009,\"15.Mar, 2026,\",910.00\n"
                            "M-100010,\"15.Mar, 2026_10:30:00\",1010.00\n"
                            "M-100011,\"15.Mar, 2026..\",1110.00\n"
                            "M-100012,\"15.Mar., 2026\",1210.00\n"
                            "M-100013,\"15., Mar 2026\",1310.00\n"
                            "M-100014,\"15.Mar 2026,\",1410.00\n"
                            "M-100015,\",15.Mar, 2026\",1510.00\n"
                            "M-100016,\"15.Mar, 2026.10:30:00\",1610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 16)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 16)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 16})

    def test_read_claims_csv_normalizes_year_first_comma_month_name_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"2026.Mar, 15\",120.50\n"
                            "M-100002,\"2026.March, 15\",200.00\n"
                            "M-100003,\"2026-Mar, 15\",310.00\n"
                            "M-100004,\"2026/Mar, 15\",410.00\n"
                            "M-100005,\"2026_Mar, 15\",510.00\n"
                            "M-100006,\"2026.mar, 15\",610.00\n"
                            "M-100007,\"2026.Sept, 15\",710.00\n"
                            "M-100008,\"2026.Mar, 5\",810.00\n"
                            "M-100009,\"2026.Mar,15\",910.00\n"
                            "M-100010,\"2026.Mar,  15\",1010.00\n"
                            "M-100011,\"2026, Mar 15\",1110.00\n"
                            "M-100012,\"2026, March 15\",1210.00\n"
                            "M-100013,\"2026,Mar 15\",1310.00\n"
                            "M-100014,\"2026.Mar, 15 10:30:00\",1410.00\n"
                            "M-100015,\"2026.Mar, 15 10:30 AM\",1510.00\n"
                            "M-100016,\"2026.Mar, 15T10:30:00\",1610.00\n"
                            "M-100017,\"2026-Mar, 15 10:30\",1710.00\n"
                            "M-100018,\"Sunday, 2026.Mar, 15\",1810.00\n"
                            "M-100019,\"2026.Mar, 15 10:30:00.123Z\",1910.00\n"
                            "M-100020,\"2026/Mar, 15T10:30\",2010.00\n"
                            "M-100021,\"26.Mar, 15\",2110.00\n"
                            "M-100022,\"Mar 15,2026\",2210.00\n"
                            "M-100023,\"Mar 15,26\",2310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 23)
            # A year-first comma month-name date governs as its
            # calendar date; a year-first comma month-name
            # datetime governs as its date part. The comma may
            # sit after the month ("2026.Mar, 15") or after the
            # year ("2026, Mar 15"). A two-digit-year form
            # ("26.Mar, 15") keeps the day-first reading the
            # other families give it (2015-03-26), and a
            # month-first comma date with no space after the
            # comma ("Mar 15,2026", "Mar 15,26") governs
            # through the no-space join.
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-09-15", "2026-03-05", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2015-03-26",
                 "2026-03-15", "2026-03-15"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 23)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_year_first_comma_month_name_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"2026.Feb, 30\",120.50\n"
                            "M-100002,\"2026.Foo, 15\",200.00\n"
                            "M-100003,\"2026.Mar, 15 25:00:00\",310.00\n"
                            "M-100004,\"Funday, 2026.Mar, 15\",410.00\n"
                            "M-100005,\"2026.Mar, 15 10:30:00 XYZ\",510.00\n"
                            "M-100006,\"2026.Mar, 1510\",610.00\n"
                            "M-100007,\"2026.Mar,, 15\",710.00\n"
                            "M-100008,\"2026.Mar, 15,\",810.00\n"
                            "M-100009,\"2026.Mar, 15_10:30:00\",910.00\n"
                            "M-100010,\"2026.Mar, 15..\",1010.00\n"
                            "M-100011,\"2026.Mar., 15\",1110.00\n"
                            "M-100012,\",2026.Mar, 15\",1210.00\n"
                            "M-100013,\"2026.Mar, 15.10:30:00\",1310.00\n"
                            "M-100014,\"2026, Foo 15\",1410.00\n"
                            "M-100015,\"2026, Mar 32\",1510.00\n"
                            "M-100016,\"2026, Mar, 15\",1610.00\n"
                            "M-100017,\"Mar 32,2026\",1710.00\n"
                            "M-100018,\"Mar 15,2026 25:00:00\",1810.00\n"
                            "M-100019,\"Mar 15,202610\",1910.00\n"
                            "M-100020,\"Mar.15,, 2026\",2010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 20)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 20)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 20})

    def test_read_claims_csv_normalizes_dot_mixed_month_first_nospace_comma_and_two_digit_year_comma_after_year_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar.15,2026\",120.50\n"
                            "M-100002,\"Mar.15,26\",200.00\n"
                            "M-100003,\"March.15,2026\",310.00\n"
                            "M-100004,\"Mar.5,2026\",410.00\n"
                            "M-100005,\"Mar. 15,2026\",510.00\n"
                            "M-100006,\"Sept.15,2026\",610.00\n"
                            "M-100007,\"mar.15,2026\",710.00\n"
                            "M-100008,\"Mar-15,2026\",810.00\n"
                            "M-100009,\"Mar/15,2026\",910.00\n"
                            "M-100010,\"Mar_15,2026\",1010.00\n"
                            "M-100011,\"Mar.15,2026 10:30:00\",1110.00\n"
                            "M-100012,\"Mar.15,2026 10:30 AM\",1210.00\n"
                            "M-100013,\"Mar.15,2026T10:30:00\",1310.00\n"
                            "M-100014,\"Mar.15,26 10:30:00\",1410.00\n"
                            "M-100015,\"Sunday, Mar.15,2026\",1510.00\n"
                            "M-100016,\"Mar.15,2026 10:30:00.123Z\",1610.00\n"
                            "M-100017,\"26, Mar 15\",1710.00\n"
                            "M-100018,\"26,Mar 15\",1810.00\n"
                            "M-100019,\"26, March 15\",1910.00\n"
                            "M-100020,\"26, Mar 5\",2010.00\n"
                            "M-100021,\"26, mar 15\",2110.00\n"
                            "M-100022,\"26, Sept 15\",2210.00\n"
                            "M-100023,\"26, Mar 15 10:30:00\",2310.00\n"
                            "M-100024,\"26, Mar 15 10:30 AM\",2410.00\n"
                            "M-100025,\"26, Mar 15T10:30:00\",2510.00\n"
                            "M-100026,\"Sunday, 26, Mar 15\",2610.00\n"
                            "M-100027,\"26, Mar 15 10:30:00.123Z\",2710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 27)
            # A dot-mixed month-first comma date with no space
            # after the comma ("Mar.15,2026") governs as its
            # calendar date, as does a two-digit-year
            # comma-after-year date ("26, Mar 15") — the comma
            # marks the leading number as the year, so it reads
            # year-first (2026-03-15) through the reorder to
            # "Mar 15, 26". Without the comma, "26 Mar 15"
            # still reads day-first (2015-03-26).
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-05", "2026-03-15", "2026-09-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-05", "2026-03-15",
                 "2026-09-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 27)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_dot_mixed_nospace_comma_and_two_digit_year_comma_after_year_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar.15,,2026\",120.50\n"
                            "M-100002,\"Mar.15,2026,\",200.00\n"
                            "M-100003,\",Mar.15,2026\",310.00\n"
                            "M-100004,\"Mar.32,2026\",410.00\n"
                            "M-100005,\"Foo.15,2026\",510.00\n"
                            "M-100006,\"Mar.15,202610\",610.00\n"
                            "M-100007,\"Mar.15,2026 25:00:00\",710.00\n"
                            "M-100008,\"Mar.15,2026_10:30:00\",810.00\n"
                            "M-100009,\"Mar.15,2026.10:30:00\",910.00\n"
                            "M-100010,\"Mar.15,2026 XYZ\",1010.00\n"
                            "M-100011,\"Mar..15,2026\",1110.00\n"
                            "M-100012,\"Mar.15,, 2026\",1210.00\n"
                            "M-100013,\"26, Mar 32\",1310.00\n"
                            "M-100014,\"26, Foo 15\",1410.00\n"
                            "M-100015,\"26,, Mar 15\",1510.00\n"
                            "M-100016,\"26, Mar, 15\",1610.00\n"
                            "M-100017,\"26, Mar 15,\",1710.00\n"
                            "M-100018,\",26, Mar 15\",1810.00\n"
                            "M-100019,\"26, Mar 15 25:00:00\",1910.00\n"
                            "M-100020,\"26, Mar 15_10:30:00\",2010.00\n"
                            "M-100021,\"26, Mar 15 XYZ\",2110.00\n"
                            "M-100022,\"26, Feb 30\",2210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 22)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 22)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 22})

    def test_read_claims_csv_normalizes_sept_nospace_comma_multispace_and_two_digit_year_comma_after_month_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Sept 15,2026\",120.50\n"
                            "M-100002,\"Sept 15,26\",200.00\n"
                            "M-100003,\"Sept 15, 2026\",310.00\n"
                            "M-100004,\"Sept. 15,2026\",410.00\n"
                            "M-100005,\"Sept 5,2026\",510.00\n"
                            "M-100006,\"sept 15,2026\",610.00\n"
                            "M-100007,\"Sept  15,2026\",710.00\n"
                            "M-100008,\"September 15,2026\",810.00\n"
                            "M-100009,\"Sept 15,  2026\",910.00\n"
                            "M-100010,\"Mar  15,2026\",1010.00\n"
                            "M-100011,\"Sept.  15,2026\",1110.00\n"
                            "M-100012,\"Sept 15,2026 10:30:00\",1210.00\n"
                            "M-100013,\"Sept 15,2026 10:30 AM\",1310.00\n"
                            "M-100014,\"Sept 15,2026T10:30:00\",1410.00\n"
                            "M-100015,\"Sept 15,26 10:30:00\",1510.00\n"
                            "M-100016,\"Sunday, Sept 15,2026\",1610.00\n"
                            "M-100017,\"Sept 15,2026 10:30:00.123Z\",1710.00\n"
                            "M-100018,\"26.Mar, 15\",1810.00\n"
                            "M-100019,\"26.Mar,15\",1910.00\n"
                            "M-100020,\"26.Sept, 15\",2010.00\n"
                            "M-100021,\"26.mar, 15\",2110.00\n"
                            "M-100022,\"26.March, 15\",2210.00\n"
                            "M-100023,\"26.Mar,  15\",2310.00\n"
                            "M-100024,\"26.September, 15\",2410.00\n"
                            "M-100025,\"26-Mar, 15\",2510.00\n"
                            "M-100026,\"26/Mar, 15\",2610.00\n"
                            "M-100027,\"26_Mar, 15\",2710.00\n"
                            "M-100028,\"26 Mar, 15\",2810.00\n"
                            "M-100029,\"26.Mar, 32\",2910.00\n"
                            "M-100030,\"26.Feb, 30\",3010.00\n"
                            "M-100031,\"26.Mar, 15 10:30:00\",3110.00\n"
                            "M-100032,\"26.Mar, 15 10:30 AM\",3210.00\n"
                            "M-100033,\"26.Mar, 15T10:30:00\",3310.00\n"
                            "M-100034,\"26.Mar, 15 10:30:00.123Z\",3410.00\n"
                            "M-100035,\"Sunday, 26.Mar, 15\",3510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 35)
            # A "Sept" no-space-comma date governs as its
            # calendar date, and more than one space between the
            # month and the day governs too ("Sept  15,2026",
            # "Mar  15,2026", "Sept.  15,2026" through the
            # "Sept" rewrite). A two-digit-year comma-after-month
            # date ("26.Mar, 15") reads day-first (2015-03-26),
            # the same reading "15.Mar, 26" gives — the comma
            # sits after the month, not after the leading number,
            # so it does not mark the leading number as the year
            # the way "26, Mar 15" does; every separator reads
            # the same day-first way, and under that reading
            # "26.Mar, 32" and "26.Feb, 30" are valid dates
            # (day 26, year 32 / year 30).
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-09-15", "2026-09-15", "2026-09-15",
                 "2026-09-15", "2026-09-05", "2026-09-15",
                 "2026-09-15", "2026-09-15", "2026-09-15",
                 "2026-03-15", "2026-09-15", "2026-09-15",
                 "2026-09-15", "2026-09-15", "2026-09-15",
                 "2026-09-15", "2026-09-15", "2015-03-26",
                 "2015-03-26", "2015-09-26", "2015-03-26",
                 "2015-03-26", "2015-03-26", "2015-09-26",
                 "2015-03-26", "2015-03-26", "2015-03-26",
                 "2015-03-26", "2032-03-26", "2030-02-26",
                 "2015-03-26", "2015-03-26", "2015-03-26",
                 "2015-03-26", "2015-03-26"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 35)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_sept_nospace_comma_and_two_digit_year_comma_after_month_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Sept 32,2026\",120.50\n"
                            "M-100002,\"Sept 15,,2026\",200.00\n"
                            "M-100003,\"Sept 15,2026,\",310.00\n"
                            "M-100004,\",Sept 15,2026\",410.00\n"
                            "M-100005,\"Sept 15,202610\",510.00\n"
                            "M-100006,\"Sept 15,2026 25:00:00\",610.00\n"
                            "M-100007,\"Sept 15,2026_10:30:00\",710.00\n"
                            "M-100008,\"Sept 15,2026 XYZ\",810.00\n"
                            "M-100009,\"Sept..15,2026\",910.00\n"
                            "M-100010,\"Foo 15,2026\",1010.00\n"
                            "M-100011,\"Sept 15,2026.10:30:00\",1110.00\n"
                            "M-100012,\"Sept Feb 30,2026\",1210.00\n"
                            "M-100013,\"26..Mar, 15\",1310.00\n"
                            "M-100014,\"26.Foo, 15\",1410.00\n"
                            "M-100015,\"26.Mar,, 15\",1510.00\n"
                            "M-100016,\"26.Mar, 15,\",1610.00\n"
                            "M-100017,\",26.Mar, 15\",1710.00\n"
                            "M-100018,\"26.Mar, 15 25:00:00\",1810.00\n"
                            "M-100019,\"26.Mar, 15_10:30:00\",1910.00\n"
                            "M-100020,\"26.Mar, 15 XYZ\",2010.00\n"
                            "M-100021,\"26.Mar, 15.10:30:00\",2110.00\n"
                            "M-100022,\"26.Mar, 5\",2210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 22)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 22)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 22})

    def test_read_claims_csv_normalizes_space_separated_iso_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026 03 15,120.50\n"
                            "M-100002,2026 3 15,200.00\n"
                            "M-100003,2026 03 5,310.00\n"
                            "M-100004,2026 3 5,410.00\n"
                            "M-100005,\"Sunday, 2026 03 15\",510.00\n"
                            "M-100006,\"Mon, 2026 03 15\",610.00\n"
                            "M-100007,2026 03 15 10:30:00,710.00\n"
                            "M-100008,2026 03 15T10:30:00,810.00\n"
                            "M-100009,2026 03 15 10:30,910.00\n"
                            "M-100010,2026 03 15 10:30:00.123,1010.00\n"
                            "M-100011,2026 03 15 10:30:00Z,1110.00\n"
                            "M-100012,2026 03 15 10:30:00+05:30,1210.00\n"
                            "M-100013,2026 03 15 10:30:00 GMT,1310.00\n"
                            "M-100014,2026 03 15 10:30:00 AM,1410.00\n"
                            "M-100015,2026 03 15 10:30:00 pm,1510.00\n"
                            "M-100016,2026 03 15 10:30:00 AM Z,1610.00\n"
                            "M-100017,2026 03 15 10:30:00Z AM,1710.00\n"
                            "M-100018,\"Sunday, 2026 03 15 10:30:00 am +05:30\",1810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 18)
            # A space-separated ISO date governs as its calendar
            # date; a space-separated ISO datetime governs as its
            # date part; the time part is dropped, only the date
            # part governs. Single-digit month and day govern
            # too, as their calendar date ("2026 03 5" governs
            # as 2026-03-05, not 2026-03-15).
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-15", "2026-03-05",
                 "2026-03-05", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 18)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_separated_iso_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026 02 30,120.50\n"
                            "M-100002,2026 13 15,200.00\n"
                            "M-100003,2026 03 32,310.00\n"
                            "M-100004,\"Funday, 2026 03 15\",410.00\n"
                            "M-100005,2026 03 15 25:60:00,510.00\n"
                            "M-100006,2026 03 15 10:30:00 XYZ,610.00\n"
                            "M-100007,2026 03 15 10:30:00 XM,710.00\n"
                            "M-100008,2026 03 15 10:30:00+99:99,810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_two_digit_year_and_non_year_first_space_separated_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,26 03 15,120.50\n"
                            "M-100002,03 15 26,200.00\n"
                            "M-100003,15 03 26,310.00\n"
                            "M-100004,03 15 2026,410.00\n"
                            "M-100005,15 03 2026,510.00\n"
                            "M-100006,03 15 99,610.00\n"
                            "M-100007,03 15 69,710.00\n"
                            "M-100008,03 15 68,810.00\n"
                            "M-100009,3 5 26,910.00\n"
                            "M-100010,03 15 26 10:30:00,1010.00\n"
                            "M-100011,15 03 26T10:30:00,1110.00\n"
                            "M-100012,03 15 26 10:30,1210.00\n"
                            "M-100013,03 15 26 10:30:00.123,1310.00\n"
                            "M-100014,03 15 26 10:30:00Z,1410.00\n"
                            "M-100015,03 15 26 10:30:00+05:30,1510.00\n"
                            "M-100016,03 15 26 10:30:00 GMT,1610.00\n"
                            "M-100017,03 15 26 10:30:00 AM,1710.00\n"
                            "M-100018,\"Sunday, 03 15 26 10:30:00 am +05:30\",1810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 18)
            # A two-digit-year or non-year-first space-separated
            # date governs as its calendar date; a datetime
            # governs as its date part; the time part is
            # dropped, only the date part governs. The US form
            # is tried first, so only an unambiguous day-first
            # date reads day-first ("26 03 15" governs as
            # 2015-03-26, not 2026-03-15, and "15 03 26" as
            # 2026-03-15); there is no separate year-first
            # two-digit form. The two-digit year follows the
            # %y pivot ("03 15 99" governs as 1999-03-15,
            # "03 15 68" as 2068-03-15). Single-digit month and
            # day govern too, as their calendar date ("3 5 26"
            # governs as 2026-03-05).
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2015-03-26", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "1999-03-15",
                 "1969-03-15", "2068-03-15", "2026-03-05",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15",
                 "2026-03-15", "2026-03-15", "2026-03-15"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 18)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_two_digit_year_and_non_year_first_space_separated_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02 30 26,120.50\n"
                            "M-100002,13 15 26,200.00\n"
                            "M-100003,03 32 26,310.00\n"
                            "M-100004,\"Funday, 03 15 26\",410.00\n"
                            "M-100005,03 15 26 25:60:00,510.00\n"
                            "M-100006,03 15 26 10:30:00 XYZ,610.00\n"
                            "M-100007,03 15 26 10:30:00 XM,710.00\n"
                            "M-100008,03 15 26 10:30:00+99:99,810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_ampm_basic_iso_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315T103000 AM,120.50\n"
                            "M-100002,20260315T103000 PM,200.00\n"
                            "M-100003,20260315T1030 AM,310.00\n"
                            "M-100004,20260315T103000.123 AM,410.00\n"
                            "M-100005,20260315T103000 AM Z,510.00\n"
                            "M-100006,20260315T103000 AM +05:30,610.00\n"
                            "M-100007,20260315T103000 AM GMT,710.00\n"
                            "M-100008,20260315T103000Z AM,810.00\n"
                            "M-100009,20260315 103000 AM,910.00\n"
                            "M-100010,20260315 1030 PM,1010.00\n"
                            "M-100011,20260315T103000am,1110.00\n"
                            "M-100012,\"Sunday, 20260316T103000 AM\",1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            for i in range(11):
                self.assertEqual(rows[i]["service_date"], "2026-03-15")
            self.assertEqual(rows[11]["service_date"], "2026-03-16")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_basic_iso_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260230T103000 AM,120.50\n"
                            "M-100002,20260315T256000 AM,200.00\n"
                            "M-100003,20260315T103000 AM +99:99,310.00\n"
                            "M-100004,20260315T103000 AM XYZ,410.00\n"
                            "M-100005,20260315T103000 XM,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_ampm_underscore_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_03_15 10:30:00 AM,120.50\n"
                            "M-100002,2026_03_15 10:30:00.123 AM,200.00\n"
                            "M-100003,2026_03_15T09:00:00 PM,310.00\n"
                            "M-100004,\"Sunday, 2026_03_16 09:00:00 pm\",410.00\n"
                            "M-100005,2026_03_15 2:30pm,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_underscore_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_02_30 10:00:00 AM,120.50\n"
                            "M-100002,2026_03_15 10:30:00 XM,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ampm_tz_underscore_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_03_15 10:30:00 AM Z,120.50\n"
                            "M-100002,2026_03_15T09:00:00 PM -04:00,200.00\n"
                            "M-100003,2026_03_15 10:30:00.123 AM +05:30,310.00\n"
                            "M-100004,\"Sunday, 2026_03_16 10:30:00 am +05:30\",410.00\n"
                            "M-100005,2026_03_15 10:30:00Z AM,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_tz_underscore_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_02_30 10:00:00 AM Z,120.50\n"
                            "M-100002,2026_03_15 10:30:00 AM +99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ampm_numeric_hyphen_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-2026 10:30:00 AM,120.50\n"
                            "M-100002,03-15-2026 10:30:00.123 AM,200.00\n"
                            "M-100003,15-03-2026T09:00:00 PM,310.00\n"
                            "M-100004,\"Sunday, 03-16-2026 09:00:00 pm\",410.00\n"
                            "M-100005,03-15-2026 2:30pm,510.00\n"
                            "M-100006,03-04-2026 10:30:00 AM,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-04")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 6)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_numeric_hyphen_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02-30-2026 10:00:00 AM,120.50\n"
                            "M-100002,03-15-2026 10:30:00 XM,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ampm_tz_numeric_hyphen_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-2026 10:30:00 AM Z,120.50\n"
                            "M-100002,03-15-2026T09:00:00 PM -04:00,200.00\n"
                            "M-100003,03-15-2026 10:30:00.123 AM +05:30,310.00\n"
                            "M-100004,\"Sunday, 03-16-2026 10:30:00 am +05:30\",410.00\n"
                            "M-100005,03-15-2026 10:30:00Z AM,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_tz_numeric_hyphen_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02-30-2026 10:00:00 AM Z,120.50\n"
                            "M-100002,03-15-2026 10:30:00 AM +99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ampm_iso_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-03-15 10:30:00 AM,120.50\n"
                            "M-100002,2026-03-15 10:30:00.123 AM,200.00\n"
                            "M-100003,2026-03-15T09:00:00 PM,310.00\n"
                            "M-100004,\"Sunday, 2026-03-16 09:00:00 pm\",410.00\n"
                            "M-100005,2026-03-15 2:30pm,510.00\n"
                            "M-100006,2026-03-17T08:00:00.25 PM,610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            self.assertEqual(rows[5]["service_date"], "2026-03-17")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 6)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_iso_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-02-30 10:00:00 AM,120.50\n"
                            "M-100002,2026-03-15 10:30:00 XM,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_ampm_tz_iso_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-03-15 10:30:00 AM Z,120.50\n"
                            "M-100002,2026-03-15T09:00:00 PM -04:00,200.00\n"
                            "M-100003,2026-03-15 10:30:00.123 AM +05:30,310.00\n"
                            "M-100004,\"Sunday, 2026-03-16 09:00:00 pm Z\",410.00\n"
                            "M-100005,2026-03-15 10:30:00Z AM,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-15")
            self.assertEqual(rows[2]["service_date"], "2026-03-15")
            self.assertEqual(rows[3]["service_date"], "2026-03-16")
            self.assertEqual(rows[4]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 5)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_ampm_tz_iso_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-02-30 10:00:00 AM Z,120.50\n"
                            "M-100002,2026-03-15 10:30:00 AM +99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_lowercase_iso_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-03-15t10:30:00z,120.50\n"
                            "M-100002,2026-03-15t10:30:00,200.00\n"
                            "M-100003,2026-03-15T09:00:00z,310.00\n"
                            "M-100004,2026-03-15 10:30:00z,410.00\n"
                            "M-100005,2026-03-15t10:30:00.123z,510.00\n"
                            "M-100006,2026-03-15t10:30:00+05:30,610.00\n"
                            "M-100007,2026-03-15t10:30,710.00\n"
                            "M-100008,2026-03-15t10:30:00am,810.00\n"
                            "M-100009,\"Sunday, 2026-03-16t10:30:00z\",910.00\n"
                            "M-100010,2026 03 15t10:30:00,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            for row in rows[:8]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-16")
            self.assertEqual(rows[9]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 10)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_lowercase_iso_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-02-30t10:30:00z,120.50\n"
                            "M-100002,2026-03-15t10:30:00+99:99,200.00\n"
                            "M-100003,2026-03-15t10:30:00 xyz,310.00\n"
                            "M-100004,2026-03-15t10:30:00 xm,410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 4)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 4})

    def test_read_claims_csv_normalizes_lowercase_z_slash_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/2026 10:30:00z,120.50\n"
                            "M-100002,03/15/2026t10:30:00z,200.00\n"
                            "M-100003,15/03/2026 10:30:00z,310.00\n"
                            "M-100004,03/15/2026 10:30:00.123z,410.00\n"
                            "M-100005,03/15/2026 10:30:00 z,510.00\n"
                            "M-100006,03/15/2026T09:00:00z,610.00\n"
                            "M-100007,2026/03/15 10:30:00z,710.00\n"
                            "M-100008,03/15/26 10:30:00z,810.00\n"
                            "M-100009,\"Sunday, 03/16/2026 10:30:00z\",910.00\n"
                            "M-100010,03/15/2026 10:30:00 am z,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            for row in rows[:8]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-16")
            self.assertEqual(rows[9]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 10)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_lowercase_z_slash_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02/30/2026 10:00:00z,120.50\n"
                            "M-100002,03/15/2026 10:30:00.123+99:99,200.00\n"
                            "M-100003,03/15/2026 10:30:00 xyz,310.00\n"
                            "M-100004,\"Funday, 03/15/2026 10:30:00z\",410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 4)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 4})

    def test_read_claims_csv_normalizes_lowercase_z_dot_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15 10:30:00z,120.50\n"
                            "M-100002,2026.03.15t10:30:00z,200.00\n"
                            "M-100003,03.15.2026 10:30:00z,310.00\n"
                            "M-100004,2026.03.15 10:30:00.123z,410.00\n"
                            "M-100005,2026.03.15 10:30:00 z,510.00\n"
                            "M-100006,2026.03.15T09:00:00z,610.00\n"
                            "M-100007,15.03.2026 10:30:00z,710.00\n"
                            "M-100008,03.15.26 10:30:00z,810.00\n"
                            "M-100009,\"Sunday, 2026.03.16 10:30:00z\",910.00\n"
                            "M-100010,2026.03.15 10:30:00 am z,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            for row in rows[:8]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-16")
            self.assertEqual(rows[9]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 10)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_lowercase_z_dot_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.02.30 10:00:00z,120.50\n"
                            "M-100002,2026.03.15 10:30:00.123+99:99,200.00\n"
                            "M-100003,2026.03.15 10:30:00 xyz,310.00\n"
                            "M-100004,\"Funday, 2026.03.15 10:30:00z\",410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 4)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 4})

    def test_read_claims_csv_normalizes_lowercase_z_underscore_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_03_15 10:30:00z,120.50\n"
                            "M-100002,2026_03_15t10:30:00z,200.00\n"
                            "M-100003,03_15_2026 10:30:00z,310.00\n"
                            "M-100004,2026_03_15 10:30:00.123z,410.00\n"
                            "M-100005,2026_03_15 10:30:00 z,510.00\n"
                            "M-100006,2026_03_15T09:00:00z,610.00\n"
                            "M-100007,15_03_2026 10:30:00z,710.00\n"
                            "M-100008,03_15_26 10:30:00z,810.00\n"
                            "M-100009,\"Sunday, 2026_03_16 10:30:00z\",910.00\n"
                            "M-100010,2026_03_15 10:30:00 am z,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            for row in rows[:8]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-16")
            self.assertEqual(rows[9]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 10)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_lowercase_z_underscore_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_02_30 10:00:00z,120.50\n"
                            "M-100002,2026_03_15 10:30:00.123+99:99,200.00\n"
                            "M-100003,2026_03_15 10:30:00 xyz,310.00\n"
                            "M-100004,\"Funday, 2026_03_15 10:30:00z\",410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 4)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 4})

    def test_read_claims_csv_normalizes_lowercase_z_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315T103000z,120.50\n"
                            "M-100002,20260315t103000z,200.00\n"
                            "M-100003,20260315 10:30:00z,310.00\n"
                            "M-100004,20260315T103000.123z,410.00\n"
                            "M-100005,20260315 10:30:00 z,510.00\n"
                            "M-100006,20260315T09:00:00z,610.00\n"
                            "M-100007,20260315T1030z,710.00\n"
                            "M-100008,20260315 10:30z,810.00\n"
                            "M-100009,\"Sunday, 20260316T103000z\",910.00\n"
                            "M-100010,20260315 10:30:00z AM,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            for row in rows[:8]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-16")
            self.assertEqual(rows[9]["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 10)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_lowercase_z_compact_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260230T103000z,120.50\n"
                            "M-100002,20260315T103000+99:99,200.00\n"
                            "M-100003,20260315T103000 xyz,310.00\n"
                            "M-100004,\"Funday, 20260315T103000z\",410.00\n"
                            "M-100005,20260315T256000z,510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_lowercase_month_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"mar 15, 2026\",120.50\n"
                            "M-100002,15 mar 2026,200.00\n"
                            "M-100003,\"march 15, 2026\",310.00\n"
                            "M-100004,15 march 2026,410.00\n"
                            "M-100005,mar-15-2026,510.00\n"
                            "M-100006,15-mar-2026,610.00\n"
                            "M-100007,march 15 2026,710.00\n"
                            "M-100008,\"mar 15, 2026 10:30:00\",810.00\n"
                            "M-100009,15th of march 2026,910.00\n"
                            "M-100010,\"sunday, mar 16, 2026\",1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            for row in rows[:9]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[9]["service_date"], "2026-03-16")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 10)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_normalizes_lowercase_z_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"mar 15, 2026 10:30:00z\",120.50\n"
                            "M-100002,\"Mar 15, 2026 10:30:00z\",200.00\n"
                            "M-100003,\"mar 15, 2026 10:30:00 z\",310.00\n"
                            "M-100004,15 mar 2026 10:30:00z,410.00\n"
                            "M-100005,\"mar 15, 2026T10:30:00z\",510.00\n"
                            "M-100006,\"mar 15, 2026 10:30:00.123z\",610.00\n"
                            "M-100007,\"Mar 15, 2026 10:30:00z AM\",710.00\n"
                            "M-100008,\"mar 15, 2026 10:30:00 am z\",810.00\n"
                            "M-100009,\"sunday, mar 16, 2026 10:30:00z\",910.00\n"
                            "M-100010,15th of march 2026 10:30:00z,1010.00\n"
                            "M-100011,mar-15-2026 10:30:00z,1110.00\n"
                            "M-100012,\"mar 15, 26 10:30:00z\",1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            for row in rows[:8]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[8]["service_date"], "2026-03-16")
            for row in rows[9:]:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_lowercase_month_name_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"feb 30, 2026\",120.50\n"
                            "M-100002,\"mar 15, 2026 10:30:00 xyz\",200.00\n"
                            "M-100003,\"funday, mar 15, 2026\",310.00\n"
                            "M-100004,\"mar 32, 2026\",410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 4)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 4})

    def test_read_claims_csv_bad_lowercase_z_month_name_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"feb 30, 2026 10:00:00z\",120.50\n"
                            "M-100002,\"mar 15, 2026 10:30:00+99:99\",200.00\n"
                            "M-100003,\"mar 15, 2026 25:30:00z\",310.00\n"
                            "M-100004,\"mar 15, 2026 10:30:00zz\",410.00\n"
                            "M-100005,\"funday, mar 15, 2026 10:30:00z\",510.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_lowercase_w_week_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-w11-1,120.50\n"
                            "M-100002,2026w111,200.00\n"
                            "M-100003,2026-w11,310.00\n"
                            "M-100004,2026w11,410.00\n"
                            "M-100005,\"2026-w11 10:30:00\",510.00\n"
                            "M-100006,2026-w11T103000,610.00\n"
                            "M-100007,\"2026-w11 10:30:00 AM\",710.00\n"
                            "M-100008,\"Sunday, 2026-w11-1\",810.00\n"
                            "M-100009,26-w11-1,910.00\n"
                            "M-100010,26w111,1010.00\n"
                            "M-100011,26-w11,1110.00\n"
                            "M-100012,26w11,1210.00\n"
                            "M-100013,\"26-w11 10:30:00\",1310.00\n"
                            "M-100014,\"26-w11-1 10:30:00\",1410.00\n"
                            "M-100015,26w111T103000,1510.00\n"
                            "M-100016,99-w01-1,1610.00\n"
                            "M-100017,69w111,1710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 17)
            for row in rows[:15]:
                self.assertEqual(row["service_date"], "2026-03-09")
            self.assertEqual(rows[15]["service_date"], "1999-01-04")
            self.assertEqual(rows[16]["service_date"], "1969-03-10")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 17)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_lowercase_w_week_date_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2025-w53-1,120.50\n"
                            "M-100002,2026-w11-8,200.00\n"
                            "M-100003,2026-w00,310.00\n"
                            "M-100004,\"Funday, 2026-w11-1\",410.00\n"
                            "M-100005,\"2026-w11-1 25:60:00\",510.00\n"
                            "M-100006,\"2026-w11-1 10:30:00 XM\",610.00\n"
                            "M-100007,\"2026-w11-1 10:30:00+99:99\",710.00\n"
                            "M-100008,25-w53-1,810.00\n"
                            "M-100009,26-w11-8,910.00\n"
                            "M-100010,26-w00,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 10)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 10})

    def test_read_claims_csv_normalizes_lowercase_z_week_date_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"2026-W11-1 10:30:00z\",120.50\n"
                            "M-100002,2026-W11-1T103000z,200.00\n"
                            "M-100003,\"2026-W11 10:30:00z\",310.00\n"
                            "M-100004,\"2026-W11-1 10:30:00 z\",410.00\n"
                            "M-100005,\"2026-W11-1 10:30:00z AM\",510.00\n"
                            "M-100006,\"2026-W11-1 10:30:00 AM z\",610.00\n"
                            "M-100007,\"Sunday, 2026-W11-1 10:30:00z\",710.00\n"
                            "M-100008,\"2026-w11-1 10:30:00z\",810.00\n"
                            "M-100009,\"26-W11-1 10:30:00z\",910.00\n"
                            "M-100010,26W111T103000z,1010.00\n"
                            "M-100011,\"26-W11 10:30:00z\",1110.00\n"
                            "M-100012,\"26-W11-1 10:30:00z AM\",1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-09")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_lowercase_z_week_date_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"2025-W53-1 10:30:00z\",120.50\n"
                            "M-100002,\"2026-W11-8 10:30:00z\",200.00\n"
                            "M-100003,\"2026-W00 10:30:00z\",310.00\n"
                            "M-100004,\"Funday, 2026-W11-1 10:30:00z\",410.00\n"
                            "M-100005,\"2026-W11-1 25:60:00z\",510.00\n"
                            "M-100006,\"2026-W11-1 10:30:00z XM\",610.00\n"
                            "M-100007,\"2026-W11-1 10:30:00zz\",710.00\n"
                            "M-100008,\"25-W53-1 10:30:00z\",810.00\n"
                            "M-100009,\"26-W11-8 10:30:00z\",910.00\n"
                            "M-100010,\"26-W00 10:30:00z\",1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 10)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 10})

    def test_read_claims_csv_normalizes_lowercase_z_ordinal_hyphen_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"2026-074 10:30:00z\",120.50\n"
                            "M-100002,2026074T103000z,200.00\n"
                            "M-100003,2026-074T103000z,310.00\n"
                            "M-100004,\"2026-074 10:30:00 z\",410.00\n"
                            "M-100005,\"2026-074 10:30:00z AM\",510.00\n"
                            "M-100006,\"Sunday, 2026-074 10:30:00z\",610.00\n"
                            "M-100007,\"26-074 10:30:00z\",710.00\n"
                            "M-100008,26074T103000z,810.00\n"
                            "M-100009,26-074T103000z,910.00\n"
                            "M-100010,\"26074 10:30:00z AM\",1010.00\n"
                            "M-100011,\"15-03-2026 10:30:00z\",1110.00\n"
                            "M-100012,\"03-15-2026 10:30:00z\",1210.00\n"
                            "M-100013,\"03-15-2026 10:30:00 z\",1310.00\n"
                            "M-100014,\"03-15-2026 10:30:00z AM\",1410.00\n"
                            "M-100015,\"Sunday, 03-15-2026 10:30:00z\",1510.00\n"
                            "M-100016,\"15-03-26 10:30:00z\",1610.00\n"
                            "M-100017,\"03-15-26 10:30:00z\",1710.00\n"
                            "M-100018,\"031526 10:30:00z\",1810.00\n"
                            "M-100019,031526T103000z,1910.00\n"
                            "M-100020,\"031526 10:30:00 z\",2010.00\n"
                            "M-100021,\"031526 10:30:00z AM\",2110.00\n"
                            "M-100022,\"Sunday, 031526 10:30:00z\",2210.00\n"
                            "M-100023,\"150326 10:30:00z\",2310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 23)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 23)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_lowercase_z_ordinal_hyphen_compact_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"2026-366 10:30:00z\",120.50\n"
                            "M-100002,\"2026074 10:30:00zz\",200.00\n"
                            "M-100003,\"2026-074 10:30:00+99:99\",310.00\n"
                            "M-100004,\"Funday, 2026-074 10:30:00z\",410.00\n"
                            "M-100005,\"26-366 10:30:00z\",510.00\n"
                            "M-100006,\"26074 10:30:00zz\",610.00\n"
                            "M-100007,\"02-30-2026 10:30:00z\",710.00\n"
                            "M-100008,\"03-15-2026 10:30:00 XM\",810.00\n"
                            "M-100009,\"15-13-2026 10:30:00z\",910.00\n"
                            "M-100010,\"023026 10:30:00z\",1010.00\n"
                            "M-100011,\"031526 10:30:00zz\",1110.00\n"
                            "M-100012,\"031526 10:30:00+99:99\",1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 12)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 12})

    def test_read_claims_csv_normalizes_colonless_t_hyphen_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15-03-2026T103000z,120.50\n"
                            "M-100002,03-15-2026T103000z,200.00\n"
                            "M-100003,03-15-2026T103000Z,310.00\n"
                            "M-100004,15-03-2026T103000.123z,410.00\n"
                            "M-100005,03-15-2026T103000+05:30,510.00\n"
                            "M-100006,03-15-2026T103000+0530,610.00\n"
                            "M-100007,03-15-2026T103000-04:00,710.00\n"
                            "M-100008,03-15-2026T103000.123+05:30,810.00\n"
                            "M-100009,\"Sunday, 03-15-2026T103000z\",910.00\n"
                            "M-100010,\"03-15-2026T103000 AM\",1010.00\n"
                            "M-100011,\"03-15-2026T103000z AM\",1110.00\n"
                            "M-100012,\"03-15-2026T103000 AM Z\",1210.00\n"
                            "M-100013,03-15-2026T103000 GMT,1310.00\n"
                            "M-100014,\"03-15-2026T103000 AM GMT\",1410.00\n"
                            "M-100015,\"03-15-2026T103000 GMT AM\",1510.00\n"
                            "M-100016,15-03-26T103000z,1610.00\n"
                            "M-100017,03-15-26T103000z,1710.00\n"
                            "M-100018,03-15-26T103000.123z,1810.00\n"
                            "M-100019,\"03-15-26T103000 AM\",1910.00\n"
                            "M-100020,\"Sunday, 03-15-26T103000z\",2010.00\n"
                            "M-100021,26-03-15T103000z,2110.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 21)
            for row in rows[:20]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[20]["service_date"], "2015-03-26")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 21)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_colonless_t_hyphen_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02-30-2026T103000z,120.50\n"
                            "M-100002,03-15-2026T103000zz,200.00\n"
                            "M-100003,03-15-2026T103000+99:99,310.00\n"
                            "M-100004,\"Funday, 03-15-2026T103000z\",410.00\n"
                            "M-100005,\"03-15-2026T103000 XM\",510.00\n"
                            "M-100006,15-13-2026T103000z,610.00\n"
                            "M-100007,03-15-2026T103000 XYZ,710.00\n"
                            "M-100008,\"03-15-2026T103000 AM +99:99\",810.00\n"
                            "M-100009,02-30-26T103000z,910.00\n"
                            "M-100010,03-15-2026T103000.123zz,1010.00\n"
                            "M-100011,03-15-2026T10300z,1110.00\n"
                            "M-100012,03-15-2026T1030000z,1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 12)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 12})

    def test_read_claims_csv_normalizes_noseconds_and_space_colonless_hyphen_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-2026T1030z,120.50\n"
                            "M-100002,15-03-2026T1030z,200.00\n"
                            "M-100003,03-15-26T1030z,310.00\n"
                            "M-100004,03-15-2026T1030Z,410.00\n"
                            "M-100005,03-15-2026T1030,510.00\n"
                            "M-100006,03-15-2026T1030+05:30,610.00\n"
                            "M-100007,03-15-2026T1030+0530,710.00\n"
                            "M-100008,03-15-2026T1030 GMT,810.00\n"
                            "M-100009,\"Sunday, 03-15-2026T1030z\",910.00\n"
                            "M-100010,\"03-15-2026T1030 AM\",1010.00\n"
                            "M-100011,\"03-15-2026T1030z AM\",1110.00\n"
                            "M-100012,\"03-15-2026T1030 AM Z\",1210.00\n"
                            "M-100013,\"03-15-2026T1030 AM GMT\",1310.00\n"
                            "M-100014,\"03-15-2026T1030 GMT AM\",1410.00\n"
                            "M-100015,15-03-26T1030z,1510.00\n"
                            "M-100016,03-15-2026 103000z,1610.00\n"
                            "M-100017,03-15-2026 103000,1710.00\n"
                            "M-100018,15-03-2026 103000z,1810.00\n"
                            "M-100019,03-15-26 103000z,1910.00\n"
                            "M-100020,03-15-2026 103000.123z,2010.00\n"
                            "M-100021,03-15-2026 103000+05:30,2110.00\n"
                            "M-100022,03-15-2026 103000 GMT,2210.00\n"
                            "M-100023,\"Sunday, 03-15-2026 103000z\",2310.00\n"
                            "M-100024,\"03-15-2026 103000 AM\",2410.00\n"
                            "M-100025,\"03-15-2026 103000z AM\",2510.00\n"
                            "M-100026,\"03-15-2026 103000 AM Z\",2610.00\n"
                            "M-100027,03-15-2026 1030z,2710.00\n"
                            "M-100028,03-15-2026 1030,2810.00\n"
                            "M-100029,15-03-2026 1030z,2910.00\n"
                            "M-100030,03-15-26 1030z,3010.00\n"
                            "M-100031,\"Sunday, 03-15-2026 1030z\",3110.00\n"
                            "M-100032,\"03-15-2026 1030 AM\",3210.00\n"
                            "M-100033,26-03-15T1030z,3310.00\n"
                            "M-100034,26-03-15 103000z,3410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 34)
            for row in rows[:32]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[32]["service_date"], "2015-03-26")
            self.assertEqual(rows[33]["service_date"], "2015-03-26")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 34)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_noseconds_and_space_colonless_hyphen_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02-30-2026T1030z,120.50\n"
                            "M-100002,03-15-2026T1030zz,200.00\n"
                            "M-100003,03-15-2026T1030+99:99,310.00\n"
                            "M-100004,\"Funday, 03-15-2026T1030z\",410.00\n"
                            "M-100005,\"03-15-2026T1030 XM\",510.00\n"
                            "M-100006,15-13-2026T1030z,610.00\n"
                            "M-100007,03-15-2026T1030 XYZ,710.00\n"
                            "M-100008,\"03-15-2026T1030 AM +99:99\",810.00\n"
                            "M-100009,02-30-26T1030z,910.00\n"
                            "M-100010,03-15-2026T1030.123z,1010.00\n"
                            "M-100011,03-15-2026T10300z,1110.00\n"
                            "M-100012,03-15-2026T1030000z,1210.00\n"
                            "M-100013,02-30-2026 103000z,1310.00\n"
                            "M-100014,03-15-2026 103000zz,1410.00\n"
                            "M-100015,03-15-2026 103000+99:99,1510.00\n"
                            "M-100016,\"Funday, 03-15-2026 103000z\",1610.00\n"
                            "M-100017,\"03-15-2026 103000 XM\",1710.00\n"
                            "M-100018,03-15-2026 103000 XYZ,1810.00\n"
                            "M-100019,02-30-2026 1030z,1910.00\n"
                            "M-100020,03-15-2026 10300z,2010.00\n"
                            "M-100021,03-15-2026 1030000z,2110.00\n"
                            "M-100022,\"03-15-2026 1030 AM +99:99\",2210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 22)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 22)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 22})

    def test_read_claims_csv_normalizes_colonless_slash_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03/15/2026T103000z,120.50\n"
                            "M-100002,15/03/2026T103000z,200.00\n"
                            "M-100003,03/15/26T103000z,310.00\n"
                            "M-100004,03/15/2026T103000Z,410.00\n"
                            "M-100005,03/15/2026T103000,510.00\n"
                            "M-100006,03/15/2026T103000+05:30,610.00\n"
                            "M-100007,03/15/2026T103000+0530,710.00\n"
                            "M-100008,03/15/2026T103000 GMT,810.00\n"
                            "M-100009,\"Sunday, 03/15/2026T103000z\",910.00\n"
                            "M-100010,\"03/15/2026T103000 AM\",1010.00\n"
                            "M-100011,\"03/15/2026T103000z AM\",1110.00\n"
                            "M-100012,\"03/15/2026T103000 AM Z\",1210.00\n"
                            "M-100013,\"03/15/2026T103000 AM GMT\",1310.00\n"
                            "M-100014,\"03/15/2026T103000 GMT AM\",1410.00\n"
                            "M-100015,03/15/2026T103000.123z,1510.00\n"
                            "M-100016,03/15/2026T103000am,1610.00\n"
                            "M-100017,15/03/26T103000z,1710.00\n"
                            "M-100018,2026/03/15T103000z,1810.00\n"
                            "M-100019,03/15/2026T1030z,1910.00\n"
                            "M-100020,15/03/2026T1030z,2010.00\n"
                            "M-100021,03/15/26T1030z,2110.00\n"
                            "M-100022,03/15/2026T1030,2210.00\n"
                            "M-100023,03/15/2026T1030+05:30,2310.00\n"
                            "M-100024,03/15/2026T1030 GMT,2410.00\n"
                            "M-100025,\"Sunday, 03/15/2026T1030z\",2510.00\n"
                            "M-100026,\"03/15/2026T1030 AM\",2610.00\n"
                            "M-100027,\"03/15/2026T1030z AM\",2710.00\n"
                            "M-100028,03/15/2026 103000z,2810.00\n"
                            "M-100029,03/15/2026 103000,2910.00\n"
                            "M-100030,15/03/2026 103000z,3010.00\n"
                            "M-100031,03/15/26 103000z,3110.00\n"
                            "M-100032,2026/03/15 103000z,3210.00\n"
                            "M-100033,03/15/2026 103000.123z,3310.00\n"
                            "M-100034,03/15/2026 103000+05:30,3410.00\n"
                            "M-100035,03/15/2026 103000 GMT,3510.00\n"
                            "M-100036,\"Sunday, 03/15/2026 103000z\",3610.00\n"
                            "M-100037,\"03/15/2026 103000 AM\",3710.00\n"
                            "M-100038,\"03/15/2026 103000z AM\",3810.00\n"
                            "M-100039,\"03/15/2026 103000 AM Z\",3910.00\n"
                            "M-100040,03/15/2026 1030z,4010.00\n"
                            "M-100041,03/15/2026 1030,4110.00\n"
                            "M-100042,15/03/2026 1030z,4210.00\n"
                            "M-100043,03/15/26 1030z,4310.00\n"
                            "M-100044,\"Sunday, 03/15/2026 1030z\",4410.00\n"
                            "M-100045,\"03/15/2026 1030 AM\",4510.00\n"
                            "M-100046,26/03/15T103000z,4610.00\n"
                            "M-100047,26/03/15 103000z,4710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 47)
            for row in rows[:45]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[45]["service_date"], "2015-03-26")
            self.assertEqual(rows[46]["service_date"], "2015-03-26")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 47)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_colonless_slash_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02/30/2026T103000z,120.50\n"
                            "M-100002,03/15/2026T103000zz,200.00\n"
                            "M-100003,03/15/2026T103000+99:99,310.00\n"
                            "M-100004,\"Funday, 03/15/2026T103000z\",410.00\n"
                            "M-100005,\"03/15/2026T103000 XM\",510.00\n"
                            "M-100006,15/13/2026T103000z,610.00\n"
                            "M-100007,03/15/2026T103000 XYZ,710.00\n"
                            "M-100008,\"03/15/2026T103000 AM +99:99\",810.00\n"
                            "M-100009,02/30/26T103000z,910.00\n"
                            "M-100010,03/15/2026T256000z,1010.00\n"
                            "M-100011,03/15/2026T106000z,1110.00\n"
                            "M-100012,03/15/2026T1030000z,1210.00\n"
                            "M-100013,02/30/2026T1030z,1310.00\n"
                            "M-100014,03/15/2026T1030+99:99,1410.00\n"
                            "M-100015,03/15/2026T103060z,1510.00\n"
                            "M-100016,02/30/2026 103000z,1610.00\n"
                            "M-100017,03/15/2026 103000zz,1710.00\n"
                            "M-100018,03/15/2026 103000+99:99,1810.00\n"
                            "M-100019,\"Funday, 03/15/2026 103000z\",1910.00\n"
                            "M-100020,\"03/15/2026 103000 XM\",2010.00\n"
                            "M-100021,03/15/2026 256000z,2110.00\n"
                            "M-100022,03/15/2026 1030000z,2210.00\n"
                            "M-100023,03/15/2026T103000.1234567z,2310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 23)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 23)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 23})

    def test_read_claims_csv_normalizes_colonless_dot_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15T103000z,120.50\n"
                            "M-100002,03.15.2026T103000z,200.00\n"
                            "M-100003,15.03.2026T103000z,310.00\n"
                            "M-100004,03.15.26T103000z,410.00\n"
                            "M-100005,15.03.26T103000z,510.00\n"
                            "M-100006,2026.03.15T103000Z,610.00\n"
                            "M-100007,2026.03.15T103000,710.00\n"
                            "M-100008,2026.03.15T103000+05:30,810.00\n"
                            "M-100009,2026.03.15T103000+0530,910.00\n"
                            "M-100010,2026.03.15T103000 GMT,1010.00\n"
                            "M-100011,\"Sunday, 2026.03.15T103000z\",1110.00\n"
                            "M-100012,\"2026.03.15T103000 AM\",1210.00\n"
                            "M-100013,\"2026.03.15T103000z AM\",1310.00\n"
                            "M-100014,\"2026.03.15T103000 AM Z\",1410.00\n"
                            "M-100015,\"2026.03.15T103000 AM GMT\",1510.00\n"
                            "M-100016,\"2026.03.15T103000 GMT AM\",1610.00\n"
                            "M-100017,2026.03.15T103000.123z,1710.00\n"
                            "M-100018,2026.03.15T103000am,1810.00\n"
                            "M-100019,26.03.15T103000z,1910.00\n"
                            "M-100020,26.03.2015T103000z,2010.00\n"
                            "M-100021,2026.03.15T1030z,2110.00\n"
                            "M-100022,03.15.2026T1030z,2210.00\n"
                            "M-100023,15.03.2026T1030z,2310.00\n"
                            "M-100024,03.15.26T1030z,2410.00\n"
                            "M-100025,2026.03.15T1030,2510.00\n"
                            "M-100026,2026.03.15T1030+05:30,2610.00\n"
                            "M-100027,2026.03.15T1030 GMT,2710.00\n"
                            "M-100028,\"Sunday, 2026.03.15T1030z\",2810.00\n"
                            "M-100029,\"2026.03.15T1030 AM\",2910.00\n"
                            "M-100030,\"2026.03.15T1030z AM\",3010.00\n"
                            "M-100031,2026.03.15T1030.123z,3110.00\n"
                            "M-100032,2026.03.15 103000z,3210.00\n"
                            "M-100033,2026.03.15 103000,3310.00\n"
                            "M-100034,03.15.2026 103000z,3410.00\n"
                            "M-100035,15.03.2026 103000z,3510.00\n"
                            "M-100036,03.15.26 103000z,3610.00\n"
                            "M-100037,2026.03.15 103000.123z,3710.00\n"
                            "M-100038,2026.03.15 103000+05:30,3810.00\n"
                            "M-100039,2026.03.15 103000 GMT,3910.00\n"
                            "M-100040,\"Sunday, 2026.03.15 103000z\",4010.00\n"
                            "M-100041,\"2026.03.15 103000 AM\",4110.00\n"
                            "M-100042,\"2026.03.15 103000z AM\",4210.00\n"
                            "M-100043,\"2026.03.15 103000 AM Z\",4310.00\n"
                            "M-100044,2026.03.15 1030z,4410.00\n"
                            "M-100045,2026.03.15 1030,4510.00\n"
                            "M-100046,03.15.26 1030z,4610.00\n"
                            "M-100047,\"Sunday, 2026.03.15 1030z\",4710.00\n"
                            "M-100048,\"2026.03.15 1030 AM\",4810.00\n"
                            "M-100049,26.03.15 103000z,4910.00\n"
                            "M-100050,26.03.2015 103000z,5010.00\n"
                            "M-100051,2026.03.15T10300z,5110.00\n"
                            "M-100052,2026.03.15T103z,5210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 52)
            for row in rows[:18]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[18]["service_date"], "2015-03-26")
            self.assertEqual(rows[19]["service_date"], "2015-03-26")
            for row in rows[20:48]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[48]["service_date"], "2015-03-26")
            self.assertEqual(rows[49]["service_date"], "2015-03-26")
            for row in rows[50:52]:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 52)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_colonless_dot_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.02.30T103000z,120.50\n"
                            "M-100002,2026.03.15T103000zz,200.00\n"
                            "M-100003,2026.03.15T103000+99:99,310.00\n"
                            "M-100004,\"Funday, 2026.03.15T103000z\",410.00\n"
                            "M-100005,\"2026.03.15T103000 XM\",510.00\n"
                            "M-100006,15.13.2026T103000z,610.00\n"
                            "M-100007,2026.03.15T103000 XYZ,710.00\n"
                            "M-100008,\"2026.03.15T103000 AM +99:99\",810.00\n"
                            "M-100009,02.30.26T103000z,910.00\n"
                            "M-100010,2026.03.15T256000z,1010.00\n"
                            "M-100011,2026.03.15T106000z,1110.00\n"
                            "M-100012,2026.03.15T1030000z,1210.00\n"
                            "M-100013,2026.02.30T1030z,1310.00\n"
                            "M-100014,2026.03.15T1030+99:99,1410.00\n"
                            "M-100015,2026.03.15T103060z,1510.00\n"
                            "M-100016,2026.02.30 103000z,1610.00\n"
                            "M-100017,2026.03.15 103000zz,1710.00\n"
                            "M-100018,2026.03.15 103000+99:99,1810.00\n"
                            "M-100019,\"Funday, 2026.03.15 103000z\",1910.00\n"
                            "M-100020,\"2026.03.15 103000 XM\",2010.00\n"
                            "M-100021,2026.03.15 256000z,2110.00\n"
                            "M-100022,2026.03.15 1030000z,2210.00\n"
                            "M-100023,2026.03.15T103000.1234567z,2310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 23)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 23)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 23})

    def test_read_claims_csv_normalizes_colonless_underscore_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_03_15T103000z,120.50\n"
                            "M-100002,03_15_2026T103000z,200.00\n"
                            "M-100003,15_03_2026T103000z,310.00\n"
                            "M-100004,03_15_26T103000z,410.00\n"
                            "M-100005,15_03_26T103000z,510.00\n"
                            "M-100006,2026_03_15T103000Z,610.00\n"
                            "M-100007,2026_03_15T103000,710.00\n"
                            "M-100008,2026_03_15T103000+05:30,810.00\n"
                            "M-100009,2026_03_15T103000+0530,910.00\n"
                            "M-100010,2026_03_15T103000 GMT,1010.00\n"
                            "M-100011,\"Sunday, 2026_03_15T103000z\",1110.00\n"
                            "M-100012,\"2026_03_15T103000 AM\",1210.00\n"
                            "M-100013,\"2026_03_15T103000z AM\",1310.00\n"
                            "M-100014,\"2026_03_15T103000 AM Z\",1410.00\n"
                            "M-100015,\"2026_03_15T103000 AM GMT\",1510.00\n"
                            "M-100016,\"2026_03_15T103000 GMT AM\",1610.00\n"
                            "M-100017,2026_03_15T103000.123z,1710.00\n"
                            "M-100018,2026_03_15T103000am,1810.00\n"
                            "M-100019,26_03_15T103000z,1910.00\n"
                            "M-100020,26_03_2015T103000z,2010.00\n"
                            "M-100021,2026_03_15T1030z,2110.00\n"
                            "M-100022,03_15_2026T1030z,2210.00\n"
                            "M-100023,15_03_2026T1030z,2310.00\n"
                            "M-100024,03_15_26T1030z,2410.00\n"
                            "M-100025,2026_03_15T1030,2510.00\n"
                            "M-100026,2026_03_15T1030+05:30,2610.00\n"
                            "M-100027,2026_03_15T1030 GMT,2710.00\n"
                            "M-100028,\"Sunday, 2026_03_15T1030z\",2810.00\n"
                            "M-100029,\"2026_03_15T1030 AM\",2910.00\n"
                            "M-100030,\"2026_03_15T1030z AM\",3010.00\n"
                            "M-100031,2026_03_15 103000z,3110.00\n"
                            "M-100032,2026_03_15 103000,3210.00\n"
                            "M-100033,03_15_2026 103000z,3310.00\n"
                            "M-100034,15_03_2026 103000z,3410.00\n"
                            "M-100035,03_15_26 103000z,3510.00\n"
                            "M-100036,2026_03_15 103000.123z,3610.00\n"
                            "M-100037,2026_03_15 103000+05:30,3710.00\n"
                            "M-100038,2026_03_15 103000 GMT,3810.00\n"
                            "M-100039,\"Sunday, 2026_03_15 103000z\",3910.00\n"
                            "M-100040,\"2026_03_15 103000 AM\",4010.00\n"
                            "M-100041,\"2026_03_15 103000z AM\",4110.00\n"
                            "M-100042,\"2026_03_15 103000 AM Z\",4210.00\n"
                            "M-100043,2026_03_15 1030z,4310.00\n"
                            "M-100044,2026_03_15 1030,4410.00\n"
                            "M-100045,03_15_26 1030z,4510.00\n"
                            "M-100046,\"Sunday, 2026_03_15 1030z\",4610.00\n"
                            "M-100047,\"2026_03_15 1030 AM\",4710.00\n"
                            "M-100048,26_03_15 103000z,4810.00\n"
                            "M-100049,26_03_2015 103000z,4910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 49)
            for row in rows[:18]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[18]["service_date"], "2015-03-26")
            self.assertEqual(rows[19]["service_date"], "2015-03-26")
            for row in rows[20:47]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[47]["service_date"], "2015-03-26")
            self.assertEqual(rows[48]["service_date"], "2015-03-26")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 49)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_colonless_underscore_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_02_30T103000z,120.50\n"
                            "M-100002,2026_03_15T103000zz,200.00\n"
                            "M-100003,2026_03_15T103000+99:99,310.00\n"
                            "M-100004,\"Funday, 2026_03_15T103000z\",410.00\n"
                            "M-100005,\"2026_03_15T103000 XM\",510.00\n"
                            "M-100006,15_13_2026T103000z,610.00\n"
                            "M-100007,2026_03_15T103000 XYZ,710.00\n"
                            "M-100008,\"2026_03_15T103000 AM +99:99\",810.00\n"
                            "M-100009,02_30_26T103000z,910.00\n"
                            "M-100010,2026_03_15T256000z,1010.00\n"
                            "M-100011,2026_03_15T106000z,1110.00\n"
                            "M-100012,2026_03_15T1030000z,1210.00\n"
                            "M-100013,2026_02_30T1030z,1310.00\n"
                            "M-100014,2026_03_15T1030+99:99,1410.00\n"
                            "M-100015,2026_03_15T103060z,1510.00\n"
                            "M-100016,2026_02_30 103000z,1610.00\n"
                            "M-100017,2026_03_15 103000zz,1710.00\n"
                            "M-100018,2026_03_15 103000+99:99,1810.00\n"
                            "M-100019,\"Funday, 2026_03_15 103000z\",1910.00\n"
                            "M-100020,\"2026_03_15 103000 XM\",2010.00\n"
                            "M-100021,2026_03_15 256000z,2110.00\n"
                            "M-100022,2026_03_15 1030000z,2210.00\n"
                            "M-100023,2026_03_15T103000.1234567z,2310.00\n"
                            "M-100024,2026_03_15T1030.123z,2410.00\n"
                            "M-100025,2026_03_15T10300z,2510.00\n"
                            "M-100026,2026_03_15T103000GMT,2610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 26)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 26)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 26})

    def test_read_claims_csv_normalizes_colonless_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar 15, 2026T103000z\",120.50\n"
                            "M-100002,\"March 15, 2026T103000z\",200.00\n"
                            "M-100003,15 Mar 2026T103000z,310.00\n"
                            "M-100004,15-Mar-2026T103000z,410.00\n"
                            "M-100005,Mar-15-2026T103000z,510.00\n"
                            "M-100006,\"Mar 15, 2026T103000Z\",610.00\n"
                            "M-100007,\"Mar 15, 2026T103000\",710.00\n"
                            "M-100008,\"Mar 15, 2026T103000+05:30\",810.00\n"
                            "M-100009,\"Mar 15, 2026T103000+0530\",910.00\n"
                            "M-100010,\"Mar 15, 2026T103000 GMT\",1010.00\n"
                            "M-100011,\"Mar 15, 2026T103000.123z\",1110.00\n"
                            "M-100012,\"Mar 15, 2026 103000z\",1210.00\n"
                            "M-100013,\"Mar 15, 2026 103000\",1310.00\n"
                            "M-100014,15 Mar 2026 103000z,1410.00\n"
                            "M-100015,\"Mar 15, 2026T1030z\",1510.00\n"
                            "M-100016,\"Mar 15, 2026T1030\",1610.00\n"
                            "M-100017,\"Mar 15, 2026 1030z\",1710.00\n"
                            "M-100018,\"Mar 15, 2026T103000 AM\",1810.00\n"
                            "M-100019,\"Mar 15, 2026T103000z AM\",1910.00\n"
                            "M-100020,\"Mar 15, 2026T103000 AM Z\",2010.00\n"
                            "M-100021,\"Mar 15, 2026T103000 AM GMT\",2110.00\n"
                            "M-100022,\"Mar 15, 2026T103000 GMT AM\",2210.00\n"
                            "M-100023,\"Mar 15, 2026T103000am\",2310.00\n"
                            "M-100024,\"Sunday, Mar 15, 2026T103000z\",2410.00\n"
                            "M-100025,\"Mar 15, 26T103000z\",2510.00\n"
                            "M-100026,15 Mar 26T103000z,2610.00\n"
                            "M-100027,\"mar 15, 2026T103000z\",2710.00\n"
                            "M-100028,\"Mar 15th, 2026T103000z\",2810.00\n"
                            "M-100029,15th of March 2026T103000z,2910.00\n"
                            "M-100030,\"Mar 15, 2026T103000.123456z\",3010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 30)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 30)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_colonless_month_name_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 2026T103000z\",120.50\n"
                            "M-100002,\"Mar 15, 2026T103000zz\",200.00\n"
                            "M-100003,\"Mar 15, 2026T103000+99:99\",310.00\n"
                            "M-100004,\"Funday, Mar 15, 2026T103000z\",410.00\n"
                            "M-100005,\"Mar 15, 2026T103000 XM\",510.00\n"
                            "M-100006,\"Mar 32, 2026T103000z\",610.00\n"
                            "M-100007,\"Mar 15, 2026T103000 XYZ\",710.00\n"
                            "M-100008,\"Mar 15, 2026T103000 AM +99:99\",810.00\n"
                            "M-100009,\"Feb 30, 26T103000z\",910.00\n"
                            "M-100010,\"Mar 15, 2026T256000z\",1010.00\n"
                            "M-100011,\"Mar 15, 2026T106000z\",1110.00\n"
                            "M-100012,\"Mar 15, 2026T1030000z\",1210.00\n"
                            "M-100013,\"Feb 30, 2026T1030z\",1310.00\n"
                            "M-100014,\"Mar 15, 2026T1030+99:99\",1410.00\n"
                            "M-100015,\"Mar 15, 2026T103060z\",1510.00\n"
                            "M-100016,\"Feb 30, 2026 103000z\",1610.00\n"
                            "M-100017,\"Mar 15, 2026 103000zz\",1710.00\n"
                            "M-100018,\"Mar 15, 2026 103000+99:99\",1810.00\n"
                            "M-100019,\"Funday, Mar 15, 2026 103000z\",1910.00\n"
                            "M-100020,\"Mar 15, 2026 103000 XM\",2010.00\n"
                            "M-100021,\"Mar 15, 2026 256000z\",2110.00\n"
                            "M-100022,\"Mar 15, 2026 1030000z\",2210.00\n"
                            "M-100023,\"Mar 15, 2026T103000.1234567z\",2310.00\n"
                            "M-100024,\"Mar 15, 2026T1030.123z\",2410.00\n"
                            "M-100025,\"Mar 15, 2026T10300z\",2510.00\n"
                            "M-100026,\"Mar 15, 2026T103000GMT\",2610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 26)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 26)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 26})

    def test_read_claims_csv_normalizes_space_separated_colonless_month_name_datetimes_two_digit_year(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15 Mar 26 103000,120.50\n"
                            "M-100002,15 Mar 26 1030,200.00\n"
                            "M-100003,15 Mar 26 103000.123,310.00\n"
                            "M-100004,15-Mar-26 103000,410.00\n"
                            "M-100005,15-Mar-26 1030,510.00\n"
                            "M-100006,\"March 15 26 103000\",610.00\n"
                            "M-100007,\"March 15 26 1030\",710.00\n"
                            "M-100008,\"March 15 26 103000.123\",810.00\n"
                            "M-100009,Mar-15-26 103000,910.00\n"
                            "M-100010,Mar-15-26 1030,1010.00\n"
                            "M-100011,15 Mar 26 103000z,1110.00\n"
                            "M-100012,15 Mar 26 103000 AM,1210.00\n"
                            "M-100013,\"Sunday, 15 Mar 26 103000\",1310.00\n"
                            "M-100014,15 mar 26 103000,1410.00\n"
                            "M-100015,15th of March 26 103000,1510.00\n"
                            "M-100016,\"March 15 26 103000 GMT\",1610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 16)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 16)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_separated_colonless_month_name_datetimes_two_digit_year_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15 Mar 26 10300,120.50\n"
                            "M-100002,15 Mar 26 1030.123,200.00\n"
                            "M-100003,15 Mar 26 1030000,310.00\n"
                            "M-100004,15 Mar 26 103000.1234567,410.00\n"
                            "M-100005,15 Mar 26 256000,510.00\n"
                            "M-100006,15 Mar 26 10300z,610.00\n"
                            "M-100007,15 Mar 26 10300 AM,710.00\n"
                            "M-100008,\"Sunday, 15 Mar 26 10300\",810.00\n"
                            "M-100009,15-Mar-26 10300,910.00\n"
                            "M-100010,15-Mar-26 1030.123,1010.00\n"
                            "M-100011,\"March 15 26 10300\",1110.00\n"
                            "M-100012,\"March 15 26 1030.123\",1210.00\n"
                            "M-100013,\"March 15 26 1030000\",1310.00\n"
                            "M-100014,\"March 15 26 256000\",1410.00\n"
                            "M-100015,\"March 15 26 10300z\",1510.00\n"
                            "M-100016,Mar-15-26 10300,1610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 16)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 16)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 16})

    def test_read_claims_csv_normalizes_sept_month_name_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Sept 15, 2026\",120.50\n"
                            "M-100002,15 Sept 2026,200.00\n"
                            "M-100003,\"Sept. 15, 2026\",310.00\n"
                            "M-100004,15 Sept. 2026,410.00\n"
                            "M-100005,Sept-15-2026,510.00\n"
                            "M-100006,15-Sept-2026,610.00\n"
                            "M-100007,\"Sept 15, 26\",710.00\n"
                            "M-100008,15 Sept 26,810.00\n"
                            "M-100009,\"sept 15, 2026\",910.00\n"
                            "M-100010,\"SEPT 15, 2026\",1010.00\n"
                            "M-100011,\"Sept 15 2026 10:30:00\",1110.00\n"
                            "M-100012,\"Sept 15, 2026 10:30:00 AM\",1210.00\n"
                            "M-100013,\"Sept 15, 2026T103000z\",1310.00\n"
                            "M-100014,\"Sept 15, 2026 10:30:00 GMT\",1410.00\n"
                            "M-100015,\"Sunday, Sept 15, 2026\",1510.00\n"
                            "M-100016,15th of Sept 2026,1610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 16)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-09-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 16)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_sept_month_name_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Sept 31, 2026\",120.50\n"
                            "M-100002,\"Sept 15, 2026T10300z\",200.00\n"
                            "M-100003,\"Sept 15, 2026T1030.123z\",310.00\n"
                            "M-100004,\"Sept 15, 2026T1030000z\",410.00\n"
                            "M-100005,\"Sept 15, 2026T256000z\",510.00\n"
                            "M-100006,\"Sept 15, 2026 10:30:00 XYZ\",610.00\n"
                            "M-100007,\"Sept 15, 2026 10:30:00 XM\",710.00\n"
                            "M-100008,\"Funday, Sept 15, 2026\",810.00\n"
                            "M-100009,\"Sept 15, 2026 10:30:00 +99:99\",910.00\n"
                            "M-100010,\"Sept 32, 2026\",1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 10)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 10})

    def test_read_claims_csv_normalizes_period_month_name_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar. 15, 2026\",120.50\n"
                            "M-100002,15 Mar. 2026,200.00\n"
                            "M-100003,\"Mar. 15 2026\",310.00\n"
                            "M-100004,Mar.-15-2026,410.00\n"
                            "M-100005,15-Mar.-2026,510.00\n"
                            "M-100006,\"Mar. 15, 26\",610.00\n"
                            "M-100007,15 Mar. 26,710.00\n"
                            "M-100008,\"mar. 15, 2026\",810.00\n"
                            "M-100009,\"MAR. 15, 2026\",910.00\n"
                            "M-100010,\"Jan. 5, 2026\",1010.00\n"
                            "M-100011,\"Dec. 31, 2026\",1110.00\n"
                            "M-100012,\"Mar. 15, 2026 10:30:00\",1210.00\n"
                            "M-100013,\"Mar. 15, 2026 10:30:00 AM\",1310.00\n"
                            "M-100014,\"Mar. 15, 2026T103000z\",1410.00\n"
                            "M-100015,\"Sunday, Mar. 15, 2026\",1510.00\n"
                            "M-100016,15th of Mar. 2026,1610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 16)
            expected = ["2026-03-15"] * 9 + ["2026-01-05",
                                              "2026-12-31",
                                              "2026-03-15",
                                              "2026-03-15",
                                              "2026-03-15",
                                              "2026-03-15",
                                              "2026-03-15"]
            for row, want in zip(rows, expected):
                self.assertEqual(row["service_date"], want)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 16)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_period_month_name_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb. 30, 2026\",120.50\n"
                            "M-100002,\"Mar. 15, 2026T10300z\",200.00\n"
                            "M-100003,\"Mar. 15, 2026T1030.123z\",310.00\n"
                            "M-100004,\"Mar. 15, 2026 10:30:00 XYZ\",410.00\n"
                            "M-100005,\"Funday, Mar. 15, 2026\",510.00\n"
                            "M-100006,\"Mar. 32, 2026\",610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_full_period_month_name_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"March. 15, 2026\",120.50\n"
                            "M-100002,15 March. 2026,200.00\n"
                            "M-100003,\"March. 15 2026\",310.00\n"
                            "M-100004,March.-15-2026,410.00\n"
                            "M-100005,15-March.-2026,510.00\n"
                            "M-100006,\"March. 15, 26\",610.00\n"
                            "M-100007,15 March. 26,710.00\n"
                            "M-100008,\"march. 15, 2026\",810.00\n"
                            "M-100009,\"MARCH. 15, 2026\",910.00\n"
                            "M-100010,\"January. 5, 2026\",1010.00\n"
                            "M-100011,\"December. 31, 2026\",1110.00\n"
                            "M-100012,\"March. 15, 2026 10:30:00\",1210.00\n"
                            "M-100013,\"March. 15, 2026 10:30:00 AM\",1310.00\n"
                            "M-100014,\"March. 15, 2026T103000z\",1410.00\n"
                            "M-100015,\"Sunday, March. 15, 2026\",1510.00\n"
                            "M-100016,15th of March. 2026,1610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 16)
            expected = ["2026-03-15"] * 9 + ["2026-01-05",
                                              "2026-12-31",
                                              "2026-03-15",
                                              "2026-03-15",
                                              "2026-03-15",
                                              "2026-03-15",
                                              "2026-03-15"]
            for row, want in zip(rows, expected):
                self.assertEqual(row["service_date"], want)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 16)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_full_period_month_name_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"February. 30, 2026\",120.50\n"
                            "M-100002,\"March. 15, 2026T10300z\",200.00\n"
                            "M-100003,\"March. 15, 2026T1030.123z\",310.00\n"
                            "M-100004,\"March. 15, 2026 10:30:00 XYZ\",410.00\n"
                            "M-100005,\"Funday, March. 15, 2026\",510.00\n"
                            "M-100006,\"March. 32, 2026\",610.00\n"
                            "M-100007,\"March.. 15, 2026\",710.00\n"
                            "M-100008,\"March.ing 15, 2026\",810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_trailing_period_year_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"March 15, 2026.\",120.50\n"
                            "M-100002,15 March 2026.,200.00\n"
                            "M-100003,\"March 15 2026.\",310.00\n"
                            "M-100004,\"Mar 15, 2026.\",410.00\n"
                            "M-100005,\"March. 15, 2026.\",510.00\n"
                            "M-100006,\"March 15, 26.\",610.00\n"
                            "M-100007,\"March 15, 2026 10:30:00.\",710.00\n"
                            "M-100008,\"Sunday, March 15, 2026.\",810.00\n"
                            "M-100009,15th of March 2026.,910.00\n"
                            "M-100010,March-15-2026.,1010.00\n"
                            "M-100011,15-March-2026.,1110.00\n"
                            "M-100012,\"march 15, 2026.\",1210.00\n"
                            "M-100013,\"January 5, 2026.\",1310.00\n"
                            "M-100014,\"December 31, 2026.\",1410.00\n"
                            "M-100015,\"Sept 15, 2026.\",1510.00\n"
                            "M-100016,\"Mar. 15, 2026.\",1610.00\n"
                            "M-100017,\"March 15, 2026T103000.\",1710.00\n"
                            "M-100018,\"March 15, 2026 10:30:00.123.\",1810.00\n"
                            "M-100019,\"March 15, 26 10:30:00.\",1910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 19)
            expected = ["2026-03-15"] * 12 + ["2026-01-05",
                                               "2026-12-31",
                                               "2026-09-15",
                                               "2026-03-15",
                                               "2026-03-15",
                                               "2026-03-15",
                                               "2026-03-15"]
            for row, want in zip(rows, expected):
                self.assertEqual(row["service_date"], want)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 19)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_trailing_period_year_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"March 15, 2026..\",120.50\n"
                            "M-100002,\"February 30, 2026.\",200.00\n"
                            "M-100003,\"March 15, 2026.10:30:00\",310.00\n"
                            "M-100004,\"March 32, 2026.\",410.00\n"
                            "M-100005,\"Funday, March 15, 2026.\",510.00\n"
                            "M-100006,\"March 15, 2026. XYZ\",610.00\n"
                            "M-100007,\"March 15, 2026. 10300\",710.00\n"
                            "M-100008,\"March 15, 2026T10300.\",810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_missing_space_after_month_period_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"March.15, 2026\",120.50\n"
                            "M-100002,15 March.2026,200.00\n"
                            "M-100003,\"Mar.15, 2026\",310.00\n"
                            "M-100004,15 Mar.2026,410.00\n"
                            "M-100005,\"March.15 2026\",510.00\n"
                            "M-100006,\"March.15, 26\",610.00\n"
                            "M-100007,15 March.26,710.00\n"
                            "M-100008,\"Sunday, March.15, 2026\",810.00\n"
                            "M-100009,\"March.15, 2026 10:30:00\",910.00\n"
                            "M-100010,\"March.15, 2026T103000z\",1010.00\n"
                            "M-100011,\"March.15, 2026 10:30:00 AM\",1110.00\n"
                            "M-100012,\"March.15th, 2026\",1210.00\n"
                            "M-100013,15th March.2026,1310.00\n"
                            "M-100014,\"Sept.15, 2026\",1410.00\n"
                            "M-100015,\"Jan.5, 2026\",1510.00\n"
                            "M-100016,\"March.15, 2026.\",1610.00\n"
                            "M-100017,\"March.15, 2026 10:30:00 GMT\",1710.00\n"
                            "M-100018,\"march.15, 2026\",1810.00\n"
                            "M-100019,15th of March.2026,1910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 19)
            expected = ["2026-03-15"] * 13 + ["2026-09-15",
                                               "2026-01-05",
                                               "2026-03-15",
                                               "2026-03-15",
                                               "2026-03-15",
                                               "2026-03-15"]
            for row, want in zip(rows, expected):
                self.assertEqual(row["service_date"], want)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 19)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_missing_space_after_month_period_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb.30, 2026\",120.50\n"
                            "M-100002,\"March.32, 2026\",200.00\n"
                            "M-100003,\"March.15, 2026T10300z\",310.00\n"
                            "M-100004,\"Funday, March.15, 2026\",410.00\n"
                            "M-100005,\"March.ing 15, 2026\",510.00\n"
                            "M-100006,\"March..15, 2026\",610.00\n"
                            "M-100007,\"March.15, 2026 XYZ\",710.00\n"
                            "M-100008,\"March.15, 2026.10:30:00\",810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_period_before_year_hyphenated_month_name_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15-Mar.2026,120.50\n"
                            "M-100002,15-March.2026,200.00\n"
                            "M-100003,15-Sept.2026,310.00\n"
                            "M-100004,15-Mar.26,410.00\n"
                            "M-100005,15-Mar.2026 10:30:00,510.00\n"
                            "M-100006,15-Mar.2026T09:00:00,610.00\n"
                            "M-100007,15-Mar.2026 10:30:00 AM,710.00\n"
                            "M-100008,15-Mar.2026 10:30:00 PDT,810.00\n"
                            "M-100009,\"Sunday, 15-Mar.2026\",910.00\n"
                            "M-100010,15-mar.2026,1010.00\n"
                            "M-100011,15-MAR.2026,1110.00\n"
                            "M-100012,15-Mar.2026.,1210.00\n"
                            "M-100013,15-Jan.2026,1310.00\n"
                            "M-100014,15-Dec.2026,1410.00\n"
                            "M-100015,Mar-15.2026,1510.00\n"
                            "M-100016,Mar-15.2026 10:30:00,1610.00\n"
                            "M-100017,Mar-15.2026T09:00:00,1710.00\n"
                            "M-100018,Mar-15.26,1810.00\n"
                            "M-100019,15-Mar.2026T103000z,1910.00\n"
                            "M-100020,15-Mar.2026 103000,2010.00\n"
                            "M-100021,15-Mar.26 103000,2110.00\n"
                            "M-100022,15-Mar.2026 10:30:00.123456+05:30,2210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 22)
            expected = ["2026-03-15", "2026-03-15",
                        "2026-09-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-01-15", "2026-12-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15"]
            for row, want in zip(rows, expected):
                self.assertEqual(row["service_date"], want)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 22)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_period_before_year_hyphenated_month_name_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15-Mar..2026,120.50\n"
                            "M-100002,15-Mar.2026.10:30:00,200.00\n"
                            "M-100003,15-Mar.2026 XYZ,310.00\n"
                            "M-100004,30-Feb.2026,410.00\n"
                            "M-100005,\"Funday, 15-Mar.2026\",510.00\n"
                            "M-100006,15-Mar.2026T10300z,610.00\n"
                            "M-100007,15-Mar.2026 10300,710.00\n"
                            "M-100008,Mar-15..2026,810.00\n"
                            "M-100009,Mar-15.2026.10:30:00,910.00\n"
                            "M-100010,Mar-15.2026 XYZ,1010.00\n"
                            "M-100011,15-Mar.202610,1110.00\n"
                            "M-100012,15-Mar.2026. 10300,1210.00\n"
                            "M-100013,15-Mar.2026T1030000z,1310.00\n"
                            "M-100014,Mar-15.2026T10300z,1410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 14)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 14)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 14})

    def test_read_claims_csv_normalizes_period_after_month_hyphenated_month_first_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,Mar.15-2026,120.50\n"
                            "M-100002,Mar. 15-2026,200.00\n"
                            "M-100003,Mar.15.2026,310.00\n"
                            "M-100004,Mar. 15.2026,410.00\n"
                            "M-100005,March.15-2026,510.00\n"
                            "M-100006,March. 15-2026,610.00\n"
                            "M-100007,March.15.2026,710.00\n"
                            "M-100008,Sept.15-2026,810.00\n"
                            "M-100009,Mar.15-26,910.00\n"
                            "M-100010,Mar.15.26,1010.00\n"
                            "M-100011,Mar.15-2026 10:30:00,1110.00\n"
                            "M-100012,Mar.15-2026T09:00:00,1210.00\n"
                            "M-100013,Mar.15-2026 10:30:00.123,1310.00\n"
                            "M-100014,Mar.15-2026 10:30:00Z,1410.00\n"
                            "M-100015,Mar.15-2026 10:30:00+05:30,1510.00\n"
                            "M-100016,Mar.15-2026 10:30:00 AM,1610.00\n"
                            "M-100017,Mar.15-2026 10:30:00 PDT,1710.00\n"
                            "M-100018,\"Sunday, Mar.15-2026\",1810.00\n"
                            "M-100019,mar.15-2026,1910.00\n"
                            "M-100020,Mar.15-2026.,2010.00\n"
                            "M-100021,Mar.15-2026T103000z,2110.00\n"
                            "M-100022,Mar.15-2026 103000,2210.00\n"
                            "M-100023,Jan.15-2026,2310.00\n"
                            "M-100024,Dec.15-2026,2410.00\n"
                            "M-100025,Mar 15-2026,2510.00\n"
                            "M-100026,Mar 15.2026,2610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 26)
            expected = ["2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-09-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-03-15", "2026-03-15",
                        "2026-01-15", "2026-12-15",
                        "2026-03-15", "2026-03-15"]
            for row, want in zip(rows, expected):
                self.assertEqual(row["service_date"], want)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 26)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_period_after_month_hyphenated_month_first_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,Mar..15-2026,120.50\n"
                            "M-100002,Mar.15-2026.10:30:00,200.00\n"
                            "M-100003,Mar.15-2026 XYZ,310.00\n"
                            "M-100004,Feb.30-2026,410.00\n"
                            "M-100005,\"Funday, Mar.15-2026\",510.00\n"
                            "M-100006,Mar.15-2026T10300z,610.00\n"
                            "M-100007,Mar.15-2026 10300,710.00\n"
                            "M-100008,Mar.15-202610,810.00\n"
                            "M-100009,Mar.15-2026. 10300,910.00\n"
                            "M-100010,Mar.15-2026T1030000z,1010.00\n"
                            "M-100011,Mar.15-2026 10:30:00 XYZ,1110.00\n"
                            "M-100012,Mar.15-2026 10:30:00.1234567,1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 12)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 12})

    def test_read_claims_csv_normalizes_no_seconds_ampm_hyphenated_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,Mar-15-2026 10:30 AM,120.50\n"
                            "M-100002,15-Mar-2026 10:30 AM,200.00\n"
                            "M-100003,Mar-15-2026 10:30 PM,310.00\n"
                            "M-100004,15-Mar-2026 2:30 pm,410.00\n"
                            "M-100005,March-15-2026 10:30 AM,510.00\n"
                            "M-100006,15-March-2026 10:30 AM,610.00\n"
                            "M-100007,Mar-15-2026T10:30 AM,710.00\n"
                            "M-100008,15-Mar-2026T10:30 AM,810.00\n"
                            "M-100009,Mar-15-2026 10:30 AM Z,910.00\n"
                            "M-100010,15-Mar-2026 10:30 AM GMT,1010.00\n"
                            "M-100011,Mar-15-2026 10:30Z AM,1110.00\n"
                            "M-100012,Mar-15-2026 10:30 AM +05:30,1210.00\n"
                            "M-100013,Mar-15-26 10:30 AM,1310.00\n"
                            "M-100014,15-Mar-26 10:30 AM,1410.00\n"
                            "M-100015,Mar-15-26T10:30 AM,1510.00\n"
                            "M-100016,15-Mar-26T10:30 PM,1610.00\n"
                            "M-100017,\"Sunday, Mar-15-2026 10:30 AM\",1710.00\n"
                            "M-100018,\"Sunday, 15-Mar-2026 10:30 AM\",1810.00\n"
                            "M-100019,Mar-15-2026 10:30am,1910.00\n"
                            "M-100020,Mar.15-2026 10:30 AM,2010.00\n"
                            "M-100021,15-Mar.2026 10:30 AM,2110.00\n"
                            "M-100022,Sept-15-2026 10:30 AM,2210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 22)
            expected = ["2026-03-15"] * 21 + ["2026-09-15"]
            for row, want in zip(rows, expected):
                self.assertEqual(row["service_date"], want)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 22)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_no_seconds_ampm_hyphenated_month_name_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,Feb-30-2026 10:30 AM,120.50\n"
                            "M-100002,Mar-15-2026 10:30 XM,200.00\n"
                            "M-100003,Mar-15-2026 25:30 AM,310.00\n"
                            "M-100004,Mar-15-2026 10:60 AM,410.00\n"
                            "M-100005,Mar-15-2026 10:30 AM XYZ,510.00\n"
                            "M-100006,Mar-15-2026 10:30 AM +99:99,610.00\n"
                            "M-100007,\"Funday, Mar-15-2026 10:30 AM\",710.00\n"
                            "M-100008,Mar-15-2026 10:30.123 AM,810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_t_separated_no_seconds_ampm_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar 15, 2026T10:30 AM\",120.50\n"
                            "M-100002,15 Mar 2026T10:30 AM,200.00\n"
                            "M-100003,\"Mar 15, 2026T10:30 PM\",310.00\n"
                            "M-100004,15 Mar 2026T2:30 pm,410.00\n"
                            "M-100005,\"March 15, 2026T10:30 AM\",510.00\n"
                            "M-100006,15 March 2026T10:30 AM,610.00\n"
                            "M-100007,Mar 15 2026T10:30 AM,710.00\n"
                            "M-100008,15 Mar 2026T10:30 AM,810.00\n"
                            "M-100009,\"Mar 15, 26T10:30 AM\",910.00\n"
                            "M-100010,15 Mar 26T10:30 AM,1010.00\n"
                            "M-100011,\"March 15, 26T10:30 PM\",1110.00\n"
                            "M-100012,15 March 26T10:30 AM,1210.00\n"
                            "M-100013,Mar 15 26T10:30 AM,1310.00\n"
                            "M-100014,15 Mar 26T10:30 AM,1410.00\n"
                            "M-100015,\"Sunday, Mar 15, 2026T10:30 AM\",1510.00\n"
                            "M-100016,\"Sunday, 15 Mar 2026T10:30 AM\",1610.00\n"
                            "M-100017,\"Mar 15, 2026T10:30am\",1710.00\n"
                            "M-100018,\"Mar. 15, 2026T10:30 AM\",1810.00\n"
                            "M-100019,15 Mar. 2026T10:30 AM,1910.00\n"
                            "M-100020,\"Sept 15, 2026T10:30 AM\",2010.00\n"
                            "M-100021,\"Mar 15, 2026T10:30 AM Z\",2110.00\n"
                            "M-100022,\"Mar 15, 2026T10:30 AM GMT\",2210.00\n"
                            "M-100023,\"Mar 15, 2026T10:30Z AM\",2310.00\n"
                            "M-100024,\"Mar 15, 2026T10:30 AM +05:30\",2410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 24)
            expected = (["2026-03-15"] * 19 + ["2026-09-15"]
                        + ["2026-03-15"] * 4)
            for row, want in zip(rows, expected):
                self.assertEqual(row["service_date"], want)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 24)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_t_separated_no_seconds_ampm_month_name_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 2026T10:30 AM\",120.50\n"
                            "M-100002,\"Mar 15, 2026T10:30 XM\",200.00\n"
                            "M-100003,\"Mar 15, 2026T25:30 AM\",310.00\n"
                            "M-100004,\"Mar 15, 2026T10:60 AM\",410.00\n"
                            "M-100005,\"Mar 15, 2026T10:30 AM XYZ\",510.00\n"
                            "M-100006,\"Mar 15, 2026T10:30 AM +99:99\",610.00\n"
                            "M-100007,\"Funday, Mar 15, 2026T10:30 AM\",710.00\n"
                            "M-100008,\"Mar 15, 2026T10:30.123 AM\",810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_space_t_no_seconds_ampm_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar 15, 2026 T10:30 AM\",120.50\n"
                            "M-100002,15 Mar 2026 T10:30 AM,200.00\n"
                            "M-100003,\"Mar 15, 2026 T10:30 PM\",310.00\n"
                            "M-100004,15 Mar 2026 T2:30 pm,410.00\n"
                            "M-100005,\"March 15, 2026 T10:30 AM\",510.00\n"
                            "M-100006,15 March 2026 T10:30 AM,610.00\n"
                            "M-100007,Mar 15 2026 T10:30 AM,710.00\n"
                            "M-100008,15 Mar 2026 T10:30 AM,810.00\n"
                            "M-100009,\"Mar 15, 26 T10:30 AM\",910.00\n"
                            "M-100010,15 Mar 26 T10:30 AM,1010.00\n"
                            "M-100011,\"March 15, 26 T10:30 PM\",1110.00\n"
                            "M-100012,15 March 26 T10:30 AM,1210.00\n"
                            "M-100013,Mar 15 26 T10:30 AM,1310.00\n"
                            "M-100014,15 Mar 26 T10:30 AM,1410.00\n"
                            "M-100015,\"Sunday, Mar 15, 2026 T10:30 AM\",1510.00\n"
                            "M-100016,\"Sunday, 15 Mar 2026 T10:30 AM\",1610.00\n"
                            "M-100017,\"Mar 15, 2026 T10:30am\",1710.00\n"
                            "M-100018,\"Mar. 15, 2026 T10:30 AM\",1810.00\n"
                            "M-100019,15 Mar. 2026 T10:30 AM,1910.00\n"
                            "M-100020,\"Sept 15, 2026 T10:30 AM\",2010.00\n"
                            "M-100021,\"Mar 15, 2026 T10:30 AM Z\",2110.00\n"
                            "M-100022,\"Mar 15, 2026 T10:30 AM GMT\",2210.00\n"
                            "M-100023,\"Mar 15, 2026 T10:30Z AM\",2310.00\n"
                            "M-100024,\"Mar 15, 2026 T10:30 AM +05:30\",2410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 24)
            expected = (["2026-03-15"] * 19 + ["2026-09-15"]
                        + ["2026-03-15"] * 4)
            for row, want in zip(rows, expected):
                self.assertEqual(row["service_date"], want)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 24)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_t_no_seconds_ampm_month_name_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 2026 T10:30 AM\",120.50\n"
                            "M-100002,\"Mar 15, 2026 T10:30 XM\",200.00\n"
                            "M-100003,\"Mar 15, 2026 T25:30 AM\",310.00\n"
                            "M-100004,\"Mar 15, 2026 T10:60 AM\",410.00\n"
                            "M-100005,\"Mar 15, 2026 T10:30 AM XYZ\",510.00\n"
                            "M-100006,\"Mar 15, 2026 T10:30 AM +99:99\",610.00\n"
                            "M-100007,\"Funday, Mar 15, 2026 T10:30 AM\",710.00\n"
                            "M-100008,\"Mar 15, 2026 T10:30.123 AM\",810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_trailing_period_iso_slash_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-03-15.,120.50\n"
                            "M-100002,2026-3-5.,200.00\n"
                            "M-100003,2026-12-31.,310.00\n"
                            "M-100004,2026-01-05.,410.00\n"
                            "M-100005,\"2026-03-15 10:30:00.\",510.00\n"
                            "M-100006,2026-03-15T09:00:00.,610.00\n"
                            "M-100007,\"2026-03-15 10:30:00.123.\",710.00\n"
                            "M-100008,\"2026-03-15 10:30:00Z.\",810.00\n"
                            "M-100009,\"2026-03-15 10:30:00 AM.\",910.00\n"
                            "M-100010,\"2026-03-15 10:30:00 AM Z.\",1010.00\n"
                            "M-100011,\"Sunday, 2026-03-15.\",1110.00\n"
                            "M-100012,2026 03 15.,1210.00\n"
                            "M-100013,\"2026-03-15 10:30:00 GMT.\",1310.00\n"
                            "M-100014,2026-03-15t10:30:00z.,1410.00\n"
                            "M-100015,03/15/2026.,1510.00\n"
                            "M-100016,15/03/2026.,1610.00\n"
                            "M-100017,2026/03/15.,1710.00\n"
                            "M-100018,03/15/26.,1810.00\n"
                            "M-100019,\"03/15/2026 10:30:00.\",1910.00\n"
                            "M-100020,03/15/2026T09:00:00Z.,2010.00\n"
                            "M-100021,\"03/15/2026 10:30:00 AM.\",2110.00\n"
                            "M-100022,\"Sunday, 03/15/2026.\",2210.00\n"
                            "M-100023,\"03/15/2026 10:30:00.123.\",2310.00\n"
                            "M-100024,03/15/2026T103000z.,2410.00\n"
                            "M-100025,\"03/15/2026 10:30:00 GMT.\",2510.00\n"
                            "M-100026,03/15/2026T10300z.,2610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 26)
            expected = ["2026-03-15", "2026-03-05",
                        "2026-12-31", "2026-01-05"] + ["2026-03-15"] * 22
            for row, want in zip(rows, expected):
                self.assertEqual(row["service_date"], want)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 26)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_trailing_period_iso_slash_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-03-15..,120.50\n"
                            "M-100002,2026-02-30.,200.00\n"
                            "M-100003,2026-03-15.10:30:00,310.00\n"
                            "M-100004,\"2026-03-15. XYZ\",410.00\n"
                            "M-100005,\"Funday, 2026-03-15.\",510.00\n"
                            "M-100006,\"2026-03-15 10:30:00.1234567.\",610.00\n"
                            "M-100007,2026-03-15T103000.,710.00\n"
                            "M-100008,03/15/2026..,810.00\n"
                            "M-100009,02/30/2026.,910.00\n"
                            "M-100010,03/15/2026.10:30:00,1010.00\n"
                            "M-100011,\"03/15/2026. XYZ\",1110.00\n"
                            "M-100012,\"Funday, 03/15/2026.\",1210.00\n"
                            "M-100013,\"03/15/2026 10:30:00.1234567.\",1310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 13)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 13)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 13})

    def test_read_claims_csv_normalizes_trailing_period_dot_underscore_hyphen_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15.,120.50\n"
                            "M-100002,03.15.2026.,200.00\n"
                            "M-100003,03.15.26.,310.00\n"
                            "M-100004,15.03.2026.,410.00\n"
                            "M-100005,\"2026.03.15 10:30:00.\",510.00\n"
                            "M-100006,\"2026.03.15 10:30:00 AM.\",610.00\n"
                            "M-100007,\"Sunday, 2026.03.15.\",710.00\n"
                            "M-100008,\"2026.03.15 10:30:00.123Z.\",810.00\n"
                            "M-100009,2026_03_15.,910.00\n"
                            "M-100010,03_15_2026.,1010.00\n"
                            "M-100011,03_15_26.,1110.00\n"
                            "M-100012,15_03_2026.,1210.00\n"
                            "M-100013,\"2026_03_15 10:30:00.\",1310.00\n"
                            "M-100014,\"2026_03_15 10:30:00 AM.\",1410.00\n"
                            "M-100015,\"2026_03_15 10:30:00 GMT.\",1510.00\n"
                            "M-100016,\"Sunday, 2026_03_15.\",1610.00\n"
                            "M-100017,2026_03_15T103000z.,1710.00\n"
                            "M-100018,03-15-2026.,1810.00\n"
                            "M-100019,15-03-2026.,1910.00\n"
                            "M-100020,03-15-26.,2010.00\n"
                            "M-100021,\"03-15-2026 10:30:00.\",2110.00\n"
                            "M-100022,\"03-15-2026 10:30:00 AM.\",2210.00\n"
                            "M-100023,\"03-15-2026 10:30:00 GMT.\",2310.00\n"
                            "M-100024,\"Sunday, 03-15-2026.\",2410.00\n"
                            "M-100025,03-15-2026T103000.,2510.00\n"
                            "M-100026,\"2026.03.15 10:30:00 GMT.\",2610.00\n"
                            "M-100027,\"2026_03_15 10:30:00.123Z.\",2710.00\n"
                            "M-100028,\"03-15-2026 10:30:00.123Z.\",2810.00\n"
                            "M-100029,\"03-15-2026 10:30:00 AM Z.\",2910.00\n"
                            "M-100030,03-15-2026T103000z.,3010.00\n"
                            "M-100031,2026.03.15T103000.,3110.00\n"
                            "M-100032,2026.03.15T103000z.,3210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 32)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 32)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_trailing_period_dot_underscore_hyphen_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026.03.15..,120.50\n"
                            "M-100002,2026_03_15..,200.00\n"
                            "M-100003,03-15-2026..,310.00\n"
                            "M-100004,2026.02.30.,410.00\n"
                            "M-100005,2026_02_30.,510.00\n"
                            "M-100006,02-30-2026.,610.00\n"
                            "M-100007,03-15-2026.10:30:00,710.00\n"
                            "M-100008,\"2026.03.15. XYZ\",810.00\n"
                            "M-100009,\"2026_03_15. XYZ\",910.00\n"
                            "M-100010,\"03-15-2026. XYZ\",1010.00\n"
                            "M-100011,\"Funday, 2026.03.15.\",1110.00\n"
                            "M-100012,\"Funday, 2026_03_15.\",1210.00\n"
                            "M-100013,\"2026.03.15 10:30:00 AM XYZ.\",1310.00\n"
                            "M-100014,2026.13.15.,1410.00\n"
                            "M-100015,2026_13_15.,1510.00\n"
                            "M-100016,13-15-2026.,1610.00\n"
                            "M-100017,\"2026.03.15 10:30:00.1234567.\",1710.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 17)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 17)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 17})

    def test_read_claims_csv_normalizes_datetime_stamped_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-03-15 10:30:00,120.50\n"
                            "M-100002,2026-03-16T09:00:00,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 2)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_datetime_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-02-30 10:00:00,120.50\n"
                            "M-100002,2026-03-15 not-a-time,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_normalizes_timezone_suffixed_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-03-15T09:00:00Z,120.50\n"
                            "M-100002,2026-03-16 10:30:00+05:30,200.00\n"
                            "M-100003,2026-03-17T08:00:00-0500,310.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]["service_date"], "2026-03-15")
            self.assertEqual(rows[1]["service_date"], "2026-03-16")
            self.assertEqual(rows[2]["service_date"], "2026-03-17")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 3)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_timezone_suffix_still_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-02-30T09:00:00Z,120.50\n"
                            "M-100002,2026-03-15 10:30:00+99:99,200.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 2)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 2)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 2})

    def test_read_claims_csv_padded_header_still_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text(" member_id , service_date \n"
                            " M-100001 , 2026-03-15 \n")
            with self.assertRaises(ValueError) as ctx:
                read_claims_csv(path)
            self.assertIn("claim_amount", str(ctx.exception))

    def test_read_claims_csv_matches_headers_case_insensitively(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("Member_ID,SERVICE_DATE,Claim_Amount\n"
                            "M-100001,2026-03-15,120.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["member_id"], "M-100001")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 1)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_mixed_case_header_still_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("Member_ID,Service_Date\n"
                            "M-100001,2026-03-15\n")
            with self.assertRaises(ValueError) as ctx:
                read_claims_csv(path)
            self.assertIn("claim_amount", str(ctx.exception))

    def test_write_governed_csv_drops_identifiers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "governed.csv"
            result = run_pipeline([good_record(),
                                   good_record(member_id="M-100002")])
            # Slip a raw identifier into a governed record dict:
            result["governed"][0]["member_id"] = "M-100001"
            write_governed_csv(path, result["governed"])
            with open(path) as f:
                header = f.readline().strip().split(",")
            self.assertEqual(header, list(GOVERNED_COLUMNS))
            body = path.read_text()
            self.assertNotIn("member_id", body)
            self.assertNotIn("M-100001", body)
            self.assertNotIn("Patient", body)
            self.assertIn(hash_member_id("M-100001"), body)

    def test_write_governed_csv_empty_still_writes_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty.csv"
            write_governed_csv(path, [])
            self.assertEqual(path.read_text().strip(),
                             ",".join(GOVERNED_COLUMNS))

    def test_write_quarantine_csv_hashes_not_raw_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "quarantine.csv"
            result = run_pipeline([good_record(),
                                   good_record(service_date="2026-02-30"),
                                   good_record(member_id="")])
            write_quarantine_csv(path, result["quarantined"])
            with open(path) as f:
                header = f.readline().strip().split(",")
            self.assertEqual(header, list(QUARANTINE_COLUMNS))
            body = path.read_text()
            self.assertNotIn("M-100001", body)
            self.assertNotIn("Patient", body)
            self.assertNotIn("member_id", body)
            self.assertIn(hash_member_id("M-100001"), body)
            self.assertIn(QuarantineReason.BAD_DATE, body)
            self.assertIn(QuarantineReason.MISSING_FIELD, body)

    def test_write_quarantine_csv_empty_still_writes_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty.csv"
            write_quarantine_csv(path, [])
            self.assertEqual(path.read_text().strip(),
                             ",".join(QUARANTINE_COLUMNS))

    def test_write_audit_csv_exports_trail_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = AuditLog(Path(tmp) / "audit.jsonl")
            log.write("governed", hash_member_id("M-100001"))
            log.write("quarantined", "redacted",
                      QuarantineReason.BAD_DATE)
            path = Path(tmp) / "audit.csv"
            write_audit_csv(path, log)
            with open(path) as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows[0], list(AUDIT_COLUMNS))
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[1][1], "governed")
            self.assertEqual(rows[1][2], hash_member_id("M-100001"))
            self.assertEqual(rows[2][1], "quarantined")
            self.assertEqual(rows[2][2], "redacted")
            self.assertEqual(rows[2][3], QuarantineReason.BAD_DATE)
            self.assertNotIn("M-100001", path.read_text())

    def test_write_audit_csv_empty_trail_still_writes_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = AuditLog(Path(tmp) / "audit.jsonl")  # no trail yet
            path = Path(tmp) / "audit.csv"
            write_audit_csv(path, log)
            self.assertEqual(path.read_text().strip(),
                             ",".join(AUDIT_COLUMNS))

    def test_write_summary_json_round_trips_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_pipeline([good_record(),
                                   good_record(service_date="2026-02-30")])
            summary = summarize_run(result)
            path = Path(tmp) / "summary.json"
            write_summary_json(path, summary)
            loaded = json.loads(path.read_text())
            self.assertEqual(loaded, summary)
            self.assertEqual(loaded["records_in"], 2)
            self.assertEqual(loaded["governed_count"], 1)
            self.assertEqual(loaded["quarantined_count"], 1)
            self.assertNotIn("M-100001", path.read_text())
            self.assertNotIn("Patient 1", path.read_text())

    def test_write_summary_json_empty_run_round_trips(self):
        with tempfile.TemporaryDirectory() as tmp:
            summary = summarize_run(run_pipeline([]))
            path = Path(tmp) / "summary.json"
            write_summary_json(path, summary)
            loaded = json.loads(path.read_text())
            self.assertEqual(loaded["records_in"], 0)
            self.assertEqual(loaded["quarantine_rate"], 0.0)
            self.assertEqual(loaded["reasons"], {})


class TestCli(unittest.TestCase):
    def _write_input(self, tmp):
        path = Path(tmp) / "input.csv"
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=[
                "member_id", "patient_name", "service_date",
                "claim_amount", "diagnosis_code"])
            writer.writeheader()
            writer.writerow(good_record())
            writer.writerow(good_record(service_date="2026-02-30"))
        return path

    def test_cli_writes_deidentified_outputs_and_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = self._write_input(tmp)
            gov, quar = Path(tmp) / "g.csv", Path(tmp) / "q.csv"
            aud, aud_csv = Path(tmp) / "a.jsonl", Path(tmp) / "a.csv"
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli_main([str(inp), "--governed", str(gov),
                                 "--quarantine", str(quar),
                                 "--audit", str(aud),
                                 "--audit-csv", str(aud_csv)])
            self.assertEqual(code, 0)
            self.assertIn("records_in=2 governed=1 quarantined=1",
                          out.getvalue())
            self.assertIn(QuarantineReason.BAD_DATE, out.getvalue())
            for path in (gov, quar, aud, aud_csv):
                self.assertTrue(path.exists())
                self.assertNotIn("M-100001", path.read_text())
                self.assertNotIn("Patient 1", path.read_text())
            self.assertIn(hash_member_id("M-100001"), gov.read_text())

    def test_cli_missing_input_returns_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = cli_main([str(Path(tmp) / "nope.csv"),
                             "--governed", str(Path(tmp) / "g.csv"),
                             "--quarantine", str(Path(tmp) / "q.csv"),
                             "--audit", str(Path(tmp) / "a.jsonl")])
            self.assertEqual(code, 2)

    def test_cli_bad_header_returns_2_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "bad.csv"
            inp.write_text("member_id,service_date\n"
                           "M-100001,2026-03-15\n")
            gov, quar = Path(tmp) / "g.csv", Path(tmp) / "q.csv"
            aud = Path(tmp) / "a.jsonl"
            code = cli_main([str(inp), "--governed", str(gov),
                             "--quarantine", str(quar),
                             "--audit", str(aud)])
            self.assertEqual(code, 2)
            for path in (gov, quar, aud):
                self.assertFalse(path.exists())

    def test_cli_summary_json_flag_writes_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = self._write_input(tmp)
            gov, quar = Path(tmp) / "g.csv", Path(tmp) / "q.csv"
            aud = Path(tmp) / "a.jsonl"
            summ = Path(tmp) / "summary.json"
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli_main([str(inp), "--governed", str(gov),
                                 "--quarantine", str(quar),
                                 "--audit", str(aud),
                                 "--summary-json", str(summ)])
            self.assertEqual(code, 0)
            loaded = json.loads(summ.read_text())
            self.assertEqual(loaded["records_in"], 2)
            self.assertEqual(loaded["governed_count"], 1)
            self.assertEqual(loaded["quarantined_count"], 1)
            self.assertEqual(loaded["quarantine_rate"], 0.5)
            self.assertEqual(loaded["reasons"],
                             {QuarantineReason.BAD_DATE: 1})
            self.assertNotIn("M-100001", summ.read_text())
            self.assertNotIn("Patient 1", summ.read_text())

    def test_cli_creates_missing_output_parent_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = self._write_input(tmp)
            base = Path(tmp) / "out" / "nested"
            gov = base / "g.csv"
            quar = base / "q.csv"
            aud = base / "a.jsonl"
            aud_csv = base / "a.csv"
            summ = base / "summary.json"
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli_main([str(inp), "--governed", str(gov),
                                 "--quarantine", str(quar),
                                 "--audit", str(aud),
                                 "--audit-csv", str(aud_csv),
                                 "--summary-json", str(summ)])
            self.assertEqual(code, 0)
            for path in (gov, quar, aud, aud_csv, summ):
                self.assertTrue(path.exists())
                self.assertNotIn("M-100001", path.read_text())
                self.assertNotIn("Patient 1", path.read_text())

    def test_cli_unwritable_output_parent_returns_2_no_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = self._write_input(tmp)
            blocker = Path(tmp) / "blocker"
            blocker.write_text("not a directory")
            gov = blocker / "g.csv"
            err = io.StringIO()
            with redirect_stderr(err):
                code = cli_main([str(inp), "--governed", str(gov),
                                 "--quarantine", str(Path(tmp) / "q.csv"),
                                 "--audit", str(Path(tmp) / "a.jsonl")])
            self.assertEqual(code, 2)
            self.assertNotIn("Traceback", err.getvalue())
            self.assertIn("cannot write output", err.getvalue())

    def test_cli_verify_audit_valid_and_tampered(self):
        with tempfile.TemporaryDirectory() as tmp:
            aud = Path(tmp) / "a.jsonl"
            log = AuditLog(aud)
            log.write("governed", "abc123")
            log.write("quarantined", "redacted",
                      QuarantineReason.BAD_DATE)
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli_main(["--verify-audit", str(aud)])
            self.assertEqual(code, 0)
            self.assertIn("audit_valid=True entries=2 "
                          "broken_at=None", out.getvalue())
            self.assertNotIn("abc123", out.getvalue())
            # Editing an earlier entry: exit 1, broken index
            # named, contents still never printed.
            lines = aud.read_text().splitlines()
            edited = json.loads(lines[0])
            edited["action"] = "quarantined"
            lines[0] = json.dumps(edited)
            aud.write_text("\n".join(lines) + "\n")
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli_main(["--verify-audit", str(aud)])
            self.assertEqual(code, 1)
            self.assertIn("audit_valid=False entries=2 "
                          "broken_at=0", out.getvalue())
            self.assertNotIn("abc123", out.getvalue())

    def test_cli_verify_audit_missing_and_combined_use(self):
        with tempfile.TemporaryDirectory() as tmp:
            # A missing trail is an error (2), never a valid
            # empty verdict.
            err = io.StringIO()
            with redirect_stderr(err):
                code = cli_main(
                    ["--verify-audit", str(Path(tmp) / "nope.jsonl")])
            self.assertEqual(code, 2)
            self.assertIn("does not exist", err.getvalue())
            # Combining verify with a pipeline run is a usage
            # error, as is a pipeline run missing its outputs.
            aud = Path(tmp) / "a.jsonl"
            AuditLog(aud).write("governed", "abc123")
            with redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    cli_main(["--verify-audit", str(aud),
                              "--governed", str(Path(tmp) / "g.csv")])
            self.assertEqual(ctx.exception.code, 2)
            with redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    cli_main([str(Path(tmp) / "input.csv")])
            self.assertEqual(ctx.exception.code, 2)

    def test_cli_audit_summary_tallies_without_contents(self):
        with tempfile.TemporaryDirectory() as tmp:
            aud = Path(tmp) / "a.jsonl"
            log = AuditLog(aud)
            log.write("governed", "abc123")
            log.write("governed", "def456")
            log.write("quarantined", "redacted",
                      QuarantineReason.BAD_DATE)
            log.write("quarantined", "redacted",
                      QuarantineReason.BAD_DATE)
            log.write("quarantined", "redacted",
                      QuarantineReason.DUPLICATE)
            # A tampered entry's arbitrary action/reason folds
            # into "other"; its strings never reach the output.
            with open(aud, "a") as f:
                f.write(json.dumps({
                    "action": "leak-me@example.com",
                    "member_hash": "abc123",
                    "reason": "call 212-555-0142"}) + "\n")
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli_main(["--audit-summary", str(aud)])
            self.assertEqual(code, 0)
            self.assertIn(
                "audit_total=6 by_action={'governed': 2, "
                "'other': 1, 'quarantined': 3} "
                "by_reason={'duplicate': 1, 'other': 1, "
                "'unparseable_date': 2}", out.getvalue())
            for leaked in ("abc123", "def456",
                           "leak-me@example.com", "212-555-0142"):
                self.assertNotIn(leaked, out.getvalue())

    def test_cli_audit_summary_missing_malformed_and_combined(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Missing is an error (2), never an all-zero tally.
            err = io.StringIO()
            with redirect_stderr(err):
                code = cli_main(
                    ["--audit-summary",
                     str(Path(tmp) / "nope.jsonl")])
            self.assertEqual(code, 2)
            self.assertIn("does not exist", err.getvalue())
            # Malformed and non-object lines are errors, not
            # tracebacks.
            for content in ("not json\n", "[1, 2]\n"):
                aud = Path(tmp) / "a.jsonl"
                aud.write_text(content)
                err = io.StringIO()
                with redirect_stderr(err):
                    code = cli_main(["--audit-summary", str(aud)])
                self.assertEqual(code, 2)
                self.assertIn("cannot read audit trail",
                              err.getvalue())
                self.assertNotIn("Traceback", err.getvalue())
            # Combining with a pipeline run, or with
            # --verify-audit, is a usage error.
            aud = Path(tmp) / "a.jsonl"
            aud.write_text("")
            AuditLog(aud).write("governed", "abc123")
            for argv in (
                    ["--audit-summary", str(aud),
                     "--governed", str(Path(tmp) / "g.csv")],
                    ["--audit-summary", str(aud),
                     "--verify-audit", str(aud)]):
                with redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as ctx:
                        cli_main(argv)
                self.assertEqual(ctx.exception.code, 2)

    def test_cli_show_config_defaults_and_mode_flags(self):
        # Defaults preview: secure defaults, valid, exit 0.
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli_main(["--show-config"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        for line in ("encryption_at_rest=True",
                     "audit_enabled=True",
                     "quarantine_on_failure=True",
                     "log_phi=False",
                     "governed_export_mode=standard",
                     "safe_harbor_value_scan=False",
                     "config_valid=True"):
            self.assertIn(line, text)
        # Mode flags flow into the preview, as they would a run.
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli_main(
                ["--show-config",
                 "--governed-export-mode", "safe_harbor",
                 "--safe-harbor-value-scan",
                 "--governed-date-mode", "year_only",
                 "--quarantine-export-mode", "safe_harbor",
                 "--quarantine-date-mode", "year_only"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        for line in ("governed_export_mode=safe_harbor",
                     "safe_harbor_value_scan=True",
                     "governed_date_mode=year_only",
                     "quarantine_export_mode=safe_harbor",
                     "quarantine_date_mode=year_only",
                     "config_valid=True"):
            self.assertIn(line, text)

    def test_cli_show_config_combined_use_is_usage_error(self):
        # Combining with a pipeline run or another standalone
        # mode is a usage error, never a silent preview.
        for argv in (["--show-config", "input.csv"],
                     ["--show-config", "--governed", "g.csv"],
                     ["--show-config", "--verify-audit", "a.jsonl"],
                     ["--show-config", "--audit-summary",
                      "a.jsonl"]):
            with redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    cli_main(argv)
            self.assertEqual(ctx.exception.code, 2)

    def test_cli_version_matches_package_and_pyproject(self):
        # --version prints the package version, exit 0, and the
        # package version cannot drift from pyproject's.
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli_main(["--version"])
        self.assertEqual(code, 0)
        self.assertEqual(
            out.getvalue(),
            f"hipaa-pipeline-framework {__version__}\n")
        pyproject = (Path(__file__).resolve().parent.parent
                     / "pyproject.toml").read_text()
        match = re.search(r'^version = "([^"]+)"', pyproject,
                          re.MULTILINE)
        self.assertIsNotNone(match)
        self.assertEqual(__version__, match.group(1))

    def test_cli_version_combined_use_is_usage_error(self):
        # Combining with a pipeline run or another standalone
        # mode is a usage error, never a silent version print.
        for argv in (["--version", "input.csv"],
                     ["--version", "--governed", "g.csv"],
                     ["--version", "--verify-audit", "a.jsonl"],
                     ["--version", "--audit-summary", "a.jsonl"],
                     ["--version", "--show-config"]):
            with redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    cli_main(argv)
            self.assertEqual(ctx.exception.code, 2)

    def test_cli_check_input_counts_without_values(self):
        # --check-input preflights a CSV: counts only, no record
        # value (member ID, name) ever reaches stdout.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text(
                "member_id,service_date,claim_amount,patient_name\n"
                "M-SECRET-1,2026-03-15,120.50,Secret Name\n"
                "M-SECRET-2,,200.00,Other Name\n"
                ",2026-03-16,310.00,Third Name\n")
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli_main(["--check-input", str(path)])
        self.assertEqual(code, 0)
        self.assertEqual(
            out.getvalue(),
            "input_rows=3 extra_columns=1 "
            "rows_missing_required=2\n")
        self.assertNotIn("SECRET", out.getvalue())
        self.assertNotIn("Name", out.getvalue())
        # A header-only file still reports its extra columns.
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp) / "empty.csv"
            empty.write_text(
                "member_id,service_date,claim_amount,notes\n")
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(
                    cli_main(["--check-input", str(empty)]), 0)
            self.assertEqual(
                out.getvalue(),
                "input_rows=0 extra_columns=1 "
                "rows_missing_required=0\n")
        self.assertNotIn("notes", out.getvalue())

    def test_cli_check_input_errors_and_combined_use(self):
        # Missing file / header lacking a required column exit 2;
        # combining with a run or another standalone mode is a
        # usage error, never a silent preflight.
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.csv"
            bad.write_text("member_id,service_date\nM-1,2026-03-15\n")
            for target in (str(Path(tmp) / "nope.csv"), str(bad)):
                with redirect_stderr(io.StringIO()):
                    self.assertEqual(
                        cli_main(["--check-input", target]), 2)
        for argv in (["--check-input", "in.csv", "other.csv"],
                     ["--check-input", "in.csv",
                      "--governed", "g.csv"],
                     ["--check-input", "in.csv", "--version"],
                     ["--check-input", "in.csv", "--show-config"]):
            with redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    cli_main(argv)
            self.assertEqual(ctx.exception.code, 2)

    def test_read_claims_csv_normalizes_space_t_seconds_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar 15, 2026 T10:30:00\",120.50\n"
                            "M-100002,15 Mar 2026 T10:30:00,200.00\n"
                            "M-100003,\"Mar 15, 2026 T10:30:00 PM\",310.00\n"
                            "M-100004,15 Mar 2026 T2:30:00 pm,410.00\n"
                            "M-100005,\"March 15, 2026 T10:30:00\",510.00\n"
                            "M-100006,15 March 2026 T10:30:00,610.00\n"
                            "M-100007,Mar 15 2026 T10:30:00,710.00\n"
                            "M-100008,15 Mar 2026 T10:30:00 AM,810.00\n"
                            "M-100009,\"Mar 15, 26 T10:30:00\",910.00\n"
                            "M-100010,15 Mar 26 T10:30:00,1010.00\n"
                            "M-100011,\"March 15, 26 T10:30:00 PM\",1110.00\n"
                            "M-100012,15 March 26 T10:30:00,1210.00\n"
                            "M-100013,Mar 15 26 T10:30:00,1310.00\n"
                            "M-100014,15 Mar 26 T10:30:00 PM,1410.00\n"
                            "M-100015,\"Sunday, Mar 15, 2026 T10:30:00\",1510.00\n"
                            "M-100016,\"Sunday, 15 Mar 2026 T10:30:00\",1610.00\n"
                            "M-100017,\"Mar 15, 2026 T10:30:00am\",1710.00\n"
                            "M-100018,\"Mar. 15, 2026 T10:30:00\",1810.00\n"
                            "M-100019,15 Mar. 2026 T10:30:00,1910.00\n"
                            "M-100020,\"Sept 15, 2026 T10:30:00\",2010.00\n"
                            "M-100021,\"Mar 15, 2026 T10:30:00 Z\",2110.00\n"
                            "M-100022,\"Mar 15, 2026 T10:30:00 GMT\",2210.00\n"
                            "M-100023,\"Mar 15, 2026 T10:30:00Z\",2310.00\n"
                            "M-100024,\"Mar 15, 2026 T10:30:00 AM +05:30\",2410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 24)
            expected = (["2026-03-15"] * 19 + ["2026-09-15"]
                        + ["2026-03-15"] * 4)
            for row, want in zip(rows, expected):
                self.assertEqual(row["service_date"], want)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 24)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_t_seconds_month_name_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 2026 T10:30:00\",120.50\n"
                            "M-100002,\"Mar 15, 2026 T10:30:00 XM\",200.00\n"
                            "M-100003,\"Mar 15, 2026 T25:30:00\",310.00\n"
                            "M-100004,\"Mar 15, 2026 T10:60:00\",410.00\n"
                            "M-100005,\"Mar 15, 2026 T10:30:00 XYZ\",510.00\n"
                            "M-100006,\"Mar 15, 2026 T10:30:00 +99:99\",610.00\n"
                            "M-100007,\"Funday, Mar 15, 2026 T10:30:00\",710.00\n"
                            "M-100008,\"Mar 15, 2026 T10:30:60\",810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_space_t_fractional_seconds_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar 15, 2026 T10:30:00.123\",120.50\n"
                            "M-100002,15 Mar 2026 T10:30:00.123,200.00\n"
                            "M-100003,\"Mar 15, 2026 T10:30:00.123 PM\",310.00\n"
                            "M-100004,15 Mar 2026 T2:30:00.123 pm,410.00\n"
                            "M-100005,\"March 15, 2026 T10:30:00.123\",510.00\n"
                            "M-100006,15 March 2026 T10:30:00.123,610.00\n"
                            "M-100007,Mar 15 2026 T10:30:00.123,710.00\n"
                            "M-100008,15 Mar 2026 T10:30:00.123 AM,810.00\n"
                            "M-100009,\"Mar 15, 26 T10:30:00.123\",910.00\n"
                            "M-100010,15 Mar 26 T10:30:00.123,1010.00\n"
                            "M-100011,\"March 15, 26 T10:30:00.123 PM\",1110.00\n"
                            "M-100012,15 March 26 T10:30:00.123,1210.00\n"
                            "M-100013,Mar 15 26 T10:30:00.123,1310.00\n"
                            "M-100014,15 Mar 26 T10:30:00.123 PM,1410.00\n"
                            "M-100015,\"Sunday, Mar 15, 2026 T10:30:00.123\",1510.00\n"
                            "M-100016,\"Sunday, 15 Mar 2026 T10:30:00.123\",1610.00\n"
                            "M-100017,\"Mar 15, 2026 T10:30:00.123am\",1710.00\n"
                            "M-100018,\"Mar. 15, 2026 T10:30:00.123\",1810.00\n"
                            "M-100019,15 Mar. 2026 T10:30:00.123,1910.00\n"
                            "M-100020,\"Sept 15, 2026 T10:30:00.123\",2010.00\n"
                            "M-100021,\"Mar 15, 2026 T10:30:00.123 Z\",2110.00\n"
                            "M-100022,\"Mar 15, 2026 T10:30:00.123 GMT\",2210.00\n"
                            "M-100023,\"Mar 15, 2026 T10:30:00.123Z\",2310.00\n"
                            "M-100024,\"Mar 15, 2026 T10:30:00.123 AM +05:30\",2410.00\n"
                            "M-100025,\"Mar 15, 2026 T10:30:00.1\",2510.00\n"
                            "M-100026,\"Mar 15, 2026 T10:30:00.123456\",2610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 26)
            expected = (["2026-03-15"] * 19 + ["2026-09-15"]
                        + ["2026-03-15"] * 6)
            for row, want in zip(rows, expected):
                self.assertEqual(row["service_date"], want)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 26)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_t_fractional_seconds_month_name_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 2026 T10:30:00.123\",120.50\n"
                            "M-100002,\"Mar 15, 2026 T10:30:00.123 XM\",200.00\n"
                            "M-100003,\"Mar 15, 2026 T25:30:00.123\",310.00\n"
                            "M-100004,\"Mar 15, 2026 T10:60:00.123\",410.00\n"
                            "M-100005,\"Mar 15, 2026 T10:30:00.123 XYZ\",510.00\n"
                            "M-100006,\"Mar 15, 2026 T10:30:00.123 +99:99\",610.00\n"
                            "M-100007,\"Funday, Mar 15, 2026 T10:30:00.123\",710.00\n"
                            "M-100008,\"Mar 15, 2026 T10:30:60.123\",810.00\n"
                            "M-100009,\"Mar 15, 2026 T10:30:00.1234567\",910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 9)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 9})

    def test_read_claims_csv_normalizes_space_t_hyphenated_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,Mar-15-2026 T10:30:00,120.50\n"
                            "M-100002,15-Mar-2026 T10:30:00,200.00\n"
                            "M-100003,March-15-2026 T10:30:00,310.00\n"
                            "M-100004,15-March-2026 T10:30:00,410.00\n"
                            "M-100005,Mar-15-2026 T10:30:00.123,510.00\n"
                            "M-100006,15-Mar-2026 T10:30:00.123,610.00\n"
                            "M-100007,March-15-2026 T10:30:00.123,710.00\n"
                            "M-100008,15-March-2026 T10:30:00.123,810.00\n"
                            "M-100009,Mar-15-26 T10:30:00,910.00\n"
                            "M-100010,15-Mar-26 T10:30:00,1010.00\n"
                            "M-100011,Mar-15-26 T10:30:00.123,1110.00\n"
                            "M-100012,15-Mar-26 T10:30:00.123,1210.00\n"
                            "M-100013,Mar-15-2026 T10:30,1310.00\n"
                            "M-100014,15-Mar-2026 T10:30,1410.00\n"
                            "M-100015,Mar-15-2026 T10:30:00 AM,1510.00\n"
                            "M-100016,15-Mar-2026 T10:30:00.123 PM,1610.00\n"
                            "M-100017,\"Sunday, Mar-15-2026 T10:30:00.123\",1710.00\n"
                            "M-100018,\"Sunday, 15-Mar-2026 T10:30:00\",1810.00\n"
                            "M-100019,Mar-15-2026 T10:30:00.123 Z,1910.00\n"
                            "M-100020,15-Mar-2026 T10:30:00.123 +05:30,2010.00\n"
                            "M-100021,Mar-15-2026 T10:30:00.123 AM +05:30,2110.00\n"
                            "M-100022,Mar-15-2026 T10:30:00.123Z,2210.00\n"
                            "M-100023,Mar-15-2026 T10:30:00.1,2310.00\n"
                            "M-100024,Mar-15-2026 T10:30:00.123456,2410.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 24)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 24)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_t_hyphenated_month_name_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,Feb-30-2026 T10:30:00.123,120.50\n"
                            "M-100002,Mar-15-2026 T10:30:00.123 XM,200.00\n"
                            "M-100003,Mar-15-2026 T25:30:00.123,310.00\n"
                            "M-100004,Mar-15-2026 T10:60:00.123,410.00\n"
                            "M-100005,Mar-15-2026 T10:30:00.123 XYZ,510.00\n"
                            "M-100006,Mar-15-2026 T10:30:00.123 +99:99,610.00\n"
                            "M-100007,\"Funday, Mar-15-2026 T10:30:00.123\",710.00\n"
                            "M-100008,Mar-15-2026 T10:30:60.123,810.00\n"
                            "M-100009,Mar-15-2026 T10:30:00.1234567,910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 9)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 9})

    def test_read_claims_csv_normalizes_space_t_colonless_hyphenated_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,Mar-15-2026 T103000,120.50\n"
                            "M-100002,15-Mar-2026 T103000,200.00\n"
                            "M-100003,March-15-2026 T103000,310.00\n"
                            "M-100004,15-March-2026 T103000,410.00\n"
                            "M-100005,Mar-15-2026 T103000.123,510.00\n"
                            "M-100006,15-Mar-2026 T103000.123,610.00\n"
                            "M-100007,March-15-2026 T103000.123,710.00\n"
                            "M-100008,15-March-2026 T103000.123,810.00\n"
                            "M-100009,Mar-15-26 T103000,910.00\n"
                            "M-100010,15-Mar-26 T103000,1010.00\n"
                            "M-100011,Mar-15-26 T103000.123,1110.00\n"
                            "M-100012,15-Mar-26 T103000.123,1210.00\n"
                            "M-100013,Mar-15-2026 T1030,1310.00\n"
                            "M-100014,15-Mar-2026 T1030,1410.00\n"
                            "M-100015,March-15-2026 T1030,1510.00\n"
                            "M-100016,15-March-2026 T1030,1610.00\n"
                            "M-100017,Mar-15-26 T1030,1710.00\n"
                            "M-100018,15-Mar-26 T1030,1810.00\n"
                            "M-100019,Mar-15-2026 T103000 AM,1910.00\n"
                            "M-100020,15-Mar-2026 T103000.123 PM,2010.00\n"
                            "M-100021,\"Sunday, Mar-15-2026 T103000\",2110.00\n"
                            "M-100022,\"Sunday, 15-Mar-2026 T103000.123\",2210.00\n"
                            "M-100023,Mar-15-2026 T103000Z,2310.00\n"
                            "M-100024,Mar-15-2026 T103000.123+05:30,2410.00\n"
                            "M-100025,Mar-15-2026 T103000.1,2510.00\n"
                            "M-100026,Mar-15-2026 T103000.123456,2610.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 26)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 26)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_t_colonless_hyphenated_month_name_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,Feb-30-2026 T103000,120.50\n"
                            "M-100002,Mar-15-2026 T253000,200.00\n"
                            "M-100003,Mar-15-2026 T106000,310.00\n"
                            "M-100004,Mar-15-2026 T103060,410.00\n"
                            "M-100005,Mar-15-2026 T10300,510.00\n"
                            "M-100006,Mar-15-2026 T103000.1234567,610.00\n"
                            "M-100007,\"Funday, Mar-15-2026 T103000\",710.00\n"
                            "M-100008,Mar-15-2026 T103000 XYZ,810.00\n"
                            "M-100009,Mar-15-2026 T103000+99:99,910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 9)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 9})

    def test_read_claims_csv_normalizes_space_t_colonless_comma_space_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Mar 15, 2026 T103000\",120.50\n"
                            "M-100002,\"March 15, 2026 T103000\",200.00\n"
                            "M-100003,Mar 15 2026 T103000,310.00\n"
                            "M-100004,March 15 2026 T103000,410.00\n"
                            "M-100005,15 Mar 2026 T103000,510.00\n"
                            "M-100006,15 March 2026 T103000,610.00\n"
                            "M-100007,\"Mar 15, 2026 T103000.123\",710.00\n"
                            "M-100008,\"March 15, 2026 T103000.123\",810.00\n"
                            "M-100009,Mar 15 2026 T103000.123,910.00\n"
                            "M-100010,15 Mar 2026 T103000.123,1010.00\n"
                            "M-100011,15 March 2026 T103000.123,1110.00\n"
                            "M-100012,\"Mar 15, 26 T103000\",1210.00\n"
                            "M-100013,\"March 15, 26 T103000\",1310.00\n"
                            "M-100014,15 Mar 26 T103000,1410.00\n"
                            "M-100015,\"Mar 15, 26 T103000.123\",1510.00\n"
                            "M-100016,15 Mar 26 T103000.123,1610.00\n"
                            "M-100017,\"Mar 15, 2026 T1030\",1710.00\n"
                            "M-100018,\"March 15, 2026 T1030\",1810.00\n"
                            "M-100019,15 Mar 2026 T1030,1910.00\n"
                            "M-100020,\"Mar 15, 26 T1030\",2010.00\n"
                            "M-100021,15 Mar 26 T1030,2110.00\n"
                            "M-100022,\"Mar 15, 2026 T103000 AM\",2210.00\n"
                            "M-100023,15 Mar 2026 T103000.123 PM,2310.00\n"
                            "M-100024,\"Sunday, Mar 15, 2026 T103000\",2410.00\n"
                            "M-100025,\"Sunday, 15 Mar 2026 T103000.123\",2510.00\n"
                            "M-100026,\"Mar 15, 2026 T103000Z\",2610.00\n"
                            "M-100027,\"Mar 15, 2026 T103000.123+05:30\",2710.00\n"
                            "M-100028,\"Mar 15, 2026 T103000.1\",2810.00\n"
                            "M-100029,\"Mar 15, 2026 T103000.123456\",2910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 29)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 29)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_t_colonless_comma_space_month_name_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"February 30, 2026 T103000\",120.50\n"
                            "M-100002,\"Mar 15, 2026 T253000\",200.00\n"
                            "M-100003,\"Mar 15, 2026 T106000\",310.00\n"
                            "M-100004,\"Mar 15, 2026 T103060\",410.00\n"
                            "M-100005,\"Mar 15, 2026 T10300\",510.00\n"
                            "M-100006,\"Mar 15, 2026 T103000.1234567\",610.00\n"
                            "M-100007,\"Funday, Mar 15, 2026 T103000\",710.00\n"
                            "M-100008,\"Mar 15, 2026 T103000 XYZ\",810.00\n"
                            "M-100009,\"Mar 15, 2026 T103000+99:99\",910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 9)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 9})

    def test_read_claims_csv_normalizes_space_t_colonless_numeric_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-2026 T103000,120.50\n"
                            "M-100002,15-03-2026 T103000,130.50\n"
                            "M-100003,03-15-26 T103000,140.50\n"
                            "M-100004,03-15-2026 T103000.123,150.50\n"
                            "M-100005,15-03-2026 T103000.1,160.50\n"
                            "M-100006,03-15-2026 T103000.123456,170.50\n"
                            "M-100007,03-15-2026 T1030,180.50\n"
                            "M-100008,15-03-2026 T1030,190.50\n"
                            "M-100009,03-15-26 T1030,200.50\n"
                            "M-100010,03-15-2026 T103000Z,210.50\n"
                            "M-100011,03-15-2026 T103000.123+05:30,220.50\n"
                            "M-100012,03-15-2026 T103000 AM,230.50\n"
                            "M-100013,03-15-2026 T103000.123 PM,240.50\n"
                            "M-100014,\"Sunday, 03-15-2026 T103000\",250.50\n"
                            "M-100015,2026-03-15 T103000,260.50\n"
                            "M-100016,2026-03-15 T103000.123,270.50\n"
                            "M-100017,2026-03-15 T1030,280.50\n"
                            "M-100018,2026-03-15 T103000Z,290.50\n"
                            "M-100019,2026-03-15 T103000.123+05:30,300.50\n"
                            "M-100020,2026-03-15 T103000 AM,310.50\n"
                            "M-100021,\"Sunday, 2026-03-15 T103000\",320.50\n"
                            "M-100022,03/15/2026 T103000,330.50\n"
                            "M-100023,15/03/2026 T103000,340.50\n"
                            "M-100024,2026/03/15 T103000,350.50\n"
                            "M-100025,03/15/26 T103000,360.50\n"
                            "M-100026,03/15/2026 T103000.123,370.50\n"
                            "M-100027,03/15/2026 T1030,380.50\n"
                            "M-100028,03/15/2026 T103000Z,390.50\n"
                            "M-100029,03/15/2026 T103000 AM,400.50\n"
                            "M-100030,\"Sunday, 03/15/2026 T103000\",410.50\n"
                            "M-100031,2026.03.15 T103000,420.50\n"
                            "M-100032,03.15.2026 T103000,430.50\n"
                            "M-100033,15.03.2026 T103000,440.50\n"
                            "M-100034,03.15.26 T103000,450.50\n"
                            "M-100035,2026.03.15 T103000.123,460.50\n"
                            "M-100036,2026.03.15 T1030,470.50\n"
                            "M-100037,2026.03.15 T103000Z,480.50\n"
                            "M-100038,2026.03.15 T103000 AM,490.50\n"
                            "M-100039,\"Sunday, 2026.03.15 T103000\",500.50\n"
                            "M-100040,2026_03_15 T103000,510.50\n"
                            "M-100041,03_15_2026 T103000,520.50\n"
                            "M-100042,15_03_2026 T103000,530.50\n"
                            "M-100043,03_15_26 T103000,540.50\n"
                            "M-100044,2026_03_15 T103000.123,550.50\n"
                            "M-100045,2026_03_15 T1030,560.50\n"
                            "M-100046,2026_03_15 T103000Z,570.50\n"
                            "M-100047,2026_03_15 T103000 AM,580.50\n"
                            "M-100048,\"Sunday, 2026_03_15 T103000\",590.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 48)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 48)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_t_colonless_numeric_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02-30-2026 T103000,120.50\n"
                            "M-100002,2026-02-30 T103000,200.00\n"
                            "M-100003,03/15/2026 T253000,310.00\n"
                            "M-100004,03.15.2026 T106000,410.00\n"
                            "M-100005,2026_03_15 T103060,510.00\n"
                            "M-100006,03-15-2026 T10300,610.00\n"
                            "M-100007,2026-03-15 T103000.1234567,710.00\n"
                            "M-100008,\"Funday, 03-15-2026 T103000\",810.00\n"
                            "M-100009,03/15/2026 T103000 XYZ,910.00\n"
                            "M-100010,2026_03_15 T103000+99:99,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 10)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 10})

    def test_read_claims_csv_normalizes_space_t_colon_numeric_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-2026 T10:30:00,120.50\n"
                            "M-100002,15-03-2026 T10:30:00,130.50\n"
                            "M-100003,03-15-26 T10:30:00,140.50\n"
                            "M-100004,03-15-2026 T10:30,150.50\n"
                            "M-100005,15-03-2026 T10:30,160.50\n"
                            "M-100006,03-15-2026 T10:30:00.123,170.50\n"
                            "M-100007,03-15-2026 T10:30:00Z,180.50\n"
                            "M-100008,03-15-2026 T10:30:00+05:30,190.50\n"
                            "M-100009,03-15-2026 T10:30 AM,200.50\n"
                            "M-100010,2026-03-15 T10:30:00,210.50\n"
                            "M-100011,2026-03-15 T10:30,220.50\n"
                            "M-100012,2026-03-15 T10:30:00.123,230.50\n"
                            "M-100013,2026-03-15 T10:30:00Z,240.50\n"
                            "M-100014,2026-03-15 T10:30:00+05:30,250.50\n"
                            "M-100015,2026-03-15 T10:30 AM,260.50\n"
                            "M-100016,03/15/2026 T10:30:00,270.50\n"
                            "M-100017,15/03/2026 T10:30:00,280.50\n"
                            "M-100018,03/15/26 T10:30:00,290.50\n"
                            "M-100019,03/15/2026 T10:30,300.50\n"
                            "M-100020,2026/03/15 T10:30:00,310.50\n"
                            "M-100021,03/15/2026 T10:30:00.123,320.50\n"
                            "M-100022,03/15/2026 T10:30:00Z,330.50\n"
                            "M-100023,03/15/2026 T10:30 AM,340.50\n"
                            "M-100024,2026.03.15 T10:30:00,350.50\n"
                            "M-100025,03.15.2026 T10:30:00,360.50\n"
                            "M-100026,15.03.2026 T10:30:00,370.50\n"
                            "M-100027,03.15.26 T10:30:00,380.50\n"
                            "M-100028,2026.03.15 T10:30,390.50\n"
                            "M-100029,2026.03.15 T10:30:00.123,400.50\n"
                            "M-100030,2026.03.15 T10:30:00Z,410.50\n"
                            "M-100031,2026.03.15 T10:30 AM,420.50\n"
                            "M-100032,2026_03_15 T10:30:00,430.50\n"
                            "M-100033,03_15_2026 T10:30:00,440.50\n"
                            "M-100034,15_03_2026 T10:30:00,450.50\n"
                            "M-100035,03_15_26 T10:30:00,460.50\n"
                            "M-100036,2026_03_15 T10:30,470.50\n"
                            "M-100037,2026_03_15 T10:30:00.123,480.50\n"
                            "M-100038,2026_03_15 T10:30:00Z,490.50\n"
                            "M-100039,2026_03_15 T10:30 AM,500.50\n"
                            "M-100040,\"Sunday, 03-15-2026 T10:30:00\",510.50\n"
                            "M-100041,\"Sunday, 2026-03-15 T10:30:00\",520.50\n"
                            "M-100042,\"Sunday, 03/15/2026 T10:30:00\",530.50\n"
                            "M-100043,\"Sunday, 2026.03.15 T10:30:00\",540.50\n"
                            "M-100044,\"Sunday, 2026_03_15 T10:30:00\",550.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 44)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 44)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_t_colon_numeric_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02-30-2026 T10:30:00,120.50\n"
                            "M-100002,2026-02-30 T10:30:00,200.00\n"
                            "M-100003,03/15/2026 T25:30:00,310.00\n"
                            "M-100004,03.15.2026 T10:60:00,410.00\n"
                            "M-100005,2026_03_15 T10:30:00.1234567,510.00\n"
                            "M-100006,03-15-2026 T10:30:00:00,610.00\n"
                            "M-100007,\"Funday, 03-15-2026 T10:30:00\",710.00\n"
                            "M-100008,03/15/2026 T10:30:00 XYZ,810.00\n"
                            "M-100009,2026_03_15 T10:30:00+99:99,910.00\n"
                            "M-100010,03-15-2026 T10:30:00+99:99,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 10)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 10})

    def test_read_claims_csv_normalizes_one_digit_hour_hyphen_underscore_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,03-15-2026 T1:30:00,120.50\n"
                            "M-100002,15-03-2026 T1:30:00,130.50\n"
                            "M-100003,03-15-26 T1:30:00,140.50\n"
                            "M-100004,03-15-2026 T1:30,150.50\n"
                            "M-100005,03-15-2026 T1:30:00.123,160.50\n"
                            "M-100006,03-15-2026 T1:30:00Z,170.50\n"
                            "M-100007,03-15-2026 T1:30:00+05:30,180.50\n"
                            "M-100008,\"Sunday, 03-15-2026 T1:30:00\",190.50\n"
                            "M-100009,03-15-2026T1:30:00,200.50\n"
                            "M-100010,03-15-2026 1:30:00,210.50\n"
                            "M-100011,03-15-2026T1:30,220.50\n"
                            "M-100012,03-15-2026 T1:30 AM,230.50\n"
                            "M-100013,03-15-2026 T1:30:00.123 PM,240.50\n"
                            "M-100014,2026_03_15 T1:30:00,250.50\n"
                            "M-100015,03_15_2026 T1:30:00,260.50\n"
                            "M-100016,15_03_2026 T1:30:00,270.50\n"
                            "M-100017,03_15_26 T1:30:00,280.50\n"
                            "M-100018,2026_03_15 T1:30,290.50\n"
                            "M-100019,2026_03_15 T1:30:00.123,300.50\n"
                            "M-100020,2026_03_15 T1:30:00Z,310.50\n"
                            "M-100021,\"Sunday, 2026_03_15 T1:30:00\",320.50\n"
                            "M-100022,2026_03_15T1:30:00,330.50\n"
                            "M-100023,2026_03_15 1:30:00,340.50\n"
                            "M-100024,2026_03_15 T1:30 PM,350.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 24)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 24)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_one_digit_hour_hyphen_underscore_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,02-30-2026 T1:30:00,120.50\n"
                            "M-100002,2026-02-30 T1:30:00,200.00\n"
                            "M-100003,03-15-2026 T25:30:00,310.00\n"
                            "M-100004,03-15-2026 T1:60:00,410.00\n"
                            "M-100005,2026_02_30 T1:30:00,510.00\n"
                            "M-100006,2026_03_15 T1:30:00.1234567,610.00\n"
                            "M-100007,\"Funday, 03-15-2026 T1:30:00\",710.00\n"
                            "M-100008,03-15-2026 T1:30:00+99:99,810.00\n"
                            "M-100009,2026_03_15 T1:30:00 XYZ,910.00\n"
                            "M-100010,03-15-2026T1:30:00 XYZ,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 10)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 10})

    def test_read_claims_csv_normalizes_one_digit_hour_compact_six_digit_ordinal_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315 T1:30:00,120.50\n"
                            "M-100002,20260315 T1:30,130.50\n"
                            "M-100003,20260315T1:30:00,140.50\n"
                            "M-100004,20260315 1:30:00,150.50\n"
                            "M-100005,20260315 T1:30:00.123,160.50\n"
                            "M-100006,20260315 T1:30:00Z,170.50\n"
                            "M-100007,20260315 T1:30 AM,180.50\n"
                            "M-100008,20260315T1:30 AM,190.50\n"
                            "M-100009,\"Sunday, 20260315 T1:30:00\",200.50\n"
                            "M-100010,031526 T1:30:00,210.50\n"
                            "M-100011,031526 T1:30,220.50\n"
                            "M-100012,031526T1:30:00,230.50\n"
                            "M-100013,031526 1:30:00,240.50\n"
                            "M-100014,031526 T1:30:00.123,250.50\n"
                            "M-100015,031526 T1:30:00Z,260.50\n"
                            "M-100016,031526 T1:30 AM,270.50\n"
                            "M-100017,150326 T1:30:00,280.50\n"
                            "M-100018,2026074 T1:30:00,290.50\n"
                            "M-100019,2026-074 T1:30:00,300.50\n"
                            "M-100020,2026074T1:30:00,310.50\n"
                            "M-100021,2026-074 1:30:00,320.50\n"
                            "M-100022,2026074 T1:30 AM,330.50\n"
                            "M-100023,26074 T1:30:00,340.50\n"
                            "M-100024,26-074 T1:30:00,350.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 24)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 24)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_one_digit_hour_compact_six_digit_ordinal_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260230 T1:30:00,120.50\n"
                            "M-100002,20260315 T25:30:00,200.00\n"
                            "M-100003,20260315 T1:60:00,310.00\n"
                            "M-100004,20260315 T1:30:00.1234567,410.00\n"
                            "M-100005,\"Funday, 20260315 T1:30:00\",510.00\n"
                            "M-100006,20260315 T1:30:00+25:00,610.00\n"
                            "M-100007,2026367 T1:30:00,710.00\n"
                            "M-100008,023026 T1:30:00,810.00\n"
                            "M-100009,023026 T1:30 AM,910.00\n"
                            "M-100010,2026074 T1:30:00 XYZ,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 10)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 10})

    def test_read_claims_csv_normalizes_space_t_colonless_compact_six_digit_ordinal_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260315 T103000,120.50\n"
                            "M-100002,20260315 T1030,130.50\n"
                            "M-100003,20260315 T103000.123,140.50\n"
                            "M-100004,20260315 T103000Z,150.50\n"
                            "M-100005,20260315 T103000 AM,160.50\n"
                            "M-100006,20260315 T103000+05:30,170.50\n"
                            "M-100007,20260315 T103000+0530,180.50\n"
                            "M-100008,20260315 T103000 GMT,190.50\n"
                            "M-100009,\"Sunday, 20260315 T103000\",200.50\n"
                            "M-100010,031526 T103000,210.50\n"
                            "M-100011,150326 T103000,220.50\n"
                            "M-100012,260315 T103000,230.50\n"
                            "M-100013,031526 T1030,240.50\n"
                            "M-100014,031526 T103000.123,250.50\n"
                            "M-100015,031526 T103000Z,260.50\n"
                            "M-100016,031526 T103000 AM,270.50\n"
                            "M-100017,150326 T103000,280.50\n"
                            "M-100018,\"Sunday, 031526 T103000\",290.50\n"
                            "M-100019,2026074 T103000,300.50\n"
                            "M-100020,2026-074 T103000,310.50\n"
                            "M-100021,2026074 T1030,320.50\n"
                            "M-100022,2026074 T103000.123,330.50\n"
                            "M-100023,2026074 T103000Z,340.50\n"
                            "M-100024,2026074 T103000 AM,350.50\n"
                            "M-100025,2026-074 T103000,360.50\n"
                            "M-100026,\"Sunday, 2026074 T103000\",370.50\n"
                            "M-100027,26074 T103000,380.50\n"
                            "M-100028,26-074 T103000,390.50\n"
                            "M-100029,26074 T1030,400.50\n"
                            "M-100030,26074 T103000Z,410.50\n"
                            "M-100031,26-074 T103000 AM,420.50\n"
                            "M-100032,03152026 T103000,430.50\n"
                            "M-100033,15032026 T103000,440.50\n"
                            "M-100034,03152026 T1030,450.50\n"
                            "M-100035,03152026 T103000Z,460.50\n"
                            "M-100036,03152026 T103000 AM,470.50\n"
                            "M-100037,\"Sunday, 03152026 T103000\",480.50\n"
                            "M-100038,26032015 T103000,490.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 38)
            for row in rows:
                if row["member_id"] in ("M-100012", "M-100038"):
                    self.assertEqual(row["service_date"], "2015-03-26")
                else:
                    self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 38)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_t_colonless_compact_six_digit_ordinal_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,20260230 T103000,120.50\n"
                            "M-100002,20260315 T256000,200.00\n"
                            "M-100003,20260315 T106000,310.00\n"
                            "M-100004,20260315 T103060,410.00\n"
                            "M-100005,20260315 T103000.1234567,510.00\n"
                            "M-100006,\"Funday, 20260315 T103000\",610.00\n"
                            "M-100007,20260315 T103000 XYZ,710.00\n"
                            "M-100008,20260315 T103000+99:99,810.00\n"
                            "M-100009,2026366 T103000,910.00\n"
                            "M-100010,031526 T103000+99:99,1010.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 10)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 10)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 10})

    def test_read_claims_csv_normalizes_space_t_one_digit_hour_week_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-W11-1 T10:30:00,120.50\n"
                            "M-100002,2026W111 T10:30:00,130.50\n"
                            "M-100003,2026-W11-1 T10:30,140.50\n"
                            "M-100004,2026-W11-1 T10:30:00.123,150.50\n"
                            "M-100005,2026-W11-1 T10:30:00Z,160.50\n"
                            "M-100006,2026-W11-1 T10:30:00+05:30,170.50\n"
                            "M-100007,2026-W11-1 T10:30:00 GMT,180.50\n"
                            "M-100008,\"Sunday, 2026-W11-1 T10:30:00\",190.50\n"
                            "M-100009,2026-W11-3 T10:30:00,200.50\n"
                            "M-100010,2026-W11 T10:30:00,210.50\n"
                            "M-100011,2026W11 T10:30:00,220.50\n"
                            "M-100012,26-W11-1 T10:30:00,230.50\n"
                            "M-100013,26W111 T10:30:00,240.50\n"
                            "M-100014,26-W11 T10:30:00,250.50\n"
                            "M-100015,26W11 T10:30:00,260.50\n"
                            "M-100016,2026-W11-1 1:30:00,270.50\n"
                            "M-100017,2026-W11-1 T1:30:00,280.50\n"
                            "M-100018,2026W111 T1:30:00,290.50\n"
                            "M-100019,2026-W11-1 1:30,300.50\n"
                            "M-100020,2026-W11 1:30:00,310.50\n"
                            "M-100021,26-W11-1 T1:30:00,320.50\n"
                            "M-100022,26-W11-1 1:30:00,330.50\n"
                            "M-100023,2026-W11-1 1:30:00Z,340.50\n"
                            "M-100024,2026-W11-1 T103000,350.50\n"
                            "M-100025,2026W111 T103000,360.50\n"
                            "M-100026,2026-W11-1 T1030,370.50\n"
                            "M-100027,2026-W11-1 T103000.123,380.50\n"
                            "M-100028,2026-W11-1 T103000Z,390.50\n"
                            "M-100029,2026-W11-1 T103000 AM,400.50\n"
                            "M-100030,2026-W11 T103000,410.50\n"
                            "M-100031,26-W11-1 T103000,420.50\n"
                            "M-100032,26W111 T103000,430.50\n"
                            "M-100033,26-W11 T103000,440.50\n"
                            "M-100034,2026-W11-1 T10:30:00 AM,450.50\n"
                            "M-100035,2026-W11-1 T10:30 AM,460.50\n"
                            "M-100036,2026-W11-1 T1:30 AM,470.50\n"
                            "M-100037,2026-W11-1 T10:30:00 AM GMT,480.50\n"
                            "M-100038,2026-W11-1 T10:30:00Z AM,490.50\n"
                            "M-100039,2026-W11 T10:30:00 AM,500.50\n"
                            "M-100040,2026-w11-1 T10:30:00,510.50\n"
                            "M-100041,26-w11-1 T1:30:00,520.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 41)
            for row in rows:
                if row["member_id"] == "M-100009":
                    self.assertEqual(row["service_date"], "2026-03-11")
                else:
                    self.assertEqual(row["service_date"], "2026-03-09")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 41)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_space_t_one_digit_hour_week_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2025-W53-1 T10:30:00,120.50\n"
                            "M-100002,2026-W11-1 T25:30:00,200.00\n"
                            "M-100003,2026-W11-1 T10:60:00,310.00\n"
                            "M-100004,2026-W11-1 T103000.1234567,410.00\n"
                            "M-100005,\"Funday, 2026-W11-1 T10:30:00\",510.00\n"
                            "M-100006,2026-W11-1 T10:30:00 XYZ,610.00\n"
                            "M-100007,2026-W11-1 T10:30:00+99:99,710.00\n"
                            "M-100008,2026-W11-8 T10:30:00,810.00\n"
                            "M-100009,2026-W11-1 T103000+99:99,910.00\n"
                            "M-100010,25-W53-1 T10:30:00,1010.00\n"
                            "M-100011,2026-W11-1 T10:30:00 XM,1110.00\n"
                            "M-100012,2026-W11-1 25:30:00,1210.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 12)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 12})

    def test_read_claims_csv_normalizes_hour_only_ampm_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"March 15, 2026 10 AM\",120.50\n"
                            "M-100002,\"Mar 15, 2026 10 AM\",130.50\n"
                            "M-100003,\"Mar 15, 2026 2 PM\",140.50\n"
                            "M-100004,\"Mar 15, 2026 1 AM\",150.50\n"
                            "M-100005,\"Mar 15, 2026 12 AM\",160.50\n"
                            "M-100006,\"Mar 15, 2026 12 PM\",170.50\n"
                            "M-100007,\"Mar 15, 2026 10 am\",180.50\n"
                            "M-100008,\"Mar 15, 2026 10AM\",190.50\n"
                            "M-100009,\"Mar 15, 2026T10 AM\",200.50\n"
                            "M-100010,\"Mar 15, 2026 T10 AM\",210.50\n"
                            "M-100011,15 Mar 2026 10 AM,220.50\n"
                            "M-100012,March 15 2026 10 AM,230.50\n"
                            "M-100013,15-Mar-2026 10 AM,240.50\n"
                            "M-100014,Mar-15-2026 10 AM,250.50\n"
                            "M-100015,\"Mar 15, 26 10 AM\",260.50\n"
                            "M-100016,15 Mar 26 10 AM,270.50\n"
                            "M-100017,15-Mar-26 10 AM,280.50\n"
                            "M-100018,\"Sunday, March 15, 2026 10 AM\",290.50\n"
                            "M-100019,\"March 15th, 2026 10 AM\",300.50\n"
                            "M-100020,15th of March 2026 10 AM,310.50\n"
                            "M-100021,the 15th of March 2026 10 AM,320.50\n"
                            "M-100022,\"Sept 15, 2026 10 AM\",330.50\n"
                            "M-100023,\"Mar. 15, 2026 10 AM\",340.50\n"
                            "M-100024,\"March. 15, 2026 10 AM\",350.50\n"
                            "M-100025,\"Mar 15, 2026 10 AM Z\",360.50\n"
                            "M-100026,\"Mar 15, 2026 10 AM +05:30\",370.50\n"
                            "M-100027,\"Mar 15, 2026 10 AM GMT\",380.50\n"
                            "M-100028,\"Mar 15, 2026 10Z AM\",390.50\n"
                            "M-100029,\"Mar 15, 2026 10z AM\",400.50\n"
                            "M-100030,\"Mar 15, 2026 10 +05:30 AM\",410.50\n"
                            "M-100031,\"Mar 15, 2026 10 GMT AM\",420.50\n"
                            "M-100032,\"Mar 15, 2026 10:30 AM\",430.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 32)
            for row in rows:
                if row["member_id"] == "M-100022":
                    self.assertEqual(row["service_date"], "2026-09-15")
                else:
                    self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 32)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_hour_only_ampm_month_name_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 2026 10 AM\",120.50\n"
                            "M-100002,\"March 15, 2026 25 AM\",200.00\n"
                            "M-100003,\"March 15, 2026 24 AM\",310.00\n"
                            "M-100004,\"March 15, 2026 10 XM\",410.00\n"
                            "M-100005,\"March 15, 2026 10 AM XYZ\",510.00\n"
                            "M-100006,\"March 15, 2026 10 AM +99:99\",610.00\n"
                            "M-100007,\"March 15, 2026 10+99:99 AM\",710.00\n"
                            "M-100008,\"Funday, March 15, 2026 10 AM\",810.00\n"
                            "M-100009,\"Sept 31, 2026 10 AM\",910.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 9)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 9})

    def test_read_claims_csv_normalizes_trailing_period_ampm_month_name_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"March 15, 2026 10:30:00 AM.\",120.50\n"
                            "M-100002,\"Mar 15, 2026 10:30:00 AM.\",130.50\n"
                            "M-100003,\"Mar 15, 2026 10:30 AM.\",140.50\n"
                            "M-100004,\"Mar 15, 2026 10 AM.\",150.50\n"
                            "M-100005,\"Mar 15, 2026 2 PM.\",160.50\n"
                            "M-100006,\"Mar 15, 2026 12 AM.\",170.50\n"
                            "M-100007,\"Mar 15, 2026 12 PM.\",180.50\n"
                            "M-100008,\"Mar 15, 2026 10 am.\",190.50\n"
                            "M-100009,\"Mar 15, 2026 10AM.\",200.50\n"
                            "M-100010,\"Mar 15, 2026T10:30 AM.\",210.50\n"
                            "M-100011,\"Mar 15, 2026 T10:30 AM.\",220.50\n"
                            "M-100012,15 Mar 2026 10:30 AM.,230.50\n"
                            "M-100013,March 15 2026 10:30 AM.,240.50\n"
                            "M-100014,15-Mar-2026 10:30 AM.,250.50\n"
                            "M-100015,Mar-15-2026 10:30 AM.,260.50\n"
                            "M-100016,\"Mar 15, 26 10:30 AM.\",270.50\n"
                            "M-100017,15 Mar 26 10:30 AM.,280.50\n"
                            "M-100018,\"Sunday, March 15, 2026 10:30 AM.\",290.50\n"
                            "M-100019,\"March 15th, 2026 10:30 AM.\",300.50\n"
                            "M-100020,15th of March 2026 10:30 AM.,310.50\n"
                            "M-100021,the 15th of March 2026 10:30 AM.,320.50\n"
                            "M-100022,\"Sept 15, 2026 10:30 AM.\",330.50\n"
                            "M-100023,\"Mar. 15, 2026 10:30 AM.\",340.50\n"
                            "M-100024,\"March. 15, 2026 10:30 AM.\",350.50\n"
                            "M-100025,\"Mar 15, 2026 10:30 AM Z.\",360.50\n"
                            "M-100026,\"Mar 15, 2026 10:30 AM +05:30.\",370.50\n"
                            "M-100027,\"Mar 15, 2026 10:30 AM GMT.\",380.50\n"
                            "M-100028,\"Mar 15, 2026 10Z AM.\",390.50\n"
                            "M-100029,\"Mar 15, 2026 10:30:00.123 AM.\",400.50\n"
                            "M-100030,\"Mar 15, 2026 10:30:00 PM.\",410.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 30)
            for row in rows:
                if row["member_id"] == "M-100022":
                    self.assertEqual(row["service_date"], "2026-09-15")
                else:
                    self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 30)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_trailing_period_ampm_month_name_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,\"Feb 30, 2026 10:30 AM.\",120.50\n"
                            "M-100002,\"March 15, 2026 25:30 AM.\",200.00\n"
                            "M-100003,\"March 15, 2026 10:30 XM.\",310.00\n"
                            "M-100004,\"March 15, 2026 10:30 AM XYZ.\",410.00\n"
                            "M-100005,\"March 15, 2026 10:30 AM +99:99.\",510.00\n"
                            "M-100006,\"March 15, 2026 10:30:00 AM..\",610.00\n"
                            "M-100007,\"Funday, March 15, 2026 10:30 AM.\",710.00\n"
                            "M-100008,\"Sept 31, 2026 10:30 AM.\",810.00\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_hour_only_ampm_iso_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,2026-03-15 10 AM,120.50\n"                            "M-100002,2026-03-15 2 PM,130.50\n"                            "M-100003,2026-03-15 12 AM,140.50\n"                            "M-100004,2026-03-15 12 PM,150.50\n"                            "M-100005,2026-03-15 10 am,160.50\n"                            "M-100006,2026-03-15 10AM,170.50\n"                            "M-100007,2026-03-15T10 AM,180.50\n"                            "M-100008,2026-03-15 T10 AM,190.50\n"                            "M-100009,\"Sunday, 2026-03-15 10 AM\",200.50\n"                            "M-100010,2026-03-15 10 AM Z,210.50\n"                            "M-100011,2026-03-15 10 AM +05:30,220.50\n"                            "M-100012,2026-03-15 10 AM GMT,230.50\n"                            "M-100013,2026-03-15 10Z AM,240.50\n"                            "M-100014,2026-03-15 10z AM,250.50\n"                            "M-100015,2026-03-15 10 +05:30 AM,260.50\n"                            "M-100016,2026-03-15 10 GMT AM,270.50\n"                            "M-100017,2026-03-15 10 AM.,280.50\n"                            "M-100018,2026-03-15 9 AM,290.50\n"                            "M-100019,2026 03 15 10 AM,300.50\n"                            "M-100020,2026-03-15 10:30 AM,310.50\n"                            "M-100021,2026-03-15 10:30:00 +05:30 AM,320.50\n"                            "M-100022,2026-03-15 10:30 +05:30 AM,330.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 22)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 22)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_hour_only_ampm_iso_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,2026-02-30 10 AM,120.50\n"                            "M-100002,2026-03-15 25 AM,130.50\n"                            "M-100003,2026-03-15 24 AM,140.50\n"                            "M-100004,2026-03-15 10 XM,150.50\n"                            "M-100005,2026-03-15 10 AM XYZ,160.50\n"                            "M-100006,2026-03-15 10 AM +99:99,170.50\n"                            "M-100007,2026-03-15 10+99:99 AM,180.50\n"                            "M-100008,\"Funday, 2026-03-15 10 AM\",190.50\n"                            "M-100009,2026-03-15 10 AM..,200.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 9)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 9})

    def test_read_claims_csv_normalizes_hour_only_ampm_underscore_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,2026_03_15 10 AM,120.50\n"                            "M-100002,2026_03_15 2 PM,130.50\n"                            "M-100003,2026_03_15 12 AM,140.50\n"                            "M-100004,2026_03_15 12 PM,150.50\n"                            "M-100005,2026_03_15 10 am,160.50\n"                            "M-100006,2026_03_15 10AM,170.50\n"                            "M-100007,2026_03_15T10 AM,180.50\n"                            "M-100008,2026_03_15 T10 AM,190.50\n"                            "M-100009,\"Sunday, 2026_03_15 10 AM\",200.50\n"                            "M-100010,2026_03_15 10 AM Z,210.50\n"                            "M-100011,2026_03_15 10 AM +05:30,220.50\n"                            "M-100012,2026_03_15 10 AM GMT,230.50\n"                            "M-100013,2026_03_15 10Z AM,240.50\n"                            "M-100014,2026_03_15 10z AM,250.50\n"                            "M-100015,2026_03_15 10 +05:30 AM,260.50\n"                            "M-100016,2026_03_15 10 GMT AM,270.50\n"                            "M-100017,2026_03_15 10 AM.,280.50\n"                            "M-100018,2026_03_15 9 AM,290.50\n"                            "M-100019,03_15_2026 10 AM,300.50\n"                            "M-100020,15_03_2026 10 AM,310.50\n"                            "M-100021,03_15_26 10 AM,320.50\n"                            "M-100022,15_03_26 10 AM,330.50\n"                            "M-100023,03_15_2026T10 AM,340.50\n"                            "M-100024,03_15_26 T10 AM,350.50\n"                            "M-100025,2026_03_15 10:30 AM,360.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 25)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 25)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_hour_only_ampm_underscore_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,2026_02_30 10 AM,120.50\n"                            "M-100002,2026_03_15 25 AM,130.50\n"                            "M-100003,2026_03_15 24 AM,140.50\n"                            "M-100004,2026_03_15 10 XM,150.50\n"                            "M-100005,2026_03_15 10 AM XYZ,160.50\n"                            "M-100006,2026_03_15 10 AM +99:99,170.50\n"                            "M-100007,2026_03_15 10+99:99 AM,180.50\n"                            "M-100008,\"Funday, 2026_03_15 10 AM\",190.50\n"                            "M-100009,2026_03_15 10 AM..,200.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 9)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 9})

    def test_read_claims_csv_normalizes_hour_only_ampm_numeric_hyphen_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,03-15-2026 10 AM,120.50\n"                            "M-100002,03-15-2026 2 PM,130.50\n"                            "M-100003,03-15-2026 12 AM,140.50\n"                            "M-100004,03-15-2026 12 PM,150.50\n"                            "M-100005,03-15-2026 10 am,160.50\n"                            "M-100006,03-15-2026 10AM,170.50\n"                            "M-100007,03-15-2026T10 AM,180.50\n"                            "M-100008,03-15-2026 T10 AM,190.50\n"                            "M-100009,\"Sunday, 03-15-2026 10 AM\",200.50\n"                            "M-100010,03-15-2026 10 AM Z,210.50\n"                            "M-100011,03-15-2026 10 AM +05:30,220.50\n"                            "M-100012,03-15-2026 10 AM GMT,230.50\n"                            "M-100013,03-15-2026 10Z AM,240.50\n"                            "M-100014,03-15-2026 10z AM,250.50\n"                            "M-100015,03-15-2026 10 +05:30 AM,260.50\n"                            "M-100016,03-15-2026 10 GMT AM,270.50\n"                            "M-100017,03-15-2026 10 AM.,280.50\n"                            "M-100018,03-15-2026 9 AM,290.50\n"                            "M-100019,15-03-2026 10 AM,300.50\n"                            "M-100020,03-15-26 10 AM,310.50\n"                            "M-100021,15-03-26 10 AM,320.50\n"                            "M-100022,03-15-26T10 AM,330.50\n"                            "M-100023,03-15-2026 10:30 AM,340.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 23)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 23)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_hour_only_ampm_numeric_hyphen_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,02-30-2026 10 AM,120.50\n"                            "M-100002,03-15-2026 25 AM,130.50\n"                            "M-100003,03-15-2026 24 AM,140.50\n"                            "M-100004,03-15-2026 10 XM,150.50\n"                            "M-100005,03-15-2026 10 AM XYZ,160.50\n"                            "M-100006,03-15-2026 10 AM +99:99,170.50\n"                            "M-100007,03-15-2026 10+99:99 AM,180.50\n"                            "M-100008,\"Funday, 03-15-2026 10 AM\",190.50\n"                            "M-100009,03-15-2026 10 AM..,200.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 9)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 9})

    def test_read_claims_csv_normalizes_hour_only_ampm_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,20260315 10 AM,120.50\n"                            "M-100002,20260315 2 PM,130.50\n"                            "M-100003,20260315 12 AM,140.50\n"                            "M-100004,20260315 12 PM,150.50\n"                            "M-100005,20260315 10 am,160.50\n"                            "M-100006,20260315 10AM,170.50\n"                            "M-100007,20260315T10 AM,180.50\n"                            "M-100008,20260315 T10 AM,190.50\n"                            "M-100009,\"Sunday, 20260315 10 AM\",200.50\n"                            "M-100010,20260315 10 AM Z,210.50\n"                            "M-100011,20260315 10 AM +05:30,220.50\n"                            "M-100012,20260315 10 AM GMT,230.50\n"                            "M-100013,20260315 10Z AM,240.50\n"                            "M-100014,20260315 10z AM,250.50\n"                            "M-100015,20260315 10 +05:30 AM,260.50\n"                            "M-100016,20260315 10 GMT AM,270.50\n"                            "M-100017,20260315 9 AM,280.50\n"                            "M-100018,03152026 10 AM,290.50\n"                            "M-100019,15032026 10 AM,300.50\n"                            "M-100020,20260315 10:30 AM,310.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 20)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 20)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_hour_only_ampm_compact_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,20260230 10 AM,120.50\n"                            "M-100002,20260315 25 AM,130.50\n"                            "M-100003,20260315 24 AM,140.50\n"                            "M-100004,20260315 10 XM,150.50\n"                            "M-100005,20260315 10 AM XYZ,160.50\n"                            "M-100006,20260315 10 AM +99:99,170.50\n"                            "M-100007,20260315 10+99:99 AM,180.50\n"                            "M-100008,\"Funday, 20260315 10 AM\",190.50\n"                            "M-100009,20260315 10 AM..,200.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 9)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 9})

    def test_read_claims_csv_normalizes_hour_only_ampm_two_digit_year_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,031526 10 AM,120.50\n"                            "M-100002,031526 2 PM,130.50\n"                            "M-100003,031526 12 AM,140.50\n"                            "M-100004,031526 12 PM,150.50\n"                            "M-100005,031526 10 am,160.50\n"                            "M-100006,031526 10AM,170.50\n"                            "M-100007,031526T10 AM,180.50\n"                            "M-100008,031526 T10 AM,190.50\n"                            "M-100009,\"Sunday, 031526 10 AM\",200.50\n"                            "M-100010,031526 10 AM Z,210.50\n"                            "M-100011,031526 10 AM +05:30,220.50\n"                            "M-100012,031526 10 AM GMT,230.50\n"                            "M-100013,031526 10Z AM,240.50\n"                            "M-100014,031526 10z AM,250.50\n"                            "M-100015,031526 10 +05:30 AM,260.50\n"                            "M-100016,031526 10 GMT AM,270.50\n"                            "M-100017,031526 9 AM,280.50\n"                            "M-100018,150326 10 AM,290.50\n"                            "M-100019,031526 10:30 AM,300.50\n"                            "M-100020,031526 10 AM.,310.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 20)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 20)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_hour_only_ampm_two_digit_year_compact_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,023026 10 AM,120.50\n"                            "M-100002,031526 25 AM,130.50\n"                            "M-100003,031526 24 AM,140.50\n"                            "M-100004,031526 10 XM,150.50\n"                            "M-100005,031526 10 AM XYZ,160.50\n"                            "M-100006,031526 10 AM +99:99,170.50\n"                            "M-100007,031526 10+99:99 AM,180.50\n"                            "M-100008,\"Funday, 031526 10 AM\",190.50\n"                            "M-100009,031526 10 AM..,200.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 9)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 9})

    def test_read_claims_csv_normalizes_hour_only_ampm_two_digit_year_ordinal_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,26074 10 AM,120.50\n"                            "M-100002,26074 2 PM,130.50\n"                            "M-100003,26074 12 AM,140.50\n"                            "M-100004,26074 12 PM,150.50\n"                            "M-100005,26074 10 am,160.50\n"                            "M-100006,26074 10AM,170.50\n"                            "M-100007,26074T10 AM,180.50\n"                            "M-100008,26074 T10 AM,190.50\n"                            "M-100009,\"Sunday, 26074 10 AM\",200.50\n"                            "M-100010,26074 10 AM Z,210.50\n"                            "M-100011,26074 10 AM +05:30,220.50\n"                            "M-100012,26074 10 AM GMT,230.50\n"                            "M-100013,26074 10Z AM,240.50\n"                            "M-100014,26074 10z AM,250.50\n"                            "M-100015,26074 10 +05:30 AM,260.50\n"                            "M-100016,26074 10 GMT AM,270.50\n"                            "M-100017,26074 9 AM,280.50\n"                            "M-100018,26-074 10 AM,290.50\n"                            "M-100019,26-074T10 AM,300.50\n"                            "M-100020,26074 10:30 AM,310.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 20)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 20)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_hour_only_ampm_two_digit_year_ordinal_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,26366 10 AM,120.50\n"                            "M-100002,26074 25 AM,130.50\n"                            "M-100003,26074 24 AM,140.50\n"                            "M-100004,26074 10 XM,150.50\n"                            "M-100005,26074 10 AM XYZ,160.50\n"                            "M-100006,26074 10 AM +99:99,170.50\n"                            "M-100007,26074 10+99:99 AM,180.50\n"                            "M-100008,\"Funday, 26074 10 AM\",190.50\n"                            "M-100009,26074 10 AM..,200.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 9)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 9})

    def test_read_claims_csv_normalizes_trailing_period_ampm_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,20260315 10:30:00 AM.,120.50\n"                            "M-100002,20260315 10 AM.,130.50\n"                            "M-100003,20260315 10:30:00 AM Z.,140.50\n"                            "M-100004,20260315T103000 AM.,150.50\n"                            "M-100005,20260315 10:30:00.123 AM.,160.50\n"                            "M-100006,20260315 10:30:00 AM +05:30.,170.50\n"                            "M-100007,20260315 10:30 AM.,180.50\n"                            "M-100008,\"Sunday, 20260315 10:30:00 AM.\",190.50\n"                            "M-100009,20260315T10 AM.,200.50\n"                            "M-100010,20260315 103000 AM.,210.50\n"                            "M-100011,20260315 10:30:00 am.,220.50\n"                            "M-100012,20260315 10:30:00 AM GMT.,230.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_trailing_period_ampm_compact_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,20260315 10:30:00 AM..,120.50\n"                            "M-100002,20260315 10:30:00 AM XYZ.,130.50\n"                            "M-100003,20260230 10:30:00 AM.,140.50\n"                            "M-100004,20260315 10:30:00 XM.,150.50\n"                            "M-100005,20260315 10 AM..,160.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_trailing_period_compact_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,20260315.,120.50\n"                            "M-100002,\"Sunday, 20260315.\",130.50\n"                            "M-100003,20260315 10:30:00.,140.50\n"                            "M-100004,20260315T10:30:00.,150.50\n"                            "M-100005,20260315 10:30.,160.50\n"                            "M-100006,20260315 10:30:00.999.,170.50\n"                            "M-100007,20260315T103000.,180.50\n"                            "M-100008,20260315 103000.,190.50\n"                            "M-100009,20260315T1030.,200.50\n"                            "M-100010,20260315 10:30:00 Z.,210.50\n"                            "M-100011,20260315 10:30:00+05:30.,220.50\n"                            "M-100012,20260315 10:30:00 GMT.,230.50\n"                            "M-100013,20260315T10:30:00-04:00.,240.50\n"                            "M-100014,\"Sunday, 20260315 10:30:00.\",250.50\n"                            "M-100015,20260315 10:30:00.123Z.,260.50\n"                            "M-100016,20260315 10:30:00.123+05:30.,270.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 16)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 16)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_trailing_period_compact_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"                            "M-100001,20260315..,120.50\n"                            "M-100002,20260230.,130.50\n"                            "M-100003,20260315 10:30:00 XYZ.,140.50\n"                            "M-100004,20260315 10:30:00+99:99.,150.50\n"                            "M-100005,20260315.10:30:00,160.50\n"                            "M-100006,20260315 25:00:00.,170.50\n"                            "M-100007,\"Funday, 20260315.\",180.50\n"                            "M-100008,20260315 10:30:00.999..,190.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_trailing_period_ampm_two_digit_year_compact_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,031526 10:30:00 AM.,120.50\n"
                            "M-100002,031526 10:30 AM.,130.50\n"
                            "M-100003,031526 10:30:00 AM Z.,140.50\n"
                            "M-100004,031526T103000 AM.,150.50\n"
                            "M-100005,031526 10:30:00.123 AM.,160.50\n"
                            "M-100006,031526 10:30:00 AM +05:30.,170.50\n"
                            "M-100007,031526 10:30 AM.,180.50\n"
                            "M-100008,\"Sunday, 031526 10:30:00 AM.\",190.50\n"
                            "M-100009,031526 103000 AM.,200.50\n"
                            "M-100010,031526 10:30:00 am.,210.50\n"
                            "M-100011,031526 10:30:00 AM GMT.,220.50\n"
                            "M-100012,150326 10:30 AM.,230.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_trailing_period_ampm_two_digit_year_compact_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,031526 10:30:00 AM..,120.50\n"
                            "M-100002,031526 10:30:00 AM XYZ.,130.50\n"
                            "M-100003,023026 10:30:00 AM.,140.50\n"
                            "M-100004,031526 10:30:00 XM.,150.50\n"
                            "M-100005,031526 10:30 AM..,160.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 5)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 5)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 5})

    def test_read_claims_csv_normalizes_trailing_period_two_digit_year_compact_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,031526.,120.50\n"
                            "M-100002,\"Sunday, 031526.\",130.50\n"
                            "M-100003,031526 10:30:00.,140.50\n"
                            "M-100004,031526T10:30:00.,150.50\n"
                            "M-100005,031526 10:30.,160.50\n"
                            "M-100006,031526 10:30:00.999.,170.50\n"
                            "M-100007,031526T103000.,180.50\n"
                            "M-100008,031526 103000.,190.50\n"
                            "M-100009,031526T1030.,200.50\n"
                            "M-100010,031526 10:30:00 Z.,210.50\n"
                            "M-100011,031526 10:30:00+05:30.,220.50\n"
                            "M-100012,031526 10:30:00 GMT.,230.50\n"
                            "M-100013,031526T10:30:00-04:00.,240.50\n"
                            "M-100014,\"Sunday, 031526 10:30:00.\",250.50\n"
                            "M-100015,031526 10:30:00.123Z.,260.50\n"
                            "M-100016,031526 10:30:00.123+05:30.,270.50\n"
                            "M-100017,150326.,280.50\n"
                            "M-100018,150326 10:30:00.,290.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 18)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 18)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_trailing_period_two_digit_year_compact_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,031526..,120.50\n"
                            "M-100002,023026.,130.50\n"
                            "M-100003,031526 10:30:00 XYZ.,140.50\n"
                            "M-100004,031526 10:30:00+99:99.,150.50\n"
                            "M-100005,031526.10:30:00,160.50\n"
                            "M-100006,031526 25:00:00.,170.50\n"
                            "M-100007,\"Funday, 031526.\",180.50\n"
                            "M-100008,031526 10:30:00.999..,190.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_trailing_period_two_digit_year_ordinal_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,26074.,120.50\n"
                            "M-100002,26-074.,130.50\n"
                            "M-100003,26074 10:30:00.,140.50\n"
                            "M-100004,26074 10:30 AM.,150.50\n"
                            "M-100005,26074 10 AM.,160.50\n"
                            "M-100006,26074T10:30:00.,170.50\n"
                            "M-100007,26074 10 AM Z.,180.50\n"
                            "M-100008,26074 10:30:00 GMT.,190.50\n"
                            "M-100009,\"Sunday, 26074.\",200.50\n"
                            "M-100010,26074 10:30:00.123.,210.50\n"
                            "M-100011,26074T103000.,220.50\n"
                            "M-100012,26074 9 AM.,230.50\n"
                            "M-100013,26074 10 AM +05:30.,240.50\n"
                            "M-100014,26-074 10 AM.,250.50\n"
                            "M-100015,26074 10:30:00 AM +05:30.,260.50\n"
                            "M-100016,26074 10Z AM.,270.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 16)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 16)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_trailing_period_two_digit_year_ordinal_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,26074..,120.50\n"
                            "M-100002,26074 10 AM..,130.50\n"
                            "M-100003,26366.,140.50\n"
                            "M-100004,26074 10 XM.,150.50\n"
                            "M-100005,26074 10 AM XYZ.,160.50\n"
                            "M-100006,\"Funday, 26074.\",170.50\n"
                            "M-100007,26074.10:30:00,180.50\n"
                            "M-100008,26074 25 AM.,190.50\n"
                            "M-100009,26366 10 AM.,200.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 9)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 9)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 9})

    def test_read_claims_csv_normalizes_trailing_period_four_digit_year_ordinal_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026074.,120.50\n"
                            "M-100002,2026-074.,130.50\n"
                            "M-100003,2026074 10:30:00.,140.50\n"
                            "M-100004,2026074 10:30 AM.,150.50\n"
                            "M-100005,2026074 10 AM.,160.50\n"
                            "M-100006,2026074T10:30:00.,170.50\n"
                            "M-100007,2026074 10 AM Z.,180.50\n"
                            "M-100008,2026074 10:30:00 GMT.,190.50\n"
                            "M-100009,\"Sunday, 2026074.\",200.50\n"
                            "M-100010,2026074 10:30:00.123.,210.50\n"
                            "M-100011,2026074T103000.,220.50\n"
                            "M-100012,2026074 9 AM.,230.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_trailing_period_four_digit_year_ordinal_dates_and_datetimes_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026074..,120.50\n"
                            "M-100002,2026074 10 AM..,130.50\n"
                            "M-100003,2026366.,140.50\n"
                            "M-100004,2026074 10 XM.,150.50\n"
                            "M-100005,2026074 10 AM XYZ.,160.50\n"
                            "M-100006,\"Funday, 2026074.\",170.50\n"
                            "M-100007,2026074.10:30:00,180.50\n"
                            "M-100008,2026074 25 AM.,190.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 8)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 8)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 8})

    def test_read_claims_csv_normalizes_single_digit_year_first_underscore_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_3_15,120.50\n"
                            "M-100002,2026_03_5,130.50\n"
                            "M-100003,2026_3_5,140.50\n"
                            "M-100004,2026_3_15 10:30:00,150.50\n"
                            "M-100005,2026_03_5 10 AM,160.50\n"
                            "M-100006,2026_3_15T10:30:00Z,170.50\n"
                            "M-100007,2026_3_15 10:30:00 GMT,180.50\n"
                            "M-100008,2026_3_15.,190.50\n"
                            "M-100009,\"Sunday, 2026_3_15\",200.50\n"
                            "M-100010,2026_3_15T103000,210.50\n"
                            "M-100011,2026_03_15,220.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 11)
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-05", "2026-03-05",
                 "2026-03-15", "2026-03-05"]
                + ["2026-03-15"] * 6)
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 11)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_single_digit_year_first_underscore_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026_2_30,120.50\n"
                            "M-100002,2026_13_5,130.50\n"
                            "M-100003,2026_3_32,140.50\n"
                            "M-100004,2026_3_15..,150.50\n"
                            "M-100005,2026_3_15 10:30:00 XYZ,160.50\n"
                            "M-100006,2026_3_15 25 AM,170.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_single_digit_bare_iso_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-3-15,120.50\n"
                            "M-100002,2026-03-5,130.50\n"
                            "M-100003,2026-3-5,140.50\n"
                            "M-100004,2026-03-15,150.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 4)
            self.assertEqual(
                [row["service_date"] for row in rows],
                ["2026-03-15", "2026-03-05", "2026-03-05",
                 "2026-03-15"])
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 4)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_single_digit_bare_iso_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-2-30,120.50\n"
                            "M-100002,2026-13-5,130.50\n"
                            "M-100003,2026-3-32,140.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 3)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 3)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 3})

    def test_read_claims_csv_normalizes_year_first_hyphenated_month_name_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-Mar-15,120.50\n"
                            "M-100002,2026-March-15,130.50\n"
                            "M-100003,2026-Mar-15 10:30:00,140.50\n"
                            "M-100004,2026-Mar-15T10:30:00,150.50\n"
                            "M-100005,2026-Mar-15 10:30:00.123Z,160.50\n"
                            "M-100006,2026-Mar-15 10:30:00 GMT,170.50\n"
                            "M-100007,2026-Mar-15 10:30 AM,180.50\n"
                            "M-100008,2026-Mar-15 10 AM,190.50\n"
                            "M-100009,2026-Mar-15T103000,200.50\n"
                            "M-100010,\"Sunday, 2026-Mar-15\",210.50\n"
                            "M-100011,2026-Mar-15.,220.50\n"
                            "M-100012,15-Mar-2026,230.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_year_first_hyphenated_month_name_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026-Feb-30,120.50\n"
                            "M-100002,2026-XXX-15,130.50\n"
                            "M-100003,2026-Mar-32,140.50\n"
                            "M-100004,2026-Mar-15 10:30:00 XYZ,150.50\n"
                            "M-100005,2026-Mar-15 25 AM,160.50\n"
                            "M-100006,\"Funday, 2026-Mar-15\",170.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_double_space_month_name_dates_and_datetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15.  Mar-2026,120.50\n"
                            "M-100002,15  Mar-2026,130.50\n"
                            "M-100003,2026.  Mar-15,140.50\n"
                            "M-100004,2026  Mar.15,150.50\n"
                            "M-100005,\"15.  Mar, 2026\",160.50\n"
                            "M-100006,\"2026.  Mar, 15\",170.50\n"
                            "M-100007,\"2026, Mar  15\",180.50\n"
                            "M-100008,Mar-15  2026,190.50\n"
                            "M-100009,2026-Mar  15,200.50\n"
                            "M-100010,15.  Sept-2026,210.50\n"
                            "M-100011,15.  Mar-2026 10:30:00,220.50\n"
                            "M-100012,\"Sunday, 15.  Mar-2026\",230.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            for row in rows[:9]:
                self.assertEqual(row["service_date"], "2026-03-15")
            self.assertEqual(rows[9]["service_date"], "2026-09-15")
            for row in rows[10:]:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_double_space_month_name_dates_still_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,15..  Mar-2026,120.50\n"
                            "M-100002,15.  .Mar-2026,130.50\n"
                            "M-100003,30.  Feb-2026,140.50\n"
                            "M-100004,15.  Foo-2026,150.50\n"
                            "M-100005,\"2026,,  Mar 15\",160.50\n"
                            "M-100006,15.  Mar-2026 25:00:00,170.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 6)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], 6)
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: 6})

    def test_read_claims_csv_normalizes_tab_separated_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            path.write_text("member_id,service_date,claim_amount\n"
                            "M-100001,2026\t03\t15,120.50\n"
                            "M-100002,03\t15\t2026,130.50\n"
                            "M-100003,15\t03\t2026,140.50\n"
                            "M-100004,03\t15\t26,150.50\n"
                            "M-100005,15\t03\t26,160.50\n"
                            "M-100006,2026-03-15\t10:30:00,170.50\n"
                            "M-100007,2026-03-15\t10:30,180.50\n"
                            "M-100008,2026-03-15\t10\tAM,190.50\n"
                            "M-100009,2026\tMar\t15,200.50\n"
                            "M-100010,Mar\t15\t2026,210.50\n"
                            "M-100011,\"Sunday,\t2026\t03\t15\",220.50\n"
                            "M-100012,2026\t03\t15\t10:30:00,230.50\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), 12)
            for row in rows:
                self.assertEqual(row["service_date"], "2026-03-15")
            result = run_pipeline(rows)
            self.assertEqual(result["governed_count"], 12)
            self.assertEqual(result["quarantined_count"], 0)

    def test_read_claims_csv_bad_tab_separated_dates_still_quarantine(self):
        bad = ["2026\t02\t30", "2026\t13\t15",
               "2026\t03\t15\t25:00:00", "2026\tFoo\t15",
               "02\t30\t2026", "2026-02-30\t10:30:00"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.csv"
            lines = ["member_id,service_date,claim_amount"]
            for i, value in enumerate(bad):
                lines.append(f"M-{100001 + i},{value},120.50")
            path.write_text("\n".join(lines) + "\n")
            rows = read_claims_csv(path)
            self.assertEqual(len(rows), len(bad))
            # Left untouched: the tabbed value as it arrived.
            self.assertEqual([row["service_date"] for row in rows],
                             bad)
            result = run_pipeline(rows)
            self.assertEqual(result["quarantined_count"], len(bad))
            self.assertEqual(result["reasons"],
                             {QuarantineReason.BAD_DATE: len(bad)})

    def test_cli_without_summary_json_flag_writes_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = self._write_input(tmp)
            summ = Path(tmp) / "summary.json"
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli_main([str(inp),
                                 "--governed", str(Path(tmp) / "g.csv"),
                                 "--quarantine", str(Path(tmp) / "q.csv"),
                                 "--audit", str(Path(tmp) / "a.jsonl")])
            self.assertEqual(code, 0)
            self.assertFalse(summ.exists())



class TestYearOnlyGovernedOutput(unittest.TestCase):
    def _year_only_config(self):
        cfg = default_pipeline_config()
        cfg["governed_date_mode"] = "year_only"
        return cfg

    def test_year_only_governed_records_carry_year_not_date(self):
        result = run_pipeline([good_record()],
                              config=self._year_only_config())
        governed = result["governed"][0]
        self.assertNotIn("service_date", governed)
        self.assertEqual(governed["service_year"], 2026)
        self.assertEqual(governed["claim_amount"], 120.50)

    def test_year_only_dedupe_still_uses_full_date(self):
        # Same member + amount, different days in one year: both
        # govern (dedupe saw the full dates); an exact repeat of
        # the first still quarantines as duplicate.
        result = run_pipeline([
            good_record(),
            good_record(service_date="2026-06-20"),
            good_record(),
        ], config=self._year_only_config())
        self.assertEqual(result["governed_count"], 2)
        self.assertEqual(result["reasons"],
                         {QuarantineReason.DUPLICATE: 1})
        self.assertEqual(
            [r["service_year"] for r in result["governed"]],
            [2026, 2026])

    def test_default_mode_keeps_full_service_date(self):
        result = run_pipeline([good_record()])
        self.assertEqual(result["governed"][0]["service_date"],
                         "2026-03-15")
        self.assertNotIn("service_year", result["governed"][0])

    def test_invalid_governed_date_mode_refused(self):
        for bad in ("year", "YEAR_ONLY", "", None, 2026):
            cfg = default_pipeline_config()
            cfg["governed_date_mode"] = bad
            self.assertFalse(is_secure(cfg))
            with self.assertRaises(ValueError):
                run_pipeline([good_record()], config=cfg)

    def test_write_governed_csv_year_only_header_and_no_full_date(self):
        result = run_pipeline([good_record()],
                              config=self._year_only_config())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "governed.csv"
            write_governed_csv(path, result["governed"])
            text = path.read_text()
            rows = list(csv.DictReader(io.StringIO(text)))
        self.assertEqual(tuple(rows[0].keys()),
                         GOVERNED_YEAR_ONLY_COLUMNS)
        self.assertEqual(rows[0]["service_year"], "2026")
        self.assertNotIn("2026-03-15", text)
        self.assertNotIn("M-100001", text)

    def test_write_governed_csv_mixed_shapes_refused(self):
        full = run_pipeline([good_record()])["governed"]
        year = run_pipeline([good_record()],
                            config=self._year_only_config())["governed"]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                write_governed_csv(Path(tmp) / "g.csv", full + year)

    def test_cli_year_only_flag_writes_service_year(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "in.csv"
            inp.write_text("member_id,service_date,claim_amount\n"
                           "M-100001,2026-03-15,120.50\n")
            gov = Path(tmp) / "g.csv"
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli_main([str(inp), "--governed", str(gov),
                                 "--quarantine", str(Path(tmp) / "q.csv"),
                                 "--audit", str(Path(tmp) / "a.jsonl"),
                                 "--governed-date-mode", "year_only"])
            self.assertEqual(code, 0)
            text = gov.read_text()
        self.assertIn("service_year", text.splitlines()[0])
        self.assertIn(",2026,", text)
        self.assertNotIn("2026-03-15", text)

class TestYearOnlyQuarantineExport(unittest.TestCase):
    def _quarantined(self):
        return [
            (good_record(claim_amount="-5.00"), "invalid_amount"),
            (good_record(member_id="M-100002",
                         service_date="2026-02-30"), "unparseable_date"),
            (good_record(member_id="M-100003",
                         service_date="03/15/2026"), "unparseable_date"),
            (good_record(member_id="", service_date=""),
             "missing_required_field"),
        ]

    def test_year_only_export_carries_year_not_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.csv"
            write_quarantine_csv(path, self._quarantined(),
                                 date_mode="year_only")
            text = path.read_text()
            rows = list(csv.DictReader(io.StringIO(text)))
        self.assertEqual(tuple(rows[0].keys()),
                         QUARANTINE_YEAR_ONLY_COLUMNS)
        self.assertEqual([r["service_year"] for r in rows],
                         ["2026", "", "", ""])
        self.assertEqual([r["reason"] for r in rows],
                         ["invalid_amount", "unparseable_date",
                          "unparseable_date", "missing_required_field"])
        # No full date in any format, no raw ID or name.
        for leak in ("2026-03-15", "2026-02-30", "03/15/2026",
                     "M-100001", "Patient 1"):
            self.assertNotIn(leak, text)

    def test_default_export_keeps_full_service_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.csv"
            write_quarantine_csv(path, self._quarantined())
            rows = list(csv.DictReader(io.StringIO(path.read_text())))
        self.assertEqual(tuple(rows[0].keys()), QUARANTINE_COLUMNS)
        self.assertEqual(rows[0]["service_date"], "2026-03-15")

    def test_year_only_empty_list_writes_year_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.csv"
            write_quarantine_csv(path, [], date_mode="year_only")
            lines = path.read_text().splitlines()
        self.assertEqual(lines, [",".join(QUARANTINE_YEAR_ONLY_COLUMNS)])

    def test_invalid_writer_date_mode_refused_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.csv"
            for bad in ("year", "YEAR_ONLY", "", None, 2026):
                with self.assertRaises(ValueError):
                    write_quarantine_csv(path, self._quarantined(),
                                         date_mode=bad)
            self.assertFalse(path.exists())

    def test_invalid_quarantine_date_mode_config_refused(self):
        for bad in ("year", "YEAR_ONLY", "", None, 2026):
            cfg = default_pipeline_config()
            cfg["quarantine_date_mode"] = bad
            self.assertFalse(is_secure(cfg))
            with self.assertRaises(ValueError):
                run_pipeline([good_record()], config=cfg)
        cfg = default_pipeline_config()
        cfg["quarantine_date_mode"] = "year_only"
        self.assertTrue(is_secure(cfg))
        # In-memory quarantined records keep the full date.
        result = run_pipeline([good_record(claim_amount="-5.00")],
                              config=cfg)
        self.assertEqual(result["quarantined"][0][0]["service_date"],
                         "2026-03-15")

    def test_cli_quarantine_year_only_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "in.csv"
            inp.write_text(
                "member_id,service_date,claim_amount\n"
                "M-100001,2026-03-15,-5.00\n"
                "M-100002,not-a-date,120.50\n")
            quar = Path(tmp) / "q.csv"
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli_main([str(inp),
                                 "--governed", str(Path(tmp) / "g.csv"),
                                 "--quarantine", str(quar),
                                 "--audit", str(Path(tmp) / "a.jsonl"),
                                 "--quarantine-date-mode", "year_only"])
            self.assertEqual(code, 0)
            text = quar.read_text()
            rows = list(csv.DictReader(io.StringIO(text)))
        self.assertEqual(tuple(rows[0].keys()),
                         QUARANTINE_YEAR_ONLY_COLUMNS)
        self.assertEqual([r["service_year"] for r in rows], ["2026", ""])
        self.assertNotIn("2026-03-15", text)
        self.assertNotIn("not-a-date", text)



class TestSafeHarborGovernedExport(unittest.TestCase):
    def _safe_harbor_config(self):
        cfg = default_pipeline_config()
        cfg["governed_export_mode"] = "safe_harbor"
        return cfg

    def _rich_record(self, **overrides):
        rec = good_record(state="MA", city="Boston",
                          zip_code="02125-1234", age=94,
                          admission_date="2026-03-10",
                          discharge_date="2026-03-12",
                          dob="1931-06-01", ssn="123-45-6789")
        rec.update(overrides)
        return rec

    def test_safe_harbor_governed_generalizes_optional_fields(self):
        result = run_pipeline([self._rich_record()],
                              config=self._safe_harbor_config())
        governed = result["governed"][0]
        self.assertEqual(governed["service_year"], 2026)
        self.assertEqual(governed["state"], "MA")
        self.assertEqual(governed["zip_code"], "021")
        self.assertEqual(governed["age"], "90+")
        self.assertEqual(governed["admission_year"], 2026)
        self.assertEqual(governed["discharge_year"], 2026)
        self.assertEqual(governed["birth_year"], 1931)
        for col in ("service_date", "admission_date",
                    "discharge_date", "dob", "city", "ssn",
                    "patient_name", "member_id"):
            self.assertNotIn(col, governed)

    def test_standard_mode_drops_optional_fields_unchanged(self):
        result = run_pipeline([self._rich_record()])
        governed = result["governed"][0]
        self.assertEqual(set(governed), set(GOVERNED_COLUMNS))
        self.assertEqual(governed["service_date"], "2026-03-15")

    def test_invalid_governed_export_mode_refused(self):
        for bad in ("safe-harbor", "SAFE_HARBOR", "", None, 2026):
            cfg = default_pipeline_config()
            cfg["governed_export_mode"] = bad
            self.assertFalse(is_secure(cfg))
            with self.assertRaises(ValueError):
                run_pipeline([good_record()], config=cfg)

    def test_ungeneralizable_record_quarantines_not_governs(self):
        bad = self._rich_record(zip_code="ABCDE")
        result = run_pipeline([bad, dict(bad)],
                              config=self._safe_harbor_config())
        self.assertEqual(result["governed_count"], 0)
        # Both quarantine the same way: the dedupe key is released,
        # so the repeat is not mislabelled a duplicate.
        self.assertEqual(
            result["reasons"],
            {QuarantineReason.DEIDENTIFICATION_FAILED: 2})

    def test_write_governed_csv_safe_harbor_header_no_leaks(self):
        result = run_pipeline([self._rich_record()],
                              config=self._safe_harbor_config())
        governed = [dict(result["governed"][0],
                         patient_name="Patient 1", ssn="123-45-6789")]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "governed.csv"
            write_governed_csv(path, governed)
            text = path.read_text()
            rows = list(csv.DictReader(io.StringIO(text)))
        expected = GOVERNED_YEAR_ONLY_COLUMNS + tuple(
            col for col in GOVERNED_SAFE_HARBOR_EXTRA_COLUMNS
            if col in governed[0])
        self.assertEqual(tuple(rows[0].keys()), expected)
        self.assertEqual(rows[0]["zip_code"], "021")
        self.assertEqual(rows[0]["age"], "90+")
        for leak in ("2026-03-15", "02125", "1931-06-01", "Boston",
                     "123-45-6789", "Patient 1", "M-100001"):
            self.assertNotIn(leak, text)

    def test_cli_safe_harbor_flag_writes_generalized_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "in.csv"
            inp.write_text(
                "member_id,service_date,claim_amount,state,zip_code,age\n"
                "M-100001,2026-03-15,120.50,MA,02125,94\n"
                "M-100002,2026-03-15,120.50,MA,ABCDE,40\n")
            gov = Path(tmp) / "g.csv"
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli_main([str(inp), "--governed", str(gov),
                                 "--quarantine", str(Path(tmp) / "q.csv"),
                                 "--audit", str(Path(tmp) / "a.jsonl"),
                                 "--governed-export-mode", "safe_harbor"])
            self.assertEqual(code, 0)
            text = gov.read_text()
            rows = list(csv.DictReader(io.StringIO(text)))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["service_year"], "2026")
        self.assertEqual(rows[0]["zip_code"], "021")
        self.assertEqual(rows[0]["age"], "90+")
        self.assertIn("deidentification_failed", out.getvalue())
        self.assertNotIn("2026-03-15", text)
        self.assertNotIn("02125", text)


class TestIdentifierValueScan(unittest.TestCase):
    """Value-pattern scanning: identifiers hiding in free text."""

    def test_find_identifier_values_all_categories(self):
        record = {
            "notes": "call 617-555-0142 or jane@example.com, "
                     "ssn 123-45-6789, portal https://example.com/x, "
                     "ip 192.168.1.10, device AA:BB:CC:DD:EE:FF",
            "state": "MA",
            "claim_amount": 120.50,
            "service_year": 2026,
        }
        self.assertEqual(
            find_identifier_values(record),
            {"notes": ["ssn", "email", "phone", "url", "ip_address",
                       "device_identifier"]})

    def test_find_identifier_values_no_false_positives(self):
        # Legitimate governed values must not trip the scan: codes,
        # ZIP-3, aggregated age, bare digit runs, decimals.
        for value in ("99213", "021", "90+", "MA", "2026", "E11.9",
                      "123456789", "3.5 mg", "routine follow-up"):
            self.assertEqual(find_identifier_values({"f": value}), {},
                             value)

    def test_find_identifier_values_ipv6_and_ssn_separators(self):
        # IPv6 is an IP address under Safe Harbor (xiv) in full,
        # "::"-compressed, and loopback forms; an SSN keeps its
        # 3-2-4 grouping with dot or en/em-dash separators too.
        for value in ("2001:0db8:85a3:0000:0000:8a2e:0370:7334",
                      "2001:db8::1", "::1", "fe80::1ff:fe23:4567",
                      "::ffff:192.0.2.1"):
            self.assertEqual(
                find_identifier_values({"notes": f"host {value} seen"}),
                {"notes": ["ip_address"]}, value)
        for value in ("123.45.6789", "123–45–6789", "123—45—6789"):
            self.assertEqual(
                find_identifier_values({"notes": f"ssn {value}"}),
                {"notes": ["ssn"]}, value)

    def test_find_identifier_values_colon_lookalikes_pass(self):
        # Colon-separated values that are neither IPv6 addresses
        # nor MAC addresses must not trip the scan: times, ratios.
        for value in ("10:30:00", "1:2:3", "12:34",
                      # A layout mapping of decoded gibberish
                      # must not carve an IPv6 address out of
                      # a semicolon-joined token.
                      "tSz;F::", "::F;zSt"):
            self.assertEqual(
                find_identifier_values({"notes": f"at {value} done"}),
                {}, value)
        # A semicolon as list punctuation still counts.
        self.assertEqual(
            find_identifier_values({"notes": "host ::1; seen"}),
            {"notes": ["ip_address"]})

    def test_find_identifier_values_mac_device_identifiers(self):
        # A MAC address is a device identifier under Safe Harbor
        # (xii) in colon, hyphen, and Cisco dotted forms, either
        # case, including at sentence end.
        for value in ("AA:BB:CC:DD:EE:FF", "aa-bb-cc-dd-ee-ff",
                      "aabb.ccdd.eeff", "00:1B:44:11:3A:B7",
                      "DE:AD:BE:EF:00:11."):
            self.assertEqual(
                find_identifier_values({"notes": f"device {value} seen"}),
                {"notes": ["device_identifier"]}, value)
        # Column-name stripping covers the usual MAC column names.
        self.assertEqual(
            safe_harbor_record({"state": "MA",
                                "mac_address": "AA:BB:CC:DD:EE:FF",
                                "mac": "aa-bb-cc-dd-ee-ff"}),
            {"state": "MA"})

    def test_find_identifier_values_mac_lookalikes_pass(self):
        # Conservative by design: a bare 12-hex run (too often a
        # code/hash fragment), mixed separators, and 5-/7-pair
        # forms (no carving a MAC out of a longer run) pass; an
        # 8-pair EUI-64 form still fails closed as IPv6-shaped.
        for value in ("AABBCCDDEEFF", "AA:BB-CC:DD-EE:FF",
                      "AA:BB:CC:DD:EE", "AA:BB:CC:DD:EE:FF:00",
                      "aabb.ccdd.eeff.0011"):
            self.assertEqual(
                find_identifier_values({"notes": f"code {value} done"}),
                {}, value)
        self.assertEqual(
            find_identifier_values(
                {"notes": "device aa:bb:cc:dd:ee:ff:00:11 seen"}),
            {"notes": ["ip_address"]})

    def test_find_identifier_values_obfuscated_emails(self):
        # Email is Safe Harbor category (v) even when obfuscated to
        # dodge naive scanners: spaced "@"/".", bracketed
        # "[at]"/"[dot]" forms, and word-form "at ... dot ...".
        for value in ("jane.doe @ example . com",
                      "jane . doe @ example . com",
                      "jane.doe@example .com",
                      "jane.doe [at] example [dot] com",
                      "jane.doe(at)example(dot)com",
                      "jane.doe {at} example {dot} com",
                      "JANE.DOE [AT] EXAMPLE [DOT] COM",
                      "jane_doe [at] example [dot] co [dot] uk",
                      "jane dot doe at example dot com",
                      "jane.doe at example.com",
                      "jane.doe at example dot co dot uk",
                      "12345@example.com"):
            self.assertEqual(
                find_identifier_values(
                    {"notes": f"contact {value} please"}),
                {"notes": ["email"]}, value)

    def test_find_identifier_values_email_lookalikes_pass(self):
        # Conservative by design: doses, times, and prose with
        # "at"/"dot" but no address shape pass, as does a word-form
        # address on an uncommon TLD (word form is restricted to
        # common TLDs; "@"/bracket forms are too when the local
        # part is numeric-only, so layout mapping plus
        # percent-decoding cannot manufacture one from ordinary
        # text -- "discount 50%40 stores" under AdNW).
        for value in ("meet at 3 dot 5 percent",
                      "the dose is 2.5 mg at noon",
                      "version 1 dot 2 at startup",
                      "seen at Boston. Come back tomorrow",
                      "pain at 10.30 am",
                      "meet @ noon",
                      "dose 2 . 5 @ clinic",
                      "jane at example dot xyz"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_html_entity_encoded(self):
        # Identifiers exported through HTML/XML tooling arrive
        # entity-encoded; decoding before scanning catches decimal,
        # hex, named, and double-encoded forms across categories.
        for value, category in (
                ("contact jane&#64;example.com", "email"),
                ("contact jane&#x40;example&#46;com", "email"),
                ("contact jane&commat;example&period;com", "email"),
                ("contact jane&amp;#64;example.com", "email"),
                ("ssn 123&#45;45&#45;6789", "ssn"),
                ("call 617&#46;555&#46;0142", "phone"),
                ("see https&#58;&#47;&#47;example.com/x", "url"),
                ("ip 192&#46;168&#46;1&#46;10", "ip_address"),
                ("mac AA&#58;BB&#58;CC&#58;DD&#58;EE&#58;FF",
                 "device_identifier")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_entity_lookalikes_pass(self):
        # Decoding must not manufacture hits from ordinary encoded
        # prose, prices, ratios, or times.
        for value in ("dose 3.5 mg &amp; rest",
                      "R&amp;D code A&#45;1",
                      "price &#36;5 &lt; &#36;10",
                      "ratio 1&#58;2&#58;3",
                      "time 10&#58;30&#58;00"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_percent_encoded(self):
        # Identifiers exported through URL tooling arrive
        # percent-encoded; decoding before scanning catches
        # single, double, and mixed entity/percent forms.
        for value, category in (
                ("contact jane%40example.com", "email"),
                ("contact jane%40example%2ecom", "email"),
                ("contact jane%2540example.com", "email"),
                ("contact jane%26%2364%3Bexample.com", "email"),
                ("contact jane&#37;40example.com", "email"),
                ("ssn 123%2D45%2D6789", "ssn"),
                ("call 617%2D555%2D0142", "phone"),
                ("see https%3A%2F%2Fexample.com/x", "url"),
                ("ip 192%2E168%2E1%2E10", "ip_address"),
                ("mac AA%3ABB%3ACC%3ADD%3AEE%3AFF",
                 "device_identifier")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_percent_lookalikes_pass(self):
        # Decoding must not manufacture hits from ordinary percents,
        # doses, ratios, or invalid "%" sequences; "+" is literal
        # (unquote, not unquote_plus).
        for value in ("50% off today",
                      "100%25 coverage",
                      "dose 3%2E5 mg",
                      "ratio 1%3A2",
                      "discount 50%40 stores",
                      "code A+B%20done",
                      "progress 50%zz done"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_unicode_folded(self):
        # Fullwidth/circled forms render as identifiers but match
        # no ASCII pattern, and zero-width characters can split
        # one invisibly; NFKC folding plus invisible-character
        # removal before scanning catches them, including a
        # fullwidth percent-encoded mix.
        for value, category in (
                ("contact ｊａｎｅ＠ｅｘａｍｐｌｅ．ｃｏｍ",
                 "email"),
                ("contact ｊａｎｅ％４０example.com", "email"),
                ("contact jane\u200b@example.com", "email"),
                ("ssn １２３－４５－６７８９", "ssn"),
                ("ssn ①②③-④⑤-⑥⑦⑧⑨", "ssn"),
                ("ssn 123\u00ad-45-6789", "ssn"),
                ("call ６１７－５５５－０１４２", "phone"),
                ("see ｈｔｔｐｓ：／／example.com/x", "url"),
                ("ip １９２．１６８．１．１０", "ip_address"),
                ("mac ａａ：ｂｂ：ｃｃ：ｄｄ：ｅｅ：ｆｆ",
                 "device_identifier")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_unicode_lookalikes_pass(self):
        # Folding must not manufacture hits from ordinary
        # fullwidth prose, fractions, superscripts, short circled
        # codes, ligatures, or zero-width characters in words.
        for value in ("ｄｏｓｅ ３．５ ｍｇ twice daily",
                      "take ½ tablet at bedtime",
                      "area x² noted, ratio 1:2:3",
                      "step ①②③ done",
                      "ﬁndings normal, follow\u200bup in 2 weeks"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_reversed(self):
        # A reversed identifier matches no forward pattern (the
        # SSN grouping reads 4-2-3, the email TLD comes first),
        # so the scan also checks the reversed value, decode
        # chain included: reversed encoded and fullwidth forms
        # match too. (A MAC address already matches in either
        # orientation, so it needs no reversed case.)
        for value, category in (
                ("contact moc.elpmaxe@enaj please", "email"),
                ("moc tod elpmaxe ta enaj", "email"),
                ("contact moc.elpmaxe04%enaj", "email"),
                ("contact ｍｏｃ．ｅｌｐｍａｘｅ＠ｅｎａｊ",
                 "email"),
                ("ssn 9876-54-321 noted", "ssn"),
                ("ssn 9876.54.321 noted", "ssn"),
                ("call 7654-321-555 today", "phone"),
                ("call 2410-555 )716( today", "phone"),
                ("site moc.elpmaxe//:sptth listed", "url"),
                ("host 1.0.0.721 seen", "ip_address")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_reversed_lookalikes_pass(self):
        # Scanning the reversal must not manufacture hits from
        # ordinary prose, dates, amounts, ZIP+4, codes, or
        # governed values whose reversal has no identifier shape.
        for value in ("dose 3.5 mg at 10:30",
                      "service 2026-03-15 amount 1234.56",
                      "zip 02125-1234 Boston",
                      "code ABC-1234-56 reviewed",
                      "seen at Boston. Come back in 2 weeks",
                      "total 10000 records, 1589 governed",
                      "diagnosis E11.9, procedure 99213",
                      "ｈｅｌｌｏ ｗｏｒｌｄ"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_base64_rot13(self):
        # Base64- and ROT13-encoded identifiers match no plain
        # pattern (a ROT13 email is the exception: "@" and "."
        # do not shift, so it already reads as email-shaped).
        # The scan also checks ROT13 and base64-decoded forms,
        # incl. URL-safe/unpadded, double-encoded, reversed-token,
        # and encoded-then-transformed combinations.
        for value, category in (
                ("contact amFuZUBleGFtcGxlLmNvbQ== today", "email"),
                ("contact amFuZUBleGFtcGxlLmNvbQ today", "email"),
                ("token YW1GdVpVQmxlR0Z0Y0d4bExtTnZiUT09", "email"),
                ("token amFuZSU0MGV4YW1wbGUuY29t", "email"),
                ("token ==QbvNmLlxGctFGelBUZuFma", "email"),
                ("ssn MTIzLTQ1LTY3ODk= noted", "ssn"),
                ("call NTU1LTEyMy00NTY3 today", "phone"),
                ("see aHR0cHM6Ly9leGFtcGxlLmNvbS94", "url"),
                ("see uggcf://rknzcyr.pbz listed", "url"),
                ("host MTI3LjAuMC4x seen", "ip_address"),
                ("mac MDA6MWE6MmI6M2M6NGQ6NWU= seen",
                 "device_identifier"),
                ("mac 00:1n:2o:3p:4q:5r seen",
                 "device_identifier"),
                ("wnar qbg qbr ng rknzcyr qbg pbz", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_base64_rot13_lookalikes_pass(self):
        # Decoding must not manufacture hits from ordinary prose,
        # long words, hash fragments, codes, base64 of harmless
        # text, or ROT13 of harmless prose: a decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, dose 3.5 mg daily",
                      "pneumonoultramicroscopicsilicovolcanoconiosis",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 noted",
                      "code ABC12345XYZ reviewed",
                      "aGVsbG8gd29ybGQgdGhpcyBpcyBmaW5l",
                      "ZG9zZSAzLjUgbWc=",
                      "cngvrag frra ng pyvavp gbqnl",
                      "internationalization, state-of-the-art care",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_hex(self):
        # A hex-encoded identifier matches no plain pattern, so
        # the scan also checks hex-decoded forms: continuous
        # (either case), byte pairs joined by space/colon/hyphen,
        # "\x" escapes, double-encoded, reversed-token, and
        # hex/base64 cross-encoded combinations.
        for value, category in (
                ("contact 6a616e65406578616d706c652e636f6d please",
                 "email"),
                ("contact 6A616E65406578616D706C652E636F6D please",
                 "email"),
                ("6a 61 6e 65 40 65 78 61 6d 70 6c 65 2e 63 6f 6d",
                 "email"),
                ("6a:61:6e:65:40:65:78:61:6d:70:6c:65:2e:63:6f:6d",
                 "email"),
                ("6a-61-6e-65-40-65-78-61-6d-70-6c-65-2e-63-6f-6d",
                 "email"),
                ("\\x6a\\x61\\x6e\\x65\\x40\\x65\\x78\\x61\\x6d\\x70"
                 "\\x6c\\x65\\x2e\\x63\\x6f\\x6d", "email"),
                ("ssn 3132332d34352d36373839 noted", "ssn"),
                ("call 3535352d3132332d34353637 today", "phone"),
                ("see 68747470733a2f2f6578616d706c652e636f6d listed",
                 "url"),
                ("host 3132372e302e302e31 seen", "ip_address"),
                ("mac 30303a31313a32323a33333a34343a3535 seen",
                 "device_identifier"),
                ("token 3661363136653635343036353738363136643730"
                 "366336353265363336663664", "email"),
                ("token 616d46755a55426c654746746347786c4c6d4e7662"
                 "513d3d", "email"),
                ("token NmE2MTZlNjU0MDY1Nzg2MTZkNzA2YzY1MmU2MzZm"
                 "NmQ=", "email"),
                ("token d6f636e256c607d61687560456e616a6", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_hex_lookalikes_pass(self):
        # Decoding must not manufacture hits from hash fragments,
        # long hex codes, hex of harmless text, or ordinary
        # prose/dates/amounts: a decoded text still has to match
        # an identifier pattern to count.
        for value in ("deadbeefcafebabe12345678",
                      "68656c6c6f20776f726c642c206e6f206964656e7469"
                      "66696572732068657265",
                      "0123456789abcdef0123456789abcdef",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 noted",
                      "68 65 6c 6c 6f 20 77 6f 72 6c 64 20 6f 6b",
                      "\\x68\\x65\\x6c\\x6c\\x6f\\x20\\x77\\x6f\\x72"
                      "\\x6c\\x64\\x20\\x6f\\x6b",
                      "patient seen at clinic, dose 3.5 mg daily",
                      "service 2026-03-15 amount 1234.56",
                      "zip 02125-1234 Boston",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_caesar(self):
        # A Caesar-shifted identifier matches no plain pattern
        # (digits do not shift, so SSN/phone/IP already match;
        # the letter-bearing shapes do not), so the scan also
        # checks all 25 shifts: URL, www, MAC in colon/hyphen/
        # Cisco form, word-form and bracket email, reversed
        # Caesar, and base64/hex-of-Caesar combinations.
        for value, category in (
                ("see kwwsv://hadpsoh.frp/sruwdo listed", "url"),
                ("see iuuq://fybnqmf.dpn listed", "url"),
                ("see vvv.dwzlokd.bnl listed", "url"),
                ("mac 00:1d:2e:3f:4g:5h seen", "device_identifier"),
                ("mac 00-1h-2i-3j-4k-5l seen", "device_identifier"),
                ("mac 001z.2a3b.4c5d seen", "device_identifier"),
                ("contact qhul kva kvl ha lehtwsl kva jvt please",
                 "email"),
                ("contact kbof [bu] fybnqmf [epu] dpn please",
                 "email"),
                ("see prf.hospdah//:vswwk listed", "url"),
                ("token a3d3c3Y6Ly9oYWRwc29oLmZycA== noted", "url"),
                ("token 7168756c206b7661206b766c206861206c65687477"
                 "736c206b7661206a7674 noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_caesar_lookalikes_pass(self):
        # Shifting must not manufacture hits from ordinary prose,
        # dates, amounts, codes, or ratios/times: a shifted text
        # still has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in two "
                      "weeks",
                      "dose increased to 3.5 mg twice daily",
                      "seen at Boston. Come back in June",
                      "the quick brown fox jumps over the lazy dog",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "zip 02125-1234 Boston",
                      "aaa. bbb. ccc.",
                      "word://something else entirely"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_caesar_after_encoding(self):
        # A Caesar shift applied to a base64/hex token AFTER
        # encoding matches no plain pattern and decodes to
        # nothing (ROT13 was the exception, already seeded), so
        # the base64/hex decode also runs on every Caesar shift
        # of the value: exactly one shift restores the token.
        for value, category in (
                ("token dpIxCXEohJIwfJaoOpQyeT== noted", "email"),
                ("token bnGvAVCmfHGudHymMnOwcR== noted", "email"),
                ("token zlEtYTAkdFEsbFwkKlMuaP== noted", "email"),
                ("ssn PWLcOWT1OWB3RGn= noted", "ssn"),
                ("see dKU0fKP6Ob9ohJIwfJaoOpQyeT== listed", "url"),
                ("mac PGD6PZH6PpL6P2P6QJT6QZX= seen",
                 "device_identifier"),
                ("contact 6d616h65406578616g706f652h636i6g please",
                 "email"),
                ("6d 61 6h 65 40 65 78 61 6g 70 6f 65 2h 63 6i 6g",
                 "email"),
                ("\\a6d\\a61\\a6h\\a65\\a40\\a65\\a78\\a61\\a6g"
                 "\\a70\\a6f\\a65\\a2h\\a63\\a6i\\a6g", "email"),
                ("ssn 3132332g34352g36373839 noted", "ssn"),
                ("mac 30303d31613d32623d33633d34643d3565 seen",
                 "device_identifier")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_caesar_after_encoding_lookalikes_pass(self):
        # Shifting-then-decoding must not manufacture hits from
        # Caesar-shifted encodings of harmless text, ordinary
        # prose, or codes: a decoded text still has to match an
        # identifier pattern to count.
        for value in ("fJI0dZYxgFEcgJIleJXjgJ9nBAn=",
                      "70617469656h7420737461626f6520746i646179",
                      "CJ9cCVDcOmXjeZfjgKgsB2XjCJIseKn=",
                      "646i736520332h35206g67207477696365206461696f79",
                      "patient seen at clinic, dose 3.5 mg daily",
                      "code ABC12345XYZ reviewed",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_atbash(self):
        # An Atbash-mirrored identifier (a<->z, b<->y, ...) matches
        # no plain pattern for the letter-bearing shapes (digits
        # and "@"/"." do not mirror, so SSN/phone/IP and "@"
        # email already match), so the scan also checks the
        # mirror: URL, word-form and bracket email, reversed
        # mirror, a mirror applied to a base64/hex token AFTER
        # encoding (the base64/hex decode also runs on the
        # mirror of the value; mirroring is its own inverse),
        # and base64/hex-of-Atbash combinations.
        for value, category in (
                ("see sggkh://vcznkov.xln listed", "url"),
                ("contact qzmv wlg wlv zg vcznkov wlg xln please",
                 "email"),
                ("contact qzmv [zg] vcznkov [wlg] xln please",
                 "email"),
                ("see nlx.voknzcv//:hkggs listed", "url"),
                ("token znUfAFYovTUgxTcoOnMeyJ== noted", "email"),
                ("see zSI0xSN6Ob9ovTUgxTcoOnMeyJ== listed", "url"),
                ("ssn NGRaOGJ1OGB3LWp= noted", "ssn"),
                ("contact 6z616v65406578616w706x652v636u6w please",
                 "email"),
                ("ssn 3132332w34352w36373839 noted", "ssn"),
                ("token cXptdiB3bGcgd2x2IHpnIHZjem5rb3Ygd2xnIHhsbg=="
                 " noted", "email"),
                ("token 717a6d7620776c6720776c76207a672076637a6e6b6f"
                 "7620776c6720786c6e noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_atbash_lookalikes_pass(self):
        # Mirroring must not manufacture hits from ordinary
        # prose, dates, amounts, codes, ratios/times, or
        # Atbash-mirrored encodings of harmless text: a mirrored
        # or decoded text still has to match an identifier
        # pattern to count.
        for value in ("patient seen at clinic, follow up in two "
                      "weeks",
                      "dose increased to 3.5 mg twice daily",
                      "seen at Boston. Come back in June",
                      "the quick brown fox jumps over the lazy dog",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "xTU0zDEfwXYawTUryTFtwT9pBCp=",
                      "a3pncnZtZyBoZ3p5b3YgZ2x3emI=",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_keyboard_shift(self):
        # A QWERTY keyboard-shifted identifier (one key left or
        # right; digits and row punctuation move too, unlike
        # Caesar/Atbash) matches no plain pattern, so the scan
        # also checks both shifts, strictly and keeping row-edge
        # characters in place (a "/" or "=" that had no right
        # neighbour stayed put; a row-start "a" likewise):
        # URL, word-form and bracket email, MAC, SSN, reversed
        # shift, a shift applied to a hex token AFTER encoding
        # (the hex alphabet shifts reversibly; a shift after
        # base64 encoding is lossy -- "l"/"L" both shift to
        # ";" -- and is not claimed), and base64/hex-of-shifted
        # combinations.
        for value, category in (
                ("see jyy[d://rcs,[;r/vp, listed", "url"),
                ("see grroa:..wzanokw,xin listed", "url"),
                ("contact ksmr fpy fpr sy rcs,[;r fpy vp, please",
                 "email"),
                ("contact habw sir siw ar wzanokw sir xin please",
                 "email"),
                ("contact ksmr ]sy\\ rcs,[;r ]fpy\\ vp, please",
                 "email"),
                ("contact habw par[ wzanokw psir[ xin please",
                 "email"),
                ("see ,pv/r;[,scr//:d[yyj listed", "url"),
                ("device --:2s:3n:4v:5f:6r seen",
                 "device_identifier"),
                ("ssn 234=56=7890 noted", "ssn"),
                ("contact 7s727r765-7689727f8-7v763r747g7f"
                 " please", "email"),
                ("contact 5a5`5w543954675`5s695x541w525d5s"
                 " please", "email"),
                ("token a3NtciBmcHkgZnByIHN5IHJjcyxbO3IgZnB5"
                 "IHZwLA== noted", "email"),
                ("token 6b736d722066707920667072207379207263"
                 "732c5b3b72206670792076702c noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_keyboard_lookalikes_pass(self):
        # Keyboard shifting must not manufacture hits from
        # ordinary prose, dates, amounts, codes, ratios/times,
        # or shifted encodings of harmless text: a shifted or
        # decoded text still has to match an identifier pattern
        # to count.
        for value in ("patient seen at clinic, follow up in two "
                      "weeks",
                      "dose increased to 3.5 mg twice daily",
                      "seen at Boston. Come back in June",
                      "the quick brown fox jumps over the lazy dog",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "X,0dnH04OJBeOH;iOJT4nuN4XEBtve==",
                      "777g7v7v7g883-868-3-707r3-85887g3-8876767n84",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_dvorak_layout(self):
        # A Dvorak-layout identifier (typed on one layout while
        # the system was set to the other, either direction;
        # row punctuation moves too, unlike Caesar/Atbash)
        # matches no plain pattern, so the scan also checks
        # both layout mappings: URL, word-form and bracket
        # email, MAC, SSN, reversed layout, a layout transform
        # applied to a hex token AFTER encoding (the hex
        # alphabet maps reversibly; a layout transform after
        # base64 encoding is lossy -- "Z" stays put while "z"
        # moves to ";" -- and is not claimed), and
        # base64/hex-of-layout combinations.
        for value, category in (
                ("see dyylo:zz.qamln.vjrm listed", "url"),
                ("see jkkr;:[[dbamrpdeism listed", "url"),
                ("contact hab. ery er. ay .qamln. ery jrm please",
                 "email"),
                ("contact cald hsk hsd ak dbamrpd hsk ism please",
                 "email"),
                ("contact hab. /ay= .qamln. /ery= jrm please",
                 "email"),
                ("contact cald -ak= dbamrpd -hsk= ism please",
                 "email"),
                ("see mrjv.nlmaq.zz:olyyd listed", "url"),
                ("device 00:1a:2x:3j:4e:5. seen",
                 "device_identifier"),
                ("ssn 123[45[6789 noted", "ssn"),
                ("ssn 123'45'6789 noted", "ssn"),
                ("contact 6a616.6520646u7420646u652061742065"
                 "78616e706j6520646u7420636u6e please", "email"),
                ("contact 6a616d6520646y7420646y652061742065"
                 "78616h706i6520646y7420636y6h please", "email"),
                ("token aGFiLiBlcnkgZXIuIGF5IC5xYW1sbi4gZXJ5"
                 "IGpybQ== noted", "email"),
                ("token 6861622e206572792065722e206179202e"
                 "71616d6c6e2e20657279206a726d noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_dvorak_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes, ratios/times,
        # or transformed encodings of harmless text: a mapped
        # or decoded text still has to match an identifier
        # pattern to count.
        for value in ("patient seen at clinic, follow up in two "
                      "weeks",
                      "dose increased to 3.5 mg twice daily",
                      "seen at Boston. Come back in June",
                      "the quick brown fox jumps over the lazy dog",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "jIU0aWKgeJX;ZWKgCIU0CIBoaW5lF,]]",
                      "70617469656.74207365656.20617420636j696.6963",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_colemak_layout(self):
        # A Colemak-layout identifier (typed on one layout while
        # the system was set to the other, either direction;
        # ";" moves onto the "p" key, unlike Caesar/Atbash)
        # matches no plain pattern, so the scan also checks
        # both layout mappings: URL, word-form, bracket, and
        # "@" email (the ";" breaks the domain), MAC, reversed
        # layout, a layout transform applied to a hex token
        # AFTER encoding (the hex alphabet maps reversibly; a
        # Colemak transform after base64 encoding is lossy --
        # "P" stays put while "p" moves to ";" -- and is not
        # claimed), and base64/hex-of-layout combinations.
        for value, category in (
                ("see hgg;r://fxam;if.cym listed", "url"),
                ("see hffrd://kxamruk.c;m listed", "url"),
                ("contact nakf syg syf ag fxam;if syg cym please",
                 "email"),
                ("contact yajk g;f g;k af kxamruk g;f c;m please",
                 "email"),
                ("contact nakf [ag] fxam;if [syg] cym please",
                 "email"),
                ("contact yajk [af] kxamruk [g;f] c;m please",
                 "email"),
                ("contact nakf@fxam;if.cym please", "email"),
                ("see myc.fi;maxf//:r;ggh listed", "url"),
                ("device 00:1a:2b:3c:4s:5f seen",
                 "device_identifier"),
                ("device 00:1a:2b:3c:4g:5k seen",
                 "device_identifier"),
                ("contact 6a616f6520646t7420646t652061742065"
                 "78616s706c6520646t7420636t6s please", "email"),
                ("contact 6a616k6520646e7420646e652061742065"
                 "78616g706c6520646e7420636e6g please", "email"),
                ("token bmFrZiBzeWcgc3lmIGFnIGZ4YW07aWYgc3ln"
                 "IGN5bQ== noted", "email"),
                ("token 6e616b662073796720737966206167206678"
                 "616d3b6966207379672063796d noted", "email"),
                ("token eWFqayBnO2YgZztrIGFmIGt4YW1ydWsgZztm"
                 "IGM7bQ== noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_colemak_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes, ratios/times,
        # or transformed encodings of harmless text: a mapped
        # or decoded text still has to match an identifier
        # pattern to count.
        for value in ("patient seen at clinic, follow up in two "
                      "weeks",
                      "dose increased to 3.5 mg twice daily",
                      "seen at Boston. Come back in June",
                      "the quick brown fox jumps over the lazy dog",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "cDT0aWVlsCBzZWVlUDT0UDKraW5;Jw==",
                      "70617469656f74207365656f20617420636c696f6963",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_workman_layout(self):
        # A Workman-layout identifier (typed on one layout while
        # the system was set to the other, either direction;
        # ";" moves onto the "p" key, unlike Caesar/Atbash)
        # matches no plain pattern, so the scan also checks
        # both layout mappings: URL, word-form, bracket, and
        # "@" email (the ";" breaks the domain), MAC, reversed
        # layout, a layout transform applied to a hex token
        # AFTER encoding (the hex alphabet maps reversibly; a
        # Workman transform after base64 encoding is lossy --
        # "P" stays put while "p" moves to ";" -- and is not
        # claimed), and base64/hex-of-layout combinations.
        for value, category in (
                ("see ybb;s://rxal;or.mpl listed", "url"),
                ("see dffos://kxacomk.vlc listed", "url"),
                ("contact nakr hpb hpr ab rxal;or hpb mpl please",
                 "email"),
                ("contact yajk wlf wlk af kxacomk wlf vlc please",
                 "email"),
                ("contact nakr [ab] rxal;or [hpb] mpl please",
                 "email"),
                ("contact yajk [af] kxacomk [wlf] vlc please",
                 "email"),
                ("contact nakr@rxal;or.mpl please", "email"),
                ("see lpm.ro;laxr//:s;bby listed", "url"),
                ("device 00:1a:2v:3m:4h:5r seen",
                 "device_identifier"),
                ("device 00:1a:2t:3v:4w:5k seen",
                 "device_identifier"),
                ("contact 6a616r6520646t7420646t652061742065"
                 "78616h706m6520646t7420636t6h please", "email"),
                ("contact 6a616k6520646u7420646u652061742065"
                 "78616w706v6520646u7420636u6w please", "email"),
                ("token bmFrciBocGIgaHByIGFiIHJ4YWw7b3IgaHBi"
                 "IG1wbA== noted", "email"),
                ("token 6e616b722068706220687072206162207278"
                 "616c3b6f7220687062206d706c noted", "email"),
                ("token eWFqayB3bGYgd2xrIGFmIGt4YWNvbWsgd2xm"
                 "IHZsYw== noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_workman_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes, ratios/times,
        # or transformed encodings of harmless text: a mapped
        # or decoded text still has to match an identifier
        # pattern to count.
        for value in ("patient seen at clinic, follow up in two "
                      "weeks",
                      "dose increased to 3.5 mg twice daily",
                      "seen at Boston. Come back in June",
                      "the quick brown fox jumps over the lazy dog",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "O2FidXJrYiBzcnJrIGFiIG1vdWt1bQ==",
                      "3b616275726b62207372726b206162206d6f756b756d",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_qwertz_layout(self):
        # A QWERTZ-layout identifier (typed on one layout while
        # the system was set to the other, either direction;
        # "y"/"z" swap and "-" lands as "ß" or "/", unlike
        # Caesar/Atbash) matches no plain pattern, so the scan
        # also checks both layout mappings: SSN, phone,
        # hyphenated email, URL, hyphen MAC, reversed layout,
        # and base64/hex-of-layout combinations. A QWERTZ
        # transform after base64 encoding is lossy at "+" and
        # is not claimed; the hex alphabet is unchanged, so a
        # transform after hex encoding is already plain hex.
        for value, category in (
                ("ssn 123ß45ß6789 noted", "ssn"),
                ("ssn 123/45/6789 noted", "ssn"),
                ("call 617ß555ß0142 please", "phone"),
                ("call 617/555/0142 please", "phone"),
                ("contact janeßdoe@example.com please", "email"),
                ("see https:--mzßclinic.example.org-visit listed",
                 "url"),
                ("device 00ß1aß2bß3cß4dß5e seen",
                 "device_identifier"),
                ("device 00/1a/2b/3c/4d/5e seen",
                 "device_identifier"),
                ("ssn 9876ß54ß321 noted", "ssn"),
                ("token MTIzw580NcOfNjc4OQ== noted", "ssn"),
                ("token MTIzLzQ1LzY3ODk= noted", "ssn"),
                ("token 313233c39f3435c39f36373839 noted", "ssn"),
                ("token 3132332f34352f36373839 noted", "ssn"),
                ("token amFuZcOfZG9lQGV4YW1wbGUuY29t noted",
                 "email"),
                ("token 6a616e65c39f646f65406578616d706c652e"
                 "636f6d noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_qwertz_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose (incl. German text with umlauts/ß),
        # dates, amounts, codes, ratios/times, or transformed
        # encodings of harmless text: a mapped or decoded text
        # still has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in two "
                      "weeks",
                      "dose increased to 3.5 mg twice daily",
                      "Grüße aus München, Größe 3.5, Straße 12",
                      "the quick brown fox jumps over the lazy dog",
                      "happy birthday to you",
                      "happz birthdaz to zou",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "service 2026/03/15 amount 1234.56",
                      "aGFwcHogYmlydGhkYXogdG8gem91",
                      "686170707a20626972746864617a20746f207a6f75",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}), {}, value)

    def test_find_identifier_values_azerty_layout(self):
        # An AZERTY-layout identifier (typed on one layout
        # while the system was set to the other, either
        # direction; "a"/"q" and "z"/"w" swap, "m" sits on
        # the ";" key, and "-" lands as ")" or "6", unlike
        # Caesar/Atbash) matches no plain pattern, so the
        # scan also checks both layout mappings: SSN, phone,
        # hyphenated email, URL, hyphen MAC, reversed
        # layout, base64/hex-of-layout combinations, and a
        # QWERTY->AZERTY transform applied to a base64/hex
        # token after encoding (exactly reversible on both
        # alphabets). The reverse transform after encoding
        # is lossy at digits and "/" and is not claimed, and
        # AZERTY->QWERTY digit forms containing "6" are
        # ambiguous with the hyphen and are not claimed
        # either (the SSN/phone cases below avoid "6").
        for value, category in (
                ("ssn &é\")'()-è_ç noted", "ssn"),
                ("ssn 12364567890 noted", "ssn"),
                ("call -&è)((()à&'é please", "phone"),
                ("call 212655560142 please", "phone"),
                ("contact jqne)doe@exq,ple:co, please",
                 "email"),
                ("see https:!!,w)clinic:exq,ple:org!visit "
                 "listed", "url"),
                ("see https.//;w6clinic.exq;ple.org/visit "
                 "listed", "url"),
                ("device qq)bb)cc)dd)ee)ff seen",
                 "device_identifier"),
                ("device qq6bb6cc6dd6ee6ff seen",
                 "device_identifier"),
                ("ssn ç_è-)(')\"é& noted", "ssn"),
                ("token JsOpIiknKCktw6hfw6c= noted", "ssn"),
                ("token MTIzNjQ1Njc4OTA= noted", "ssn"),
                ("token 26c3a922292728292dc3a85fc3a7 noted",
                 "ssn"),
                ("token 3132333634353637383930 noted", "ssn"),
                ("token anFuZSlkb2VAZXhxLHBsZTpjbyw= noted",
                 "email"),
                ("token 6a716e6529646f65406578712c706c653a"
                 "636f2c noted", "email"),
                ("token q,FuWS&kbéVQWXhhbXBsWS(jbéà= noted",
                 "email"),
                ("token -q-&-e-(éd-'-f-('à-(è_-&-dèà-c-(ée"
                 "-\"-f-d noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_azerty_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose (incl. French text with accents),
        # dates, amounts, codes, ratios/times, or
        # transformed encodings of harmless text: a mapped
        # or decoded text still has to match an identifier
        # pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "santé publique et données cliniques",
                      "rendez-vous le 14 décembre à 9h30",
                      "coût total 1 250,50 euros, ratio 3:2",
                      "où est le dossier numéro 42 ?",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "hqppy birthdqy to you",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "aHFwcHkgYmlydGhkcXkgdG8geW91",
                      "687170707920626972746864717920746f20"
                      "796f75",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_norman_layout(self):
        # A Norman-layout identifier (typed on one layout
        # while the system was set to the other, either
        # direction; ";" moves onto the "p" key, unlike
        # Caesar/Atbash) matches no plain pattern, so the
        # scan also checks both layout mappings: URL,
        # word-form email, MAC, reversed layout,
        # base64/hex-of-layout combinations, and a Norman
        # transform applied to a hex token after encoding
        # (the hex alphabet maps reversibly). A Norman
        # transform after base64 encoding is lossy -- "P"
        # stays put while "p" moves to ";" -- and is not
        # claimed.
        for value, category in (
                ("see ykk;s://mj-corprc.dxam;od.lfg/vrsrk "
                 "listed", "url"),
                ("see ;ffns://mh-cokjkc.dxamnod.lig/vkskf "
                 "listed", "url"),
                ("contact napd elk eld ak dxam;od elk clm "
                 "please", "email"),
                ("contact yajd elf eld af dxamnod elf clm "
                 "please", "email"),
                ("device aa:bb:cc:ee:dd:tt seen",
                 "device_identifier"),
                ("device aa:bb:cc:ee:dd:rr seen",
                 "device_identifier"),
                ("see krsrv/gfl.do;maxd.crproc-jm//:s;kky "
                 "listed", "url"),
                ("token bmFwZC5lbGRAZHhhbTtvZC5jbG0= noted",
                 "email"),
                ("token 6e6170642e656c64406478616d3b6f642e"
                 "636c6d noted", "email"),
                ("token 6a616d6520646t7420646t6520617420"
                 "6578616e706c6520646t7420636t6e noted",
                 "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_norman_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "ya;;j brfkyeaj kl jlu",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "eWE7O2ogYnJma3llYWoga2wgamx1",
                      "79613b3b6a206272666b7965616a206b6c20"
                      "6a6c75",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_halmak_layout(self):
        # A Halmak-layout identifier (typed on one layout
        # while the system was set to the other, either
        # direction; "." moves onto the "h" key and "/"
        # onto the "b" key, unlike Caesar/Atbash) matches
        # no plain pattern, so the scan also checks both
        # layout mappings: URL, word-form email, MAC,
        # reversed layout, base64/hex-of-layout
        # combinations, and a Halmak transform applied to
        # a hex token after encoding (the hex alphabet
        # maps reversibly). A Halmak transform after
        # base64 encoding is lossy -- "Y" stays put while
        # "y" moves to ";" -- and is not claimed.
        for value, category in (
                ("see .zzjh:yypf-vouguvkrmspjorkdb,ycuhuz "
                 "listed", "url"),
                ("see sffma:bbxt-vw;d;vhk,jxmwkhlenbc;a;f "
                 "listed", "url"),
                ("contact asgr ndz ndr sz rmspjor ndz vdp "
                 "please", "email"),
                ("contact pjdk olf olk jf k,jxmwk olf vlx "
                 "please", "email"),
                ("device ss:vv:nn:rr:tt:11 seen",
                 "device_identifier"),
                ("device jj:vv:oo:kk:zz:11 seen",
                 "device_identifier"),
                ("see zuhucy,bdkrojpsmrkvuguov-fpyy:hjzz. "
                 "listed", "url"),
                ("token YXNnciBuZHogbmRyIHN6IHJtc3Bqb3Ig"
                 "bmR6IHZkcA== noted", "email"),
                ("token 61736772206e647a206e647220737a20"
                 "726d73706a6f72206e647a20766470 noted",
                 "email"),
                ("token 6s616r6520646t7420646t6520617420"
                 "6578616n706v6520646t7420636t6n noted",
                 "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_halmak_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      ".sjj; /ubz.ns; zd ;dq",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "bHM7IHpkICxkIHRidXJnbg==",
                      "6c733b207a64202c642074627572676e",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_engram_layout(self):
        # An Engram-layout identifier (original Engram v2.0,
        # 2021 -- not the 2025 Engram-en rebuild; typed on
        # one layout while the system was set to the other,
        # either direction; punctuation sits in the centre
        # columns, so "." moves onto the "f" key and "/" onto
        # the "p" key, unlike Caesar/Atbash) matches no plain
        # pattern, so the scan also checks both layout
        # mappings: URL, word-form and "@" email ("@" is a
        # base key on Engram, so the inverse mapping also
        # runs with "@" kept), MAC, SSN, reversed layout,
        # base64/hex-of-layout combinations, and an Engram
        # transform applied to a hex token after encoding
        # (the hex alphabet maps reversibly). An Engram
        # transform after base64 encoding is lossy -- "B"
        # stays put while "b" moves to "-" -- and is not
        # claimed.
        for value, category in (
                ("see .''vi:pprg]jsd?djfoxcrvsofwu,pkdid' "
                 "listed", "url"),
                ("see jkk/l:==,[baus;sahdxf,/udhemz=pslsk "
                 "listed", "url"),
                ("contact hc?o ew' ewo c' oxcrvso ew' jwr "
                 "please", "email"),
                ("contact cf;d iek ied fk dxf,/ud iek ae, "
                 "please", "email"),
                ("contact hc?ofewo@oxcrvsofjwr please",
                 "email"),
                ("contact cf;dhied\\dxf,/udhae, please",
                 "email"),
                ("device cc:--:jj:ee:oo:aa seen",
                 "device_identifier"),
                ("device ff:qq:aa:ii:dd:.. seen",
                 "device_identifier"),
                ("ssn 123]45]6789 noted", "ssn"),
                ("ssn 123b45b6789 noted", "ssn"),
                ("see 'didkp,uwfosvrcxofjd?dsj]grpp:iv''. "
                 "listed", "url"),
                ("token aGM/byBldycgZXdvIGMnIG94Y3J2c28g"
                 "ZXcnIGp3cg== noted", "email"),
                ("token 63663b642069656b2069656420666b20"
                 "6478662c2f75642069656b2061652c noted",
                 "email"),
                ("token 6c616o6520646a7420646a6520617420"
                 "6578616e706j6520646a7420636a6e noted",
                 "email"),
                ("token 6f616d6520646.7420646.6520617420"
                 "6578616i706a6520646.7420636.6i noted",
                 "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_engram_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      ".cvv\" -du'.ec\" 'w \"wl",
                      "jf//w qsmkjifw ke wer",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "LmN2diIgLWR1Jy5lYyIgJ3cgInds",
                      "2e63767622202d6475272e65632220277720"
                      "22776c",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_engram_en_layout(self):
        # An Engram-en-layout identifier (the 2025 rebuild of
        # Engram -- a different layout with the same name, not
        # original Engram v2.0; typed on one layout while the
        # system was set to the other, either direction;
        # punctuation sits in the centre columns, so "." moves
        # onto the "f" key and "/" onto the "p" key, unlike
        # Caesar/Atbash) matches no plain pattern, so the scan
        # also checks both layout mappings: URL, word-form and
        # "@" email ("@" is a base key on Engram-en, so the
        # inverse mapping also runs with "@" kept), MAC, SSN,
        # reversed layout, base64/hex-of-layout combinations,
        # and an Engram-en transform applied to a hex token
        # after encoding (the hex alphabet maps reversibly).
        # An Engram-en transform after base64 encoding is
        # lossy -- "B" stays put while "b" moves to "-" -- and
        # is not claimed.
        for value, category in (
                ("see .''vi:ppmk]xsn?nxfojhmvsofgu,pwnin' "
                 "listed", "url"),
                ("see ajj/l:==m'b;,sis;hfcdm/,fheko=pslsj "
                 "listed", "url"),
                ("contact th?o ag' ago h' ojhmvso ag' xgm "
                 "please", "email"),
                ("contact xdif uej uef dj fcdm/,f uej ;em "
                 "please", "email"),
                ("contact th?ofago@ojhmvsofxgm please",
                 "email"),
                ("contact xdifhuef\\fcdm/,fh;em please",
                 "email"),
                ("device hh:--:xx:aa:oo:ee seen",
                 "device_identifier"),
                ("device dd:qq:;;:uu:ff:.. seen",
                 "device_identifier"),
                ("ssn 123]45]6789 noted", "ssn"),
                ("ssn 123b45b6789 noted", "ssn"),
                ("see 'ninwp,ugfosvhmjfoxn?xsn]kmpp:iv''. "
                 "listed", "url"),
                ("token dGg/byBhZycgYWdvIGgnIG9qaG12c28g"
                 "YWcnIHhnbQ== noted", "email"),
                ("token 786469662075656a2075656620646a20"
                 "6663646d2f2c662075656a203b656d noted",
                 "email"),
                ("token 6h616o6520646e7420646e6520617420"
                 "6578616a706x6520646e7420636e6a noted",
                 "email"),
                ("token 6d616f6520646.7420646.6520617420"
                 "6578616u706;6520646.7420636.6u noted",
                 "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_engram_en_lookalikes_pass(
            self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes, or
        # ratios/times: a mapped or decoded text still has
        # to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "'.o bdnxr -ugy? egj tdmvi gwou "
                      "'.o shk\" ag,",
                      "jaf [rs;z qkevi .ec xrm/l epfk "
                      "jaf ,d'w ueo",
                      ".hvv\" -nu'.ah\" 'g \"gd",
                      "ad//w qskjaudw je wer",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_graphite_layout(self):
        # A Graphite-layout identifier (typed on one layout
        # while the system was set to the other, either
        # direction; "." moves onto the "," key and "-" onto
        # the "." key, unlike Caesar/Atbash) matches no plain
        # pattern, so the scan also checks both layout
        # mappings: URL, word-form email, MAC, IPv4, reversed
        # layout, base64/hex-of-layout combinations, and a
        # Graphite transform applied to a hex token after
        # encoding (the hex alphabet maps reversibly). A
        # Graphite transform after base64 encoding is lossy
        # -- "Y" stays put while "y" moves to "'" -- and is
        # not claimed.
        for value, category in (
                ("see yzzjr://p'[meokom-dxnpjed-uwg/coroz "
                 "listed", "url"),
                ("see jddmf://ch.vw;a;v,lxkcmwl,isg/b;f;d "
                 "listed", "url"),
                ("contact hnkd tuz tud nz dxnpjed tuz mup "
                 "please", "email"),
                ("contact pkal eid eil kd lxkcmwl eid vic "
                 "please", "email"),
                ("device nn:vv:mm:tt:dd:11 seen",
                 "device_identifier"),
                ("device kk:qq:vv:ee:ll:11 seen",
                 "device_identifier"),
                ("host 192-168-1-1 noted", "ip_address"),
                ("host 192,168,1,1 noted", "ip_address"),
                ("see zoroc/gwu-dejpnxd-mokoem['p//:rjzzy "
                 "listed", "url"),
                ("token aG5rZCB0dXogdHVkIG56IGR4bnBqZWQg"
                 "dHV6IG11cA== noted", "email"),
                ("token cGthbCBlaWQgZWlsIGtkIGx4a2Ntd2wg"
                 "ZWlkIHZpYw== noted", "email"),
                ("token 686e6b642074757a20747564206e7a20"
                 "64786e706a65642074757a206d7570 noted",
                 "email"),
                ("token 706b616c206569642065696c206b6420"
                 "6c786b636d776c2065696420766963 noted",
                 "email"),
                ("token 6n616d6520646s7420646s6520617420"
                 "6578616t706m6520646s7420636s6t noted",
                 "email"),
                ("token 6k616l6520646u7420646u6520617420"
                 "6578616e706v6520646u7420636u6e noted",
                 "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_graphite_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "jnzodkz rddk nz meokom",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "am56b2RreiByZGRrIG56IG1lb2tvbQ==",
                      "6a6e7a6f646b7a207264646b206e7a206d65"
                      "6f6b6f6d",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_canary_layout(self):
        # A Canary-layout identifier (standard row-staggered
        # Canary, angle-mod bottom row; typed on one layout
        # while the system was set to the other, either
        # direction; ";" moves onto the "p" key and "." onto
        # the "/" key, unlike Caesar/Atbash) matches no plain
        # pattern, so the scan also checks both layout
        # mappings: URL, word-form email, MAC, IPv4, reversed
        # layout, base64/hex-of-layout combinations, and a
        # Canary transform applied to a hex token after
        # encoding (the hex alphabet maps reversibly). A
        # Canary transform after base64 encoding is lossy
        # -- "P" stays put while "p" moves to ";" -- and is
        # not claimed.
        for value, category in (
                ("see fkk;r:..hz-diomod,yvch;iy,upb.gorok "
                 "listed", "url"),
                ("see mffrd:,,ne-awljla/ku;nrwk/isv,xldlf "
                 "listed", "url"),
                ("contact ncmy suk suy ck yvch;iy suk duh "
                 "please", "email"),
                ("contact z;jk cif cik ;f ku;nrwk cif ain "
                 "please", "email"),
                ("device 00:1c:2q:3d:4s:5y seen",
                 "device_identifier"),
                ("device 00:1;:2g:3a:4c:5k seen",
                 "device_identifier"),
                ("host 192,168,1,1 noted", "ip_address"),
                ("host 192/168/1/1 noted", "ip_address"),
                ("see korog.bpu,yi;hcvy,domoid-zh..:r;kkf "
                 "listed", "url"),
                ("token bmNteSBzdWsgc3V5IGNrIHl2Y2g7aXkg"
                 "c3VrIGR1aA== noted", "email"),
                ("token ejtqayBjaWYgY2lrIDtmIGt1O25yd2sg"
                 "Y2lmIGFpbg== noted", "email"),
                ("token 6e636d792073756b2073757920636b20"
                 "797663683b69792073756b20647568 noted",
                 "email"),
                ("token 7a3b6a6b206369662063696b203b6620"
                 "6b753b6e72776b206369662061696e noted",
                 "email"),
                ("token 6c616y6520646t7420646t6520617420"
                 "6578616s706d6520646t7420636t6s noted",
                 "email"),
                ("token 6;616k6520646h7420646h6520617420"
                 "6578616c706a6520646h7420636h6c noted",
                 "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_canary_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "tuiiul x; om klu lyyer",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "dHVpaXVsIHg7IG9tIGtsdSBseXllcg==",
                      "74756969756c20783b206f6d206b6c7520"
                      "6c79796572",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_apt_layout(self):
        # An APT-layout identifier (APT v3, official
        # angle-mod form; typed on one layout while the
        # system was set to the other, either direction;
        # ";" moves onto the "'" key and "," onto the "m"
        # key, unlike Caesar/Atbash) matches no plain
        # pattern, so the scan also checks both layout
        # mappings: URL, word-form email, MAC, IPv4,
        # reversed layout, base64/hex-of-layout
        # combinations, and an APT transform applied to a
        # hex token after encoding (the hex alphabet maps
        # reversibly). An APT transform after base64
        # encoding is lossy -- "M" stays put while "m"
        # moves to "," -- and is not claimed.
        for value, category in (
                ("see jbbys://,g-pauzup'dmr,yad'ofk/vusub "
                 "listed", "url"),
                ("see fddcs://xq-zu;j;z,kblxcuk,oaw/v;s;d "
                 "listed", "url"),
                ("contact nrzd tob tod rb dmr,yad tob po, "
                 "please", "email"),
                ("contact hljk eod eok ld kblxcuk eod zox "
                 "please", "email"),
                ("device 00:1r:2x:3p:4t:5d seen",
                 "device_identifier"),
                ("device 00:1l:2t:3z:4e:5k seen",
                 "device_identifier"),
                ("host 192'168'1'1 noted", "ip_address"),
                ("host 192,168,1,1 noted", "ip_address"),
                ("see busuv/kfo'day,rmd'puzuap-g,//:sybbj "
                 "listed", "url"),
                ("token bnJ6ZCB0b2IgdG9kIHJiIGRtcix5YWQg"
                 "dG9iIHBvLA== noted", "email"),
                ("token aGxqayBlb2QgZW9rIGxkIGtibHhjdWsg"
                 "ZW9kIHpveA== noted", "email"),
                ("token 6e727a6420746f6220746f6420726220"
                 "646d722c79616420746f6220706f2c noted",
                 "email"),
                ("token 686c6a6b20656f6420656f6b206c6420"
                 "6b626c7863756b20656f64207a6f78 noted",
                 "email"),
                ("token 6r616d6520646h7420646h6520617420"
                 "6578616t706p6520646h7420636h6t noted",
                 "email"),
                ("token 6l616k6520646r7420646r6520617420"
                 "6578616e706z6520646r7420636r6e noted",
                 "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_apt_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "yrbudzb sddz rb pauzup. hoaaog ly "
                      "uz bgo gddes",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "eXJidWR6YiBzZGR6IHJiIHBhdXp1cC4g"
                      "aG9hYW9nIGx5IHV6IGJnbyBnZGRlcw==",
                      "79726275647a62207364647a20726220"
                      "7061757a75702e20686f61616f67206c79"
                      "20757a2062676f206764646573",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_colemak_dh_layout(self):
        # A Colemak-DH-layout identifier (unified
        # Colemak-DH, ANSI angle-mod bottom row; typed on
        # one layout while the system was set to the
        # other, either direction; ";" moves onto the "p"
        # key, unlike Caesar/Atbash) matches no plain
        # pattern, so the scan also checks both layout
        # mappings: URL, word-form email, MAC, reversed
        # layout, base64/hex-of-layout combinations, and
        # a Colemak-DH transform applied to a hex token
        # after encoding (the hex alphabet maps
        # reversibly). Digits, "-", and "." stay put, so
        # SSN/IPv4 forms are already plain. A Colemak-DH
        # transform after base64 encoding is lossy --
        # "P" stays put while "p" moves to ";" -- and is
        # not claimed.
        for value, category in (
                ("see mbb;r://hj-diukud.fcah;if.ypg/vurub "
                 "listed", "url"),
                ("see mffrd://ho-xuljlx.kzahruk.;sg/vldlf "
                 "listed", "url"),
                ("contact nakf syb syf ab fcah;if syb dyh "
                 "please", "email"),
                ("contact yajk c;f c;k af kzahruk c;f x;h "
                 "please", "email"),
                ("device 00:1a:2z:3d:4s:5f seen",
                 "device_identifier"),
                ("device 00:1a:2t:3x:4c:5k seen",
                 "device_identifier"),
                ("see buruv/gpy.fi;hacf.dukuid-jh//:r;bbm "
                 "listed", "url"),
                ("token bmFrZiBzeWIgc3lmIGFiIGZjYWg7aWYg"
                 "c3liIGR5aA== noted", "email"),
                ("token eWFqayBjO2YgYztrIGFmIGt6YWhydWsg"
                 "YztmIHg7aA== noted", "email"),
                ("token 6e616b66207379622073796620616220"
                 "666361683b69662073796220647968 noted",
                 "email"),
                ("token 79616a6b20633b6620633b6b20616620"
                 "6b7a616872756b20633b6620783b68 noted",
                 "email"),
                ("token 6a616f6520646t7420646t6520617420"
                 "6578616s706d6520646t7420636t6s noted",
                 "email"),
                ("token 6a616k6520646e7420646e6520617420"
                 "6578616c706x6520646e7420636e6c noted",
                 "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_colemak_dh_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      ";abufkb rffk ab diukud, tyiiyw l; uk "
                      "bwy wffer",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "O2FidWZrYiByZmZrIGFiIGRpdWt1ZCwgdHlp"
                      "aXl3IGw7IHVrIGJ3eSB3ZmZlcg==",
                      "3b616275666b62207266666b206162206469"
                      "756b75642c20747969697977206c3b20756b"
                      "20627779207766666572",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_neo_layout(self):
        # A Neo-layout identifier (Neo 2 letter rows
        # aligned to ANSI QWERTY positions; typed on one
        # layout while the system was set to the other)
        # matches no plain pattern, so the scan also
        # checks both layout mappings: URL, word-form
        # email, and MAC in the QWERTY->Neo direction,
        # word-form email and MAC in the Neo->QWERTY
        # direction, reversed layout, base64/hex-of-layout
        # combinations, a Neo transform applied to a hex
        # token after encoding in either direction, and a
        # QWERTY->Neo transform applied to a base64 token
        # after encoding (that direction is injective on
        # ASCII). The Neo->QWERTY direction is lossy where
        # the plain text contains ";", "'", "[", or "/",
        # so a Neo->QWERTY URL and a Neo->QWERTY transform
        # after base64 encoding are not claimed. Digits,
        # "-", and "." stay put, so SSN/IPv4 forms are
        # already plain.
        for value, category in (
                ("see swwqi:jjnubl-afl.löumqtl.äfmjpgigwi "
                 "listed", "url"),
                ("contact nubl afw afl uw löumqtl afw äfm "
                 "please", "email"),
                ("contact /djf ;gl ;gf dl fqdmvef ;gl rgm "
                 "please", "email"),
                ("device 00:1u:2z:3ä:4a:5l seen",
                 "device_identifier"),
                ("device 00:1d:2n:3r:4;:5f seen",
                 "device_identifier"),
                ("see iwgigpjmfä.ltqmuöl.lfa-lbunjj:iqwws "
                 "listed", "url"),
                ("token bnVibCBhZncgYWZsIHV3IGzDtnVtcXRsIG"
                 "FmdyDDpGZt noted", "email"),
                ("token L2RqZiA7Z2wgO2dmIGRsIGZxZG12ZWYgO"
                 "2dsIHJnbQ== noted", "email"),
                ("token 6e75626c206166772061666c207577206"
                 "cc3b6756d71746c2061667720c3a4666d noted",
                 "email"),
                ("token 2f646a66203b676c203b676620646c206"
                 "671646d766566203b676c2072676d noted",
                 "email"),
                ("token 6u616l6520646e7420646e65206174206"
                 "578616a706ä6520646e7420636e6a noted",
                 "email"),
                ("token 6d616f6520646o7420646o65206174206"
                 "578616;706r6520646o7420636o6; noted",
                 "email"),
                ("token umEhÜIZrz3XoÜO9tGOE0GOP4KV1vzOHo"
                 "ÜO90GOBpzX== noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_neo_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "quwglbw illb uw ätgbgä, efttfv hq gb "
                      "wvf vllri",
                      "vdlsfjl hffj dl resjsr, ogeegt av sj "
                      "ltg tffyh",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "cXV3Z2xidyBpbGxiIHV3IMOkdGdiZ8OkLCBl"
                      "ZnR0ZnYgaHEgZ2Igd3ZmIHZsbHJp",
                      "717577676c627720696c6c6220757720c3a4"
                      "74676267c3a42c2065667474667620687120"
                      "676220776620766c6c7269",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_sturdy_layout(self):
        # A Sturdy-layout identifier (angle-mod bottom
        # row, "." on the home row; typed on one layout
        # while the system was set to the other) matches
        # no plain pattern, so the scan also checks both
        # layout mappings: URL, word-form email, and MAC
        # in either direction, reversed layout,
        # base64/hex-of-layout combinations, and a Sturdy
        # transform applied to a hex token after encoding
        # in either direction. A Sturdy transform after
        # base64 encoding is lossy ("H" stays put while
        # "h" moves to "."), so that form is not claimed.
        # Digits, "-", and ":" stay put, so SSN/IPv4
        # forms are already plain.
        for value, category in (
                ("see .ppjt:,,hx-geobog;lqshjel;ucy,wotop "
                 "listed", "url"),
                ("see mssta:''wg-re;j;rhlykwtelhidc'q;a;s "
                 "listed", "url"),
                ("contact nsbl rul sp lqshjel rup guh "
                 "please", "email"),
                ("contact pkjl fil ks lykwtel fis riw "
                 "please", "email"),
                ("device 00:1s:2z:3g:4r:5l seen",
                 "device_identifier"),
                ("device 00:1k:2n:3r:4f:5l seen",
                 "device_identifier"),
                ("see potow,ycu;lejhsql;goboeg-xh,,:tjpp. "
                 "listed", "url"),
                ("token bnNibCBydWwgc3AgbHFzaGplbCBydXAgZ3Vo "
                 "noted", "email"),
                ("token cGtqbCBmaWwga3MgbHlrd3RlbCBmaXMgcml3 "
                 "noted", "email"),
                ("token 6e73626c2072756c207370206c7173686a656c"
                 "2072757020677568 noted", "email"),
                ("token 706b6a6c2066696c206b73206c796b7774656c"
                 "2066697320726977 noted", "email"),
                ("token 6s616l6520646d65206174206578616r706g65"
                 "20646d7420636d6r noted", "email"),
                ("token 6k616l6520646u65206174206578616f706r65"
                 "20646u7420636u6f noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_sturdy_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "jspolbp tllb sp geobog' dueeum fj ob "
                      "pmu mllat",
                      "tks;ljs allj ks re;j;r/ uieeiv ot ;j "
                      "svi vllza",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "anNwb2xicCB0bGxiIHNwIGdlb2JvZycgZHVlZXVt"
                      "IGZqIG9iIHBtdSBtbGxhdA==",
                      "6a73706f6c627020746c6c622073702067656f62"
                      "6f67272064756565756d20666a206f6220706d75"
                      "206d6c6c6174",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_bepo_layout(self):
        # A BÉPO-layout identifier (French ergonomic rows
        # aligned to ANSI QWERTY positions, symbols
        # unshifted on the number row; typed on one layout
        # while the system was set to the other) matches
        # no plain pattern, so the scan also checks all
        # BÉPO mappings: URL, word-form email, and MAC in
        # either direction, "@" email in the
        # BÉPO->QWERTY direction, SSN, phone, and IPv4 in
        # the QWERTY->BÉPO direction, reversed layout,
        # base64/hex-of-layout combinations, and a BÉPO
        # transform applied to a hex token after encoding
        # in either direction. A BÉPO transform after
        # base64 encoding is lossy ("Y"/"V" stay put going
        # forward, "Z" in reverse), and BÉPO->QWERTY
        # digit forms are ambiguous where a hyphen lands
        # as "8", so those forms are not claimed.
        for value, category in (
                ("see cèèju:ffxrd'dx=pyaqjrphlo,f.dudè "
                 "listed", "url"),
                ("see .jjek:99hod;dh8fca'eofvrl,9udkdj "
                 "listed", "url"),
                ("contact ta'p ilp aè pyaqjrp ilè xlq "
                 "please", "email"),
                ("contact pa;f irf aj fca'eof irj hr' "
                 "please", "email"),
                ("contact pa;fvirf6fca'eofvhr' please",
                 "email"),
                ('device **:"a:«k:»x:(i:)p seen',
                 "device_identifier"),
                ("device 00:1a:2q:3h:4i:5f seen",
                 "device_identifier"),
                ('ssn "«»=()=@+-/ noted', "ssn"),
                ('call +"=(")=)))=*"»« now', "phone"),
                ('host "/«h"@-h"h"* noted', "ip_address"),
                ("see èdud.f,olhprjqayp=xd'drxff:ujèèc "
                 "listed", "url"),
                ("token dGEncCBpbHAgYcOoIHB5YXFqcnAgaWzDq"
                 "CB4bHE= noted", "email"),
                ("token cGE7ZiBpcmYgYWogZmNhJ2VvZiBpcmoga"
                 "HIn noted", "email"),
                ("token 7461277020696c702061c3a8207079617"
                 "16a727020696cc3a820786c71 noted", "email"),
                ("token 70613b662069726620616a20666361276"
                 "56f662069726a20687227 noted", "email"),
                ('token @a@"@p@)«*@(@e@)«*@'
                 '"+(«*@)+-@"@i+*@x@)«*@(@e+(«*@»@e@i '
                 "noted", "email"),
                ("token 6a616f6520646/65206174206578616i7"
                 "06h6520646/7420636/6i noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_bepo_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "ècp bvdxs kolé' ely tvqju l.po ècp "
                      "raà^ il,",
                      "j.f msdhb qlr]; /rc ps'ek rufl j.f "
                      "oa[x ir,",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "YWpqbGQnw6hxcCfDqCB4bCdlZG9xcGkgZWx"
                      "vIMOodnB1aWFeIHFsbydkJyw=",
                      "616a6a6c6427c3a8717027c3a820786c276"
                      "5646f71706920656c6f20c3a87670756961"
                      "5e20716c6f2764272c",
                      "YWVlcmQ7aidmO2ogaHI7L2RsJ2ZpIC9ybCB"
                      "qc2ZraWF4ICdybDtkOyw=",
                      "61656572643b6a27663b6a2068723b2f646"
                      "c276669202f726c206a73666b6961782027"
                      "726c3b643b2c",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_qgmlwy_layout(self):
        # A QGMLWY-layout identifier (Carpalx QGMLWY,
        # ZXCV shortcuts preserved; typed on one layout
        # while the system was set to the other) matches
        # no plain pattern, so the scan also checks both
        # QGMLWY mappings: URL, word-form email, and MAC
        # in either direction, reversed layout,
        # base64/hex-of-layout combinations, and a QGMLWY
        # transform applied to a hex token after encoding
        # in either direction. A QGMLWY transform after
        # base64 encoding is lossy ("P" stays put while
        # "p" moves to ";"), so that form is not claimed.
        for value, category in (
                ("see iww;s://adkm-tbm.mxdp;om.cbp/;blwdo "
                 "listed", "url"),
                ("see ;ddms://bjfk-alk.kxjemrk.cle/mlgdjr "
                 "listed", "url"),
                ("contact adkm tbm dw mxdp;om tbw cbp "
                 "please", "email"),
                ("contact bjfk alk jd kxjemrk ald cle "
                 "please", "email"),
                ("device 00:1d:2j:3c:4t:5m seen",
                 "device_identifier"),
                ("device 00:1j:2o:3c:4a:5k seen",
                 "device_identifier"),
                ("see odwlb;/pbc.mo;pdxm.mbt-mkda//:s;wwi "
                 "listed", "url"),
                ("token YWRrbSB0Ym0gZHcgbXhkcDtvbSB0Yncg"
                 "Y2Jw noted", "email"),
                ("token YmpmayBhbGsgamQga3hqZW1yayBhbGQg"
                 "Y2xl noted", "email"),
                ("token 61646b6d2074626d206477206d786470"
                 "3b6f6d2074627720636270 noted", "email"),
                ("token 626a666b20616c6b206a64206b786a65"
                 "6d726b20616c6420636c65 noted", "email"),
                ("token 6d616m6520646n65206174206578616t"
                 "706c6520646n7420636n6t noted", "email"),
                ("token 6j616k6520646u65206174206578616a"
                 "706c6520646u7420636u6a noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_qgmlwy_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "wim qfuce jlbgk nbx afp;s bvml wim "
                      "odzy tbr",
                      "d;k qihcn ogltf ulx biems lvkg d;k "
                      "rjzy alw",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "d2ltIHFmdWNlIGpsYmdrIG5ieCBhZnA7cyBi"
                      "dm1sIHdpbSBvZHp5IHRicg==",
                      "77696d207166756365206a6c62676b206e62"
                      "78206166703b732062766d6c2077696d206f"
                      "647a7920746272",
                      "ZDtrIHFpaGNuIG9nbHRmIHVseCBiaWVtcyBs"
                      "dmtnIGQ7ayByanp5IGFsdw==",
                      "643b6b20716968636e206f676c746620756c"
                      "78206269656d73206c766b6720643b6b2072"
                      "6a7a7920616c77",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_qfmlwy_layout(self):
        # A QFMLWY-layout identifier (Carpalx QFMLWY,
        # only letter keys move; typed on one layout
        # while the system was set to the other) matches
        # no plain pattern, so the scan also checks both
        # QFMLWY mappings: URL, word-form email, and MAC
        # in either direction, reversed layout,
        # base64/hex-of-layout combinations, and a QFMLWY
        # transform applied to a base64 or hex token after
        # encoding in either direction (only letters move,
        # so uppercase maps to uppercase and the transform
        # is reversible on encoded tokens too).
        for value, category in (
                ("see iwwjs://adpm-tbm.mvdkjhm.gbk/jblwdh "
                 "listed", "url"),
                ("see lddns://pjfk-aik.kbjenrk.vie/nigdjr "
                 "listed", "url"),
                ("contact adpm tbm dw mvdkjhm tbw gbk "
                 "please", "email"),
                ("contact pjfk aik jd kbjenrk aid vie "
                 "please", "email"),
                ("device 00:1d:2x:3g:4t:5m seen",
                 "device_identifier"),
                ("device 00:1j:2o:3v:4a:5k seen",
                 "device_identifier"),
                ("see hdwlbj/kbg.mhjkdvm.mbt-mpda//:sjwwi "
                 "listed", "url"),
                ("token YWRwbSB0Ym0gZHcgbXZka2pobSB0Yncg"
                 "Z2Jr noted", "email"),
                ("token cGpmayBhaWsgamQga2JqZW5yayBhaWQg"
                 "dmll noted", "email"),
                ("token 6164706d2074626d206477206d76646b"
                 "6a686d207462772067626b noted", "email"),
                ("token 706a666b2061696b206a64206b626a65"
                 "6e726b2061696420766965 noted", "email"),
                ("token dkNuZSXex2UrYVQrZViixVXsZSXex3Qr"
                 "Y29w noted", "email"),
                ("token jeWuZSOmo2UcYBQcZBlloBOsZSOmo3Qc"
                 "Y29d noted", "email"),
                ("token 6d616m6520646n65206174206578616t"
                 "706g6520646n7420636n6t noted", "email"),
                ("token 6j616k6520646w65206174206578616a"
                 "706v6520646w7420636w6a noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_qfmlwy_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "wim quoge xlbfp nbv aukjs bcml wim "
                      "hdzy tbr",
                      "dlk quhvm ogitf wib puens ixkg dlk "
                      "rjzy aic",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "d2ltIHF1b2dlIHhsYmZwIG5idiBhdWtqcyBi"
                      "Y21sIHdpbSBoZHp5IHRicg==",
                      "77696d2071756f676520786c626670206e62"
                      "782061756b6a732062636d6c2077696d2068"
                      "647a7920746272",
                      "ZGxrIHF1aHZtIG9naXRmIHdpYiBwdWVucyBp"
                      "eGtnIGRsayByanp5IGFpYw==",
                      "646c6b20717568766d206f67697466207769"
                      "62207075656e732069786b6720646c6b2072"
                      "6a7a7920616963",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_qgmlwb_layout(self):
        # A QGMLWB-layout identifier (Carpalx QGMLWB, the
        # Colemak-like full optimization; typed on one
        # layout while the system was set to the other)
        # matches no plain pattern, so the scan also checks
        # both QGMLWB mappings: URL, word-form email, and
        # MAC in either direction, reversed layout,
        # base64/hex-of-layout combinations, and a QGMLWB
        # transform applied to a hex token after encoding
        # in either direction. A QGMLWB transform after
        # base64 encoding is lossy ("P" stays put while
        # "p" moves to ";"), so that form is not claimed.
        # QGMLWB shares its home row with QGMLWY, so some
        # of these already matched through that mapping;
        # the word-form email, reverse MAC, and encoded
        # forms did not.
        for value, category in (
                ("see iww;s://adkm-tvm.mxdp;om.cvp/;vlwdo "
                 "listed", "url"),
                ("see ;ddms://bjfk-alk.kxjemrk.cle/mlgdjr "
                 "listed", "url"),
                ("contact adkm tvm dw mxdp;om tvw cvp "
                 "please", "email"),
                ("contact bjfk alk jd kxjemrk ald cle "
                 "please", "email"),
                ("device 00:1d:2j:3c:4t:5m seen",
                 "device_identifier"),
                ("device 00:1j:2y:3c:4a:5k seen",
                 "device_identifier"),
                ("see odwlv;/pvc.mo;pdxm.mvt-mkda//:s;wwi "
                 "listed", "url"),
                ("token YWRrbSB0dm0gZHcgbXhkcDtvbSB0dncg"
                 "Y3Zw noted", "email"),
                ("token YmpmayBhbGsgamQga3hqZW1yayBhbGQg"
                 "Y2xl noted", "email"),
                ("token 61646b6d2074766d206477206d786470"
                 "3b6f6d2074767720637670 noted", "email"),
                ("token 626a666b20616c6b206a64206b786a65"
                 "6d726b20616c6420636c65 noted", "email"),
                ("token 6d616m6520646n65206174206578616t"
                 "706c6520646n7420636n6t noted", "email"),
                ("token 6j616k6520646v65206174206578616a"
                 "706c6520646v7420636v6a noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_qgmlwb_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "wim qyuce jlvgk nvx ayp;s vfml wim "
                      "odzb tvr",
                      "d;k qihcn ygltf vlx biems lokg d;k "
                      "rjzu alw",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "d2ltIHF5dWNlIGpsdmdrIG52eCBheXA7cyB2"
                      "Zm1sIHdpbSBvZHpiIHR2cg==",
                      "77696d207179756365206a6c76676b206e76"
                      "78206179703b732076666d6c2077696d206f"
                      "647a6220747672",
                      "ZDtrIHFpaGNuIHlnbHRmIHVseCBiaWVtcyBs"
                      "b2tnIGQ7ayByanp1IGFsdw==",
                      "643b6b20716968636e2079676c746620766c"
                      "78206269656d73206c6f6b6720643b6b2072"
                      "6a7a7520616c77",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_mtgap_layout(self):
        # An MTGAP-layout identifier (Michael Dickens's
        # MTGAP, punctuation optimized too; typed on one
        # layout while the system was set to the other)
        # matches no plain pattern, so the scan also checks
        # both MTGAP mappings plus the inverse-plain table:
        # URL and word-form email in either direction,
        # reverse MAC, reversed layout, base64/hex-of-layout
        # combinations, and an MTGAP transform applied to a
        # hex token after encoding in either direction. An
        # MTGAP transform after base64 encoding is lossy
        # ("G" stays put while "g" moves to ","), and the
        # QWERTY->MTGAP MAC form is ambiguous (":" is both
        # separator and the image of "b"), so those forms
        # are not claimed.
        for value, category in (
                ("see mjjwn:xxhibo-ecovozifwsov/cfxhiboeco "
                 "listed", "url"),
                ("see jkkwlbcctfsd-uedvd/fhwidvoehctfsdued "
                 "listed", "url"),
                ("contact hibo eco ij ozifwso ecj /cf "
                 "please", "email"),
                ("contact tfsd ued fk d/fhwid uek oeh "
                 "please", "email"),
                ("device 00b1fb2nb3ob4ub5d seen",
                 "device_identifier"),
                ("see oceobihxfc/voswfizovoce-obihxx:nwjjm "
                 "listed", "url"),
                ("token aGlibyBlY28gaWogb3ppZndzbyBlY2og"
                 "L2Nm noted", "email"),
                ("token dGZzZCB1ZWQgZmsgZC9maHdpZCB1ZWsg"
                 "b2Vo noted", "email"),
                ("token 6869626f2065636f20696a206f7a6966"
                 "77736f2065636a202f6366 noted", "email"),
                ("token 746673642075656420666b20642f6668"
                 "7769642075656b206f6568 noted", "email"),
                ("token 6i616o6520646a65206174206578616e"
                 "706/6520646a7420636a6e noted", "email"),
                ("token 6f616d6520646m65206174206578616u"
                 "706o6520646m7420636m6u noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_mtgap_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "plf ykd/o hs.,t b.z ikwrn .afs plf "
                      "ceq: j.u",
                      "pah zqrod ti.,y s./ fqw;l .mhi pah "
                      "euxn k.;'",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "cGxmIHlrZC9vIGhzLix0IGIueiBpa3dybiAu"
                      "YWZzIHBsZiBjZXE6IGoudQ==",
                      "706c6620796b642f6f2068732e2c7420622e"
                      "7a20696b77726e202e61667320706c662063"
                      "65713a206a2e75",
                      "cGFoIHpxcm9kIHRpLix5IHMuLyBmcXc7bCAu"
                      "bWhpIHBhaCBldXhuIGsuOw==",
                      "706168207a71726f642074692e2c7920732e"
                      "2f206671773b6c202e6d6869207061682065"
                      "75786e206b2e3b",
                      "6a7a7520616c77",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_beakl_layout(self):
        # A BEAKL-layout identifier (BEAKL 15, vowels left /
        # consonants right, punctuation on letter keys too;
        # typed on one layout while the system was set to
        # the other) matches no plain pattern, so the scan
        # also checks both BEAKL mappings: URL, word-form
        # email, and MAC in either direction, reversed
        # layout, base64/hex-of-layout combinations, and a
        # BEAKL transform applied to a hex token after
        # encoding in either direction. A BEAKL transform
        # after base64 encoding is lossy ("G" stays put
        # while "g" moves to "."), so that form is not
        # claimed.
        for value, category in (
                ("see dxxzi:vvmh-,nrwr,po/ymznopfu.vkrirx "
                 "listed", "url"),
                ("see wkk.j:xxmn-u,slsugdtfm.,dgeiyx/sjsk "
                 "listed", "url"),
                ("contact sywo efx efo yx o/ymzno efx ,fm "
                 "please", "email"),
                ("contact zfld hek hed fk dtfm.,d hek uem "
                 "please", "email"),
                ("device 00:1y:2':3,:4e:5o seen",
                 "device_identifier"),
                ("device 00:1f:2;:3u:4h:5d seen",
                 "device_identifier"),
                ("see xrirkv.ufponzmy/op,rwrn,-hmvv:izxxd "
                 "listed", "url"),
                ("token c3l3byBlZnggZWZvIHl4IG8veW16bm8g"
                 "ZWZ4ICxmbQ== noted", "email"),
                ("token emZsZCBoZWsgaGVkIGZrIGR0Zm0uLGQg"
                 "aGVrIHVlbQ== noted", "email"),
                ("token 7379776f206566782065666f20797820"
                 "6f2f796d7a6e6f20656678202c666d noted",
                 "email"),
                ("token 7a666c642068656b2068656420666b20"
                 "6474666d2e2c642068656b2075656d noted",
                 "email"),
                ("token 6y616o6520646a7420646a6520617420"
                 "6578616e706,6520646a7420636a6e noted",
                 "email"),
                ("token 6f616d6520646o7420646o6520617420"
                 "6578616h706u6520646o7420636o6h noted",
                 "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_beakl_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "zyxrowx ioow yx ,nrwr,l afnnfh cz "
                      "rw xhf hooti",
                      ".fksdlk jddl fk u,slsuc oe,,en r. "
                      "sl kne nddvj",
                      "xdo qcr,t 'ufhw af/ scmzi fkou xdo "
                      "nyjg ef.",
                      "kwd qrsuv ;ienl oet zrm.j e/di kwd "
                      ",fpa hey",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "enl4cm93eCBpb293IHl4ICxucndyLGwgYWZu"
                      "bmZoIGN6IHJ3IHhoZiBob290aQ==",
                      "7a7978726f777820696f6f77207978202c6e"
                      "7277722c6c2061666e6e666820637a207277"
                      "2078686620686f6f7469",
                      "LmZrc2RsayBqZGRsIGZrIHUsc2xzdWMgb2Us"
                      "LGVuIHIuIHNsIGtuZSBuZGR2ag==",
                      "2e666b73646c6b206a64646c20666b20752c"
                      "736c737563206f652c2c656e20722e20736c"
                      "206b6e65206e6464766a",
                      "6a7a7520616c77",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_capewell_layout(self):
        # A Capewell-layout identifier (Michael Capewell's
        # evolved Capewell 0.9.3, ZXCV shortcuts kept near
        # their QWERTY spots; typed on one layout while the
        # system was set to the other) matches no plain
        # pattern, so the scan also checks both Capewell
        # mappings: URL, word-form email, MAC, and SSN in
        # either direction, reversed layout, base64/hex-of-
        # layout combinations, and a Capewell transform
        # applied to a hex token after encoding in either
        # direction. A Capewell transform after base64
        # encoding is lossy ("Q" stays put while "q" moves
        # to "."), so that form is not claimed.
        for value, category in (
                ("see bffqe:''takw[ruw,wzamqiw,udg'qaflwkf "
                 "listed", "url"),
                ("see ,jjuf:[[yaks'r;sqszamuisq;dg[uajlskj "
                 "listed", "url"),
                ("contact takw ruw af wzamqiw ruf udg "
                 "please", "email"),
                ("contact yaks r;s aj szamuis r;j ;dg "
                 "please", "email"),
                ("device 00:1a:2;:3c:4r:5w seen",
                 "device_identifier"),
                ("device 00:1a:2h:3c:4r:5s seen",
                 "device_identifier"),
                ("id 123[45[6789 noted", "ssn"),
                ("id 123'45'6789 noted", "ssn"),
                ("see fkwlfaq'gdu,wiqmazw,wur[wkat'':eqffb "
                 "listed", "url"),
                ("token dGFrdyBydXcgYWYgd3phbXFpdyBydWYgdWRn "
                 "noted", "email"),
                ("token eWFrcyByO3MgYWogc3phbXVpcyByO2ogO2Rn "
                 "noted", "email"),
                ("token 74616b772072757720616620777a616d716977"
                 "2072756620756467 noted", "email"),
                ("token 79616b7320723b7320616a20737a616d756973"
                 "20723b6a203b6467 noted", "email"),
                ("token 6a616w6520646s65206174206578616r706c65"
                 "20646s74206s7267 noted", "email"),
                ("token 6a616s6520646t65206174206578616r706c65"
                 "20646t74206t7267 noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_capewell_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "qaflwkf ewwk af cilklch suiiuy pq lk "
                      "fyu ywwne",
                      "uajlskj fssk aj cilklc. t;ii;e ou lk "
                      "je; essnf",
                      "fbw .plcn ;duyk suz tpmqe uvwd fbw "
                      "iaxj rug",
                      "j,s polcn hd;ek t;z yomuf ;vsd j,s "
                      "iaxw r;g",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "cWFmbHdrZiBld3drIGFmIGNpbGtsY2ggc3VpaXV5"
                      "IHBxIGxrIGZ5dSB5d3duZQ==",
                      "7161666c776b66206577776b2061662063696c6b"
                      "6c636820737569697579207071206c6b20667975"
                      "2079776e65",
                      "dWFqbHNraiBmc3NrIGFqIGNpbGtsYy4gdDtpaTtl"
                      "IG91IGxrIGplOyBlc3NuZg==",
                      "75616a6c736b6a206673736b20616a2063696c6b"
                      "6c632e20743b69693b65206f75206c6b206a653b"
                      "206573736e66",
                      "6a7a7520616c77",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_arensito_layout(self):
        # An Arensito-layout identifier (Håkon Hallingstad's
        # Arensito, named for its home row, ANSI adaptation;
        # typed on one layout while the system was set to
        # the other) matches no plain pattern, so the scan
        # also checks both Arensito mappings: URL, word-form
        # email, and MAC in either direction, reversed
        # layout, base64/hex-of-layout combinations, and an
        # Arensito transform applied to a hex token after
        # encoding in either direction. An Arensito
        # transform after base64 encoding is lossy ("E"
        # stays put while "e" moves to ","), so that form is
        # not claimed.
        for value, category in (
                ("see g;;kr:xxsav,-ed,m,wackt,mdpbxsav,ed, "
                 "listed", "url"),
                ("see vllrj:yybafd-o;dcd/a.rwdc;shybafdo;d "
                 "listed", "url"),
                ("contact sav, ed, a; ,wackt, ed; .dc "
                 "please", "email"),
                ("contact bafd o;d al d/a.rwd o;l m;. "
                 "please", "email"),
                ("device 00:1a:2j:3.:4e:5, seen",
                 "device_identifier"),
                ("device 00:1a:2g:3m:4o:5d seen",
                 "device_identifier"),
                ("see ,de,vasxbpdm,tkcaw,m,de-,vasxx:rk;;g "
                 "listed", "url"),
                ("token c2F2LCBlZCwgYTsgLHdhY2t0LCBlZDsg"
                 "LmRj noted", "email"),
                ("token YmFmZCBvO2QgYWwgZC9hLnJ3ZCBvO2wg"
                 "bTsu noted", "email"),
                ("token 7361762c2065642c20613b202c7761636b"
                 "742c2065643b202e6463 noted", "email"),
                ("token 62616664206f3b6420616c20642f612e"
                 "727764206f3b6c206d3b2e noted", "email"),
                ("token 6a616,6520646n65206174206578616e"
                 "706.6520646n7420636n6e noted", "email"),
                ("token 6a616d6520646u65206174206578616o"
                 "706m6520646u7420636u6o noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_arensito_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "ka;u,v; r,,v a; .tuvu. ndttdl fk uv "
                      ";ld l,,ir",
                      "ralkdfl jddf al mwkfkm u;ww;x ir kf "
                      "lx; xddpj",
                      ";g, qfu.i jpdlv ndw sfckr dh,p ;g, "
                      "taz/ edb",
                      "lvd qikmp gs;xf u;/ bi.rj ;nds lvd "
                      "waz, o;h",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "a2E7dSx2OyByLCx2IGE7IC50dXZ1LiBuZHR0"
                      "ZGwgZmsgdXYgO2xkIGwsLGly",
                      "6b613b752c763b20722c2c7620613b202e74"
                      "7576752e206e647474646c20666b20757620"
                      "3b6c64206c2c2c6972",
                      "cmFsa2RmbCBqZGRmIGFsIG13a2ZrbSB1O3d3"
                      "O3ggaXIga2YgbHg7IHhkZHBq",
                      "72616c6b64666c206a64646620616c206d77"
                      "6b666b6d20753b77773b78206972206b6620"
                      "6c783b20786464706a",
                      "70617469656,74207365656,20617420636"
                      ".696,696320666n6.6.6n7720757020696,"
                      "2074776n207765656j73",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_klausler_layout(self):
        # A Klausler-layout identifier (Peter M. Klausler's
        # Evolved layout, a.k.a. K,UYP; typed on one layout
        # while the system was set to the other) matches no
        # plain pattern, so the scan also checks both
        # Klausler mappings: URL, word-form email, and MAC
        # in either direction, reversed layout,
        # base64/hex-of-layout combinations, and a Klausler
        # transform applied to a hex token after encoding
        # in either direction. A Klausler transform after
        # base64 encoding is lossy ("W" stays put while "w"
        # moves to ","), so that form is not claimed.
        for value, category in (
                ("see rppca:jjnoxu-efubu.ovchub'fvj;mamp "
                 "listed", "url"),
                ("see lkkt;:''/sjd-gadxdnsitudxpai'mf;fk "
                 "listed", "url"),
                ("contact noxu efu op u.ovchu efp 'fv "
                 "please", "email"),
                ("contact /sjd gad sk dnsitud gak pai "
                 "please", "email"),
                ("device 00:1o:2z:3':4e:5u seen",
                 "device_identifier"),
                ("device 00:1s:2.:3p:4g:5d seen",
                 "device_identifier"),
                ("see pmam;jvf'buhcvo.ubufe-uxonjj:acppr "
                 "listed", "url"),
                ("token bm94dSBlZnUgb3AgdS5vdmNodSBlZnAg"
                 "J2Z2 noted", "email"),
                ("token L3NqZCBnYWQgc2sgZG5zaXR1ZCBnYWsg"
                 "cGFp noted", "email"),
                ("token 6e6f787520656675206f7020752e6f76"
                 "6368752065667020276676 noted", "email"),
                ("token 2f736a642067616420736b20646e7369"
                 "7475642067616b20706169 noted", "email"),
                ("token 6o616u6520646i65206174206578616e"
                 "706'6520646i7420636i6e noted", "email"),
                ("token 6s616d6520646o65206174206578616g"
                 "706p6520646o7420636o6g noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_klausler_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "copmuxp auux op 'hmxm'g ifhhf, lc mx "
                      "p,f ,uuta",
                      "tskfdjk ;ddj sk pufjfpw oauuay et fj "
                      "kya yddq;",
                      "pru klm't zyf,x if. nlvca f;uy pru "
                      "hoqw efd",
                      "kld zefpq .hayj oan /eit; amdh kld "
                      "usbr ga,",
                      "roccw zmypreow pf wfl",
                      "lsttr .fhklgsr ka rae",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "Y29wbXV4cCBhdXV4IG9wICdobXhtJ2cgaWZ"
                      "oaGYsIGxjIG14IHAsZiAsdXV0YQ==",
                      "636f706d7578702061757578206f70202768"
                      "6d786d27672069666868662c206c63206d78"
                      "20702c66202c75757461",
                      "dHNrZmRqayA7ZGRqIHNrIHB1ZmpmcHcgb2F1"
                      "dWF5IGV0IGZqIGt5YSB5ZGRxOw==",
                      "74736b66646a6b203b64646a20736b207075"
                      "666a667077206f617575617920657420666a"
                      "206b796120796464713b",
                      "70617469656u74207365656u20617420636'"
                      "696u69632'20666i6'6'6i7720757020696u"
                      "2074776i207765656z73",
                      "70617469656d74207365656d20617420636p"
                      "696d69632p20666o6p6p6o7720757020696d"
                      "2074776o207765656.73",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_isrt_layout(self):
        # An ISRT-layout identifier (named for its home
        # row, ANSI no-angle-mod form; typed on one layout
        # while the system was set to the other) matches
        # no plain pattern, so the scan also checks both
        # ISRT mappings: URL, word-form email, and MAC in
        # either direction, reversed layout,
        # base64/hex-of-layout combinations, and an ISRT
        # transform applied to a hex token after encoding
        # in either direction. An ISRT transform after
        # base64 encoding is lossy ("O" stays put while
        # "o" moves to ","), so that form is not claimed.
        for value, category in (
                ("see pkk's:xxnibl-r,l.lvih'al.w,hxslwmlk "
                 "listed", "url"),
                ("see mffhs:,,bljk-v;k.k/lrhek.w;r,skwdkf "
                 "listed", "url"),
                ("contact nibl r,l ik lvih'al r,k w,h "
                 "please", "email"),
                ("contact bljk v;k lf k/lrhek v;f w;r "
                 "please", "email"),
                ("device 00:1i:2j:3w:4r:5l seen",
                 "device_identifier"),
                ("device 00:1l:2n:3w:4v:5k seen",
                 "device_identifier"),
                ("see klmwlsxh,w.la'hivl.l,r-lbinxx:s'kkp "
                 "listed", "url"),
                ("token bmlibCByLGwgaWsgbHZpaCdhbCByLGsg"
                 "dyxo noted", "email"),
                ("token YmxqayB2O2sgbGYgay9scmhlayB2O2Yg"
                 "dzty noted", "email"),
                ("token 6e69626c20722c6c20696b206c766968"
                 "27616c20722c6b20772c68 noted", "email"),
                ("token 626c6a6b20763b6b206c66206b2f6c72"
                 "68656b20763b6620773b72 noted", "email"),
                ("token 6i616l6520646t65206174206578616r"
                 "706w6520646t7420636t6r noted", "email"),
                ("token 6l616k6520646u65206174206578616v"
                 "706w6520646u7420636u6v noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_isrt_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "'ikulbk sllb ik waubuw/ t,aa,c f' ub "
                      "kc, clles",
                      "hlfakjf skkj lf weajawo u;ee;c ih aj "
                      "fc; ckkts",
                      "kpl yfuwe jm,cb t,v nfh's ,dlm kpl "
                      "aiqz r,g",
                      "fmk ziawt nd;cj u;/ birhs ;xkd fmk "
                      "elyq v;g",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "J2lrdWxiayBzbGxiIGlrIHdhdWJ1dy8gdCx"
                      "hYSxjIGYnIHViIGtjLCBjbGxlcw==",
                      "27696b756c626b20736c6c6220696b207761"
                      "756275772f20742c61612c63206627207562"
                      "206b632c20636c6c6573",
                      "aGxmYWtqZiBza2tqIGxmIHdlYWphd28gdTtl"
                      "ZTtjIGloIGFqIGZjOyBja2t0cw==",
                      "686c66616b6a6620736b6b6a206c66207765"
                      "616a61776f20753b65653b6320696820616a"
                      "2066633b20636b6b7473",
                      "70617469656l74207365656l20617420636w"
                      "696l69632w20666t6w6w6t7720757020696l"
                      "2074776t207765656j73",
                      "70617469656k74207365656k20617420636w"
                      "696k69632w20666u6w6w6u7720757020696k"
                      "2074776u207765656n73",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)


    def test_find_identifier_values_gallium_layout(self):
        # A Gallium-layout identifier (Gallium v2 /
        # row-staggered form; typed on one layout while
        # the system was set to the other) matches no
        # plain pattern, so the scan also checks both
        # Gallium mappings: URL, word-form email, and MAC
        # in either direction, reversed layout,
        # base64/hex-of-layout combinations, and a Gallium
        # transform applied to a hex token after encoding
        # in either direction. A Gallium transform after
        # base64 encoding is lossy ("P" stays put while
        # "p" moves to ","), so that form is not claimed.
        for value, category in (
                ("see yvv,r:..hnkd-tud;dqnp,ed;mup.sueeulf, "
                 "listed", "url"),
                ("see jddmf:''ykal-eil/lzkcmwl/ric'uiwwivom "
                 "listed", "url"),
                ("contact hnkd tud nv dqnp,ed tuv mup "
                 "please", "email"),
                ("contact ykal eil kd lzkcmwl eid ric "
                 "please", "email"),
                ("device 00:1n:2z:3m:4t:5d seen",
                 "device_identifier"),
                ("device 00:1k:2q:3r:4e:5l seen",
                 "device_identifier"),
                ("see ,flueeus.pum;de,pnqd;dut-dknh..:r,vvy "
                 "listed", "url"),
                ("token aG5rZCB0dWQgbnYgZHFucCxlZCB0dXYg"
                 "bXVw noted", "email"),
                ("token eWthbCBlaWwga2QgbHprY213bCBlaWQg"
                 "cmlj noted", "email"),
                ("token 686e6b6420747564206e762064716e702c"
                 "656420747576206d7570 noted", "email"),
                ("token 796b616c2065696c206b64206c7a6b636d"
                 "776c2065696420726963 noted", "email"),
                ("token 6n616d6520646s65206174206578616t706m"
                 "6520646s7420636s6t noted", "email"),
                ("token 6k616l6520646u65206174206578616e706r"
                 "6520646u7420636u6e noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_gallium_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      ",nvodkv rddk nv meokom' sueeul f, ok "
                      "vlu lddar",
                      "mkd;lad flla kd rw;a;rp uiwwiv om ;a "
                      "dvi vllnf",
                      "vyd bfoma zculk suq hfp,r uwdc vyd "
                      "enxj tug",
                      "djl xo;rn qsiva uiz yocmf itls djl "
                      "wkbh eig",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "LG52b2RrdiByZGRrIG52IG1lb2tvbScgc3Vl"
                      "ZXVsIGYsIG9rIHZsdSBsZGRhcg==",
                      "2c6e766f646b76207264646b206e76206d65"
                      "6f6b6f6d272073756565756c20662c206f6b"
                      "20766c75206c64646172",
                      "c2lvZDthbCB1aXd3aXYgb20gZnJqbGVvd2xl"
                      "IGFsemQgY2lhZGo=",
                      "6d6b643b6c616420666c6c61206b64207277"
                      "3b613b727020756977776976206f6d203b61"
                      "20647669206c6c6e66",
                      "70617469656e74207365656e20617420636c"
                      "696e69632c20666f6c6c6f7720757020696e"
                      "2074776f207765656b73",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_semimak_jq_layout(self):
        # A Semimak JQ-layout identifier (Semimak by Semi,
        # JQ variant; typed on one layout while the system
        # was set to the other) matches no plain pattern,
        # so the scan also checks both Semimak JQ mappings:
        # URL, word-form email, and MAC in either
        # direction, reversed layout, base64/hex-of-layout
        # combinations, and a Semimak JQ transform applied
        # to a hex token after encoding in either
        # direction. A Semimak JQ transform after base64
        # encoding is lossy ("Y" stays put while "y" moves
        # to "'"), so that form is not claimed.
        for value, category in (
                ("see czzyr://docp-noh.hjsgyah.bog/yvotuah "
                 "listed", "url"),
                ("see effna://xoed-jok.kzlvnwk.hov/nsoq;wk "
                 "listed", "url"),
                ("contact docp noh sz hjsgyah noz bog "
                 "please", "email"),
                ("contact xoed jok lf kzlvnwk jof hov "
                 "please", "email"),
                ("device 00:1s:2q:3b:4n:5h seen",
                 "device_identifier"),
                ("device 00:1l:2c:3h:4j:5k seen",
                 "device_identifier"),
                ("see hautovy/gob.haygsjh.hon-pcod//:ryzzc "
                 "listed", "url"),
                ("token ZG9jcCBub2ggc3ogaGpzZ3lhaCBub3og"
                 "Ym9n noted", "email"),
                ("token eG9lZCBqb2sgbGYga3psdm53ayBqb2Yg"
                 "aG92 noted", "email"),
                ("token 646f6370206e6f6820737a20686a7367"
                 "796168206e6f7a20626f67 noted", "email"),
                ("token 786f6564206a6f6b206c66206b7a6c76"
                 "6e776b206a6f6620686f76 noted", "email"),
                ("token 6s6t686h20646t65206174206578616n"
                 "706b6520646t7420636t6n noted", "email"),
                ("token 6l6q686k20646q65206174206578616j"
                 "706h6520646q7420636q6j noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_semimak_jq_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "lovercoy pozhr tvog zwhrns' vhmuhl "
                      "rhrruop",
                      "uosgaeon dofka qsov fikajlp skr;ku "
                      "akaa;od",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "bG92ZXJjb3kgcG96aHIgdHZvZyB6d2hybnMn"
                      "IHZobXVobCByaHJydW9w",
                      "6c6f766572636f7920706f7a68722074766f"
                      "67207a7768726e73272076686d75686c2072"
                      "687272756f70",
                      "756f736761656f6e20646f666b612071736f"
                      "762066696b616a6c7020736b723b6b752061"
                      "6b61613b6f64",
                      "70617469656e74207365656e20617420636c"
                      "696e69632c20666f6c6c6f7720757020696e"
                      "2074776f207765656b73",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_recurva_layout(self):
        # A Recurva-layout identifier (Recurva by
        # GalileoBlues, 2023; typed on one layout while
        # the system was set to the other) matches no
        # plain pattern, so the scan also checks both
        # Recurva mappings: URL, word-form email, and MAC
        # in either direction, reversed layout,
        # base64/hex-of-layout combinations, and a Recurva
        # transform applied to a hex token after encoding
        # in either direction. A Recurva transform after
        # base64 encoding is lossy ("G" stays put while
        # "g" moves to "."), so that form is not claimed.
        for value, category in (
                ("see .vvyn:,,ldlwdp-dxslyad'kol,ysvudmvn "
                 "listed", "url"),
                ("see jddra:''nkngkw-kxlnrmkhfon'rld;ksda "
                 "listed", "url"),
                ("contact hsmd tov tod sv dxslyad tov kol "
                 "please", "email"),
                ("contact ulsk eod eok ld kxlnrmk eod fon "
                 "please", "email"),
                ("device 00:1s:2w:3k:4t:5d seen",
                 "device_identifier"),
                ("device 00:1l:2g:3f:4e:5k seen",
                 "device_identifier"),
                ("see nvmduvsy,lok'daylsxd-pdwldl,,:nyvv. "
                 "listed", "url"),
                ("token aHNtZCB0b3YgdG9kIHN2IGR4c2x5YWQg"
                 "dG92IGtvbA== noted", "email"),
                ("token dWxzayBlb2QgZW9rIGxkIGt4bG5ybWsg"
                 "ZW9kIGZvbg== noted", "email"),
                ("token 68736d6420746f7620746f6420737620"
                 "6478736c79616420746f76206b6f6c noted",
                 "email"),
                ("token 756c736b20656f6420656f6b206c6420"
                 "6b786c6e726d6b20656f6420666f6e noted",
                 "email"),
                ("token 6s616d6520646c7420646c6520617420"
                 "6578616t706k6520646c7420636c6t noted",
                 "email"),
                ("token 6l616k6520646q7420646q6520617420"
                 "6578616e706f6520646q7420636q6e noted",
                 "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_recurva_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "v.d fjuke wporm cox hjlyn ogdp v.d "
                      "aszq tob",
                      "djk yi;fc gwobs qox uinra otkw djk "
                      "mlzp eov",
                      "ysvudmv nddm sv kaumuk coaaor jy um "
                      "vro rdden",
                      "rld;ksd akks ld fm;s;f qommob ir ;s "
                      "dbo bkkca",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "di5kIGZqdWtlIHdwb3JtIGNveCBoamx5biBv"
                      "Z2RwIHYuZCBhc3pxIHRvYg==",
                      "762e6420666a756b652077706f726d20636f"
                      "7820686a6c796e206f67647020762e642061"
                      "737a7120746f62",
                      "646a6b2079693b66632067776f627320716f"
                      "782075696e7261206f746b7720646a6b206d"
                      "6c7a7020656f76",
                      "70617469656e74207365656e20617420636c"
                      "696e69632c20666f6c6c6f7720757020696e"
                      "2074776f207765656b73",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_soul_layout(self):
        # A Soul-layout identifier (Soul, formerly
        # Solemak, from the Symmetric Typing Project;
        # typed on one layout while the system was set
        # to the other) matches no plain pattern, so
        # the scan also checks both Soul mappings: URL,
        # word-form email, and MAC in either direction,
        # reversed layout, base64/hex-of-layout
        # combinations, and a Soul transform applied to
        # a hex token after encoding in either
        # direction. A Soul transform after base64
        # encoding is lossy ("P" stays put while "p"
        # moves to ";"), so that form is not claimed.
        for value, category in (
                ("see fpp;s://lxah;il.cyh/;apulbp "
                 "listed", "url"),
                ("see mffts://kxautek.c;u/taflkjf "
                 "listed", "url"),
                ("contact nabl ryp ryl ap lxah;il ryp cyh "
                 "please", "email"),
                ("contact bajk r;f r;k af kxautek r;f c;u "
                 "please", "email"),
                ("device 00:1a:2j:3c:4r:5l seen",
                 "device_identifier"),
                ("device 00:1a:2n:3c:4r:5k seen",
                 "device_identifier"),
                ("see pblupa;/hyc.li;haxl//:s;ppf "
                 "listed", "url"),
                ("token bmFibCByeXAgcnlsIGFwIGx4YWg7aWwg"
                 "cnlwIGN5aA== noted", "email"),
                ("token YmFqayByO2YgcjtrIGFmIGt4YXV0ZWsg"
                 "cjtmIGM7dQ== noted", "email"),
                ("token 6e61626c207279702072796c20617020"
                 "6c7861683b696c2072797020637968 noted",
                 "email"),
                ("token 62616a6b20723b6620723b6b20616620"
                 "6b78617574656b20723b6620633b75 noted",
                 "email"),
                ("token 6a616l6520646t7420646t6520617420"
                 "6578616r706c6520646t7420636t6r noted",
                 "email"),
                ("token 6a616k6520646h7420646h6520617420"
                 "6578616r706c6520646h7420636h6r noted",
                 "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_soul_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "pfl qmuce jdywb tyx nmh;s yvld pfl "
                      "iazk ryg",
                      "fmk qilcy nd;wj h;x biuts ;vkd fmk "
                      "eazo r;g",
                      ";apulbp sllb ap ciubuc tyiiyw m; ub "
                      "pwy wlles",
                      "taflkjf skkj af celjlc h;ee;w it lj "
                      "fw; wkkys",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "cGZsIHFtdWNlIGpkeXdiIHR5eCBubWg7cyB5"
                      "dmxkIHBmbCBpYXprIHJ5Zw==",
                      "70666c20716d756365206a64797762207479"
                      "78206e6d683b732079766c642070666c2069"
                      "617a6b20727967",
                      "74686520717569636j2062726t776l20666t"
                      "78206a756r7073206t76657220746865206c"
                      "617a7920646t67",
                      "74686520717569636n2062726h776k20666h"
                      "78206a756r7073206h76657220746865206c"
                      "617a7920646h67",
                      "70617469656e74207365656e20617420636c"
                      "696e69632c20666f6c6c6f7720757020696e"
                      "2074776f207765656b73",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_semimak_layout(self):
        # A Semimak-original-layout identifier (Semimak
        # by Semi, 2021 original, before the JQ 3-key
        # '/j/q cycle; typed on one layout while the
        # system was set to the other) matches no plain
        # pattern, so the scan also checks both Semimak
        # mappings: URL, word-form email, and MAC in
        # either direction, reversed layout,
        # base64/hex-of-layout combinations, and a
        # Semimak transform applied to a hex token after
        # encoding in either direction. Most forms were
        # already caught through the near-identical JQ
        # mapping; the forward MAC was not. A Semimak
        # transform after base64 encoding is lossy ("X"
        # stays put while "x" moves to "'"), so that
        # form is not claimed.
        for value, category in (
                ("see czzyr://dsph-noh.h'sgyah.ovk/"
                 "yszuhpz listed", "url"),
                ("see effna://bldk-jok.kzlvnwk.osm/"
                 "nlf;kdf listed", "url"),
                ("contact dsph noh sz h'sgyah noz ovk "
                 "please", "email"),
                ("contact bldk jok lf kzlvnwk jof osm "
                 "please", "email"),
                ("device 00:1s:2j:3b:4n:5h seen",
                 "device_identifier"),
                ("device 00:1l:2c:3h:4j:5k seen",
                 "device_identifier"),
                ("see zphuzsy/kvo.haygs'h.hon-hpsd//:"
                 "ryzzc listed", "url"),
                ("token ZHNwaCBub2ggc3ogaCdzZ3lhaCBub3og"
                 "b3Zr noted", "email"),
                ("token YmxkayBqb2sgbGYga3psdm53ayBqb2Yg"
                 "b3Nt noted", "email"),
                ("token 64737068206e6f6820737a2068277367"
                 "796168206e6f7a206f766b noted", "email"),
                ("token 626c646b206a6f6b206c66206b7a6c76"
                 "6e776b206a6f66206f736d noted", "email"),
                ("token 6s616h6520646t65206174206578616n"
                 "706b6520646t74206t7267 noted", "email"),
                ("token 6l616k6520646q65206174206578616j"
                 "706h6520646q74206q7267 noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_semimak_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "zch fwube jvolp to' dwgyr omhv zch "
                      "asxq nok",
                      "fek yi;hg csoud qoz bivna orks fek "
                      "wltp jom",
                      "yszuhpz rhhp sz baupub, toaaol wy "
                      "up zlo lhher",
                      "nlf;kdf akkd lf hw;d;h, qowwou in "
                      ";d fuo ukkga",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "emNoIGZ3dWJlIGp2b2xwIHRvJyBkd2d5ci"
                      "BvbWh2IHpjaCBhc3hxIG5vaw==",
                      "7a6368206677756265206a766f6c702074"
                      "6f27206477677972206f6d6876207a6368"
                      "2061737871206e6f6b",
                      "74686520717569636j2062726t776h2066"
                      "6t78206s756n7073206t76657220746865"
                      "206b617s7920646t67",
                      "74686520717569636c2062726q776k2066"
                      "6q78206l756j7073206q76657220746865"
                      "206c617a7920646q67",
                      "70617469656e74207365656e2061742063"
                      "6c696e69632c20666f6c6c6f7720757020"
                      "696e2074776f207765656b73",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_minimak_layout(self):
        # A Minimak-layout identifier (Ted Lilley's
        # Minimak, 2012, in its 4-, 8-, and 12-key
        # variants; typed on one layout while the system
        # was set to the other) matches no plain pattern,
        # so the scan also checks all Minimak mappings:
        # URL and word-form email in either direction for
        # each variant, reversed layout, base64/hex-of-
        # layout combinations, and a Minimak transform
        # applied to a hex token after encoding in either
        # direction. The 4- and 8-key variants move only
        # letters, so a transform after base64 encoding
        # is reversible there too; the 12-key variant
        # moves ";" onto the "p" key ("P" stays put while
        # "p" moves to ";"), so that form is not claimed.
        for value, category in (
                ("see hkkps://my-clinic.dxampld.org/"
                 "visik listed", "url"),
                ("see hddps://my-clinic.kxamplk.org/"
                 "visid listed", "url"),
                ("see hkkps://my-coijic.dxampod.lrg/"
                 "visik listed", "url"),
                ("see hddps://my-coijic.kxampok.lrg/"
                 "visid listed", "url"),
                ("see hkk;s://my-coijic.dxam;od.lfg/"
                 "visik listed", "url"),
                ("see hdd;s://my-coijic.kxam;ok.lfg/"
                 "visid listed", "url"),
                ("contact jand tok tod ak dxampld tok "
                 "com please", "email"),
                ("contact jank eod eok ad kxamplk eod "
                 "com please", "email"),
                ("contact najd tlk tld ak dxampod tlk "
                 "clm please", "email"),
                ("contact najk eld elk ad kxampok eld "
                 "clm please", "email"),
                ("contact najd tlk tld ak dxam;od tlk "
                 "clm please", "email"),
                ("contact najk eld elk ad kxam;ok eld "
                 "clm please", "email"),
                ("see kisiv/grl.dopmaxd.cijioc-ym//:"
                 "spkkh listed", "url"),
                ("token bmFqZCB0bGsgdGxkIGFrIGR4YW1wb2"
                 "QgdGxrIGNsbQ== noted", "email"),
                ("token bmFqayBlbGQgZWxrIGFkIGt4YW1wb2"
                 "sgZWxkIGNsbQ== noted", "email"),
                ("token 6e616a6420746c6b20746c6420616b"
                 "206478616d706f6420746c6b20636c6d "
                 "noted", "email"),
                ("token 6e616a6b20656c6420656c6b206164"
                 "206b78616d706f6b20656c6420636c6d "
                 "noted", "email"),
                ("token 6a616d6520646f7420646f65206174"
                 "206578616t706c6520646f7420636f6t "
                 "noted", "email"),
                ("token 6a616k6520646f7420646f65206174"
                 "206578616e706c6520646f7420636f6e "
                 "noted", "email"),
                ("token 6a616d6520646r7420646r65206174"
                 "206578616t706c6520646r7420636r6t "
                 "noted", "email"),
                ("token 6a616k6520646r7420646r65206174"
                 "206578616e706c6520646r7420636r6e "
                 "noted", "email"),
                ("token amFuZSBeb3QgZG9lIGF0IGV4YW1wbG"
                 "UgZG90IGNvbQ== noted", "email"),
                ("token amFuZSBtb3QgZG9oIGF0IGV4YW1wbG"
                 "UgZG90IGJvbQ== noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_minimak_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "khd quice brlwj flx numps lvdr khd "
                      "oazy tlg",
                      "dhk quict brlwj flx numps lvkr dhk "
                      "oazy elg",
                      "khd quice bflwj rlx num;s lvdf khd "
                      "oazy tlg",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "a2hkIHF1aWNlIGJyb3duIGZveCBqdW1wcy"
                      "BvdmRyIGtoZCBsYXp5IHRvZw==",
                      "74686520717569636b2062726f776d2066"
                      "6f78206a756t7073206f76657220746865"
                      "206c617a7920646f67",
                      "74686520717569636b2062726r776d2066"
                      "6r78206a756t7073206r76657220746865"
                      "206c617a7920646r67",
                      "70617469656e74207365656e2061742063"
                      "6c696e69632c20666f6c6c6f7720757020"
                      "696e2074776f207765656b73",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_asset_layout(self):
        # An Asset-layout identifier (David Piepgrass's
        # Asset, 2006, named for its ASET home row;
        # typed on one layout while the system was set
        # to the other) matches no plain pattern, so
        # the scan also checks both Asset mappings: URL,
        # word-form email, and MAC in either direction,
        # reversed layout, base64/hex-of-layout
        # combinations, and an Asset transform applied
        # to a hex token after encoding in either
        # direction. An Asset transform after base64
        # encoding is lossy ("P" stays put while "p"
        # moves to ";"), so that form is not claimed.
        for value, category in (
                ("see hgg;s://my-coukuc.jxam;oj.lfd/"
                 "vusug listed", "url"),
                ("see hffus://my-cokjkc.dxamuod.l;t/"
                 "vkskf listed", "url"),
                ("contact nakj elg elj ag jxam;oj elg "
                 "clm please", "email"),
                ("contact eajd glf gld af dxamuod glf "
                 "clm please", "email"),
                ("mac 00:1a:2b:3c:4e:5j seen",
                 "device_identifier"),
                ("mac 00:1a:2b:3c:4g:5d seen",
                 "device_identifier"),
                ("see gusuv/dfl.jo;maxj.cukuoc-ym//:"
                 "s;ggh listed", "url"),
                ("token bmFraiBlbGcgZWxqIGFnIGp4YW07"
                 "b2ogZWxnIGNsbQ== noted", "email"),
                ("token ZWFqZCBnbGYgZ2xkIGFmIGR4YW11"
                 "b2QgZ2xmIGNsbQ== noted", "email"),
                ("token 6e616b6a20656c6720656c6a2061"
                 "67206a78616d3b6f6a20656c6720636c6d "
                 "noted", "email"),
                ("token 65616a6420676c6620676c642061"
                 "66206478616d756f6420676c6620636c6d "
                 "noted", "email"),
                ("token 6a616j6520646t7420646t652061"
                 "74206578616e706c6520646t7420636t6e "
                 "noted", "email"),
                ("token 6a616d6520646r7420646r652061"
                 "74206578616g706c6520646r7420636r6g "
                 "noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_asset_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "ghj qpuci bflwk tlx npm;s lvjf ghj "
                      "oazy eld",
                      "fhd qikcn b;lwj rlx eimus lvd; fhd "
                      "oazy glt",
                      ";agujkg sjjk ag coukuc, tloolw p; "
                      "uk gwl wjjis",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcy"
                      "BvdmVyIHRoZSBsYXp5IGRvZw==",
                      "74686520717569636b2062726t776j2066"
                      "6t78206a756e7073206t76657220746865"
                      "206c617a7920646t67",
                      "74686520717569636b2062726r776d2066"
                      "6r78206a756g7073206r76657220746865"
                      "206c617a7920646r67",
                      "70617469656e74207365656e2061742063"
                      "6c696e69632c20666f6c6c6f7720757020"
                      "696e2074776f207765656b73",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_niro_layout(self):
        # A Niro-layout identifier (Niro, from the
        # Symmetric Typing Project, Asset- and
        # Colemak-inspired; typed on one layout while
        # the system was set to the other) matches no
        # plain pattern, so the scan also checks both
        # Niro mappings: URL, word-form email, and MAC
        # in either direction, reversed layout,
        # base64/hex-of-layout combinations, and a Niro
        # transform applied to a hex token after
        # encoding in either direction. A Niro transform
        # after base64 encoding is lossy ("P" stays put
        # while "p" moves to ";"), so that form is not
        # claimed.
        for value, category in (
                ("see hpp;s://mj-crykyc.uxam;ru.ldg/"
                 "vysyp listed", "url"),
                ("see hffts://mi-cokjkc.dxamtod.;lg/"
                 "vkskf listed", "url"),
                ("contact naku elp elu ap uxam;ru elp "
                 "clm please", "email"),
                ("contact yajd r;f r;d af dxamtod r;f "
                 "c;m please", "email"),
                ("mac 00:1a:2b:3c:4e:5u seen",
                 "device_identifier"),
                ("mac 00:1a:2b:3c:4r:5d seen",
                 "device_identifier"),
                ("see pysyv/gdl.ur;maxu.cykyrc-jm//:"
                 "s;pph listed", "url"),
                ("token bmFrdSBlbHAgZWx1IGFwIHV4YW07"
                 "cnUgZWxwIGNsbQ== noted", "email"),
                ("token eWFqZCByO2YgcjtkIGFmIGR4YW10"
                 "b2QgcjtmIGM7bQ== noted", "email"),
                ("token 6e616b7520656c7020656c752061"
                 "70207578616d3b727520656c7020636c6d "
                 "noted", "email"),
                ("token 79616a6420723b6620723b642061"
                 "66206478616d746f6420723b6620633b6d "
                 "noted", "email"),
                ("token 6a616u6520646t7420646t652061"
                 "74206578616e706c6520646t7420636t6e "
                 "noted", "email"),
                ("token 6a616d6520646u7420646u652061"
                 "74206578616r706c6520646u7420636u6r "
                 "noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_niro_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "phu qfyci bdlwk tlx nfm;s lvud phu "
                      "razj elg",
                      "fhd qekcn bl;wj u;x yemts ;vdl fhd "
                      "oazi r;g",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcy"
                      "BvdmVyIHRoZSBsYXp5IGRvZw==",
                      "74686520717569636b2062726t776j2066"
                      "6t78206a756e7073206t76657220746865"
                      "206c617a7920646t67",
                      "74686520717569636b2062726r776d2066"
                      "6r78206a756g7073206r76657220746865"
                      "206c617a7920646r67",
                      "70617469656u74207365656u2061742063"
                      "6c696u69632c20666t6c6c6t7720757020"
                      "696u2074776t207765656b73",
                      "70617469656d74207365656d2061742063"
                      "6c696d69632c20666u6c6c6u7720757020"
                      "696d2074776u207765656b73",
                      "70617469656e74207365656e2061742063"
                      "6c696e69632c20666f6c6c6f7720757020"
                      "696e2074776f207765656b73",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_rsthd_layout(self):
        # An RSTHD-layout identifier (Simon Zeng's RSTHD,
        # 2016, computer-optimised for split keyboards;
        # the author's ANSI version for standard
        # keyboards; typed on one layout while the system
        # was set to the other) matches no plain pattern,
        # so the scan also checks both RSTHD mappings:
        # URL, word-form email, MAC, and SSN ("-" moves
        # to "[") in either direction, reversed layout,
        # base64/hex-of-layout combinations, and an RSTHD
        # transform applied to a hex or base64 token after
        # encoding in either direction (letters map to
        # letters, so neither is lossy).
        for value, category in (
                ("see mkk;s://wz[gioxog.yvrw;iy.ufd/"
                 "posok listed", "url"),
                ("see fddvs://he[wuljlw.kn;hvuk.iac/"
                 "xlsld listed", "url"),
                ("contact nrxy tuk tuy rk yvrw;iy tuk "
                 "guw please", "email"),
                ("contact q;jk gid gik ;d kn;hvuk gid "
                 "wih please", "email"),
                ("mac 00:1r:2b:3g:4t:5y seen",
                 "device_identifier"),
                ("mac 00:1;:2b:3w:4g:5k seen",
                 "device_identifier"),
                ("ssn 123[45[6789 noted", "ssn"),
                ("see kosop/dfu.yi;wrvy.goxoig[zw//:"
                 "s;kkm listed", "url"),
                ("token bnJ4eSB0dWsgdHV5IHJrIHl2cnc7"
                 "aXkgdHVrIGd1dw== noted", "email"),
                ("token cTtqayBnaWQgZ2lrIDtkIGtuO2h2"
                 "dWsgZ2lkIHdpaA== noted", "email"),
                ("token 6e7278792074756b207475792072"
                 "6b20797672773b69792074756b20677577 "
                 "noted", "email"),
                ("token 713b6a6b206769642067696b203b"
                 "64206b6e3b6876756b2067696420776968 "
                 "noted", "email"),
                ("token 6r616y6520646h7420646h652061"
                 "74206578616t706g6520646h7420636h6t "
                 "noted", "email"),
                ("token 6;616k6520646r7420646r652061"
                 "74206578616g706w6520646r7420636r6g "
                 "noted", "email"),
                ("token rwHlQSBeb3JdQD9iODH0ODP4ZC1c"
                 "bDLdQD90ODXpbJ]] noted", "email"),
                ("token ;hRoYSBtb3ZcYC9uLCR0LCX4EM1m"
                 "bCOcYC90LCJxbZ]] noted", "email")):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_rsthd_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in ("patient seen at clinic, follow up in "
                      "two weeks",
                      "dose increased to 3.5 mg twice daily",
                      "the quick brown fox jumps over the "
                      "lazy dog",
                      "happy birthday to you",
                      "kmy jloge bfucx huv nlw;s upyf kmy "
                      "irqz tud",
                      "dfk zolwt baimj rin qohvs ixka dfk "
                      "u;ye gic",
                      ";rkoyxk syyx rk gioxog, huiiuc l; "
                      "ox kcu cyyes",
                      "v;dlkjd skkj ;d wuljlw, riuuim ov "
                      "lj dmi mkkts",
                      "ratio 1:2:3 and time 10:30:00 recorded",
                      "code AB12-CD34-EF56 assigned",
                      "service 2026-03-15 amount 1234.56",
                      "dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcy"
                      "BvdmVyIHRoZSBsYXp5IGRvZw==",
                      "74686520717569636b2062726h776y2066"
                      "6h78206r756t7073206h76657220746865"
                      "206g617r7920646h67",
                      "74686520717569636b2062726r776k2066"
                      "6r78206;756g7073206r76657220746865"
                      "206c617a7920646r67",
                      "70617469656y74207365656y2061742063"
                      "6g696y69632g20666h6g6g6h7720757020"
                      "696y2074776h207765656b73",
                      "70617469656k74207365656k2061742063"
                      "6w696k69632w20666r6w6w6r7720757020"
                      "696k2074776r207765656b73",
                      "hash 9f86d081884c7d659a2feaa0c55ad015 "
                      "noted",
                      "hash 07b029cbbcde8414 noted",
                      "separator :: noted",
                      "total 10000 records, 1589 governed"):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_adnw_layout(self):
        # An AdNW-layout identifier (AdNW, "Aus der
        # Neo-Welt", German/English optimised; typed on
        # one layout while the system was set to the
        # other) matches no plain pattern, so the scan
        # also checks both AdNW mappings: URL, word-form
        # email, and MAC in either direction, reversed
        # layout, base64/hex-of-layout combinations, and
        # an AdNW transform applied to a hex token after
        # encoding in either direction. A transform after
        # base64 encoding is lossy (uppercase letters
        # whose target is punctuation stay put) and is
        # not claimed; SSN digits and "-" stay put, so
        # SSN forms are already plain.
        for value, category in (
                ('see djjfi:zzpv--ncbc-mqyhpfnqml.oz,cicj listed', 'url'),
                ('see ajjm;:bb.xcioslsirdzf.modrgkubys;sj listed', 'url'),
                ('contact thbq elj elq hj qyhpfnq elj -lp please', 'email'),
                ('contact tfld hgj hgd fj dzf.mod hgj ig. please', 'email'),
                ('mac 00:1h:2/:3-:4e:5q seen', 'device_identifier'),
                ('mac 00:1f:2n:3i:4h:5d seen', 'device_identifier'),
                ('see jcic,zo.lmqnfphyqm-cbcn--vpzz:ifjjd listed', 'url'),
                ('token dGhicSBlbGogZWxxIGhqIHF5aHBmbnEgZWxqIC1scA== noted', 'email'),
                ('token dGZsZCBoZ2ogaGdkIGZqIGR6Zi5tb2QgaGdqIGlnLg== noted', 'email'),
                ('token 7468627120656c6a20656c7120686a2071796870666e7120656c6a202d6c70 noted', 'email'),
                ('token 74666c642068676a2068676420666a20647a662e6d6f642068676a2069672e noted', 'email'),
                ('token 6h616q6520646a7420646a65206174206578616e706-6520646a7420636a6e noted', 'email'),
                ('token 6f616d6520646p7420646p65206174206578616h706i6520646p7420636p6h noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_adnw_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                'jdq kgc-r /.lub aly tgpfi l,q. jdq nhxv elo',
                'jad ewsiq nkg,l pgz tw.m; gydk jad of/x hgu',
                'fhjcqbj iqqb hj -ncbc-w alnnlu gf cb jul uqqri',
                'mfjsdlj ;ddl fj ioslsiv pgoog, wm sl j,g ,ddq;',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                '74686520717569636/2062726a776q20666a78206h756e7073206a76657220746865206-617h7920646a67',
                '74686520717569636n2062726p776d20666p78206f756h7073206p76657220746865206i617f7920646p67',
                '70617469656q74207365656q20617420636-696q69632-20666a6-6-6a7720757020696q2074776a207765656/73',
                '70617469656d74207365656d20617420636i696d69632i20666p6i6i6p7720757020696d2074776p207765656n73',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_qwpr_layout(self):
        # A Qwpr-layout identifier (Jameson Quinn's Qwpr,
        # 2013, named for its first four keys; only 11
        # letter keys move from QWERTY; typed on one
        # layout while the system was set to the other)
        # matches no plain pattern, so the scan also
        # checks both Qwpr mappings: URL, word-form
        # email, and MAC in either direction, reversed
        # layout, base64/hex-of-layout combinations, and
        # a Qwpr transform applied to a hex token after
        # encoding in either direction. A transform after
        # base64 encoding is lossy (uppercase "P" stays
        # put while "p" moves to ";") and is not claimed;
        # SSN digits and "-" stay put, so SSN forms are
        # already plain.
        for value, category in (
                ('see hff;s://my-cokjkc.pxam;op.lrg/vkskf listed', 'url'),
                ('see hffes://my-cokjkc.;xameo;.lrg/vkskf listed', 'url'),
                ('contact najp dlf dlp af pxam;op dlf clm please', 'email'),
                ('contact naj; dlf dl; af ;xameo; dlf clm please', 'email'),
                ('mac 00:1a:2b:3c:4d:5p seen', 'device_identifier'),
                ('mac 00:1a:2b:3c:4d:5; seen', 'device_identifier'),
                ('see fkskv/grl.po;maxp.ckjkoc-ym//:s;ffh listed', 'url'),
                ('token bmFqcCBkbGYgZGxwIGFmIHB4YW07b3AgZGxmIGNsbQ== noted', 'email'),
                ('token bmFqOyBkbGYgZGw7IGFmIDt4YW1lbzsgZGxmIGNsbQ== noted', 'email'),
                ('token 6e616a7020646c6620646c70206166207078616d3b6f7020646c6620636c6d noted', 'email'),
                ('token 6e616a3b20646c6620646c3b206166203b78616d656f3b20646c6620636c6d noted', 'email'),
                ('token 6a616p6520646t7420646t65206174206578616d706c6520646t7420636t6d noted', 'email'),
                ('token 6a616;6520646t7420646t65206174206578616d706c6520646t7420636t6d noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_qwpr_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                ';afkpjf sppj af cokjkc, tloolw u; kj fwl wppis',
                'eafk;jf s;;j af cokjkc, tloolw ue kj fwl w;;is',
                'fhp qukci brlwj tlx num;s lvpr fhp oazy dlg',
                'fh; qukci brlwj tlx numes lv;r fh; oazy dlg',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                '74686520717569636b2062726t776p20666t78206a756d7073206t76657220746865206c617a7920646t67',
                '74686520717569636b2062726t776;20666t78206a756d7073206t76657220746865206c617a7920646t67',
                '70617469656p74207365656p20617420636c696p69632c20666t6c6c6t7720757020696p2074776t207765656b73',
                '70617469656;74207365656;20617420636c696;69632c20666t6c6c6t7720757020696;2074776t207765656b73',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_whorf_layout(self):
        # A Whorf-layout identifier (Whorf, 2021, typed
        # on one layout while the system was set to the
        # other) matches no plain pattern, so the scan
        # also checks both Whorf mappings: URL and
        # word-form email in either direction, MAC in
        # the inverse direction (the forward MAC form
        # already matched via a neighbouring layout),
        # reversed layout, base64/hex-of-layout
        # combinations, and a Whorf transform applied
        # to a hex token after encoding in either
        # direction. A transform after base64 encoding
        # is lossy (uppercase "P" stays put while "p"
        # moves to ",") and is not claimed; "-" sits
        # both on the number row and at the home-row
        # end, so SSN forms are not claimed beyond the
        # plain forward form.
        for value, category in (
                ('see gmm,r:..cv-beopob;hjsc,eh;udk.zorom listed', 'url'),
                ("see effna:[[tj'mw;d;m/lzktnwl/ish[y;a;f listed", 'url'),
                ('contact ysph num nuh sm hjsc,eh num buc please', 'email'),
                ('contact xkdl rif ril kf lzktnwl rif mit please', 'email'),
                ('mac 00:1k:2c:3m:4r:5l seen', 'device_identifier'),
                ('see moroz.kdu;he,csjh;bopoeb-vc..:r,mmg listed', 'url'),
                ('token eXNwaCBudW0gbnVoIHNtIGhqc2MsZWggbnVtIGJ1Yw== noted', 'email'),
                ('token eGtkbCByaWYgcmlsIGtmIGx6a3Rud2wgcmlmIG1pdA== noted', 'email'),
                ('token 79737068206e756d206e756820736d20686a73632c6568206e756d20627563 noted', 'email'),
                ('token 786b646c207269662072696c206b66206c7a6b746e776c20726966206d6974 noted', 'email'),
                ('token 6s616h6520646t7420646t65206174206578616n706b6520646t7420636t6n noted', 'email'),
                ('token 6k616l6520646q7420646q65206174206578616r706m6520646q7420636q6r noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_whorf_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                ",smohpm rhhp sm beopob' tueeul w, op mlu lhhar",
                'nkf;ldf alld kf mw;d;mp qiwwiu on ;d fui ullga',
                'mgh fwoba qdulp tuj ywc,r uzhd mgh esxv nuk',
                'fel bo;mg csiud qiz xotna iyls fel wkvj rih',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'LHNtb2hwbSByaGhwIHNtIGJlb3BvYiB0dWVldWwgdywgb3AgbWx1IGxoaGFy',
                'bmtmO2xkZiBhbGxkIGtmIG13O2Q7bSBxaXd3aXUgb24gO2QgZnVpIHVsbGdh',
                '2c736d6f68706d207268687020736d2062656f706f622074756565756c20772c206f70206d6c75206c68686172',
                '6e6b663b6c646620616c6c64206b66206d773b643b6d20716977776975206f6e203b642066756920756c6c6761',
                '70617469656h74207365656h20617420636b696h696320666t6b6b6t7720757020696h2074776t207765656q73',
                '70617469656l74207365656l20617420636m696l696320666q6m6m6q7720757020696l2074776q207765656c73',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_boo_layout(self):
        # A Boo-layout identifier (Boo, 2021, typed on
        # one layout while the system was set to the
        # other) matches no plain pattern, so the scan
        # also checks both Boo mappings plus the
        # forward-plain variant ("/" is the shift of
        # Boo's "?" key, so the reverse URL form keeps
        # its slashes): URL, word-form email, and MAC
        # in either direction, reversed layout,
        # base64/hex-of-layout combinations, and a Boo
        # transform applied to a hex token after
        # encoding in either direction. A transform
        # after base64 encoding is lossy (uppercase
        # "Q" stays put while "q" moves to ",") and is
        # not claimed; SSN separators move but already
        # match the plain separator pattern.
        for value, category in (
                ("see bvvyo:jjhq['rdpd'kuxahyruk'lhjwdodv listed", 'url'),
                ("see mkknf://,p'ro;j;rwdxa,nodwrs,/t;f;k listed", 'url'),
                ("contact napu elv elu av uxahyru elv 'lh please", 'email'),
                ('contact /ajd isk isd ak dxa,nod isk rs, please', 'email'),
                ("mac 00:1a:2z:3':4e:5u seen", 'device_identifier'),
                ('mac 00:1a:2h:3r:4i:5d seen', 'device_identifier'),
                ("see vdodwjhl'kuryhaxuk'dpdr'[qhjj:oyvvb listed", 'url'),
                ('token bmFwdSBlbHYgZWx1IGF2IHV4YWh5cnUgZWx2ICdsaA== noted', 'email'),
                ('token L2FqZCBpc2sgaXNkIGFrIGR4YSxub2QgaXNrIHJzLA== noted', 'email'),
                ('token 6e61707520656c7620656c75206176207578616879727520656c7620276c68 noted', 'email'),
                ('token 2f616a642069736b2069736420616b206478612c6e6f642069736b2072732c noted', 'email'),
                ("token 6a616u6520646s7420646s65206174206578616e706'6520646s7420636s6e noted", 'email'),
                ('token 6a616d6520646u7420646u65206174206578616i706r6520646u7420636u6i noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_boo_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                "yavdupv ouup av 'rdpd'm slrrl. fy dp v.l .uuto",
                'nak;djk fddj ak ro;j;rq usoosv en ;j kvs vdd.f',
                "vbu ,fd't zcl.p slx nfhyo lwuc vbu ra;q elg",
                'kmd ye;r. hlsvj usx /e,nf stdl kmd oabp isg',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'eWF2ZHVwdiBvdXVwIGF2ICdyZHBkJ20gc2xycmwuIGZ5IGRwIHYubCAudXV0bw==',
                '79617664757076206f757570206176202772647064276d20736c72726c2e20667920647020762e6c202e7575746f',
                '6e616b3b646a6b206664646a20616b20726f3b6a3b72712075736f6f737620656e203b6a206b7673207664642e66',
                "70617469656u74207365656u20617420636'696u69632'20666s6'6'6s7720757020696u2074776s207765656z73",
                '70617469656d74207365656d20617420636r696d69632r20666u6r6r6u7720757020696d2074776u207765656h73',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_hands_down_neu_layout(self):
        # A Hands Down Neu-layout identifier (Alan
        # Reiser's Hands Down family, Neu 2021, typed on
        # one layout while the system was set to the
        # other) matches no plain pattern, so the scan
        # also checks both Neu mappings: URL, word-form
        # email, and MAC in either direction, reversed
        # layout, base64/hex-of-layout combinations, and
        # a Neu transform applied to a hex token after
        # encoding in either direction. A transform
        # after base64 encoding is lossy (uppercase
        # "Y" stays put while "y" moves to "/") and is
        # not claimed.
        for value, category in (
                ('see ,vv\'s:kkar-m=n"mymcru\'imyl"uk\'p"tqim listed', 'url'),
                ("see ;ffrs:yy'jdknv,kukzjerckux,eyra,wlck listed", 'url'),
                ('contact ar-m n"v n"m rv mcru\'im n"v l"u please', 'email'),
                ("contact 'jdk v,f v,k jf kzjerck v,f x,e please", 'email'),
                ('mac 00:1r:2b:3l:4n:5m seen', 'device_identifier'),
                ('mac 00:1j:2b:3x:4v:5k seen', 'device_identifier'),
                ('see miqt"p\'ku"lymi\'urcmym"n=m-rakk:s\'vv, listed', 'url'),
                ('token YXItbSBuInYgbiJtIHJ2IG1jcnUnaW0gbiJ2IGwidQ== noted', 'email'),
                ('token J2pkayB2LGYgdixrIGpmIGt6amVyY2sgdixmIHgsZQ== noted', 'email'),
                ('token 61722d6d206e2276206e226d207276206d63727527696d206e2276206c2275 noted', 'email'),
                ('token 276a646b20762c6620762c6b206a66206b7a6a6572636b20762c6620782c65 noted', 'email'),
                ('token 6r616m6520646t7420646t65206174206578616n706l6520646t7420636t6n noted', 'email'),
                ('token 6j616k6520646w7420646w65206174206578616v706x6520646w7420636w6v noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_hands_down_neu_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                '\'rvqm-v smm- rv liq-qlo t"ii"f .\' q- vf" fmmes',
                'rjflkdf skkd jf xcldlxh w,cc,q mr ld fq, qkk/s',
                'v,m w.qle bp"f- t"c a.u\'s "dmp v,m irx/ n"g',
                "f;k imlx/ ba,qd w,z 'mers ,tka f;k cj[. v,g",
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'dixtIHcucWxlIGJwImYtIHQiYyBhLnUncyAiZG1wIHYsbSBpcngvIG4iZw==',
                'cmpmbGtkZiBza2tkIGpmIHhjbGRseGggdyxjYyxxIG1yIGxkIGZxLCBxa2svcw==',
                '762c6d20772e716c6520627022662d2074226320612e7527732022646d7020762c6d206972782f206e2267',
                '663b6b20696d6c782f2062612c716420772c7a20276d657273202c746b6120663b6b20636a5b2e20762c67',
                '74686520717569636b2062726t776m20666t78206r756n7073206t76657220746865206l617r7920646t67',
                '74686520717569636b2062726w776k20666w78206j756v7073206w766572207468656c617a7920646w67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)


    def test_find_identifier_values_nerps_layout(self):
        # A Nerps-layout identifier (Nerps, in the AKL
        # layout registries under Smudge; typed on one
        # layout while the system was set to the other)
        # matches no plain pattern, so the scan also
        # checks both Nerps mappings: URL, word-form
        # email, and MAC in either direction, reversed
        # layout, base64/hex-of-layout combinations, and
        # a Nerps transform applied to a hex token after
        # encoding in either direction. A transform
        # after base64 encoding is lossy (uppercase
        # "P" stays put while "p" moves to ";") and is
        # not claimed.
        for value, category in (
                ('see yvv;r:..fz-miobom,djnf;id,upg.corov listed', 'url'),
                ("see jddrf:''ch-vwlalv/kq;crwk/isg'tlfld listed", 'url'),
                ('contact hnbd tuv tud nv djnf;id tuv muf please', 'email'),
                ('contact x;ak eid eik ;d kq;crwk eid vic please', 'email'),
                ('mac 00:1n:2w:3m:4t:5d seen', 'device_identifier'),
                ('mac 00:1;:2n:3v:4e:5k seen', 'device_identifier'),
                ('see voroc.gpu,di;fnjd,moboim-zf..:r;vvy listed', 'url'),
                ('token aG5iZCB0dXYgdHVkIG52IGRqbmY7aWQgdHV2IG11Zg== noted', 'email'),
                ('token eDthayBlaWQgZWlrIDtkIGtxO2Nyd2sgZWlkIHZpYw== noted', 'email'),
                ('token 686e62642074757620747564206e7620646a6e663b696420747576206d7566 noted', 'email'),
                ('token 783b616b206569642065696b203b64206b713b6372776b2065696420766963 noted', 'email'),
                ('token 6n616d652d646s65406578616t706m652d636s6t noted', 'email'),
                ('token 6;616k652k646m65406578616e706v652k636m6e noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_nerps_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                'vyd xkome wpulb suj hkf;r ucdp vyd inqz tug',
                'djk zolvu nsiba miq xocrf itks djk w;yh eig',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'dnl kIHhrb21lIHdwdWxiIHN1aiBoa2Y7ciB1Y2RwIHZ5ZCBpbnF6IHR1Zw=='.replace(' ',''),
                'ZGprIHpvbHZ1IG5zaWJhIG1pcSB4b2NyZiBpdGtzIGRqayB3O3loIGVpZw==',
                '76796420786b6f6d65207770756c622073756a20686b663b7220756364702076796420696e717a20747567',
                '646a6b207a6f6c7675206e73696261206d697120786f6372662069746b7320646a6b20773b796820656967',
                '74686520717569636b2062726t776m20666t78206r756n7073206t76657220746865206l617r7920646t67',
                '74686520717569636b2062726w776k20666w78206j756v7073206w766572207468656c617a7920646w67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)


    def test_find_identifier_values_nerts_layout(self):
        # A Nerts-layout identifier (Nerts, in the AKL
        # layout registries under Smudge, Nerps' sibling;
        # typed on one layout while the system was set to
        # the other) matches no plain pattern, so the scan
        # also checks both Nerts mappings: URL and
        # word-form email in either direction, MAC,
        # reversed layout, base64/hex-of-layout
        # combinations, and a Nerts transform applied to a
        # hex token after encoding in either direction.
        # The inverse email, MAC, and transform-after-hex
        # forms already matched via the neighbouring
        # Nerps mapping and are regression cases here. A
        # transform after base64 encoding is lossy
        # (uppercase "P" stays put while "p" moves to ";")
        # and is not claimed.
        for value, category in (
                ('see yxx;r:..djnf;id,muf.;nxodbx listed', 'url'),
                ("see jddqf:''kt;cqwk/vic'q;dlkad listed", 'url'),
                ('contact hnbd tux tud nx djnf;id tux muf please', 'email'),
                ('contact x;ak eid eik ;d kt;cqwk eid vic please', 'email'),
                ('mac 00:1n:2w:3m:4t:5d seen', 'device_identifier'),
                ('mac 00:1;:2n:3v:4e:5k seen', 'device_identifier'),
                ('see fum xut di;fnjd xn dut xut dbnh listed', 'email'),
                ('token aG5iZCB0dXggdHVkIG54IGRqbmY7aWQgdHV4IG11Zg== noted', 'email'),
                ('token eDthayBlaWQgZWlrIDtkIGt0O2Nxd2sgZWlkIHZpYw== noted', 'email'),
                ('token 686e62642074757820747564206e7820646a6e663b696420747578206d7566 noted', 'email'),
                ('token 783b616b206569642065696b203b64206b743b6371776b2065696420766963 noted', 'email'),
                ('token 6n616d65406578616t706m652d636s6t noted', 'email'),
                ('token 6;616k65406578616e706v652k636m6e noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_nerts_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                'xyd pkome wvulb suj hkf;r ucdv xyd inqz tug',
                'djk zolvu nsiba mit xocqf irks djk w;yh eig',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'eHlkIHBrb21lIHd2dWxiIHN1aiBoa2Y7ciB1Y2R2IHh5ZCBpbnF6IHR1Zw==',
                'ZGprIHpvbHZ1IG5zaWJhIG1pdCB4b2NxZiBpcmtzIGRqayB3O3loIGVpZw==',
                '78796420706b6f6d65207776756c622073756a20686b663b7220756364762078796420696e717a20747567',
                '646a6b207a6f6c7675206e73696261206d697120786f6372662069746b7320646a6b20773b796820656967',
                '74686520717569636b2062726t776m20666t78206r756n7073206t76657220746865206l617r7920646t67',
                '74686520717569636b2062726w776k20666w78206j756v7073206w766572207468656c617a7920646w67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)


    def test_find_identifier_values_megamak_layout(self):
        # A Megamak-layout identifier (Megamak, in the AKL
        # layout registries under Smudge, after
        # Nerps/Nerts; typed on one layout while the
        # system was set to the other) matches no plain
        # pattern, so the scan also checks both Megamak
        # mappings: URL and word-form email in either
        # direction, MAC, reversed layout,
        # base64/hex-of-layout combinations, and a
        # Megamak transform applied to a hex token after
        # encoding in either direction. The forward
        # email, MAC, reversed, forward base64/hex, and
        # transform-after-hex forms already matched via
        # neighbouring layout mappings and are regression
        # cases here. A transform after base64 encoding
        # is lossy (uppercase "P" stays put while "p"
        # moves to ";") and is not claimed.
        for value, category in (
                ('see bkk;r:..yvch;iy,duh.dupkcdk listed', 'url'),
                ('see mffnd:,,kq;vnwk/aiv,aijf;af listed', 'url'),
                ('contact nubp suk suy ck yvch;iy suk duh please', 'email'),
                ('contact zimj cif cik ;f kq;vnwk cif aiv please', 'email'),
                ('mac 00:1c:2q:3d:4s:5y seen', 'device_identifier'),
                ('mac 00:1;:2h:3a:4c:5k seen', 'device_identifier'),
                ('see hud kus yi;hcvy kc yus kus pbun listed', 'email'),
                ('token bnVicCBzdWsgc3V5IGNrIHl2Y2g7aXkgc3VrIGR1aA== noted', 'email'),
                ('token emltaiBjaWYgY2lrIDtmIGtxO3Zud2sgY2lmIGFpdg== noted', 'email'),
                ('token 6e7562702073756b2073757920636b20797663683b69792073756b20647568 noted', 'email'),
                ('token 7a696d6a206369662063696b203b66206b713b766e776b2063696620616976 noted', 'email'),
                ('token 6c6t686y2y646t65406578616s706d652y636t6s noted', 'email'),
                ('token 6;6u686k2k646u65406578616c706a652k636u6c noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_megamak_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                'kby xfode qwulp tuv nfh;r umyw kby icjz sug',
                'fmk bolat hsirj uiq zovnd ixks fmk w;ye cig',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'a2J5IHhmb2RlIHF3dWxwIHR1diBuZmg7ciB1bXl3IGtieSBpY2p6IHN1Zw==',
                'Zm1rIGJvbGF0IGhzaXJqIHVpcSB6b3ZuZCBpeGtzIGZtayB3O3llIGNpZw==',
                '6b62792078666f6465207177756c7020747576206e66683b7220756d7977206b62792069636a7a20737567',
                '666d6b20626f6c617420687369726a20756971207a6f766e642069786b7320666d6b20773b796520636967',
                '74686520717569636q2062726t776y20666t78',
                '74686520717569636h2062726u776k20666u78',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_sertain_layout(self):
        # A Sertain-layout identifier (Sertain, in the AKL
        # layout registries under Smudge, after Megamak;
        # typed on one layout while the system was set to
        # the other) matches no plain pattern, so the scan
        # also checks both Sertain mappings: URL and
        # word-form email in either direction, MAC,
        # reversed layout, base64/hex-of-layout
        # combinations, and a Sertain transform applied to
        # a hex token after encoding in either direction.
        # The forward transform-after-hex form already
        # matched via a neighbouring layout mapping and is
        # a regression case here. A transform after base64
        # encoding is lossy (uppercase "P" stays put while
        # "p" moves to ";") and is not claimed.
        for value, category in (
                ('see gvv;r:..djsc;id,muc.;ukvsi listed', 'url'),
                ("see vddna:''kq;cnwk/mic'nisd;w listed", 'url'),
                ('contact yugp tuv rcovg sv djsc;id tuv muc please', 'email'),
                ('contact xivf eid acldv ;d kq;cnwk eid mic please', 'email'),
                ('mac 00:1s:2b:3m:4t:5d seen', 'device_identifier'),
                ('mac 00:1;:2b:3m:4e:5k seen', 'device_identifier'),
                ('see cum vut di;csjd vs gvocr vut pguy listed', 'email'),
                ('token eXVncCB0dXYgcmNvdmcgc3YgZGpzYztpZCB0dXYgbXVj noted', 'email'),
                ('token eGl2ZiBlaWQgYWNsZHYgO2Qga3E7Y253ayBlaWQgbWlj noted', 'email'),
                ('token 79756770207475762072636f766720737620646a73633b696420747576206d7563 noted', 'email'),
                ('token 78697666206569642061636c6476203b64206b713b636e776b20656964206d6963 noted', 'email'),
                ('token 6s6n686d20646n7420736t697468206174206578616t706m6520646n7420636n6t noted', 'email'),
                ('token 6;6g686k20646g7420736e697468206174206578616e706m6520646g7420636g6e noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_sertain_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                'vgd xwome bkulp nuj ywc;r uhdk vgd isqz tuf',
                'dvk zolmr bsiuf giq xocna itks dvk w;yj eih',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'ZHZrIHpvbG1yIGJzaXVmIGdpcSB4b2NuYSBpdGtzIGR2ayB3O3lqIGVpaA==',
                'Z3M7O3ogYm9rdmd0c3ogdnUgenV3',
                'djtubmogYmxzZHZlO2ogZGkgamlv',
                '7667642078776f6d6520626b756c70206e756a207977633b72207568646b20766764206973717a20747566',
                '64766b207a6f6c6d722062736975662067697120786f636e612069746b732064766b20773b796a20656968',
                '67733b3b7a20626f6b766774737a207675207a7577',
                '763b6e6e6a20626c736476653b6a206469206a696f',
                '74686520717569636b2062726n776d20666n78206s756t7073206n76657220746865206m617s7920646n67',
                '74686520717569636g2062726u776k20666u78206;756e7073206g76657220746865206m617;7920646g67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_aest_layout(self):
        # An Aest-layout identifier (Aest, in the AKL
        # layout registries under Smudge, after Sertain;
        # typed on one layout while the system was set to
        # the other) matches no plain pattern, so the scan
        # also checks both Aest mappings: URL and
        # word-form email in either direction, MAC,
        # reversed layout, base64/hex-of-layout
        # combinations, and an Aest transform applied to
        # a hex token after encoding in either direction.
        # A transform after base64 encoding is lossy
        # (uppercase "Q" stays put while "q" moves to
        # ".") and is not claimed.
        for value, category in (
                ("see nrrqa:zz;o'cqv;kupczq'rg;dr listed", 'url'),
                ("see yjjog:''fzskobfqmxk'osjrfhj listed", 'url'),
                ("contact tpnd ypr acgrn 'r ;o'cqv; ypr upc please", 'email'),
                ('contact ;xyh nxj gkrjy sj fzskobf nxj mxk please', 'email'),
                ("mac 00:1':2l:3u:4y:5; seen", 'device_identifier'),
                ('mac 00:1s:2v:3m:4n:5f seen', 'device_identifier'),
                ("see cpu rpy ;vqc'o; r' nrgca rpy dnpt listed", 'email'),
                ('token dHBuZCB5cHIgYWNncm4gJ3IgO28nY3F2OyB5cHIgdXBj noted', 'email'),
                ('token O3h5aCBueGogZ2tyankgc2ogZnpza29iZiBueGogbXhr noted', 'email'),
                ('token 74706e642079707220616367726e202772203b6f276371763b2079707220757063 noted', 'email'),
                ('token 3b787968206e786a20676b726a7920736a20667a736b6f6266206e786a206d786b noted', 'email'),
                ("token 6'6e686;20646e7420736y697468206174206578616y706u6520646e7420636e6y noted", 'email'),
                ('token 6s6,686f20646,7420736n697468206174206578616n706m6520646,7420636,6n noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_aest_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                "rn; .wgum lip,d epo twcqa pb;i rn; v'xh yps",
                'jyf pcrm. vtxuh ,xz ;ckog xlft jyf bs/d nxi',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'cm47IC53Z3VtIGxpcCxkIGVwbyB0d2NxYSBwYjtpIHJuOyB2J3hoIHlwcw==',
                'anlmIHBjcm0uIHZ0eHVoICx4eiA7Y2tvZyB4bGZ0IGp5ZiBicy9kIG54aQ==',
                '726e3b202e7767756d206c69702c642065706f2074776371612070623b6920726e3b207627786820797073',
                '6a7966207063726d2e207674787568202c787a203b636b6f6720786c6674206a79662062732f64206e7869',
                "74686520717569636l2062726e776;20666e78206'756y7073206e76657220746865206u617'7920646e67",
                '74686520717569636v2062726,776f20666,78206s756n7073206,76657220746865206m617;7920646,67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_calemog_layout(self):
        # A Calemog-layout identifier (Calemog, in the AKL
        # layout registries under Smudge, after Aest;
        # typed on one layout while the system was set to
        # the other) matches no plain pattern, so the scan
        # also checks both Calemog mappings: URL and
        # word-form email in either direction, MAC,
        # reversed layout, base64/hex-of-layout
        # combinations, and a Calemog transform applied to
        # a hex token after encoding in either direction.
        # The forward URL form already matched via a
        # neighbouring layout mapping and is a regression
        # case here. A transform after base64 encoding is
        # lossy (uppercase "P" stays put while "p" moves to
        # ";") and is not claimed.
        for value, category in (
                ('see bkk;r:..cjoh;ic,vyh.duruk listed', 'url'),
                ("see mffnd:''kq;gnwk/eag'cldlf listed", 'url'),
                ('contact nopc syk syc ok cjoh;ic syk vyh please', 'email'),
                ('contact x;jk vaf vak ;f kq;gnwk vaf eag please', 'email'),
                ('mac 00:1o:2g:3v:4s:5c seen', 'device_identifier'),
                ('mac 00:1;:2h:3e:4v:5k seen', 'device_identifier'),
                ('see hyv kys ci;hojc ko cys kys cpon listed', 'email'),
                ('token bm9wYyBzeWsgc3ljIG9rIGNqb2g7aWMgc3lrIHZ5aA== noted', 'email'),
                ('token eDtqayB2YWYgdmFrIDtmIGtxO2dud2sgdmFmIGVhZw== noted', 'email'),
                ('token 6e6f70632073796b20737963206f6b20636a6f683b69632073796b20767968 noted', 'email'),
                ('token 783b6a6b207661662076616b203b66206b713b676e776b2076616620656167 noted', 'email'),
                ('token 6o616c6520646t7420646t65206174206578616s706v6520646t7420636t6s noted', 'email'),
                ('token 6;616k6520646u7420646u65206174206578616v706e6520646u7420636u6v noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_calemog_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                'kbc xfuve gwylp tyj nfh;r ydcw kbc ioqz sym',
                'fmk zilet hsarj uaq xignd acks fmk w;yo vab',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'a2JjIHhmdXZlIGd3eWxwIHR5aiBuZmg7ciB5ZGN3IGtiYyBpb3F6IHN5bQ==',
                'Zm1rIHppbGV0IGhzYXJqIHVhcSB4aWduZCBhY2tzIGZtayB3O3lvIHZhYg==',
                'Ym87O3ogZ3V3a2Jzb3oga3kgenlm',
                'bTtubm8gaGxzZm12O28gZmEgb2Fp',
                '6b6263207866757665206777796c702074796a206e66683b722079646377206b626320696f717a2073796d',
                '666d6b207a696c657420687361726a20756171207869676e642061636b7320666d6b20773b796f20766162',
                '74686520717569636g2062726t776c20666t78206o756s7073206t76657220746865206v617o7920646t67',
                '74686520717569636h2062726u776k20666u78206;756v7073206u76657220746865206e617;7920646u67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_crest_layout(self):
        # A Crest-layout identifier (Crest, in the AKL
        # layout registries under Oxey, after Sturdy;
        # typed on one layout while the system was set to
        # the other) matches no plain pattern, so the scan
        # also checks both Crest mappings: URL and
        # word-form email in either direction, MAC,
        # reversed layout, base64/hex-of-layout
        # combinations, and a Crest transform applied to
        # a hex token after encoding in either direction.
        # The forward base64-of-layout and forward
        # transform-after-hex forms already matched via a
        # neighbouring layout mapping and are regression
        # cases here. A transform after base64 encoding is
        # lossy (uppercase "Z" stays put while "z" moves to
        # "'") and is not claimed.
        for value, category in (
                ('see pkkyr:;;fxchyaf.voh;yodkca listed', 'url'),
                ("see mffhd:''kxlvhwk.aov'hosflw listed", 'url'),
                ('contact ncbf sok sof ck fxchyaf sok voh please', 'email'),
                ('contact uljk rof rok lf kxlvhwk rof aov please', 'email'),
                ('mac 00:1c:2q:3v:4s:5f seen', 'device_identifier'),
                ('mac 00:1l:2n:3a:4r:5k seen', 'device_identifier'),
                ('see hov kos fayhcxf kc fos kos fbcn listed', 'email'),
                ('token bm9wYiBzb2sgcmh1a3AgY2sgZnhjaHlhZiBzb2sgdm9o noted', 'email'),
                ('token dWxqayByb2Ygcm9rIGxmIGt4bHZod2sgcm9mIGFvdg== noted', 'email'),
                ('token 6e63626620736f6b20736f6620636b206678636879616620736f6b20766f68 noted', 'email'),
                ('token 756c6a6b20726f6620726f6b206c66206b786c7668776b20726f6620616f76 noted', 'email'),
                ('token 6c616f6520646t7420646t65206174206578616s706v6520646t7420636t6s noted', 'email'),
                ('token 6l616k6520646e7420646e65206174206578616r706a6520646e7420636e6r noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_crest_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                "kpf wjuve qdolb tox njhyr omfd kpf ac'z sog",
                'fmk bi;at nsoqj eox uivhd ocks fmk wlyp rog',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'a3BmIHdqdXZlIHFkb2xiIHRveCBuamh5ciBvbWZkIGtwZiBhYyd6IHNvZw==',
                'Zm1rIGJpO2F0IG5zb3FqIGVveCB1aXZoZCBvY2tzIGZtayB3bHlwIHJvZw==',
                'cGZhYW8gbG9kYXMga3B1ciB1ciBjIGtmcms=',
                'bWt3d28gcW9zd3IgZm07ZCA7ZCBsIGZrZGY=',
                '6b706620776a7576652071646f6c6220746f78206e6a687972206f6d6664206b7066206163277a20736f67',
                '666d6b2062693b6174206e736f716a20656f78207569766864206f636b7320666d6b20776c797020726f67',
                '74686520717569636q2062726t776f20666t78206c756s7073206t76657220746865206v617c7920646t67',
                '74686520717569636n2062726e776k20666e78206l756r7073206e76657220746865206a617l7920646e67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_dvarf_layout(self):
        # A Dvarf-layout identifier (Dvarf, in the AKL
        # layout registries under Oxey, after Crest;
        # typed on one layout while the system was set to
        # the other) matches no plain pattern, so the scan
        # also checks both Dvarf mappings: URL and
        # word-form email in either direction, MAC,
        # reversed layout, base64/hex-of-layout
        # combinations, and a Dvarf transform applied to
        # a hex token after encoding in either direction.
        # A transform after base64 encoding is lossy
        # (uppercase "Q" stays put while "q" moves to "'")
        # and is not claimed.
        for value, category in (
                ('see lppfi:zzo.amfnox;rmzfrwpan listed', 'url'),
                ("see jkkt;:''d.amthdxvem'teokah listed", 'url'),
                ('contact hako erp ero ap o.amfno erp ;rm please', 'email'),
                ('contact bald iek ied ak d.amthd iek vem please', 'email'),
                ('mac 00:1a:2j:3;:4e:5o seen', 'device_identifier'),
                ('mac 00:1a:2,:3v:4i:5d seen', 'device_identifier'),
                ('see mr; pre onfma.o pa ore pre okah listed', 'email'),
                ('token aGFrbyBlcnAgZXJvIGFwIG8uYW1mbm8gZXJwIDtybQ== noted', 'email'),
                ('token YmFsZCBpZWsgaWVkIGFrIGQuYW10aGQgaWVrIHZlbQ== noted', 'email'),
                ('token 68616b6f206572702065726f206170206f2e616d666e6f20657270203b726d noted', 'email'),
                ('token 62616c642069656b2069656420616b20642e616d7468642069656b2076656d noted', 'email'),
                ('token 6a616o6520646y7420646y65206174206578616e706;6520646y7420636y6e noted', 'email'),
                ('token 6a616d6520646p7420646p65206174206578616i706v6520646p7420636p6i noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_dvarf_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                "plo 'vd;t jwruk yr. hvmfi rcow plo na,q erg",
                'kjd ywsvn ,oerl pe. bwmt; eudo kjd ha/f ieg',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'cGxvICd2ZDt0IGp3cnVrIHlyLiBodm1maSByY293IHBsbyBuYSxxIGVyZw==',
                'a2pkIHl3c3ZuICxvZXJsIHBlLiBid210OyBldWRvIGtqZCBoYS9mIGllZw==',
                'cGZhYW8gbG9kYXMga3B1ciB1ciBjIGtmcms=',
                '74686520717569636b2062726f776e20666f78206a756d7073206f76657220746865206c617a7920646f67',
                '706c6f202776643b74206a7772756b2079722e2068766d66692072636f7720706c6f206e612c7120657267',
                '6b6a6420797773766e202c6f65726c2070652e2062776d743b206575646f206b6a642068612f6620696567',
                '74686520717569636j2062726y776o20666y78206a756e7073206y76657220746865206;617a7920646y67',
                '74686520717569636,2062726p776d20666p78206a756i7073206p76657220746865206v617a7920646p67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_hands_right_layout(self):
        # A Hands right-layout identifier (Hands right,
        # in the AKL layout registries under Oxey, after
        # Dvarf; typed on one layout while the system was
        # set to the other) matches no plain pattern, so
        # the scan also checks both Hands right mappings:
        # URL and word-form email in either direction,
        # MAC, reversed layout, base64/hex-of-layout
        # combinations, and a Hands right transform
        # applied to a hex token after encoding in either
        # direction. A transform after base64 encoding is
        # lossy (uppercase "U" stays put while "u" moves
        # to "'") and is not claimed.
        for value, category in (
                ('see pkkyr:;;cxnfyac.wof;wobknwk listed', 'url'),
                ("see jffhd:''kxlvhwk.eov'eoaflef listed", 'url'),
                ('contact hnbc sok soc nk cxnfyac sok wof please', 'email'),
                ('contact blak rof rok lf kxlvhwk rof eov please', 'email'),
                ('mac 00:1n:2j:3w:4s:5c seen', 'device_identifier'),
                ('mac 00:1l:2n:3e:4r:5k seen', 'device_identifier'),
                ('see fow kos cayfnxc kn cos kos cbnh listed', 'email'),
                ('token aG5iYyBzb2sgc29jIG5rIGN4bmZ5YWMgc29rIHdvZg== noted', 'email'),
                ('token YmxhayByb2Ygcm9rIGxmIGt4bHZod2sgcm9mIGVvdg== noted', 'email'),
                ('token 686e626320736f6b20736f63206e6b2063786e6679616320736f6b20776f66 noted', 'email'),
                ('token 626c616b20726f6620726f6b206c66206b786c7668776b20726f6620656f76 noted', 'email'),
                ('token 6n616c6520646t7420646t65206174206578616s706w6520646t7420636t6s noted', 'email'),
                ('token 6l616k6520646m7420646m65206174206578616r706e6520646m7420636m6r noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_hands_right_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                "kpc v'uwe jdolb tox h'fyr omcd kpc anqz sog",
                'fjk zi;et nsoca mox bivhd oqks fjk wlyp rog',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'a3BjIHYndXdlIGpkb2xiIHRveCBoJ2Z5ciBvbWNkIGtwYyBhbnF6IHNvZw==',
                'ZmprIHppO2V0IG5zb2NhIG1veCBiaXZoZCBvcWtzIGZqayB3bHlwIHJvZw==',
                'cGZhYW8gbG9kYXMga3B1ciB1ciBjIGtmcms=',
                '74686520717569636b2062726f776e20666f78206a756d7073206f76657220746865206c617a7920646f67',
                '6b7063207627757765206a646f6c6220746f78206827667972206f6d6364206b706320616e717a20736f67',
                '666a6b207a693b6574206e736f6361206d6f78206269766864206f716b7320666a6b20776c797020726f67',
                '74686520717569636j2062726t776c20666t78206n756s7073206t76657220746865206w617n7920646t67',
                '74686520717569636n2062726m776k20666m78206l756r7073206m76657220746865206e617l7920646m67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_hands_up_layout(self):
        # A Hands up-layout identifier (Hands up, in the
        # AKL layout registries under Oxey, after Hands
        # right; typed on one layout while the system was
        # set to the other) matches no plain pattern, so
        # the scan also checks both Hands up mappings:
        # URL and word-form email in either direction,
        # MAC, reversed layout, base64/hex-of-layout
        # combinations, and a Hands up transform applied
        # to a hex token after encoding in either
        # direction. A transform after base64 encoding is
        # lossy (uppercase "T" stays put while "t" moves
        # to ",") and is not claimed.
        for value, category in (
                ("see d,,pi:qqojhmprox'lmqph,dyhk listed", 'url'),
                ("see ajjpk:''d.fmpodgiem'pfjaufw listed", 'url'),
                ("contact thvo el, elo h, ojhmpro el, 'lm please", 'email'),
                ('contact xf;d hej hed fj d.fmpod hej iem please', 'email'),
                ("mac 00:1h:2;:3':4e:5o seen", 'device_identifier'),
                ('mac 00:1f:2z:3i:4h:5d seen', 'device_identifier'),
                ("see ml' ,le orpmhjo ,h ole ,le ovht listed", 'email'),
                ('token dGh2byBlbCwgZWxvIGgsIG9qaG1wcm8gZWwsICdsbQ== noted', 'email'),
                ('token eGY7ZCBoZWogaGVkIGZqIGQuZm1wb2QgaGVqIGllbQ== noted', 'email'),
                ('token 7468766f20656c2c20656c6f20682c206f6a686d70726f20656c2c20276c6d noted', 'email'),
                ('token 78663b642068656a2068656420666a20642e666d706f642068656a2069656d noted', 'email'),
                ("token 6h616o6520646a7420646a65206174206578616e706'6520646a7420636a6e noted", 'email'),
                ('token 6f616d6520646q7420646q65206174206578616h706i6520646q7420636q6h noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_hands_up_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                ",do fwc's ;ulyv alj twmpi lzou ,do rhbk el.",
                'jad /rsiy zleu; qe. xrmpk endl jad ofvw he,',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'LGRvIGZ3YydzIDt1bHl2IGFsaiB0d21waSBsem91ICxkbyByaGJrIGVsLg==',
                'amFkIC9yc2l5IHpsZXU7IHFlLiB4cm1wayBlbmRsIGphZCBvZnZ3IGhlLA==',
                'cGZhYW8gbG9kYXMga3B1ciB1ciBjIGtmcms=',
                '74686520717569636b2062726f776e20666f78206a756d7073206f76657220746865206c617a7920646f67',
                '2c646f206677632773203b756c797620616c6a2074776d7069206c7a6f75202c646f207268626b20656c2e',
                '6a6164202f72736979207a6c65753b2071652e2078726d706b20656e646c206a6164206f6676772068652c',
                "74686520717569636;2062726a776o20666a78206h756e7073206a76657220746865206'617h7920646a67",
                '74686520717569636z2062726q776d20666q78206f756h7073206q76657220746865206i617f7920646q67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_sunntig_layout(self):
        # A Sunntig-layout identifier (Sunntig, in the AKL
        # layout registries under Oxey, after Hands up,
        # made for Swiss German; typed on one layout while
        # the system was set to the other) matches no plain
        # pattern, so the scan also checks both Sunntig
        # mappings: URL and word-form email in either
        # direction, MAC, reversed layout, base64/hex-of-
        # layout combinations, and a Sunntig transform
        # applied to a hex token after encoding in either
        # direction. A transform after base64 encoding is
        # lossy (uppercase "Y" stays put while "y" moves
        # to "'") and is not claimed.
        for value, category in (
                ("see .ppüs:öörhjl-nulylfhcüilywucöühp. listed", 'url'),
                ("see affts:''n;dk-vikhkx;wtekhmiw't;fa listed", 'url'),
                ("contact rhjl nup nul hp lfhcüil nup wuc please", 'email'),
                ("contact n;dk vif vik ;f kx;wtek vif miw please", 'email'),
                ("mac 00:1h:2v:3w:4n:5l seen", 'device_identifier'),
                ("mac 00:1;:2r:3m:4v:5k seen", 'device_identifier'),
                ("see cuw pun liüchfl ph lun pun ljhr listed", 'email'),
                ('token cmhqbCBudXAgbnVsIGhwIGxmaGPDvGlsIG51cCB3dWM= noted', 'email'),
                ('token bjtkayB2aWYgdmlrIDtmIGt4O3d0ZWsgdmlmIG1pdw== noted', 'email'),
                ('token 72686a6c206e7570206e756c206870206c666863c3bc696c206e757020777563 noted', 'email'),
                ('token 6e3b646b207669662076696b203b66206b783b7774656b20766966206d6977 noted', 'email'),
                ("token 6h616l6520646t7420646t65206174206578616n706w6520646t7420636t6n noted", 'email'),
                ('token 6;616k6520646x7420646x65206174206578616v706m6520646x7420636x6v noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_sunntig_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                "p.l z,owe vbumj tuf r,cüs udlb p.l ihk' nug",
                'fak qolmz rjicd xix nowts ibkj fak e;q. vig',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'cC5sIHosb3dlIHZidW1qIHR1ZiByLGPDvHMgdWRsYiBwLmwgaWhrJyBudWc=',
                'ZmFrIHFvbG16IHJqaWNkIHhpeCBub3d0cyBpYmtqIGZhayBlO3EuIHZpZw==',
                'cGZhYW8gbG9kYXMga3B1ciB1ciBjIGtmcms=',
                '74686520717569636b2062726f776e20666f78206a756d7073206f76657220746865206c617a7920646f67',
                '702e6c207a2c6f7765207662756d6a2074756620722c63c3bc732075646c6220702e6c2069686b27206e7567',
                '66616b20716f6c6d7a20726a69636420786978206e6f7774732069626b6a2066616b20653b712e20766967',
                '74686520717569636v2062726t776l20666t78206h756n7073206t76657220746865206w617h7920646t67',
                '74686520717569636r2062726x776k20666x78206;756v7073206x76657220746865206m617;7920646x67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_ctgap_layout(self):
        # A CTGAP-layout identifier (CTGAP, in the AKL
        # layout registries under Colby, after Sunntig;
        # typed on one layout while the system was set
        # to the other) matches no plain pattern, so the
        # scan also checks both CTGAP mappings: URL and
        # word-form email in either direction, MAC,
        # reversed layout, base64/hex-of-layout
        # combinations, and a CTGAP transform applied to
        # a hex token after encoding in either direction.
        # A transform after base64 encoding is lossy
        # (uppercase "P" stays put while "p" moves to
        # "/") and is not claimed.
        for value, category in (
                ("see yjj/n:..hrkl-tul,lbrd/il,mud./rjy listed", 'url'),
                ("see jddwf:ppt;sk-mik/ky;cwek/ricpw;dj listed", 'url'),
                ("contact hrkl tuj tul rj lbrd/il tuj mud please", 'email'),
                ("contact t;sk mid mik ;d ky;cwek mid ric please", 'email'),
                ("mac 00:1r:2v:3m:4t:5l seen", 'device_identifier'),
                ("mac 00:1;:2x:3r:4m:5k seen", 'device_identifier'),
                ("see dum jut li/drbl jr lut jut lkrh listed", 'email'),
                ('token aHJrbCB0dWogdHVsIHJqIGxicmQvaWwgdHVqIG11ZA== noted', 'email'),
                ('token dDtzayBtaWQgbWlrIDtkIGt5O2N3ZWsgbWlkIHJpYw== noted', 'email'),
                ('token 68726b6c2074756a2074756c20726a206c6272642f696c2074756a206d7564 noted', 'email'),
                ('token 743b736b206d6964206d696b203b64206b793b6377656b206d696420726963 noted', 'email'),
                ("token 6r616l6520646s7420646s65206174206578616t706m6520646s7420636s6t noted", 'email'),
                ('token 6;616k6520646u7420646u65206174206578616m706r6520646u7420636u6m noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_ctgap_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                'jyl qfome vcupk sub hfd/n uwlc jyl irzx tug',
                'djk qolrn xaivs uiy tocwf ibka djk e;zh mig',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'anlsIHFmb21lIHZjdXBrIHN1YiBoZmQvbiB1d2xjIGp5bCBpcnp4IHR1Zw==',
                'ZGprIHFvbHJuIHhhaXZzIHVpeSB0b2N3ZiBpYmthIGRqayBlO3poIG1pZw==',
                'cGZhYW8gbG9kYXMga3B1ciB1ciBjIGtmcms=',
                '74686520717569636b2062726f776e20666f78206a756d7073206f76657220746865206c617a7920646f67',
                '6a796c2071666f6d6520766375706b20737562206866642f6e2075776c63206a796c2069727a7820747567',
                '646a6b20716f6c726e2078616976732075697920746f6377662069626b6120646a6b20653b7a68206d6967',
                '74686520717569636v2062726s776l20666s78206r756t7073206s76657220746865206m617r7920646s67',
                '74686520717569636x2062726u776k20666u78206;756m7073206u76657220746865206r617;7920646u67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_siuol_layout(self):
        # A Siuol-layout identifier (Siuol, in the AKL
        # layout registries under Boo, after Boo itself;
        # typed on one layout while the system was set
        # to the other) matches no plain pattern, so the
        # scan also checks both Siuol mappings: URL and
        # word-form email in either direction, MAC,
        # reversed layout, base64/hex-of-layout
        # combinations, and a Siuol transform applied to
        # a hex token after encoding in either direction.
        # A transform after base64 encoding is lossy
        # (uppercase "Z" stays put while "z" moves to
        # "'") and is not claimed.
        for value, category in (
                ("see bkkys:;;nrpl-tol,lwrfyal,vof;musuk listed", 'url'),
                ("see fddns:''uljk-gok,kqlvnek,wov'c;s;d listed", 'url'),
                ("contact nrpl tol rk lwrfyal tok vof please", 'email'),
                ("contact uljk gok ld kqlvnek god wov please", 'email'),
                ("mac 00:1r:2z:3v:4t:5l seen", 'device_identifier'),
                ("mac 00:1l:2h:3w:4g:5k seen", 'device_identifier'),
                ("see fov kot layfrwl kr lot lprn listed", 'email'),
                ('token bnJwbCB0b2wgcmsgbHdyZnlhbCB0b2sgdm9m noted', 'email'),
                ('token dWxqayBnb2sgbGQga3Fsdm5layBnb2Qgd292 noted', 'email'),
                ('token 6e72706c20746f6c20726b206c77726679616c20746f6b20766f66 noted', 'email'),
                ('token 756c6a6b20676f6b206c64206b716c766e656b20676f6420776f76 noted', 'email'),
                ("token 6r616l6520646h65206174206578616t706v6520646h7420636h6t noted", 'email'),
                ('token 6l616k6520646m65206174206578616g706w6520646m7420636m6g noted', 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)

    def test_find_identifier_values_siuol_lookalikes_pass(self):
        # Layout mapping must not manufacture hits from
        # ordinary prose, dates, amounts, codes,
        # ratios/times, or transformed encodings of
        # harmless text: a mapped or decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'happy birthday to you',
                "kbl xjuve zgocp how njfys omlg kbl ar'q tod",
                'dfk yi;wt haoxj moq uivns ocka dfk elbp gor',
                'ratio 1:2:3 and time 10:30:00 recorded',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRoZSBsYXp5IGRvZw==',
                'a2JsIHhqdXZlIHpnb2NwIGhvdyBuamZ5cyBvbWxnIGtibCBhcidxIHRvZA==',
                'ZGZrIHlpO3d0IGhhb3hqIG1vcSB1aXZucyBvY2thIGRmayBlbGJwIGdvcg==',
                'cGZhYW8gbG9kYXMga3B1ciB1ciBjIGtmcms=',
                '74686520717569636b2062726f776e20666f78206a756d7073206f76657220746865206c617a7920646f67',
                '6b626c20786a757665207a676f637020686f77206e6a667973206f6d6c67206b626c206172277120746f64',
                '64666b2079693b77742068616f786a206d6f71207569766e73206f636b612064666b20656c627020676f72',
                '74686520717569636z2062726h776l20666h78206r756t7073206h76657220746865206v617r7920646h67',
                '74686520717569636h2062726m776k20666m78206l756g7073206m76657220746865206w617l7920646m67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'hash 07b029cbbcde8414 noted',
                'separator :: noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)

    def test_find_identifier_values_base32_encoded(self):
        # A base32-encoded identifier (RFC 4648 standard or
        # base32hex alphabet) matches no plain pattern, so the
        # scan also decodes canonical base32 candidate tokens:
        # email/word-form email/URL/SSN/MAC in either alphabet,
        # lowercase, unpadded, reversed-token, double-encoded,
        # base64/hex cross-encoded in both directions, and a
        # Caesar shift applied to a base32 token after encoding.
        for value, category in (
                ("token NJQW4ZKAMV4GC3LQNRSS4Y3PNU====== noted",
                 'email'),
                ("token D9GMSPA0CLS62RBGDHIISORFDK====== noted",
                 'email'),
                ("token njqw4zkamv4gc3lqnrss4y3pnu====== noted",
                 'email'),
                ("token NJQW4ZKAMV4GC3LQNRSS4Y3PNU noted",
                 'email'),
                ("token NJQW4ZJAMRXXIIDEN5SSAYLUEBSXQYLNOBWGKI"
                 "DEN52CAY3PNU====== noted", 'email'),
                ("token NB2HI4DTHIXS6ZLYMFWXA3DFFZRW63JPOBQXI"
                 "2LFNZ2A==== noted", 'url'),
                ("token GEZDGLJUGUWTMNZYHE====== noted", 'ssn'),
                ("token 64P36B9K6KMJCDPO74====== noted", 'ssn'),
                ("token GAYDUMLBHIZGEORTMM5DIZB2GVSQ==== noted",
                 'device_identifier'),
                ("token UNP3Y4SSRNQL3CG4VMAKZ4WQJN noted",
                 'email'),
                ("token JZFFCVZULJFUCTKWGRDUGM2MKFHFEU2TGRMTGU"
                 "COKU6T2PJ5HU6Q==== noted", 'email'),
                ("token TkpRVzRaS0FNVjRHQzNMUU5SU1M0WTNQTlU9PT"
                 "09PT0= noted", 'email'),
                ("token MFWUM5K2KVBGYZKHIZ2GGR3YNRGG2TTWMJIT2"
                 "PI= noted", 'email'),
                ("token 4e4a5157345a4b414d56344743334c514e5253"
                 "53345933504e553d3d3d3d3d3d noted", 'email'),
                ("token GZQTMMJWMU3DKNBQGY2TOOBWGE3GINZQGZRTM"
                 "NJSMU3DGNTGGZSA==== noted", 'email'),
                ("token QMTZ4CNDPY4JF3OTQUVV4B3SQX====== noted",
                 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)
        self.assertIsNone(safe_diagnosis_code(
            "NJQW4ZKAMV4GC3LQNRSS4Y3PNU======"))

    def test_find_identifier_values_base32_lookalikes_pass(self):
        # Base32 decoding must not manufacture hits from
        # ordinary prose, long words, codes, or base32/base64/
        # hex encodings of harmless text: a decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'counterrevolutionaries discussed',
                'ABCDEFGHIJKLMNOP noted',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'token ORUGKIDROVUWG2ZAMJZG653OEBTG66BANJ2W24D'
                'TEBXXMZLSEB2GQZJANRQXU6JAMRXWO=== noted',
                'token EHK6A83HELKM6QP0C9P6UTRE41J6UU10D9QMQS3'
                'J41NNCPBI41Q6GP90DHGNKU90CHNME== noted',
                'dGhlIHF1aWNrIGJyb3duIGZveCBqdW1wcyBvdmVyIHRo'
                'ZSBsYXp5IGRvZw==',
                '74686520717569636b2062726f776e20666f78206a756'
                'd7073206f76657220746865206c617a7920646f67',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)
        self.assertEqual(safe_diagnosis_code("E11.9"), "E11.9")

    def test_find_identifier_values_base58_encoded(self):
        # A base58-encoded identifier (Bitcoin alphabet)
        # matches no plain pattern, so the scan also decodes
        # canonical base58 candidate tokens: email/word-form
        # email/URL/SSN/MAC/phone, reversed-token,
        # double-encoded, base64/hex/base32 cross-encoded in
        # both directions, and a Caesar shift applied to a
        # base58 token after encoding.
        for value, category in (
                ("token E8ucQ83yR94s3GJMCyFyRE noted", 'email'),
                ("token 3CSTGymd7UHXnVUgxJxBsz7vTmTdjpk4 noted",
                 'email'),
                ("token L87dwHRGadGiTf2VuVw6zHpPzt noted", 'url'),
                ("token DCZmj4KBwJxmnik noted", 'ssn'),
                ("token TGL8vUogUUocAmVhcWAyZ45 noted",
                 'device_identifier'),
                ("token 21EidbFbZ9jvi74jg noted", 'phone'),
                ("token ERyFyCMJG3s49Ry38Qcu8E noted", 'email'),
                ("token KnfCTaYeduJjijrzuAmS34UrG6QAJY noted",
                 'email'),
                ("token RTh1Y1E4M3lSOTRzM0dKTUN5RnlSRQ== noted",
                 'email'),
                ("token 9t9TBeL3tXHooDxNJ44xCh2EZhYxbrh48 noted",
                 'email'),
                ("token 45387563513833795239347333474a4d437946"
                 "795245 noted", 'email'),
                ("token 4fGzRznaEnD1Zr6wDhYprgcCZntXkLB8DUdL7"
                 "89n4z2X noted", 'email'),
                ("token IU4HKY2RHAZXSURZGRZTGR2KJVBXSRTZKJCQ=="
                 "== noted", 'email'),
                ("token 6GcXbCkaU7yGxHkL6wcWjUrow5A2fDikdAwWUr"
                 "z8sagc noted", 'email'),
                ("token H8xfT83bU94v3JMPFbIbUH noted", 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)
        self.assertIsNone(safe_diagnosis_code(
            "E8ucQ83yR94s3GJMCyFyRE"))

    def test_find_identifier_values_base58_lookalikes_pass(self):
        # Base58 decoding must not manufacture hits from
        # ordinary prose, long words, codes, or a base58
        # encoding of harmless text: a decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'counterrevolutionaries discussed',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'token 9aMVMYHHtr2a2wF61xEqKskeCwxniaf4m7FeCi'
                'vEGBzLhSEwB6NEdfeySxW noted',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)
        self.assertEqual(safe_diagnosis_code("E11.9"), "E11.9")

    def test_find_identifier_values_base85_encoded(self):
        # A base85-encoded identifier (RFC 1924 or Ascii85
        # alphabet) matches no plain pattern, so the scan
        # also decodes canonical base85 candidate tokens:
        # email/word-form email/URL/SSN/MAC/phone in both
        # alphabets, reversed-token, double-encoded,
        # base64/hex/base32/base58 cross-encoded in both
        # directions, and a Caesar shift applied to a
        # base85 token after encoding.
        for value, category in (
                ("token YGH0=KxKGgZE$R5E@N+P noted", 'email'),
                ("token C12!k5\\51KD/a<&/n8g: noted", 'email'),
                ("token YGH0=AYpVMWq4t2aBO8DWN&mJV{dH noted",
                 'email'),
                ("token XmoUNb2=|CWq4t2aBO8RV{dH noted", 'url'),
                ("token BQS?8F#ks-AU%X#E,9)<@rH2 noted", 'url'),
                ("token F)}kPG&L<YH#j) noted", 'ssn'),
                ("token 0etO:1c6jC2`Ne noted", 'ssn'),
                ("token FfckXWI8fsIx}WEG+{b5Vg noted",
                 'device_identifier'),
                ("token H8nLYF)}kPG&MFi noted", 'phone'),
                ("token P+N@E5R$EZgGKxK=0HGY noted", 'email'),
                ("token Sw~1PJxh2?M`v0^BvLg+Ku#-A noted",
                 'email'),
                ("token 6SU>>CGf?S0hXnf@6>kiDE)8i noted",
                 'email'),
                ("token WUdIMD1LeEtHZ1pFJFI1RUBOK1A= noted",
                 'email'),
                ("token VQofrT2(@9Wk*JIV@G&wOl?kfVo^Ok noted",
                 'email'),
                ("token 433132216b355c35314b442f613c262f6e38"
                 "673a noted", 'email'),
                ("token LFDUQMB5JN4EWR3HLJCSIURVIVAE4K2Q "
                 "noted", 'email'),
                ("token PD)W%G+IkRO;$8VLo-ZKPEu1-G+8rHPE|cUJ"
                 "v}`= noted", 'email'),
                ("token 2F9959BGCz6DLHX75ahEKudKJVTu noted",
                 'email'),
                ("token ML2b1Q8+VsQaLnpGe=5ILwQDdQbh noted",
                 'email'),
                ("token BJK0=NaNJjCH$U5H@Q+S noted", 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)
        self.assertIsNone(safe_diagnosis_code(
            "YGH0=KxKGgZE$R5E@N+P"))
        self.assertIsNone(safe_diagnosis_code(
            "C12!k5\\51KD/a<&/n8g:"))

    def test_find_identifier_values_base85_lookalikes_pass(self):
        # Base85 decoding must not manufacture hits from
        # ordinary prose, long words, codes, or a base85
        # encoding of harmless text: a decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'counterrevolutionaries discussed',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'token bZBKDadl~9Yan8BZ+C7WW^Z^PYISXJb0BYaWp'
                'W^NXk{R5VS0HWWN&8 noted',
                'token FD,5.EHPu*CER),Dg-(AAoDo:C3=B4F!,CEATA'
                'o8BOr<&@=!2AA8c) noted',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)
        self.assertEqual(safe_diagnosis_code("E11.9"), "E11.9")

    def test_find_identifier_values_base45_encoded(self):
        # A base45-encoded identifier (RFC 9285 alphabet,
        # which includes a space) matches no plain pattern,
        # so the scan also decodes canonical base45
        # candidate runs: email/word-form email/URL/SSN/
        # MAC/phone, reversed-token, double-encoded,
        # base64/hex/base32/base58/base85 cross-encoded in
        # both directions, and a Caesar shift applied to a
        # base45 token after encoding.
        for value, category in (
                ("token 8KD1/DF68$9FQ$DTVD+%5+3E noted",
                 'email'),
                ("token 8KD1/D944SUEB$CBECP9EDZCGVCSUEUPCJ2 "
                 "noted", 'email'),
                ("token A9DIWENPEJ/5B$CBECP9ERZCUPCJ2 noted",
                 'url'),
                ("token *966L60R69W56:6C1 noted", 'ssn'),
                ("token 6462G78UCVG64G7P-C:R66G782 noted",
                 'device_identifier'),
                ("token VW6NW6*966L60R6J%6 noted", 'phone'),
                ("token E3+5%+DVTD$QF9$86FD/1DK8 noted",
                 'email'),
                ("token B57.R8+/5J*8H47$A7RBAWS8Y+AKK5LW6UL6 "
                 "noted", 'email'),
                ("token BEC$+8+IB*H87 C +8ZOC3AFZT9G-9EJCHX7 "
                 "noted", 'email'),
                ("token OEtEMS9ERjY4JDlGUSREVFZEKyU1KzNF "
                 "noted", 'email'),
                ("token G*6D%6K*6H%6+Q6H%66:6D%6J*6//6I*6H%6"
                 "VG6F%6L*6J*6 noted", 'email'),
                ("token 384b44312f444636382439465124445456442b"
                 "25352b3345 noted", 'email'),
                ("token H+9XCA$R65N9/Y9IR6DM87T9P+91OA "
                 "R6-L6S+9HX7HX7HX7 noted", 'email'),
                ("token HBFUIMJPIRDDMOBEHFDFCJCEKRLEIKZFGUVT"
                 "GRI= noted", 'email'),
                ("token ZX8 $E2CA$M6YHAHS6WL6VH9%N8-+81IA "
                 "noted", 'email'),
                ("token 68f1LqLMcaHHMzQ2GyHVk1HDTpmCrYhnk "
                 "noted", 'email'),
                ("token +CBU59VX7F9F919OIBSQ42X6$58IL5 noted",
                 'email'),
                ("token I7>t^FGNN*I3zhnQ6xlERzxc$H7hek noted",
                 'email'),
                ("token 8NG1/GI68$9IT$GWYG+%5+3H noted",
                 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)
        self.assertIsNone(safe_diagnosis_code(
            "8KD1/DF68$9FQ$DTVD+%5+3E"))

    def test_find_identifier_values_base45_lookalikes_pass(self):
        # Base45 decoding must not manufacture hits from
        # ordinary prose (including uppercase prose, whose
        # letters and spaces are all in the alphabet), long
        # words, codes, or a base45 encoding of harmless
        # text: a decoded text still has to match an
        # identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'PATIENT SEEN AT CLINIC TODAY',
                'FOLLOW UP IN TWO WEEKS',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'counterrevolutionaries discussed',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'token 0LE8%EZEDDZCX.C VD54ET44*7ES/EPQEQ2 '
                'noted',
                'token E9EBWE1$CSUELQE1$C944SUERPCZEDOED '
                'noted',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)
        self.assertEqual(safe_diagnosis_code("E11.9"), "E11.9")

    def test_find_identifier_values_base62_encoded(self):
        # A base62-encoded identifier (either common
        # alphabet ordering) matches no plain pattern, so
        # the scan also decodes canonical base62 candidate
        # tokens: email/word-form email/URL/SSN/MAC/phone
        # in both orderings, reversed-token, double-encoded,
        # base64/hex/base32/base58/base85/base45
        # cross-encoded in both directions, and a Caesar
        # shift applied to a base62 token after encoding.
        for value, category in (
                ("token 3EjiCE5PqBH2FWBbhjaGs9 noted",
                 'email'),
                ("token HEWEixBsDOeKvbyxsqu7gRQ6RpAOEWr "
                 "noted", 'email'),
                ("token 3bnCZrcw0mriDNsNjC4eqTnNkb noted",
                 'url'),
                ("token 4nKRP4LRFsmm4fx noted", 'ssn'),
                ("token 63S7wH6F3rismjRwRl3Lr8v noted",
                 'device_identifier'),
                ("token LoMTcKCxvr4O5KHi noted", 'phone'),
                ("token DOtsMOFZ0LRCPgLlrtkQ2J noted",
                 'email'),
                ("token ROgOs7L2NYoU5l87204HqbaGbzKYOg1 "
                 "noted", 'email'),
                ("token DlxMj1m6Aw1sNX2XtMEo0dxXul noted",
                 'url'),
                ("token ExUbZEVbP2wwEp7 noted", 'ssn'),
                ("token GDcH6RGPD1s2wtb6bvDV1I5 noted",
                 'device_identifier'),
                ("token VyWdmUM751EYFURs noted", 'phone'),
                ("token 9sGajhbBWF2HBqP5ECijE3 noted",
                 'email'),
                ("token 20inZgqOiXkBkl0fHJKHwMtjuRhwHR "
                 "noted", 'email'),
                ("token 13AbyaApnu5kX93WgfWeMqp47lwZ8lJgT "
                 "noted", 'email'),
                ("token CtUngIEA4ARVeo4hcySrt3J09ZiqpVxmUW8"
                 "p0dmUHtU noted", 'email'),
                ("token IZ21OzoKYwtsrIa5ypIheaAHxOGN7dULnNW"
                 "RxQIvjkD noted", 'email'),
                ("token 2iNxElOew5u8pj98sQdaSwKA3q9Nqv "
                 "noted", 'email'),
                ("token CjnDNc8W7rkdRjnLWTuQyLThSGe noted",
                 'email'),
                ("token behGpPcRzXUGk7c4NLe83XMDjJXkIxev "
                 "noted", 'email'),
                ("token M0VqaUNFNVBxQkgyRldCYmhqYUdzOQ== "
                 "noted", 'email'),
                ("token 33456a69434535507142483246574262686a"
                 "61477339 noted", 'email'),
                ("token GNCWU2KDIU2VA4KCJAZEMV2CMJUGUYKHOM4"
                 "Q==== noted", 'email'),
                ("token Ev6vwBSNnhCy63rByMFYJcae3X3y68 "
                 "noted", 'email'),
                ("token Gev4?Lq#=EaY9HkMpr^&Xlh|cb2$ noted",
                 'email'),
                ("token UL6GKDVM8DX6EEEW597+8TH809DIDCMPE "
                 "noted", 'email'),
                ("token 3HmlFH5StEK2IZEekmdJv9 noted",
                 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)
        self.assertIsNone(safe_diagnosis_code(
            "3EjiCE5PqBH2FWBbhjaGs9"))

    def test_find_identifier_values_base62_lookalikes_pass(self):
        # Base62 decoding must not manufacture hits from
        # ordinary prose, long words, codes, or a base62
        # encoding of harmless text: a decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'PATIENT SEEN AT CLINIC TODAY',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'counterrevolutionaries discussed',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'token IXQL6Or4vlSQkq04HPZveWvOQ7x86Ls '
                'noted',
                'token 5gQVg0DswB7b2lvA7VGK4hQhZfxcT4eZBKP'
                'AQj noted',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)
        self.assertEqual(safe_diagnosis_code("E11.9"), "E11.9")

    def test_find_identifier_values_base36_encoded(self):
        # A base36-encoded identifier matches no plain
        # pattern, so the scan also decodes canonical
        # base36 candidate tokens (case-insensitive):
        # email/word-form email/URL/SSN/MAC/phone in
        # lower and upper case, reversed-token,
        # double-encoded, base64/hex/base32/base58/
        # base85/base45/base62 cross-encoded in both
        # directions, and a Caesar shift applied to a
        # base36 token after encoding.
        for value, category in (
                ("token 6aq6y5ayucfmuzlot6gl7idf1 noted",
                 'email'),
                ("token 6AQ6Y5AYUCFMUZLOT6GL7IDF1 noted",
                 'email'),
                ("token 3g4h0meu6suruy490wqqg78fulcw25kw3"
                 "rsd noted", 'email'),
                ("token 1prq0yaudju1c78ts2o1oclj0ewktp "
                 "noted", 'url'),
                ("token 7h0whu1f0w875mlo9 noted", 'ssn'),
                ("token kac1j2b32v4w95uo8gvboo61k5 noted",
                 'device_identifier'),
                ("token 1mjcm8vch18bvvzeyb6 noted",
                 'phone'),
                ("token 1fdi7lg6tolzumfcuya5y6qa6 noted",
                 'email'),
                ("token 2h4l0rxp0wtc3xz5kvt7n8cwka6tfeq0c"
                 "em6sz5 noted", 'email'),
                ("token mgdby3orxz8lp5kdub0lockq6zej3k979"
                 "hlq5 noted", 'email'),
                ("token 1csji0vu72pmhkovtqzb5pija1e8l3z14"
                 "y80ak7weatd1qjvxg noted", 'email'),
                ("token 1y8vx46j24bikje94orvd7zuvv60ttsx1"
                 "9bvokaxfhmx1t5c1p noted", 'email'),
                ("token bcvmhnsar7ywcucqqhyfwhfn621tb7rtq"
                 "d noted", 'email'),
                ("token affma49isx0j1heto8utok3f6lhxkk0 "
                 "noted", 'email'),
                ("token cz2za5c26ox1g6hvw081fh6aeg9uuc99v"
                 "y8n9 noted", 'email'),
                ("token 8eupws4n01n5t67z55vxqj1l1adpx1kvu"
                 "h noted", 'email'),
                ("token NmFxNnk1YXl1Y2ZtdXpsb3Q2Z2w3aWRmM"
                 "Q== noted", 'email'),
                ("token 36617136793561797563666d757a6c6f74"
                 "36676c3769646631 noted", 'email'),
                ("token GZQXCNTZGVQXS5LDMZWXK6TMN52DMZ3MG"
                 "5UWIZRR noted", 'email'),
                ("token Nt8oLdkUwd7qfnPfH6mMyefgqqVUbSLcf"
                 "a noted", 'email'),
                ("token Heqo#c{O2qbz^32b$V=XbT(&fH)&*MF# "
                 "noted", 'email'),
                ("token G*62EEOEFNEC $EV.CE%E*VD5VEG3DA07"
                 "7VC41 noted", 'email'),
                ("token 2QCO33Vae5IVked3RaDjeJaoMvPiFR5hg"
                 "n noted", 'email'),
                ("token 6dt6b5dbxfipxcorw6jo7lgi1 noted",
                 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)
        self.assertIsNone(safe_diagnosis_code(
            "6aq6y5ayucfmuzlot6gl7idf1"))

    def test_find_identifier_values_base36_lookalikes_pass(self):
        # Base36 decoding must not manufacture hits from
        # ordinary prose, long words, codes, or a base36
        # encoding of harmless text: a decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'PATIENT SEEN AT CLINIC TODAY',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'counterrevolutionaries discussed',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'token 3pit741n0rwu426zrkwq2qy5zxl0zzs2mv'
                '78 noted',
                'token 1f3sfj2hw69i8n5dyuu5ckee03e15fidjp'
                'zfch8y2jjt noted',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)
        self.assertEqual(safe_diagnosis_code("E11.9"), "E11.9")

    def test_find_identifier_values_base26_encoded(self):
        # A base26-encoded identifier matches no plain
        # pattern, so the scan also decodes canonical
        # base26 candidate tokens (letters-only alphabet,
        # case-insensitive): email/word-form email/URL/
        # SSN/MAC/phone in lower and upper case,
        # reversed-token, double-encoded, base64/hex/
        # base32/base58/base85/base45/base62/base36
        # cross-encoded in both directions, and a Caesar
        # shift applied to a base26 token after encoding.
        for value, category in (
                ("token wzfmzsotrpfhiwqetgfniigmtyr noted",
                 'email'),
                ("token WZFMZSOTRPFHIWQETGFNIIGMTYR noted",
                 'email'),
                ("token riyrtrmqsczbypfkiekpssayhkykfbmjnw"
                 "gmizd noted", 'email'),
                ("token RIYRTRMQSCZBYPFKIEKPSSAYHKYKFBMJNW"
                 "GMIZD noted", 'email'),
                ("token bfwawlxhhpjlwtcnsztkamfyvbgpehwkz "
                 "noted", 'url'),
                ("token BFWAWLXHHPJLWTCNSZTKAMFYVBGPEHWKZ "
                 "noted", 'url'),
                ("token calvhoxcbnsiazslbgb noted", 'ssn'),
                ("token CALVHOXCBNSIAZSLBGB noted", 'ssn'),
                ("token dylqnpshzjauxswtmceyjoykrwlpt noted",
                 'device_identifier'),
                ("token DYLQNPSHZJAUXSWTMCEYJOYKRWLPT noted",
                 'device_identifier'),
                ("token vwycqltalybkzwokwqva noted", 'phone'),
                ("token VWYCQLTALYBKZWOKWQVA noted", 'phone'),
                ("token rytmgiinfgteqwihfprtoszmfzw noted",
                 'email'),
                ("token kkvqnoayoqiftjwqqckgjoasodlrloppwje"
                 "ugmocuhdqrq noted", 'email'),
                ("token zcipcvrwusiklzthwjiqlljpwbu noted",
                 'email'),
                ("token gakkoaokmifqwkjvlwodkzaekygwptpdiro"
                 "qovcmv noted", 'email'),
                ("token yzarjxveiedtftlgqbmekdwzzjylzlpnnmc"
                 "wpnaqpuebqloqnmnmcy noted", 'email'),
                ("token bjykkjoswojsnwwvbwbbntrbtswikpfygun"
                 "bsuikelunwytnhhqplhd noted", 'email'),
                ("token bduvpwqpfogdcztxzddzqucngtaebfrrnhf"
                 "pkn noted", 'email'),
                ("token kiakaqsbntnepehvzjricwttekoqdcvixs "
                 "noted", 'email'),
                ("token dmjpqlcrpofgmjvslenjqkeyagztjkpfbxm"
                 "ezijqr noted", 'email'),
                ("token wbxskshcdehlqsuhrluvkcmmfvjbufurbj"
                 "ovh noted", 'email'),
                ("token bhbofqbeflbklkkljniqzvlpftyfocmurw"
                 "xmryfbcgv noted", 'email'),
                ("token d3pmbXpzb3RycGZoaXdxZXRnZm5paWdtdHly"
                 " noted", 'email'),
                ("token 777a666d7a736f747270666869777165746"
                 "7666e6969676d747972 noted", 'email'),
                ("token O55GM3L2ONXXI4TQMZUGS53RMV2GOZTONFU"
                 "WO3LUPFZA==== noted", 'email'),
                ("token H9azkcCqKAsE6scwnK8zorrFsdwVoE9XSSd"
                 "p5 noted", 'email'),
                ("token cY0=RdUJ1da&Ts7X?JmDbZ2I6X=!I|ba`? "
                 "noted", 'email'),
                ("token V4FV.CRLF24E1LEQ.C:ED4FE9WEW.CUEDH3"
                 "DRWEO2 noted", 'email'),
                ("token 1Sk8IGuUUJTVKg36hO3guaqUVzpbGKjyOrN"
                 "ti noted", 'email'),
                ("token 7n25s7l3dzp64pv564pcvki454tr8pw2tic"
                 "ga2t8c2 noted", 'email'),
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {"notes": [category]}, value)
        self.assertIsNone(safe_diagnosis_code(
            "wzfmzsotrpfhiwqetgfniigmtyr"))

    def test_find_identifier_values_base26_lookalikes_pass(self):
        # Base26 decoding must not manufacture hits from
        # ordinary prose, long words, codes, or a base26
        # encoding of harmless text: a decoded text still
        # has to match an identifier pattern to count.
        for value in (
                'patient seen at clinic, follow up in two weeks',
                'PATIENT SEEN AT CLINIC TODAY',
                'dose increased to 3.5 mg twice daily',
                'the quick brown fox jumps over the lazy dog',
                'internationalization characteristically',
                'antidisestablishmentarianism discussed',
                'supercalifragilisticexpialidocious',
                'code AB12-CD34-EF56 assigned',
                'service 2026-03-15 amount 1234.56',
                'token srclkemnoznkxnojlicekgohlincgefyamg'
                'acmu noted',
                'token dsmgkbuspmpkjxcaqzgblxqdmsntyunilyk'
                'fmgghqxfgmxpx noted',
                'hash 9f86d081884c7d659a2feaa0c55ad015 noted',
                'total 10000 records, 1589 governed',
                ):
            self.assertEqual(
                find_identifier_values({"notes": value}),
                {}, value)
        self.assertEqual(safe_diagnosis_code("E11.9"), "E11.9")

    def test_safe_harbor_record_scan_values_fails_closed(self):
        record = {"state": "MA", "zip_code": "02125", "age": 94,
                  "notes": "call 617-555-0142, ssn 123-45-6789"}
        # Without the scan the notes pass through (column-name
        # stripping cannot see inside a value)...
        self.assertIn("notes", safe_harbor_record(record))
        # ...with it, the record fails closed, and the error names
        # field + category only, never the matched text.
        with self.assertRaises(ValueError) as ctx:
            safe_harbor_record(record, scan_values=True)
        message = str(ctx.exception)
        self.assertIn("notes: ssn, phone", message)
        self.assertNotIn("123-45-6789", message)
        self.assertNotIn("617-555-0142", message)

    def test_safe_harbor_record_scan_values_clean_record_passes(self):
        record = {"state": "MA", "zip_code": "02125", "age": 94,
                  "notes": "routine follow-up"}
        out = safe_harbor_record(record, scan_values=True)
        self.assertEqual(out["zip_code"], "021")
        self.assertEqual(out["age"], "90+")
        self.assertEqual(out["notes"], "routine follow-up")

    def test_pipeline_value_scan_quarantines_passthrough_hit(self):
        config = default_pipeline_config()
        config["governed_export_mode"] = "safe_harbor"
        config["safe_harbor_value_scan"] = True
        # Identifier hiding in an allowed column's value.
        bad = {"member_id": "M-100001", "service_date": "2026-03-15",
               "claim_amount": 120.50, "state": "jane@example.com",
               "zip_code": "02125", "age": 40}
        good = {"member_id": "M-100002", "service_date": "2026-03-15",
                "claim_amount": 120.50, "state": "MA",
                "zip_code": "02125", "age": 40}
        result = run_pipeline([bad, dict(bad), good], config=config)
        self.assertEqual(result["governed_count"], 1)
        # Repeat quarantines the same way (dedupe key released).
        self.assertEqual(
            result["reasons"],
            {QuarantineReason.DEIDENTIFICATION_FAILED: 2})
        # Scan off (default): the same record governs, proving the
        # quarantine above came from the scan, not generalization.
        config["safe_harbor_value_scan"] = False
        result = run_pipeline([bad], config=config)
        self.assertEqual(result["governed_count"], 1)

    def test_config_rejects_non_bool_value_scan(self):
        config = default_pipeline_config()
        self.assertEqual(validate_config(config), [])
        config["safe_harbor_value_scan"] = "yes"
        self.assertIn("safe_harbor_value_scan must be True or False",
                      validate_config(config))

    def test_cli_safe_harbor_value_scan_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "in.csv"
            inp.write_text(
                "member_id,service_date,claim_amount,state,zip_code,age\n"
                "M-100001,2026-03-15,120.50,MA,02125,40\n"
                "M-100002,2026-03-15,120.50,jane@example.com,02125,40\n")
            gov = Path(tmp) / "g.csv"
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli_main([str(inp), "--governed", str(gov),
                                 "--quarantine", str(Path(tmp) / "q.csv"),
                                 "--audit", str(Path(tmp) / "a.jsonl"),
                                 "--governed-export-mode", "safe_harbor",
                                 "--safe-harbor-value-scan"])
            self.assertEqual(code, 0)
            text = gov.read_text()
            rows = list(csv.DictReader(io.StringIO(text)))
        self.assertEqual(len(rows), 1)
        self.assertIn("deidentification_failed", out.getvalue())
        self.assertNotIn("jane@example.com", text)



class TestSafeHarborQuarantineExport(unittest.TestCase):
    def _quarantined(self):
        rich = good_record(state="MA", city="Boston",
                           zip_code="02125-1234", age="95",
                           admission_date="2026-03-01",
                           discharge_date="2026-03-04",
                           dob="1930-06-01", claim_amount="-5.00")
        return [(rich, "invalid_amount")]

    def test_safe_harbor_export_generalizes_optional_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.csv"
            write_quarantine_csv(path, self._quarantined(),
                                 export_mode="safe_harbor")
            text = path.read_text()
            rows = list(csv.DictReader(io.StringIO(text)))
        row = rows[0]
        self.assertEqual(row["service_year"], "2026")
        self.assertNotIn("service_date", row)
        self.assertEqual(row["state"], "MA")
        self.assertEqual(row["zip_code"], "021")
        self.assertEqual(row["age"], "90+")
        self.assertEqual(row["admission_year"], "2026")
        self.assertEqual(row["discharge_year"], "2026")
        self.assertEqual(row["birth_year"], "1930")
        self.assertEqual(row["reason"], "invalid_amount")
        # reason stays last, extras in declared order before it.
        keys = list(row.keys())
        self.assertEqual(keys[-1], "reason")
        self.assertEqual(
            [k for k in keys
             if k in QUARANTINE_SAFE_HARBOR_EXTRA_COLUMNS],
            ["state", "zip_code", "age", "admission_year",
             "discharge_year", "birth_year"])
        for leak in ("2026-03-15", "2026-03-01", "1930-06-01",
                     "02125", "Boston", "M-100001", "Patient 1"):
            self.assertNotIn(leak, text)

    def test_ungeneralizable_fields_blank_never_raw(self):
        bad = good_record(state="jane@example.com", zip_code="0212",
                          age="old", admission_date="not-a-date",
                          discharge_date="2026-03-04",
                          dob="1930-06-01",
                          date_of_birth="1931-06-01")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.csv"
            write_quarantine_csv(path, [(bad, "deidentification_failed")],
                                 export_mode="safe_harbor")
            text = path.read_text()
            row = list(csv.DictReader(io.StringIO(text)))[0]
        # Bad fields blank; the well-formed neighbour still exports.
        self.assertEqual(row["state"], "")
        self.assertEqual(row["zip_code"], "")
        self.assertEqual(row["age"], "")
        self.assertEqual(row["admission_year"], "")
        self.assertEqual(row["discharge_year"], "2026")
        # Conflicting birth years: blank, not a guess.
        self.assertEqual(row["birth_year"], "")
        for leak in ("jane@example.com", "0212", "old", "not-a-date",
                     "1930", "1931"):
            self.assertNotIn(leak, text)

    def test_restricted_zip_and_idempotent_values(self):
        rec = good_record(zip_code="03601", age="90+",
                          admission_year=2025)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.csv"
            write_quarantine_csv(path, [(rec, "duplicate_record")],
                                 export_mode="safe_harbor")
            row = list(csv.DictReader(io.StringIO(
                path.read_text())))[0]
        self.assertEqual(row["zip_code"], "000")
        self.assertEqual(row["age"], "90+")
        self.assertEqual(row["admission_year"], "2025")

    def test_safe_harbor_overrides_full_date_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.csv"
            write_quarantine_csv(path, self._quarantined(),
                                 date_mode="full",
                                 export_mode="safe_harbor")
            text = path.read_text()
        self.assertIn("service_year", text.splitlines()[0])
        self.assertNotIn("2026-03-15", text)

    def test_standard_default_drops_optional_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.csv"
            write_quarantine_csv(path, self._quarantined())
            text = path.read_text()
            rows = list(csv.DictReader(io.StringIO(text)))
        self.assertEqual(tuple(rows[0].keys()), QUARANTINE_COLUMNS)
        self.assertNotIn("021", text.splitlines()[1].split(",")[0])

    def test_invalid_export_mode_refused_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.csv"
            for bad in ("safe-harbor", "SAFE_HARBOR", "", None, 2026):
                with self.assertRaises(ValueError):
                    write_quarantine_csv(path, self._quarantined(),
                                         export_mode=bad)
            self.assertFalse(path.exists())
            write_quarantine_csv(path, [], export_mode="safe_harbor")
            self.assertEqual(path.read_text().splitlines(),
                             [",".join(QUARANTINE_YEAR_ONLY_COLUMNS)])

    def test_config_quarantine_export_mode_validated(self):
        cfg = default_pipeline_config()
        self.assertEqual(cfg["quarantine_export_mode"], "standard")
        self.assertTrue(is_secure(cfg))
        cfg["quarantine_export_mode"] = "safe_harbor"
        self.assertTrue(is_secure(cfg))
        # Export shape only: in-memory records untouched.
        result = run_pipeline([good_record(claim_amount="-5.00",
                                           zip_code="02125")],
                              config=cfg)
        self.assertEqual(result["quarantined"][0][0]["zip_code"],
                         "02125")
        for bad in ("safe-harbor", "", None, 2026):
            cfg["quarantine_export_mode"] = bad
            self.assertIn(
                "quarantine_export_mode must be 'standard' or "
                "'safe_harbor'", validate_config(cfg))

    def test_cli_quarantine_safe_harbor_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "in.csv"
            inp.write_text(
                "member_id,service_date,claim_amount,state,zip_code,"
                "age,admission_date\n"
                "M-100001,2026-03-15,-5.00,MA,02125,95,2026-03-01\n"
                "M-100002,2026-03-15,120.50,MA,02125,40,2026-03-01\n")
            quar = Path(tmp) / "q.csv"
            with redirect_stdout(io.StringIO()):
                code = cli_main([str(inp),
                                 "--governed", str(Path(tmp) / "g.csv"),
                                 "--quarantine", str(quar),
                                 "--audit", str(Path(tmp) / "a.jsonl"),
                                 "--quarantine-export-mode",
                                 "safe_harbor"])
            self.assertEqual(code, 0)
            text = quar.read_text()
            rows = list(csv.DictReader(io.StringIO(text)))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["service_year"], "2026")
        self.assertEqual(rows[0]["zip_code"], "021")
        self.assertEqual(rows[0]["age"], "90+")
        self.assertEqual(rows[0]["admission_year"], "2026")
        self.assertNotIn("02125", text)
        self.assertNotIn("2026-03-15", text)


class TestDiagnosisCodeGate(unittest.TestCase):
    def test_identifier_or_unusable_diagnosis_quarantines(self):
        # diagnosis_code is the one free-text-ish field governed
        # output keeps; an identifier hiding in it must not govern
        # verbatim, and an identical repeat quarantines with the
        # same reason (checked before dedupe), not as a duplicate.
        for bad in ("SSN 123-45-6789", "jane@example.com",
                    "call 555-123-4567", {"x": 1}, ["E11.9"], True):
            result = run_pipeline([good_record(diagnosis_code=bad),
                                   good_record(diagnosis_code=bad)])
            self.assertEqual(result["governed"], [], bad)
            self.assertEqual(
                result["reasons"],
                {QuarantineReason.DEIDENTIFICATION_FAILED: 2}, bad)
        # Ordinary codes still govern; an int code governs as its
        # decimal string form; missing/None/empty govern as "".
        for code, expected in (("E11.9", "E11.9"), (250, "250"),
                               (None, ""), ("", "")):
            result = run_pipeline([good_record(diagnosis_code=code)])
            self.assertEqual(result["governed"][0]["diagnosis_code"],
                             expected, code)
        self.assertIsNone(safe_diagnosis_code("123-45-6789"))
        self.assertEqual(safe_diagnosis_code("J45.909"), "J45.909")

    def test_writers_blank_unsafe_diagnosis(self):
        # Defense in depth: hand-built records that bypassed the
        # pipeline gates still cannot export an identifier hiding
        # in diagnosis_code, in either writer or export mode.
        with tempfile.TemporaryDirectory() as tmp:
            gov = Path(tmp) / "g.csv"
            write_governed_csv(gov, [{
                "member_hash": "abc", "service_date": "2026-03-15",
                "claim_amount": 10.0,
                "diagnosis_code": "SSN 123-45-6789"}])
            text = gov.read_text()
            self.assertNotIn("123-45-6789", text)
            self.assertEqual(
                list(csv.DictReader(io.StringIO(text)))[0]
                ["diagnosis_code"], "")
            for kwargs in ({}, {"date_mode": "year_only"},
                           {"export_mode": "safe_harbor"}):
                quar = Path(tmp) / "q.csv"
                write_quarantine_csv(
                    quar,
                    [(good_record(diagnosis_code="jane@example.com"),
                      QuarantineReason.DEIDENTIFICATION_FAILED),
                     (good_record(diagnosis_code="E11.9"),
                      QuarantineReason.BAD_AMOUNT)],
                    **kwargs)
                text = quar.read_text()
                self.assertNotIn("jane@example.com", text, kwargs)
                rows = list(csv.DictReader(io.StringIO(text)))
                self.assertEqual(rows[0]["diagnosis_code"], "", kwargs)
                self.assertEqual(rows[1]["diagnosis_code"], "E11.9",
                                 kwargs)



class TestConfigFailClosed(unittest.TestCase):
    def test_unknown_or_typo_keys_refused(self):
        # A typo'd key must not silently fall back to the default
        # mode: "governed_export_mod" previously validated clean and
        # ran standard mode while the caller believed Safe Harbor
        # export (and its value scan) was on.
        for typo in ("governed_export_mod", "safe_harbor_value_scann",
                     "log_phii", "audit_path", 42):
            cfg = default_pipeline_config()
            cfg[typo] = True
            problems = validate_config(cfg)
            self.assertEqual(len(problems), 1, typo)
            self.assertIn("unknown config key", problems[0], typo)
            self.assertFalse(is_secure(cfg), typo)
            with self.assertRaises(ValueError, msg=repr(typo)):
                run_pipeline([good_record()], config=cfg)
        # Every known key together still validates clean.
        self.assertEqual(validate_config(default_pipeline_config()), [])

    def test_non_dict_config_refused_not_crash(self):
        # A non-dict config (None, a string, a list from a malformed
        # config file) is one clear problem the pipeline refuses on,
        # not an AttributeError out of .get.
        for bad in (None, "secure", 42, [], [("log_phi", False)]):
            self.assertEqual(
                validate_config(bad),
                ["config must be a dict of known settings"], bad)
            self.assertFalse(is_secure(bad), bad)
            if bad is not None:
                with self.assertRaises(ValueError, msg=repr(bad)):
                    run_pipeline([good_record()], config=bad)
        # config=None still means "secure defaults" at the pipeline
        # entry point, unchanged.
        result = run_pipeline([good_record()], config=None)
        self.assertEqual(result["governed_count"], 1)


class TestCanonicalServiceDate(unittest.TestCase):
    def test_unpadded_date_governs_canonical_and_dedupes(self):
        # Direct-API records bypass the CSV reader's normalization:
        # "2026-3-15" previously governed verbatim and deduped
        # separately from "2026-03-15", so the same claim governed
        # twice. The gate now canonicalizes before keying/output.
        result = run_pipeline([
            good_record(service_date="2026-03-15"),
            good_record(service_date="2026-3-15"),
            good_record(service_date="2026-03-5",
                        member_id="M-100002"),
            good_record(service_date="0112-3-5",
                        member_id="M-100003"),
        ])
        self.assertEqual(
            [r["service_date"] for r in result["governed"]],
            ["2026-03-15", "2026-03-05", "0112-03-05"])
        self.assertEqual(result["reasons"],
                         {QuarantineReason.DUPLICATE: 1})
        # Impossible unpadded dates still quarantine normally.
        result = run_pipeline([good_record(service_date="2026-2-30")])
        self.assertEqual(result["reasons"],
                         {QuarantineReason.BAD_DATE: 1})

    def test_safe_harbor_repeat_unpadded_quarantines_same_reason(self):
        # The dedupe-key release on Safe Harbor failure must use the
        # canonical date, or an identical unpadded repeat would
        # quarantine as duplicate instead of deidentification_failed.
        cfg = default_pipeline_config()
        cfg["governed_export_mode"] = "safe_harbor"
        bad = good_record(service_date="2026-3-15", zip_code="bad!!")
        result = run_pipeline([bad, dict(bad)], config=cfg)
        self.assertEqual(result["governed_count"], 0)
        self.assertEqual(
            result["reasons"],
            {QuarantineReason.DEIDENTIFICATION_FAILED: 2})


class TestCanonicalMemberId(unittest.TestCase):
    def test_padded_member_id_hashes_as_plain_and_blank_refused(self):
        # Direct-API records bypass the CSV reader's value trimming:
        # " M-100001 " previously hashed as a different member from
        # "M-100001", and a blank ID hashed the empty string instead
        # of failing closed like every other unusable identity.
        self.assertEqual(hash_member_id(" M-100001 "),
                         hash_member_id("M-100001"))
        self.assertEqual(hash_member_id("\t123\n"),
                         hash_member_id(123))
        # Interior whitespace is part of the ID, not padding.
        self.assertNotEqual(hash_member_id("M 100001"),
                            hash_member_id("M100001"))
        for blank in ("", "   ", "\t\n"):
            with self.assertRaises(ValueError, msg=repr(blank)):
                hash_member_id(blank)

    def test_padded_member_id_dedupes_with_plain_form(self):
        # The same claim written padded and plain is one claim: the
        # second quarantines as duplicate, in standard mode and on
        # the Safe Harbor failure path (whose dedupe-key release
        # must also see the canonical hash). A spaces-only ID still
        # quarantines as missing, and its quarantine export now
        # writes a blank member_hash instead of a hash of spaces.
        result = run_pipeline([
            good_record(member_id="M-100001"),
            good_record(member_id=" M-100001 "),
            good_record(member_id="   "),
        ])
        self.assertEqual(result["governed_count"], 1)
        self.assertEqual(
            result["reasons"],
            {QuarantineReason.DUPLICATE: 1,
             QuarantineReason.MISSING_FIELD: 1})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.csv"
            write_quarantine_csv(path, result["quarantined"])
            rows = list(csv.DictReader(io.StringIO(path.read_text())))
            self.assertEqual(
                [row["member_hash"] for row in rows],
                [hash_member_id("M-100001"), ""])
        cfg = default_pipeline_config()
        cfg["governed_export_mode"] = "safe_harbor"
        bad = good_record(member_id=" M-100001 ", zip_code="bad!!")
        result = run_pipeline([bad, dict(bad)], config=cfg)
        self.assertEqual(result["governed_count"], 0)
        self.assertEqual(
            result["reasons"],
            {QuarantineReason.DEIDENTIFICATION_FAILED: 2})



class TestPresentButFalsyRequiredFields(unittest.TestCase):
    def test_zero_member_id_governs_and_dedupes_with_string_form(self):
        # member_id 0 is a real int ID: it hashes as "0" and
        # dedupes with the string form, like 123/"123". The old
        # falsy missing-field check quarantined 0 as
        # missing_required_field while "0" governed, so the same
        # claim's fate depended on the feed's JSON typing.
        self.assertEqual(hash_member_id(0), hash_member_id("0"))
        result = run_pipeline([good_record(member_id=0),
                               good_record(member_id="0")])
        self.assertEqual(result["governed_count"], 1)
        self.assertEqual(result["governed"][0]["member_hash"],
                         hash_member_id("0"))
        self.assertEqual(result["reasons"],
                         {QuarantineReason.DUPLICATE: 1})

    def test_present_but_falsy_values_get_their_own_reason(self):
        # Present-but-falsy is not missing: a zero/False amount is
        # invalid_amount and a zero/False date is
        # unparseable_date, while absent/None/"" stays
        # missing_required_field for every required field.
        for bad_amount in (0, 0.0, False):
            clean, reason = validate_record(
                good_record(claim_amount=bad_amount), set())
            self.assertIsNone(clean, bad_amount)
            self.assertEqual(reason, QuarantineReason.BAD_AMOUNT,
                             bad_amount)
        for bad_date in (0, False):
            clean, reason = validate_record(
                good_record(service_date=bad_date), set())
            self.assertIsNone(clean, bad_date)
            self.assertEqual(reason, QuarantineReason.BAD_DATE,
                             bad_date)
        for field in ("member_id", "service_date", "claim_amount"):
            for missing in (None, ""):
                clean, reason = validate_record(
                    good_record(**{field: missing}), set())
                self.assertIsNone(clean, (field, missing))
                self.assertEqual(
                    reason, QuarantineReason.MISSING_FIELD,
                    (field, missing))
            rec = good_record()
            del rec[field]
            clean, reason = validate_record(rec, set())
            self.assertIsNone(clean, field)
            self.assertEqual(reason, QuarantineReason.MISSING_FIELD,
                             field)


class TestPaddedDirectApiFields(unittest.TestCase):
    def test_padded_service_date_governs_and_dedupes(self):
        # The CSV reader trims every value and member_id /
        # claim_amount tolerate padding on the direct API, but a
        # padded date quarantined as unparseable_date, so the
        # same claim governed from CSV and quarantined from a
        # feed that padded the field.
        result = run_pipeline([
            good_record(),
            good_record(service_date=" 2026-03-15 "),
            good_record(service_date="\t2026-03-15\n",
                        claim_amount="99.00"),
        ])
        self.assertEqual(result["governed_count"], 2)
        self.assertEqual(
            [r["service_date"] for r in result["governed"]],
            ["2026-03-15", "2026-03-15"])
        self.assertEqual(result["reasons"],
                         {QuarantineReason.DUPLICATE: 1})
        clean, reason = validate_record(
            good_record(service_date="   "), set())
        self.assertIsNone(clean)
        self.assertEqual(reason, QuarantineReason.BAD_DATE)

    def test_padded_diagnosis_code_is_trimmed(self):
        # A padded code governed verbatim (" E11.9\n") and a
        # spaces-only code governed as "   " instead of the
        # empty code a missing one yields.
        self.assertEqual(safe_diagnosis_code(" E11.9\n"), "E11.9")
        self.assertEqual(safe_diagnosis_code("\tE11.9\t"), "E11.9")
        self.assertEqual(safe_diagnosis_code("   "), "")
        self.assertIsNone(safe_diagnosis_code(" 123-45-6789 "))
        result = run_pipeline([
            good_record(diagnosis_code=" E11.9 "),
            good_record(claim_amount="99.00",
                        diagnosis_code="   "),
        ])
        self.assertEqual(
            [r["diagnosis_code"] for r in result["governed"]],
            ["E11.9", ""])


class TestSafeHarborBlankOptionalFields(unittest.TestCase):
    def test_blank_optional_fields_govern_and_state_trims(self):
        # The CSV reader trims every value, so a spaces-only
        # optional field arrives as "" (omitted) from CSV; from a
        # padding direct-API feed it quarantined the whole claim
        # as deidentification_failed (ZIP/age/date), while a
        # padded or spaces-only state governed verbatim. A falsy
        # non-blank ZIP (0/False) passed through ungeneralized.
        cfg = default_pipeline_config()
        cfg["governed_export_mode"] = "safe_harbor"
        result = run_pipeline([
            good_record(state=" MA ", zip_code="   ", age="  ",
                        admission_date="   ", dob="\t"),
            good_record(claim_amount="99.00", state="   "),
            good_record(claim_amount="98.00", zip_code=0),
            good_record(claim_amount="97.00", zip_code=False),
        ], config=cfg)
        self.assertEqual(result["governed_count"], 2)
        self.assertEqual(result["governed"][0]["state"], "MA")
        for field in ("zip_code", "age", "admission_year",
                      "birth_year"):
            self.assertNotIn(field, result["governed"][0])
        self.assertNotIn("state", result["governed"][1])
        self.assertEqual(
            result["reasons"],
            {QuarantineReason.DEIDENTIFICATION_FAILED: 2})

    def test_blank_optional_fields_direct_and_quarantine_export(self):
        out = safe_harbor_record(good_record(
            state=" MA ", zip_code="", age="   ",
            admission_date="  "))
        self.assertEqual(out["state"], "MA")
        for field in ("zip_code", "age", "admission_date",
                      "admission_year"):
            self.assertNotIn(field, out)
        for bad_zip in (0, False):
            with self.assertRaises(ValueError):
                safe_harbor_record(good_record(zip_code=bad_zip))
        rec = good_record(state=" MA ", zip_code="   ", age="  ",
                          admission_date="   ", admission_year=2025,
                          dob="  ", birth_year=1930)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.csv"
            write_quarantine_csv(
                path, [(rec, "invalid_amount")],
                export_mode="safe_harbor")
            row = list(csv.DictReader(
                io.StringIO(path.read_text())))[0]
        self.assertEqual(row["state"], "MA")
        self.assertNotIn("zip_code", row)
        self.assertNotIn("age", row)
        # A blank raw date falls back to its already-generalized
        # year instead of blanking it.
        self.assertEqual(row["admission_year"], "2025")
        self.assertEqual(row["birth_year"], "1930")


class TestCliOutputPathCollisions(unittest.TestCase):
    """An output naming the input (or another output) is refused.

    Before this guard, --governed pointing at the input CSV ran
    clean (exit 0) and replaced the raw claims file with the
    governed output, and --governed == --quarantine silently
    clobbered one output with the other.
    """

    def _write_input(self, tmp):
        path = Path(tmp) / "input.csv"
        path.write_text(
            "member_id,service_date,claim_amount,diagnosis_code\n"
            "M-100001,2026-03-15,10.00,E11\n")
        return path

    def test_output_naming_input_refused_and_input_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = self._write_input(tmp)
            original = inp.read_text()
            quar, aud = Path(tmp) / "q.csv", Path(tmp) / "a.jsonl"
            # Alias form (./) of the input, and the audit trail
            # (which appends) naming the input: both refused.
            for governed, audit in (
                    (str(Path(tmp) / "." / "input.csv"), str(aud)),
                    (str(Path(tmp) / "g.csv"), str(inp))):
                err = io.StringIO()
                with redirect_stderr(err):
                    code = cli_main([str(inp), "--governed", governed,
                                     "--quarantine", str(quar),
                                     "--audit", audit])
                self.assertEqual(code, 2)
                self.assertIn("same file", err.getvalue())
                self.assertEqual(inp.read_text(), original)
                self.assertFalse(quar.exists())
                self.assertFalse(aud.exists())

    def test_duplicate_outputs_refused_and_nothing_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = self._write_input(tmp)
            same = Path(tmp) / "same.csv"
            same.write_text("sentinel\n")
            aud = Path(tmp) / "a.jsonl"
            err = io.StringIO()
            with redirect_stderr(err):
                code = cli_main([str(inp), "--governed", str(same),
                                 "--quarantine", str(same),
                                 "--audit", str(aud),
                                 "--summary-json", str(aud)])
            self.assertEqual(code, 2)
            self.assertIn("same file", err.getvalue())
            self.assertEqual(same.read_text(), "sentinel\n")
            self.assertFalse(aud.exists())


if __name__ == "__main__":
    unittest.main()
