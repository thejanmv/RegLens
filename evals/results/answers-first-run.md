# Answer results, first run (before fixes)

Kept for comparison. See [the current results](answers.md) and the README for what changed.

Run 2027-01-01. Answers: `openai/gpt-oss-120b`. Marking: `openai/gpt-oss-20b`.

| Measure | Result |
|---|---|
| Answerable questions answered | 23/30 (77%) |
| Of those, cites an expected clause | 20/23 (87%) |
| Answers fully supported by the cited clauses (faithfulness) | 23/23 (100%) |
| Answers that address the question | 23/23 (100%) |
| Unanswerable questions declined | 10/10 (100%) |
| Answers blocked because a quote was not real | 7 |
| p95 time to answer | 1.2 s |
| Average tokens per question | 1586 |

## Needs a look

- `cps230-08` Who carries final accountability for overseeing operational risk management? cites cpg-230 PDF page 8, cps-230 paragraph 21
- `cps230-09` How often must the business continuity plan be exercised? not answered (quote check failed; right clause was retrieved)
- `cps230-10` Which kinds of service provider can be exempt from the formal agreement requirements? not answered (quote check failed; right clause was retrieved)
- `cps230-11` What does APRA do if it finds serious weaknesses in how we manage operational risk? not answered (quote check failed; right clause was retrieved)
- `cps234-05` On what basis must information assets be classified? not answered (quote check failed; right clause was retrieved)
- `cps234-06` What counts as an information security incident? cites cpg-234 PDF page 25
- `cps234-07` Our data is held by an outside supplier. What must we assess about them? cites cpg-230 PDF page 22, cpg-230 PDF page 10
- `cps234-08` Who is ultimately responsible for information security? not answered (quote check failed; right clause was retrieved)
- `cpg234-03` What should a cyber security training program for staff cover? not answered (quote check failed; right clause was retrieved)
- `cpg234-04` Why might hardware security modules be used for encryption keys? not answered (quote check failed; right clause was retrieved)
