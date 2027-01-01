# Source documents

PDFs go in `corpus/raw/` and are not committed. Sizes checked 1 January 2027.

| Save as | Document | Size |
|---|---|---|
| `F2026L00475.pdf` | CPS 230 Operational Risk Management, in force 1 July 2026 | 365 KB |
| `F2018L01745.pdf` | CPS 234 Information Security, in force 1 July 2019 | 756 KB |
| `cpg-230.pdf` | CPG 230 practice guide | 396 KB |
| `cpg-234.pdf` | CPG 234 practice guide | 857 KB |

Links are in `corpus/manifest.yaml`. Downloaded 1 January 2027. To check a copy is the same file:

| File | SHA-256 |
|---|---|
| `F2026L00475.pdf` | `182a241027c4284d81b3aa6405ef47659594a66ece2648f6751cecb382320517` |
| `F2018L01745.pdf` | `d86abbb56970dd46b3cb5e91f33a30ad1186450c52ee89eaafe302404ed8a9a9` |
| `cpg-230.pdf` | `0927f6eea402f5d89e735ff91bedf675c2e21cb3ce523969b8699d667f78fcac` |
| `cpg-234.pdf` | `38116fa7dc9c103e9c3e8931df389bf002f7d878040cb2c11f175a18125635dd` |

## Things to know

- CPG 230 reprints CPS 230 paragraphs inside the guide, so search can return the guide where the
  standard is the better citation. This explains one of the three search misses.
- CPG 234 dates from June 2019 and still refers to older standards such as CPS 232.
- The guides are cited by PDF page, which is one more than the printed page number in CPG 230.
- CPG 234 states a CC BY 3.0 Australia licence on page 2. Confirm the others before publishing
  any of their text.

Not in the manifest yet: the OAIC privacy guidelines and the Guidance for AI Adoption. Both sites
refuse automated access, so a person needs to download them in a browser.
