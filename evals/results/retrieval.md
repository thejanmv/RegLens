# Retrieval results

Run 2027-01-01 on a laptop (arm64), 30 answerable questions.

| Search | Right clause in top 5 | Right clause first | MRR | p95 search time |
|---|---|---|---|---|
| Vector only (baseline) | 22/30 (73%) | 15/30 (50%) | 0.60 | 7 ms |
| Hybrid + rerank | 27/30 (90%) | 21/30 (70%) | 0.78 | 293 ms |

Internal passages returned to a public caller: 0.

## Misses

- Vector only (baseline): `cps230-08` Who carries final accountability for overseeing operational risk management? Got: cps-230 paragraph 21, cpg-230 PDF page 8, cpg-230 PDF page 8, cps-230 paragraph 26, cps-230 paragraph 23
- Vector only (baseline): `cps230-09` How often must the business continuity plan be exercised? Got: cpg-230 PDF page 15, cps-230 paragraph 39, cps-230 paragraph 33, cpg-230 PDF page 15, cps-230 paragraph 41
- Vector only (baseline): `cps230-10` Which kinds of service provider can be exempt from the formal agreement requirements? Got: cps-230 paragraph 58, cps-230 paragraph 54, cpg-230 PDF page 19, cps-230 paragraph 53, cpg-230 PDF page 23
- Vector only (baseline): `cps234-02` We found a serious security control weakness that we cannot fix soon. When must APRA be told? Got: cpg-234 PDF page 29, cpg-234 PDF page 39, cps-234 paragraph 29, cpg-230 PDF page 11, cpg-234 PDF page 24
- Vector only (baseline): `cps234-06` What counts as an information security incident? Got: cpg-234 PDF page 42, cps-234 paragraph 25, cpg-234 PDF page 24, cpg-234 PDF page 25, cps-234 paragraph 23
- Vector only (baseline): `cps234-07` Our data is held by an outside supplier. What must we assess about them? Got: cpg-234 PDF page 24, cpg-230 PDF page 22, cpg-230 PDF page 24, cpg-230 PDF page 20, cps-230 paragraph 60
- Vector only (baseline): `cpg230-01` What would a register of critical operations usually contain? Got: cps-230 paragraph 33, cpg-230 PDF page 14, cps-230 paragraph 39, cps-230 paragraph 35, cps-230 paragraph 34
- Vector only (baseline): `cpg230-02` Is an APRA practice guide legally enforceable? Got: cpg-234 PDF page 2, cpg-234 PDF page 4, cpg-234 PDF page 6, cpg-230 PDF page 20, cpg-234 PDF page 31
- Hybrid + rerank: `cps230-08` Who carries final accountability for overseeing operational risk management? Got: cpg-230 PDF page 8, cpg-230 PDF page 8, cps-230 paragraph 23, cps-230 paragraph 21, cps-230 paragraph 22
- Hybrid + rerank: `cps234-06` What counts as an information security incident? Got: cpg-234 PDF page 42, cpg-234 PDF page 25, cps-234 paragraph 24, cps-234 paragraph 25, cpg-234 PDF page 24
- Hybrid + rerank: `cps234-07` Our data is held by an outside supplier. What must we assess about them? Got: cps-230 paragraph 26, cpg-230 PDF page 22, cpg-230 PDF page 10, cps-230 paragraph 25, cps-230 paragraph 59
