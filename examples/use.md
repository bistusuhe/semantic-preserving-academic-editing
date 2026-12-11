# Minimal invocation · illustrative output

Ask an Agent with this skill installed: “Use semantic-preserving-academic-editing to polish examples/input.md for a journal Results section. Return the full English text, an edit ledger and sources. Keep the scientific claims intact.” For Chinese, a corresponding request is “请润色这段讨论，保留结论强度，按句说明修改理由。”

**Illustrative clean text**

At 20 °C, the results suggest that drift may decrease in coated samples [4]. No change was detected in uncoated samples (Fig. 2).

| Source ID | Original → revision | Type and reason | Fact bindings |
|---|---|---|---|
| P1.S1 | results suggests → results suggest | Agreement with the plural subject | input.md ¶1 S1, “At 20 °C” and “may decrease in coated samples [4]” qualify the coated-sample claim |
| P1.S2 | Identical to source | No intervention | input.md ¶1 S2, “No change was detected in uncoated samples (Fig. 2)” describes the observation and its figure |

Input ID: input.md, example v1. Status: complete. Pending author decisions: none. The full verbatim before/after rows are available by replay below. This miniature illustrates the interface; platform cases use their own fields and source materials.

## Replay an edit record

From the installed skill root, with a writable current directory for outputs, run:

```sh
python3 scripts/replay.py examples/input.md examples/edits.json --draft draft.md --report alignment.json
python3 scripts/replay.py examples/input.md examples/edits.json --verify draft.md
```

On the harness use absolute script and example paths under `/skills/weekly-skill` and write working files in `/app/work`. For a real case replace both example paths with its source and newly generated ledger. Use a UTF-8 source with original line endings and a JSON array in source order. Each row has a unique `id`, a `source` locator, exact `before`, and an array `edits`. For each edit give `old`, `new`, `kind`, and `reason`. Use enough neighboring text to make each old span unique within the row; anchor insertions to an existing word or punctuation. Keep replacements nonoverlapping on the same original string. Empty `new` deletes the specified span. Whitespace between rows is copied byte for byte. Include unchanged headings, code or other opaque blocks as identity rows. Additional evidence and author-query fields pass through to the report.

A structural or verification error returns a nonzero exit. Changed numeric, formula, citation or claim-cue inventories appear as per-row review signals; inspect the actual claim before resolving these. A grammatical inflection or authorized translation may legitimately trigger a review signal. Store the decision with the row. A zero exit certifies successful replay only.
