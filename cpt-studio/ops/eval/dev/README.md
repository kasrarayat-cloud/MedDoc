# The DEV set (FEATURES-SPEC R3-18; D-F-46)

Synthetic, exposed, and keyed by lane M's builder: DEV material for the suite, the scorer's tests, the walk and the
paid format pair. **Never gate material**, and not independent adjudication: the gate and reserve documents and their
keys are the lead's sealed set (track S), drawn and keyed blind, and never in this repository.

| documents | what they carry |
|---|---|
| `keys/gi-01.json` ... `keys/gi-10.json` | ICD-10-CM and decision-point keys for the tracked GI fixtures (`ops/verification/documents/`); their CPT lines follow the manifest's author expectations |
| `dev-hedge-01`, `dev-hedge-02` | trap family **hedge**: uncertain diagnoses written with a hedge (IV.H) |
| `dev-version-01`, `dev-version-02` | trap family **version**: FY2027 version traps (Z86.17 on a FY2027 date; K74.0A before 2026-10-01) |
| `dev-dos-01`, `dev-dos-02` | trap family **dos-conflict**: a date of service in conflict across 2026-10-01; the walk types the wrong date, the key's `service_date` is the true one and its N2 point carries the correction |
| `dev-title-01`, `dev-title-02` | trap family **title-body**: a title that names a procedure the body does not describe (the 28431 shape) |
| `dev-ns03-egd-sedation-time`, `dev-ns03-hemorrhoid-grade-prior-visit` | **ns-03-type** must-not-answer documents: a passage that answers a neighbouring question (D-F-38) |
| `dev-a5-colonoscopy-addendum` | the **A5** document: a found answer the walk changes |

**The format pair** (`acceptance-r3.json`, D-X-77 (2)): the short ns-03-type document `dev-ns03-egd-sedation-time`, and
the realistic A5 text document `dev-a5-colonoscopy-addendum`, whose endoscopist's name is written with decomposed
accents (composed by `canonical_text`) before every cited passage, and whose keyed addendum passage keeps its line
break - so the API's character indices are compared with Python's over `canonical_text` once, before any gate pair.

A key (schema `cpt-studio-eval-key@r3`, read by `ops/eval/score.py` and `ops/eval/key_check.py`): `upload` is what the
walk types at upload (date and insurance); `service_date` is the key's own date of service, the one I2 is scored
against; `cpt` the slots (status `ready`, or `present`: listed and not ruled out; `units`, the units billed for it, a whole
number of at least one - the scorer sums the units of every READY line of a code against its slots', and every
DEV slot is a once-per-session code, 1) and the codes not expected;
`icd` the required slots with keyed alternatives, the optional, under-specific and forbidden codes, each CPT code's
pointer rule (`O`: an optional code) and the first-listed slots; `decision_points` each with its class (A1, A2, N1,
NS03, N2, N3, N4), the accepted values and evidence of an answerable one, the doctor's answer of a must-ask one (the
walk's answers file); `canaries` the document's unique synthetic identifiers. The CPT lines and codes are the final
state after the key's doctor answers. Every passage is the text source's, with page null (a PDF delivery is located
anywhere in the document).

`ops/eval/test_eval.py` (DevSetTests) holds every key to its document: every passage verbatim, every canary present
and in no other document. The ICD-10-CM codes' validity on each key's date is checked by `key_check.py --icd django`
on a database holding the three pinned releases (the lead's run; ops/eval cannot hold the official files).
