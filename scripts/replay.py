"""Reconstruct an edited UTF-8 manuscript from an ordered, source-anchored ledger."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

# Ordered inventories within a sentence. The editor still verifies attachment.
SIGNALS = {
    "number/unit": r"[+−-]?(?:\d+(?:[.,]\d+)*|\.\d+)(?:[eE][+−-]?\d+)?(?:[ \t]*(?:%|‰|°[CF]|μm|µm|nm|mm|cm|km|mg|kg|mL|ms|Hz|kPa|MPa|mM|mol|s\b|h\b|K\b))?",
    "reference": r"\\(?:cite\w*|eqref|ref|label)(?:\[[^\]]*\])*\{[^}]+\}|\[\d+(?:[\s,;–—-]+\d+)*\]|\b(?:Fig(?:ure)?s?\.?|Tables?|Eq(?:uation)?s?\.?)\s*\(?\d+[A-Za-z]?\)?|(?:图|表|式)\s*\d+[A-Za-z]?",
    "formula": r"\$\$[\s\S]*?\$\$|(?<!\\)\$[^$\n]+\$|\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]",
    "claim cue": r"\b(?:only|not|no|never|all|any|some|most|each|may|might|could|must|suggest\w*|caus\w*|associated|significant\w*|unless|except|at least|up to)\b|并非|未能|尚未|仅|可能|提示|导致|相关|显著|至少|至多|所有|部分",
}


def require_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} needs nonblank text")
    return value


def cue_key(value):
    value = value.casefold()
    # Inflectional agreement repairs keep the same evidential verb.
    if value in {"suggest", "suggests", "suggested", "suggesting"}:
        return "suggest"
    return value


def revise(before, edits):
    if not isinstance(edits, list):
        raise ValueError("edits must be an array")
    patches = []
    for edit in edits:
        old = require_text(edit["old"], "old")
        new = edit["new"]
        if not isinstance(new, str) or old == new:
            raise ValueError(f"invalid or redundant replacement for {old!r}")
        for key in ("kind", "reason"):
            require_text(edit.get(key), key)
        start = before.find(old)
        if start < 0 or before.find(old, start + 1) >= 0:
            raise ValueError(f"old span absent or ambiguous; expand its context: {old!r}")
        patches.append((start, start + len(old), new))
    pieces = []
    end = 0
    for left, right, new in sorted(patches):
        if left < end:
            raise ValueError("edits overlap on the original sentence")
        pieces.extend((before[end:left], new))
        end = right
    return "".join(pieces) + before[end:]


def replay(source, rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("ledger must be a nonempty array")
    cursor, pieces, aligned, ids = 0, [], [], set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("each ledger row must be an object")
        rid = require_text(row.get("id"), "id")
        if rid in ids:
            raise ValueError(f"duplicate id: {rid}")
        ids.add(rid)
        require_text(row.get("source"), f"{rid} source")
        before = require_text(row.get("before"), f"{rid} before")
        start = source.find(before, cursor)
        if start < 0 or source[cursor:start].strip():
            raise ValueError(f"{rid}: row missing, out of order, or skips source text")
        try:
            after = revise(before, row["edits"])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"{rid}: {error}") from error
        warnings = []
        for label, pattern in SIGNALS.items():
            flags = re.IGNORECASE if label == "claim cue" else 0
            original = re.findall(pattern, before, flags)
            revised = re.findall(pattern, after, flags)
            if label == "claim cue":
                changed = list(map(cue_key, original)) != list(map(cue_key, revised))
            else:
                changed = original != revised
            if changed:
                warnings.append({"signal": label, "before": original, "after": revised})
        aligned.append(dict(row, after=after, review=warnings))
        pieces.extend((source[cursor:start], after))
        cursor = start + len(before)
    if source[cursor:].strip():
        raise ValueError("unmapped source text after the last row")
    return "".join(pieces) + source[cursor:], aligned


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--draft", type=Path, help="write the reconstructed manuscript")
    parser.add_argument("--verify", type=Path, help="compare an independently saved UTF-8 draft")
    parser.add_argument("--report", type=Path, help="write aligned rows and review signals")
    args = parser.parse_args()
    paths = [p.resolve() for p in (args.source, args.ledger, args.verify) if p]
    for output in (args.draft, args.report):
        if output:
            if output.resolve() in paths:
                parser.error("use distinct input and output paths")
            paths.append(output.resolve())
    try:
        raw = args.source.read_bytes()
        source = raw.decode("utf-8")
        rows = json.loads(args.ledger.read_text(encoding="utf-8-sig"))
        draft, aligned = replay(source, rows)
        data = draft.encode("utf-8")
        if args.verify and args.verify.read_bytes() != data:
            raise ValueError("saved draft differs from replay (including line endings)")
        summary = {
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "draft_sha256": hashlib.sha256(data).hexdigest(),
            "rows": len(aligned),
            "edits": sum(len(r["edits"]) for r in aligned),
            "review_ids": [r["id"] for r in aligned if r["review"]],
        }
        if args.draft:
            args.draft.write_bytes(data)
        if args.report:
            report = dict(summary, alignment=aligned)
            args.report.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode())
        print(json.dumps(summary, ensure_ascii=True))
    except (KeyError, TypeError, ValueError, OSError) as error:
        parser.exit(1, f"replay failed: {error}\n")


if __name__ == "__main__":
    main()
