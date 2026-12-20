# CPT Studio — anesthesia: a sixth category, coded from the anesthesia record — 2026-12-17

Recorded by the receiving session (b2984a7a) per AGENTS.md, in the first commit of `feat/cpt-anesthesia-20261217`,
before any code. Anesthesia is the release after 4.5 (D975). The full working record is the lead's decision log
(D960, D961, D964, D975, D982, D987, D1052, D1053) and its build plan of 2026-12-16. Every document named here is
synthetic.

## The owner's message, verbatim

2026-12-16 (D960):

> so this uplaods san would cover all the the medical category ? and also what about the anstesia? dont worry about any
> ama licnse or hippa contreact just make sure everythign works well on good accuracy at the relaese time i will swap
> all the hippa and ama liscne

Read (D960, class a; he may override): build it. Anesthesia becomes its own category, for anesthesia providers'
claims (groups, nurse anesthetists), coded from the anesthesia record. Sedation given by the doctor doing the
procedure (99151-99153, G0500) stays with that procedure's category, where today's fields already fit. It ships when
its accuracy is good (accuracy before speed). D975 made it the release after 4.5.

## Rulings

**R1 — the second named exception.** Nothing on the coding path reads a workspace's category except the release-3
feature scope (D-F-55, `studio/features.py`), and D390 (b) forbids a specialty's own engine, code list, routing or
rule. The fields D960 asks for — start and stop times, minutes and segments, physical status, the provider's role,
the procedure the code was chosen from — cannot be produced without an anesthesia text. So anesthesia becomes the
second named exception: a round made in an anesthesia workspace with ICD-10 on is marked `anesthesia@1` when it is
made, and is sent the anesthesia reader and checker texts. Fable still codes every line. There is no code list,
per-code rule table or routing by code (`tests/test_no_rule_engine.py` stands). The five existing categories'
requests stay byte-identical: their request-identity pins do not move. A later change to the anesthesia texts makes
`anesthesia@2`.

**R2 — anesthesia practices stand alone.** An anesthesia practice is never mixed with another specialty: anesthesia
is not offered as an added specialty of another practice, and no specialty is added to an anesthesia practice.

**R3 — the settlements** (the build plan's section 1, each read against the code and the research dossier):

- (a) *Minutes, never units.* A line paid by anesthesia time carries its minutes in its anesthesia details and leaves
  CPT Studio's `units` null. A line with no time keeps its count.
- (b) *No time units.* Time units are neither computed nor shown: their length, like any payer's rule, is reference
  data, never code. Only minutes are shown.
- (c) *The reader is not told base units.* It lists every code it considered, the unchosen ones as not_supported. The
  checker, told CMS's base units for the listed codes, confirms the choice.
- (d) *Base units are Medicare facts.* They are told only beside a Medicare claim, as CMS publishes them.
- (e) *The first round always asks* who personally performed, directed or supervised the anesthesia, the most cases
  directed at once across all patients and payers, and whether every condition of medical direction was met. These
  are never read from the record, even when it seems to say. So an anesthesia document takes two coding rounds: the
  office's answer produces the answered round.
- (f) *No dollar facts.* Locality, qualifying-provider and participation status are not asked: CPT Studio shows no
  dollar amounts.
- (g) *Principles, not lists.* The dossier's per-code facts become principles in the instructions. The only facts
  are CMS rows keyed by the codes the reader listed.
- (h) *The category-scoped text* is the exception R1 records.
- (i) *The specialty check's anesthesia row is listed only to anesthesia practices*, with one overlap sentence: an
  anesthesia record, with the note of the procedure it was for, is anesthesia's work; a procedure note alone is the
  procedure's specialty's. The five live categories' checks are unchanged. Measured first (D987, on release 4.4's
  code): in a GI practice an anesthesia record alone stopped before coding as another specialty, and with its
  colonoscopy note as mixed.

**Holds never change a line.** Each validation hold — minutes against their segments, times in order, the date of
service, one primary time line per provider, an add-on's primary, two providers' minutes on one code, a ready time
line with no practice answer — moves a line to needs_review with a reason. It never changes, narrows or drops a code
Fable wrote (D390 (c)).

