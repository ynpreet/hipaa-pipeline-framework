"""PHI access audit logging: append-only JSON-lines audit trail.

Every governed or quarantined record writes one audit entry with a
reason, so nothing disappears without a trace. Entries carry a UTC
timestamp so the trail can be reviewed in order, and entries() reads
the trail back for review. Each entry is also hash-chained: it
carries prev_hash (the previous entry's entry_hash, or the genesis
value for the first entry) and entry_hash (SHA-256 over the entry's
canonical JSON, prev_hash included), so editing, deleting, or
reordering an earlier entry breaks verify_chain() instead of
reading back clean. This is tamper-evidence, not tamper-proofing:
whoever can rewrite the whole file can recompute the chain, so
production use still needs retention, access control, external
anchoring, and review processes around it. This is a pattern, not
a compliant audit system on its own.
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

GENESIS_HASH = "0" * 64


def _entry_digest(entry):
    """SHA-256 of an entry's canonical JSON, entry_hash excluded."""
    payload = {key: value for key, value in entry.items()
               if key != "entry_hash"}
    canonical = json.dumps(payload, sort_keys=True,
                           separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class AuditLog:
    def __init__(self, path):
        self.path = Path(path)

    def _last_entry(self):
        if not self.path.exists():
            return None
        # Read only the tail: appending must stay O(1) in trail
        # size, not re-read the whole file per entry. Widen the
        # window until it holds a complete last line.
        size = self.path.stat().st_size
        if size == 0:
            return None
        window = 65536
        while True:
            with open(self.path, "rb") as f:
                f.seek(max(0, size - window))
                tail = f.read().decode("utf-8", errors="replace")
            lines = [line for line in tail.splitlines()
                     if line.strip()]
            if not lines:
                return None
            if size <= window or "\n" in tail.rstrip("\n"):
                break
            window *= 4
        try:
            last = json.loads(lines[-1])
        except ValueError:
            raise ValueError(
                "refusing to append to a corrupt audit trail: "
                "last line is not valid JSON") from None
        if not isinstance(last, dict):
            raise ValueError(
                "refusing to append to a corrupt audit trail: "
                "last line is not a JSON object")
        return last

    def write(self, action, member_hash, reason=None):
        last = self._last_entry()
        if last is None:
            prev_hash = GENESIS_HASH
        elif isinstance(last.get("entry_hash"), str):
            prev_hash = last["entry_hash"]
        else:
            # A legacy (pre-chain) entry has no entry_hash; chain
            # from its digest so tampering with it after this
            # append is still detected.
            prev_hash = _entry_digest(last)
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action": action,
            "member_hash": member_hash,
            "reason": reason,
            "prev_hash": prev_hash,
        }
        entry["entry_hash"] = _entry_digest(entry)
        with open(self.path, "a") as f:
            f.write(json.dumps(entry) + "\n")

    def entries(self):
        """Read the trail back as a list of dicts, in written order.

        Returns [] when the trail does not exist yet, so a fresh
        pipeline run can review before any entry is written.
        """
        if not self.path.exists():
            return []
        return [json.loads(line) for line in
                self.path.read_text().splitlines() if line.strip()]

    def verify_chain(self):
        """Check the hash chain over the whole trail.

        Returns {"valid": bool, "entries": int, "broken_at": index
        or None}. A chained entry is valid only when its prev_hash
        matches the previous entry and its entry_hash recomputes
        from its contents, so an edited, deleted, or reordered
        entry is reported at the first index that no longer fits.
        Legacy entries written before chaining are accepted only as
        a prefix (their contents cannot be verified, but the first
        chained entry must chain from the last legacy entry's
        digest); a legacy entry after chaining has started, a
        malformed line, or a non-object line breaks the chain.
        An empty or missing trail is valid with zero entries.
        """
        if not self.path.exists():
            return {"valid": True, "entries": 0, "broken_at": None}
        lines = [line for line in
                 self.path.read_text().splitlines() if line.strip()]
        expected_prev = GENESIS_HASH
        chained = False
        for index, line in enumerate(lines):
            try:
                entry = json.loads(line)
            except ValueError:
                return {"valid": False, "entries": len(lines),
                        "broken_at": index}
            if not isinstance(entry, dict):
                return {"valid": False, "entries": len(lines),
                        "broken_at": index}
            if "entry_hash" not in entry and "prev_hash" not in entry:
                if chained:
                    return {"valid": False, "entries": len(lines),
                            "broken_at": index}
                expected_prev = _entry_digest(entry)
                continue
            chained = True
            if entry.get("prev_hash") != expected_prev or \
                    entry.get("entry_hash") != _entry_digest(entry):
                return {"valid": False, "entries": len(lines),
                        "broken_at": index}
            expected_prev = entry["entry_hash"]
        return {"valid": True, "entries": len(lines),
                "broken_at": None}

    def summary(self):
        """Tally the trail: total entries, by action, by reason.

        Returns {"total": int, "by_action": {...}, "by_reason": {...}}.
        An empty or missing trail summarizes to all zeros, so a
        reviewer can call this before any run without special-casing.
        """
        from collections import Counter

        by_action, by_reason = Counter(), Counter()
        for entry in self.entries():
            by_action[entry.get("action")] += 1
            if entry.get("reason"):
                by_reason[entry.get("reason")] += 1
        return {
            "total": sum(by_action.values()),
            "by_action": dict(by_action),
            "by_reason": dict(by_reason),
        }
