# Answer results

Run 2027-01-01. Answers: `openai/gpt-oss-120b`. Marking: `openai/gpt-oss-20b`.

| Measure | Result |
|---|---|
| Answerable questions answered | 29/30 (97%) |
| Of those, cites an expected clause | 27/29 (93%) |
| Answers fully supported by the cited clauses (faithfulness) | 29/29 (100%) |
| Answers that address the question | 29/29 (100%) |
| Unanswerable questions declined | 10/10 (100%) |
| Answers blocked because a quote was not real | 1 |
| p95 time to answer | 1.7 s |
| Average tokens per question | 1772 |

## Needs a look

- `cps230-08` Who carries final accountability for overseeing operational risk management? cites cpg-230 PDF page 8, cpg-230 PDF page 8
- `cps234-06` What counts as an information security incident? cites cpg-234 PDF page 25, cpg-234 PDF page 24
- `cps234-07` Our data is held by an outside supplier. What must we assess about them? not answered (quote check failed; right clause not retrieved)