## Told to the owner — he may veto any of these

R1; anesthesia practices standing alone (R2); time units and payer rules later (R3 b, f); two coding rounds per
anesthesia document (R3 e). Told on 2026-12-17 (D1053).

## Left with the owner

At release time, his: the AMA CPT licence, the ASA's relative value guide (which would also give commercial base
units) and HIPAA. NCCI procedure-pair edits are not needed for this release. A certified anesthesia coder to check
the test answer keys is still open since D960; without one, an independent Fable coder checks them and the limit is
stated. Synthetic data only, until he lifts it.

## Clarification, 2026-12-17 (after step S1's refutation; appended, nothing above changed)

"With ICD-10 on" in R1 means the ICD-10 feature in force in the workspace: mode `on` or `checker`, the condition under
which a round already keeps the CMS facts (`studio/jobs.py`, `ICD10_MODES`). The installed value is `checker`
(`ops/install.py`), so it is the mode live anesthesia rounds will be made with. A round made with ICD-10 `off` is never
marked.

## Clarification 2, 2026-12-17 (the lead's decisions after S2's refutation rounds, D1055 and D1056; appended, nothing above changed)

- **The provider is a role, never the direction relationship.** A line's provider is the role of the clinician the
  line is for, as the record names them: anesthesiologist, nurse anesthetist, anesthesiologist assistant, or not
  documented. Who personally performed, directed or supervised the anesthesia (the relationship the pricing
  modifiers rest on), the most cases directed at once, whether every condition of medical direction was met, and any
  trainee's part are the office's answers, never read from the record (R3 (e)). No line is ever for a trainee.
- **Where the anesthesia code comes from.** The anesthesia code is chosen from the procedure done and where; the
  procedure may be read from the note of the procedure sent with the record, which is part of anesthesia's work
  (R3 (i)). The anesthetic, its times and the provider's role come only from the anesthesia record. The diagnosis
  rules are the other categories' own.
- **The once-rule.** Each code is listed once, except that when two anesthesia providers each bill the anesthetic,
  its anesthesia code is listed once for each, on lines of their own.
- **Waiting stays waiting.** In an anesthesia round, a line that waits for the office's answer stays waiting whatever
  the second check says, and so does a code the second check adds that it says needs an answer: a disagreement is
  kept beside the line and never makes it decidable before the office answers (D960: direction is never guessed). A
  round that asked the office nothing holds such lines for a person, with CPT Studio's reason saying the direction
  facts were never asked.
- Nothing has been sent to the paid model, so the texts stay `anesthesia@1`.

## Clarification 3, 2026-12-17 (the lead's decisions after S2's third clinical re-attack, D1057; recorded by the session building the third repair, per AGENTS.md, before its code; appended, nothing above changed)

- **One named set of direction facts.** Who personally performed, directed or supervised the anesthesia, the most
  cases directed at once across all patients and payers, whether every condition of medical direction was met, and
  any trainee's part are one set, the direction facts, named in full once in each anesthesia text; every sentence that
  refers to them refers to that whole set, so each of the four gets the same order (R3-CLIN-1).
- **No answer step in an anesthesia workspace.** The answer step never searches an anesthesia record:
  `studio.features.for_workspace` gives `auto_answer` 'off' for an anesthesia workspace whatever `AUTO_ANSWER` says,
  so the direction facts are only ever the office's answers (R3 (e); R3-CLIN-2).
- **The diagnoses and every other line as in a DX round.** Waiting stays waiting (Clarification 2) changes nothing
  else: in an anesthesia round, the diagnoses and every line that is not waiting come out exactly as in a DX round
  given the same reads; only the waiting lines' statuses and reasons differ (R3-CLIN-3).
- **The never-asked hold only before any office answer.** Clarification 2's hold of a round that asked the office
  nothing applies only to a round made before the office answered anything (round 1); in an answered round, a waiting
  line that no question names waits on CPT Studio's own question, as in a DX round (R3-CLIN-4).
- R3-CLIN-5 (every CPT Studio reason on a code row shown on the page) goes to S6's list and lands before any release.
- The texts stay `anesthesia@1`: pair A is paid on b3625ffa's texts beside this repair (D971: paid evidence early),
  and the lead records which revision of the texts each paid read used.

## Clarification 4, 2026-12-18 (the lead's decisions D1061 and D1072, after S2's fourth and fifth re-attacks; appended, nothing above changed)

- **A waiting line is a needs_answer row.** When no question names a waiting line and one of its reviews carries its
  own question text, that text is asked as a new question naming only that line, after the other categories'
  questions, as their fallback asks a needs_answer row's - and counts as asked. The never-asked hold drops only the
  questions about the lines it holds.
- **Time lines wait before the office answers.** In an anesthesia round made before any office answer, every line
  whose block, as written, declares the kind `time` - read from the block as the reader wrote it, whether or not the
  rest of the block could be read; never from a code family - waits for the office's answer whatever its reviews say
  (the plan's S5 floor, brought forward and held toward the answer, never to an approvable state); when the round
  asked the office nothing it goes to a person with CPT Studio's never-asked reason.
- **The section markers' words are named.** Both anesthesia texts name every word the shared section reader treats as
  a marker - LINE, DX, REVIEW, MISSED, DXREVIEW, DXMISSED, END, and "Diagnosis" followed by a line label - and say
  no analysis line, bullet, label or heading may begin with one in any letter case, after a dash, a number, a bullet
  or emphasis, unless it is that marker. The shared reader stays as it is. The texts give no example.
- Nothing installed carries an anesthesia round, so the texts stay `anesthesia@1` until the first install.

## Clarification 5, 2026-12-18 (the lead's decision D1088, after S2's sixth re-attack; appended, nothing above changed)

- **The section-marker sentence states a principle, not a list of forms** (the owner's rule-by-principle, D324). Each
  re-attack found another lead the shared reader treats as a marker - "Diagnosis review D1:", "Dx: Missed ...",
  "Art. line:", "(p. 1) End ..." - and each named form left the next one open. Both anesthesia texts now say: every
  analysis line is a full sentence that begins with an ordinary word, never a heading or a label (a word or an
  abbreviation followed by a colon, a period or a bracket); and no line begins with one of the marker words or with
  "Diagnosis", in any letter case and after any mark, unless the line is that marker itself. The texts still give no
  example and list no lead forms; the shared reader stays as it is; a line the reader still takes for a marker keeps
  failing closed (the diagnoses go to a person).
- **CPT Studio's own question for a waiting line is always its own question** (Clarification 4's fallback), naming only
  that line: it never merges into another question whose words are the same.

## Clarification 6, 2026-12-18 (the lead's decision D1093, after S2's seventh re-attack; appended, nothing above changed)

- **The principle keeps the fifth repair's longer-word clause.** The sixth repair's sentence dropped it, and a full
  sentence such as one beginning "Lines L1 and L2 ..." or "Reviewed L1 ..." is still taken for a marker by the shared
  reader. Both texts say: every analysis line is a full sentence beginning with an ordinary word, never a heading or a
  label; and no line begins with a section marker's word, with a longer word that begins with one, or with
  "Diagnosis", in any letter case and after any mark, unless the line is that marker itself.
- **Clarification 5's second bullet is narrowed: CPT Studio's own questions merge only with each other.** Two waiting
  lines of one code get ONE question in CPT Studio's words naming both lines, as before the sixth repair - the page
  and the next round show a question's words and codes, never its lines, so two questions in the same words could not
  be told apart (R7-CLIN-2). CPT Studio's own question never merges into a coder's question, and a coder's question
  never merges into one of CPT Studio's (R6-CLIN-3). The DX fallback's merge for lines the reader itself lists
  needs_answer stays the DX round's (Clarification 3).
- **The text chase ends here.** A line the shared reader still takes for a marker that the texts do not plainly forbid
  keeps failing closed (the round's diagnoses go to a person); further such forms are recorded as known limits and
  measured on the paid pair B, not chased with more words.

## Clarification 7, 2026-12-18 (the lead's decision D1096, after S2's eighth re-attack; appended, nothing above changed)

- **The principle is about analysis lines only.** Read literally, "no line begins with ... a longer word that begins
  with one ... or with Diagnosis" also covers the final JSON's own keys ("missed_codes", "missed_diagnoses", the
  diagnosis keys); a model renaming a key to obey it would silently drop what that key carries. Both texts say "no
  analysis line" there; the JSON's form is unchanged.
- **A final answer missing a key its form requires is not read as an empty list.** In an anesthesia round, a reader's
  or checker's final JSON that lacks a key the anesthesia form requires is read as that part unread, and the round
  fails closed toward a person, never as "nothing there". DX rounds are unchanged (byte-identical to main).
- The residual lead forms the eighth re-attack found ("Dr. Endo (L1) ...", a coder writing CPT Studio's exact
  question) stay known limits (Clarification 6).

## Clarification 8, 2026-12-18 (the lead's decision D1103, after S2's ninth re-attack; appended, nothing above changed)

- **A gap never makes a readable review disappear.** A key missing from the CHECKER's diagnosis part (a missed
  diagnosis's reason, a quote's page, one review's question ids, the missed-diagnoses list renamed) does not erase
  the checker's reviews that are complete and placed: each D line gets no less review than the complete reading of
  what is there gives it (D-X-134's "never less review than an exact read gives it"), so a diagnosis the reader ruled
  not_supported and a complete checker review disputes still goes to a person. The reader's exactly read answer keeps
  contributing what it contributes today. Clarification 7's fail-closed rule stands: every ready line to
  needs_review, each gap named.
- **"Decidable" in "a missing key never lets a line become decidable" means READY** - no person needed. A line moving
  to needs_review moves toward a person. Clarification 2's "waiting stays waiting" governs a line KNOWN to wait: by
  its block's written kind (the S5 floor) or by a READABLE review saying the office's answer is needed. A line whose
  waiting would rest on a key the answer left out cannot be known to wait; it goes to a person (needs_review) with
  the gap named in the round's problems, and S6 shows CPT Studio's reason on the code row (R3-CLIN-5), the gap's
  included.
- **Nothing offers a code no read supports** (S2-CLIN-1, D-X-134) still holds under a gap: a not_supported line whose
  only sign of support was the key the answer left out stays not_supported (the ninth re-attack's R9-3, a known
  limit).
- **The form names what it requires precisely:** a line's anesthesia block key is required (present; null still
  means no block), so a block written under another key is a named gap; and a value that is not a list where the
  form requires a list (a single quote object, say) is a named gap, never silently dropped.

## Clarification 9, 2026-12-18 (the lead's decision D1105, after S2's tenth re-attack; appended, nothing above changed)

- **Whether the analysis's sections were read exactly is read past the gaps.** A section marker that cannot be placed
  only because a named gap took away the line or the code it names (a missed list renamed or left out, an item's
  code left out) is the gap's - already named - never an unplaced marker; so a gap that is the checker's alone,
  with every other marker placed, is read as Clarification 8 says (no D line less review than the complete reading of
  what is there). Sections that cannot be read for any other reason read as before (D-X-83, D-X-134).
- **A value in a shape the form does not give it is a named gap, as a missing key is** - a list or an object where the
  form gives a code or a word, a single value where it gives a list, a number for a code - never read as another
  value or as nothing; null still means nothing there.

## Clarification 10, 2026-12-18 (the lead's decision D1108, after S2's eleventh re-attack; appended, nothing above changed)

- **A list a gap broke has lost its places from that item on.** In the reader's diagnoses, the checker's missed codes
  or its missed diagnoses, an item a named gap took (no object, its code left out or in another shape) may hold
  several lines - a list inside the list, a list of codes, one text naming several codes - or push the later items down
  a place. So a section marker of that list's letter naming the taken item's line or any later one - a line past the
  list's end, or one that is there with another code - that no line places is the gap's (Clarification 9), never an
  unplaced marker. A marker naming a line before that item, or one a line places (its label and its code), reads as
  before; a quote is still filed under a line only where the marker's label and code are that line's, and a review
  still belongs only to the line holding its code (D-X-52: an unplaced review reaches every D and E line).
- **"A value in a shape the form does not give it" means every value the form gives a shape, items included.** An item
  of a list of words (diagnosis pointers, question ids, modifiers) that is not text - an object, a list, a number,
  true or false, or null - is a named gap; and a value inside a line's anesthesia block in a shape the form does not
  give it is a named gap, minutes written as digits included. What reads still reads as before: minutes written as
  digits are stored as their number (S2-CLIN-4), as units written as digits are (the tenth repair), each with its gap
  named.
- Unchanged: null, an empty list or blank text written as a whole value still means nothing there, so a marker naming
  a line of a list written null or empty cannot be placed, as before; a marker naming no line (L0, D0) leaves the
  sections unread (D-X-134); Clarification 8's third bullet (correct_status, R9-3).

## Clarification 11, 2026-12-20 (the lead's decision D1176, after S8's refutation and S7's paid pairs; recorded by the session building S8's repair, per AGENTS.md, before its code; appended, nothing above changed)

- **A line the floor holds is released only by answers to what concerns it (L1-CLIN-1, L4-2).** Clarification 4's
  floor stands in an answered round too: a line it holds is released there only when every question of the previous
  round that named that line, or that asked the direction facts its pricing modifier depends on, has an answer -
  matched by the questions' ids and the lines they name, never by reading a question's words. A partial answer (the end
  time alone, a diagnosis alone) keeps such a line waiting (needs_answer), and CPT Studio's own reason on it says why.
  Read as: an answer belongs to the question of its round it was given for, as recorded with it; a round's question
  that names no line, or names a line that waited there or whose pricing modifier rested on the direction facts there,
  may be the one that asked them; two questions of a round that cannot be told apart count as answered only when both
  were (fail closed).
- **The floor covers every line whose pricing modifier rests on the direction facts (L4-1).** Besides a line whose
  block declares the kind `time`, it holds every anesthesia line whose own modifiers carry a pricing modifier that
  depends on the direction facts - AA, AD, QK, QX, QY or QZ - whatever kind its block declares (a no_time line, a
  supervision line, an add-on). Read from the line's own fields: no code list, and no other list of words.
- **An anesthesia round's PDF is marked (L3-A1).** A report's state gains a mark for an anesthesia round's PDF content
  (export@5), as releases 4.5, 4.6 and 4.7 each added one for theirs, so after a switch-back and a return a PDF that
  release 4.6 or 4.7 made of an anesthesia round (export@4) is made again, never served as current.
- **Ordered modifiers agree on what the texts order (L4-4).** The texts order the pricing modifier first and the
  physical status last, and nothing between them: two reads that give the same first and the same last modifier, and
  the same modifiers between them in any order, agree.
- **A candidate both reads leave not supported is no primary (L4-5).** The one-primary-time-line-per-provider check
  never counts a line the reader ruled not_supported that the second check also rules not_supported, or leaves
  unreviewed.
- **Neuraxial labor analgesia's time (S7's pair G, c13h).** Both texts state once that for neuraxial labor analgesia
  the anesthesia time is the continuous labor analgesia care the record documents, from its start to its end - never
  only the face-to-face visits within it, whose minutes the line's reason gives too (the block's form has no field for
  them, and a block holding any other key does not read) - and that no payer's cap is applied: payer time methods and
  caps are payer rules, for later (R3 (b), (f)). A3's rule for every other anesthetic - the sum of the continuous
  segments, a gap not counted - is unchanged. Only the anesthesia request pins move; every live category's requests
  and outputs are unmoved. The texts stay `anesthesia@1` until the first install (Clarification 4).
- After this repair: a short paid re-test on a new copy (pairs G and E), C-G's frozen keys and documents byte-identical;
  the full suite once main, with release 4.7, is merged in.
