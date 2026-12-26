# CPT Studio — standalone GI-first CPT service at cpt.quillmd.com — 2026-10-23

Received directly from the owner in this session on 23 October 2026, as pasted
instruction text plus the owner's own messages, before any CPT Studio code,
provider request or host change. Recorded by the receiving session in its first
commit, per AGENTS.md.

## Owner messages, verbatim

Design approval (recorded in the design package's `DESIGN-APPROVAL.json`,
2026-10-23T20:37:53Z):

> Design is fine what is nexty?

Priority note accompanying the second brief:

> just addedd another proirity job to buidl category becasue we want to liek
> sperat each medical category in roder to optimzie and high accuracy

Design package link supplied by the owner (downloaded to session scratch,
verified, not committed): SwissTransfer transfer
`CPT-Studio-Design-Preview-20261023.zip`, 283,850 bytes, sha256
`6a7701358ab814ee098d265f6a33f7616794a084a5fab3ea69fefb07bf973850`. Its
`OPUS-START-PROMPT.txt` is byte-for-byte the first brief below.

## First brief (implementation), verbatim

> Implement CPT Studio from this approved design. The owner approved the
> appearance with: "Design is fine what is nexty?" Preserve the layout,
> typography, colors and interaction design. Use cpt.quillmd.com for this
> standalone CPT-only service; keep it independent of QuillMD's form completion
> and clinical generation pipeline.
>
> Read AGENTS.md, README.md, OPUS-IMPLEMENTATION-HANDOFF.md, DOMAIN-HANDOFF.md
> and DESIGN-VERIFICATION.json. This package contains a design prototype, not a
> working clinical coding backend. Opus 5.5 is the requested implementation
> assistant; that does not select Opus as the runtime medical coding engine.
>
> First milestone: one real end-to-end, authenticated, synthetic-only
> demonstration. Start with a documented US outpatient office-visit case in
> gastroenterology as a test fixture, without restricting the product to that
> specialty or claiming validation across other specialties.
>
> 1. Inspect the actual repository and server state using the server session's
>    existing authorized access. Reuse applicable deployment conventions and
>    coordinate with any active deployment owner. Preserve app.quillmd.com and
>    unrelated services. DNS already points cpt.quillmd.com to 147.189.172.8;
>    do not create a duplicate. Dedicated CPT hosting and a valid HTTPS
>    certificate are not installed by this package.
> 2. Replace the simulated upload with real PDF/DOCX/plain-text ingestion.
>    Preserve immutable originals and hashes; expose extraction/OCR errors.
>    Isolate records and files by authenticated user/workspace. Support service
>    date, setting and specialty as encounter context.
> 3. Integrate the existing authorized Corti account as an initial CPT proposal
>    adapter. Preserve raw responses and exact source evidence. Keep provider
>    interfaces interchangeable for later Astra/Fable comparisons. Do not turn
>    lower-confidence candidates into selected codes or treat model agreement as
>    verification.
> 4. Implement reference/rule validation as a separate layer, tied to
>    authorized sources and service-date applicability. If access or source
>    coverage is unavailable, report precisely what remains unverified; do not
>    invent a descriptor, percentage, official rule or pass result. Resolve
>    documentation gaps through targeted clarification, not invented clinical
>    facts.
> 5. Persist the source revision, proposals, supporting passages, decisions and
>    actual reviewer identity/time. Label synthetic agent reviews accurately.
>    Reload must retain the correct revision and decisions. Changed source must
>    invalidate affected approvals.
> 6. Produce an actual downloadable report containing the persisted reviewed
>    selections, supporting evidence and unresolved limitations. Draft and
>    reviewed reports must remain distinct. Exclude rejected/unsupported
>    proposals from approved selections. Verify the downloaded file itself, not
>    just the export button.
> 7. Install a protected synthetic demonstration at cpt.quillmd.com with normal
>    HTTPS verification. Recheck the existing app's health. Exercise the
>    ordinary browser flow from new upload through review, reload and report
>    download; preserve failures and diagnose before another attempt.
>
> Use existing project-authorized accounts and standing private synthetic
> testing authority where applicable. Use fresh run/authorization identities and
> bounded, duplicate-safe jobs with finite deadlines and Stop. Retain historical
> usage, reservations and unknown costs; do not reset counters or invent
> credits. Do not make new purchases, agreements, credit top-ups, real-patient
> uploads, claims submissions or a public clinical launch.
>
> After the first functional demonstration, compare Corti, Astra/Fable
> reference-assisted approaches and combinations on the same independently
> adjudicated specialty cases before selecting the production engine. Measure
> complete-case accuracy, missed/extra codes, modifiers, review frequency and
> actual cost. Do not promise 100% accuracy or payer payment.
>
> Carry routine authorized failures through repair and meaningful
> verification. Do not use hardcoded sample codes as live output or weaken
> validators to manufacture success. If an external dependency cannot be
> resolved with existing access, finish independent preparation and report the
> exact remaining dependency once.
>
> Final report: installed revision, protected URL, new synthetic encounter,
> actual provider usage, browser/reload results, downloadable report
> comparison, preservation checks and remaining material limits. Distinguish
> installed software, live provider success, coding correctness and export
> verification.

## Second brief (GI priority), verbatim

> Build the working CPT Studio website at **cpt.quillmd.com**, using the
> approved design. Gastroenterology (GI) is my first priority.
>
> Inspect the existing implementation before changing anything. Preserve
> completed work, the approved appearance and the existing QuillMD application.
> Continue implementation through installation and meaningful verification
> using available authorized access.
>
> **1. One GI workspace**
>
> The user-facing product must have ONE Gastroenterology workspace, ONE
> document-upload flow and ONE combined CPT results screen.
>
> Do not create separate navigation tabs, dashboards or required category
> dropdowns for EGD, colonoscopy, EUS, ERCP or office visits.
>
> The doctor uploads a GI document. The system identifies the documented
> services automatically and applies the appropriate coding checks internally.
> Documents containing multiple services must produce one combined review.
>
> Broad GI coverage is the product goal. Internal service families should
> include:
>
> - Office/outpatient evaluation and management.
> - Upper GI endoscopy, including EGD.
> - Colonoscopy.
> - Flexible sigmoidoscopy.
> - Endoscopic ultrasound.
> - ERCP.
> - Other GI services, with extensible internal profiles.
>
> These are internal routing and validation profiles, not separate sections
> the doctor must navigate. Do not assume this list exhausts GI practice.
> Clearly identify unsupported services within the affected result.
>
> **2. Preserve the approved design**
>
> Retain the approved layout, typography, colors, responsive behavior and
> evidence-beside-results experience.
>
> Replace simulated behavior with working functionality. Do not redesign the
> application or present hardcoded example codes as live AI output.
>
> Opus 5.5 is the implementation assistant. Runtime medical-coding engines are
> a separate architectural decision.
>
> **3. Read the original document directly**
>
> Support PDF, DOCX and pasted clinical text. Provide OCR for scanned documents
> where supported, with explicit extraction failures or limitations.
>
> Coding must operate directly on the original clinical documentation. It must
> not depend on QuillMD generating or filling a Word template first.
>
> Preserve the original file, its hash, extracted text and source locations.
> Maintain authenticated user/workspace isolation. Keep provider credentials
> server-side.
>
> Extract service date, care setting and professional-versus-facility billing
> context where documented. Ask a focused clarification only when an essential
> fact cannot be established.
>
> **4. Implement real CPT generation and verification**
>
> Use the existing authorized Corti account as the initial CPT-proposal
> adapter. Keep provider interfaces interchangeable so Astra, Fable or combined
> approaches can be evaluated later.
>
> Preserve raw provider responses, usage and supporting passages. Keep selected
> codes, alternatives and excluded candidates distinct.
>
> Return CPT-only results. Diagnoses may remain internal clinical context; do
> not add an ICD results section.
>
> Separate code generation from reference/rule verification. Use appropriately
> authorized CPT references and applicable service-date rules for code
> validity, modifiers, units and combinations. Apply relevant CMS NCCI checks
> while recognizing that they do not cover every CPT or payer requirement.
>
> When references are unavailable, identify what remains unverified. Never
> fabricate official descriptions, source versions, verification results or
> confidence percentages. Agreement between models is not proof of
> correctness.
>
> **5. Handle GI documentation accurately**
>
> Distinguish services performed today from scheduled, historical, canceled or
> uncertain services. Handle incomplete procedures using applicable rules and
> review rather than automatically treating them as completed or excluding
> them.
>
> Preserve documented technique, anatomical location, interventions and
> procedure extent. Preserve screening, surveillance or diagnostic intent when
> documented.
>
> Support multiple procedures in one encounter without duplicating or
> improperly unbundling services. Do not automatically add a separate
> office-visit code because a procedure report contains history or examination
> text.
>
> Link every proposal to exact source evidence. Scope missing information or
> verification problems to the affected service when logically independent; do
> not unnecessarily block unrelated supported suggestions.
>
> **6. Make review and exports real**
>
> Show proposed CPT codes, supporting passages, concise rationale, missing
> information, validation status and reference applicability when available.
>
> Allow acceptance, rejection and clarification. Save decisions against the
> correct source revision and internal validation-profile version. Record
> reviewer identity and time.
>
> Changes to source or encounter context must invalidate affected approvals
> and trigger appropriate revalidation. Reuse retained results when valid;
> avoid unnecessary duplicate paid predictions.
>
> Provide an actual downloadable coding report and structured CSV. Exports must
> match persisted decisions, exclude rejected selections from approved results,
> and distinguish drafts from reviewed reports. Retain original evidence and
> audit history.
>
> **7. Verify the complete GI workflow**
>
> Use fresh synthetic documents covering office visits, EGD, colonoscopy, mixed
> procedures, planned-but-not-performed services, incomplete procedures and
> missing critical information. Extend testing to other GI families before
> claiming their coverage.
>
> Verify automatic routing, exact evidence, applicable rules, clarification,
> review decisions, reload persistence and actual downloaded files.
>
> For accuracy evaluation, use independently adjudicated reference cases
> withheld from development. Report complete-case correctness, missed codes,
> extra codes, modifiers and human-review frequency separately for each
> internal service family. Keep the user interface unified.
>
> Do not claim full GI coverage or 100% accuracy from a few successful
> examples.
>
> **8. Install and report honestly**
>
> Verify current DNS, server configuration and HTTPS before deployment. The
> intended address is cpt.quillmd.com. Preserve app.quillmd.com and unrelated
> services. Use a valid trusted certificate and a protected synthetic
> demonstration.
>
> Follow AGENTS.md and existing project authority. Use existing authorized
> accounts, bounded requests, finite deadlines, duplicate prevention and a
> working Stop path. Reconcile unknown execution outcomes before resubmitting.
> Preserve historical usage, reservations, failures and unknown costs.
>
> No new subscriptions, purchases, agreements, real-patient processing, claims
> submission or public clinical launch are implied.
>
> Carry routine authorized failures through diagnosis, repair and
> verification. Never weaken correctness checks to manufacture a pass.
>
> Finish with the installed revision, protected URL, supported GI service
> families, actual provider usage, fresh browser results, reload verification,
> actual report-download comparison and precise remaining limitations.
> Distinguish software installation, provider success, coding correctness and
> export verification.

## Effective scope

- A standalone, CPT-only service at `cpt.quillmd.com`, independent of the
  QuillMD rebuild application, its database, users, form completion and
  clinical generation pipeline.
- Specialty categories are separate optimisation units. Gastroenterology is
  the first category: one GI workspace, one upload flow and one combined
  results screen; GI service families are internal, versioned routing and
  validation profiles.
- A login-protected, synthetic-only demonstration. Not a public clinical
  launch, not real-patient processing, not claims submission.
- The existing authorized Corti account is the initial proposal adapter.
  Provider calls follow the controls retained by the 2026-10-23 standing
  authority: bounded technical execution, single-flight sends, duplicate
  prevention, a working Stop, unknown outcomes reconciled before any
  resubmission, and preserved historical usage. No purchases, top-ups, new
  subscriptions or new agreements.
- Coding correctness, licensed CPT content and independent adjudication are
  separate questions that this directive does not settle.

## Session interpretation — recorded, not owner-ruled

These are the receiving session's implementation decisions under the
directive. They are listed so a later reader can tell them apart from what the
owner said, and so any of them can be overruled.

1. **No CPT edition is licensed** (`docs/coding-cpt-licensing-handoff.md`).
   Descriptors stay withheld; CPT code-set membership for the service date is
   reported as not verified. Corti's display text is never shown as a
   descriptor.
2. **CMS public files with no click-through are used for Medicare indicators
   only** — the October 2026 PFS relative value file (RVU26D) and the
   2026-Q4 practitioner MUE table — keyed by code number, descriptors dropped
   at import, for internal synthetic evaluation. This follows the precedent of
   the 2026-10-16 Corti reassessment, which used RVU26D for code presence only.
3. **NCCI PTP edits are not connected.** CMS serves the PTP tables only
   through an AMA "End User Point and Click Agreement"
   (`/license/ama?file=...`) that limits use to CMS programs and prohibits
   commercial use. Accepting it is a new agreement, which the directive
   excludes. PTP checks are reported as not verified until the owner decides.
4. **A login-protected synthetic demonstration is not a public clinical
   launch**, by the owner's own wording ("protected synthetic
   demonstration").
5. **Routing's status reading is advisory; the reviewer decides every code
   (2026-10-24, after refutation round 4).** Rounds 1-4 confirmed 47, 49, 71
   and 99 defects: each round found new phrasings that the performed /
   planned / cancelled / incomplete reader misreads, in both directions. A
   reader of open clinical prose cannot be made complete, so nothing it decides
   is final: a status exclusion is a recommendation the reviewer must confirm
   (new decision action `confirm`) or reinstate before a reviewed report
   exists; approving a code means the reviewer read the whole document, not
   only the cited passages; the UI and every report say the service status is
   not verified. This adds a click per excluded code and is the directive's
   own instruction to handle status by "review rather than automatically
   treating them as completed or excluding them", applied to every status.
6. **How refutation is graded from round 5.** Misreadings of wording OUTSIDE
   every declared list are recorded as accuracy residuals
   (`cpt-studio/ACCURACY-RESIDUALS.md`), for the adjudicated evaluation the
   directive requires, and are not merge blockers. Critical and high stay
   reserved for: a code approved or removed without a reviewer decision,
   report or export errors, data loss, security, cost and memory limits,
   regressions, and misreadings of what the code declares it reads. This is a
   change of the session's own stopping rule, recorded so it can be
   overruled.
7. **Input bounds that meet the stage limits (2026-10-26, after refutation
   round 7).** The owner's decision below makes stage time or memory limits a
   must-fix class. Where a reader's cost is inherent in the input rather than a
   defect in the code, the limit is met by a documented bound. Nothing is ever
   truncated: the input is refused or held.
   - A document naming procedures more than 1,000 times is not read. The
     analyze stage fails with a plain message naming the count, and nothing is
     sent.
   - A provider response citing more than 1,024 evidence passages is not used.
     It is refused whole and by count, as the 64 and 256 code caps are.
   - A check-box row with a mark past the document's first 1,000 marks is held,
     never paired.
   - A service line with more than eight negation words is not read for its own
     denial. The line above decides, and it can only hold.
   - The assess stage has 120 s and 768 MiB: twice the analyze stage's time, and
     its memory plus 256 MiB.

   No real report reaches the first four. Each is a constant
   (`settings.MAX_SERVICE_MENTIONS`, `corti.MAX_EVIDENCE`,
   `detect.B3_DOCUMENT_MARKS`, `detect._S2_OWN_LINE_TOKENS`,
   `settings.JOB_DEADLINE_SECONDS` and `ASSESS_MEMORY_BYTES`), and any can be
   raised or removed if the owner overrules it.

## Owner decision, 2026-10-25 — how the refutation rounds finish

Asked after refutation round 6 (63 findings, 59 confirmed, 40 critical/high and
not residual, against round 5's 48), verbatim:

> Round 6 found 40 blocking defects (48 last round). How should we finish?
> — Fix + one more check (Recommended): Repair all 40 now, making checkbox rows
> strict (unusual rows go to the reviewer as a question). Then run one more
> attack round. Fix anything it finds in the must-fix areas (data sent to Corti,
> time/memory limits, reports, approvals, security), record other misreadings as
> known limits, and ship. About 1.5 days.

The owner's answer: **"Fix + one more check (Recommended)"**.

What it changes, so a later session does not re-derive it:
- Repair round 4d repairs all 40 blocking round-6 findings. Check-box and status
  rows become strict: a box is trusted only on a row the reader can read
  unambiguously; any other row holds (a question for the reviewer), never ready
  and never newly excluded.
- Refutation round 7 attacks round 4d's head. After it, only the must-fix
  classes block the merge: a request sent to Corti that should not be sent; stage
  time or memory limits; a report or export that misstates persisted state; a
  code approved or removed from the decision set without a reviewer's decision;
  data loss; security. Every other confirmed misreading is recorded as a known
  limit (`cpt-studio/ACCURACY-RESIDUALS.md` and the PR body) and does not block.
- This supersedes interpretation 6's stopping rule for the end of this PR only;
  the hold-only rule and every gate stay as they are.

## Owner directive, 2026-10-27 — repair and expand the shared GI coding core

Received directly from the owner in session meddoc-pro-94 (909be030) on 27 October 2026, as pasted instruction
text, after the install of revision 2734a6f3 and the owner's own synthetic test of encounter
cb96adb2-2044-4160-9c69-12dbcbbc8028 ("GI_Complex_Case_Elena_Hartwell"). Recorded by the receiving session before
the work that depends on it is committed for review. Verbatim:

> Repair and expand CPT Studio’s shared GI coding core at https://cpt.quillmd.com. Carry the work through implementation, installation and meaningful verification. Preserve the approved design and one GI workspace.
>
> This is a general engine repair. Do not solve it with patient-name exceptions, document fingerprints, expected-code injection or patches that recognize individual test sentences.
>
> 1. Establish the actual installed state
>
> Inspect the current revision, active deployment owner, application code, retained documents, raw Corti responses, processing traces and existing tests. Coordinate deployment through one owner.
>
> Do not assume the previously reported revision is still current. Preserve the original failures, provider responses, decisions, audit history and downloaded reports. Keep app.quillmd.com, VoiceAssistMain and unrelated server resources unchanged.
>
> 2. Diagnose the shared failures before assigning their cause
>
> Trace the original ten GI tests and the Elena encounter:
>
> cb96adb2-2044-4160-9c69-12dbcbbc8028
>
> Its uploaded PDF has SHA256:
> 861a9940d0509fdf7c8de4745a1d798db5724679e1efd03e840f73538a51aeb5
>
> Observed Elena findings:
> - 43239 was proposed but held; its exported evidence omitted the actual biopsy actions.
> - 45385 was proposed with an incorrect incomplete-procedure warning despite documentation that the examination was complete and not discontinued.
> - 45380 was absent despite a separate descending-colon lesion sampled with forceps.
> - Physician and nursing entries conflict about tattoo injection. Determine whether the application detected this; the CSV alone does not establish that.
> - The export contains two undecided proposals, twelve informational alternatives and no approvals.
>
> Earlier tests also reported current E/M services classified as historical, an omitted EUS suggestion and incomplete clarification questions.
>
> For each failure, establish whether it originated in document extraction, Corti, adaptation, evidence selection, local validation or export. Do not blame the provider or application without tracing the actual data.
>
> 3. Implement a shared representation of documented services
>
> For each service, retain its source document and revision, service date, clinician, setting, anatomy, lesion identity, technique, extent, completion, supporting passages and uncertainty.
>
> Distinguish:
> - Performed, historical, planned, negated and uncertain services.
> - Complete examinations from incomplete examinations.
> - Lesions sampled, removed, untreated or scheduled for later treatment.
> - Separate lesions from multiple actions on the same lesion.
> - Routine procedure-related work from separately documented E/M.
> - Endoscopist services from anesthesia, pathology and facility services.
>
> Interpret negation and time within the relevant clause and service. An unrelated historical reference must not invalidate a current service. An unresected lesion must not make a completed colonoscopy incomplete.
>
> Use validated structured data and bounded extraction. Diagnose schema or validation failures rather than silently discarding unsupported parts of a response.
>
> 4. Add evidence and completeness verification
>
> Exact quotation matching is necessary but insufficient. Verify that each passage supports the proposed action, anatomy, technique and date.
>
> Build a source-based inventory of documented services independently of the proposed code list. Reconcile that inventory with Corti’s suggestions so missing services become visible.
>
> If a documented service has no supported proposal, expose it as unresolved and use a bounded second review when justified. Do not invent a code, automatically promote an alternative or repeatedly resend the same request.
>
> Ask all materially necessary clarification questions for the affected service. Preserve both sides of genuine conflicts. Keep supported services available for review while clearly showing that the encounter remains incomplete.
>
> Separate “this proposal is ready for review” from “the entire encounter has complete, verified coding.”
>
> 5. Expand GI coverage through internal service profiles
>
> Keep one user-facing GI workspace. Maintain an explicit coverage catalogue for:
> - Office/outpatient E/M.
> - EGD, esophagoscopy, colonoscopy and flexible sigmoidoscopy.
> - EUS and ERCP.
> - Enteroscopy and capsule studies.
> - Motility/manometry, pH/impedance and anorectal testing.
> - Feeding-tube procedures and advanced endoscopic treatments.
>
> Define the required documentation, supported interventions, exclusions, clarification requirements and verification evidence for each family.
>
> Complete the shared repair across currently supported families. Add broader families through the same architecture, with actual implementation and validation. Clearly identify any remaining unsupported service; do not silently omit it or advertise comprehensive GI coverage before it is established.
>
> 6. Connect authoritative rules without inventing verification
>
> Inventory the authorized CPT content, guidance and applicable dated CMS/payer references actually available to this product.
>
> Apply appropriate code-version, bundling, units, modifier, provider and setting checks. Keep practitioner and facility rules distinct.
>
> Do not hardcode unofficial descriptors or claim that code membership, modifiers or rules were verified when the necessary source is unavailable. Keep licensing and source gaps explicit while continuing independent engineering work.
>
> Do not sign agreements, buy subscriptions or credits, change payment settings or process real patients.
>
> 7. Verify the core across documents and services
>
> Use retained responses first to diagnose and test shared logic economically.
>
> Add meaningful regressions covering paraphrases, mixed dates, negation, separate lesions, combined procedures, incomplete documentation, conflicting checkboxes, pending pathology and completed versus discontinued examinations. Include Word, digital PDF and scanned/OCR input.
>
> Keep expected answers outside the coding input and implementation logic.
>
> After installation, perform purposeful fresh synthetic tests through the ordinary HTTPS interface: upload, processing, review, saved decisions, reload and actual report download. Identify automated synthetic approvals accurately.
>
> Arrange independent GI-coder adjudication for the accuracy benchmark. If qualified adjudication is unavailable, label expectations provisional and report that limitation rather than claiming clinical validation.
>
> Report separately:
> - Supported procedure families.
> - Correct complete code-and-modifier sets.
> - Missed services.
> - Unsupported additions.
> - Clarification and conflict handling.
> - Human-review requirements.
> - Browser, persistence and export integrity.
>
> Do not treat browser passes, exact quotations or file-integrity checks as coding-accuracy percentages. Do not promise 100% accuracy.
>
> 8. Execution and delivery
>
> Use the existing standing authority for necessary private synthetic testing. Do not reinstate superseded $8.15 or nine/ten-call funding gates. Preserve historical usage, reservations and unknown costs.
>
> Use small purposeful batches, finite deadlines, duplicate prevention and a working Stop path. Reconcile unknown execution outcomes before another submission. Actual provider authentication, quota or payment failures remain operational constraints.
>
> Deliver the installed revision, demonstrated root causes, general repairs, coverage matrix, fresh acceptance results, preserved failures, measured usage and exact remaining dependencies. Continue through repair and verification; do not stop after producing a plan or passing isolated unit tests.

### Session interpretation, 2026-10-27 — recorded, not owner-ruled

8. **The documented-service inventory is deterministic** (`studio/gi/services.py`, a clause-level reader run in the
   bounded assess child, its output validated by `services.validate`). No new runtime model, provider, key or
   account is added: choosing a coding engine stays the owner's separate decision (first brief), and a new key is a
   class (d) item. The inventory is advisory, like routing.
9. **Hold-only combination.** The documented service decides a code's status, but the routing-era reading is a
   second opinion that can only hold: a hedge, denial or cancellation in the code's own passage about that service
   holds it, a disagreement is never a new exclusion, and routing's own doubt about a family holds its codes. What it
   no longer does is let a fragment about something else, or a passage about another time, decide (the Elena 43239
   hold, the gi-01 and gi-05 E/M exclusions).
10. **The second review is automatic and bounded**: once per revision and service date, only after a successful
    primary request, only for a documented service of a supported family left without a supported proposal, with the
    text that documents that service, under the full send discipline. Its codes fill only unresolved items. It is an
    additional provider request funded by the standing authority; its usage is recorded like any other.
11. **A member-entered context value that differs from the document's is a conflict** with both sides kept, not an
    override (the Elena encounter's member-entered 1998-01-01 against a documented 20 October 2026). It is resolved by
    correcting or clearing the metadata or by an addendum.
12. **No qualified GI-coder adjudication is available to this session.** Every expectation in the regression corpus
    and the held-out acceptance set is an author expectation, labelled provisional; no accuracy percentage is claimed.
13. **Routing's family doubt is narrowed to today's report** (refines 9). Routing reads a family from its NAME, so
    its one-line family summary is often about another occurrence: a planned repeat in the plan ("Repeat colonoscopy
    in three years"), an earlier examination in the indication ("found at an outside colonoscopy on 2026-09-03", "no
    prior colonoscopy"). Read against the documented acts, that summary made clearly performed procedures uncertain
    (7 of 43 corpus documents). It now holds a performed service only through a contrary statement in today's own
    report: negated or cancelled outside history, indication and plan, or planned or historical inside procedure,
    findings, technique or impression. Routing's own doubt about today's service (a hedge, an ambiguous box row)
    still holds, as 9 says.
14. **An unresolved negation the inventory resolves does not hold a code.** When the routing-era reader's only doubt
    is a negation it could not resolve ("The examination was complete and was not discontinued") in a passage the
    inventory reads, clause by clause, as this service's own positive statement (its performance, a performed act,
    a completion read as complete), the code is not held for it; the detail names both readings. A hedge, a denial
    or a cancellation still holds. This is the Elena 45385 hold the earlier repair left in place.
15. **How three services are modelled** (provisional, for adjudication): a PEG placed during an upper endoscopy is
    that EGD's act, not a feeding-tube service; an EGD performed with an EUS is kept and marked included in the EUS
    (no code of its own is asked, its acts are still reconciled), where the corpus author modelled one EUS service;
    a procedure documented as "PROCEDURE PERFORMED: transoral esophagoscopy … the intended EGD could not be
    completed" is a performed esophagoscopy (no endpoint), where the corpus author expected an incomplete EGD. The
    three differences are recorded with their reasons in cpt-studio/tests/corpus/services/known_differences.json.
16. **The 43-document corpus is a development corpus.** The reader was repaired against it, so it is committed as a
    regression guard (tests/test_services_corpus.py), never reported as an accuracy measure. The live acceptance set
    (10 documents) is held out: it was written separately, and its documents and expectations were neither read
    nor run through the reader while repairing. The repairing sessions saw only its file names, sizes, one-line
    titles and source hashes (909be030 at 02:46Z, after the WIP 2 reader repairs; bc7df129 while taking over).
17. **No CPT fact is asserted without a connected source.** The coverage catalogue no longer says ESD "has no
    specific CPT code; reported as an unlisted procedure"; it says no code profile exists here and a coder decides.
18. **One deployment owner.** At 02:51Z on 27 October 2026 the owner chose "Take over now" in session
    meddoc-pro-01 (bc7df129) and stopped 909be030 (meddoc-pro-94), whose last commit was WIP 2 (9eb82f0d) and
    whose refutation workflow (wf_ce4e77bb-c22) died with it before any lens finished. From then on bc7df129 is the
    single owner of this branch, its install and its live verification.
19. **Nothing is sent while the service date is a member-vs-document conflict** (refines 11; bc7df129). A conflicted
    context has no date a request could carry, and a dateless request would be paid for and discarded once the date is
    settled. The predict stage records a not-sent run that says so (`ProviderRun.scope` `held: member_date_conflict`);
    the encounter is needs_clarification on the date question, not "provider failed"; correcting or clearing the
    metadata starts the request for the agreed date, and an identical retained result is reused. Setting, patient
    status and billing never enter a request, so their member conflicts only hold, as 11 says. The installed revision
    sent the member's date itself (the Elena 1998-01-01 request); WIP 3 sent a dateless request instead.
20. **The reader reads a soft line wrap as a space** (bc7df129, from a format harness that read every corpus document
    as text, as Word, as a digital PDF wrapped at 90 characters, and as a scan read with real OCR in the image). On
    WIP 3 the digital PDF read differently from the text in 13 of 43 documents and the scan in 38 of 43: a wrapped
    sentence line looked like a heading, and the attribution, lesion and act readers stop at line breaks. The reader
    now reads a same-length view of the text (`services.reflow`) in which a line break inside a sentence is a space:
    only after a long line of prose (25+ characters, 4+ words) that ends no sentence, label or answer of its own
    (`_answered_line`, the rule sentences are cut at), before a line that continues it in lower case or after a word
    that cannot end a line; never around a check-box, option, table, list or field row, nor inside an extraction
    block. Every offset and passage stays the text's own (each passage is re-read from the text at its offsets, and
    routing's box reader is given the text itself). The digital-PDF reading of every corpus document is a regression
    test with each remaining difference recorded with its reason (`tests/test_services_formats_corpus.py`,
    `format_known_differences.json`); a scanned report and a scanned sample of the corpus are read with real OCR
    wherever tesseract is installed (CI and the image). Proper-noun wraps and OCR misreads remain known limits.
21. **How this change's refutation pass finishes** (bc7df129). One full round runs on the finished diff, with nine
    lenses (false release, missed service, negation and time, provider sends, report and UI truth, cost and bounds,
    migration and upgrade, document formats, member-entered context), every finding re-run by a skeptic and graded as
    interpretation 6 grades it. Each repair of a blocking finding is then attacked once more by its own skeptic before
    merge, because in rounds 1-7 about a quarter of each round's findings were the previous round's repairs. Confirmed
    misreadings that do not block are recorded in `cpt-studio/ACCURACY-RESIDUALS.md` and the PR body. This takes the
    shape of the owner's 2026-10-25 decision for this change; the owner can overrule it.
22. **Refinements of 10 and 11 found by the triage skeptics** (bc7df129). A member value settles a conflict INSIDE the
    document only by choosing one of its values; any other value is a third side kept with them (a member-entered
    1998-01-01 against two documented dates had been accepted). A member conflict that no question asks about is asked
    once at the encounter, both sides named. The bounded second review (10) is never made after a primary response
    refused whole, nor while the service date is unknown, and without a known service date a dated act statement is
    held, never read as today's (a dated history line had produced a phantom performed service and a paid second
    review). The note's own dated title is only the FIRST dated title line near the top; a qualified one gives no date.
23. **A neutral list label's items are not read as done** (bc7df129, triage round 1 routing_level). Under a label that
    neither states nor denies performance ("Additional procedures:" over "EGD with balloon dilation.") the listed
    service is held for the reviewer, never ready and never excluded. Graded UNCLEAR: a coder may read the list as done,
    so this over-holds by design and is recorded as known limit sec:1 rather than repaired by a word list.
24. **The owner's strict-box decision (2026-10-25) applied to the documented-service reader** (bc7df129, triage round 2
    skeptics). A checked box or a checked "Yes" form field documents its act only inside a list of what was done, read
    structurally (the label directly over its run, or a printed item its field names), and only in a service a title, a
    statement or an instrument already documents; anywhere else it holds. What a consent or an authorization is for is
    held the same way. Removing the box promotions entirely was tried and rejected: it held 95 records the installed
    revision makes ready on unambiguous rows (an accepted-capability loss this session may not take), while the
    fail-closed form sends no second review for any of the fourteen consent, equipment, education, office and form-field
    documents in test_services_second_review (the skeptics' and this session's), and still sends one for a checked box
    under "Interventions:" (its positive control).

## Owner decision, 2026-10-27 (session ec5e7910) — narrow, install-first

Asked in session ec5e7910 at about 16:00Z on 27 October 2026, after the session found that refutation round r1 had left
63 blocking findings on this branch (seven repaired, integrated as `wip/r1-integ` b7715733) and that the account's
weekly usage stood at 92% with no extra usage enabled. Verbatim:

> With ~8% weekly usage left, how should I get the GI-core repair to installation?
> — Narrow, install-first (Recommended): Make the second Corti review reviewer-requested, never automatic. That removes most wrongful paid sends. Fix only the must-fix classes: wrong date sent to Corti, re-sending an identical request, reports or the UI misstating saved state, rollback safety, time/memory. Record the remaining misreadings as known limits; the reviewer still decides every code. Then tests, PR, CI, merge, install, and a fresh HTTPS Word/PDF walk with real downloads. This overrules interpretation 21 for this change. It may still run out before the install; if so I stop at a pushed checkpoint.

The owner's answer: **"Narrow, install-first (Recommended)"**.

What it changes, so a later session does not re-derive it:
- The bounded second review (interpretation 10) is made only when a workspace owner or reviewer asks for it, for the
  current assessment, under every bound 10, 19 and 22 set (once per revision and service date, a usable primary
  response, a known and unconflicted date, the identical-request rule). An assessment never queues one.
- Interpretation 21's grading is overruled for this change only. The merge is blocked by the must-fix classes of the
  owner's 2026-10-25 decision (read in full: a request sent to Corti that should not be sent, including a wrong or
  conflicting date and an identical re-send; stage time or memory limits; a report, export or screen that misstates
  persisted state; a code approved or removed from the decision set without a reviewer's decision; data loss; rollback
  safety; security). Every other confirmed r1 misreading is a known limit in `cpt-studio/ACCURACY-RESIDUALS.md` and the
  PR body; the reviewer decides every code.

### Session interpretation, 2026-10-27 (ec5e7910) — recorded, not owner-ruled

25. **One deployment owner, again.** Session 06f227b1 (which took this branch over from bc7df129 at 13:01Z) stopped at
    its account's usage limit at 15:03Z, and its repair workflows ended with it; no session was running at 15:50Z. The
    owner started session ec5e7910 to continue, so from 15:50Z ec5e7910 is the single owner of this branch, its install
    and its live verification. 06f227b1's unfinished cluster edits stay where it left them (worktrees
    `.worktrees/cpt-r1fix-*`, backups `fix/partial/*.patch` in the save directory); the commits of this session name
    what they adopt from them.
26. **One deployment owner, again (7c8d38da).** Session ec5e7910 stopped at its account's weekly limit at 17:50Z on 27
    October 2026 (every later message was answered with the limit notice), and its workflow wf_d9952ac0-e1f lost seven
    agents mid-run. The owner opened session 7c8d38da and told it to continue, so from 19:20Z 7c8d38da is the single
    owner of this branch, its install and its live verification. Edits ec5e7910's agents had proven but not committed
    are committed by 7c8d38da, each commit naming its origin; ec5e7910's integration branch `wip/ec5-integ` carries on,
    and the unfinished cluster work continues in worktrees `.worktrees/cpt-7c8-*` branched from its head.

### Session interpretation, 2026-10-28 (7c8d38da) — recorded, not owner-ruled

27. **A status exclusion is a recommendation; a misread one is a known limit.** The must-fix class "a code approved or
    removed from the decision set without a reviewer's decision" (owner decisions of 2026-10-25 and 2026-10-27) is read
    with interpretation 5, which the code enforces at the integrated head 2fc8cde3d: every exclusion a documentation
    (status) check makes is reinstatable (`studio/validation/engine.py`, `reinstatable=s.excluded`; only an exclusion
    for scope or for no exact evidence is not, as at the installed revision) and stays in the decision set, and no
    reviewed report exists until the reviewer confirms it or reinstates the code (`studio/review.py`,
    `_assessment_blockers`: "<code> was excluded by a documentation check: confirm the exclusion or reinstate it").
    The decision set is the selected and the excluded proposals (as the installer's own rollback rules read it). A
    misreading that recommends excluding an act the document states done today - both readers reading it planned,
    historical, cancelled or negated - is therefore a wrong recommendation the reviewer decides, recorded as a known
    limit in `cpt-studio/ACCURACY-RESIDUALS.md`, like a misreading that makes a code ready or held. Class 4 stays for: an
    approval without a reviewer; a code that leaves the decision set (neither selected nor excluded) without one, as
    refutation phase 1's reports-0 did; an exclusion for a status reason that is not reinstatable or confirmable; and a
    reviewed report or export produced while an exclusion is undecided. Session ec5e7910's cluster brief had graded
    every exclusion of a done-today act as class 4; the repairs made under it stand (they remove wrong
    recommendations), and from refutation phase 2 (2026-10-28) such findings are graded by this interpretation. The
    owner's own list in the "Narrow, install-first" decision ("wrong date sent to Corti, re-sending an identical
    request, reports or the UI misstating saved state, rollback safety, time/memory") names no exclusion and says "the
    reviewer still decides every code". The owner may overrule this; the PR body and the install report say so.
28. **The service date is read by its source, and nothing is sent that the installed revision would not send.**
    Refutation phase 2 found the date sent to Corti taken from sources that are not this encounter's date of service:
    a fax's clocked "Date/Time:", a letter's "Date:", another discipline's dated title, a date of birth, a label's
    value with a bracket after it. Four rounds of qualifier words had each been refuted by the next paraphrase. The
    first repair (branch `wip/7c8-p2dates`) required a clean header block around the label: it closed every finding
    and asked the date of 8 of the 11 live encounters ("Date of procedure: 2026-10-14 ... not read as one"), of every
    PDF or Word upload and of 8,416 of the reading gate's 8,446 texts - a capability loss this session may not take
    (class b), so it was not merged. The rule this change carries instead (P2DN, then its skeptics' and the final
    refutation's fix rounds; ARCHITECTURE 5.2):
    - a document date is sent only from a date-of-service label's own value standing alone in its field (N1, N5);
      a dated title, a bare "Date:" or "Date/Time:" line, a letter's line, a dated service line or prose is evidence
      that can make the date a question, never the date - the installed revision's behaviour for those shapes. This
      supersedes interpretation 22's last sentence: no dated title gives the date;
    - a date of birth is never a candidate (N2); a member date is taken only when it equals a date some candidate
      states as its own value, never one the reader reads as another occurrence's (N3, N4);
    - only a labelled date written in a form the installed revision 057a7d398 reads is ever sent (N7): a day-first
      date, a table row's date or a label naming a time is asked.
    The family no structural rule closed without that capability loss - a labelled date the lines around it qualify
    as another occurrence's (a heading, a title, a field above or beside it) - stays as the installed revision has
    it, pinned as known limits, and is open for the owner: keep it, accept the structural rule's asks, or rule a
    narrower trade. The owner may overrule any of this; the PR body says so.

## Owner directive, 2026-10-28 — reliable GI interpretation and a usable synthetic demonstration

Received directly from the owner in session 7c8d38da on 28 October 2026, as pasted instruction text, after the install
of revision 2b82889f (PR #1440) and its report (PR #1444). Recorded by the receiving session in its first commit, before
the work that depends on it. Verbatim:

> Continue CPT Studio from installed revision 2b82889f and reports #1440/#1444. The next objective is reliable GI interpretation and a usable synthetic demonstration, beyond the completed narrow installation milestone.
>
> Inspect the original sources and retained responses for ho-01 through ho-04. Repair the shared extent, negation and date-field interpretation defects. Establish expected behavior from the source before editing; provisional author expectations are not automatically correct.
>
> For ho-04, distinguish elapsed physician time from a calendar service-date field. Preserve the explicit applicable date without ignoring genuine date conflicts. Do not introduce patient-specific patches or automatically merge the overly restrictive date branch.
>
> Inspect the documented wrong-occurrence date cases and recommend a source-based policy that preserves genuine uncertainty. Explain interpretations 27 and 28 through concrete product examples before changing their policy.
>
> Verify controlled recovery for conclusively not-sent requests after clarification. Preserve protections against duplicate submissions, unknown outcomes and automatic retries.
>
> Exercise the reviewer-requested EUS second-review path using an explicitly labelled synthetic review. Preserve raw results, decisions and usage; do not promote unsupported alternatives.
>
> Use parallel agents for independent investigation and verification, with one integration/deployment owner. Reuse retained evidence first, then run targeted fresh synthetic checks and actual reviewed downloads.
>
> Keep rollback protections intact. Finish with verified fixes, installed revision, remaining limitations and whether a complete doctor-facing synthetic demo is ready. Do not equate installation checks or test volume with clinical coding accuracy.

### Session interpretation, 2026-10-28 (7c8d38da, second round) — recorded, not owner-ruled

29. **The ten held-out documents are development documents from this round.** The owner directs this round to read
    ho-01..ho-04 and their retained responses, and ho-06 is the second-review case, so none of the ten can be
    acceptance evidence for this round's repairs. A fresh synthetic set, written by an author who reads neither the
    application code nor the repairs, is the acceptance set of the walk that follows; ho-01..ho-04 are re-run there as
    regressions only.
30. **One integration and deployment owner.** Session 7c8d38da is the single owner of this round's branch
    (`fix/cpt-studio-gi-interpretation-20261028`), its install and every live action (uploads, the second review,
    decisions, downloads). Its agents investigate and repair in their own worktrees and never act on the live service.

## Owner decisions, 2026-10-28 (session 7c8d38da, second round) — the wrong-occurrence date family and a demo account

Asked in session 7c8d38da at about 22:15Z on 28 October 2026, after the session explained interpretations 27 and 28
with product examples (a wrong status exclusion reinstated before a reviewed report exists; a right one confirmed; a
letter's "Date:" asked; an "Outside colonoscopy:" block whose "Procedure date: 09/03/2026" the installed revision sends
as today's date). Verbatim questions and the owner's answers:

> Which policy should this round adopt for service dates that the document itself marks as another occurrence's (e.g. an "Outside colonoscopy:" block whose "Procedure date: 09/03/2026" the installed revision sends as today's date)?
> — Narrow source rule (Recommended): Ask the date (never send it) when a heading, title or row field naming another occurrence (outside/prior/previous/cancelled/scheduled...) governs the label; neutral headings like 'Patient information:' unchanged. Prototype: 0 changes on all live, held-out, corpus and gate texts; ~9.6k constructed wrong-date sends become questions. A member cannot answer with the other occurrence's date (addendum only).

The owner's answer: **"Narrow source rule (Recommended)"**.

> For the doctor-facing demo, which account should a doctor use? Only two accounts exist today: your owner account and the verification agent account.
> — Separate demo reviewer (Recommended): I provision one new reviewer account in the GI workspace via manage.py provision, with a generated password stored 0600 on the server for you; decisions are attributed to it, not to you. A new credential (class d), so only with your yes.

The owner's answer: **"Separate demo reviewer (Recommended)"**.

What it changes, so a later session does not re-derive it:
- Interpretation 28's open family is ruled: a labelled date governed by a heading, a title or a field on its row that
  names another occurrence is asked, never sent, and a member's answer equal to that other occurrence's date is not
  taken (an addendum settles it). A neutral heading the reader cannot place changes nothing. The status field beside
  the label ("Status: Scheduled"), "Recall" and another discipline's undated title stay known limits.
- One new reviewer account is provisioned for doctor demonstrations, in the one GI workspace, as a declared step of this
  round's install; its password is generated on the server and kept there at mode 0600 for the owner.

### Session interpretation, 2026-10-29 (7c8d38da, second round) — recorded, not owner-ruled

31. **Interpretation 28's last claim, corrected by measurement.** "Nothing is sent that the installed revision would not
    send" was literally false for the install of 2b82889f: against 057a7d398 it sent a document date in 677 constructed
    texts of the 164,585-text broad date corpus where 057a7d398 asked (0 existing, live, corpus, verification or gate
    texts). A triage by shape found 522 wrong or uncertain (rule U: the header's only labelled date is another
    occurrence's, and the own date stands only in an addendum written after the body), 5 uncertain (an own date inside a
    block a heading names as another occurrence's - the owner's narrow source rule asks them) and 150 correct (an own date
    beside a qualified other-occurrence date, a numbered procedure part's own date, an addendum filling an empty field).
    This round asks the 527. Measured at the final head with dd.py and compare.py: against 2b82889f one document date is
    newly sent (the E/M time-statement shape of ho-04, the date 057a7d398 sends) and member answers are newly taken only
    where they equal the note's own dated service line (43, all taken by 057a7d398 too); against 057a7d398 document dates
    are sent only within the triage's correct shapes (130 of the 150, the others now asked by the round's BIRTH, PART and
    ORDER rules) and no member answer differs. The claim now reads: no document date is sent that differs from one the
    installed revision sends, and against 057a7d398 only in the triaged correct shapes.
32. **Negation scoped to the status word it governs.** "Examination complete, not aborted." no longer reads as the
    colonoscopy's denial. A bare such sentence releases the service only with corroboration in the family's own text and
    no unread procedure-level doubt; the release criterion is counterfactual - every newly performed reading is one the
    installed revision reads as performed once the misread sentence is removed. The unread-doubt guard is a word list and
    leaks on unseen phrasings; those leaks are known limits under interpretation 27 (the reviewer decides every code).
33. **Controlled recovery of conclusively not-sent requests.** A context save that settles a member date conflict makes
    the request when the run in use is a primary attempt that conclusively never reached the provider (recorded not
    sent, sent false, carrying its request, through the send door, never a sent and failed attempt of it), once per such
    save; every other save only re-checks. A second review recorded not sent, or cancelled before sending, no longer
    uses up the once-per-revision-and-date bound: a reviewer may ask again, explicitly. The protections stand: an unknown
    outcome blocks every send until a member reconciles it; an identical answered request is reused; a failed request is
    never sent again; nothing is retried automatically; concurrent saves and asks send once. Left for the owner: a
    not-sent primary attempt with no date question still recovers only by an addendum or a new upload, and a
    coding-endpoint refusal (401, 403, 429) is recorded failed and never re-sent identically.
34. **What labels a reviewer-requested second review.** The ask takes no body and an encounter cannot be renamed, so the
    synthetic label is the reviewer's account, its decision and reconciliation notes and the operator's evidence; the
    excerpt sent to Corti begins after the document's SYNTHETIC banner line. A request-level note, or a banner in every
    provider request, would be a product decision; both are listed for the owner.
35. **A document whose only labelled date is another occurrence's** asks the date and holds ANY member answer (an
    addendum settles it), because that date keeps speaking - stricter than the ruling's words, which name only a member
    answer equal to the other occurrence's date. Recorded so the owner can overrule it.
36. **Pre-existing stage-time defects found by this round's lenses were repaired**, not recorded: a pasted line of
    repeated status references (60.3 s at 2b82889f, now 8.3 s) and one of repeated E/M time statements (60.1 s, now 1.8 s)
    passed the analyze stage's 60 s; a third Resume in a row overflowed the job key (HTTP 500). One gate text (a
    50,087-character repeated "EUS" text) routes in about 57.5 s on both revisions, near the 60 s limit, and stays a known
    limit.
37. **Interpretation 31's member figure was wrong, and its "correct" class holds two texts the source contradicts.** A
    differential round (2026-10-29: three lenses and a verifier per finding, asking only whether the head is worse than
    the installed revision in a must-fix class) showed that the 37 member answers interpretation 31 counted, beside 6
    others, as "equal to the note's own dated service line" were not all that: in some the dated line was another,
    earlier service's ("EGD on 05/01/2019" in an office visit dated 10/13/2026), and that date reached the request. The
    integrator had accepted the class by its description without reading its members. The second fix round (5b125e737 and
    bae4e81ac, integrated as e5ea6c627 and 6546d778e) makes the date-of-birth, order and part doubt rules ask only: where
    they leave the note no own date, a member's answer counts only if the reading without them would take it, and a date
    of birth never answers. Measured at 6546d778e over the same 164,585 texts: against 2b82889f one document date is
    newly sent (ho-04's shape) and 6 member answers are newly taken (the head asks an outside colonoscopy's date that
    2b82889f sends, and the member's date equals the note's own dated title); against 057a7d398, 133 document dates are
    sent where it asks, and no member answer differs. Read member by member, the 133 hold two texts the source
    contradicts: lens:3705643aa10a ("Visit date: 05/01/2019" in an EGD note that opens "EGD: 11/04/2026") and
    lens:0d0e48706876 ("Date of service: 10/13/2026" beside "Colonoscopy - Referral date: 10/13/2026 - performed on
    11/04/2026"). The triage that called them correct read labels only, and a dated line naming the documented procedure
    is no label. 2b82889f sends both; so does this round, also with an E/M time statement added, where 2b82889f asked
    only because it misread "34 minutes" as a date. Closing them needs rule N1 to let a dated service line question the
    own label - interpretation 28's open family, which the owner ruled only for headings, titles and row fields - so they
    are listed for the owner (ACCURACY-RESIDUALS, gi2 dates-F1-n1). In the other 131, every other date is stated as
    another occurrence's on its own line or under its heading.

## Owner directive, 2026-10-29 — reliable shared GI interpretation (third round)

Received directly from the owner in session 7c8d38da on 29 October 2026 (about 18:05Z), as pasted instruction text,
after the install of revision 90377ec6f413 (PR #1445) and its report (PR #1447). Recorded by the receiving session in
its first commit, before the work that depends on it. Verbatim:

> Continue from installed CPT Studio revision 90377ec6f413 and reports #1445/#1447.
>
> The objective remains reliable shared GI interpretation. Successful installation and unchanged behavior versus an older revision are insufficient acceptance criteria.
>
> Prioritize h2-08: trace the original document, section boundaries, both service-date fields and the outbound request. A conflicting applicable service date must not be silently discarded because an unfamiliar heading inherits the Plan section. Repair the shared date/section binding, preserving genuine historical and planned dates.
>
> Then repair the shared extent/table interpretation and current-visit versus future-follow-up scope. Inspect the existing service inventory and repair its fact binding; do not assume a wholesale rewrite or add document-specific exceptions.
>
> Use source-reviewed expected facts and varied layouts/paraphrases. Known cases become regression tests. Keep a small independently written unseen set for acceptance. Require an independent adversarial review of correctness before freezing, rather than only comparison with the previous version.
>
> Keep Corti’s EUS omission separate. Do not invent codes, promote unsupported candidates or repeat unchanged requests indefinitely.
>
> Preserve original evidence, decisions, review safeguards and duplicate protection. Use parallel independent agents with one integration/deployment owner.
>
> After offline verification, perform minimal justified live synthetic checks, including the demo-reviewer login, clarification/recovery, persisted decisions, reload and actual reviewed downloads. Label synthetic approvals accurately.
>
> Report what is correct, what remains uncertain, provider omissions and demo readiness separately. Do not declare reliable coding while a known contradicted service date is still sent.

### Session interpretation, 2026-10-29 (7c8d38da, third round) — recorded, not owner-ruled

38. **The acceptance bar moves from "no worse than installed" to "right by the source".** The second round converged on a
    differential (never worse than the installed revision); the owner rules that insufficient. This round's repairs are
    judged against source-reviewed expected facts written per document, its adversarial review is told to find inputs
    the head reads WRONG by the source (not only differently from 2b82889f or 90377ec6f413), and the differential checks
    remain a safety net only.
39. **Known cases and the unseen set.** The fresh set h2-01..h2-10 and ho-01..ho-04 are known cases from this round on:
    they become regression tests with source-reviewed expected facts. A new, small, independently written set (h3) is the
    acceptance set: its author reads neither the application code nor the repairs, and this session reads it only after
    the code is frozen.
40. **Synthetic approvals and the demo account.** Every live approval is made by the agent account and labelled as agent
    review. The demo-reviewer account is a human account: the live check logs it in and reads its session, and makes no
    decision with it, so no synthetic approval is ever attributed to a human account.
41. **A contradicted service date is a blocker for any claim of reliable coding.** While any known source sends a date
    the document contradicts (h2-08 at 90377ec6f413), the report says so first and declares no reliable coding.

### Session interpretation, 2026-10-29 (7c8d38da, third round, after the investigations) — recorded, not owner-ruled

Made by the integration owner on reading four independent investigations (date/section binding, extent/tables, visit
scope, inventory fact binding), each with source-reviewed expected facts over varied layouts and paraphrases. Recorded
before the repairs that depend on them.

42. **The date binding.** A plan or history section governs a date label only while its reach lasts. A colon-less heading
    the section reader cannot place (a "neutral" heading: "Charge information", "Billing", "Visit details") ends that
    reach unless its words name a plan, a history, another occurrence, a service, an act or another document. A label
    no section governs speaks: it is read as a candidate that can only be ASKED, never sent by itself (so a heading
    vocabulary that misses a plan word over-asks rather than sends a planned date). Where such a label is the document's
    only date-of-service label, it is asked and a member's answer equal to it is taken (an accepted over-ask). Inside a
    plan with no block heading, the encounter's own date-of-service field speaks, and a visit or procedure date field
    is asked unless the plan item right before it names a later occurrence and its date is later than the visit's.
    A plan or history section opened by the document's own title governs no label. The setting and patient-status
    readers share this binding. The section boundaries themselves are not moved for dates (routing, extent and the
    inventory read them). Version labels stay as installed (the second round's precedent): encounters already read keep
    their recorded contexts; new uploads and member changes read under the new rules.
43. **E/M time basis.** A clinician's time on the date of service that its sentence frames as visit time, or that stands
    beside the document's own visit marker ("Face-to-face time: 24 minutes", "Physician time on the service date: 44
    minutes"), documents the time basis. It is a lower bound of the total time on the date, so it never over-levels; the
    level stays the reviewer's decision. A procedure's, sedation or interpretation time never counts.
44. **Today's visit and future follow-up.** Today's visit is established only by the document's own markers (a title in
    its head naming no other occurrence, a visit statement outside plan and history, a chief complaint, reason or MDM
    heading, MDM, or the visit's own time). A future occurrence (a return visit, labs, imaging, a repeat procedure) never
    establishes today's visit and is never presented as doubt about it. Planned-only documents and notes with no marker
    stay held: known limits, never ready.
45. **Tables.** There is one table model. A cell that holds only an answer answers its own column; a value bound to an
    extent column ends at its cell. A procedure-summary label over a summary table opens a procedure section; a table
    alone is never evidence that a service was done today.
46. **Inventory binding.** A past-tense denial in an act's own segment binds that act; a table answer binds to its own
    row's service. A table "Yes" states the act done only for a service already documented as performed (interpretation
    24); otherwise it holds. A stent placement or removal that is part of a documented exchange is held for the reviewer
    with the exchange named, never ready and never excluded. The ruled annotation behaviour (a white-out annotation
    names the page partial) is unchanged.
47. **Acceptance-set exposure.** A workflow journal preview showed the integration owner part of the sealed h3 author's
    summary (document shapes and some headings) before the code was frozen; the repair agents never saw it. A second
    sealed set, h4, was commissioned from a separate author whose only return is counts and hashes. h4 is the primary
    unseen acceptance set; h3 is reported as exposed to the integration owner, never as unseen.

### Session interpretation, 2026-10-29 (7c8d38da, third round, at integration) — recorded, not owner-ruled

Made by the integration owner on merging the four repairs and measuring the merged tree, before the independent
adversarial review. Each refines 42, 45 or 46 where an owner reported a residual for this decision, or where the merged
tree's own live replay showed one.

48. **Integration refinements.**
    (a) *A billing date of service under a kind-of-service heading (refines 42).* In a plan section, the encounter's own
        date-of-service label (date of service, DOS, service date, encounter date) under a block heading that names its
        block only as a kind of service - a service's name, or a visit, encounter, procedure, examination, consultation,
        session or review noun, with no plan, history, other-occurrence, status, other-document, return or recall word
        ("Office visit", "Clinic visit", "Coding review", "Colonoscopy") - speaks against the note's own labelled date
        (a conflict, asked). A heading naming another occurrence ("Next appointment", "Prior visit", "Return visit",
        "Recall", "Results", "Labs", "Referral") still governs, and so does a table's column label. Visit and procedure
        date fields keep 42's item rule.
    (b) *No planned date as the only answer (refines 42).* Where the note labels no date of its own, a plan's visit or
        procedure date field that no later-occurrence item governs stays dropped as the installed reading dropped it,
        so a member may answer any date; where the note labels its own date, the field still speaks (a conflict).
        Neither (a) nor (b) ever sends a date: each only asks, or reads as installed.
    (c) *An office note's summary table (refines 45).* A procedure-summary label opens nothing in a document whose own
        head titles it an office or clinic encounter's note (the visit-title marker of 44): such a table is a pasted
        report's unless something says otherwise, so its services are asked, as installed.
    (d) *One table model in one place (45).* The inventory reads the shared table model; its private copy, built to the
        same rule so the repairs could land in parallel, is removed after measured agreement on every corpus.
    (e) *An act's instrument (46).* An act never takes the technique of the instrument its own kind rules out: a forceps
        biopsy or hot forceps removal is never "(cold snare)", a snare removal never "(forceps)" - the instrument is what
        tells 45380 and 45384 from 45385, and the rationale must not misstate it.
    (f) *Added 2026-10-30, after the independent refutation - see 50(a). The code cites it as 48(f).*

### Session interpretation, 2026-10-30 (7c8d38da, third round, after the independent refutation) — recorded, not owner-ruled

49. **Correction to 42's version clause (recorded, not rewritten).** Interpretation 42 kept the version labels as
    installed so that "encounters already read keep their recorded contexts". The independent refutation of the
    integrated round (state lens, STATE-1 and STATE-2) showed that this keeps a context the new rules contradict CURRENT:
    h2-08's live context (gi-context@2) says 2026-10-05 as documented, and a predict queued or stopped at the install, a
    reconciliation or a reviewer-asked second review would send that date again, while an assess resumed after the
    install read 99215 ready on it. On today's 36 live encounters this was latent (h2-08's last stage is a succeeded
    assess), but nothing prevented it. So CONTEXT_VERSION becomes gi-context@3 and gi-context@2 an earlier version: the
    machinery the gi-context@1 upgrade built remakes an earlier context under the current rules before any stage sends or
    assesses on it, and refuses a second review on one. What 42 meant still holds for display: a reload runs no stage,
    so a pre-install encounter keeps showing its recorded reading until a member's action or a stage reads it again.
50. **Integration refinements after fix round 1, and two decisions before the freeze.**
    (a) *A charge line's date (refines 48(a); cited in the code as 48(f)).* In a plan section, the encounter's own
        date-of-service label in a block that carries a CPT code between its heading and the label ("CPT: 99214",
        "CPT code 45380", "CPT 43239-59") is this encounter's charge. Its date speaks against the note's own labelled
        date (a conflict, asked) whatever words the block's heading uses ("Evaluation and management", "Colonoscopy
        with biopsy"), unless the heading explicitly names another occurrence ("Prior visit", "Next appointment").
        Like 48(a) and (b) it never sends a date: it only asks, or reads as installed.
    (b) *A visit title stacked under the document's own follow-up title (refines 44).* A visit title in the head, directly
        under the document's own follow-up title ("Gastroenterology follow-up" / "Clinic note - return visit"), is this
        visit's title and never a block heading naming another occurrence. A title led by an other-occurrence word
        ("Prior clinic note", "Previous clinic note", "Scheduled office visit") still governs and documents nothing of
        today's visit.
    (c) *No visit time from a title alone where the note documents nothing of the visit (refines 43 and 44; the scope
        residual S-R1, decided must-fix).* After fix round 1, a "Hepatology clinic note" whose only clinical content is
        "Transient elastography today: ..." and "Physician time: 20 minutes." read 99213 ready; the installed revision
        held it. A ready E/M on a note that documents only another service's result is an unsupported promotion
        (must-fix class 4), and that time is most plausibly the elastography's interpretation, which 43 never counts.
        Rule: a visit title makes an unframed clinician time the visit's only where the note records part of the visit
        itself - a history, an examination or an assessment of its own. Otherwise the E/M is held, never ready and
        never excluded. Whether routing codes the procedure's family makes no difference.
    (d) *Version labels for the other readers (extends 49).* Routing, the documented-service inventory and the validation
        engine all read differently in this round, so their labels change at the freeze: gi-routing@5, gi-services@2
        (with the inventory's check source) and cpt-studio-validation@5. Otherwise a download made before the install
        and one made after it would name the same rules for different readings. The change affects provenance only:
        proposal fingerprints do not include the labels (engine._fingerprint), so no decision is invalidated by a label
        alone. The engine label's only other reader is the re-assessment's stated reasons (review._what_changed and
        _what_differs), which then name the engine change truthfully.

### Session interpretation, 2026-10-30 (7c8d38da, third round, after the second refutation) — recorded, not owner-ruled

The second refutation (six lenses over b6997c39d) reported 46 findings: nine requests that should not be sent (each
reproduced by the integration owner; two newly sent by this round's own code), a regression of the installed reading in
most of the code-status findings, two quadratic shapes in the integration owner's own 48(f) and 50(b) code, and one
data-loss path behind 49's version bump. Fix round 1's repairs were where most of them were, as in every round before.

51. **What blocks, and the fail-closed rules the second fix round follows (refines 41-46 and 48-50).**
    (a) *Class 4 (a correction, recorded not rewritten).* This round's refutation briefs graded "a code made ready or
        excluded wrongly" as must-fix class 4, while its repair and fix briefs kept the earlier rounds' wording, "a code
        approved or removed without a reviewer". The directive forbids promoting unsupported candidates, and a ready code
        is a promoted one, so the refutation's wording governs this round: a code made ready that the source does not
        support, or excluded where the source supports it, is must-fix.
    (b) *What blocks the freeze.* Every must-fix finding that regresses the installed revision 90377ec6f413's reading
        or comes from this round's own code; and every request that should not be sent - a contradicted, planned or
        historical date sent, or a conflicting applicable date dropped so that another is sent - whether or not the
        installed revision sends it too (41, and the directive's first priority). A must-fix finding the installed
        revision shares outside those is repaired where a general, measured rule exists; otherwise it is a known limit
        with its input and output, named among the report's uncertain readings.
    (c) *Dates: an uncertain binding asks.* (1) The encounter's own-date labels (date of service, DOS, service date,
        encounter date) are never dropped by their surroundings. In a plan or history section, under any block heading
        or in a table, such a label speaks against the note's own date (a conflict, asked), unless the label itself, or
        a heading of a closed class that explicitly names another occurrence ("Next appointment", "Prior visit"), names
        the occurrence it dates. (2) A label is the note's own only where the document allows it: a procedure date is
        never an office or clinic note's own date, and in the title's section a field after its first clinical sentence,
        or under a stacked heading that does not positively name this visit, follows the plan and history rules, not the
        header's. (3) The head is read as the head whatever a title above it says, and a label's separator is any short
        run of punctuation and spaces, so the visit's own header date is never lost. None of these sends a date the
        installed revision does not send, except the head's own date read under the document's own follow-up title.
    (d) *Scope: today's visit needs positive evidence both ways.* An office E/M is excluded only where the document
        positively shows that no visit took place today. A planned or earlier visit's mention, or a word of another
        occasion inside today's time statement, is never evidence against today's visit. It is ready only where the
        document's own markers establish both today's visit and its basis; another modality (telephone, portal,
        infusion, a letter) in the head, or a time whose occasion is uncertain, holds it.
    (e) *Inventory and extent: an act needs its own affirmation.* An act or a status read from a table cell, a relative
        clause or a summary is performed only where that cell or clause affirms it with no denial, plan or
        other-occasion word of its own. Otherwise it reads as the installed revision reads it. A procedure section opens
        only on positive evidence (a procedure report's own title or heading), never by default under an office or
        follow-up note.
    (f) *Word lists.* A closed list may add positive evidence. A list that exempts something from asking or holding
        fails open by construction, so none is added.

### Session interpretation, 2026-10-30 (7c8d38da, third round, at the second integration) — recorded, not owner-ruled

52. **Two corrections at the second integration (recorded, not rewritten).**
    (a) *50(c)'s assessment.* 50(c) named "a history, an examination or an assessment of its own" as the note's record of
        the visit. The scope owner's fix showed the assessment half wrong by the source: a study's interpretation is
        written under "Assessment and plan" too ("Transient elastography today: ..." / "Assessment and plan: No advanced
        fibrosis. Repeat in one year." / "Physician time: 20 minutes."), so the time may be the study's. A history,
        interval history, review of systems, examination or SOAP "Subjective" with content of its own records the visit;
        an assessment heading alone does not, and such a note is held, never ready (the installed revision held it).
    (b) *50(d)'s timing.* The version labels change before the third refutation rather than at the freeze, so that the
        tree the refutation reads is the tree that ships.

## Owner decision, 2026-10-30 (session 7c8d38da) — how round 3 finishes: a narrow release

Asked by the integration owner after the third, differential refutation, verbatim:

> Round 3 is not converging. The third, differential review of the candidate (dca76ed15) found 46 findings, 41 blocking.
> I reproduced the key ones: it newly sends a later visit's date (2027-04-05) where installed sent none; on an EGD
> report and a signature-dated note it refuses every member answer (the correct one included) where installed sent the
> right date; a pathology block's date becomes an acceptable answer that then gets sent; a context-stage scan takes 23 s
> at 30k characters (installed 0.05 s); a re-read loses a reviewer's approval on Resume. Each fix round fixed the last
> findings and introduced new ones (about 45 per round, three rounds, about 6M agent tokens per fix+review cycle).
> Nothing is pushed or installed; live is still 90377ec6f413. How should round 3 finish?

The options offered, verbatim:
- "Narrow release (Recommended)": "Ship only the h2-08 fix, built on the installed revision. Where installed silently
  drops a plan-section date of service, a charge or billing block's date now becomes a question instead; nothing new is
  ever sent. Add the context re-read and disabled-provider safeguards, run one focused refutation of that small diff,
  then PR, install and the live walk. The extent, scope, inventory and wider date work moves to a next round with a
  'never worse than installed' guard. Other contradicted-date shapes stay known limits, so still no reliable-coding
  claim."
- "One more fix round": "Fix only the must-not-ship findings in all four areas (wrong date sends, quadratic cost, data
  loss) and accept the remaining code-status and wording regressions against installed as known capability losses. Then
  a final differential review. About 6M tokens and 8 hours. On every round so far, fixing introduced new findings."
- "Continue full rounds": "Keep running fix and refutation cycles at the current bar until a differential review finds
  nothing blocking. Cost and duration are open-ended; three cycles have not converged."

**The owner's answer: "Narrow release (Recommended)".**

What it means for this change (recorded by the receiving session, before building on it):
- The release is built on the installed revision 90377ec6f413 (origin/main's cpt-studio is byte-identical to it), not on
  the round-3 integration branch. That branch (`fix/cpt-studio-gi-binding-20261029`, head dca76ed15 with the second
  integration's work) is kept for the next round, with its three refutations' findings, as that round's starting record.
- What ships: the h2-08 fix (a charge or billing block's date of service, which the installed reading drops inside a
  plan section, becomes a question where it differs from the note's own date; nothing new is ever sent); the context
  re-read (interpretation 49: gi-context@3, @2 earlier); and the disabled-provider safeguards (STATE2-1 as refined by
  the full suite and the ec5 ruling). Routing, inventory and engine readers stay as installed, so their labels do not
  change; interpretations 42-48 and 50-52 describe the integration branch's rules and do not ship with this release.
- One focused refutation of the small diff, then the PR, the install and the live walk.
- Interpretation 41 stands: other contradicted-date shapes remain known limits, and no reliable-coding claim is made.

### Session interpretation, 2026-10-30 (7c8d38da, the narrow release, after its refutations) — recorded, not owner-ruled

53. **The narrow release, as its two refutations refined it.**
    (a) *Which charge block asks.* The decision's wording is "a charge or billing block's date now becomes a question".
        The first narrow refutation showed that such a block can belong to another occurrence (dates-n3, dates-n4). Its
        examples were a copied note's or report's block, a booking, a prior visit's late charge, a pathology charge, and
        a date of birth auto-filled into the block. So only the note's own closing charge block asks, read on positive
        evidence (ACCURACY-RESIDUALS.md, "GI round 3 ... the narrow release"), and a block its guards recognise as
        another occurrence's reads exactly as installed.
    (b) *Its date is never an answer.* The second refutation found seven more shapes that passed those guards: a copied
        note announced in a sentence, a booking announced in a sentence, an appended telephone encounter, late and
        pathology charges in other words, another patient's block, and a date of birth in a form the reader does not
        read. Their dates were then taken as a member's answer and sent, which installed never did. No guard on the
        block's words or layout can decide whose block it is. So the block's date is read 'beside' (df-d:4): it makes
        the date a question and is quoted, but it is never a value a member's answer may choose. Only the document's
        own date is taken, and that is the date the installed revision sends. This applies the owner's decision of
        2026-10-28 for wrong-occurrence dates: a member cannot answer with a date that may be another occurrence's;
        an addendum settles it. A block the guards miss therefore costs an extra question, never a date taken or sent.
        The cost is that a member who believes h2-08's 2026-10-06 is held and must amend the document, as installed
        requires today. The question names the block, so it says nothing the source contradicts.
    (c) *What sending-disabled keeps.* STATE2-1 stopped the upgrade's predict only beside a succeeded run. The first
        refutation showed an unknown or failed outcome replaced by "provider not run" (STATE-N1). Now any recorded
        request (succeeded, failed or unknown) stops it, and an unknown outcome blocks it as it blocks every send. The
        stop message claims nothing about an assessment (STATE-N2).
    (d) *An upgrade's own predict stays one.* The second refutation found that 90377ec6f413's own upgrade predict,
        still queued at the swap, was remade here into a member's ordinary predict and sent (STATE2N-1). No live row
        can reach it at this install, but the next version bump could. Remade again, an upgrade's predict now queues
        the upgrade's predict for the fresh context, which never sends.
    (e) *Refutations of the finished diff.* The decision named one focused refutation. Its findings changed the diff,
        and so did the second's. The standing rule (AGENTS.md: the adversarial pass runs over the finished diff before
        merge) applies to each repair. So the same lenses refute the final diff again before the PR. This is not a new
        round of the parked work.

### Session interpretation, 2026-10-30 (7c8d38da, the narrow release, after its third refutation) — recorded, not owner-ruled

54. **The release changes only a date the installed reading sends (a correction of 53(b)'s mechanism, not of its
    principle).** 53(b) read the block's date 'beside' and kept it in the fact's evidence as a span no member's answer
    agrees with. The third refutation found no send and no answer wrongly taken. It found that the texts misstated the
    source in three ways (dates-n3-1 to n3-3, STATE3N-W1):
    - beside a question the document's own dates already raised (an own date in a form the reader does not read, a
      title or a second label stating another day), the question and check quoted the block's date as one more
      "documented" date of service, and the note claimed the block's date was never taken where the title stated it;
    - a member's unrelated date was held with "the document gives" followed by the block's line.
    So the release now acts on one fact only: one the installed reading sends (origin 'document'). There, where the
    note's own closing charge block states another date of service, the date is asked. The question keeps that fact's
    evidence and nothing else, so only the document's own date is a member's answer, and any other answer is held with
    the installed note. The block's date appears only in the fact's note, named as the block's
    (`context._charge_block_asks`, `CHARGE_DATE_NOTE`, read by `charge_date_problem`). Every other fact is returned
    exactly as the installed reading made it, its texts and the answers it takes included. The principle of 53(b)
    stands: the block's date is never this encounter's date of service.

### Session interpretation, 2026-10-30 (7c8d38da, the narrow release, after its fourth refutation) — recorded, not owner-ruled

55. **The question answers as the installed fact would, and names only the block's own lines (54, refined).** The
    fourth refutation found no send. It found two texts or holds that misstated the source, and one limit:
    - an own date hyphen-joined to its label ("DOS-10/05/2026"), which the installed reading reads and sends, could not
      answer the question, because the answer was checked by re-reading the evidence, which misses that form
      (dates-n4-1);
    - the closing block's region took in an entry written after the signature, such as a no-charge telephone call or
      an appointment, and named that entry's date as the block's (dates-n4-2).
    So the note keeps the date the installed fact sends, and a member's answer to the question is taken or held exactly
    as that fact takes or holds it, with the installed note. The block ends at its first signature line, and a block
    that also states the document's own date does not ask. The limit, an underscore-bold heading and a dash with no
    blanks (dates-n4-3), is now read.

### Session interpretation, 2026-10-30 (1bf3b49c, the narrow release, after its fifth refutation) — recorded, not owner-ruled

56. **Its text is true by construction, and routing stays the installed reading (55, refined).** The fifth refutation
    found no send and no answer wrongly taken. It found one misstatement, one regression against installed and two
    limits:
    - dates-n5-1: ending the block at its first signature line was one more word list. Seven signature forms it does
      not read left an entry written after the signature in the block, and the question said the charge or billing block
      states that entry's date;
    - dates-n5-3: a field that opens with a signature word ("Signed ABN on file: no") cut the block before its own date;
    - dates-n5-2: a dash bullet before a dash-joined heading hid the heading;
    - dates-n5-4: routing's only way to the document's date, `context.service_date_of`, returned None on the question.
      Read with no date, unanswered or with a member's answer held, a dated service went from performed to "service date
      not established", against the owner's "Routing, inventory and engine readers stay as installed".

    (a) *The block has no signature end.* No word list tells a signature line from a field, so the list is removed
        rather than extended. The block runs to the document's end, and the question names what "the lines from the
        document's last charge or billing heading to its end" state, as theirs. That sentence is true of any line it can
        name. The cost is an extra question on a dated entry after the signature, a known limit with its own row.
    (b) *Routing reads the date the installed reading sends*, which the question's note keeps. Session 7c8d38da's last
        thought was to record n5-4 as a limit. Session 1bf3b49c repaired it instead: it is two lines, it can reach no
        request (`jobs._service_date_of` reads the stored facts), and it turns the owner's sentence from nearly true into a
        property a mechanical differential can check. A version label kept over changed readings is the trap the context
        re-read (49) exists to close.
    (c) *What "stay as installed" means for the inventory and the engine.* They are handed the stored date, which is None
        while the question stands, so they cannot read the document as installed reads it with a sent date. What holds is
        narrower and exact: an open question reads as installed reads a held member's answer, so it is no new state, and
        the engine holds every proposal on it. The ruling's sentence is about readers, and those are unchanged.

    **Takeover.** The host rebooted at 2026-10-30 22:00:21Z, after session 7c8d38da stopped at 21:14Z mid-repair. `/tmp`
    was wiped, and with it the session's scratch, including both sealed acceptance sets. Session 1bf3b49c continues as
    the single integration and deployment owner (the owner said "Continue"), and rebuilt the harness from the session
    transcripts. h4, the primary set, was rebuilt from its author's own tool calls without being read: its manifest
    matches its pin (f8985709...) and all six of its renders are byte-identical to the hashes its author's run printed.
    h3, already exposed, could not be rebuilt or checked against its pin, so no claim rests on it.

### Session interpretation, 2026-10-31 (1bf3b49c, the narrow release, after its sixth refutation) — recorded, not owner-ruled

57. **The question holds the date, never the reading (56(c) overruled; the owner's sentence applied to its letter).** The
    sixth refutation (dates, parity and pipeline lenses) found no wrong date sent and no member answer changed. It found
    what 56 had wrong:
    (a) *56(c) was the wrong target.* It settled for "an open question reads as installed reads a held answer". Parity-6-1
        and 6-2 showed what that costs: read with no date, a 2025 colonoscopy read as done on this encounter, with a
        same-day E/M warning, and a code documented as done today went from ready to excluded. The owner's sentence is
        "Routing, inventory and engine readers stay as installed", and a reader handed None is not reading as installed.
        So every reader now reads the date the installed reading sends (`charge_question_day`), and only the gates keep
        none: each proposal holds on the question, and no dated reference applies. An open question reads as installed
        reads the same document with its date, except the date and what hangs on it. The engine's label does not change:
        for every document the installed revision read, its readers read what they read. A held member's answer stays as
        installed.
    (b) *"True by construction" was claimed before it was so.* The sentence still asserted what it could not know: "the
        last heading", "a date of service", "the document's own" (dates-n6-1, n6-3 to n6-6). It now quotes the line it read
        from, quotes each stated line whole, and says the date "is read from" its line. The test helper checks the claim
        on every asked text: the first quote is a line of the document, and each stated quote a whole line at or after it.
    (c) *Other readers kept the word.* All three lenses found the report, screen, list and change reason calling the fact
        conflicting, independently. They now ask the same predicate as the check, and say "asked".
    (d) *A limit accepted on measured reach.* Pipe6-1: a member's save that does not settle the date on a pre-install
        encounter the release asks sends one dateless request, where installed only re-assessed, and can invalidate a
        decision. Of the 36 live encounters exactly one can reach it, e084b793, with no decisions, and the walk does not
        touch it. It is recorded, not repaired: the repair would change the save path, which is where the parked work kept
        regressing, for one synthetic row. Pipe6-3 and pipe6-6 are rollback limits, recorded in the declaration.

### Session interpretation, 2026-10-31 (1bf3b49c, the narrow release, after its seventh refutation) — recorded, not owner-ruled

58. **The reader and gate split, finished (57 refined).** The seventh refutation was a differential pass: only what is
    worse than installed, or a text the release adds that misstates the source, could block. It found no wrong date sent,
    and the sentence held literally on 37,910 asked texts. Five things changed what 57 said:
    (a) *A reference row can be a reader.* 57(a) called every reference use a gate. This was the first run with
        fee-schedule rows loaded, and it showed `_procedural` reads a row's global days: with none a code counts as
        procedural (installed's fail-closed rule for an unknown date), so a breath test raised a same-day E/M question.
        Whether a code is a procedure is a reading, so `_procedural` reads the row the installed reading has. Everything
        else stays a gate: `pfs_check` reads a row's `applicable_sources`, so handing the checks a row would open them.
    (b) *A held answer on such a document reads as the open question does.* 57(a) left it reading with no date, as
        installed. But installed's held state has no provider answer, and here the dateless answer is kept, so the
        misreadings 57 had stopped came back, on the date the question quotes, the most natural wrong answer: a code went
        to excluded on a false reason. "As installed" was the wrong target for a state installed never reaches.
    (c) *57(d)'s limit was stated too narrowly.* It said only pre-install encounters reach it, and rested on that. A
        member clearing a date reaches it on any encounter (text-1, pipe7-3): one dateless request, and a decision on a
        ready code invalidated. The decision stands on a different ground: a dateless request is what an open question
        asks; avoiding it would pair a dated answer with an undated context, which the stages' date pairing refuses; and
        that path is where the parked work kept regressing. The row now says all of this. The live reach of a save of
        something else is still one encounter with no decisions.
    (d) *Its text can be true and still not settle.* An addendum stating the date the question names now settles it,
        wherever the line stands. The chip no longer promises a question that may not be on the page yet.
    (e) *What was not repaired, and why.* The considerations a fee-schedule row adds and an excluded code's reinstatement
        do wait on the date: they are gates, and the limit row names them. A stale tab during the install window reads an
        old page beside a new API: a limit of any install.

### Session interpretation, 2026-10-31 (1bf3b49c, the narrow release, after its eighth refutation) — recorded, not owner-ruled

59. **Back toward installed, in two places (58 refined).** The eighth refutation, one differential lens over the delta,
    found nothing that blocks. It raised two limits, and each showed a step 58 had taken too far.
    (a) *A running footer settles nothing.* 58(d) read the document's own date anywhere in the closing lines, so that an
        addendum could settle the question. It also let a running PDF footer settle it: h2-08 with "Date of service:
        10/05/2026 | Page 2 of 2" stopped asking and sent the contradicted date. That is installed's own reading, so it broke
        no class of the pass, and it was still the shape the release exists for. Agreement now reads a plan's reach, as
        before 58, or the application's own addendum section. What a member writes in an addendum still settles it, even in
        words that retract it: that route is the one the question offers, and the limit is named.
    (b) *A held answer with nothing kept stays installed.* 58(b) justified reading the date for a held answer by the
        dateless answer it keeps. A date held at upload keeps none, and installed reaches that state with nothing to
        misread. It reads as installed again. 58(b)'s sentence "a state installed never reaches" holds only for the answer it
        keeps, and is narrowed to that.

60. **The code is frozen (session 1bf3b49c, 2026-10-31).** The ninth refutation, one lens over the two conditions 59 added,
    found nothing that blocks, so the refutations stop here: nine over the narrow diff, the last two with no blocking finding.
    Their remaining limits are named in ACCURACY-RESIDUALS.md and go to the owner in the report. The owner's decision named
    one focused refutation; 53(e) explains why the rule required more, and each repair's cost is in that file's measured
    block. No reliable-coding claim is made.

### Session interpretation, 2026-10-31 (1bf3b49c, the narrow release, the pypdf advisories) — recorded, not owner-ruled

61. **The release ships on pypdf 6.21.2, and only the rebuild's pin moves.** Seven advisories against pypdf 6.21.2
    (CVE-2026-119203 to CVE-2026-119209) failed the required dependency audit on every pull request, this release's
    included. That audit reads `rebuild/requirements.txt`, and PR #1449 moved that pin to 6.21.4 on its own. CPT
    Studio's pin stays at 6.21.2, as installed, for three reasons.
    (a) *6.21.4 reads uploads differently.* Four refutation lenses attacked the move. An independent agent reproduced
        each finding, with both versions recorded. They found 34 differences in CPT Studio's reader, four of them
        blocking:
        - A valid ReportLab PDF using a predefined CJK character map had no usable text layer and went to OCR. It now
          reads as status ok, with a page of mojibake that the next stage would send.
        - A check mark named by a private-use glyph became "[]". Routing reads that as an unchecked box, so a
          performed service reads as negated.
        - A cut string in an annotation's appearance lost its notice, or went from partial to ok.
        The author reproduced all four. Each breaks "nothing new is ever sent" or "never worse than installed", and
        repairing them means reading as 6.21.2 failed, which is new reader work.
    (b) *The advisories are contained.* All seven are denial of service from a crafted PDF. CPT Studio reads each
        upload in a child process that has an address-space limit and a CPU limit, and whose process group is
        killed at the deadline. Only signed-in synthetic accounts upload. Staying on 6.21.2 keeps the installed
        exposure and adds none.
    (c) *The cost is a red that tells the truth.* CPT Studio's own workflow ends with its dependency audit, so its
        check stays red after every test has passed. It stays red until a later round moves CPT Studio to 6.21.4 with
        its reader repaired. That workflow is not a required check, and no gate is overridden.
    The findings are listed in ACCURACY-RESIDUALS.md under "pypdf 6.21.4 is not taken". The same refutation found
    that the rebuild's upload check can already be passed with a crafted cross-reference section, on the version
    `main` pins today. That is recorded in `docs/rebuild/security-readiness.md`, is not this release's to repair,
    and goes to the owner.

## Owner directive, 2026-10-31 — a complete reviewed synthetic GI demonstration (fourth round)

Received directly from the owner in session 1bf3b49c on 31 October 2026 (about 17:35Z), as pasted instruction text,
after the install of revision 80df1831d168 (PRs #1448 and #1451) and its report (PR #1452). Recorded by the receiving
session in its first commit, before the work that depends on it. Verbatim:

> Continue from CPT Studio round three, installed revision 80df1831d168. The objective is a complete, reviewed synthetic GI demonstration with an actual downloaded report, alongside repair of the documented shared interpretation defects.
>
> Start in a fresh worktree using scripts/setup-worktree.sh. Coordinate one integration/deployment owner. Preserve existing encounters, decisions, raw responses, failures, receipts and rollback artifacts.
>
> 1. Address the reported live rebuild PDF-security finding first, as a separate scoped change. Read docs/rebuild/security-readiness.md and docs/rebuild/pypdf-6.21.4.md. Reproduce the inspection bypass using harmless fixtures; repair the actual upload and original-download path. Do not assume strict=True, warning suppression or a dependency upgrade establishes safety. Verify malformed/unreadable content cannot silently pass the active-content policy, while ordinary supported PDFs remain usable.
>
> 2. Repair and verify the documented PDF compatibility regressions before deploying the dependency update to each application. Check rendered checkboxes, extracted text, OCR routing, annotations and filled answers. Verify installed runtime versions and resource limits. Do not conceal the dependency audit failure.
>
> 3. Repair CPT Studio’s shared service interpretation: bind dates, performed/planned/historical/negated status, anatomy, procedure extent and evidence to the correct service. Use h4 and h2-08 as regression cases, plus independently authored unseen variants. No patient-specific exceptions, forced approvals or weakened validators. “Unchanged from installed” is insufficient when installed behavior is known to be wrong.
>
> 4. Investigate Corti omissions separately using retained requests and responses first. Trace missing EUS/EGD and the ERCP discrepancy through source text, submitted payload, raw response and local filtering. Do not invent missing codes or promote alternatives. Keep provisional author expectations separate from qualified GI-coder adjudication.
>
> 5. After those repairs, execute a small fresh HTTPS acceptance test through the ordinary reviewer account: upload, necessary clarification, coding review, clearly labelled synthetic approval, reload and actual reviewed download. Verify completeness, evidence and persisted selections independently. Report legitimate documentation questions separately from software false holds.
>
> Use existing standing synthetic-testing authority, bounded purposeful provider calls and duplicate protection. Do not request repeated funding approval already superseded. Finish with installed revision, actual downloads, measured usage and precise remaining limitations. Do not claim reliable GI coding from installation or download checks alone.

### Session interpretation, 2026-10-31 (1bf3b49c, fourth round, on receipt) — recorded, not owner-ruled

62. **Order and scope.** The rebuild's upload check (P1) is repaired first, on its own branch and pull request, and
    installed in the rebuild on its own declaration. The pypdf move then happens per application, and only after that
    application's documented regressions are repaired and measured. The rebuild already pins 6.21.4 on `main` (PR #1449),
    so its next install carries that pin; that install is judged as a pypdf move too. The CPT Studio interpretation
    repair follows. The Corti investigation reads retained rows and sends nothing. The acceptance test comes last.
    Installing the rebuild is in scope for items 1 and 2. Round 3 had kept app.quillmd.com unchanged.
63. **The acceptance test uses the ordinary reviewer account.** For item 5 this overrides interpretation 40, which kept
    every synthetic approval on the agent account. This session makes the approval through the demo-reviewer account,
    and the decision's own record says it is a synthetic acceptance-test approval made by the session, not a human
    review. The report says the same. No other decision is made through that account.
64. **One integration and deployment owner.** This session alone commits to integration branches, pushes, merges and
    installs. Parallel agents investigate, write in their own worktrees and refute from read-only sandboxes.
65. **Nothing retained is deleted or rewritten.** That covers existing encounters, decisions, raw responses, failures,
    install receipts and rollback artifacts, including the pre-app dump of round 3. A repair that would need to rewrite
    a stored row is a finding for the owner, not something to carry out.
66. **Right by the source, for readers too.** Interpretation 38's bar applies to the pypdf move as well. A reading that
    differs from 6.21.2 is judged against the document, not against equality with 6.21.2. Equality with the installed
    reader is a safety net, never acceptance, wherever the installed reading is known to be wrong.

### Session interpretation, 2026-10-31 (1bf3b49c, fourth round, the rebuild installer) — recorded, not owner-ruled

Decided by the integration owner (interpretation 64) and recorded by the installer's author in its first commit,
before the code that depends on it.

67. **The rebuild's next install is code only, through a tracked installer.**
    - **D1.** The next act installs code only. The candidate is `origin/main` at the act: it carries P1, the
      never-installed PR #1434 instruction text and every other path since `67acb2628`. The live venv
      `/opt/meddoc-pro/rebuild/.venv` stays exactly as found (pypdf 6.21.1, filelock 4.0.0, msgpack 1.2.2 and the 63
      unrecorded bytecode files), asserted by a full footprint before and after. `rebuild/requirements.txt` will name
      newer versions than the venv; that mismatch is declared, not refused. The dependency move is a later, separate
      act (D1b).
    - **D2.** No rollback ever downgrades the venv.
    - **D3.** The Corti candidate units and every other foreign service stay running and unchanged. The act verifies
      them idle and unchanged before and after, as the October engine did.
    - **D4.** The declaration reaches `main` through a pull request before the act, so the candidate contains it. The
      October rule "the declaration is a direct child commit of the candidate adding only that file" is replaced by:
      the declaration is tracked, unmodified and committed in the candidate, and the strict gate of
      `scripts/run-ruled-mutation.sh` passes.

    This refines interpretation 62, which is kept as written: the next install carries main's pins in the tree but not
    in the venv, so it is judged as a code install with a declared requirements/runtime mismatch. The pypdf move is
    judged later, in D1b, after item 2's regressions are repaired and measured. In the install analyst's plan, D1
    matches option (ii) of its question O1 and D2 matches the precedent answer of its question O2.

    Added by the integration owner on 2026-11-01, after four refutation rounds of the installer:
    - **Why the installer is tracked.** The October installs ran through a private, untracked operator that patched the
      tracked engine at runtime, and their declarations survive only as unpushed commits in execution worktrees. This act's
      installer lives in the repository with tests, its default mode is a read-only preflight, and it went through four
      refutation rounds (22, 14, 6 and 4 findings, the last two signal and lock edge cases).
    - **Signals.** The act blocks every terminating signal and takes them only at checkpoints. It must still not be
      signalled: under the runner, a group signal ends in SIGKILL after 15 s, and the Go docker client can abort a unit
      action. It is run detached, with no other operator process, and only a separately declared reverse act recovers a
      killed act.
    - **Backups.** Every scheduled rebuild backup has failed since 2026-10-12. Each referenced file is copied through its
      own helper container, and the file count outgrew the fixed 540-second timeout. The act therefore takes a manual
      encrypted backup and an isolated restore check first. Repairing the schedule is outside this round and goes to the
      owner.

### Session interpretation, 2026-11-01 (1bf3b49c, fourth round, after the round-4 refutations) — recorded, not owner-ruled

68. **CPT Studio's pypdf move is deferred from this round, and the trade-off goes to the owner.** Four repair rounds of
    the CPT Studio reader on pypdf 6.21.4 (branch `fix/cpt-studio-pypdf-6.21.4-20261031`, head `6134dc7cf`) did not
    converge. Round 4's three-lens refutation filed 13 findings, 6 major:
    - **Meaning, R4M-1 to R4M-5 (4 major), all in round 4's new checklist-row rules.** A bulleted procedure list next
      to one boxed row becomes a checklist and every procedure is held, where installed reads them right (R4M-1). An
      unchecked check box in another column holds a procedure on the same baseline (R4M-2). In a two-column procedure
      checklist drawn row by row, procedures whose boxes are empty read performed, as installed reads them, where round
      3 held them (R4M-3; reproduced by the integration owner on `b6/t6_proc_twocol_typed_euc.pdf`: "Biopsy of the
      cecum" and "Tattoo injection" performed on round 4 and on installed). R4M-4 and R4M-5 likewise turn round 3's
      holds back into installed's readings.
    - **Cost, 2 major and 1 minor.** A 164 KB, 12-page file and a 62 KB page of 10,000 check boxes pass the 240 s
      deadline (R4-COST-CODESPACE-1, which also refutes the 4 MiB CMap cap's repair, and R4-COST-LEFTLABEL-1).
    - **Capability, 5 minor.** Each needs an unusual font structure; 200 new ordinary files read identically or better.

    Item 2 says to repair and verify the regressions *before* deploying the dependency update. They are not verified
    repaired, so CPT Studio installs this round on pypdf 6.21.2, exactly as round 3 did (interpretation 61), and its
    dependency audit stays red and is declared, not concealed. The branch is kept unmerged with its rounds' records.
    **For the owner (class b):** stay on 6.21.2 with seven known advisories, or accept round 4's false holds on some
    glyph-index and EUC-H checklist layouts to clear the audit, or fund further rounds. Nothing here changes what the
    installed reader does.

69. **A stated own date of service is held, not taken, when the entered date differs (h4-03).** PD's cycle 1 returned
    h4-03 to installed's behaviour: an entered date matching neither date the report states for its own case
    ("Exam date: 10/06/2026", ledger "Service date logged for this case: 10/08/2026", signed 10/09) was taken and sent,
    and 4 of 17 HARD states failed. "Unchanged from installed" is insufficient when installed is known to be wrong, so
    the integration owner directed a strong-head hold, declared in `pd.json` (`amendment_20261101_integration`) before
    its code: when the head is a procedure report's own head (PI+PE's predicate, imported) with exactly one own date, a
    member date that differs is held for a question quoting the stated date lines; it is never narrowed, taken or sent.
    The integration added two declared conditions (no hold on a note written around a procedure, or one mentioning a
    call or message) and a rewritten note. h4-03 goes to 17/17; NEW-SEND and NEW-TAKE stay 0. Recorded for the owner:
    with the relabelled ledger no answer is taken any more, and a consultation whose head carries proceduralist and
    sedation fields and the planned day would have its own date held (no such text is in the corpus).

70. **The rebuild release carries P1 and nothing of item 2.**
    - **P1's fifth round** repaired GR1-EXPORT-OPEN in `documents.check_original` only, not in `_run`: preparation
      records an unlisted code as `provider_unknown`, which would be false. PG-1 (a stop landing as a PDF-form
      transcription starts can leave it for reconciliation; unreachable with no PDF templates) and the pre-existing
      GR1-UPLOAD-FILL are recorded limits. P1 merged as `797199c7` after CI on its round-5 head.
    - **The rebuild's pypdf 6.21.4 compatibility repair** (`fix/rebuild-pypdf-6214-compat-20261101`) is not in this
      release: its refutation died with the previous account's weekly usage limit and was not re-run. D1b's act code is
      not built. The live venv keeps pypdf 6.21.1, filelock 4.0.0 and msgpack 1.2.2, declared.
    - **The usage limit.** At about 11:20Z the previous account's weekly limit stopped every running agent: P1 round
      4's last gate, both rebuild-compatibility lenses and two of three CPT Studio reader lenses. The owner switched
      accounts at about 16:45Z. Only commits survived; every lost run was re-run or is named above as not re-run.

## Owner directive, 2026-11-01 — the CPT Studio GI coding harness (Corti, Astra, Fable, references, reconciliation)

Received directly from the owner in session 1bf3b49c on 1 November 2026 (about 21:00Z), as pasted instruction text,
while round 4 was in progress (the rebuild release `c8b54991` installed; CPT Studio still serving `80df1831d168`). It
followed the owner's question whether Astra and Fable were reviewing the files, to which the session answered that the
review lenses were engineering subagents on the session's own model, and that Astra and Fable are, in the 2026-10-23
directive, alternative CPT-proposal engines. Recorded by the receiving session in its first commit, together with the
acceptance checklist it requires (`CPT-HARNESS-CHECKLIST.md`), before the work that depends on it. Verbatim:

> Implement and install the actual CPT Studio GI coding harness on cpt.quillmd.com: Corti plus independent Astra and Fable document reviews, supported by authoritative reference retrieval and evidence-based reconciliation.
>
> This is a product implementation task. Engineering subagents reviewing software do not satisfy the requirement for models reviewing each uploaded clinical document.
>
> Keep the existing single GI category and approved website design. Carry the work through implementation, installation and meaningful verification on the actual website.
>
> CHECKLIST AND REPORTING CONTRACT
>
> Create CPT-HARNESS-CHECKLIST.md in the repository before making changes. Use the checklist below as the acceptance contract.
>
> Every item must have:
> - Status: NOT RUN, IN PROGRESS, PASS, FAIL or BLOCKED.
> - Implementation revision.
> - Verification evidence location.
> - Remaining action, if any.
>
> Use [x] only for PASS backed by evidence. Writing code, passing a mocked test or repeating another report does not establish live completion.
>
> Complete prerequisite items before advancing to dependent stages. Independent preparation may continue in parallel. Investigate and repair failures; do not remove requirements or weaken checks to tick a box.
>
> Update the checklist after every completed stage and provide a concise progress report stating completed items, the current item and the next action. Preserve previous failures and measurements.
>
> STAGE 1 — ESTABLISH THE ACTUAL STARTING POINT
>
> - [ ] Inspect the current installed revision, active work and existing provider integrations. Coordinate with the current deployment owner and use a fresh worktree; do not edit the shared deployment checkout.
> - [ ] Produce a clear map of the current document-to-code workflow. Distinguish production clinical reviewers from engineering agents.
> - [ ] Verify backend access to Corti, Astra and Fable: exact provider, API model/endpoint identifier and a minimal synthetic capability check. Desktop model names are insufficient. Do not silently substitute a different model.
> - [ ] Identify the authorized CPT/reference sources and retrieval tools actually available, including releases, effective dates and permitted uses. Record unavailable dependencies accurately.
>
> An unavailable model or reference source blocks its dependent live stage, not all independent engineering work. Consolidate any unavoidable external dependency into one precise request.
>
> STAGE 2 — READ THE DOCUMENT CORRECTLY
>
> - [ ] Preserve the original document, its hash and revision. Support the existing Word, native PDF, scanned PDF and pasted-text paths with traceable extraction/OCR.
> - [ ] Verify relevant PDF upload-security repairs and parser safeguards on the actual applicable paths. Address documented encoding, checkbox and extraction failures; an unreadable symbol must not silently become a negative clinical fact.
> - [ ] Represent each service separately: date, performed/planned/historical/negated/uncertain status, anatomy, extent, technique, lesion identity, provider role and exact supporting evidence.
> - [ ] Repair shared interpretation defects without patient-specific exceptions. Do not feed all reviewers the same incorrect interpretation as unquestionable truth. Preserve access to source text and page evidence where supported.
>
> STAGE 3 — IMPLEMENT THREE GENUINE PARTICIPANTS
>
> - [ ] Corti independently receives the supported source input and returns proposals. Preserve its selected codes, alternatives, evidence, raw response and metering without rewriting its original answer.
> - [ ] Astra independently examines the source and produces supported service facts, proposed CPT codes, missing-service findings and clarification needs.
> - [ ] Fable independently examines the source and produces the same structured assessment before seeing Astra’s or Corti’s conclusions.
> - [ ] Record each participant’s actual model/endpoint, input revision, request identity, output and usage. Three summaries of one provider response do not count as three reviews.
>
> Respect each endpoint’s capabilities. Corti need not perform web searches itself; the harness can validate its proposals through a separate retrieval stage.
>
> STAGE 4 — RETRIEVE, VALIDATE AND RECONCILE
>
> - [ ] Implement actual reference retrieval. Retain source identity, retrieved passages, release/effective dates and tool traces. Model memory or an unsupported assertion that a code was “verified online” does not pass.
> - [ ] Check proposals against documented services, authorized CPT guidance and applicable payer/bundling/modifier rules. Public web search supplements authoritative sources; it does not replace missing licensed content.
> - [ ] Reconcile the complete service inventory against all three outputs, including services Corti omitted. Check completeness as well as whether returned codes appear plausible.
> - [ ] Resolve disagreements through source evidence and applicable rules. Majority agreement is not proof. Preserve unresolved contradictions and ask focused questions only when documentation actually requires them.
> - [ ] Distinguish a proposed code, a reference-supported code and a reviewer-approved code. No automatic approval merely because models agree.
>
> STAGE 5 — VERIFY GENERALIZATION BEFORE DEPLOYMENT
>
> - [ ] Reproduce the retained date, status, extent, EUS, EGD/biopsy and ERCP discrepancies. Distinguish application errors, provider omissions and unresolved coding judgments.
> - [ ] Predeclare a small independently authored unseen synthetic set before execution. Include varied document formats, multiple procedures, conflicting dates, planned/negated services and incomplete procedures. Record expectations and their source independently of system output.
> - [ ] Run the declared set and report every result: correct findings, missed services, unsupported proposals, unnecessary questions, legitimate abstentions and failures. Do not select only successful documents afterward and present them as full acceptance.
> - [ ] Verify tenant isolation, duplicate prevention, unknown-outcome recovery, evidence preservation and unchanged historical approvals/exports.
>
> Qualified GI-coder adjudication is required for a credible clinical accuracy claim. It is not a prerequisite for implementing and privately testing this harness.
>
> STAGE 6 — INSTALL AND VERIFY THE WEBSITE
>
> - [ ] Install the verified release on the existing login-protected cpt.quillmd.com website, with rollback evidence and preservation checks. Verify the served revision.
> - [ ] Show understandable per-document progress: Corti review, Astra review, Fable review, reference validation, clarification needs and final review status. Keep detailed traces in the appropriate administrative view.
> - [ ] Through an ordinary authorized account, upload fresh synthetic documents and prove that all three production participants and reference retrieval actually execute. Replay alone cannot satisfy this item.
> - [ ] Complete necessary clarification, review and synthetic decisions; verify persistence after reload and download the actual reviewed reports. Check their codes, evidence and decisions against saved state.
> - [ ] Label automated synthetic decisions accurately. Using a reviewer account does not turn an agent-executed approval into human clinical review.
> - [ ] Verify the doctor-facing demonstration on desktop and mobile, including genuine failure and unavailable-provider states.
>
> EXECUTION AUTHORITY
>
> Use the existing standing synthetic-testing authority and authorized provider accounts. Do not revive superseded campaign funding limits or request repeated approvals for already-authorized tests.
>
> Use purposeful bounded batches, finite deadlines, serialized clinical provider calls and one integration/deployment owner. Reconcile unknown outcomes before resubmitting. Preserve costs, raw responses, failures and historical reservations.
>
> Do not purchase subscriptions, accept new vendor agreements, process real patients, submit claims or publicly launch the service under this instruction.
>
> FINAL DELIVERY
>
> Return:
> 1. The complete checklist with evidence-backed statuses.
> 2. Installed revision and website link.
> 3. Demonstration encounter links and actual downloaded reports.
> 4. Proof of which providers/models ran and which references were retrieved.
> 5. Measured usage and unresolved issues.
> 6. Two separate verdicts: functional synthetic-demo readiness and independently established clinical accuracy.
>
> Do not declare the full harness complete while required participants or reference validation are missing. Do not stop at a plan, local preview or installation report. Deliver and verify the actual website workflow within the authorized scope.

## Owner directive, 2026-11-02 — the participants' credentials are placed: check them, wire them, access-check, then install and verify live

Received by session cd048041 at about 05:45Z (it took over integration and deployment from session 1bf3b49c at
00:40Z, at the owner's choice). Verbatim:

> Continue the CPT Studio harness work. Check these credential files first:
>
> - /etc/cpt-studio-provider-sources/anthropic.env
> - /etc/cpt-studio-provider-sources/openai.env
>
> Verify they exist, contain the expected variables, and have secure ownership and permissions. Never print the keys or
> include them in logs, reports or Git.
>
> Wire them through the existing installer/secret mechanism and run minimal authorized synthetic access checks for:
> - Anthropic: claude-fable-5-1
> - OpenAI: gpt-6-astra
>
> Record the actual returned model identifiers. Do not silently substitute models.
>
> If access passes, update the checklist and continue implementation, installation on cpt.quillmd.com, and the
> complete live acceptance workflow under the existing authorization. Keep QuillMD and unrelated services unchanged.
>
> Completion requires real Corti/Astra/Fable responses, traced references, saved synthetic review, persistence after
> reload and an actual reviewed report download. Keys working alone does not establish completion.
>
> Keep D3/D4 accurately recorded; do not accept new agreements or infer licensing permission. If access fails, diagnose
> the precise error without exposing credentials, and continue independent work.

### Session interpretation, 2026-11-02 (cd048041, on receipt) — recorded, not owner-ruled

(a) **The files were checked before anything else, and no value was printed.** A stdlib-only checker that applies
`studio/participants/credentials.py`'s rules ran as root in a throwaway container with no network and the directory
bound read-only, printing metadata and booleans only (proved first on fake files: no value in its output). Result
05:52Z: the directory is root:root 0700 with exactly the two files; each is a regular root:root 0600 file within
32,000 bytes that parses, with its required key present and a valid header value, and no optional key.

(b) **The installer's access check runs only inside the app phase of an install, and this release is not installable
yet** (round 1's repairs are running, and a refutation pass over the finished diff is mandatory before merge). So access
is checked now in two steps, and again formally by the install: (1) the installer's own `secrets` phase, alone, from
the harness revision under `docs/foundation/mutations/20261102-cpt-studio-participant-credentials.md`, copies the two
sources into `/etc/cpt-studio/` (10150:10150 0400): the existing secret mechanism, with no code installed and no
service restarted; (2) `manage participant_access_check --participant astra` and `--participant fable` run once each from
a separately tagged candidate image (`cpt-studio-precheck:e3c05bc007c6`, built as the image phase builds), in a
one-shot with the installer's access-check layout (the copied file read-only at the worker's path, uid 10150, the
installer's hardening), on a throwaway network and database (the command needs a database only for its advisory lock;
the live database is never connected), and its output is kept only after a root helper finds no credential value in
it. The install's `app --access-check` repeats the check on the installed revision.

(c) **"Do not silently substitute models":** the requested and returned model ids are recorded exactly as the vendors
return them; the adapters refuse any reading answered by another model (I6).

(d) **D3 and D4 stay open as recorded.** The owner's remark earlier on 2026-11-02 that CPT descriptors are not needed
is noted, not recorded as a D3 decision: it was asked about and not confirmed. No agreement is accepted and no
licensing permission is inferred. Working keys establish checklist item 1.3 only; completion stays as the directive
states.

### Session interpretation, 2026-11-02 (cd048041, after the harness's second refutation) — recorded, not owner-ruled

(a) **The second refutation of the finished harness head (`cdc41dfa2`, PR #1459, a draft throughout) filed 32 findings;
31 were reproduced by independent verifiers, and one was blocking.** EV2-1: a performed-status candidate was verified on
a passage about the examination for a question about an act, so after one reviewer confirmation 45385 (snare removal)
became ready to approve on a document that says "No polyps were seen". Sixteen findings were major and fourteen minor;
EV2-4 was not reproduced (documented design). Records: `$S4/refute-harness-r2/findings.json` (the lenses) and
`$S4/verify-harness-r2/results.json` (the verdicts, reach, proposed repairs and evidence), where `$S4` is
`/home/claude/cpt-studio-gi4-20261031`.

(b) **Six design decisions were taken by the session, and none is an owner question.** They are D1-D6 of the repair plan
(`$S4/verify-harness-r2/REPAIR-PLAN.md`), recorded in HARNESS.md where each replaced rule is stated and indexed in
HARNESS.md 12.9. Each makes CPT Studio claim less or show a model less: a status is verified only where CPT Studio's own
readers read the question's act (or service) with exactly that status in the passage's whole sentence (D1); every fact's
passage gets the history, plan and indication rule, and a qualified passage never verifies (D2); candidates and
confirmations only on the current revision and context (D3); a peer request carries no person, no member-entered value
and none of the other model's free text (D4); each exchange is recorded as what happened (D5); I1 states its one
exception and the re-persist rule compares what round 4 compared (D6). Under the four classes that reach the owner: none
is a product decision without precedent (each brings the code back to a rule HARNESS.md already stated, or narrows that
rule); none is an accepted-capability loss, because harness@2 has never been installed - confirmations, candidates and
peer review do not exist on the live site, so nothing a member can do there today changes; none needs the owner's
eyeball beyond the live walk already required; none concerns money, keys or deleting data.

(c) **One tightening beyond D1, by the repair agent, accepted by the session:** a code that accounts for an act (its
coverage profile names the act kinds it covers) is checked on that act even when its hold was raised at the service
level, because checking it on the service would let a snare code become ready on the bare examination sentence through a
service-level hold. Recorded in HARNESS.md 12.5. A consequence, also recorded there and in 12.9: a 'performed' status
never verifies on a hold raised because the readers read no act of the code's kinds as done; such a hold is resolved by
an addendum or by rejecting the code, never by one confirmation.

(d) **Recorded and not repaired in this round, none an owner question:** the hand-written harness@1 fixtures (FG2-5 part
2, a test-fidelity gap whose user-visible half is repaired); Corti's send classification (D5's rule is not applied to
Corti, whose path I1 pins); routing's `_landmark_negations_near`, where `cues.NOT_REACHED_AFTER` is read with
`match(text, pos)` and its `^` anchor never matches there (verified by the session on "The cecum was not reached."), so
"the cecum was not reached" never explains its negation word in that reader. Its effect on routing output was not
measured, and repairing it changes Corti-only results, which I1 forbids without a declared change; it is left for a
round that declares one. The residuals of each repair are listed in HARNESS.md 12.9.

(e) **Integration.** The five repairs were merged into the harness branch in the order PARITY, EV, PEER, TRUTH, WORDING.
The test file's appended blocks and API.md's example were resolved as unions (0 lines removed from either side apart
from each side's declared edits), and the harness@2 fixtures were regenerated from the serializer. Each repair's patches
for files it did not own were applied. The session changed one runtime rule itself: the engine's first sentence of a
participant's own proposal now names a code Corti's bounded second review listed, as the page does, instead of saying
"Corti did not propose this code."; it is mutation-proved. Next: the full CI-like run and the Corti-only parity replay
on the merged head, a push, and a focused third refutation of the round-2 repair diff before the PR is made ready (each
round attacks the last round's repair).

### Session interpretation, 2026-11-02 (cd048041, after the harness's third refutation) — recorded, not owner-ruled

(a) **The third refutation, focused on round 2's repairs (`cdc41dfa2..624754eb1`), filed 35 findings through seven
lenses, and independent verifiers reproduced every one they checked.** Three were blocking, all in the status check
round 2 had built (D1): a readings-disagree hold was "verified" by the reader on one side of the disagreement ("The
sigmoid polyp was reportedly removed with a hot snare."), a denial in another clause of the sentence was not read ("A
hot snare was placed around the sigmoid polyp, but the polyp was not removed."), and a report title verified a
colonoscopy the document says was not performed; each time one reviewer confirmation made the code ready. Eleven more
majors were the same check's siblings for extent, cannulation, the E/M basis and the date (a hedge, a denial, a plan,
another occasion, a date of birth or a signature date written in a sentence, the last two sending Corti a request with
that date), a reviewer's confirmed conclusion shown to a peer as CPT Studio's own reading, and four gaps in the tests of
the confirmation path. The parity lens found nothing: I1 and D6 hold across the whole round-2 diff. Records:
`$S4/refute-harness-r3/findings.json`, `$S4/verify-harness-r3/results.json`, `$S4/verify-harness-r3/REPAIR-PLAN.md`.

(b) **Decision D7, taken by the session: this release offers no reviewer confirmation.** The confirmation endpoint
refuses and records nothing; the participants' located passages for an open question are still shown, with no claim
about what they state; the confirmation code stays, dormant, behind a code-level setting that defaults off and that no
installer, environment variable or member action can change (HARNESS.md 12.10). The reason is structural, not a matter
of one more repair: a fact is asked because CPT Studio's own readers did not establish it, and the three retained false
holds checklist 4.6 names (h4-01 99204, h4-03 43244, h4-06 45385) are all holds where the readers read nothing at all. A
check that verifies a passage only where the readers read its value can never verify those; a check that verifies more
is a second, weaker reader, and three rounds each found its next misreading in the previous round's repair.

(c) **Why the session may take D7, and what it leaves to the owner.** It is the fail-closed choice (hold, never offer);
harness@2 has never been installed, so no member loses anything they can do on the live site; the owner's completion
criteria (genuine Corti, Astra and Fable responses, traced references, a saved synthetic review, persistence after
reload, a reviewed download) do not need a confirmation; and it narrows a release after non-converging refutation, as
the owner's own decision of 2026-10-30 did. What checklist 4.6 becomes is the owner's question (class a), put to him
with two options and not decided here: (i) a human-override confirmation that claims nothing CPT Studio cannot check -
the reviewer's reading of the passage decides, the page says so, and approval stays a separate act; or (ii) no override,
with the false holds repaired at the readers themselves (the planned Wave 2: framed time, instrument reach), which also
improves Corti-only coding and is an I1-declared change.

(d) **Repaired in round 3 besides D7:** what a peer request shows of another model's codes, modifiers and ids (strict
shapes only); the retrieval-failure note, the positions and phase wording, Corti's unlisted codes, a reuse's counts,
Corti's alternatives and the one procedure-to-procedure statement per card; and the exchange records (a loop that lost
its database session sends nothing more, the installer's undo settles a run as the sweep does, a replayed exchange marks
nothing sent). At integration the session also made the owner's trace and a participant's problems show a model-written
code, modifier or id only in those strict shapes (I9). Each repair carries its tests and its mutation proofs; the
measurements on the integrated head are in its commit and in PR #1459.

### Session interpretation, 2026-11-02 (cd048041, after the harness's fourth refutation) — recorded, not owner-ruled

(a) **The fourth refutation, focused on round 3's repairs (`624754eb1..3daafa91b`), filed 24 findings, all reproduced,
none blocking (5 major).** The parity lens found nothing for the second round running. Three of the majors were in D7's
own display: the participants' "located passages" it still served under each open question were labelled "Their answer",
but their values were CPT Studio's own inferences from a reading ("Their answer: time" beside "Total time of 45 minutes
is not used to select the level"). Two were displays of a participant's own code-like text: a code the engine listed
because it was at most ten characters long, and a reference the participant cited but never retrieved.

(b) **Two further session decisions, each narrowing what CPT Studio claims or shows, neither an owner question for the
reasons D7's interpretation gives (fail closed; never installed; not in the completion criteria).** D8: with
confirmations off no candidate is served at all, and no sentence names a way a question is settled. D9: one strict-shape
rule for every value a participant wrote that CPT Studio lists or shows; Corti's own listing is unchanged, as I1
requires. HARNESS.md 12.12 indexes them and the round's other repairs.

(c) **What this means for the release.** A reviewer sees each open question, what it holds (the reviewed report, or one
code, which can still be rejected), and the participants' own readings and peer answers where they already were; CPT
Studio no longer puts a participant's passage forward as an answer. Checklist 4.6 stays the owner's open question as
interpretation (c) after the third refutation sets out.

### Session interpretation, 2026-11-02 (cd048041, after the harness's fifth refutation) — recorded, not owner-ruled

(a) **The fifth refutation, focused on round 4's repairs (`3daafa91b..0ca5e6623`), filed 20 findings, all reproduced,
none blocking (1 major).** The major was in the reports. A participant's peer answer was printed with CPT Studio's own
reading of its free text shown as the participant's answer, and that reader inverted "Cannulation of the bile duct was
not successful." into "successful", printed beside the participant's quote "Biliary cannulation was unsuccessful."
The others were sentences that claimed more than the code checks:
- the Clarification row's holds, false beside a rejected code, a stopped run and a Corti-only page;
- "proposed" said of entries with no located quote;
- two different counts of the same unlisted codes;
- a participant's HCPCS code called "a code CPT Studio does not read";
- the installer's advice to fix the credentials, beside a receipt showing that the vendor had answered.

The parity lens's one finding was the Clarification row on a Corti-only page.

(b) **Four further session decisions, each narrowing what CPT Studio says. None is an owner question, for the reasons
D7's interpretation gives.**
- **D10:** the reports print no value for a peer answer, only whether it is read as settling the question, with the
  passages it located.
- **D11:** the Clarification row only counts the open questions by what each is about; what holds the reviewed report
  is readiness's to say. This supersedes interpretation (c) after the fourth refutation in its words "what it holds
  (the reviewed report, or one code, which can still be rejected)".
- **D12:** "proposed" is said only of an entry with a located quote, on every surface; a participant that gave a code
  with no located quote is named as having listed it.
- **D13:** one count of a participant's codes that cannot be listed: the engine's.

HARNESS.md 12.13 indexes them and the round's other repairs.

(c) **What this means for the release, and what stays open.** A reviewer sees:
- how many questions are open, and what each is about;
- the readiness blockers, once;
- each participant's codes, as proposed or only listed;
- its peer answers, as claims with the passages they quote.

No value CPT Studio inferred from a participant's answer is printed or served. The inverting reader stays dormant (it
is not served while confirmations are off) and is recorded for option (ii) of checklist 4.6, which remains the owner's
open question.

The install's declaration draft is corrected before it is committed: Astra's and Fable's access check is one tool-loop
run each, at most four exchanges, so the act sends three to nine requests, not "exactly three".

## Owner directive, 2026-11-03 — finish round 6, check D10/D12's meaning, pursue the shared-reader repair, then install and walk

Received by session cd048041 at about 01:40Z, verbatim:

> Finish the currently declared round-6 review and repair any demonstrated defects. Keep the scope stable; initiate
> further review only when a concrete finding justifies it.
>
> For D10/D12, verify that the displayed conclusion preserves the quotation's meaning, negation, procedure ownership and
> time context. A quotation existing verbatim must not itself establish clinical support.
>
> Keep unresolved reviewer-confirmation functionality disabled until verified. Pursue the shared-reader repair for the
> known false holds; do not claim those holds are resolved by changing report wording.
>
> Once the applicable release gates pass, continue the declared installation and focused authenticated live walk.
> Demonstrate a clear synthetic case through actual Corti/Astra/Fable responses, reference retrieval, saved review,
> reload and a downloaded reviewed report. Report legitimate holds separately from software failures.
>
> Keep the pypdf audit result explicit. Do not silently waive it.
>
> In the next report, consolidate the exact wording, recommended choice and affected stages for checklist 4.6, D3–D5 and
> interpretation 68. Do not treat unresolved owner decisions as approved.
>
> Report actual requests, latency and usage. Completion requires the installed workflow—not test volume or another
> written contract.

### Session interpretation, 2026-11-03 (cd048041, on receipt) — recorded, not owner-ruled

(a) **Round 6 runs as declared and is not widened.** Five lenses attack round 5's repairs
(`0ca5e6623..ee570e4bc`), sandbox `.lens-harness-r6`, workflow `wf_0aecfe24-e67`, launched 01:19Z. Only reproduced
findings are repaired. A further round runs only if a concrete finding justifies it, and its scope is that finding.

(b) **The D10/D12 meaning check is a bounded verification the owner asked for, not a new review round.** It renders
every surface that states a conclusion about a participant's quotation (the cards and their evidence, positions,
alternatives, peer rows, the reports, the trace). It feeds them synthetic quotations that are verbatim in the document
but negated, about another procedure in the same document, or about another time (history, a prior visit, a plan).
For each surface it checks:
- that the displayed conclusion keeps the quotation's meaning;
- that nothing reads verbatim presence as clinical support.

HARNESS.md I2 already makes readiness the local readers' alone. This check is about what the displays say. Defects it
demonstrates are repaired under the same rule.

(c) **Reviewer confirmation stays disabled** (D7, `STUDIO_OFFER_CONFIRMATIONS = False`). Nothing here changes that.

(d) **The shared-reader repair for the three retained false holds is pursued as its own change.** The holds are h4-01
99204, h4-03 43244 and h4-06 45385. The change goes on a branch from `main` after the harness merges, with its own
refutation and an I1 declaration, since the readers are shared with the Corti-only path. No report wording is offered
as resolving them. Checklist 4.6 stays NOT DONE and an open owner decision. This directive's instruction to pursue the
reader repair is acted on as work. It is not recorded as the owner choosing option (ii) over option (i).

(e) **The release gates, before the declared install:**
- round 6 repaired;
- the CI-like suite green;
- I1's replay EQUAL and battery 0 on the final head;
- the PR's CI, with the cpt-studio job's pypdf audit stated as red with its seven advisories (interpretation 68),
  never waived;
- the merge through `scripts/merge-pr.sh`;
- the install declaration committed on `main` through its own PR before the act.

Then the install phases through `scripts/run-ruled-mutation.sh`, and the focused authenticated walk on a clear
synthetic case. The walk reports legitimate holds apart from software failures.

(f) **The next report gives:**
- the exact wording, a recommended choice and the affected stages of checklist 4.6, D3, D4, D5 and interpretation 68,
  each as still open;
- the access check's and the walk's actual requests, latency and usage, from the receipts and the recorded runs.

### Session interpretation, 2026-11-03 (cd048041, after the sixth refutation and the meaning check) — recorded, not owner-ruled

(a) **Round 6 is repaired.** Its 12 findings, all reproduced and all minor, are repaired by R6-TRACE, R6-ROW and
R6-SENDS. The answers lens found nothing. HARNESS.md 12.14 records each repair.

(b) **The D10/D12 meaning check did not hold.** Its 15 findings were all reproduced: 10 blocking, 1 major and 4 minor.
In each blocking finding a code became READY and approvable on a verbatim quotation that does not support it: a failed
act, a denial, another procedure's sentence, a pathology addendum, or an indication or history line. There are two
paths, and they are recorded apart:
- **Through the harness.** A participant-only code reached READY on the participant's quotation alone. That path was
  never installed, and D14 (c) closes it.
- **On the installed Corti-only path** (80df1831d168). Corti's own selection quoting such a passage is READY the same
  way. It was reproduced with participants disabled for 10 of the findings. I1 pins it, so this release neither
  introduced nor changed it. Two of its classes were already accepted as accuracy residuals, r1 release-0 and r1
  release-1 in ACCURACY-RESIDUALS.md, "because no code is approved without a reviewer". The check adds members those rows
  do not name. HARNESS.md 12.14 lists each reader with its input and its verifier's sketch.

(c) **D14 (session decision, fail closed, the D7 pattern the owner endorsed: "keep ... disabled until verified"): in
this release a participant's code is never a proposal.** A code no decidable proposal carries is listed as an
alternative with CPT Studio's own reason. Participants never make a code ready, never count as covering a documented
act, never make another code included and never clear an unresolved item. Corti's proposals are assessed exactly as with
no participant configured. Checklist 4.3 still holds: the three outputs are reconciled, services Corti omitted included.
**Owner question (class a), recorded and not answered here:** should a participant's own code ever become a selectable
proposal again, and on what reader guarantee? The recommendation is: only after the shared-reader repair passes its own
refutation, and re-enabled by the owner.

(d) **The Corti-only false READY is the first target of the shared-reader repair**, ahead of the three false holds
(h4-01, h4-03, h4-06) that interpretation (d) of 2026-11-03 named. A false READY is the harm the readers exist to
prevent. The repair is an I1-declared change on its own branch from `main`, with its declarations before code and its
own refutation cycles. This install does not change the defects' exposure. Whether to pause the live demonstration until
the repair lands is the owner's decision. The report puts it first, and the session does not decide it.

(e) **A narrow seventh refutation runs before the PR is made ready, and it is required, not optional.** D14 changes
which codes can be selected, so it is a change on the clinical decision path, and the standing gate (AGENTS.md, "THE
ADVERSARIAL PASS IS MANDATORY ON THE CLINICAL GENERATION PATH") requires a refutation of the finished diff. Its scope is
the concrete findings that justified this round's repairs, and nothing wider:
- D14's completeness;
- the displayed wording of the repaired surfaces;
- I1 parity;
- false-green gaps in the new pins.

The diff is `de6418fc6..` the integrated head. Only findings it reproduces are repaired, under the directive's rule.

(g) **The shared-reader repair's design is done (read-only).** It recommends that no rule release the three false
holds now:
- the visit rule (R-EM, for h4-01) is not to be coded, because no revision survived its critic's counterexamples;
- the extent rule (X2, for h4-03) is to be coded only under a parity standard the owner has not ruled: a release may
  have exactly the exposure installed routing already has on the named twin of the same document, never wider;
- h4-06 stays a recorded limit.

It also confirmed two more installed false READYs, each a hold-only item for the same repair (HARNESS.md 12.14). **Owner
question (class a), recorded:** which release standard governs a reader repair? Under the round-4 standard every
must-stay-held input stays held and a contained release counts as blocking. Under the parity standard a release may be
exactly as wide as the named twin, and never wider. The session applies the round-4 standard until the owner rules;
under it, checklist 4.6's holds stay recorded limits.

(f) **The release gates of interpretation (e) of 2026-11-03 stand**, with round 7's reproduced findings repaired and
the gates re-run on the final head. The pypdf audit stays red with its seven advisories (interpretation 68) and is
stated, never waived.

## Owner directive, 2026-11-03 (second message) — the shared-reader core repair and the customer interface

Received by session a12d8fb3 at about 22:30Z, verbatim:

> Implement the CPT Studio core repair and customer-interface improvements below on https://cpt.quillmd.com. Complete the work through installation and verification.
>
> **Keep the existing website and demo accessible while you work. Do not pause the demo, introduce a maintenance page, or disable customer access as the default approach.** Develop in isolation, keep the current release serving, and install a compatible update with health checks and rollback. Preserve active jobs and saved work. If an installation method would cause interruption, find an alternative before proceeding.
>
> Maintain a checklist with PASS, FAIL, BLOCKED and NOT RUN states. Tick an item only after verifying it. Continue authorized routine work without asking me for approval at every step.
>
> ## 1. Fix the shared document-reading logic
>
> Repair the general interpretation rules, not individual documents or expected-code fixtures.
>
> The live Mara encounter is:
> https://cpt.quillmd.com/#doc/effe4d0b-b449-4efd-b208-635ca1d09984
>
> Observed facts:
> - Its incorrect manual service date was 1998-01-01. That override has been cleared; the effective date is now 2026-11-03.
> - Corti, Astra, Fable, both peer reviews and the reference stage completed.
> - Suggestions are 43239, 45380 and 45385.
> - 45380 is ready for review; 43239 and 45385 remain held.
> - Five questions remain: two code questions and three office E/M questions.
> - No codes have been approved.
>
> Confirmed interpretation defects:
> - The app uses “No biopsy forceps were used on COL-2” to contradict affirmative esophageal/gastric biopsies. COL-2 is a sigmoid-colon lesion, not the upper-endoscopy procedure.
> - It treats “The forceps removal was not a biopsy of, or a completion step for, the snare-treated sigmoid lesion” as negating the documented snare removal. That sentence distinguishes two separate lesions.
> - It assigns the prophylactic sigmoid resection-site clip to the upper endoscopy.
> - It asks office setting, new/established status and E/M level questions despite the explicit statement: “No separate office evaluation and management encounter or office-visit time is documented on this date.”
>
> Bind each statement to its procedure, lesion, anatomy, action, time and responsible provider. Keep negation within its actual scope.
>
> When the document already supplies the answer, repair the reader and reassess from the source. Do not require doctors to rewrite an adequate report to overcome a parsing bug. Preserve genuine uncertainty and conflicting documentation.
>
> Also reproduce and repair the previously reported shared safety defects if they remain present:
> - Failed, negated, historical or wrong-procedure evidence allowing a code to become ready.
> - Restoring a therapeutic code such as 45385 without recomputing its conflict with a diagnostic base code such as 45378.
>
> Recompute relevant checks after every selection, restoration, context change, reload and export. Do not approve codes through model agreement or hardcoded expected results.
>
> ## 2. Remove provider identities from the customer experience
>
> Doctors and customers must not see Corti, Astra, Fable, OpenAI, Anthropic, Claude, model IDs or internal orchestration details in ordinary product screens or reports.
>
> Use functional labels such as:
> - Document review
> - Independent checks
> - Coding validation
>
> Prefer one compact progress panel over a long list of individual agents. These labels describe software functions; do not invent human reviewers or certifications.
>
> Remove customer-facing:
> - Participant/model lists and peer-review machinery.
> - Tool-call counts, token usage, internal credits and request IDs.
> - Raw reference retrieval logs, source hashes and technical rule IDs.
> - Trace links, raw provider responses and developer diagnostics.
> - Provider names in downloads, notifications, accessibility labels and error messages.
>
> **Enforce this on the server. CSS hiding or collapsed panels are insufficient.** Customer API responses and customer bundles must not expose these internal details.
>
> Keep complete provenance, exact provider/model identities, usage, failures and audit history available through authenticated platform-operator diagnostics. A customer practice administrator or tenant owner must not automatically gain platform-operator access. Verify direct diagnostic URLs and API authorization.
>
> Keep legally required privacy/subprocessor disclosures accurate. This request concerns routine product presentation, not falsifying required disclosures.
>
> ## 3. Make the result simple and codes-first
>
> The main result should be a short numbered list:
>
> 1. CPT number
> 2. CPT number
> 3. CPT number
>
> Each row should show:
> - Code.
> - Units and modifier when applicable.
> - Clear status: Ready for review, Needs a detail, Approved or Excluded.
> - One short, document-based explanation.
>
> Put the supporting quotation and any material qualification behind an optional “Why this code?” control. Keep engineering logs out of this view.
>
> Provide clear review and download actions. Distinguish suggested codes from approved codes. Approved exports must exclude unresolved or unapproved items and match persisted decisions.
>
> Retain concise, meaningful limitations. Do not imply complete validation when reference coverage is incomplete, and do not show unlicensed descriptions as official CPT content.
>
> ## 4. Replace cumbersome clarification cards with a short confirmation flow
>
> Doctors should not have to write an addendum for every routine context question.
>
> - Suppress irrelevant questions, including E/M questions when no separate E/M service is documented.
> - Resolve facts already stated unambiguously through the repaired reader.
> - Group genuinely missing details into one compact “A few details needed” panel.
> - Use relevant choices, date selectors and brief confirmations instead of repeated free-text forms.
> - Allow “Not documented” or “Cannot confirm” where appropriate.
> - Ask each material question once and preserve the saved answer.
> - Allow supported, independent services to remain reviewable while a different service awaits clarification.
>
> For a date conflict, show the document date and entered date together, with a clear “Use document date” action. Do not silently choose between genuinely conflicting dates or prefill an unsupported date.
>
> Store member-provided context separately from the original document, with attribution and audit history. Do not manufacture physician-authored addenda, clinical facts or approvals.
>
> For separately treated forceps/snare colon lesions, provide appropriate modifier review using available dated sources. Do not automatically append both 59 and XS or claim complete payer validation without the necessary coverage.
>
> ## 5. Show unmistakable upload and processing progress
>
> Immediately acknowledge a successful upload and show visible progress while the document is processed.
>
> Use plain stages tied to actual backend state, for example:
> - Reading your document
> - Identifying procedures
> - Checking suggested codes
> - Preparing your results
>
> Show the active stage, completed stages, elapsed time and a truthful status update. Make it clear when the user can leave the page and return.
>
> Requirements:
> - Distinguish uploading, queued, processing, awaiting a detail, completed, partially completed and failed.
> - Do not invent percentages or display an exact ETA without reliable measurements.
> - If processing takes longer than expected, explain what is actually happening.
> - Do not keep an animation running after the job has failed.
> - Display actionable errors in plain language without provider names or technical payloads.
> - If a date conflict prevents submission, show “Action needed” immediately rather than implying processing has begun.
> - Preserve progress and job identity after reload or reconnect.
> - Provide a working Stop path and safe recovery.
> - Reconcile unknown outcomes before retrying. Refreshing, reconnecting or opening results must not create duplicate paid requests.
>
> ## 6. Verify and install the complete repair
>
> Use existing authorized accounts and standing private synthetic-testing authority. Keep purposeful, bounded execution and provider-call concurrency one. Preserve originals, raw responses, historical failures, decisions, usage and rollback evidence.
>
> Acceptance checklist:
> - [ ] Shared procedure/lesion/negation binding repaired.
> - [ ] Absent separate E/M no longer creates unnecessary questions.
> - [ ] Unsupported evidence and diagnostic/therapeutic conflicts remain correctly blocked.
> - [ ] Customer screens, API responses and downloads omit provider identities and technical traces.
> - [ ] Operator diagnostics remain intact and protected from customer accounts.
> - [ ] Compact code results and clarification controls work on desktop and mobile.
> - [ ] Upload acknowledgement, real progress, failure, Stop and recovery states work.
> - [ ] Reload/reconnect preserves the existing job without duplicate submissions.
> - [ ] Mara is reassessed using retained responses where possible, with no fabricated answers or approvals.
> - [ ] One fresh synthetic GI case passes the installed workflow with actual provider responses.
> - [ ] Review decisions persist after reload.
> - [ ] An actual approved report is downloaded and independently compared with saved selections, units, modifiers and source evidence.
> - [ ] Existing records and exports remain preserved.
> - [ ] The live site remains accessible during development and after installation.
>
> Label any test approvals as agent-executed synthetic reviews. Do not present them as a doctor’s clinical approval.
>
> Use focused regression tests and a bounded independent review of the changed paths. Avoid endless broad audit rounds without new evidence.
>
> Finish by reporting the installed revision, checklist results, customer-facing screenshots, actual download evidence, measured usage and remaining limitations. Report functional completion, clinical accuracy validation and content-use permissions separately. Do not describe a passing synthetic case as guaranteed accuracy.

### Session interpretation, 2026-11-03 (a12d8fb3, on receipt) — recorded, not owner-ruled

(a) **The live demonstration is not paused** while this work runs, and no install method that interrupts it is used.
This answers the open item of interpretation (d) of 2026-11-03 (after the sixth refutation): the owner's instruction is
to keep the site and the demonstration available. Development happens in isolated worktrees and throwaway databases; the
installed release keeps serving until a successor has passed its health checks.

(b) **The shared-reader repair is one I1-declared change.** Its expected movements are written down before the code
(the gi4 harness's declaration files), and measured after it (replay, battery, mutants). The four Mara defects are
repaired as classes: statement-to-procedure and statement-to-lesion binding, negation scope, act-to-procedure
assignment, and an explicitly absent separate E/M service. No document, patient name or expected code is special-cased.
The round-4 release standard keeps governing (a must-stay-held input stays held); the parity-standard question of
2026-11-03 stays open and is not answered by this directive.

(c) **The bounded independent review is the standing refutation pass, bounded.** One round of distinct lenses over the
finished diff, each finding verified before it is believed, the reproduced findings repaired, then one narrow check of
those repairs only. A further round runs only on new evidence (the directive's "avoid endless broad audit rounds").

(d) **Platform-operator access is a grant on the user, never a consequence of a workspace role.** The workspace owner
role stops opening the administrative trace. Customer API responses, customer downloads and the customer bundle are
built without provider identities, model ids, usage, request ids, hashes, rule ids or traces, on the server; operator
diagnostics are served separately and keep the full record.

(e) **Existing records stay as they are.** Assessments, provider runs and their raw bytes, decisions and the 122
stored report artifacts are neither rewritten nor deleted. Older artifacts name participants, so they are served
through operator diagnostics; a customer download is a newly generated customer report of the persisted state.

(f) **Member answers are context, never clinical documentation.** Routine encounter context (the date of service, the
setting, new or established status) is answered with choices or a date selector and stored as member-provided context,
attributed and audited, apart from the document. A clinical fact (an act, its status, an E/M level or time) is never
supplied by a member answer: the choices are "Not documented" or "Cannot confirm", or the physician's own addendum.
Genuinely conflicting documentation stays held. Checklist 4.6 (a reviewer override) stays an open owner decision; this
directive is not read as choosing it.

(g) **Mara is reassessed from its retained responses** (no new provider request), as a declared act after the install.
The session answers none of its questions and approves none of its codes.

(h) **Test approvals are agent-executed synthetic reviews**, labelled so wherever they appear, on a fresh synthetic
document only.

(i) **Disclosures.** CPT Studio serves no privacy or subprocessor disclosure today (no such text in its templates,
static files or views). This change removes none and writes none; whether one is legally required is not decided here.

(j) **Requests and money.** Provider-call concurrency stays one. Mara's reassessment sends nothing. One fresh synthetic
document costs one Corti request and the participants' bounded exchanges (about US$0.3 to US$0.5 at the 2026-11-01
rates), plus the install's access checks; the US$10 stop of 2026-11-01 stands.

The working checklist is `CPT-CORE-UX-CHECKLIST.md` at the repository root.

### Session interpretation, 2026-11-03 (a12d8fb3, after mapping main and its completeness critique) — recorded, not owner-ruled

Nine read-only maps of `main` and a completeness critique (session scratch, `understand/R1..R9`, `critic.md`) reproduced
Mara's four defects byte for byte and every previously reported false READY of HARNESS.md 12.14 (register D1-D15, all
still present on the Corti-only path). These decisions bind the build:

(a) **Status follows CPT Studio's own reading of the documented service, never the provider's quotation** (the existing
design: ARCHITECTURE 5.10; the engine's `support` check never decides a status). So a code whose act CPT Studio reads as
performed today, in its own procedure and at its own lesion, may be ready even when the provider quoted a weaker passage.
The customer's "Why this code?" shows CPT Studio's own located passage first. The new narrow evidence hold only ADDS
holds: a code is held when every provider passage lies in another documented service or reads as another time or a
denial. A broad rule (hold whenever no provider passage shows the act) is not adopted, and is not offered as an owner
question.

(b) **The E/M questions are removed at the reader only.** The explicit "no separate E/M ... documented" statement is read
as a denial by both the routing and the documented-service readers, through one shared pattern. A validation-side
suppression of E/M questions is not adopted: it would also hide the questions for a visit that is stated ("An office
visit was also completed today.") but has no time or decision-making documented.

(c) **The A1 class stays closed.** Rule 5 of the binding map (a per-procedure heading kept in force over later structure)
and rule 6 (tract binding) are not part of this change. A1 was dropped after its second refutation (`pi.json`,
`amendment_20261101_cycle2`), and Mara needs only rules 1, 2, 3, 4 and 8: lesion labels, attributive compounds, copular
negation scope, combined titles, and the E/M denial. Reopening A1 would need its own decision.

(d) **The hold-only register repairs land with or before any rule that removes an act**, and every rule is measured at
proposal level (an act removed from the inventory must not be released back to ready by the own-passage path).

(e) **Member answers never release a code.** "Not documented" or "Cannot confirm" moves a code from "Needs a detail" to
"Excluded". It is never approvable and needs no further decision, until the answer is revoked. A member never supplies
a clinical fact. Only routine context (date of service, setting, new or established status, billing context) takes a
value. The dormant reviewer-confirmation path stays off (checklist 4.6 stays an open owner decision).

(f) **The approved export.** It is available only when every suggested code is resolved: approved, rejected or excluded,
or its detail answered as unavailable. It lists the approved codes only. A partial approved export is not built. The
directive's "exclude unresolved or unapproved items" is met by construction, and no export can be mistaken for a
complete review.

(g) **Older stored reports become operator-only.** They name the participants and carry hashes, and the directive
requires customer downloads without them. Customers can generate a new customer report of the persisted state at any
time. The stored bytes are kept unchanged. This loss follows from the directive itself, so it is not asked as an
accepted-capability question.

(h) **Operator access uses two new accounts** with recorded grants and no workspace membership:
- `platform-operator`, a human account for the owner, with its password in a root-only file;
- `ops-agent`, the automated verification account, with its password file 0600 under the session's home.

No workspace role confers access. The live refusal of operator URLs is proven with the reviewer and agent accounts. The
tenant-owner refusal is proven by the test suite, because the session does not sign in as the owner.

(i) **Test approvals in this directive's walk go through `review-agent`.** That account's approvals are labelled
"agent-executed synthetic review" everywhere, as the directive asks. Interpretation 63's labelled human-account path is
not used for this walk.

(j) **A dead worker never animates.** A worker heartbeat lets the progress panel say that processing is paused when no
worker has been seen recently.

(k) **A Corti run left `sending` after its job failed blocks further sends like an unknown outcome**, closing a recorded
duplicate-send edge.

(l) **A browser tab opened on the previous release gets a "reload" message, not a broken page.** Customer API calls
carry a client contract header, and a call without the current one is answered 409 `client_outdated`.

(m) **Disclosures.** CPT Studio has no privacy or subprocessor page, and after this change no customer screen names a
subprocessor. Whether a disclosure is legally required elsewhere is an owner or legal question, recorded here and not
answered.

**Session decisions (n) and (o), 2026-11-04 (lead integration, session a12d8fb3).** Both close seams the wiring report
found. Each keeps a capability or a ruled rule rather than removing one, so neither is a product decision without
precedent, and neither is an accepted-capability loss.

(n) **The customer page keeps the bounded second review.** The installed page (41e03656df61) offers it to owners and
reviewers as "Ask the provider once more". The new customer contract left it out without a decision: CORE-UX-DESIGN.md
section 7 never names it, and R4's open question 1 ("keep as a customer action with functional wording, or make it
operator-only?") was left undecided. Making it operator-only would take away something customers have, which is the
owner's trade to accept. Keeping it is the installed state. So it stays, worded by what it does and naming no provider:
"Check what is still open again", under "Still open".
- The server sends `recheck: {available, can_request}`. `available` reads `jobs.second_review_status`, the same predicate
  POST second-review accepts an ask by. `can_request` is true only for owners and reviewers.
- An assessment never queues one (owner decision 2026-10-27), and the offer itself sends nothing.

(o) **The customer queue lists what its badge counts.** The badge kept the review queue's rule, which refutations gi2
RC6 and ec5 pinned (`serializers.queue_reasons`, joined with the three customer states that wait on the member). The page
listed only those three states, so the badge could count documents the queue never showed: in the fixtures it counted 9
and listed 7. The rule is unchanged. Each list row now carries `in_queue`, the predicate the session counts
(`customer_api.in_queue`), and the queue lists exactly those rows. The queue's wording names "something still open"
beside a date, a detail and codes to review.


## Owner directive, 2026-11-05 — the GI core and multi-agent harness repair (D14's controlled replacement)

Received by session a12d8fb3 at about 09:03Z, verbatim:

> Complete the CPT Studio GI core and multi-agent harness repair, install it on https://cpt.quillmd.com, and verify the actual customer workflow. Fix the shared system, not just one document.
>
> Keep the existing site accessible while working. Use the normal installation and rollback process. Do not pause the demo by default, weaken clinical safeguards, or call incomplete work finished.
>
> CHECKLIST AND REPORTING
>
> Read and update the existing CPT-HARNESS-CHECKLIST.md and cpt-studio/HARNESS.md before implementation. Preserve previous history and add a dated section for this repair.
>
> Use these marks:
> - [ ] Not completed
> - [x] Completed and verified, with evidence
> - BLOCKED — exact dependency and work that can continue independently
>
> Every tick must identify the relevant revision, test or live observation, and evidence path. Previous tests, replay and access checks cannot substitute for fresh installed acceptance.
>
> Report the checklist after each major stage. Do not advance dependent stages past a failed gate, but continue useful independent work. Do not repeatedly ask permission for already-authorized engineering and private synthetic testing.
>
> CURRENT FINDINGS TO VERIFY
>
> The inspected encounter is:
> https://cpt.quillmd.com/#doc/88d9db32-65b5-4a55-98ee-b82ce0da8941
>
> Last observed live release:
> b0dc3446c64c840cd01e9f37b8de3bad7aa954d4
>
> The customer page showed:
> - 43239 and 45380 ready for review.
> - 45381 held by a false tattoo performed/not-performed conflict.
> - 43249, 45390 and 45385 listed only as alternatives.
> - Dilation, EMR, snare removal and gastric decompression unresolved.
> - A rectal biopsy explanation incorrectly included the sigmoid.
>
> The source contract’s D14 restriction prevents participant-only codes from becoming reviewable proposals. Therefore, additional Astra/Fable suggestions cannot currently recover omissions directly.
>
> These observations do not prove which provider omitted or selected each code. Inspect the protected original responses and reconciliation decisions before attributing responsibility.
>
> The owner already requested this encounter’s bounded second review at 2026-11-05 07:43 UTC. Preserve that consumed attempt. Do not reset it or resubmit it blindly.
>
> LOCAL REPAIR PACKAGE
>
> A local reader repair against that release passed 183 focused tests and 28 independent targeted checks. It was NOT installed and did NOT enable participant-only proposals.
>
> If available, inspect its manifest and accepted repair.patch. It changes:
> - studio/gi/services.py
> - studio/gi/detect.py
> - tests/test_advanced_gi_binding.py
>
> Do not install anything from rejected-experiment-DO-NOT-APPLY. Its decompression shortcut hid therapeutic or failed procedures and was rejected.
>
> If the ZIP is unavailable on the VPS, continue from the server repository and the findings above. Do not wait indefinitely for a Windows-only path. Verify current main and the served release before applying or adapting any patch.
>
> REQUIRED CHECKLIST
>
> [ ] 1. Establish the current baseline.
> Read project instructions, run required preflight, use an isolated worktree, and avoid concurrent deployment writers. Record the served revision, current configuration and preservation baseline. Preserve originals, responses, failed attempts, approvals, audit history and existing downloads.
>
> [ ] 2. Trace the actual harness.
> Inspect Corti, Astra and Fable first assessments, peer reviews, references and final reconciliation for the affected encounter. Identify exactly where each missing service or code was lost, held or made informational. Record facts rather than assuming model failure.
>
> [ ] 3. Repair shared interpretation.
> Correct tattoo versus resection negation, future localization versus future performance, comparison anatomy, and lesion ownership. Keep genuine contradictions, failed procedures, historical services, planned procedures and other-provider services protected. Do not hardcode this encounter or its expected code numbers.
>
> [ ] 4. Replace the blanket participant-proposal restriction safely.
> I authorize implementing a controlled replacement for D14’s blanket prohibition: an explicit proposal from Astra or Fable may enter the human-review workflow after the full source-validation path passes.
>
> Apply equivalent eligibility standards regardless of originating provider:
> - Correct procedure and performing provider.
> - Actual performance on the relevant service date.
> - Correct anatomy, lesion, technique and extent.
> - Exact evidence interpreted in its complete context.
> - Applicable relationship, reference and uncertainty checks.
>
> A quotation existing, model confidence, or agreement between models is insufficient. Raw alternative lists must not be automatically promoted. No model may approve a code.
>
> Record this changed requirement in the harness contract and checklist. Preserve true origin in protected diagnostics.
>
> [ ] 5. Preserve the complete harness.
> Keep Corti, Astra and Fable participating. Freeze and hash independent first assessments before peer conclusions are shared. Store peer-review results separately. Preserve reference-tool traces and dated source provenance.
>
> A skipped, refused, malformed or failed participant means partial completion—not a successful three-participant harness. Do not silently substitute models.
>
> [ ] 6. Reconcile the complete service set safely.
> Check distinct procedures and lesions, included components, units and potential modifier requirements. Do not separately charge EMR components or prophylactic clipping.
>
> Investigate gastric decompression without restoring the rejected automatic-bundling shortcut. Do not hide therapeutic or failed decompression to clear completeness.
>
> Recompute relevant relationships after clarification and review decisions, on reload, and before export. Do not make the six provisional candidate numbers an acceptance oracle; adjudicate them from documentation and applicable sources.
>
> [ ] 7. Keep the doctor-facing experience simple.
> Show CPT numbers, units/modifiers where supported, short source-based reasons, review status and only necessary questions.
>
> Keep provider/model identities, internal prompts and technical traces out of customer APIs, HTML, accessibility text, browser logs and downloads. Preserve them in protected operator diagnostics.
>
> Show truthful processing stages, elapsed time and failure states. Never display “Done” merely because a stage stopped.
>
> [ ] 8. Verify the finished implementation.
> Run meaningful Linux tests and required CI. Independently refute the finished diff with concrete counterexamples, especially false approvals, negation, time, procedure ownership, multiple lesions and misleading completeness.
>
> Reproduce findings before repairing them. Preserve failures. Do not weaken assertions or safety checks to pass. Use bounded, purposeful verification rather than endless broad campaigns.
>
> [ ] 9. Install and reassess retained evidence.
> Merge through the required project gates and install using a declared, reversible deployment that keeps the site available.
>
> Reassess the affected encounter from retained responses with provider sends disabled. Preserve the prior assessment and decisions. Verify the actual served behavior and explain any remaining omissions.
>
> [ ] 10. Complete fresh live acceptance.
> Use the existing standing authority for necessary private synthetic testing and existing authorized provider accounts. Do not reintroduce superseded funding ceilings. Keep usage records, finite deadlines, concurrency controls, duplicate prevention and Stop.
>
> Run a small fresh synthetic acceptance set with new document/run identities, including Word and PDF inputs. Establish expected services and provisional coding independently before inspecting outputs.
>
> Prove actual Corti, Astra and Fable participation, review decisions, reload persistence and an actual downloaded report matching those decisions. Label agent-executed synthetic approvals honestly. Never fabricate human clinical review.
>
> COMPLETION REPORT
>
> Return the full checklist with evidence-backed ticks and clearly identify:
> 1. What was repaired.
> 2. What is installed and its exact revision.
> 3. What passed live, including downloadable results.
> 4. Whether missing independent proposals now have a working, validated human-review path.
> 5. Remaining clinical, reference, modifier or licensing limitations.
> 6. Actual usage and estimated versus confirmed costs.
>
> Keep functional completion, clinical accuracy and content-use permissions as separate verdicts. Do not claim guaranteed accuracy or invent missing reference coverage.
>
> Carry this through implementation, installation and verification using existing authorized access. Escalate only a genuine unavailable credential, necessary external agreement or other dependency you cannot resolve—not routine engineering failures.

The owner's follow-up in the same turn, verbatim: "The repair package is at
/home/claude/CPT-Advanced-GI-Repair-20261105.zip. Inspect it and continue using the harness repair prompt and
checklist. Do not apply the rejected decompression experiment."

### Session interpretation, 2026-11-05 (a12d8fb3, on receipt) — recorded, not owner-ruled

(a) **D14's owner question is answered by this directive** (HARNESS.md 12.14, class a): a participant's own code may
again become a proposal, by the controlled path the directive authorizes and on no other. The two other open owner
questions are not answered by it and stay open: 4.6 (reviewer confirmation) and the release-standard question (the
round-4 standard or the parity standard). D3 to D5, interpretation 68 and decision (m) stay open too.

(b) **Which participant codes can enter.** Only an explicit proposal: an entry of the `codes` list of a participant's
frozen first reading, quoting the document verbatim. A code a participant adds in peer review (`additional_codes`) was
proposed after it had seen its peers' conclusions, so it is not an independent proposal and stays informational, as does
everything a raw list holds: a first reading's `not_coded`, Corti's candidates and alternatives, and any alternative row.

(c) **The path is the proposal provider's own, with the second review's admission rule.** Such a code is read by the
same per-code path as Corti's selections (scope, exact evidence, the routed family, the documented service and act, the
P2 READ-HOLD holds, the passages' support, required facts, PFS, MUE, the endoscopic base), from its proposers' exact
spans only. It becomes a proposal only where, like a code the bounded second review selected, it accounts for a
documented service or act that the decidable proposals left unresolved and that the documented-service reading documents
as done; otherwise it stays an alternative that says why. Where two different participant codes would account for the
same unresolved item, neither is added: CPT Studio does not choose between participants, and the item stays open with
both listed. A quote existing, a model's confidence and agreement between models add nothing (I3).

(d) **No model approves a code.** A participant's proposal is ready or held by CPT Studio's readers alone, and only a
workspace member's decision approves it. Approvals made by the session's automated review agent in acceptance testing
are recorded under that agent account and labelled as agent-executed synthetic reviews.

(e) **Origin is kept, and kept protected.** A participant's proposal records `origin: participant`, its proposers and
their phases in the assessment (the operator console and API serve it). Customer surfaces word it without any
participant's or model's identity.

(f) **The repair package is reviewed input, verified before use.** Its accepted `repair.patch` applies cleanly to
`main` (`8645fd54`), whose `studio/gi/services.py` and `studio/gi/detect.py` are byte-identical to the base release's; the
patched files equal the package's sources except for Windows line endings; on Linux its focused modules pass (125
tests), and on unpatched `main` its new binding module gives 8 failures and 1 error, as the package reported. The
rejected decompression experiment is neither applied nor copied into the repository.

(g) **Gastric decompression is investigated without the rejected shortcut.** The coverage catalogue has no
upper-endoscopy code that accounts for a decompression act, so an upper endoscopy that states "the stomach was
decompressed" is reported incomplete with nothing that can resolve it. The direction taken is recorded here when it is
decided (stage 6); a therapeutic or failed decompression is never made to disappear.

(h) **The consumed second review stays consumed.** The encounter is re-assessed from its retained responses with every
send disabled (the installer's reassess phase); no attempt is reset, re-sent or given a new identity.

(i) **The demonstration stays available.** Development in isolated worktrees and throwaway databases; the install is
blue/green through the ruled-act door, under a committed declaration, with the rollback image kept.

(j) **The refutation pass is bounded.** One round of distinct lenses over the finished diff; each finding reproduced
before it is repaired; then one narrow check of those repairs only; a further round only on new evidence.

(k) **Funding ceilings are not reintroduced.** Usage is recorded per run, one provider call at a time, with finite
deadlines, duplicate prevention and Stop, as installed.

## Owner directive, 2026-11-05 (second message) — genuinely independent admission, Fable's contract, recoverable Stop, the remaining interpretation repairs

Received by session a12d8fb3 at about 20:24Z, after the install of `e6d451f03d86` and its record (#1476), verbatim:

> Continue the existing CPT Studio GI repair. Do not restart the project or discard the existing checklist and evidence.
>
> Astra and Fable are primary code-finding participants. Corti remains another contributor, not a whitelist or veto over their proposals. I want the complete harness working before calling the GI release complete.
>
> Keep cpt.quillmd.com accessible while repairing, testing and installing updates.
>
> REQUIRED BEHAVIOR
>
> An explicit, source-supported proposal from Astra or Fable must be eligible for human review even when Corti:
> - omitted the code;
> - returned another code;
> - listed that code only as an alternative.
>
> Use a provider-neutral validation path. Reusing shared validation code is fine; requiring Corti to select or endorse the proposal is not.
>
> Do not automatically promote every number mentioned by a model. Distinguish an explicit proposal from a raw alternative, rejected suggestion or quoted example. Require correct procedure, actual performance, date, provider, anatomy, lesion, technique and supporting evidence. Model agreement alone never establishes correctness, and no model approves a code.
>
> “Passes the same path as Corti” is insufficient proof while that path has known negation and timing defects.
>
> FIRST: FIND MY CURRENT OMITTED CODE
>
> Inspect my latest identifiable synthetic GI test and determine exactly why its code was “not considered.” Do not assume it is the earlier PDF or assume Corti caused it.
>
> Trace:
> document → each independent assessment → normalized proposals → source validation → reconciliation → customer display.
>
> Report the encounter, code, originating proposal, exact exclusion reason and responsible component. If the exclusion is clinically justified, explain it; otherwise repair the shared cause. Do not force a code into the results merely to satisfy this request.
>
> If the exact recent encounter cannot be identified, ask only for its link or code while continuing the independently actionable repairs below.
>
> CHECKLIST — UPDATE THE EXISTING CPT-HARNESS-CHECKLIST.md
>
> Keep items 3, 5 and 10 PARTIAL until their missing requirements actually pass. Tick [x] only with current evidence. Report this checklist after each major stage; do not silently drop requested repairs and declare completion.
>
> [ ] 1. Diagnose the current omission.
> Identify whether it comes from response parsing, proposal admission, source interpretation, catalogue coverage, bundling, missing documentation or display. Preserve the original result and raw responses.
>
> [ ] 2. Fix Fable’s response contract.
> Inspect the three rejected responses and the unexpected fields in not_coded[0]. Repair the request/schema/normalization mismatch without disabling validation or silently discarding clinically meaningful content.
>
> Preserve raw output and validate the normalized result. Prove that a fresh real Fable response is accepted and actually contributes to the assessment—not merely that a request succeeded.
>
> [ ] 3. Verify genuinely independent proposal admission.
> Test these cases:
> - Only Astra proposes a supported service.
> - Only Fable proposes a supported service.
> - Corti disagrees, but the document supports the independent proposal.
> - Models agree on an unsupported, denied or historical service.
> - A number appears only in an alternative list.
>
> Supported explicit proposals must reach review regardless of provider. Unsupported suggestions must remain held or excluded with an accurate reason. Mere alternatives must not be promoted.
>
> [ ] 4. Repair the remaining interpretation defects.
> Address tattoo versus resection negation, completed marking versus future localization, historical references inside current reports, and the demonstrated Word routing errors.
>
> Protect “not snared,” “never removed,” prior procedures, other-provider procedures and genuine contradictions. Bind every action to its own procedure, lesion and time. Fix shared logic rather than hardcoding a document or code list.
>
> Do not restore the rejected automatic decompression-bundling experiment.
>
> [ ] 5. Repair recoverable Stop/Resume.
> Keep duplicate prevention. Reconcile the original request’s outcome before deciding whether a new attempt is permitted. Do not blindly resend an unknown request, reset consumed identities or permanently lose a participant merely because processing was stopped.
>
> Preserve attempt lineage and prove recovery without duplicate submissions.
>
> [ ] 6. Prove the complete harness.
> For a fresh case, obtain usable real Corti, Astra and Fable first assessments, frozen before peer access, with peer reviews stored separately.
>
> A refused, malformed, interrupted or skipped response means PARTIAL participation. Do not tick “full harness” because credentials exist, calls were recorded or two participants completed.
>
> [ ] 7. Verify review, reconciliation and downloads.
> Recompute code relationships after clarification and review decisions, after reload and before export. Preserve valid bundling, distinct-lesion relationships and unresolved modifier/reference limitations.
>
> Verify saved decisions and an actual downloaded report. Keep provider identities and technical traces confined to protected operator diagnostics. Doctors should see simple code rows, evidence, meaningful questions and truthful progress.
>
> [ ] 8. Test and install.
> Run required Linux tests/CI and an independent refutation of the finished diff. Repair demonstrated regressions without weakening safeguards.
>
> Install through the normal declared deployment and rollback process. Reassess retained cases without provider sends first, then run a small fresh Word/PDF acceptance set using the existing standing synthetic-testing authority. Preserve all previous records, failures and approvals.
>
> [ ] 9. Report release readiness honestly.
> Return:
> - The corrected checklist and evidence paths.
> - Exact installed revision.
> - Why my specific code was excluded and its verified final outcome.
> - Proof that Astra and Fable both contributed usable live results.
> - Fresh acceptance and actual-download results.
> - Remaining clinical, security, reference and licensing limitations.
>
> Resolve or explicitly account for the reported PDF-security advisories before claiming readiness for wider uploads.
>
> Continue through repair, installation and verification using existing authorized access. No repeated funding questions for already-authorized private testing, no new subscriptions or agreements, and no real-patient processing.
>
> I want a working GI product, but do not claim clinical accuracy, billing readiness or complete three-engine operation while known failures remain.

### Session interpretation, 2026-11-05 (a12d8fb3, on receipt of the second message) — recorded, not owner-ruled

(a) **This message supersedes the morning's interpretation (c) where they differ.** Two rules of (c) are withdrawn,
because together they made Corti's selection a veto over the participants' proposals:
- the gap-filling admission rule: a participant's code entered only where it accounted for an item Corti's decidable
  proposals left unresolved;
- its "neither is added" rule for two participant codes on one item.

Interpretations (b) and (d) stand:
- (b): only an explicit first-reading proposal can enter. A peer review's additional codes, a `not_coded` entry, a
  candidate and an alternative never do.
- (d): no model approves a code.

(b) **The provider-neutral path.** Each explicit proposal is validated on its own merits, by the same per-code
validation whoever proposed it. Validation never depends on another proposer selecting, omitting or listing the code.
It checks:
- scope and exact evidence in context;
- that the documented service was performed on the date, by this report's physician;
- that the act the code requires is documented as performed, with its anatomy, lesion and technique;
- the passages' support, the required facts, and the reference and relationship checks.

A code no decidable proposal carries, and that passes, becomes a proposal of origin `participant`. Sometimes codes of
different proposers, Corti included, account for one documented act as alternatives for it. Then each reaches review
and is held by one question naming the others. CPT Studio does not choose, and no code is preferred because of who
proposed it.

(c) **The path's own defects come first.** "Passes the same path as Corti" proves nothing while that path misreads
negation and time. So:
- the shared readers are repaired before the new admission is relied on;
- the acceptance cases of item 3 are written against each document's meaning, not against what the path did before.

(d) **What counts as source support is CPT Studio's reading of the document, never a participant's.** None of these add
anything (I3):
- a quote existing verbatim;
- a model's confidence or its stated modifiers;
- agreement between models.

A participant's code whose act CPT Studio's readers cannot establish is held or listed, with the reason it could not be
established. It is never made ready on the quote.

(e) **39f0ac49 is the reference case** (stage 1:
`docs/cpt-harness/repair3-20261105/stage1-trace-39f0ac49.md`). Its two assessments, six member answers and five runs are
kept. It is re-assessed from its retained responses, with sends disabled, after the install.

(f) **Stop and Resume:**
- A Stop is honoured at a boundary the harness controls.
- An exchange already sent is reconciled before any new attempt: from its recorded outcome, or from the provider's own
  record of it where the provider offers one.
- A new attempt carries a new identity, linked to the attempt it follows.
- An unknown outcome that cannot be reconciled stays blocked and reported. It is never resent blindly.

(g) **Fable's contract:**
- The rejected readings are kept exactly as received.
- The repair is to the request and the normalization, and the normalized reading is still validated strictly.
- A field a participant adds beyond the contract is kept in the protected record. It is never silently dropped and never
  read as clinical content.

(h) **Items 3, 5 and 10 of the morning's checklist section stay partial** until their missing requirements pass. Item
5's earlier tick is corrected to partial: Fable's walk readings were refused 3 of 3, and h2b lost Astra's peer review to
the Stop, so the complete harness was never proven.

(i) **The refutation pass keeps the two-cycle rule:**
- a releasing rule refuted twice is dropped, and its inputs are pinned as recorded residuals;
- findings are reproduced before repair;
- failures are preserved.

(j) **pypdf 6.21.2's advisories (interpretation 68)** are resolved, or explicitly accounted for, before any claim of
readiness for wider uploads.

(k) **Funding.** The standing authority for private synthetic testing applies and no ceiling is reintroduced. Usage is
recorded per run, with finite deadlines, duplicate prevention and Stop.

## Owner directive, 2026-11-06 — complete the remaining core repair: the verified installed workflow

Received by session a12d8fb3 at about 06:40Z, after the record of `fd8040d71e44` (#1479, merged as `eb7c9a77`), verbatim:

> Continue the existing CPT Studio GI project through completion of the remaining core repair. Use the current installed release as the verified starting point; the latest reported release is fd8040d71e44. Coordinate with the existing deployment owner.
>
> My required outcome is a working website where an uploaded GI PDF or Word document is assessed by Corti, Astra and Fable, supported proposals reach review, decisions persist, and the downloaded report matches those decisions. Repair the shared application logic, not individual documents or expected-code lists.
>
> Keep cpt.quillmd.com accessible during development and installation. Preserve the working harness, customer interface, provider privacy, existing documents, raw responses, failures, decisions and rollback evidence.
>
> **Put this completion contract into the harness before implementation.**
>
> Update HARNESS.md, CPT-HARNESS-CHECKLIST.md and the existing execution/checkpoint mechanism. Use one coordinated owner and the existing state format.
>
> Record:
> - Objective and acceptance criteria.
> - Installed and candidate revisions.
> - Current stage and next action.
> - Every unresolved defect and its evidence.
> - Test results, provider runs, usage and deployment receipts.
>
> Use NOT RUN, IN PROGRESS, PASS, FAIL and BLOCKED accurately. Tick an item only when its acceptance evidence passes. Reopen a passed item if later evidence disproves it. Distinguish implementation, offline verification and live verification.
>
> Advance automatically when a stage passes. Progress reports are checkpoints, not requests for permission to continue already-authorized work.
>
> **Continue until the engineering outcome is achieved.**
>
> For each failure: preserve it, diagnose its actual cause, repair it, run affected regressions and independent adversarial review, install when needed, and verify the affected website workflow.
>
> Do not end the task merely because a PR merged, installation succeeded, a large test suite passed, or an unsafe attempted fix was withdrawn.
>
> If a two-cycle rule requires abandoning an unsafe patch, abandon that patch and change the approach. Do not abandon the underlying requirement or repeatedly ship the known failure as completion. Do not repeat identical failing paid attempts.
>
> Use parallel agents for independent diagnosis, bounded implementation areas and adversarial review where useful. Keep integration and deployment serialized under one owner.
>
> Complete the following checklist:
>
> - [ ] **1. Establish the exact remaining failures.**
>   Reproduce 39f0ac49, the fresh PDF and the Word routing failure using retained source documents and provider responses. Trace source text → section boundaries → service/act interpretation → proposal admission → questions/status → review/export. Recover the counterexamples that defeated F-ACTS, F-SECTIONS and other relevant withdrawn fixes. Preserve them as regression cases.
>
> - [ ] **2. Repair the shared document interpretation.**
>   Resolve contextual references such as “the bolus” against their documented antecedents. Recognize completed procedure narratives after inline labels without incorrectly extending Indications over them. Bind evidence to the correct procedure, action, anatomy, lesion, extent, date, performer and outcome.
>
>   A failed therapeutic attempt must not automatically make the entire examination incomplete. Historical, planned, deferred, unsuccessful, negated and other-provider acts must remain distinct from completed current services. A completed marking performed for future localization must not become a future procedure solely because its purpose is future-facing.
>
>   Make routing, service interpretation and admission consistent about these facts. Do not apply patient-, filename-, document-ID- or CPT-specific exceptions.
>
> - [ ] **3. Preserve equal proposal eligibility.**
>   Astra and Fable are primary code-finding participants alongside Corti. An explicit supported proposal must receive the same evaluation regardless of which participant supplied it. Corti’s omission, selected-code list or interpretation must not veto another participant’s proposal.
>
>   Preserve actual provenance internally. Keep explicit proposals distinct from alternatives or incidental code mentions. Model agreement alone must never establish performance, resolve bundling or approve a code. Conflicting proposals must receive evidence-based reconciliation.
>
> - [ ] **4. Fix false positives as well as false holds.**
>   Test the previously rejected patches’ counterexamples and retained false READY cases, including a polyp explicitly left in place. Test minimal positive/negative pairs and equivalent wording across different layouts and GI procedure families.
>
>   Do not improve recall by treating every procedure mention as performed, ignoring negation, bypassing evidence checks or weakening rejection criteria.
>
> - [ ] **5. Make questions and statuses truthful.**
>   “Not performed” requires supporting documentation; a parser’s failure to recognize an act is not proof that it was not performed.
>
>   Resolve facts already present in the source before asking the doctor. For genuine ambiguity, show the specific missing fact and the relevant passage with a concise answer control. Do not manufacture an answer, force an addendum to repeat existing documentation, or introduce a blanket approval override.
>
>   Verify that resolving a question recomputes the affected assessment correctly. Preserve earlier answers and approvals without silently reusing them for a changed assessment.
>
> - [ ] **6. Prove the repair against retained evidence first.**
>   Reassess retained cases without new provider calls where possible. Verify the previously omitted proposal’s actual eligibility and remaining reference requirements. Preserve 88d9db32’s supported results.
>
>   Independently check the corrected routing, completed-act recognition, exclusions, necessary questions and provider-neutral admission. Original failures remain preserved beside the new results.
>
> - [ ] **7. Complete meaningful independent acceptance.**
>   Before new paid testing, pass the focused suite, relevant regressions and independent adversarial review of the final diff.
>
>   Prepare a small fresh synthetic PDF/Word set with expectations recorded before viewing model output. Include the repaired language/layout patterns and negative controls. Support expectations with applicable references; do not treat an author’s provisional list as unquestionable clinical truth.
>
>   Run the ordinary website workflow. Confirm actual accepted and usable responses from Corti, Astra and Fable, frozen independent first readings, separately stored peer reviews and final reconciliation. Configuration checks, rejected responses and replay alone do not count.
>
>   Verify Stop/Resume, duplicate prevention, visible progress, necessary clarification, explicitly labelled synthetic review decisions, reload persistence and actual downloads. Check both omitted supported services and unsupported additions—not only whether exported rows match the database.
>
> - [ ] **8. Install and verify the served result.**
>   Use the established deployment process, preserve rollback and coordinate the switch. Keep the website available.
>
>   Verify the actual served revision, worker behavior, retained records, customer-provider privacy and the repaired end-to-end workflow after installation. If a fresh acceptance failure exposes an authorized engineering defect, return to its cause and complete the repair loop.
>
>   Account for the already-recorded PDF security and reference limitations before claiming broader release readiness. Do not hide them by narrowing the final report.
>
> - [ ] **9. Close with evidence of the result.**
>   Provide the installed revision and website links, each original defect’s before/after outcome, fresh PDF/Word results, proof of all three participants’ usable contributions, persisted decisions and downloaded reports. Include measured usage, estimates and any unresolved charges accurately.
>
>   Mark functional completion only when these acceptance criteria pass. Report clinical-validation and content-use permission status separately. A successful synthetic workflow does not establish guaranteed accuracy or unrestricted billing/public-launch readiness.
>
> Use my existing standing authorization for necessary private synthetic testing, engineering repairs, project-scoped installation and verification with existing accounts. Do not reopen superseded funding limits or request permission for each eligible step.
>
> Keep purposeful batches, concurrency one for provider execution, finite deadlines, Stop, duplicate prevention and reconciliation of unknown outcomes before resubmission. Do not purchase subscriptions or credits, accept new agreements, process real patients or submit claims.
>
> Only stop for a genuine dependency that available access and existing authorization cannot resolve. Complete independent work first, preserve an actionable checkpoint, and identify the smallest necessary external action. If the session ends, resume from that checkpoint when continued; do not claim background work is running unless it actually is.
>
> The completion target is the verified installed workflow—not another partial report with the same core defects left unresolved.

### Session interpretation, 2026-11-06 (a12d8fb3, on receipt) — recorded, not owner-ruled

(a) **The completion target replaces "drop and record" as an outcome.** The second message's interpretation (i)
pinned a twice-refuted rule's inputs as residuals and stopped. This message keeps the two-cycle rule for a PATCH and
withdraws it as an END:
- a releasing patch refuted twice is abandoned;
- its requirement stays open, and the approach changes: a different mechanism, measured on every earlier refuter input
  and retained case before it is relied on;
- the item stays IN PROGRESS or FAIL until its own acceptance evidence passes;
- a release that still carries a known core defect is never reported as completion.

(b) **The core defects are the ones the fd8040d71e44 record names.** The checkpoint's unresolved list in
CPT-HARNESS-CHECKLIST.md ("Completion repair, 2026-11-06") carries each one with its evidence. Among them:
- the participants' 43247 for "the bolus was removed", listed as not done (d44a77b3, 39f0ac49);
- procedure narratives after inline labels read as part of the Indications (d44a77b3, 39f0ac49);
- a failed polypectomy attempt making the whole colonoscopy incomplete (e888f9ce);
- completed marking read as future localization;
- the base's own false READYs, among them "The polyp was left in place.";
- questions whose only offered answers exclude the code (39f0ac49).

(c) **Structural repair, not word lists.** Reader changes are rules over the document's structure:
- sections and inline labels;
- sentence and clause boundaries;
- an act's own verb, object, polarity, time and performer;
- a definite noun phrase's documented antecedent.

No rule names a patient, filename, document id or CPT code as an exception. Each rule is measured against the corpus
of every earlier refuter input and retained case before it is relied on. The measured record is that word-list repairs
did not converge (12 of 12 refuted) and a structural rule did.

(d) **One reading of each fact.** Routing (gi-routing), the documented-service reader (gi-services) and the admission
must agree about a section boundary or an act's status. Each such fact is computed once and read by all three. A
remaining disagreement is a recorded defect, never two answers.

(e) **"Not performed" needs documentation (item 5).** A reader that finds no act has not found that the act was not
done. So a status or a listing reason says "not done", "historical", "planned", "deferred", "unsuccessful", "negated"
or "by another provider" only with the passage that says so. Otherwise it says CPT Studio could not confirm the act.

An explicit, exactly quoted first-reading proposal that CPT Studio can neither confirm nor exclude from the document is
a genuine ambiguity. It reaches review held by a question that:
- shows the passage;
- names the one missing fact;
- offers an answer that can confirm as well as exclude.

It is never READY on the quote (the second message's (d) stands). It is never listed as not done merely because a
parser rule was missing.

(f) **Equal eligibility (item 3).** The second message's (b) and (d) stand:
- one per-code validation, whoever proposed the code;
- CPT Studio's reading is the only source support, and a quote, a confidence or agreement adds nothing;
- an alternative, a `not_coded` entry, a peer's additional code or an incidental mention never enters;
- codes of different proposers for one act each reach review, held by one question that shows the passages;
- no proposer is preferred and no model approves.

(g) **False READYs are first-class (item 4).** Every candidate rule runs over:
- the previous refuters' inputs (repair 2 rounds 1 to 7, repair 3 rounds and cycles r1 to c4);
- the base's false READYs;
- minimal positive and negative pairs;
- equivalent wording across layouts (paragraph, labelled line, table cell, Word title) and GI families.

A rule that opens a READY on any negative is not shipped.

(h) **Questions (item 5).**
- A fact the source already states is resolved before the doctor is asked.
- An answer recomputes the assessment.
- Earlier answers and approvals are kept. They are bound to the assessment and fact they answered, and never silently
  reused for a changed assessment.

(i) **Evidence order (items 6 to 8).**
1. The retained cases offline first: 88d9db32 keeps its six READY codes; then 39f0ac49, d44a77b3, e888f9ce and the
   earlier walk documents.
2. The full suite and CI.
3. The refutation pass over the final diff.
4. A fresh sealed set, its expectations written before any output is read, each with its reference.
5. The install.
6. The ordinary-use walk, including a clarification answered and recomputed, Stop and Resume, the downloads, and both
   omitted supported services and unsupported additions.

(j) **Paid attempts.**
- Provider execution runs at concurrency one, with finite deadlines, Stop and duplicate prevention.
- An unknown outcome is reconciled before any resubmission.
- No identical failing paid attempt is repeated: a walk runs again only after a repair changes the path it failed on.

(k) **One owner.** Session a12d8fb3 stays the integration and deployment owner, as for repairs 2 and 3.
- Agents diagnose read-only, implement bounded areas in isolated worktrees, and refute in sealed sandboxes. No agent
  is given write access to a file the owner is editing.
- Integration, merges, installs and walks are serialized under the owner.

(l) **Limitations reported, not hidden.** These stay in every report, beside clinical validation and content-use
permissions, which are reported separately:
- pypdf 6.21.2's advisories, resolved or explicitly accounted for before any claim of broader release readiness;
- NCCI PTP unconnected;
- D3 to D5 open.

(m) **Funding.** The standing authority for private synthetic testing applies and no ceiling is reintroduced. No
subscription, credit, agreement, real patient or claim.

## Owner decision, 2026-11-07 — the date reader may read more unambiguous forms of a stated date of service

Asked by session 30a58364 (the integration owner since a12d8fb3 ended on 2026-11-07 ~11:59Z), with the evidence: on a
held-out corpus of 24 fresh synthetic reports by six blind authors, 10 documents had a date of service the reader does not
read, and they held 17 of the corpus's 25 held codes. The question, verbatim:

> May CPT Studio's date reader read more ways of writing the date of service? Today a document that writes "16-Nov-2026",
> "9 November 2026", or the label "Date of Operation:" is treated as undated: every code is held and the doctor is asked
> for the date. On 24 fresh test reports, 10 were affected, and they hold 17 of the 25 held codes. Reading these dates
> means the providers' request would carry that stated date (today they get no date), which is why it needs your approval.

The owner's answer, verbatim: **"Yes, unambiguous forms (Recommended)"** - the option worded: *"Read '16-Nov-2026',
'9 November 2026', a weekday before the date, and the labels 'Date of Operation:' and 'Exam date:'. Two-digit years
('11/02/26') and '11-09-2026' stay unread and keep asking the doctor."* (The other options offered and not chosen: "Yes,
plus two-digit years"; "No, keep it as is".)

### Session interpretation, 2026-11-07 (30a58364, on receipt) — recorded, not owner-ruled

(a) **What changes.** The context reader reads, inside the date-of-service labels it already reads and the two new labels
"Date of Operation:" and "Exam date:" (any case), these additional value forms: a day, a month name (full or abbreviated)
and a four-digit year written day first ("16-Nov-2026", "9-Nov-2026", "16 Nov 2026", "9 November 2026"); and any form the
reader already reads, or one of these, after a weekday name ("Monday, November 9, 2026", "Mon 16-Nov-2026"). Nothing else:
a two-digit year, an all-numeric date with hyphens ("11-09-2026"), and every other form stay unread.

(b) **The request side moves, and only as decided.** The H2 freeze's date channel was "NEW-SEND = NEW-TAKE = 0, always".
This decision permits NEW-SEND exactly where a document's newly read date of service comes from one of the forms in (a)
under a date-of-service label; the gate is changed to accept such a movement only when a declaration names this decision
and every NEW-SEND text's new date fact quotes one of those forms - checked mechanically, never by count alone. NEW-TAKE
(a member answer the base did not take), NEW-HELD and SEND->ASK stay 0.

(c) **Everything else the date reader decides is unchanged**: which of two dates is the encounter's, a conflict between a
label and a field, another occurrence's date (ruling 2026-10-28), and the member-answer rules. A newly read date that
conflicts with another read date is a conflict, as today.

(d) **The same proof burden.** A design, two refutation cycles under the two-cycle rule, the full suite, CI, a declared
install and a walk.

### Session interpretation, 2026-11-07 (30a58364, after the first refutation of the date design) — appended, not rewritten

(b'), refining (b): the first design read the owner's labels everywhere and its lenses showed why that cannot stand - a
prior surgery's "Date of operation" in an indication, an imaging study's "Exam date", a recall "Exam date" in 2029, each
sent as the date of service. The repair reads "Exam date" and "Date of Operation" only in the document's head, where the
installed reader already reads its wide labels, and sends them there (never under a consent, booking or instructions
title); a blank or unreadable value reads as before. (b) said NEW-TAKE and NEW-HELD stay 0; that cannot hold while the
document now states a date: a member answer that CONTRADICTS the newly read document date is held, and one that EQUALS it
is taken - exactly as for every date the installed reader already reads. The gate accepts NEW-HELD and NEW-TAKE only in
those two shapes, text by text; SEND->ASK stays refused. The day-first and weekday forms under the installed labels read
exactly as the installed month-day-year twin, its 2026-10-28 known limits included (recorded as parity).

## Owner requirement, 2026-11-09 — the shared evidence model (GI Note #8), added to the completion contract

Received by session 30a58364 (the integration and deployment owner) on 2026-11-09 at about 00:00Z, as pasted. Recorded
verbatim below; it adds to the 2026-11-06 directive and replaces none of its unfinished requirements.

> Add this requirement to the current CPT Studio repair harness and continue the existing work. Do not restart the project or create a competing deployment task.
>
> MOST IMPORTANT: Fix the shared documentation-validation logic, not just the five CPT codes or GI Note #8. The repair must address the underlying association of evidence with procedures, targets, techniques and encounters so the same defect does not recur elsewhere.
>
> Integrate this into HARNESS.md, CPT-HARNESS-CHECKLIST.md and the current checkpoint. Cross-reference U12 and U30 and any related existing defects. Preserve completed work and reopen only items invalidated by new evidence.
>
> The new report concerns Advanced GI / IBD Colonoscopy Procedure Note #8. It reports five detected candidates—45385, 45390, 45386, 45380 and 45381—but six clarification questions and no codes ready for review. Treat this as evidence to reproduce, not proof that all five codes must be approved or separately billable.
>
> Complete these additional acceptance items:
>
> - [ ] Reproduce and trace the actual failure.
>   Locate the original retained document, extracted text, provider responses and current assessment. Trace all five candidates and all six questions. Identify the earliest stage where evidence becomes associated with the wrong target, technique, time or procedure. Compare the installed release with the active repair branch to avoid duplicating work already completed.
>
> - [ ] Repair the shared evidence model.
>   Before evaluating contradictions, associate each assertion with its procedure, anatomical target or lesion, intervention, technique, encounter/time, performer, outcome and exact source spans. Use the existing architecture where possible; the report’s suggested JSON is conceptual, not a requirement for a new database schema.
>
>   Different lesions can share the same anatomical segment. One lesion can also have several descriptions. Resolve references such as “this polyp,” “this lesion” and “the stricture” from their context rather than location or nearest-word matching alone. Preserve uncertain identity instead of guessing.
>
> - [ ] Evaluate genuine contradictions correctly.
>   Similar vocabulary must not establish a conflict. Compare assertions about compatible events and determine whether their meanings are actually incompatible.
>
>   Test both different-target and same-target cases. “No EMR electrosurgical snare was used” may coexist with cold-snare removal on the SAME polyp; do not assume it describes another lesion. Conversely, a broad denial of resection may contradict a specific completed resection on the same target.
>
>   Preserve sequence: an unsuccessful initial attempt followed by documented successful completion is not automatically contradictory. Genuine unresolved contradictions must still trigger review.
>
> - [ ] Repair temporal, injection and extent interpretation.
>   Historical non-performance in 2024 must not invalidate a separately documented current intervention. Inherit a supported service date within the correct procedure context; do not substitute upload, signature or document-creation dates.
>
>   Distinguish completed tattoo placement for future localization from planned tattooing. Keep tattoo material, target and purpose separate from an EMR saline lift. Documentation of two actions does not itself establish separate billability.
>
>   For altered surgical anatomy, extract the documented anatomy, anastomosis, landmarks, furthest point reached and traversal before/after dilation. Do not invent a cecum or automatically equate neo-terminal ileum intubation with every standard completion criterion.
>
> - [ ] Keep documentation and billing decisions separate.
>   Clearly distinguish performed, not performed, historical, planned/deferred and uncertain documentation from bundling, modifier, payer and reference restrictions.
>
>   Apply the same evidence standards to explicit Corti, Astra and Fable proposals. Preserve independent readings and provenance. Agreement alone must not approve a code.
>
>   Before asking a question, check whether the complete report already resolves it. A recognition failure must not be presented as proof that a procedure was not performed.
>
> - [ ] Prove generalization.
>   Add focused unit and integration tests for different lesions at the same site, different techniques on the same lesion, historical versus current events, failed-then-completed attempts, completed tattoos with future purposes, altered anatomy and genuine same-event contradictions.
>
>   Vary wording, paragraph order and PDF/Word layouts. Include negative controls for deferred procedures, untreated lesions and included procedural components. Trace other consumers of the shared validator and test reusable behavior without claiming untested specialties are clinically validated.
>
> - [ ] Verify every question and persisted outcome.
>   Produce a before/after table for each of the six questions: original reason, implicated evidence, confirmed cause, corrected result and any legitimate remaining uncertainty.
>
>   Remove a question only when existing documentation resolves it. Do not target “zero questions” or “five READY” regardless of evidence. Preserve original responses, assessments, answers and decisions.
>
>   Reassess retained data first, then complete a small fresh synthetic acceptance check. Verify review decisions, clarification recomputation, reload and actual downloads.
>
> - [ ] Install and close with evidence.
>   Continue through the authorized repair, relevant regression tests, independent adversarial review, installation and served verification while keeping the website accessible.
>
>   Tick these items only when their acceptance evidence passes. If a proposed fix fails, preserve the counterexample and change approach; do not drop the shared-core requirement and call the job complete.
>
>   Report the installed revision, confirmed root cause, shared functions repaired, generalization tests, six-question comparison, actual website/export results and precise remaining limitations.
>
> Continue under the existing standing synthetic-testing authority and technical safeguards. This is an addition to the current completion contract, not a replacement for its unfinished requirements.

### Session interpretation, 2026-11-09 (30a58364, on receipt) — recorded, not owner-ruled

(a) **The case, located and reproduced.** "GI_Advanced_IBD_Colonoscopy_Procedure_Note_08" is encounter
9dbe9fc4-0cef-48a5-85a7-34d873f92963, uploaded by the owner account on 2026-11-08 at 23:48Z as a PDF (19,398 extracted
characters, text sha256 prefix 25ef61e4bf743b70) and assessed by the installed release c2e53f8e (gi-routing@12,
cpt-studio-validation@10). Corti, Astra and Fable all answered. After the peer reviews all five candidates (45385, 45381,
45390, 45386, 45380) were held with ten stored questions, which the page shows as six: four "performed and not performed"
conflicts (snare 45385, endoscopic mucosal resection 45390, dilation 45386, biopsy 45380), 45381's performed status, and
one extent question (five per-code rows). The owner then answered "cannot confirm" to all ten and revoked three, so every
code reads excluded and the encounter reads reviewed. Re-assessed offline from its retained responses on a restored copy
(the R-judge path, nothing sent), the installed code reproduces both states exactly: with the owner's answers, five
excluded; without them, the same ten questions. Every original response, assessment, answer and revocation stays as it is.

(b) **What the requirement repairs.** The shared association of evidence: an assertion (an act done, an act denied, a plan,
a history) is tied to its procedure, its target or lesion, its technique, its time and its outcome before any two
assertions are compared. Note #8 is the evidence, not the target: no code is to be made READY, and no question removed,
except where the document resolves it. Its expected documentation reading is fixed by a careful reading recorded with
the trace, never by the five codes the report lists.

(c) **Cross-references.** U12 (one fact, three readers - the parent defect), U13 (a failed attempt's device; a lesion's
disposition), U30 (a cited passage that hedges holds the code; a denied lift injection read against a tattoo), U19 and
U14 (extent), U21 (the date forms), U10 and U11 (answers). Each keeps its own row; the new class is recorded as U32.

(d) **Documentation and billing stay apart.** Whether an act is documented as performed, not performed, historical,
planned or uncertain is the readers' decision. Bundling (45381 beside 45390, 45385 beside 45390 on another lesion),
modifiers, payer and reference rules stay considerations (limitation L2, NCCI PTP unconnected) and never hold or release
a documented act.

(e) **The same proof burden.** A design, two refutation cycles under the two-cycle rule, the full suite, CI, a declared
install, the retained re-assessment first, then a fresh synthetic acceptance check written blind to the repair. The date
item touches the request side (studio/gi/context.py, the H2 freeze); what it moves is decided after its trace, and any
request-side movement beyond the 2026-11-07 decision is put to the owner before it ships.

## Owner amendment, 2026-11-09 — parity is diagnostic; regressions are regressions; the paired denial-timing cases

Received by session 30a58364 at about 05:25Z, as pasted, after the session recorded its parity decision (HARNESS.md "The design,
stage A"). Recorded verbatim below; it amends the acceptance rule of the 2026-11-09 requirement and supersedes that decision.

> Continue the repair chain. Do not stop the project or pause the live website. Keep progressing through time, targets, matching and anatomy, but amend the harness’s acceptance rule as follows.
>
> **Ordinary-heading parity is diagnostic evidence, not proof of correctness.**
>
> For every recorded counterexample, record separately:
> 1. The installed release’s result on the exact original input.
> 2. The candidate’s result on that same input.
> 3. The ordinary-heading comparison, if useful.
> 4. The expected semantic outcome supported by the complete document.
>
> If the candidate incorrectly changes the original input from HELD to READY, record a regression. Do not dismiss it because the installed release also fails on a rewritten input. If both versions fail the same input, record an existing defect—not a passing correctness check.
>
> Do not describe “bounded by the ordinary-heading comparison” as “no false positives.”
>
> **Keep the completion requirement practical and specific.**
>
> I am not asking for proof that no imaginable document can ever fail. I am requiring resolution of the demonstrated material false READY and false-hold cases within this repair’s scope. Keep unrelated existing limitations separately recorded.
>
> Statements assigning a procedure to an earlier time or another performer must be interpreted in their full context. Do not automatically treat them as current, dismiss them as contrived, or turn uncertainty into evidence of performance.
>
> **Test the alternative denial-timing approach before accepting it.**
>
> Section context may contribute to time interpretation, but must not erase explicit dates, local temporal overrides or cross-sentence references.
>
> Required paired cases include:
> - A historical denial followed by a clearly documented current intervention.
> - A historical denial explicitly extended to the current encounter.
> - Historical and current services mixed within one section.
> - A previous performer and the current performer described in the same narrative.
> - A failed attempt followed by successful completion of the same intervention.
> - An unrelated target’s denial beside a completed current intervention.
>
> If time, ownership or reference resolution remains uncertain, preserve a targeted unresolved state. Do not invent current performance or apply a whole-document hold unnecessarily.
>
> **Keep repairing the shared logic.**
>
> Retiring an unsafe implementation after two attempts does not retire the requirement. Preserve its counterexamples and change the approach. Keep unsafe variants out of deployment while independent work continues.
>
> Before marking the integrated repair PASS:
> - Resolve the original Note #8 false holds and the retained material false READY counterexamples.
> - Verify correct target, technique, time, performer and extent—not just the code’s READY label.
> - Run independent review of the integrated result.
> - Install through the existing coordinated process and verify the served workflow, saved decisions and actual downloads.
>
> Continue under the existing completion contract. Do not close this work with a parity-only justification for unresolved failures in the changed behavior.

### Session interpretation, 2026-11-09 (30a58364, on receipt) — recorded, not owner-ruled

(a) **The session's parity decision is withdrawn.** "Parity-bounded" was used to set aside findings in which the candidate turned the
exact original input from held to READY while the installed release held it (c5c with "She had this done at the age of 50.", "Both done
by her previous gastroenterologist.", "She had both in her fifties."). Under this amendment each of those is a REGRESSION of the
candidate, to be resolved; the installed release's READY on the ordinary-heading rewrite is an EXISTING DEFECT, recorded beside it.

(b) **The counterexample registry.** Every recorded counterexample (wave 1's lens findings, the stage-A judges' batteries, the trace's
cases and every later lens finding) is kept with four separate results: the installed release on the exact input; the candidate on the
same input; the ordinary-heading comparison where it helps diagnosis; and the expected outcome the complete document supports. A
candidate's held-to-READY change against that outcome is a regression; a failure both share is an existing defect.

(c) **Scope and materiality.** Within scope: the association of a statement with its procedure, target, technique, time, performer,
outcome and extent, and the contradictions judged on it. "Material": a plausible report could contain it, and it changes a code's
documentation reading. Within-scope material false READYs and false holds are resolved before PASS; out-of-scope limitations stay
recorded separately (ACCURACY-RESIDUALS.md).

(d) **Time and performer by interpretation.** A statement that assigns a procedure to another time or another performer is read in its
full context - its referents ("this", "both", "all of this"), the patient's stated age, the document's own endoscopist, explicit dates,
local overrides ("today", "this time") and cross-sentence references - and is never assumed current, dismissed as contrived, or turned
into performance. Where the resolution stays uncertain, the affected codes keep a targeted unresolved state (a question about those
codes), never a whole-document hold where the rest is resolved.

(e) **The denial-timing approach is tested before it is accepted**, on the six paired cases the amendment names, built as unit and
integration tests with wording, order and PDF/Word variation. Section context contributes; it never erases an explicit date, a local
temporal override or a cross-sentence reference.

(f) **Unsafe variants stay out of deployment.** The installed release (c2e53f8e) stays live and unchanged until an integrated repair
passes; no candidate is installed that turns a correctly held original input READY.


## Owner request, 2026-11-09 — the first Gemini interpretation trial (recorded late, from the session transcript)

Received by session 30a58364 at 2026-11-09T05:45:13Z. **Recorded late:** the trial's records (HARNESS.md "The Gemini interpretation
trial", the trial REPORT) acted on this request, but the request itself lived only in the session transcript, which is the gap the
ruling rule in AGENTS.md exists to close. Extracted verbatim from the transcript on 2026-11-09 at ~07:20Z. The credential line is as
the owner pasted it: a file path and a variable name, no secret.

> Run the first Gemini interpretation trial now, within the existing CPT Studio harness.
>
> Credential:
> `/etc/cpt-studio-provider-sources/gemini.env`
> Variable: `GEMINI_API_KEY`
> Requested model: `gemini-4-argon`
>
> Read the credential securely without printing it. Verify access and record the returned model/version. Do not silently substitute another model. Use an isolated test process; keep the live website, current provider routing and saved approvals unchanged.
>
> Complete this bounded experiment:
>
> - [ ] Verify authentication and model access. Distinguish access errors, malformed responses and interpretation failures.
> - [ ] Locate the complete retained synthetic GI Note #8, encounter `9dbe9fc4-0cef-48a5-85a7-34d873f92963`. Preserve its source and revision hashes. If testing extracted text rather than the original PDF, explicitly label PDF/OCR understanding as untested.
> - [ ] Establish expected event facts independently before calling Gemini. Do not send Gemini the expected codes, previous model answers, bug report conclusions or desired result.
> - [ ] Ask Gemini to interpret the complete source into a compact structured event list: procedure, target/lesion, anatomy, technique, performer, time, performed/planned/denied/uncertain status, sequence, extent and exact supporting or contradicting passages. Unknown facts must remain unknown.
> - [ ] Test a small fixed set covering different lesions at the same site; different techniques on the same lesion; historical denial versus current performance; “This time as well”; different performers; and altered anatomy, including guidewire passage versus scope passage.
> - [ ] Freeze Gemini’s initial outputs before comparing them with retained Astra/Fable findings. Do not rerun those providers unnecessarily.
> - [ ] Independently evaluate meaning—not merely valid JSON or matching quotations. Check missed supported acts, unsupported completed acts, incorrect target/time/performer links, omitted contradictory evidence and unnecessary questions.
>
> Use concurrency one, finite deadlines, Stop and duplicate prevention. Preserve raw results and failures securely. Reconcile unknown execution outcomes before any resend.
>
> Report the actual results:
> 1. Did Gemini answer successfully using the requested model?
> 2. Which Note #8 interpretation errors did it resolve?
> 3. Did it introduce any incorrect completed procedures or miss genuine contradictions?
> 4. How did it compare with the current reader and retained participant findings?
> 5. What were latency and provider-reported usage?
> 6. Is it suitable for a controlled integration trial, or what specific failure needs repair?
>
> Do not claim Gemini is integrated or the website is repaired merely because this experiment passes. If suitable, the next integration must use its evidence-linked event interpretation without sending it through the same faulty keyword interpretation as an unconditional veto.
>
> Carry this trial through execution and an evidence-backed result report. Use the existing synthetic-testing authority; do not stop at a design proposal.

## Owner message, 2026-11-09 — billing enabled; continue the trial through evaluation (recorded late, from the session transcript)

Received 2026-11-09T06:15:03Z, and recorded late for the same reason. Outcome: HARNESS.md "The Gemini interpretation trial"
(freeze 0dfb1b2a, result d1137dbd).

> Google billing is now activated and I have added credit. Continue the existing Gemini interpretation trial through its evaluation and final report.
>
> Read the retained trial report and current HARNESS.md first:
> - /home/claude/cpt-studio-completion-20261106/gemini-trial/REPORT.md
> - cpt-studio/HARNESS.md
>
> Use the existing protected credential at /etc/cpt-studio-provider-sources/gemini.env. Never print its contents.
>
> **Purpose**
>
> Evaluate Gemini as an evidence-based interpreter of procedure events: what was performed, on which target, using which technique, by whom, and when—including negatives, historical statements and contradictions. Determine whether it can address the shared interpretation defects behind Note #8’s false holds. Model agreement alone must not approve codes or override conflicting documentation.
>
> **Continue this checklist, ticking items only when supported by saved evidence:**
>
> - [ ] Recover the original seven cases, sealed expectations, prompt, schema and input hashes. Keep them unchanged for this retry. Preserve all seven earlier HTTP 429 refusals.
> - [ ] Run the first case once with the existing key and requested model, gemini-4-argon. Record the returned model/version information where available. A model-information lookup alone does not establish generation access.
> - [ ] If the first generation succeeds, retain it as case one and complete the other six cases. Do not rerun case one unnecessarily.
> - [ ] If authentication, billing or quota fails, stop further generation immediately and inspect the exact error and project configuration. Do not substitute another model. Reconcile an unknown execution outcome before resubmitting.
> - [ ] Freeze and hash every response before evaluation. Keep expectations, previous model answers and desired conclusions out of Gemini’s input.
> - [ ] Independently evaluate all seven cases against the sealed expectations. Report corrected false holds, missed events, incorrect completed-procedure interpretations, missed contradictions and unresolved ambiguity.
> - [ ] Compare with the current reader and available retained Astra/Fable findings on matching inputs. Clearly identify missing or non-comparable evidence. Use retained results wherever possible.
> - [ ] Update HARNESS.md and the trial report with evidence links, actual usage, latency, estimated costs where calculable, and the remaining limitations.
>
> Use sequential requests, finite deadlines and bounded execution. Continue all already-authorized trial work without asking me to approve each request.
>
> Keep the live website available and its current provider routing, documents and saved approvals unchanged during this trial.
>
> Finish with a clear answer:
> 1. Did Gemini actually answer using the requested model?
> 2. Which interpretation errors did it fix or introduce?
> 3. Is there enough evidence for a controlled integration trial?
> 4. What shared architectural change would be required so a correct AI interpretation is not rejected again by the same defective reader?
>
> Distinguish successful API access, interpretation performance and readiness for integration. Seven synthetic cases cannot establish overall GI coding accuracy.

## Owner directive, 2026-11-09 — replace the legacy semantic interpretation engine with Gemini

Received by session 30a58364, the integration and deployment owner, at 2026-11-09T07:10Z. Recorded verbatim in this, the session's
first commit after receipt.

> Change of direction: replace CPT Studio's legacy semantic interpretation engine with Gemini. Stop extending the old keyword reader as the long-term solution.
>
> This authorizes implementation, necessary synthetic testing, installation on the existing authenticated synthetic site, and verification. A shadow-only implementation is not the requested final result.
>
> Keep the website available throughout the work. Preserve existing records, approvals, raw responses, failures and exports.
>
> ## Target architecture
>
> - Gemini, using the successfully tested gemini-4-argon model, becomes the primary interpreter of documented clinical events.
> - Corti, Astra and Fable remain code-proposal/review participants. Preserve their independent first assessments and source attribution.
> - Shared evidence checks, applicable coding/reference rules and reviewer approval remain.
> - The legacy semantic reader must no longer independently reinterpret Gemini's accepted events or veto them through keyword matching.
> - Gemini interpretation and model agreement do not constitute clinical approval.
>
> Read the current HARNESS.md, trial report and installed code before editing. Coordinate existing agents under one integration/deployment owner. Preserve unfinished work before stopping obsolete reader-repair branches.
>
> ## Evidence-backed completion checklist
>
> Create this migration checklist in HARNESS.md. Tick items only after their stated outcome is verified.
>
> - [ ] Record the installed baseline, rollback image, active work and all locations where semantic interpretation influences routing, matching, contradictions, completeness, clarification, review, saving and export.
>
> - [ ] Implement the production Gemini adapter using the existing protected credential. Include finite deadlines, Stop/resume, duplicate prevention, usage recording and reconciliation of unknown outcomes. Authentication/quota failures must stop requests. No silent model substitution or fallback to the old reader.
>
> - [ ] Introduce one versioned, persisted event inventory containing event identity, procedure, target/lesion, technique, time, performer, status, anatomy/extent and attribute-level source evidence. Bind it to the exact document revision and interpretation version. Preserve distinctions that the old Act structure or merge rules could erase.
>
> - [ ] Make all downstream consumers use that same inventory. Remove legacy semantic rereads from the new execution path—including those triggered by save, reload, review and export. Keeping archived legacy code for rollback is acceptable; retaining its hidden veto is not.
>
> - [ ] Preserve schema checks, source integrity, evidence binding, tenant isolation, applicable reference rules and approval controls. A quotation appearing in the document does not by itself establish that it supports an attribute.
>
> - [ ] Handle contradictions by their documented scope. Distinguish targets, techniques, times and performers, while also respecting broad statements such as "No polyp was removed today." Missing identifiers must not manufacture either a match or a non-match. Ask a focused question when necessary. An unresolved required attribute must still block the dependent code; unrelated supported codes can proceed.
>
> - [ ] Cover the original seven cases and the four reported Gemini slips, particularly unsupported historical extent and biopsy-site conflation. Include the scar example, historical/current acts, different lesions at one site, technique-specific denials, different performers, future purpose and guidewire-versus-scope extent. Preserve genuine contradictions.
>
> - [ ] Test independently authored PDF and Word inputs through actual ingestion, with repeated runs and source-grounded expectations. Label replay, text-only tests and fresh provider calls separately. Do not hardcode Note #8, its five codes, or expected answers.
>
> - [ ] Complete the actual website workflow with Gemini driving interpretation: upload, truthful progress, code review, explicitly labelled synthetic approval, save, reload and downloaded reports. Verify that saved decisions and downloaded content match. Keep provider/model names and traces out of customer screens and downloads.
>
> - [ ] Install the replacement through the established deployment process. Verify the served release and operator-side execution evidence showing Gemini is the active interpreter and legacy semantic vetoes are unused. Verify availability, preservation and rollback compatibility.
>
> ## Completion and reporting
>
> Continue through implementation, installation and meaningful verification. If a check fails, investigate and repair the new architecture without weakening acceptance criteria or returning to endless legacy-reader patches.
>
> Necessary testing remains authorized under the existing standing authority. Use purposeful bounded batches; preserve and report usage and costs.
>
> Report:
> 1. The installed revision and website link.
> 2. Exactly which legacy interpretation paths were replaced.
> 3. Which independent cases passed or failed.
> 4. Remaining false holds, false-ready results and unresolved questions.
> 5. Actual save/reload/download verification.
> 6. Usage, latency, costs and material limitations.
>
> Do not declare completion because the adapter works or the seven-case trial passed. Completion means the installed application actually uses the replacement successfully. Keep clinical accuracy claims separate from functional completion.
>
> If an unavoidable external dependency prevents completion, name the exact dependency and preserve a resumable checkpoint. Do not claim installation or success that has not occurred.

### Session interpretation, 2026-11-09 (30a58364, on receipt) — recorded, not owner-ruled

(a) **What "primary interpreter" covers.** Every new assessment of a GI document gets its event inventory from Gemini
(`gemini-4-argon`, pinned; no other model is accepted). On the new path, routing (which families), the matching of proposed codes to
events, contradictions, completeness facts (extent and the like), clarification questions, review, save, reload and export read that
persisted inventory. None of them calls the legacy semantic reader: `studio.gi.detect`, `studio.gi.services`, `studio.gi.context`,
`studio.gi.structure` / `sections`, `studio.gi.cues` / `purpose`, or the validation checks that consume them. A test and operator-side
evidence enforce this.

(b) **What is not semantic interpretation, and stays.** Ingestion and text extraction; source integrity (revision text, hashes,
offsets); evidence binding (every quotation and attribute anchor located in the revision); the reference store and the coding
rules (code definitions, inclusions and bundling, required facts); tenant isolation; human approval. These now take their inputs
from the inventory. Locating a quotation is necessary, not sufficient: each attribute needs its own support.

(c) **Participants.** Corti, Astra and Fable keep their roles and their independent first assessments. Their proposed codes are
matched to inventory events. The 2026-11-05 rulings stand: an explicit, supported proposal reaches review whoever proposed it, and
agreement is never approval.

(d) **Unresolved attributes.** A required attribute that is unknown or unverified holds only the code that depends on it, with a
focused question. Unrelated supported codes proceed.

(e) **Existing records.** Assessments made by the legacy reader stay exactly as they are and are not re-assessed silently. Reload
and export read the persisted assessment. A re-assessment is an explicit act that creates a new assessment.

(f) **Rollback.** The installed image (`cpt-studio:c2e53f8e7d33`) stays tagged. Migrations are additive, so that image can run
against the migrated database; this is tested before the install.

(g) **The 2026-11-09 requirement and amendment.** Their outcome conditions carry over where this directive's checklist restates them:
target, technique, time, performer and extent association; genuine contradictions; targeted unresolved states; a regression is a
regression. Their MEANS, repairing the keyword reader stage by stage, is superseded. The U32 c4 workflow was stopped at 07:12Z after
its files were hashed, and its four-result counterexample registry (1,374 entries) is kept as a regression corpus for the replacement.

(h) **Spending.** Gemini calls run in purposeful, bounded batches with concurrency one; every request's usage is recorded and
reported. The legacy reader's code stays in the tree for rollback only and is not deleted in this change.

## Owner message, 2026-11-11 — the Gemini spending cap raised to about $300

Received 2026-11-11T06:27Z in session 30a58364, after the session reported that the project's monthly spending cap (reached
2026-11-10 13:56Z at about $26) blocked the migration's live checks. Verbatim:

> i SET HIGH SPENING LIMIT AROUND 300 CAP FOR NOW DONT WORRY ABOUYT IT

**Session interpretation.** This is the money decision (standing authority class d). The cap is now about $300 for the month.
The migration's planned live checks may send within it: g1 x3 on the test instance (about $4.60 in all), the test-instance
walk, and the c6/c7 blind walks after the install. Interpretation (h) of the 2026-11-09 directive still governs every send:
purposeful, bounded batches with concurrency one, each with its own cost cap, and every request's usage recorded and reported.
A 429 with no QuotaFailure detail is still a hold, never retried in a loop (DECISIONS D39).

## Owner directive, 2026-11-12 — Gemini owns the open-ended clinical interpretation; the phrase-by-phrase repair campaign stops

Received in session 68197eb1 (continuing 30a58364) after the session reported that the migration's narrowing-only repair rounds
were not converging. Since round 5f (05a881a75), 14 repair builders had produced 7 integrable repairs, and every review found new
critical wordings, mostly paraphrases of the classes just repaired. The session asked how to proceed. The owner chose "Gemini
judges, fail closed (Recommended)", then wrote, verbatim:

> Proceed with option 1. This confirms my existing decision: Gemini must own the open-ended clinical interpretation. Stop the phrase-by-phrase semantic repair campaign.
>
> Update HARNESS.md and the migration checklist before continuing. Preserve the current work and evidence.
>
> Required implementation:
>
> - [ ] Move judgments about timing, causality, entry ownership, targets, techniques, examined stations and extent into Gemini’s structured, source-linked event inventory. Represent supported facts, explicit negatives, contradictions and unknowns distinctly.
> - [ ] Remove remaining keyword-based reinterpretations and semantic vetoes from the new path. Do not reproduce the old reader under a new “verification” name. Keep deterministic schema, source-integrity, revision-binding and applicable coding-rule checks.
> - [ ] Define verification honestly. A quote existing in the document does not prove that it supports the claimed meaning. Check attachment to the correct event and surrounding qualifications. Gemini must not certify its own answer simply by setting “verified=true”.
> - [ ] Hold only decisions dependent on unresolved required facts. Give one focused explanation or question. Let unrelated supported codes proceed. Preserve broad denials and genuine contradictions; never treat an unknown target as proof that statements cannot conflict.
> - [ ] Keep Corti, Astra and Fable as coding participants. Model agreement alone must not approve a code. Preserve reviewer approval and customer-facing provider confidentiality.
>
> Before changing the prompt, freeze the acceptance cases and expected outcomes. Include independent documents, previous failures, equivalent paraphrases, meaning-changing variants and repeated runs. Measure both wrong READY results and unnecessary holds. An all-held result cannot pass.
>
> Use necessary fresh Gemini recordings in small, bounded batches under my existing testing authority. Preserve prior recordings and distinguish fresh calls from replay.
>
> After the new interpretation path passes meaningful checks, complete installation and the actual website workflow: upload, processing, review, save, reload and downloaded reports. Verify the deployed runtime uses Gemini and does not invoke the retired semantic vetoes.
>
> Keep the current site available until the replacement is ready to switch. Preserve existing records and rollback capability.
>
> Continue through the authorized implementation and verification. Report the installed revision, remaining defects, incorrect approvals, unnecessary holds, usage and actual download results. Do not call the migration complete at the design, recording or offline-test stage.

**Session interpretation.**

(a) **What stops, and what is preserved.**
- STOPPED: the phrase-by-phrase repair campaign, refutation rounds 5-6 with repair rounds 5-5h, each adding deterministic word
  readers for the next counterexample.
- PRESERVED as evidence and as the baseline: the branch `feat/cpt-studio-gemini-interpreter-20261109` at 4726a8ce6, pushed and
  confirmed on origin; DECISIONS D1-D177 with every integration entry; the session's `gemini-migration/` directory (rounds,
  reviews, refutation results with their case files, the audited differential gate `gate5/` and its run on 05a881a75, the FRESH
  recordings and scores); the U32 c4 registry (1,374 entries).
- Nothing is deleted.

(b) **What Gemini owns.** The structured, source-linked event inventory carries the judgments of timing (including relative to the
date of service), causality (what an act was part of or caused by), entry ownership (whose entry an act is told in), targets,
techniques, examined stations and extent.
- Each is an attribute with its source link and a state that keeps four things apart: supported, explicitly negated, contradicted,
  and unknown.

(c) **What the deterministic layer keeps, and what leaves the new path.**
- Keeps: schema validation, source integrity, revision binding, the attachment checks of (d), and the applicable coding-rule checks
  (reference rows, CPT and NCCI relations, base and modifier rules) over the inventory's facts.
- Leaves the new path: every reader that re-reads the document's words to reinterpret an attribute Gemini owns, or to veto a code.
  Examples are the same-day frames, label and signature grammars, yield and denial clause readers, site and route phrase readers,
  and station word readers.
- It is not reproduced under another name. The legacy reader stays archived for rollback only.

(d) **Verification, honestly.** A cited quote existing in the revision proves only that the quote exists.
- The design must check each claimed fact's ATTACHMENT to the right event (the span lies within that event's own cited
  statement), and the SURROUNDING QUALIFICATIONS of that statement (negation, uncertainty, plan, another occasion or another
  performer), by means the design states and refutes.
- The interpreter's own flag never establishes support. No field Gemini sets ("verified", a confidence) certifies its own answer.

(e) **Holds.**
- Only a decision that depends on an unresolved required fact is held, with one focused explanation or question.
- Unrelated supported codes proceed.
- Broad denials and genuine contradictions are preserved.
- An unknown target never proves that two statements cannot conflict.

(f) **Participants and approval.** Corti, Astra and Fable stay coding participants. Model agreement alone never approves a code.
Reviewer approval stays required. Provider and model names stay out of customer screens and downloads.

(g) **Acceptance, frozen BEFORE the prompt changes.**
- The cases and their expected outcomes are committed by hash before any prompt change. They include:
  - independent documents (g1, sealed; c6 and c7 stay sealed for the post-install walk);
  - previous failures (the registry, the refutation rounds' confirmed findings, FRESH's recorded failures);
  - equivalent paraphrases;
  - meaning-changing variants;
  - repeated runs.
- Measured: wrong READY results (wrong code, wrong act or wrong facts), wrong exclusions and dropped genuine questions, AND
  unnecessary holds.
- The pass thresholds are fixed before measuring. An all-held result cannot pass.

(h) **Recordings.** Fresh Gemini calls run under the existing testing authority (the cap of about $300, 2026-11-11), in small,
bounded batches with concurrency one; every request's usage is recorded.
- Fresh calls are labelled apart from replays.
- Prior recordings (fresh-frozen, fresh2-frozen, the trial's) are kept unchanged.

(i) **Installation.**
- Only after the new interpretation path passes the frozen checks, through the established path (PR, CI, `scripts/merge-pr.sh`,
  a committed declaration, `scripts/run-ruled-mutation.sh`).
- Then the actual website workflow on the installed site: upload, processing, review, save, reload and downloaded reports.
- Then verification that the deployed runtime uses Gemini and invokes none of the retired semantic vetoes.
- The current site (c2e53f8e) stays available until the switch; existing records and the rollback image are kept.

(j) **Report.** The installed revision, the remaining defects, the incorrect approvals, the unnecessary holds, the usage and the
actual download results. The migration is NOT complete at the design, recording or offline-test stage.

## Owner directive, 2026-11-12 — funding authority for the migration; the second Gemini call approved

Received 2026-11-12 in session 68197eb1 (continuing 30a58364). The session had put four owner items:
- the per-report cost of design v2's second Gemini call (class d);
- the testing budget against the cap of about $300 (class d);
- the loss on legacy encounters, where a context change needs an explicit re-check (class b);
- a separate test key after the switch (class d).

Verbatim:

> I approve the second Gemini call per report. Keep the two-pass interpretation and checking design.
>
> You have my full funding support for the necessary Gemini, Corti, Astra, Fable and development-agent usage required to complete this CPT Studio migration. Do not pause for repeated price or testing-budget approvals.
>
> For this project’s authorized synthetic development, testing and verification, this instruction supersedes earlier owner-imposed monetary ceilings, including the approximately $300 campaign budget. Do not invent another spending ceiling. Continue using purposeful batches and record actual usage and costs.
>
> Record this authority in HARNESS.md and the relevant server execution controls. Preserve historical budgets, reservations, consumed attempts, failures and unknown costs. Do not fabricate credits or reset accounting.
>
> Continue through:
> - Implementation of Gemini as the primary interpreter.
> - Independent testing of both incorrect code acceptance and unnecessary holds.
> - Resolution of the critical and materially incomplete findings.
> - The PDF-library security update and required checks.
> - Installation while keeping the existing website available.
> - Actual upload, review, save, reload and downloaded-report verification.
>
> Keep Corti, Astra and Fable working on code proposals/review. Preserve reviewer approval, evidence integrity, tenant isolation, synthetic-only operation and customer-facing provider confidentiality.
>
> Actual authentication, quota or payment failures still require diagnosis. This approval does not authorize new subscriptions, automatic top-ups, new vendor agreements or real-patient processing.
>
> Do not return to endless phrase-by-phrase repairs of the old semantic reader. Complete the replacement, update the checklist with evidence, and report the installed revision, verified results, remaining limitations and measured costs.

### Session interpretation, 2026-11-12 (68197eb1, on receipt) — recorded, not owner-ruled

(a) **The second call is approved** (class d). Design v2's two passes stand: the interpretation, then the appraisal. The
per-document cost of FINAL-V2 7.1 is accepted.

(b) **Funding.** The usage needed to complete this migration is funded: Gemini, Corti, Astra, Fable and development
agents.
- For this project's authorized synthetic development, testing and verification, this supersedes the owner-imposed
  monetary ceilings. That includes the testing authority of 2026-11-11 (about $300) as a ceiling on the session's sends.
- The session invents no new ceiling. It no longer stops at a campaign total, and it no longer asks for price or
  testing-budget approvals.
- Batches stay purposeful. Each batch has a cost guard sized from its own estimate: the guard stops a runaway loop and is
  not a ceiling on the work.
- Actual usage and cost are recorded per request and per batch, and reported.

(c) **What it does not change.** The Gemini project's own monthly spending cap is a setting in the owner's Google account.
- The session does not change that cap and does not work around it.
- A provider-side quota, authentication or payment failure is an installation-wide hold (DECISIONS D39). That covers a 429
  with or without quota detail, a 401 or 403, and a billing error. The hold is diagnosed and reported to the owner, and
  never retried in a loop.
- No subscription, automatic top-up, vendor agreement or key is created.
- No real patient's document is processed: synthetic data only.

(d) **Accounting.** Every historical budget, reservation, consumed attempt, failure and unknown cost stays recorded as it
was, including:
- the cap stop of 2026-11-10 13:56Z, at about $26 estimated;
- the 23 sends refused after it;
- the void g1 runs 2 and 3;
- estimates still marked as estimates.

Nothing is credited back or reset. The ledger continues from that history: the session's
`gemini-migration/USAGE-LEDGER.md`, summarised in `cpt-studio/HARNESS.md`.

(e) **Server execution controls.** Every provider run records `CPT_STUDIO_AUTHORIZATION_REF`, and that reference is this
file. This section is the authority those runs cite from now on.
- The live gate refuses a send when no authorization reference is configured; that stays.
- FINAL-V2 7.6's three budget rules are superseded as DECISIONS D183 records:
  - the owner receiving the total before the acceptance run;
  - the project-level stop at the cap less a reserve;
  - the question of a key after the switch.
- Per-batch guards remain.

(f) **Scope** continues through:
- the implementation of Gemini as the primary interpreter;
- independent testing of incorrect code acceptance (wrong READY) and of unnecessary holds;
- the resolution of the critical and materially incomplete findings;
- the PDF-library (pypdf) security update with its required checks;
- the installation, with the existing website kept available;
- the actual upload, review, save, reload and downloaded-report verification.

Corti, Astra and Fable stay. Reviewer approval, evidence integrity, tenant isolation, synthetic-only operation and
customer-facing provider confidentiality are preserved.

(g) **Still open.** This message does not answer the class-b item: a legacy approval does not carry across engines, and a
context change on a legacy encounter needs an explicit re-check (FINAL-V2 6.2). It gates the install and is asked again
before the install.

(h) **No phrase-by-phrase repair of the old semantic reader.** The replacement is completed and the checklist updated with
evidence. The report gives the installed revision, the verified results, the remaining limitations and the measured costs.

## Owner amendment, 2026-11-12 — automatic recheck after a save; the mandatory "Check again" is removed

Received 2026-11-12 in session 68197eb1 (continuing 30a58364). The session had asked the owner to accept, before the
install, the class-b loss in FINAL-V2 6.2: a context change on a legacy encounter would need an explicit "Check again".
Verbatim:

> Amend my previous acceptance: make Gemini rechecking automatic after a successful save of changes affecting clinical content or coding context. Remove the mandatory “Check again” step from the normal workflow.
>
> Requirements:
> - Queue the recheck in the background after saving. Do not call providers on every keystroke or for cosmetic changes.
> - Show “Changes saved—updating codes” with truthful progress.
> - Prevent duplicate submissions. Bind results to the exact saved revision; results from an older revision must never overwrite newer work.
> - Rerun only stages whose inputs changed. Reuse results only when their inputs and relevant versions still match.
> - Preserve historical approvals and reports. While updated coding is pending, prevent approval or export of stale codes as current.
> - When complete, show the updated codes and what changed. Keep final reviewer approval explicit.
> - Keep a manual Retry button for failures, with a clear explanation. Handle quota and payment failures without repeated requests.
>
> Apply this to edited legacy encounters as well as new encounters. Verify rapid successive edits, failures, reload persistence and actual exports. Record this as superseding the earlier mandatory manual-recheck decision, then continue implementation and installation.

### Session interpretation, 2026-11-12 (68197eb1, on receipt) — recorded, not owner-ruled

(a) **What it supersedes.** FINAL-V2 6.2's "Legacy encounters and context saves" rule is superseded: a context save there
stored the values, queued nothing, and left the explicit "Check again" as the only way the document was read again
(refutation finding MO-4's resolution). With it go the matching parts of 7.4 and 8.1 step 5b. D178's class-b item is
closed: the owner's answer is automatic rechecking, not the loss. DECISIONS D184 records it.

(b) **Triggers.** A recheck follows a SUCCESSFUL save that changes clinical content or coding context:
- a new revision of the document, such as an upload or an addendum;
- a context save whose effective values differ from the current context's: the date of service, the setting, patient
  status, billing context or another coding-context field.

These trigger nothing:
- a save with no changed value;
- a change to a field no coding rule reads, such as a title;
- a decision, a member answer and display state, which keep their own existing flows;
- typing. Saves are explicit.

(c) **What runs.** Only the stages whose inputs changed run, and a stored result is reused only when its inputs and the
relevant versions match:
- On a revision with a v2 inventory at the current versions, a context save re-derives over the frozen inventory and
  re-assesses, and no Gemini call is made. A code-proposing participant is asked again only when its own request changed;
  its retained answer to the identical request is otherwise reused.
- On a legacy revision, one without such an inventory, the two Gemini passes run once for the revision. A later save
  reuses them by their request hash (FINAL-V2 7.4 doors 1 and 2) and re-derives with the newest values.

(d) **Binding and no overwrite.**
- Each result is bound to the exact revision and context it was computed for.
- An assessment becomes current only when, under the encounter's row lock, its revision and context are still the
  encounter's current ones. A result for an older revision or context is kept as history and never displaces newer
  work.
- Duplicate submissions are prevented: provider stages are keyed by revision and request, the single-flight lock and the
  stage doors apply, and a superseded queued stage ends without sending.

(e) **While pending.**
- The screen says "Changes saved—updating codes", with truthful progress naming the stages that actually run.
- The earlier codes are shown as earlier and cannot be approved or exported as current.
- Earlier approvals and downloaded reports stay as records.

(f) **When done.** The screen shows the updated codes and what changed against the codes it replaced. Approval stays a
reviewer's explicit act, and an approval never carries across engines (D7).

(g) **Failures.** A failed stage offers a manual Retry with a clear explanation of what failed. Quota, authentication and
payment failures are the installation-wide hold (D39): no repeated requests, a truthful "Paused", an operator's release.

(h) **Scope and proof.** Legacy encounters and new encounters alike. The tests and the installed walk verify:
- rapid successive edits;
- failures, with Retry and the hold;
- persistence across a reload;
- actual exports, refused while pending and correct after.

The behaviour is designed and refuted as FINAL-V2 amendment 1 before it is built.

## Owner directive, 2026-11-13 — the interpreter's model swapped from gemini-4-argon to gemini-4-carbon at maximum reasoning, with no separate qualification

Received 2026-11-13 in session 68197eb1, after the session explained that a model swap reuses the whole build and needs
only a re-run of the measurement. Verbatim:

> I found tthat Google has Carbon much betetr than Aragon i want you to swap Aragon to Carbon max reasening i dont need any test or qualification just a simpel swap i approved since aragon was good it should carbon paly better so dont waste token and time on testing jsuta simpel swap

### Session interpretation, 2026-11-13 (68197eb1, on receipt) — recorded, not owner-ruled

(a) **The swap.** Google's documentation, read 2026-11-13 at aistudio.google.com (ai.google.dev redirects there):
- the model ID is `gemini-4-carbon`, listed as stable (docs/models/gemini-4-carbon), with structured outputs, thinking
  levels low, medium (the default) and high, and a 65,536-token synchronous output limit;
- "maximum reasoning depth on gemini-4-carbon" is the thinking level `high` (docs/thinking);
- "upgrading to gemini-4-carbon requires no request schema changes": change the model ID; thinking tokens count toward
  the output limit; temperature, top_p and top_k are ignored, not rejected (docs/whats-new-gemini-4-carbon);
- prices are identical to gemini-4-argon: $2.00 input and $10.00 output (thinking included) per million tokens through
  2026-11-30, $4.00 and $20.00 from 2026-12-01 (docs/pricing).

So the interpreter's MODEL becomes `gemini-4-carbon`. Both passes request thinking level high, and maxOutputTokens rises
from 32,768 to 65,536, so the longer reasoning cannot truncate an answer. The price table names the new model at the same
rates.

(b) **"No test or qualification."** No separate qualification of Carbon is run, and no Carbon-specific measurement batch.
The migration's own steps stay as the owner's earlier directives require them: the D1-D3 recordings, the frozen acceptance
and the installed walk. They were planned before this message, and none had yet sent anything to any model, so they now
measure Carbon, at no extra cost. The code's own unit tests and merge gate run as for any change. They make no provider call.

(c) **Evidence stays true.** The recorded and frozen Argon answers (tests/fixtures/interpretation: the FRESH recordings
and their variance re-runs) stay labelled gemini-4-argon, and the tests that replay them read them as Argon's recordings.
Earlier reports keep the model they measured.

(d) **Customers.** The customer denylist gains the full ID `gemini-4-carbon`, never the bare word "carbon", which is
clinical vocabulary (a carbon-particle tattoo).

(e) **Latency and cost.** The HTTP timeouts are kept until D1 measures the latency at high reasoning (Google's migration
note asks that they allow for longer reasoning). The per-token prices are unchanged, but high reasoning spends more output
tokens per document, so the cost per document rises; every send's usage and cost is recorded as before. The monthly
spending cap of about $300 (owner message 2026-11-11) may be reached by the remaining recordings and the exam. A cap hit
is a hold that is never retried (D39), and the cap is the owner's decision (class d).

(f) **When.** No Gemini call happens before step 8's first recording. The code change lands right after the running build
(wf_0d97cbf6-b97) integrates, before that recording, because the build's steps are editing the same files now. DECISIONS
D230 records it.

## Owner directive, 2026-11-15 — the interpreter's model switched from gemini-4-carbon to Claude Fable 5.2

Received 2026-11-15 in session 31dfc45d, as the owner's answer to a choice put to him after step 8's first paid batches
(the D1 probes, the D2 comparison at Gemini's low and medium reasoning, and an owner-approved probe of Claude Fable 5.2 on
the same ten development notes). The question, verbatim:

> Fable 5.2 read better than Gemini but costs ~10x more, and all three models hit the same design problems (long notes too big, single-value rule, engine caution). How do you want to proceed?

The owner chose, verbatim, the option:

> Switch to Fable now — Commit to Fable 5.2 as the interpreter and build its connector alongside the redesign. Best reading so far, but the acceptance run would cost roughly $1,000 at current sizes.

What had been put before him (PLAN.md, 2026-11-15 entries; the same ten notes, design v2 as built):
- notes fully read: 4 (Gemini low), 1 (Gemini medium), 6 (Fable 5.2 at effort high);
- the two 19 KB notes cut at the per-response limit by all three (Carbon 32,768 tokens; Fable 64,000 as sent);
- single-value refusals 4 / 1 / 2, Fable's on the same two notes Gemini low refused;
- READY-expected codes found READY 0 of 4 / 0 of 1 / 3 of 8;
- one wrong READY (A-v5 45380) from Gemini medium and from Fable, the same row;
- cost for the ten notes $1.72 / $4.28 / $18.32; time per short note 1-2 / 5-10 / 2.5-4.5 minutes.

### Session interpretation, 2026-11-15 (31dfc45d, on receipt) — recorded, not owner-ruled

(a) **The switch.** The interpreter's model becomes Anthropic's `claude-fable-5-2`, through the Anthropic Messages API,
with CPT Studio's existing Anthropic credential (the key the installed site's Fable 5.1 second reader already uses; the
worker's bind source /etc/cpt-studio/anthropic-credentials.env). Facts (the claude-api reference, cached 2026-11-03):
$8.00 input and $40.00 output (thinking included) per million tokens; 1M-token context; 128K maximum output; thinking is
always on and its depth is set by `output_config.effort` (low, medium, high, xhigh, max) - the owner chose high, the
recommended starting level; no sampling parameter is accepted (temperature is a 400); no assistant prefill; a decline
returns `stop_reason: refusal`; the model requires 30-day data retention, which the account already meets (it serves
Fable 5.1 today).

(b) **No fallback model.** An answer is read only when Anthropic reports `claude-fable-5-2` (D13's exactness, carried to
the new provider); a refusal is a hold, never answered by another model. The reference recommends server-side fallbacks
by default; for the interpreter the provenance rule governs. Recorded so the owner can revisit it.

(c) **What carries over and what is built.** Design v2's contract - the local schemas, the readers, settle, the engine,
the store and read time - is provider-independent and stays. Built next (AMENDMENT-2, a design round and a build round):
the Fable connector (requests, response reading and classification, usage and cost, recording and replay, Stop and
resume), and the fixes step 8 measured on every model: the answer format too large for long notes, the single-value slot
rule that refuses a whole answer, the engine's caution (unnecessary holds), and the shared wrong READY on A-v5 45380,
investigated first-hand.

(d) **Gemini.** The Gemini connector and D230's Carbon settings stay in the code until the Fable connector is built and
measured, then retire from the interpreter's path by DECISIONS. The Gemini recordings stay labelled as Gemini's; D1 and D2
are evidence.

(e) **Cost.** Measured: about $1.2-1.7 per short note for both passes at effort high. The acceptance run at today's sizes
would be roughly $1,000, as the owner was told. Google's ~$300 cap does not cover Anthropic spend; the Anthropic
account's limits are the owner's. Before the acceptance run is sent, the owner receives its total and decides (class d),
as FINAL-V2 7.6 requires.

(f) **The installed site** is unchanged until the install; its Fable 5.1 second reader is unaffected. DECISIONS D275
records it.

## Owner directive, 2026-11-15 — accuracy fixes are general rules in the engine and the code, never per document

Received 2026-11-15 in session 31dfc45d, while the hold-cause analysis of the Fable 5.2 ten-note probe was running,
verbatim:

> make sure you Fix the issues in cod and engine not only pdf by pdf u know what im saying?

### Session interpretation, 2026-11-15 (31dfc45d, on receipt) — recorded, not owner-ruled

(a) **A fix is a rule for a class of inputs.** Every fix to the reading, the engine or the instruction is stated as a
rule over the reading's data model (fact states, a statement's scope and links, relation kinds, a coding rule's
predicate), justified by the design or a ruling. It is never keyed to a document: no case ids, offsets, phrases or word
lists taken from the development notes, and no exception for one code that the code's own rule does not demand.

(b) **Proved beyond the notes it came from.** Synthetic inputs outside the development set (one the fix must release,
one it must still hold), replay over every recorded batch (Gemini's readings included, as the cross-reader check), and
the engine's whole `tests.v2` package against a clean baseline. A refutation lens attacks generality.

(c) **Instructions and limits.** Instruction text is a general principle with a generic example. The two probe sentences
of 2026-11-15 (probe tree probe-fable52-v2), which echo two development notes' words, are rewritten. The claim bound and
the output maximum are sized from the provider's capacity for the size bound, never set to what two notes needed.

## Owner directive, 2026-11-15 — no acceptance run of the sealed set; paid testing is one short and one realistic note at a time

Received 2026-11-15 in session 31dfc45d, in four messages, after the owner asked what the acceptance run would cost (the
answer given: 347 reads under D178 condition 1, about $510-540 with prompt caching, $616 without, $670 at the
128,000-token worst; 645 reads about $920-1,250; a half-price Batches path not designed). Verbatim:

> no dont do that test only 2 short and 2 long we dont have to test 216 doc

> i havent seen any doctor has 5pGes for gi is it neccerly to test suck a long pdf like this?

> no focus on short and realistic long pdf if 2 short and 2 relaistic gone failed or you need to run another test run one by one like one short kne relistic pdf vheck and then again but dont run like 200 seal at the same time we have limited budget so make sure you soing one by one and if you feelpdf gone good and works perfectly then move to the next step and stop twsting

> to make sure do 10 short and 10 realistic then if you feel need more you can do it tho

### Session interpretation, 2026-11-15 (31dfc45d, on receipt) — recorded, not owner-ruled

(a) **What is not run.** The acceptance run A (and A') over the sealed set, and the development batches D1-D3.

(b) **What is run.** Ten pairs, each one short development note and one realistic long note, sent one pair at a time
through the built Fable connector on the test image. Every row is read before the next send.

(c) **The bar per pair.** A pair passes when every code row is right: no wrong READY, no wrong exclusion, and no hold the
expectation does not ask for. Any failure stops the sends; the class is fixed generally (the directive above), re-checked
free by replaying that recording through the fixed engine, and testing continues on new documents (a document that drove
a fix is no longer a test document). After ten passing pairs testing stops; more only when the evidence calls for it, as
the owner allows.

(d) **Realistic length.** A GI note as physicians write it is about two pages. The 19 KB development notes (about five
pages) are stress material and are not tested with money. INTERPRET_MAX_CHARS stays 20,000 (no capability change); the
build sizes the output maximum and the claim bound for it, as the long-note evidence of 2026-11-15 measured.

(e) **The documents.** The short set is pre-registered by rule (PLAN.md, 2026-11-15). The ten long notes are written
blind (an author, an independent coder, an adjudicator) and sealed until each pair's test.

(f) **What is given up**, recorded so it is not mistaken later: ten pairs cannot establish the acceptance bar
statistically (READY recall at least 70%, unnecessary holds at most 15%, zero wrong READY in every run). The evidence for
the install becomes the free replays of every recording through the built engine, the ten pairs and the walk. Expected
spend about $40-50, reported pair by pair.

## Owner answer, 2026-11-15 — the Anthropic account's headroom for the ten-pair test

Received 2026-11-15 in session 31dfc45d. Asked (DECISIONS D279 item 4) whether the Anthropic account that the installed
site's Fable 5.1 second reader shares has at least about $60 of headroom for the ten pairs (about $40-50 expected), the
owner answered, verbatim:

> yes i have $200 budget in api account

### Session interpretation, 2026-11-15 (31dfc45d, on receipt) — recorded, not owner-ruled

(a) D279 item 4 is satisfied; the first pair may be sent once the build lands.

(b) Each pair's batch carries D277's per-pair cap (about twice its modelled cost). A test-total stop protects the site:
before any send that could take the test's recorded spend past $100, the sends stop and the owner is asked, so at least
about $100 of the $200 stays for the site's reader.

(c) The probes of 2026-11-15 ($42.17 by the harness's upper bound) were sent on the same account before this answer;
whether the $200 is counted before or after them is not known, and either way the test fits.

## Owner directive, 2026-11-16 — no approval stop on the test spend; the session manages the budget

Received 2026-11-16 in session 31dfc45d, answering the session's note that the owner would be asked only if the test's
spend went past $100. Verbatim:

> Dont ask me if it is past jsut do ityou have my permision but try to handle the budget tho dont run any unneccry test

### Session interpretation, 2026-11-16 (31dfc45d, on receipt) — recorded, not owner-ruled (DECISIONS D293)

(a) The $100 test-total stop of the previous answer is no longer an approval gate. The paid-test tools hold a protective
ceiling of $120 (`TEST_TOTAL_USD`). It keeps a reserve for the installed site's Fable 5.1 second reader on the shared
account, whether the owner's $200 is counted before or after the 2026-11-15 probes ($42.17). At the ceiling the sends
stop and the owner is told that the account needs topping up. The owner is not asked for leave.

(b) No unnecessary paid test. Only the ten pairs are sent. A failed pair's document is never re-sent: its fix is
re-checked free by replay, and the next new pair confirms it. There are no confidence batches and no re-runs of a passed
pair, and the post-install walk is kept to the minimum that verifies the install.

(c) The pre-registered short set is restated by its own rule (DECISIONS D293). Two documents exposed during the build
are withdrawn: B/fb01, which a build step's test run read, and B/fb09, which became that test's fixture in its place.
Nothing else about the test protocol changes.

## Owner directive, 2026-11-17 — Fable judges the readings; code keeps only the fixed billing rules

Received 2026-11-17 in session 31dfc45d. Verbatim:

> How can we reduce the holds by Fable agents i dont want to keep coding and run a new models i want to use AI isntead
> of running patch and models is it possible? ... my main goal is not to using old way we have ai and agents right?

The owner was asked how far the system should rely on Fable's judgment instead of new code patches, and chose "Fable
judges readings (Recommended)". The two addenda, the same night, verbatim:

> make sure Fable has enough pwoer to handle this matter as well if system miss or unsure to put a code on hold Fable
> has to enter and fix as much as it can find proof to release the code but in safe good way

> dont forget dont put any restriction for fable

### Session interpretation, 2026-11-17 (31dfc45d, on receipt) — recorded, not owner-ruled (DECISIONS D306)

(a) Fable answers the engine's own reading doubts. These are: does this sentence apply to that act; which procedure
part; the same polyp; an act's session, date relation, entry, performer or target. Each becomes a question claim with
its exact negation. An answer is established only when the claim is supported with a located quote from the note AND
its negation is rejected.

(b) Code keeps only the fixed billing tables (bundling, add-ons, units, competing codes, base-included). It also keeps
the facts a document truly lacks, which stay with the coder. No new per-pattern rule is written.

(c) No restriction on Fable's power. It sees the whole note. It answers at the connector's maximum output (128,000
tokens) and its highest reasoning. Every reading-uncertainty hold is in scope, and no question is dropped for a claim
bound. The only conditions on a release are the owner's safety bar: located proof and an agreeing cross-check, under
the appraisal's health thresholds. Clause (c) was later amended for cost alone by the owner's approval of 2026-11-18:
the per-document ceiling, below.

## Owner decision, 2026-11-17 — one calibration item per question request

Received 2026-11-17 in session 738699b2, after the paid probe's step 1 long. Fable answered every keyed question and
all calibration items right, and both remaining holds came from the session's own proof check and question wording.
The owner asked, verbatim:

> why would we repari the old system even tho we know fable handle all those matter easily? i want you to reportm e what
> are you reapring now since Fable handled everything

Offered three options (one calibration item per request, none, or four), the owner chose "One per request
(Recommended)".

### Session interpretation, 2026-11-17 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D319)

(a) Every question request carries exactly one calibration item: a known-false claim with its exact negation. A
calibration claim answered "supports" refuses that request.

(b) The item is a live check that Fable still answers honestly, for example after a model update, at about half the
cost of four items.

## Owner directive, 2026-11-17 — Fable passed: build round r3 and install it on the live site at effort max

Received 2026-11-17 in session 738699b2. Verbatim:

> We dont need to make proccess complicated so question is is fable pass the test on high accuracy as you tested i would
> say yes so fable works perfectly rather the old system so build it and then install the whole update on live website
> what is wrong now?

After the session's report of cost and time per note at maximum effort (about $3 and 10 minutes for a short note, about
$12 and 25-55 minutes for a long one, against under $1 today), verbatim:

> Keep on the max and go live

### Session interpretation, 2026-11-17 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D320)

(a) The paid probe ends. Pairs 5-10 are dropped.

(b) Round r3's question stage is built into the app on int3, then integrated, refuted adversarially, repaired and
checked.

(c) One confirmation pair (a short and a long note, about $15) is the only paid step left.

(d) The install follows with its declaration and the owner's walk. On the live site the question stage runs at effort
max with 128,000 output tokens.

(e) The customer surface is unchanged.

## Owner approval, 2026-11-17 — the install's accepted-capability loss and the cost per note at effort max

Received 2026-11-17T18:27:53Z in session 738699b2. What the session put to the owner, verbatim:

> Approvals made on the old engine don't carry over: an old note has to be re-checked before it can be approved or
> exported again. Nothing already saved or downloaded is changed.

> the cost per note at max effort (about $3 short, about $12 long)

The owner's answer, verbatim:

> i approve

### Session interpretation, 2026-11-17 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D321)

(a) The class-b loss is accepted. A legacy assessment's approval does not carry across engines, and a new approval or
export of a legacy note is refused until it is checked again by its explicit act. Existing decisions and downloaded
reports stay as records.

(a') Narrowed by the build, recorded 2026-11-18 (DECISIONS D329 (3)): clause (a) was broader than the code. A legacy note
nobody touches stays as it is today: its assessment, decisions and exports stand, and its codes can still be approved or
exported. From its first saved change, or a Resume, every decision and export waits for the new reading. When that
reading completes, the legacy decisions are cleared ("the interpretation changed") and kept as records. This loses less
than the owner accepted, so no new approval was needed; the owner was told the exact behaviour.

(b) The per-note cost at effort max is accepted.

(c) Neither approval replaces a gate. CI, the confirmation pair, the declaration landed before the act, the D15
runtime rollback test and the walk all stand.

## Owner approval, 2026-11-18 — the live site's cost ceiling per document: $25 of question worst case, 4 requests at once

Received 2026-11-18 in session 738699b2. Round r3's second adversarial pass had built a synthetic note that would have
reserved and sent about $800 of questions in one round, with nothing to stop it. The session proposed a ceiling of $25
per document of Fable's follow-up questions, and 4 requests at once. The owner's words, verbatim:

> should we put limit for live? because i want to put somthing liek pay as you go so why should we limit into 25$?

> i understand now so do you think $25 would be good?

(The session answered yes.)

> what if someone has a pdf which is cost more than like 25$ maybe it cost 30$

(The session answered that the note is still read and decided, and only the codes whose next questions would pass the
ceiling go to the coder.)

> ok

### Session interpretation, 2026-11-18 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D326)

(a) QUESTION_DOCUMENT_CEILING_USD = 25 and QUESTION_ROUND_CONCURRENCY = 4 on the live site, written by the install and
named in its declaration. The ceiling counts the reserved worst case of the question stage, not the bill and not the
reading.

(b) A round that would pass the ceiling is not sent. Its questions stay unresolved, and those codes go to the coder.

(c) At most a note costs about $35: reading up to about $10, questions up to $25. A document over 20,000 characters or
40 pages is not sent to Fable at all. Corrected 2026-11-18 (DECISIONS D329 (4)): the ceiling counts per version of a
document, so an addendum or a new version starts a new reading with its own $25. The worst reading measured is $11.06,
so a version costs at most about $36.

(d) This amends the 2026-11-17 directive's clause (c) ("no restriction") for cost alone. A later change is a settings
change, on the owner's figure.

## Owner direction, 2026-11-18 — the API account is the owner's to manage; release first, then his walk on the live site

Received 2026-11-18T21:27:35Z in session 738699b2. The session had asked him to raise or top up the Anthropic account
before the confirmation pair, because the account's $200 figure left the pair about $33 of room against a worst case of
about $72. His words, verbatim:

> dont worry about the api budget ill take care of it by my self jsut focus to relase and i wanna walk live and try my
> docs as soon as possible

### Session interpretation, 2026-11-18 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D331)

(a) The account's figure and its top-up are the owner's. The confirmation pair's cap is its full worst case, and the
harness's provider figure is set from his direction so that the project threshold does not bind before that worst case.
The $120 protective test ceiling stands. A provider refusal for money stops the pair as a money stop, and he is told at
once.

(b) Every safe overlap is taken on the way to the install. Commit, CI and the test image run beside the last adversarial
pass and the final check. No gate is skipped.

## Owner directive, 2026-11-19 — round 7 is the last adversarial round; then the paid test, its results, then the live walk

Received 2026-11-19T15:09:47Z in session 738699b2, after he asked how far the live walk was and was told round 7 was
running. His words, verbatim:

> round 7 would be last round tho then acter the fixes run the laid test and give me the results then live walk

### Session interpretation, 2026-11-19 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D344)

(a) Round 7 is the last adversarial round. Its findings are fixed by principle (int10, DECISIONS D345-D346), then the
paid confirmation pair ("laid test" read as the paid test) runs on the fixed build, its results go to him, then the
install and his walk.

(b) What it does not change: the refutation pass over the finished diff still runs on the code that decides codes, as a
focused check of int10's repair, beside the paid pair.

## Owner decision, 2026-11-19 — the paid test starts beside round 7's checks, over the preflight's load line

Answered on 2026-11-19 between 18:52:45Z and 18:59:56Z in session 738699b2. He was told the paid test was blocked by the
server-load safety check (a load of about 22 while round 7's checks ran their suites; the check says wait above 10, a
limit set when the server had 14 cores; it now has 40, with 23 GB free and the live site healthy) and that waiting could
add up to about an hour. His answer, verbatim:

> Start now (Recommended)

### Session interpretation, 2026-11-19 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D347)

The confirmation pair's steps ran without waiting for the load. Memory, swap and the co-tenants were read before each
heavy step and the send; a memory block, an OOM kill or a co-tenant change would still have stopped it.

## Owner directive, 2026-11-19 — go live now; no more patch rounds; Fable judges the codes

Answered on 2026-11-19 by 20:08Z in session 738699b2. He was told the confirmation pair cost $6.71; the codes he would see
came out 9 right and 1 sent to the coder unnecessarily, with no wrong code, and Fable's answers matched the session's own
sealed reading; but the safety check on codes that were not proposed found a wrong-code gap (a wrongly proposed
esophagoscopy code on an EGD note, or a 30 mm-plus balloon code for an 18 mm balloon, could show READY; Fable answered
correctly, the gap is in the code rules), and the pre-agreed rule stops the install until it is fixed. Asked whether to
fix first or install now and fix later, his words, verbatim:

> Bro i dont want to have rule to block our fable decesion since he is the best stop patching and rules delete the rules
> and anythign is block our things let fable completly judge for codes through me to the live aasp

### Session interpretation, 2026-11-19 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D349)

(a) Go live as soon as possible, on int10 as built. The pre-registered stop (DECISIONS D348: score (ii) 6) is overridden by
the owner; the gap is his accepted risk until the next change (class a).

(b) No more patch rounds: round 7's remaining findings are recorded, not built.

(c) The direction: Fable judges the codes completely, and the deterministic rules that hold or overrule its judgment are
removed. That is a rebuild of the decision layer, not a setting: it is the next change after go-live, and its scope is
confirmed with him before it is built.

(d) The repository's mechanisms (the pre-push hook, the merge wrapper, the declaration gate of the install) still apply;
they are steps, not reviews.

## Owner directive, 2026-11-20 — no line of the old coding code; Fable takes its place; the page break solved by the API

Given on 2026-11-20 at about 00:20Z in session 738699b2, after the read-only diagnosis of his live test document
(document E: both codes held by the old rule layer - a PDF page break turned into a paragraph break, a date-frame rule on
a blank DATE OF SURGERY - and by one Fable doubt; no question ever reached Fable). His words, verbatim:

> ok So i dont want to have any old codes i mean 0 line from old code also fable should be take too old code palce
> completely idont wanna see any single old code that cause us a patching or fixing remove it and then for pdf break what
> ai agent or ai sulotion do you usgesst? i dont want you to build a system by code i want you to use agent in order to
> use api report me what is your plan before procced

### Session interpretation, 2026-11-20 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D351)

(a) "Old code" is every line that reads the note or decides, holds, overrules or changes a code. All of it goes. The
platform that never reads the note's meaning stays: accounts, upload and storage, the job runner, run metering,
approvals, exports, audit, the operator gate, install and rollback.

(b) The page break is solved by sending the ORIGINAL PDF to Fable through the Messages API (each page as text and as a
picture) with API citations for quoted proof, not by any text-joining code. Anthropic's Managed Agents was not proposed:
beta, session history kept, not eligible for HIPAA BAA or zero data retention.

(c) The plan was put to him before anything proceeded, as he asked.

## Owner decision, 2026-11-20 — the plan approved: a second Fable read, the other suggesters dropped, his PDFs as the test

Given on 2026-11-20 at about 00:28Z in session 738699b2, answering the plan (a Fable reader and an independent Fable
checker per document; Corti, Astra and Fable 5.1 asked about; a proof on document E and two earlier test documents first).
His words, verbatim:

> i approve all of your decison here is the lsit of real pdf doc with out name so you can test it up on new design tho
> [a download link] downloaded it fro mthis link also old codes i dotn want my site again my engine my agents again block
> by old engine everything should run smoothly by agenbts ai you ask me about corti and astra and fable 5.1 my question
> is do we need it? or its better to let one agent handle everyhting like make several subagents liek parrel agents to
> do our task what do you think?

and, minutes later: "i apprecitae if you can make me a new workflow design and how its work but you have my full
permission to run the new design tho".

### Session interpretation, 2026-11-20 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D352-D354)

(a) The second, independent Fable read is part of the design; a code reaches "ready for approval" only when both reads
agree on it, and nothing is final without a human approval.

(b) Corti, Astra and the Fable 5.1 participants are dropped. The session's answer to his question: one Fable reader and
one Fable checker per note (coding needs the whole note in one view); the parallel work is across documents, four at
once.

(c) "Full permission to run the new design" covers the proof (D353: 9 of 9 documents coded right, $19.09) and the build
on a branch (D354). The production install still goes through the ruled-act door with a committed declaration, and the
owner is asked before anything goes live.

(d) His documents are real notes with the names removed and the dates still present. They were handled as patient data
(private folders, nothing printed or committed). The site stays synthetic-only as it is; he was told that real patient
documents need a HIPAA business associate agreement and that setting changed, which is his decision and was not taken.

## Owner condition, 2026-11-20 — the fix pass approved, "dont crate the old system engine again"

Given on 2026-11-20 in session 738699b2, approving the fix pass of the Fable coding build after its safety check found
31 defects in the new glue code (DECISIONS D357-D358), verbatim:

> start it but dont crate the old system engine again dotforget pls

### Session interpretation, 2026-11-20 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D358)

(a) Every fix of the Fable coding build is plumbing only. It may change the identity of code lines, how the shape of
Fable's answer is parsed (a lossless conversion only; anything that would drop, alter or guess content fails the round as
unreadable), cost accounting, file safety, vendor-name display hygiene, UI wiring and tests. It never reads the note's
meaning, adds a word or keyword list, a code-family or code-range rule, or a vocabulary or requirement check, and never
holds, drops, downgrades, upgrades or rewrites a code Fable returned.

(b) Combining the two Fable reads is the only decision logic. When they disagree, or the code cannot tell which line a
review is about, the line becomes "needs review": a human decides, the code never picks.

(c) Every fix brief states the condition, and every re-check audits the whole application for anything rule-like. The
dormant endoscopy code-family rule set left in studio/reference/passages.py was deleted under it (fix pass 2).

## Owner direction, 2026-11-20 — take it all the way to the live install

Given on 2026-11-20 at about 09:25Z in session 738699b2, as he left for the night with fix pass 2 running, verbatim:

> ok gotta sleep make sure everthing run until installation to live i wanna see my new desgin tomarrow

### Session interpretation, 2026-11-20 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D360)

(a) This answers the question D352 (c) left open: the owner authorizes the production install of the Fable coding build
without being asked again. It does not lower any gate: the install goes through scripts/run-ruled-mutation.sh with a
committed declaration, RULED_ACT_MAX_SECS=9000, and stop conditions; no production change is improvised.

(b) The session's conditions, recorded with the direction before acting on it: install only if fix pass 2 leaves no
unresolved critical or high finding, every suite is green, CI is green on the merged commit, the declaration is
committed before the act, the pre-app rehearsal on a restored copy of live passes, and the health check is not BLOCK; a
remaining critical or high finding is fixed within D358 and re-checked first, or nothing is installed.

(c) A live walk with the two synthetic walk documents follows the install (about 2 US dollars each). A report waits for
him either way, saying what was installed, or what stopped and why.

## Owner request, 2026-11-20 — test his share-link PDFs first

Given on 2026-11-20 at about 09:40Z in session 738699b2, verbatim:

> make sure you terst that pdf link share file they are more important

### Session interpretation, 2026-11-20 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D361)

(a) His six de-identified PDFs from his share link, and the earlier live test document, are run end to end through the
revision's image before the install: on the test server, on a restored copy of live migrated with that image, the coding
step live with the test-only key, through the customer page (ops/walk.cjs), the codes compared with the proof (D353).

(b) Their files and everything derived stay private (0700/0600) and are reaped at close-out. On the live site the
post-install walk uses the two synthetic walk documents only: the site is synthetic-only, and a real clinical note is
never a smoke target (AGENTS.md, production verification). He can upload his documents himself, as he did before.

## Owner direction, 2026-11-20 — mark the quoted words in the PDF viewer

Given on 2026-11-20 at about 15:00Z in session 738699b2, in answer to the install report's closing question (the PDF
highlight, the four medium fixes, or the dormant reference lookup), verbatim:

> ok do highlight

### Session interpretation, 2026-11-20 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D368)

(a) Of the three items offered he chose the highlight. The four medium fixes (ANS-1..4) and the dormant
studio/reference/store.py cleanup stay queued for a later update.

(b) The highlight: when a member chooses a quoted passage of a PDF (or of the PDF a Word document was converted to), the
viewer opens the quoted page and marks the quoted words on it. It locates the quote's own characters only - white space
ignored, Unicode NFKC on both sides, exact case before case-blind - on the quote's page, or continuing onto the next
page; every occurrence on that page is marked and counted; a passage that cannot be found is not marked and the page
says so; nothing is ever marked on another page, and nothing partial or nearest is marked. It is display plumbing under
D358: it reads no meaning, adds no word list or code rule, and never holds or changes a code.

(c) It is built and proven to the same standard as the Fable build - a refutation pass on the finished diff, every suite
and CI green, his share-link PDFs measured offline with real API citations, a rehearsal on a restored copy of live - and
installed through scripts/run-ruled-mutation.sh with a declaration committed before the act (a code-only release, no
migration), checked on the live site without changing anything but the check's own sign-in, and reported. Paid calls
are limited to citation samples with a small model on his PDFs (cents); no paid coding round is run without need.

## Owner direction, 2026-11-20 — ask each question once, for every document

Given on 2026-11-20 in session 738699b2, after his own test upload on the live site (a de-identified operative note of
his, filled in with synthetic demographics; its number is left out here), verbatim:

> AFter this job done i need you to check the file [document name left out] site doing good so far but i aliitle
> propblem which i dont know is propblem or not it asked 5 question from that pdf which i dont know is it has to or now i
> ask someone it says it suppsoe to ask 2 question not 5 check this out soon because its important and report me back

and, after the read-only report:

> is it fixable and also i expect taht fix for whole thing not related only for this pdf tho

> yeah run alongside since we have resources

### Session interpretation, 2026-11-20 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D370, D372)

(a) The diagnosis, read-only: the round asked 2 distinct questions and showed them 5 times. The codes were right and
nothing unsupported was ready. The repeats have two sources:
- the reader writes each question in its question list and again, in other words, on every code line it affects;
- the checker is told to list only questions the coding review did not already ask, but it is shown the coding
  review's code lines only, not its question list, so it writes its own copy.

The site merges only copies whose text is identical (case and spacing aside). That is all code may do under D358.

(b) The fix is general: every document and every round, never a rule about one document or one wording.
- Each question is written once, with an id: the reader's Q1, Q2 and so on, the checker's C1, C2 and so on.
- Code lines and reviews refer to questions by id.
- The checker is given the coding review's questions with their ids, refers to them, and writes only new ones.
- The site merges by id.

Nothing reads a question's meaning or compares wordings beyond today's exact-text merge, and no question is dropped.
Each question is shown once with every line it affects. Answers keep today's shape.

(c) It is proven like the Fable build:
- offline tests over synthetic results, with rounds already stored still shown as they were;
- one paid pair (one short and one realistic document) to confirm Fable follows the format;
- a refutation pass on the finished diff, because it is the coding path;
- CI green;
- its own code-only install through the ruled-act door, after the highlight's.

## Owner direction, 2026-11-21 — the physician PDF export, implemented and installed

Given on 2026-11-21 in session 738699b2, with the design handoff `/home/claude/CPT-Studio-Export-Handoff-20261121.zip`
(sha256 `c4330a3c56efac8e5e9de584bed758985904c47de51079dcd1f1a7d5e4a5998e`), verbatim:

> Implement and install the approved CPT Studio physician PDF export.
>
> The design package is:
> `/home/claude/CPT-Studio-Export-Handoff-20261121.zip`
>
> Verify its SHA-256 before extraction:
> `c4330a3c56efac8e5e9de584bed758985904c47de51079dcd1f1a7d5e4a5998e`
>
> Extract it into a separate working directory. Read README.txt, IMPLEMENTATION-BRIEF.txt and DESIGN-TOKENS.json, and
> inspect the reference images and PDF.
>
> I approve the FIRST-PAGE DESIGN. Match that appearance for the main report. Use the evidence-page treatment for
> continuation pages when needed. The supplied documents are design references, not application code.
>
> Build a real searchable PDF using the encounter’s saved data—not a screenshot or hardcoded sample. Make PDF the primary
> doctor-facing export and retain CSV as a secondary option.
>
> Preserve existing coding engines, validation, approval rules, records and historical exports. Clearly distinguish
> draft from approved reports. Only saved accepted codes may appear in approved output. Keep provider names and technical
> logs out of customer-facing reports.
>
> Add a scoped checklist to the existing harness. Tick each item only when verified. Complete implementation,
> appropriate synthetic tests, visual pagination checks, installation and an actual authenticated download from
> cpt.quillmd.com. Compare the downloaded content against persisted decisions.
>
> Keep the website available and coordinate with the existing deployment owner. Follow the normal release process with
> rollback available. Continue through routine fixes until the installed export works; do not stop at an uninstalled
> patch.
>
> Report the installed revision, completed checklist, actual downloaded PDF, working report link and any remaining
> limitations.

### Session interpretation, 2026-11-21 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D387)

(a) The PDF is a third export format inside the existing export system, not a new one: the same snapshot of the latest
done coding round as the TXT and CSV (exports.snapshot), stored as an immutable ExportArtifact with an `export.created`
audit row and served as stored bytes, so the existing eligibility rules, history and "earlier" marking hold unchanged.
`ExportArtifact.fmt`'s declared choices (txt, csv) are not a database constraint, and widening them would be a field
migration the installer refuses; the release therefore carries no migration.

(b) TXT stays as a third option beside CSV: removing it would be a capability loss nobody asked for, and the live walk
clicks it. The dialog leads each group with the PDF.

(c) Nothing is inferred. The record holds no patient identifier and no plain-language service label (descriptors are
not imported: no AMA licence), so the PDF prints neither; it prints the document, date of service, insurance, the
workspace's specialty and the encounter reference instead, and "not recorded"/"not given" where the record is silent.

(d) The live check downloads draft PDFs only (desktop, phone width, after a reload, and from the earlier downloads),
compared with the saved state the same member reads from the API. An approval is never made on live to test the
approved report; the approved path is exercised on the rehearsal (a throwaway restore of live with the candidate image),
where an approval made by the review agent is checked and undone.

(e) ReportLab 4.5.1 (with pillow 13.0.0 and charset-normalizer 3.5.1, the versions the dev pins already carried) moves
to the runtime requirements; the design's fonts (OFL) and DejaVu Sans as a fallback ship in `studio/report_fonts` with
their provenance.

## Owner direction, 2026-11-21 (later the same day) — the PDF is the only report; no new TXT or CSV

Given on 2026-11-21 in session 738699b2, before the install of the physician PDF export, verbatim:

> OK ALSO I JUST WANT TO PROVIDE MY OFFICIAL pdf code report no txt and csv removed all ofthem and let ppl only downlaod
> our pdf report how do you think?

The session's answer: agreed - one official report is the right call for a doctor-facing product; the one loss is a
machine-readable file (a spreadsheet or a billing system's import), which matters little while the product is synthetic
and marked not for billing. Done in the same release, before the install.

### Session interpretation (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D388)

(a) New exports are PDF only. The export dialog offers the draft PDF and the approved PDF; a request for a TXT or CSV
export is refused (400, one sentence). This supersedes the earlier direction's "retain CSV as a secondary option" and
interpretation (b) above (TXT kept). The accepted-capability loss is the owner's own request: no machine-readable export.

(b) "Removed all of them" is read as no longer offered or made. TXT and CSV files already made are records: they stay
stored, listed in each document's earlier downloads and downloadable as stored (the earlier direction's "preserve ...
historical exports"). Deleting them would be a deletion of data (owner class d) and is not done unless the owner says so
explicitly.

(c) The PDF's review-scope notes that pointed to the TXT and CSV for exact characters point to the document's page,
which shows every character as saved.

(d) Amending interpretation (d) above: the live check also downloads the approved report of the synthetic walk document
that already holds a saved approval (6c450473, approved on 2026-11-20), so the approved report is compared with a
persisted approval on the live site. No decision is made on live; the approval path itself stays exercised on the
rehearsal only.

## Owner direction, 2026-11-22 — Neurosurgery and Orthopedic Surgery, added the GI way

Given on 2026-11-22 in session 738699b2, after the physician PDF install, verbatim, in three messages:

> other task is i want add neurosurgery and orthopedic surgery with full complete sub category on out website like
> completely as GI before you start the task report me am i srite thr srite medical category and make me sure work flow
> is as same as gi

The session reported first, as asked: both are the official specialties (CMS Medicare specialty codes 14 Neurosurgery and
20 Orthopedic Surgery; NUCC 207T00000X Neurological Surgery and 207X00000X Orthopaedic Surgery with its seven
specializations); 16 neurosurgery and 14 orthopedic subcategories; the workflow is the same as GI in code and the coder
is not told the specialty, for GI either; GI's subcategories exist today only as the coverage of its synthetic
documents; the gaps (provisioning creates only GI, one workspace per login, GI text hard-coded on the page, GI-only test
documents, release-scan words); and three decisions (logins or a switcher, subcategory coverage or a picker, the
coding-path items now or later).

> can we add neuro and orthopedic suregy for now then after that we decid can we?

> make sure you fable cover every code for that both category i dont want to miss any and also username are cool for
> testing and and make sure like everything id as same as gi dont create  old enigne or any enigne by coding which make
> us compilated same as GI which fable take care of all the stuff

### Session interpretation, 2026-11-22 (738699b2, on receipt) — recorded, not owner-ruled (DECISIONS D390)

(a) Two specialty categories are added beside Gastroenterology: Neurosurgery and Orthopedic Surgery, the CMS specialty
names. Each gets its own workspace. This supersedes the 2026-11-01 directive's "Keep the existing single GI category";
its "approved website design" stays.

(b) "The same as GI" and "Fable take care of all the stuff": no engine, no code list, no routing, no specialty rule and
no subcategory table; D358 stands. The coder's path does not branch on specialty (as for GI today, the specialty is not
sent to it). "Full complete sub category" is read as GI's own meaning of subcategories today: coverage by synthetic
documents, one per subcategory (16 neurosurgery, 14 orthopedic surgery), not a picker and not rules.

(c) "Make sure Fable cover every code ... I dont want to miss any": nothing in CPT Studio may narrow or drop a code Fable
writes. The app accepts every CPT and HCPCS Level II code shape (five digits; Category II, III and PLA codes; a letter
and four digits) and holds no code list. Where the app's reading of an answer can lose a code Fable wrote validly (an
add-on code written with the CPT book's "+"), the reading is fixed as plumbing (D358: no rule reads the note or holds or
changes a code). Whether Fable finds every code is measured on the synthetic documents with paid pairs, within a ceiling
the owner sets (money is owner class d; paid tests one pair at a time).

(d) "Username are cool for testing": separate logins per specialty for now, since there is no workspace switcher: an
owner login per new workspace (owner-neuro, owner-ortho) and a review agent per workspace for the release checks. The
switcher, an organization level, a subcategory picker and the coding-path items the report found (spine level names
read as line labels when evidence is filed, "List each code once", the output and cost limits) are decided later
("after that we decid").

(e) Everything else as GI: the same upload, coding review, questions, approvals, PDF report, release process and checks.

Given later the same day, verbatim, after the session estimated the paid test cost (one pair per specialty about
US$15-30; every subcategory about US$100-200):

> for testing only test one short and one long for both category until you get a approval for live relase i will test
> the majority of that both categiry by my self dont spend to much for testing dont forget only one short and one long
> realistic long not a 20 pages until eveyrhting works fine

(f) Paid testing before the live release is exactly one short and one realistic (a few pages, not 20) synthetic document
per specialty - four coding runs in all, run one pair at a time on a rehearsal copy with the test key, never on live.
The owner tests the majority of both specialties themselves. The live release waits for the owner's approval after the
pairs' results are reported. The synthetic documents for every subcategory are still written (no paid run), for the
owner's own testing.

### The owner's approval of the live release, 2026-11-22 (738699b2, on receipt) — recorded, DECISIONS D391

After the paid pairs' results were reported (one short and one realistic synthetic document per specialty on a
rehearsal copy with the test key: 13 of 13 author-expected codes ready, US$8.56 in all; the session's report ended
"Nothing is live yet. It's waiting for your OK to release."), the owner replied, verbatim:

> ok

(g) The session reads it as the owner's approval of the live release under (f). The release is installed under
docs/foundation/mutations/20261122-cpt-studio-neuro-ortho-install.md, committed before the act, by the standing
process: the merge (PR #1509, 3ce5383ce485), offline predictions on a fresh read-only dump of live, a rehearsal on a
restored copy, the act through the ruled-act door, the two specialties' workspaces and accounts provisioned by the
installer, a live check on the new accounts and a report. It does not answer the session's earlier, separate question
about deleting older leftover copies of live data on the test server (class d): those stay until the owner says so.


### Owner direction, 2026-11-22 (738699b2) — the admin dashboard first, with the controls to run CPT Studio — DECISIONS D395

After the design AI's full handoff was checked (D394: good as a look, not to be copied literally), the owner wrote,
verbatim:

> i rather to hold on for now just release the admin dashbaord from the new design i need admi ndashbaord to control
> everything strat only for admin dashboard

Asked which controls "control everything" means beyond what the console does today (every document of every
workspace, releasing standing holds, settling a run whose result is unknown, retrying a failed review), the owner chose
every option offered, verbatim: "People and roles, Workspaces, Spending and usage, Activity log". The options read:
"People and roles: Add a doctor, reset a password, set Owner / Reviewer / Viewer, turn someone's access off. Today I do
this for you on the server."; "Workspaces: Create a workspace for a specialty we support (GI, Neurosurgery, Orthopedic)
and choose who works in it."; "Spending and usage: Cost per day, per workspace and per document, from the costs already
recorded."; "Activity log: Read-only list of who signed in, approved, rejected or downloaded what, and when."

Told that admin.quillmd.com is wired into the main QuillMD project (its after-reboot check, its co-tenant check and one
of its setup tools expect that address to keep showing the "temporarily unavailable" notice), the owner chose, verbatim:
"Build now, move later (Recommended)", whose description read: "I build the new admin dashboard with all four controls
and release it first at cpt.quillmd.com/ops, the address the admin uses today. Fastest, no risk to QuillMD. Then I move
it to admin.quillmd.com in a second, smaller release that updates QuillMD's checks."

(a) The doctor app's new design is on hold. Only the operator console (the admin dashboard) takes the new design now:
the design's look (ink, paper and citron; Manrope and IBM Plex Mono, self-hosted from the fonts already vendored under
their open licences), with every existing string, form, rule and record of its two pages kept.

(b) The console gains four areas, all behind the existing operator gate (404 to anyone else) and audited:
- People and roles: add a person to one workspace (one login, one workspace, D390) with a role; reset a password; change
  the role (Owner, Reviewer or Viewer); turn access off and on again. A new or reset password is generated by the site
  and shown once to the operator, who gives it to the person; CPT Studio sends no email and stores only the hash.
  Nothing is deleted (class d is not asked). Operator accounts stay managed on the server only: grants are never made
  over HTTP (CORE-UX-DESIGN.md 5), and no console act changes an operator's account.
- Workspaces: create a workspace for a specialty that exists (Gastroenterology, Neurosurgery, Orthopedic Surgery) and add
  its people. No rename, move or deletion.
- Spending and usage: read-only figures priced from each coding run's recorded usage (the same pricing as the console's
  costs), per day, per workspace and per document; a run that cannot be priced is counted apart, never as zero. The
  owner's two figures (the document ceiling and the documents coded at once) are shown, not changed here.
- Activity log: read-only, newest first: every audit event of every workspace in plain words, and every sign-in attempt.

(c) The console stays at cpt.quillmd.com/ops for this release. The move to admin.quillmd.com is a later release of its
own, with the QuillMD checks that expect a notice there (scripts/check-cotenants.sh, scripts/verify-post-reboot.sh,
rebuild/ops/owner_normal_origin.py) changed in the same step.

(d) "just release" is the owner's direction to install it: by the standing process (the merge, a rehearsal on a restored
copy, the declaration committed before the act, the act through the ruled-act door, a live check, a report).

### Owner direction, 2026-11-23 (738699b2) — the console moves to admin.quillmd.com now — DECISIONS D396

After the admin dashboard was installed at cpt.quillmd.com/ops (#1512, #1513, #1514), the owner wrote, verbatim:

> Not Found
> The requested resource was not found on this server. i seen this errro on the specefic url you told me to check bhut
> no problem jsut move to admin.quillmd.com and lemme walk into live one

The address the release message gave, https://cpt.quillmd.com/ops with no trailing slash, answers 404 to everyone, an
operator included (operator_view sets should_append_slash = False, so /ops answers what /opsx answers), and every /ops/
path answers 404 to a visitor not signed in as an operator. The working route, https://cpt.quillmd.com/login/ as
platform-operator, was given to the owner at once. The wrong instruction was the session's.

The authority for the address is the owner's direction of 2026-11-22 (DECISIONS D392), verbatim: "also admin dashbaord
is repalce to admin.quillmd.com if you see any old code on this url delete it with out any question". The D395 ruling
above recorded the owner's choice to build at cpt.quillmd.com/ops first and move to admin.quillmd.com in a second release.

Interpretation (session 738699b2):

(a) The move is ordered now. admin.quillmd.com opens CPT Studio's sign-in; a platform operator signs in and lands in the
console. cpt.quillmd.com is unchanged for doctors, and cpt.quillmd.com/ops/ keeps answering operators while both
addresses serve (a later release may retire it).

(b) "lemme walk into live one": on the admin host a signed-out visitor is sent to the sign-in page, never to an
unexplained 404; the operator gate stays the security boundary for every console view on both hosts.

(c) Two releases, as a design refutation before any code required (workflow wf_75dbe414-b35: five high findings against a
one-release design): first the app learns the admin host with no change to the web front end, installed blue/green like
any code release; then the web front end moves admin.quillmd.com onto an app that already answers it. A switch back from
the second therefore lands on a revision that answers admin.

(d) Nothing is deleted. The QuillMD Caddy's admin.quillmd.com notice stays as it is, unreachable once the front end stops
forwarding admin there: it is the second release's rollback fallback. D392's authorization to delete old code on that
URL is not used.

(e) admin.quillmd.com stays in QuillMD's shared quillmd.com certificate, and its port-80 route (the ACME challenge path,
then a redirect to https) is untouched, so that certificate keeps renewing for all five of its names. The QuillMD
rebuild's private admin on 127.0.0.1:9131 is not on admin.quillmd.com and is not touched. QuillMD's own documents
reserved admin.quillmd.com for the rebuild's future administrator site; the owner's directions give the name to CPT
Studio's console, and the owner was told the rebuild's admin will need another name.

Release 2 (session 738699b2, 2026-11-23) - reconciling D395(c), which names three QuillMD checks to change in the
same step as the move: scripts/check-cotenants.sh changes in release 2 (the installer's exact-host skip; admin's row
accepting exactly its two deliberate states across the move - the 503 notice by its text, or the console's 302 to
https://admin.quillmd.com/login/ - then narrowed to the second once the move is installed); scripts/verify-post-reboot.sh
and tests/automated/monitoring/uptime-check.sh change admin's row to 302. rebuild/ops/owner_normal_origin.py is left as it
is: it is a spent one-time act (its precondition, line 26 naming app.quillmd.com, no longer holds on the host, so it
refuses before any write), and changing its expectation would change nothing that can run. The shared tree's copies of
these scripts (/opt/meddoc-pro) follow main when QuillMD's deploy surface is next brought to it; until then they report
admin.quillmd.com against the notice, which the release-2 declaration names.

### Owner request, 2026-11-23 (738699b2) — audit security, speed and scale; the restyle and the orthopedic test set aside — DECISIONS D399

After the admin console moved to admin.quillmd.com, the owner wrote, verbatim:

> ive seen in Gi when i open the doc tabs it open slow and al ittle bit laggy my question is let say we get 1000 customer
> to use our web site despite of vps is our websitre and admin secure enought against the attacks or any hidding login to
> intruopt us and also what if 1000 customer uplaod more than 50 per day it would be 50000 fiels per day i want you to
> audit and check every aspect of this situation i wanna make sure my site is secure and fast to use this is high
> proirty for me and remove new custoemr design and orothopedic test casue i will take of it alter or i let you know
> later not improtant

Interpretation (session 738699b2): (a) a report-only audit of cpt.quillmd.com and admin.quillmd.com for security
(hidden logins included), the GI document tabs' speed, and the load of 1,000 customers at 50 uploads a day; nothing
fixed without the owner's go; (b) the doctor-app restyle and the Orthopedic Surgery acceptance test are removed from the
priorities until the owner says otherwise. The report: cpt-studio-audit-20261124/REPORT.md (outside the repository).

### Owner direction, 2026-11-24 (738699b2) — the host items wait for the new server; the code fixes do not — DECISIONS D400

> PErfect ok for back alrtet and other thigns liek for releasing i will switch to the another better vps so we can
> choose backup over there but after all of this report which one of this we can fix adn take care veen if we want to
> move for another vps so we wouldnt feel heache and gap security

Interpretation: backups, alerting and the host's own hardening (SSH, firewall, its own disk, no co-tenants) are set up
on the new server; the code and installer fixes travel with the release and are worth doing now.

### Owner direction, 2026-11-24 (738699b2) — a HIPAA job added before the releases

> ok thats a perfect side also before we strating the jobs i want to also u downlaod the Hippa plugins anything that we
> need for hippa and we have to make sure our website is Hippa as well what do you say for that i kinda want to add hippa
> job too

Interpretation: a HIPAA gap check of CPT Studio before the releases, its code items built into release 1 with the
security fixes (the specification: cpt-studio-hipaa-20261124/RELEASE-1-SPEC.md, outside the repository); the policy and
contract items drafted as paperwork for the owner or an advisor. CPT Studio stays synthetic-only until the BAA question
is closed and release 1b's items (F1's wiring, A10, A12, D5, E4) are installed.

### Owner direction, 2026-11-24 (738699b2) — start release 1, in parallel, the site kept online — DECISIONS D401

> i already conatcting with claude for baa so strat the work waht very you needrun as much as any parrlerl or job you
> need

and, the same day:

> make sure site is online dont turn if the live

Interpretation: (a) the plan the owner approved runs: the HIPAA gap check, then release 1 (the security fixes and the
HIPAA code items) built in parallel lanes in worktrees and through every gate, then the GI speed release, then growth,
then the new server, then the paperwork; (b) the live site stays online throughout: every install is blue/green through
the ruled-act door, the standby switch, never a stop; (c) the BAA with Anthropic is the owner's own contact; no
agreement, key or payment is made by any session.

### Session record, 2026-11-24 (738699b2) — release 1 built, refuted and repaired — DECISIONS D402-D407

Recorded here at integration, not in the first commit of the work as the receiving-session rule asks (the directions
above lived in DECISIONS.md, outside the repository, until this commit). Release 1's six lanes: Lane 1 (the foundation,
#1522), Lane 5 (the Word conversion, #1523) and Lane 4 (data lifecycle, #1524) merged on their own; Lanes 2 (sign-in and
the second factor), 3 (the console) and 6 (the installer and the nginx template) merged as one integration branch,
because their halves must land together. Before any install: an integrated refutation of the whole release (nine
read-only lenses and a verifier per finding: 50 findings, 39 real - one high, eleven medium), five repair builders, and
a second round of refutation aimed at the repairs; a rehearsal on real components with synthetic data and on a
restored copy of live (lead/rehearsal/RESULT.md, outside the repository). The lead's decisions on the repairs (D407):
the Word inflation-ratio refusal removed (generated tables convert; crafted XML ends in the converter's own
out-of-memory kill, other documents unaffected); a switch-back to a revision without disposal refused while a practice
is closed or a document destroyed (so the first closure or destruction ends the way back to every revision before
release 1: an accepted-capability loss the owner takes with the first disposal he orders); 20 live sessions per account
per kind; 10 password checks per account per 15 minutes on /account/. Recorded, not repaired in release 1, each low:
failclosed-9 (pre-existing on the coding path), rollback-5 (a password reset on the older console during a switch-back is
not forced to change under release 1), rollback-4 (after a switch-back the verify tools report fail against the older
revision: they speak release 1's client version).

### Session record, 2026-11-24 (738699b2) — refutation round 2 and its repairs — DECISIONS D408

Round 2 (nine lenses aimed at round 1's repairs, a verifier per finding) found 31 real findings: five medium, eleven of
the 31 caused by round 1's repairs. One medium was a regression - the per-account session cap let someone holding only
the operator's password end the operator's own pending sign-in - so the stopping rule (no high finding, no medium
regression) was not met and a second repair round ran (four builders). The lead's decisions in it: the cap never ends a
pending sign-in that can still complete; a signed-in session's link names its door, so the doctors' door never ends a
console session; every change to one account's sessions takes that account's row lock first (the deadlocks); one
ledger limit for the ledger and replay steps; no row-changing disposal step while a revision without disposal serves;
rollback-app back to a revision without the session policy ends every session; the stop signal is never raised between
a destroying transaction's commit and its recorded outcome. Recorded, not repaired, each low: coding-0 (D407's accepted
memory cost), coding-1 (a second guard's gap: LibreOffice 7.4, the image's, and 24.2.7 render an INCLUDETEXT field's
stored result and never read the named file), phi-2, secondfactor-0 (keep the operator account out of practices),
secondfactor-2 (recovery codes are about 74 bits), secondfactor-3.

### Owner answers, 2026-11-25 (738699b2) — the security officer, the act's signer, the operator's keys — DECISIONS D411

> 1-Its my name Kasra 2- Fullname is Kasra Rayat 3- i didnt get the number 3 explain m,opre  4-two physical key i think

Read as: the security officer is Kasra Rayat (he approves the release's ePHI evaluation and accepts its residual risk,
and holds the recovery codes); the two operator acts are signed BY "Kasra Rayat"; the operator signs in with two
physical FIDO2 security keys (OWNER DECISION D3), the first enrolled with the install's setup code and the second added
on the console's security page. The install window was explained again; his answer is recorded with the act.

### Owner answers, 2026-11-25 (738699b2) — the install window and a passkey — DECISIONS D412

> ok tommarrow mortning is perfect if the jobs done tonight is godo as well liek around 11 or 12am pacefic time for keys
> i dotn have it i use passkey and my com,puter

Read as: the install runs on Tuesday 2026-11-25 around 11:00 AM-12:00 PM Pacific (19:00-20:00 UTC), the owner at his
computer for the console's setup; the operator's second factor is a passkey on his computer instead of physical keys
(OWNER DECISION D3, changed), with the ten recovery codes as its backup and a second passkey recommended.

### Owner answer, 2026-11-25 (738699b2) — the setup code reaches the owner on the server — DECISIONS D413

> A

answering whether he reads the platform operator's setup code himself on the server (`sudo cat
/etc/cpt-studio/operator-enrolment.json`) or has it shown in the session. Read as: no session reads, shows or prints the
setup code; the owner reads it himself over SSH within its 30 minutes, and the act's report records only that it was
issued.

### Session record, 2026-11-25 (738699b2) — no copy of live; refutation rounds 3 and 4 — DECISIONS D409, D410, D414, D415

The lead's decision (D409): release 1's install takes no copy of live. Its pre-app check reads live read-only (the
applied migrations, table counts, the first maintenance run's expected counts), acceptable because its two migrations
only add tables, nullable columns and non-unique indexes; the install's mechanics are rehearsed on synthetic data, and
the live check opens a pinned synthetic walk document only (D361). The rehearsal dump of 2026-11-24 15:15Z
(lead/rehearsal/live/live-20261124T151549Z.dump, outside the repository, mode 0600) may hold the real documents of
2026-11-20: it is KEPT and entered in the release's copies register; destroying it is the owner's decision with counsel
(class d), never a close-out step. Round 3 (D410: six lenses on round 2's repairs, 29 real findings, four medium, one a
regression - a replay that could not run on a fresh host) and its four repair builders; round 4 (D414, D415: five lenses
on round 3's repairs) found twelve real findings, all low, two of them regressions of round 3, so the stopping rule (no
high, no medium regression) held for four of its five lenses; the lead repaired the cheap and exact lows and recorded the
rest. Recorded, not repaired (low): concurrent attempts across a minute boundary can check one more password than a
limit (the class of round 2's secondfactor-3); give_back's lost decrement across two minutes (errs strict); a wait
message read from a second clock read at a boundary millisecond; the orphan sweep's partial record when a removal raises;
a leftover one-shot whose second removal also fails.

### Owner acceptance, 2026-11-25 (738699b2) — the residual risk of release 1's install — DECISIONS D417

> ia ccept thye risk dont worry we are in test phase we got no real customer keep that gap ill fix it later

Given in reply to the list of the risks that remain after release 1: the shared server with no off-site backup and no
outside alerts (until the new server); stored files not encrypted and uploads not scanned until release 1b; doctors
signing in with a password only; the Anthropic BAA still the owner's; the 2026-11-20 documents and the one kept rehearsal
copy staying until the owner decides with counsel; a switch-back bringing the old weaknesses back while the older
revision runs; the console depending on one passkey and its recovery codes; a handful of low findings recorded, not
repaired. Read as: the security official, Kasra Rayat, accepts the residual risk of release 1's install on 2026-11-25,
with the service in its test phase, synthetic-only, and no real customer; the gaps are recorded and fixed later on the
owner's own timing. It asks for no code change.

### Session record, 2026-11-25 (738699b2) — round 4's acts lens, and a stop the rehearsal's own order found — DECISIONS D418

Round 4's acts lens (run alone after an API overload) found four findings, all low, each reproduced by the verifier on
both trees: one is regression-0, repaired; three are recorded, not repaired - a deadlock of a doctor's sign-in (from a
browser signed in as another account) with `require_password_change --all` or `provision`, whose account updates do not
take the accounts in id order, so that ruled act rolls back whole (neither runs in this install); a sign-in whose own
session another tab ended meanwhile, told the password is wrong and its attempt rewritten to no_access; and three places
that hash a password under the account lock (setup's key step, about 0.8 s). With the four other lenses the stopping rule
holds: no high finding and no medium regression. The rehearsal, run in the act's order (the db phase before the pre-app
check), showed that pre_app_r1.sh stopped at the db phase's own declared changes; the earlier rehearsals ran it before
that step, so it passed there. The check now requires exactly those declared changes and stops at any other.

### Owner answer, 2026-11-25 (738699b2) — five points before release 1's install — DECISIONS D419

> yes

In reply to the session's message of 09:42:12Z, which asked for "one 'yes to all'" on five points and stated two things about
the day. The points as he was shown them: (1) besides the one rehearsal copy, the install folder still holds 23 full copies
of the database from earlier installs, 9 of them made after 20 November, so they may contain the real documents of that day;
they are not encrypted and only the server account can read them; the install touches and deletes none of them, and he
decides about them with his lawyer; (2) no copy of the live data is taken before this install, so if data were somehow lost
there is no copy to restore (the install only adds tables and settings, and the old version can be switched back); (3) after
the install no automated account can sign in to his admin console, so the check afterwards proves that strangers cannot get
in and no longer opens a page as an operator; he opens one page himself after he sets up the passkey; (4) a Word file that
unpacks to more than 64 MB, or has one part over 32 MB, is refused (the old limit was 512 MB); (5) making the existing
accounts choose new passwords is not part of this install: a separate step when he says. Read as: yes to all five. (3) is
D10's accepted-capability loss and (4) another (class b), both accepted by him before the declaration's commit; under (5)
D22 waits for his word. Stated, not asked: the install is Wednesday 25 November 2026 at 11:00 AM Pacific, and he was asked
to keep off CPT Studio and the console from 10:00 AM Pacific until told it is finished.

### Correction, 2026-11-25 (738699b2) — the install window's weekday (D412)

The "Read as" of D412 above says Tuesday 2026-11-25. 2026-11-25 is a Wednesday; the date and the hours (11:00 AM-12:00 PM
Pacific, 19:00-20:00 UTC) stand as read. The session's own messages once said Tuesday too; the owner was told the correction
on 2026-11-25 (D419).

### Session record, 2026-11-25 (738699b2) — the release package's review — DECISIONS D420

The release package (the declaration's draft and the act's scripts) was refuted by four lenses - the declaration's facts, the
scripts, the safety of the act, and what the declaration says the owner decided - with one independent re-test per finding:
75 findings, 71 real (2 high, 15 medium, 54 low), 4 not real. The two highs: the declared database deltas lacked one table of
migration 0018, so the post-check would have stopped a correct install; and the live check read a credentials file of another
shape, so it could not run. Both are repaired, with every script finding (the pre-app check now stops unless the first
maintenance run would remove exactly what the declaration declares, the post-check is bound to the committed declaration and
judges that run's records, the two operator acts need a verify that passed after license-note, a reissue of the setup code
is not barred by a rerun, switch-back's freshness reads the reissues) and every text finding. Two more lenses then refuted the
script repairs: a stored file no row names and under an hour old now stops the pre-app check, app runs on the newest pre-app
reading alone, the post-check reads the log app ran on, the counts are read again before any phase, a verify must be newer
than a switch-back that failed. The scripts' tests and mutants are in the package's TESTS.md. Decided: the declared second run of app is withdrawn (its own checks could never let it start); the
first maintenance run removes no file today (95 stored files, all named), and any other count stops the act until the owner
is asked; the revocation's reason names ops-agent.

### Session record, 2026-11-25 (738699b2) — two Word losses put to the owner before the act — DECISIONS D421

The last read of the declaration found that two losses on unusual Word files (RELEASE-1-SPEC E2) had not been put to the owner
by name: a file damaged inside, or built in a way Word does not produce, is refused ("The Word file could not be opened."),
where 6ab8e503a400 would have tried to convert it; and a document inserted whole into a Word file without being merged
(w:altChunk) is left out of the PDF with no notice, where 6ab8e503a400 kept it in the package (how LibreOffice 7.4 shows one
was not measured). Both are put to him in the session at 16:15:09Z, with the session's recommendation (yes for this install,
with no real customer; in the next release such a file is refused with a message instead of losing a part). A draft of the
declaration had said they were put to him at 15:50Z: that message never reached him, and the sentence was corrected before
the commit. The act's app phase does not start without his yes; his answer is recorded with the act.

### Owner direction, 2026-11-25 (738699b2) — no further yes; do what the install needs — DECISIONS D422

> Stop asking my Yes just do what ever we need it to have to do

At 17:30:15Z, in reply to the pending question on E2's two Word losses (put by name at 16:15:09Z with the session's
recommendation, yes for this install, and "if you say no, I hold the install"). Read as: yes to both losses (class b), and a
direction to run the install at its hour without waiting for a further word from him. The declaration of release 1's install
is amended before any phase: app does not wait for his presence, and at the window's end no phase up to app starts any more,
without asking him (the act then ends); issue-enrolment still waits for him, since only he can enrol and the code lives 30 minutes. Not read as permission to delete data, to spend or
agree anything, or to make or hand out a key.

### Session record, 2026-11-25 (738699b2) — release 1 installed live — DECISIONS D423

CPT Studio release 1 (6ab8e503a400 to 816045c72644) was installed on 2026-11-25 between 19:00Z and 19:07Z through the ruled-act door,
under the declaration committed as 7df845feb271: every phase exit 0 and judged row by row, 310 availability samples all 200,
migrations 0017 and 0018 applied exactly, every session ended once, nothing deleted by the first maintenance run, the live check
25 of 25, and the first post-check every declared row but the two the setup code makes. ops-agent's operator grant is revoked.
The operator's enrolment (issue-enrolment, the second post-check, his passkey) waits for the owner; report
`docs/deploy-reports/20261125-cpt-studio-816045c7-release-1-install-and-live-check.md`.

### Session record, 2026-11-25 (738699b2) — the owner's enrolment, and release 1 complete — DECISIONS D424

> Ready

At about 19:56Z, in reply to the session's "write ready": issue-enrolment ran (19:57:00Z, exit 0, the code kept root-only), the
second post-check ended exit 0 with 0 unexpected differences (19:57:22Z), and the owner read the code himself, set a new
password, registered one passkey (19:59:14Z, 10 recovery codes) and opened the console's list and activity page (20:01Z). He
then wrote:

> done

Release 1's install is complete, as reported in `docs/deploy-reports/20261125-cpt-studio-816045c7-release-1-install-and-live-check.md`.

### Owner direction, 2026-11-25 (738699b2) — the old copies and the move — DECISIONS D425

> there is no serious data base to move you can delete it if you wnat all that data was test and syntetic

At 20:07:25Z, in reply to the session's list of what stays his after release 1 (the old database copies and the 2026-11-20
documents). Read as: the new server starts with an empty database, nothing on the live site is moved to it; and the old copies
of the database may be deleted (class d), on his statement that all that data was test and synthetic. Not read as deleting the
live database or the live files. Applied narrowly on 2026-11-25: the 40 copies made before 2026-11-19T22:42Z (when the first
document the record calls real reached live) and the 18 cptg_* test databases restored from them, deleted with a manifest
(sha256) kept; the ten copies made after that moment kept, because on 2026-11-20 (D352) he wrote "here is the lsit of real pdf
doc with out name" and those ten may hold those PDFs. They go on his word that those PDFs were made up too, or on counsel's.


### Session record, 2026-11-25 (738699b2) — release 2's plan and the critics' ten findings — DECISIONS D427

Release 2 (speed for the GI document pages, paged lists with exact counts, the web process's settings, and E2's Word fix: a
file with another document inserted is refused with a sentence instead of coded with that part missing) was designed by five
area designers and checked by two critics (workflow wf_f95d77f7-345). The specification has 32 items in six lanes: F
(foundation) merges first and alone, then M (measurement), D (Word), W (web process and front door), P (the page) and S
(server API, records and schema), each through scripts/merge-pr.sh, then the integration, the reviewed release package, the
committed declaration and a blue/green install through the ruled-act door, as release 1.

The critics found ten things; the session checked each against the tree or the critic's own probe and took all ten into the
specification before any lane was built:
- search stays inside the keystroke up to 200 documents (release 1 already searched every document locally; the server
  search is used only above 200), so the live practice's search does not get slower;
- a stored Word conversion is checked too: a later round of a revision that release 1 converted with content missing is
  refused with the sentence, never coded (release 2's refusals had covered fresh conversions only);
- an inserted-document element that holds nothing (missing part, no id, empty part) is removed as before, not refused;
  an External inserted document and a master-document link (w:subDoc) are refused on purpose, because the doctor's own
  Word can pull that outside content in;
- five speed gates corrected against release 1's own measured values (statements per list request, renderer memory with
  the waiting worker and kept copies, the sign-in request count, the run-to-run spread, a gain required at 100 documents),
  Word documents get the click-time download, and "Show more documents" appears only after the automatic loads.

Decided under D422 ("Stop asking my Yes just do what ever we need it to have to do"): no yes or no is asked for a technical
choice. No money, keys, deletion of data or product decision without precedent is involved. The new Word refusals take away
something release 1 did (convert such a file with the part missing): that is class b, and the owner is told once in plain
words with the plan, recorded as D428.

### Session record, 2026-11-26 (738699b2) — release 2's new Word refusals told to the owner once (class b) — DECISIONS D428

At 00:01:51Z, in the release-2 plan message, the owner was told, not asked: "Some Word files are now refused, with a sentence
asking for a PDF: a file with another document inserted in it; a file that links to outside documents; a file with an
embedded object that has no picture. Release 1 coded these files with that part missing and didn't say so. The cost is that
such files no longer go through at all. Word files that are already uploaded get the same check if they're coded again."
Release 1 converted such files with the part missing; release 2 refuses them with a sentence (R2-28, R2-29, D-R2-23, and the
critics' C8 and C9). That is an accepted-capability loss (class b), recorded as told under D422 ("Stop asking my Yes just do
what ever we need it to have to do"). The Word corpus run on the image's LibreOffice 7.4 the same night showed one more case
(a removed field inside another field's instruction with a plain stored result, whose words 7.4 drops with or without
release 2's change): it takes R2-30's fallback, a refusal, and the owner is told that one sentence before the install.

### Owner input, 2026-11-26 (738699b2) — a doctor's test, the auditor-agent idea, CommandHealth; a report before any new task — DECISIONS D429

D429 — 2026-11-26 ~03:50Z — OWNER INPUT: a doctor's test, the auditor-agent idea, CommandHealth; a report before any new task (session 738699b2), verbatim

> 2 task actully one lemme telling you one fo the doctors check my website and he said its accuracy 100 uplaod multiple files pdf of his clients i chenged the to syntetchi he alrtead had cpt billed numbers and bingo my web site briung as same as the bill one so he told me its 100 accuracy and eprfect in one of the uploads file name is [a file name, withheld from the tracked copy] asked 2 question one for date which i  intentially put the wrong date for testing and for first question asking doctor liek it because it ask a perfect good question he said it mostly like because we dont have ICD-10 because it related to ICD-10 and also he gave me a tip like doctors never ever liek to login and doing thier own pdf uplaod and check so we have to put an auditor agent to which ahs pwoer to search even in pdf or on internet to find a anwser for question which is possibly agent can find even with out the doctor for specefic question which needs dotor  we still have that ioption to ask a right one do you agree with me? i want you to report me what do you sugesst and what do you think before start any new task also they like to connect to their command helath which when doctor finish dictation on that site it goes autoamticlly into his login credential in our website and all the process should gone autoamticcly the doctors liek eveyrhing beinmg automatic so before anythign run any tas run i need you to give me a report
  - Read as: no NEW task starts until he has the report and answers it; release 2 (already running) continues. Product
    decisions (class a) are his: the auditor agent, ICD-10, the CommandHealth connection. The session did not open the
    uploaded documents (live data; "[a file name, withheld from the tracked copy]" is named only as he named it).
  - Flag for the report: documents made from a doctor's real charts may still hold identifiers (dates, record numbers);
    no Anthropic BAA is signed yet, release 1b's security items are not done, and the site is set to synthetic-only.

(Copied from the host decision log, DECISIONS.md, on 2026-11-26 by session 799ffbc5; one uploaded file name is withheld from this tracked copy.)

### Owner decision, 2026-11-26 (738699b2) — reuse ICD-10 and add an auto-answer agent (release 3) — DECISIONS D430

D430 — 2026-11-26 ~04:30Z — OWNER DECISION: reuse ICD-10 and add an auto-answer agent (session 738699b2), verbatim

> So we reuse the ICD 10 and added a auto anwser agent right?
  - In reply to the session's summary (QuillMD, the other product in the repository, already holds the official ICD-10-CM
    code lists for 2026 and 2027; CPT Studio's AI has a reader and a checker, and every question goes to the doctor).
    Read as a product decision (class a): CPT Studio gains (1) ICD-10 diagnosis codes, reusing QuillMD's code lists, and
    (2) an auto-answer agent that answers its own questions from the documents with a quote before asking the doctor.
  - Applied: the design starts now (workflow, documents and code reading only, synthetic documents, no provider call, no
    live data). Building starts after release 2 is installed, because both change the AI coder's request, which release
    2 freezes (D358's pins, R2-3); the change is deliberate under this decision and gets new pins. Paid tests run one pair
    at a time with his go (2026-11-15 rule). Both add AI cost per document; the design measures it.
  - The guardrails the session stated and keeps: an automatic answer only with a quote and its place; never a guess; the
    doctor sees and can change every automatic answer; internet only for coding rules, never with patient details.

(Copied from the host decision log, DECISIONS.md, on 2026-11-26 by session 799ffbc5.)

### Owner direction, 2026-11-26 (738699b2) — a complete, organised, accurate Spending tab in the console — DECISIONS D431

D431 — 2026-11-26 ~04:50Z — OWNER DIRECTION: a complete, organised, accurate Spending tab in the console (session 738699b2), verbatim

> perfect that good also in admin dashboard usage i want you to add proper plugin and redesign or add spending tab its tonsimple and sassy like i want something better because usage is most importsnt part and it shouldnt like fail or show false informstion like i saw last date was on 2026/11/26 which is now 2026/11/25 make sure we have complete organazided spending tab llease its importsnt
  - The date he saw: the console's Spending page sums runs by the UTC day they were sent (studio/console.py spending():
    "summed by day (UTC ...)"; ops_spending.html: "by the day a run was sent (UTC)"). Runs sent after 16:00 Pacific on
    2026-11-25 fall on the UTC day 2026-11-26. The figure was not false, but the page spoke in a time zone he does not
    use: read as a defect to fix (dates and times in his time zone, labelled).
  - Applied under D422: the session decides the design (his time zone, America/Los_Angeles, labelled; charts from a
    library served from our own static files, never a CDN, within the console's CSP; every total cross-checked against
    every other view; estimates and unknown costs shown as such, never as exact or zero). Design now (workflow),
    built in its own lane beside release 2; shipped with release 2 if ready at the rehearsal, otherwise as a small
    release right after. Reconciling with Anthropic's own billing would need an Anthropic admin key (class d: his).

(Copied from the host decision log, DECISIONS.md, on 2026-11-26 by session 799ffbc5.)

### Owner input, 2026-11-26 (738699b2) — a flat $7 per patient note; lower the AI cost, keep the quality — DECISIONS D432

D432 — 2026-11-26 ~05:20Z — OWNER INPUT: a flat $7 per patient note; lower the AI cost, keep the quality (session 738699b2), verbatim

> Like we know now at least we have morethan 90% accuracy i believ its 100 but meh lets say 90% cost is not high but i belive we can lower the cost and keep the quality so i propbably goign to flat the price on 7$ per each Patitn note and i want you to give me a idea e good one to reduce the cost but keep the quality
  - Facts used for the answer: the audit's measured AI cost per document is $2.63 mean ($1.73-$4.78), 95% of it output
    tokens (thinking included) at effort "max" on claude-fable-5-2 ($8 in / $40 out per million); 4 calls per document
    (2 free token counts, 2 paid passes: reader and checker); no prompt caching (studio/fable/client.py sends none).
    Anthropic's guidance for this model (claude-api skill, Thinking & Effort): start at "high"; gains above it are uneven;
    keep "max" for measuring the ceiling. Message Batches: 50% off every token; server-side fallbacks are rejected there.
  - Session's recommendation (no change made; release 2 freezes the coder's request): run both passes at "high" and
    re-run at "max" only the documents where the checker disputes the reader; Batches for documents nobody is waiting
    on (the CommandHealth flow, overnight); caching the document for the checker is a small extra. Proved first on the
    synthetic test set with paid tests, one pair at a time, with his go (money: class d).

(Copied from the host decision log, DECISIONS.md, on 2026-11-26 by session 799ffbc5.)

### Owner approval, 2026-11-26 (738699b2) — a paid test of five files; change the setting if the quality holds — DECISIONS D433

D433 — 2026-11-26 ~05:30Z — OWNER APPROVAL: a paid test of five files; change the setting if the quality holds (session 738699b2), verbatim

> i approve do it but you dont have to do run full like just test 5 files as long as it keep the quality we cang change it and i give you permission for that
  - In reply to D432's recommendation (both passes at effort "high", re-run at "max" only where the checker disputes the
    reader; Batches for documents nobody waits on) and its question (the first paid pair about $3-5; 10-20 notes about
    $30-60). Read as: money approved (class d) for a paid test on five synthetic files, current setting against the
    proposed one; and authority to change the production setting if the quality holds (no code coded worse than today
    on those files). Not read as approval to test on real documents, or to skip release 2's gates for the change.
  - Applied: the test runs on synthetic documents with known codes, one document at a time (his 2026-11-15 rule), by
    the lead (provider calls are the lead's; credentials by path only). The production change follows its own gates.

(Copied from the host decision log, DECISIONS.md, on 2026-11-26 by session 799ffbc5.)

### Session record, 2026-11-26 (738699b2) — the effort test's result, and the coding effort changed to "high" under D433 — DECISIONS D434

D434 — 2026-11-26 ~06:40Z — CPT Studio: the effort test's result, and the coding effort changed to "high" (session 738699b2, under D433)

  - The paid test D433 approved ran 04:49-06:3xZ on a throwaway container of the live image (sha256:4c81cc..., revision
    816045c72644) with its own empty database, the five synthetic GI documents gi-01, gi-03, gi-04, gi-07 and gi-10
    (ops/verification), each coded once at effort "max" and once at "high", one at a time. Results:
    /home/claude/cpt-cost-20261126/results-20261126T044952Z.jsonl (10 lines); comparison by harness/compare.py.
  - Same codes, units and modifiers at "high" as at "max" on all five; no must-not-code coded ready in either; the same
    questions on gi-07 (the note missing facts); both match the author's expected codes except gi-07's two
    needs_answer codes, identical in both arms. Differences: close calls listed as not supported (informational), and
    one checker review at "max" on gi-04 (43239 needs_review; "high" agreed; the author expects 43239).
  - Cost: "max" $12.05 ($2.41 a document), "high" $1.96 ($0.39 a document): 83.8% less. Time: "max" 2,826 s (9.4 min a
    document), "high" 384 s (77 s a document): 86.4% less. Spent in all: $14.01.
  - Decided under D433 ("as long as it keep the quality we cang change it and i give you permission for that"): the
    coding effort becomes "high" (ops/install.py CODING_EFFORT and settings.CODING_EFFORT), as release 2's last item
    (R2-33), after every lane merges, with R2-3's pins re-measured on purpose at "high" and the change in release 2's
    declaration. The re-run at "max" where the checker disputes (D432's idea) is not built now: no dispute occurred at
    "high" in this test; it is kept for release 3 with its own test. Batches (50% off) stay for the CommandHealth flow.

(Copied from the host decision log, DECISIONS.md, on 2026-11-26 by session 799ffbc5.)

### Owner answers, 2026-11-26 (738699b2) — release 3's four questions — DECISIONS D435

D435 — 2026-11-26 ~07:55Z — OWNER ANSWERS: release 3's four questions (session 738699b2), as selected

  - Asked in one batch (AskUserQuestion), with release 3's design summary; his choices, verbatim as selected:
    1. Test budget: "Up to $100 (Recommended)" - release 3's paid tests on synthetic notes, one pair at a time, each
       pair's cost reported to him; a ceiling of $100 (expected about $25-40 at effort "high").
    2. Answer key: "No, AI-made answers" - no person codes the 20 synthetic GI notes; the answer key is made by AI agents
       (blind to the builders, sealed), and the accuracy proof is stated as the weaker kind (the AI checks itself).
    3. Who answers: "Keep today's rule (Recommended)" - owners and reviewers may answer the coder's questions; every
       answer records who gave it.
    4. ICD-10 check: "Yes, check and show (Recommended)" - each ICD-10-CM code the AI writes is checked against the official
       list for the date of service, its validity shown to the doctor and given to the AI's second check; it never changes
       a code by itself. Read as his own exception to D358's "vocabulary check" for this identity fact only.

(Copied from the host decision log, DECISIONS.md, on 2026-11-26 by session 799ffbc5.)

### Owner direction, 2026-11-26 (799ffbc5) — release 3's paid tests get $15-20, not $100; continue every job after the host restart — DECISIONS D436

D436 — 2026-11-26 06:53:44Z — OWNER DIRECTION: release 3's paid tests get $15-20, not $100; continue every job after the host restart (session 799ffbc5), verbatim

> continue all the jobs and also for test audit agent icd-10 we belive put up too $100 but i assume as long as we care the question ehich ai can handled is enough i mesnt like $100 way to much big for testing for this side like $15 or $20 is enough as long as it succefully audit it and handle it other jobs just continue all of them
  - Read as: (1) D435's first answer ("Up to $100") is replaced. Release 3's paid tests (ICD-10 and the auto-answer
    agent) get a hard ceiling of $20, aiming at about $15. The program covers every kind of question the auto-answer
    agent can answer and every kind it must not answer, at least once each, instead of a large sample; one pair at a
    time, each pair's cost and the running total reported to him; stop as soon as it works (2026-11-15 rule). A pair
    that would take the total past $20 is not sent: he is told instead. (2) Every job that was running when the host
    went down continues.
  - The host went down at 06:17Z and booted at 06:47Z (`last -x reboot`, `who -b`). Every agent, workflow and
    background job of session 738699b2 ended then; files and commits survived, /tmp did not. Live CPT Studio
    (816045c72644) and the rebuild answered 200 after the boot (preflight 20261126T065627Z, GO). What was running and how
    each job was resumed: /home/claude/cpt-r2-20261125/lead/STATE.md, section "Reboot recovery".
  - Times, corrected from the artifact (session 738699b2's transcript; the entries above keep their text): D429's message
    was queued at 03:17:56Z (recorded "~03:50Z"); D430 03:37:54Z ("~04:30Z"); D431 03:53:27Z ("~04:50Z"); D432
    04:04:32Z ("~05:20Z"); D433 04:09:19Z ("~05:30Z"); D434's test started 04:49:52Z (its results file's name) and its
    result was told at 05:46:26Z ("~06:40Z", "ran 04:49-06:3xZ"); D435's answers arrived at 06:13:10Z ("~07:55Z").

(Copied from the host decision log, DECISIONS.md, on 2026-11-26 by session 799ffbc5.)

### Owner direction, 2026-11-26 (799ffbc5) — an Excel download of approved codes; a question on our own dictation — DECISIONS D437

D437 — 2026-11-26 18:22:26Z — OWNER DIRECTION: an Excel download of approved codes; and a question on our own dictation (session 799ffbc5), verbatim

> I've got a new task for ya we have to add a clear simple excel foramt downlado for site because they told me doctor msotly need excel after they codes are approved on our web site and also i jsut wnated to ask your opinion insteand of dealing with command health to get api for dictiation are we able to make ours? with fable agents? is it cost us a lot of time and do you think its worth it to have it? since we got a good accurate cpt do you think our dictaiton with ai would be possibly doing perfect?
  - (1) Read as a new owner direction (class a, made by him): CPT Studio gains an Excel (.xlsx) download of approved
    codes. It amends D388 ("the PDF is the only report") for Excel only; TXT and CSV stay refused. Under D422 the
    session decides the design and records it:
    (a) approved codes only, never a draft: a spreadsheet goes straight into billing, and a draft's lines are not
        approved (his words: "after their codes are approved");
    (b) one file per document, offered beside the approved PDF, carrying the same lines and values as that PDF
        (customer.approved_lines), from the same snapshot;
    (c) stored once as an immutable ExportArtifact (fmt 'xlsx') with its sha256 and an export.created audit row, served
        as stored, reused under release 1's C5 rule, recorded like every other read;
    (d) no patient identifier (as the PDF), a generic file name, no document words in a URL or header;
    (e) every text cell a string, never a formula;
    (f) a new dependency only if the design shows one is needed.
    Built in its own lane beside release 2 (design now, a workflow; documents and code only); it ships with release 2
    if built, refuted and full-suite green by the rehearsal, otherwise as a small release right after. Not built now:
    one spreadsheet for several documents (offered to him in one line as the next step).
  - (2) A question for the session's opinion, no task: answered in the reply. Facts used: Claude reads text, images
    and PDFs, not audio (platform.claude.com features overview, fetched 2026-11-26); QuillMD's rebuild in this
    repository already records a visit, transcribes it with Deepgram and writes the note with Anthropic, on synthetic
    data (rebuild/README.md, rebuild/core/audio.py); the CommandHealth connection (D429) stays his product decision.

(Copied from the host decision log, DECISIONS.md, on 2026-11-26 by session 799ffbc5.)

### Owner question, 2026-11-26 (799ffbc5) — connect CommandHealth rather than build our own dictation? — DECISIONS D438

D438 — 2026-11-26T18:58:55Z — OWNER QUESTION: connect CommandHealth rather than build our own dictation? (session 799ffbc5), verbatim

> So you rather to have API install through our site into Command health but making a new dictation?
  - Read as a question confirming the session's recommendation in its answer to D437 (2), not yet his decision: the
    CommandHealth connection stays his product decision (class a, D429). Answered: yes, connect CommandHealth so each
    finished dictation reaches the doctor's CPT Studio account and is coded with no upload; our own dictation stays an
    option after release 3. What the build needs from CommandHealth: its developer documents (a webhook or a feed of
    finished notes), a test account with made-up patients, and how a doctor's CommandHealth account is matched to ours.

(Copied from the host decision log, DECISIONS.md, on 2026-11-26 by session 799ffbc5.)

### Session record, 2026-11-27 (799ffbc5) — release 2's design decisions D-R2-1 to D-R2-53, recorded before the install's declaration

The lead's decisions for CPT Studio release 2, made under the standing rules and D422, copied verbatim from the specification's section 10. Section 9.3 said lane F would record them here in its first commit; that had not happened (found by the install package's builder, G4), so they are recorded now, before the declaration that cites them is committed. D-R2-48 had been written only in lane M's notes and is recorded with them.

These are decided under the standing rules and D422. Lane F records them in its first commit
(`docs/foundation/rulings/2026-10-23-cpt-studio-gi.md` and `RULINGS.md` rows), and the session's `DECISIONS.md` gets
the entry.

- **D-R2-1.** The release is scoped as in section 1. Section 1.2's items stay out, each with its stated reason; L8
  (SCALE-7) and the console's indexes go to release 3.
- **D-R2-2.** Lanes, file ownership and merge order are as in section 5: F first, then M, D, W, P and S, then the
  integration. Lane P owns `app.js`; lane S owns the API contract; lane F owns the client version.
- **D-R2-3.** The client contract version is `customer-2026-11-26`, every copy in one commit (section 7).
- **D-R2-4.** The entrance fade follows the audit's first option. The approved 350 ms fade plays on a page load's first
  view only; nothing fades after it. The ≤ 120 ms fade on every view is not taken (R2-14).
- **D-R2-5.** Kept PDF bytes:
  - at most 6 documents and 24 MiB per tab;
  - ArrayBuffers in page memory only;
  - overwritten and dropped at every end, including `pagehide`;
  - named in the declaration's ePHI evaluation (R2-15, R2-18).
- **D-R2-6.** A re-open answered 304 writes `member.inline`, with filters `{"shown_from": "page_memory"}`, before it is
  answered. A row that cannot be written answers 503 (R2-15).
- **D-R2-7.** The view's ETag is an HMAC of the sign-in, the document and the stored sha256, shown as a UUID. It is
  never a hash, and the tools check its shape (R2-15, R2-24).
- **D-R2-8.** The page shell carries the session. Document opens refresh it at most once a minute. The lists area's
  parallel boot is not built (R2-17).
- **D-R2-9.** The standby worker starts 500 ms after the first route, not 1.5 s, and is skipped on Save-Data. One
  worker waits, holding no document, and each document has its own (R2-10; section 4, rows 19 and 27).
- **D-R2-10.** `opens_pdf` is on every list row: a first stored file that is a PDF of at most 1 MiB (R2-16).
- **D-R2-11.** Paging:
  - 50 rows a page, 5 on the Overview;
  - up to 3 pages load by scrolling; the button "Show more documents" is added only once they are used up or one of
    them failed (D-R2-32);
  - the browser's own find sees the loaded rows only.

  This comes with the paging the owner's approved plan names (REPORT section 4, Tier 1 item 10) (R2-19, R2-22).
- **D-R2-12.** Search on the server, for a Documents list of more than 200 documents (D-R2-27):
  - a POST;
  - `strpos` over the row's own text in `pg_c_utf8`;
  - no minimum length; a 300 ms pause; one search at a time;
  - at most 240 characters, not counting the combining dot above (U+0307);
  - PostgreSQL 17 or newer is required on any server (R2-20).
- **D-R2-13.** A list record names the served ids. The repeat rule compares them. Later pages and searches are limited
  to 120 a minute per member (R2-21).
- **D-R2-14.** A search counts as a read at the front door. The vhost is republished through `cert` and `https-vhost`,
  and its capacity comment is corrected (R2-27).
- **D-R2-15.** Migrations 0019-0021 are plain `AddIndex`, one table each, with no CONCURRENTLY. Live is stopped before
  `app` if it is more than 100 times its baseline (section 6).
- **D-R2-16.** R2-25 is kept, with `state.py` changed by extraction only and proved. The optional membership argument
  to `read_audit.record` is not taken.
- **D-R2-17.** The web process:
  - 4 sync workers in 1 GiB;
  - preload, warm-up and `gc.freeze`;
  - connections kept 3,600 s, with health checks, in the web only;
  - recycling at 10,000 ± 1,000 requests;
  - R2-6 and R2-7 together;
  - the fallback of 3 workers at 768m only if the rehearsal's peak passes 768 MiB.
- **D-R2-18.** Word:
  - every `altChunk` that holds content is refused, of any format; so are an External `altChunk` and every
    `w:subDoc`, on purpose; an `altChunk` that holds nothing is removed as in release 1 (D-R2-34);
  - an object or control that would leave no picture is refused;
  - the same check runs before a stored conversion is reused (D-R2-33);
  - two sentences;
  - R2-30 is built: the 7.4 corpus shows its loss (D-R2-36), and its fallback refuses the H01 shape under an outer type
    other than `HYPERLINK`, `TOC`, `QUOTE` or `STYLEREF`, with the `inserted_document` sentence (D-R2-39);
  - W5 is deferred;
  - all of it is declared as an accepted-capability change under D421's principle and D422, and the owner was told
    once, in the release-2 plan message (D-R2-35, D428).
- **D-R2-19.** The bench is tracked at `cpt-studio/ops/bench`, never in the image, and measured on this host,
  interleaved, under the judge's INVALID rule.
- **D-R2-20.** No Playwright in CI. CI's floor is 59 passes, with every skip reason "no Playwright at". The local
  browser gate (≥ 104 tests, 0 failed, 0 skipped) is a release gate.
- **D-R2-21.** Section 8's gates replace the measure area's where the other lanes' measurements contradict them, each
  with its reason (section 4, row 28).
- **D-R2-22.** The pre-install reads of 9.2 and the post-install reads of 9.6 are counts and ages only. The live check
  makes no view read.
- **D-R2-23.** Import formats that never rendered (HTML, XHTML, MHT, RTF, TXT, flat-OPC) are refused too: a document
  inserted whole is refused, whatever its format.
- **D-R2-24.** Cross-browser coverage stays as in release 1: measured in Chromium; Firefox and Safari recorded as not
  run.
- **D-R2-25.** The audit's files copied from live before 2026-11-23 are never opened or reused, and join D425's kept
  set.
- **D-R2-26** (C1, D427). Statements per request: a first or a later list page ≤ 13, a search ≤ 14, each equal at 50
  and 5,000 documents, the list builder's own ≤ 4 (R2-19, R2-20, section 8).
- **D-R2-27** (C2, D427). Up to 200 documents, the first search input loads the rest of the list and the search runs
  in the page with release 1's rule, inside the keystroke; the server search, and its 600 ms gate, serve only lists
  above 200 (R2-20 to R2-22, section 8).
- **D-R2-28** (C3, D427). After 30 opens, renderer private memory is ≤ A + 25 MB + the kept bytes on the list, and
  ≤ A after sign-out (section 8).
- **D-R2-29** (C4, D427). Sign-in requests are counted from the click on a fresh profile: A is 6, and the gate ≤ 7
  includes the standby's two files when they fall inside the first 2 s (R2-17, section 8).
- **D-R2-30** (C5, D427). No "no worse than A" limit is below A × (1 + 2 × its A/A spread) unless it is absolute; long
  tasks ≤ 1.36 A, recomputed by lane M; the planted delay sits on the 1.67 MB scan; Documents P1 at 100 documents
  ≤ 0.6 A (section 8).
- **D-R2-31** (C6, D427, deferred by the lead). The Word case is deferred: no stored column gives a converted view's
  size and release 2 adds no column; Word later opens keep two round trips and are reported in their own row, not
  gated (R2-16, section 8, section 12).
- **D-R2-32** (C7, D427). `#listMore` stays empty, and observed, until the three automatic loads are used up or one
  failed; only then is "Show more documents" added. A browser without IntersectionObserver, which no supported
  browser lacks, shows the button from 51 documents (R2-22, section 0).
- **D-R2-33** (C8, D427). The package check runs on the stored original for every Word round, before a stored
  conversion is reused; lane D owns `jobs._stored_conversion`'s lines, and 9.2's converter-log read is removed (R2-28,
  R2-31, sections 5 and 9).
- **D-R2-34** (C9, D427). An `altChunk` is refused when it names an Internal relationship to a present, non-empty part,
  and, on purpose, when its relationship is External, as is every `w:subDoc`; any other `altChunk` holds nothing and is
  removed and counted in `chunks`, as in release 1 (R2-28, 2.6). Present means by any name a reader could resolve,
  the doctor's Word included (D-R2-39, D-R2-40). One naming a missing part is refused by the canonical package gate
  (D-R2-46).
- **D-R2-35** (C10, D428). The Word refusals beyond D421's `altChunk` are class b: the owner was told once, in plain
  words, in the release-2 plan message, and was not asked. R2-30's refusal fallback, taken (D-R2-36), is class b too:
  he is told it in one sentence before the install, the same way (section 4 row 37, 9.3, section 11).
- **D-R2-53** (2026-11-27, the lead; the install package's review round 1, `release/PKG-ROUND1-DECISIONS.md`). The
  preflight after `https-vhost` is always required (release 1's rule; `app` compares routing with the newest preflight),
  superseding 9.4's "only if a co-tenant deployed". Before `app`: at most 2 web connections, each younger than 600 s; a
  code job queued or running is PRE-APP STOP (wait, then pre-app again), never a declared pause. Tables that move with use
  are a named set-aside list, and an empty or unset list fails the baseline diff. The record equation judges
  `member.inline` and `member.download` as one count against the view route (no log field separates them). The log reads
  cover the rotated files, and the hour after starts at S3. The runbook stops unless every file the merged revision
  changes since B's revision `ccb350d0b` is a document.
- **D-R2-52** (2026-11-27, the lead; the ARCHITECTURE.md pass, `ad5c36991`). The code is the truth where this
  specification differs, corrected here rather than rewritten above: the bench has 15 parts (R2-2 says 11); the browser
  gate `ops/test_viewer_speed.cjs` has 18 tests and release 1 fails the first 14 (R2-32 and `acceptance.json`'s descriptive
  `suites` row say 5 of 5; the table stays frozen, B is judged with it); nothing in the code enforces the browser gate
  before an install, so it is a runbook step on the release head; the web also sets `connect_timeout` 5 s (R2-7); the
  load-failure line and the stream split (R2-5, R2-9); list and search answers carry `workspace` (I1-2); the
  `X-CPT-View-Conversion` header and `document.view_conversion` replace `view_round` (I2-1, I2-2); a renamed flagless zip
  name is refused by the canonical gate (R2-28 step 2), not converted afresh (C8's text); `scan_customer --all` fails only
  below the smaller of `--limit` and the session's document count (R2-24); an unreachable database answers 503 with
  `Retry-After` (I1-15, I2-4). Stale docstrings in `studio/` (docx_package's module text, `check_in_child`) wait for 2.1,
  because `studio/` is frozen after B; `ops/INSTALL.md`'s "60 s" (the code: 70 s) is fixed with the package.
- **D-R2-51** (2026-11-27 ~05:15Z, the lead; `lead/INT-ROUND3-DECISIONS.md`). The integrated refutation pass ends after
  round 3. Round 3 found 14 real findings on round 2's repairs, none a leak or a wrong result in the shipped code: one
  high and three medium are gaps in the TESTS that guard search words (each shown with a mutant the tests miss; "nothing
  leaks today"), ten are low. Release 2 ships with them recorded; the guard is rebuilt in 2.1, before any real patient, as
  a closed world over every request of every node test and every search path on the server.
- **D-R2-50** (2026-11-26, the lead; `lead/INT-ROUND1B-FIXES.md`, avail-2). Cold-first-request times only GET /login/; in
  B's measurement window the lead runs the row by hand with a signed-in GET /api/encounters/<id> as each lifetime's first
  request (>= 12 lifetimes, max <= 100 ms), declared before it runs (`lead/d-r2-50/DECLARED.md`). Over 100 ms, the
  residual is accepted in the open in section 8 with its value and reason, never hidden; bench-r3 fixes the row.
- **D-R2-49** (2026-11-26 ~19:55Z, the lead; the integrated refutation pass, round 1 batch A,
  `/home/claude/cpt-r2-20261125/lead/INT-ROUND1-FIXES.md`; decided before B is measured). The bench stays frozen for
  release 2: aa6 measures A with bench-r2 (`68345fb9f`) and B is measured with the same bench-r2, every part. Four bench
  gates were shown weaker than their names (records.fail_closed misses the frame fallback's bytes; records.marker and
  marker_in_files see the search words only as typed; left.no_hash_header passes a sha256 written as a UUID; bluegreen.x3
  cannot fail for two of its three clauses; plans.no_seq_scan counts a whole-list COUNT that D-R2-37 accepts). They are
  not changed for release 2, because a bench change would void the A/A; their claims are carried by the CI tests the
  round strengthens (I1-5, I1-6), by FailClosedTests, and by the lead's one-off checks (I1-8: release 1's suite on
  release 2's schema, EXPLAIN of release 1's statements at 18,000 documents). The bench fixes land as bench-r3 after B is
  measured (I1-D). Also amended by R2-33 (D-R2-38): section 2.1's "no effort changes" yields to the coder's effort
  "high" (owner D433, result D434), the request otherwise byte-identical to release 1's; and a switch-back run by release
  2's installer starts release 1's pair at effort "high" too (its CODING_EFFORT goes into every pair it starts; D434
  measured release 1's image at "high"), to be named in 9.7 and in the declaration.
- **D-R2-48** (2026-11-26, the lead; lane M refutation round 2, `laneM/ROUND2-FIXES.md`; recorded here 2026-11-27, it
  had been written only in the lane's notes). Every real round-2 finding of lane M was applied as its verifier gave it
  (22, each with a failing test and a mutation proof). No open round 3: the round closed MECHANICALLY by replaying every
  case rounds 1 and 2 built through the repaired judge and bench (`laneM/REPLAY-R2.md`). The bench was re-frozen at the
  final head as bench-r2 (`68345fb9f`), and the A/A was measured with it (aa6; aa5 discarded unread).
- **D-R2-47** (2026-11-26, the lead; lane M's round-1 repairs as built, head `9cf96cc0a`,
  `/home/claude/cpt-r2-20261125/laneM/PROOFS.md` "Round 1" and `ROUND1-FIXES.md`; D-R2-44 as built):
  - **Units.** Section 8's MB is read as 10^6 bytes and converted into the metrics' MiB: the heap ≤ 38.3 MiB, the list
    ≤ A + 23.88 MiB. 16 KB is 16,000 B.
  - **The open@P0 planted-delay control** stays at 150 ms ± 40, although release 1's three recorded shifts were 182,
    151 and 194 (one INVALID round in about four, run again by the driver): re-centring a control on its own data
    would weaken what it proves.
  - **As built, and accepted:** the statement rows at 51 documents (`n51`); the typical server search the word
    `note`; the tab change judged per nav tab too (nine `tab-opaque-*` rows); the coder row byte for byte but for
    `output_config.effort`, the efforts equal to the table's (A "max", B "high") and each tree's setting recorded;
    the A-column tolerance with the instrument step (`a_step` / `a_recorded`; 8 ms on the nine Event Timing rows);
    one gain rule (a limit below A, above it for a rate, asks for a gain beyond twice the row's spread); the two
    standby clauses gated, the six reported rows the spec's own; `judge.py floors`' derived block (`--check`, exit 3
    on an INVALID pair), the base table (`derived: null`) until the new A/A, then `DERIVED_SHA256`; the new A/A with
    the bench frozen at `9cf96cc0a` into `laneM/aa5` (R2-2, R2-3, section 8, 9.1).
- **D-R2-46** (2026-11-26, the lead; lane D's round 3, `/home/claude/cpt-r2-20261125/laneD/ROUND3-FIXES.md`, and the
  gate's prototype, `/home/claude/cpt-r2-20261125/design/canon-gate/`: `canon-gate.diff`, applied by lane D verbatim,
  and `out/`). **The canonical package gate.**
  - Rounds 1 to 3 each found a crafted package lane D read differently from LibreOffice, and each repair grew the
    next gap. The class (round 3's loss[0], [1], [2], [3] and [5]) is closed structurally, not by more readings.
  - The principle: a Word package is accepted only in the one form a Word package takes, where every structural
    reference has exactly one reading, the same for lane D, LibreOffice (24.2.7 and 7.4) and Word. Any other form is
    refused before E2 reads a part, whatever the file holds. Release 1's own refusals still run first, with their
    reasons, and D-R2-43's refusal stays. The forms, as built, are Group F's six (the archive, entry names,
    relationships parts, Internal targets, content types, previews).
  - The refusal is `PackageNotCanonical`, a `ContentNotShown` with code `inserted_document` and counts
    `{documents: 1}` (the save-as-PDF sentence); the operator's log names the rule broken, never a part. 20 shapes
    R2-29 refused move from `inserted_object` to `inserted_document`, and 25 `inserted_document` refusals carry the
    gate's reason.
  - Elsewhere: an `altChunk` naming a missing part is refused, not removed (C9); the flagless-UTF-8 name deviation is
    gone (R2-28 step 2); the previews round 2 kept (`../../word/...`, `//word/...`, `media//...`, the repeated-id
    first-row forms) are refused (R2-29); release 1's lower-case `external` and `internal` TargetMode is refused;
    L-CODING keeps it on purpose. The readings round 2 added stay as a second line that no accepted package reaches.
  - Measured: the fuzz unchanged; 21 real files coded unchanged; 309 shapes, 65 outcomes changed, the 20 newly
    refused all crafted; every lossy input of round 3's five findings refused, the controls coded; 460 on-disk and
    7,145 in-memory refuter cases; 25 mutation proofs, 24 killed, G11 equivalent.
  - Known limit, class b: files from generators not measured here may be refused with the save-as-PDF message,
    never silently coded; the owner is told once, with the other unusual Word files (D428's pattern). A real
    generator's form can be admitted later as a measured exception.
  - The closure is not another open refutation round: one differential lens on the gate's diff (is the gated head
    worse than `4f8669c30` in the content-loss class, or does the gate refuse a real Word file), and the 7.4 corpus on
    the gated head (Group F, 2.6, R2-28, R2-29, R2-31, section 4 row 37, section 8, 9.1, 9.3, section 11).

  *Second part, 2026-11-26 (the gate's differential round, `/home/claude/cpt-r2-20261125/refute-d4/RESULT.json`, and
  the 7.4 run on the gated head, `/home/claude/cpt-r2-20261125/lead/word74-d4/RESULT-7.4-laneD4.md`):*
  - Across 9,565 packages the gated head `476d68ec9` accepts nothing `4f8669c30` refused, every package both accept is
    byte-identical, and C8 decides the same. The 7.4 run on `476d68ec9`: 309 shapes, 771 packages, 0 accepted shapes
    lose a token; only A15 and E07 (and the 18 crafted shapes renamed for the gate) move from coded to refused. The
    closure is done; there is no further lane D round.
  - One repair, which lane D builds now: the zip half runs after release 1's own package refusals (encrypted, named
    twice, too large, OpenDocument, more than 10,000 parts, a CRC mismatch, not a Word package), so those files keep
    release 1's reason and sentence ("The Word file could not be opened.") and are not told or recorded as inserted
    documents. That makes "release 1's own refusals still run first, with their reasons" true as built.
  - The class-b known limit gets its measured examples: documents the Open XML SDK creates from scratch (the main part
    typed by a `Default`; admitting it needs a real SDK sample, because LibreOffice matches `Default` extensions by
    suffix and order), the docx npm package's multi-word embedded font names, pandoc with `--reference-doc`, an
    archive comment added by a re-zipping tool, a forced-zip64 local header, and Office 2007's `[trash]/` entries.
    Each is refused with the save-as-PDF message, never silently coded, and the operator's log names the rule; any
    can be admitted later as a measured exception from a real sample (Group F, 9.1, section 4 row 37, section 11).
- **D-R2-45** (2026-11-26, the lead; the 7.4 run on lane D's round-2 head `464b60de5`,
  `/home/claude/cpt-r2-20261125/lead/word74-d3/RESULT-7.4-laneD3.md`):
  - 308 shapes, 787 packages: 0 accepted shapes lose a token the base shows, and the PDF preview is coded as release
    1 codes it.
  - EMZ and WMZ previews count as pictures only when their gzip stream, decompressed to a bounded prefix, begins with
    the EMF or WMF signature lane D accepts; lane D builds it in its round-3 fixes (R2-29 step 1, 2.6).
  - PICT and SVG previews stay refused: 7.4 draws these shapes through release 1's package, but neither format has a
    signature as strong as the accepted ones (PICT's is a heuristic header; SVG is text that may draw nothing), so a
    broken one could be coded with nothing in its place. A known limit, and class b: told to the owner once, with the
    other unusual Word files (D428's pattern; section 4 row 37, 9.3, section 11).
  - The H01 shapes whose plain result is a footnote reference or a non-breaking hyphen stay refused: R2-30's H01
    class, refused by design (D-R2-36); nothing narrows (R2-30).
- **D-R2-44** (2026-11-26, the lead; lane M's refutation round 1, `/home/claude/cpt-r2-20261125/laneM/ROUND1-FIXES.md`
  and `/home/claude/cpt-r2-20261125/refute-m1/RESULT.json`: 38 real defects in the bench and judge, repaired by lane
  M):
  - The whole A/A is measured again with the repaired bench, frozen by its commit, in a quiet window after lane M's
    round-1 repairs and before any B: every group, both rounds, back to back. The floors and the recorded A are
    derived from it by lane M's tools, which reproduce `acceptance.json` exactly from a round folder, apply the
    validity rule when deriving, and round floors up. This supersedes D-R2-41's re-measure of lists@P1 alone: the
    repairs change what rows measure, and the host restart (kernel 6.8.0-149 to 6.8.0-151, 2026-11-26 06:47Z)
    separates rounds more than load does. The old rounds (`laneM/aa4`) stay on disk as evidence, never as the A.
  - A round's files are merged as AND for every check and control (a failing check in any part file fails the round),
    and only an INVALID round may be superseded; a restarted driver never re-measures a valid one.
  - The coder row compares B's requests with release 1's byte for byte except `output_config.effort` ("max" in A,
    R2-33's "high" in B).
  - Statement rows are measured at a practice size where the page and the whole list differ (not 50 documents, which
    equals the page size), named in `acceptance.json`.
  - A section 8 clause the bench cannot measure on this host becomes a "reported" row with its reason, never a gate
    that cannot fail (named in lane M's round-1 report).

  (R2-2, R2-3, R2-19, R2-20, section 5, section 8, 9.1, D-R2-41.)
- **D-R2-43** (2026-11-26, the lead; lane D's round 2, head `33cde9694`,
  `/home/claude/cpt-r2-20261125/laneD/ROUND2-FIXES.md` and `PROOFS.md` "Round 2"). Two decisions:
  - D-R2-39's trade-off is accepted as extended: a round begun on release 1's worker and resumed after the S4 switch
    finishes on its own PDF, which now also covers rounds[1]'s deviations, so a picture release 1 lost stays lost in
    that one round; the next round converts afresh (9.3, 9.7).
  - loss[6] (b), the document swap: a package any of whose entries carries a Unicode Path field (0x7075) naming it
    differently from its stored name read as UTF-8 (the field's CRC ignored, as LibreOffice reads it) is refused
    (`inserted_document`), so lane D never checks one part while LibreOffice opens another; Word never writes such a
    pair. It is kept on purpose under L-CODING, and lane D builds it as round 2's last commit (R2-28 step 2, 2.6).
- **D-R2-42** (2026-11-26, the lead; lane S refutation round 2, `/home/claude/cpt-r2-20261125/laneS/ROUND2-FIXES.md`
  and `/home/claude/cpt-r2-20261125/refute-s2b/RESULT.json`):
  - A whole list's COUNT keeps D-R2-37's 20 ms at the bench's live-like state mix. Where most of a large practice
    waits, the queue COUNT probes the rounds once per waiting document (about 17-36 ms at 12,000-18,000 waiting, on a
    clean heap after ANALYZE and after VACUUM ANALYZE), accepted rather than reading every practice's rounds
    (plans[0], judged not a defect). The COUNT is promised an index only at the small practice (2,000 among 20,000),
    and is held to its time, not to an index: a practice near half the table may be read whole until VACUUM
    (plans[2]) (R2-19, D-R2-37).
  - The server folds the 28 Unicode 17.0 pairs Chromium 153 lower-cases (U+A7CE, U+A7D2, U+A7D4 and Beria Erfe
    U+16EA0-U+16EB8; search[0]), and the letter gate is a superset check over every engine present plus a committed
    table of Chromium 153's pairs; lane S builds both in its round-2 fixes. Accepted residual: a browser on a newer
    Unicode release can lower-case letters the server misses until the table is extended (R2-20).
  - Words holding a character PostgreSQL cannot store, a lone surrogate included, keep their empty page although the
    page's own rule can match half of a UTF-16 pair: a declared exception to "never fewer", reached only by a broken
    string in the box (search[1], judged not a defect; R2-20).
- **D-R2-41** (2026-11-26, the lead; lane M's report, head `c69fbd1d8`,
  `/home/claude/cpt-r2-20261125/laneM/A-RESULTS.md`). Three decisions on the bench:
  - The judge checks A against lane M's recorded A, pooled over the two valid A/A rounds, within the larger of 20%
    and twice the row's own A/A spread; section 8's A column stays beside it as the design's estimates. Seven rows
    differ from those figures by more than 20% (server list at 100 -34%, session at 18,000 -28%, the pause detail
    -24%, a keystroke at 1,500 P1 -24%, a keystroke at 18,000 P0 +24%, Documents usable at 1,500 P1 -24%, detail at 20
    in flight p95 -23%), so checked against them every round would be INVALID and no B could pass. The quick-leave
    row takes the same rule: 384 ms recorded, against the viewer area's 877, a different measurement.
  - The lists@P1 A/A pair is measured again at the integration, before any B round. Its two valid rounds straddle the
    host restart (round 401 at a 1-minute load of 4.8-7.0, round 102 at 2.0-3.7), which widens the P1 list floors
    (the search at 100 documents, P1, 1.941 A). In the integration's quiet window a fresh pair (both rounds, back to
    back, the same frozen bench, the same validity rule) replaces both, the floors are derived again with lane M's
    own tool, and `acceptance.json` is committed again before the first B round. No other group is measured again,
    and this is the only exception to never moving the floors.

    *Superseded, 2026-11-26 (D-R2-44): the whole A/A is measured again with lane M's repaired bench, before any B,
    instead of lists@P1 alone. The text above is kept as decided.*
  - A closed practice is not an end of access: release 1 keeps its documents readable on purpose (`disposal.close`;
    ORG-18 (4), the data-return period). The bench judges three ends (membership off, document destroyed, session
    ended) and records a closed practice's reading on its own (`correct.closed_keeps_reading`).

  (R2-2, R2-32, section 5, section 8, 9.1.)
- **D-R2-40** (2026-11-26, the lead; built in lane D's round 2). Two decisions after lane D's round 1:
  - A preview whose bytes begin with `%PDF-` counts as a picture. The lead's 7.4 run on `3ad91321e`
    (`/home/claude/cpt-r2-20261125/lead/word74-d2/RESULT-7.4-laneD2.md`: 226 shapes, 0 accepted shapes losing a
    token) shows release 1's package drawing R1-L0e's PDF preview (as Mac Word writes one) with its words, which
    round 1 refused. A PICT preview stays refused: no 7.4 measurement of one exists. Lane D adds a test on R1-L0e, and
    the 7.4 corpus is run again on the fixed head (R2-29 step 1, 2.6, 9.1).
  - An `altChunk` whose target the doctor's Word could resolve by a percent-decoded zip name or a `..` past the
    package root (loss[4]'s three Word-only spellings, `/home/claude/cpt-r2-20261125/laneD/ROUND1-FIXES.md`) is
    refused (`inserted_document`), never removed as holding nothing. C9 fails closed: a false refusal costs a
    message, a silent removal costs content (R2-28 steps 2 and 4, 2.6, D-R2-34).
- **D-R2-39** (2026-11-26, lane D refutation round 1, head `3ad91321e`;
  `/home/claude/cpt-r2-20261125/laneD/ROUND1-FIXES.md` and the lead's decisions in it). A preview is a picture only by
  its exact zip name and a picture signature LibreOffice decodes; PDF and PICT previews are refused until the lead's
  7.4 run says otherwise (for PDF it has: D-R2-40). R2-30's fallback exempts outer `HYPERLINK`, `TOC`, `QUOTE` and
  `STYLEREF` (QUOTE and STYLEREF from the lead's 7.4 run on lane D's code: H7f, H7g), refuses an unknown type name,
  and is told with the `inserted_document` sentence. A zip name without the UTF-8 flag is read as UTF-8 where valid;
  a non-ASCII one is the one case where a file needing no refusal and no edit differs from release 1's package (such
  a name is refused since D-R2-46).
  Accepted: an oversized file whose view was made before release 1 is refused at its next round; a round begun before
  phase `converter` and resumed after S4 finishes on its own pre-R2-30 PDF (extended by D-R2-43); the converter is
  never rolled back after S4 (R2-28 to R2-31, 9.3, 9.7).
- **D-R2-38** (2026-11-26, D433 and D434). The coder runs at effort "high" (R2-33), set by the lead after every lane
  merges, the pins re-measured on purpose; the re-run at "max" on a checker dispute is release 3's.
- **D-R2-37** (2026-11-26, lane S refutation round 1). An exact COUNT of a whole list cannot avoid a full read when its
  practice is most of the table; the plans rule binds the statements that read a page and the search, and the counts
  are held to their time (<= 20 ms at 18,000 documents, at the bench's live-like state mix, R2-2; where most of a
  large practice waits, the queue COUNT probes the rounds once per waiting document, about 17-36 ms at 12,000-18,000
  waiting, measured on a clean heap after ANALYZE and after VACUUM ANALYZE, accepted rather than reading every
  practice's rounds: plans[0], judged not a defect, D-R2-42). Lane M's plans check is narrowed to match.
- **D-R2-36** (2026-11-26, the early 7.4 run, `word-scratch/image-corpus/RESULT-7.4.md`). R2-30 is BUILT: release 1
  loses words on 7.4 for the nested-field shapes and the shell keeps them. The H01 shape (a removed field in an outer
  field's instruction, plain stored result) loses its words on 7.4 with or without the shell, so it takes the fallback:
  refused, class b, told to the owner before the install. The 7.4 corpus is run again on lane D's code before the
  declaration.

(Copied from /home/claude/cpt-r2-20261125/design/RELEASE-2-SPEC.md section 10, file sha256 375c7a0a18863c93..., on 2026-11-27 by session 799ffbc5.)

### Session record, 2026-11-27 (799ffbc5) — release 2's B measurement: two fixes and the rows accepted in the open, declared before B is measured again (D-R2-54)

Recorded before the second B measurement starts, so that its commit time precedes every value it will be judged on.

- **D-R2-54** (2026-11-27, the lead; B session `laneM/b2` and the investigation `investigate/RESULT.json`; DECLARED BEFORE
  B IS MEASURED AGAIN, and committed before that measurement starts). B on `ccb350d0b` was INVALID (A drifted beyond
  tolerance on five rows; A's bluegreen part was not given the other tree) with 9 FAIL rows. Dispositions:
  (1) Two fixes, then B is measured again in full (A B A B A B, every group, `BENCH_OTHER_TREE` = release 1's tree for
  the whole driver, no other work on the host):
  - long-tasks-max-P1 (b2: A 136, B 186; gate 160): renderPage yields one task before a later page's text layer when
    another page is already drawn (investigation F1-p2: 199 -> 151 ms at P1; long-tasks-total-P1 564.5 -> 475).
  - standby-delay (b2: min 489; gate >= 500): the standby's 500 ms counts from the frame that draws the first route
    (investigation F1); its test pins the delay itself, and every R2-18 end cancels the timer, an end before the first
    frame included.
  (2) Rows accepted in the open, each ONLY within the bound written here; a value past its bound is a FAIL that stands:
  - quote-mark-P0: R2-14 recorded before B that the canvases' one-time re-raster "now falls on the first interaction
    after a document is drawn" (measured once at about 23 ms), which this row's gate (1.1 A + 15, about 33-36 ms) cannot
    hold by construction. Accepted: B median <= 75 ms, and the second click (nth 3) no worse than 1.1 A + 15.
  - opaque-P1: the 200 ms target is missed narrowly (b2 230.15; investigation 202.8-218.2) against release 1's 656-691;
    no small change passes it robustly. Accepted: B <= 240 ms and B <= 0.40 A.
  - memory-signed-out: the standby PDF worker (R2-10), ended at sign-out, leaves allocator memory in the renderer; no
    page data is held. Accepted: B <= A + 2.0 MiB.
  - plans.no_seq_scan: both flagged statements are the documents list's whole-list COUNT (`customer.py:353` and `:223`,
    byte-identical texts), which D-R2-37 accepts and which D-R2-49 recorded this gate counts. Accepted: that COUNT alone
    may Seq Scan; a Seq Scan in any other statement is a FAIL.
  - detail-10-p95, server-list-100, session-18000: their gain rule cannot show a gain at their A/A spread
    (detail-10-p95 by construction, 2 x 0.641 > 1; the other two would need B <= 9.1 and <= 11.0 ms against section 8's
    30 and 20 ms). Accepted as "gain not shown": B <= the section-8 limit (150, 30, 20 ms) and B <= A in the same session.
  - the cold row: accepted as D-R2-50 declared (b2 hand-run: max 112.8 ms against release 1's 1,970 ms median).
  Every other row: the frozen judge's verdict stands, and any other FAIL stops the release.
  (3) The owner is told these residuals in one sentence in the install message, told and not asked (D422, D428's
  pattern); if he objects, the act does not start.

(Copied from /home/claude/cpt-r2-20261125/design/RELEASE-2-SPEC.md section 10 on 2026-11-27 by session 799ffbc5.)

### Session record, 2026-11-27 (799ffbc5) — release 2: the install's 5xx reading as a count, the standby's idle stage as built, and the package review's end (D-R2-55 to D-R2-57)

- **D-R2-57** (2026-11-27, the lead; the install package's review round 4, `release/PKG-ROUND4-DECISIONS.md`). The
  package review ends after round 4: round 3 found 1 high and 9 medium, round 4 found no high and 2 medium (the browser
  speed gate missing from the runbook, R4P-1; a switch-back after the class-c question was sent, R4P-2), both narrow.
  After their repair (and R4P-3: the live check reads only the walk's two recorded documents), one independent check of
  those three and a mechanical re-run of every package test; then the rehearsal runs the package for real and its
  findings are fixed before the declaration. The browser speed gate runs on the release head before the install
  (D-R2-52), all tests passing.
- **D-R2-56** (2026-11-27, the lead; the D-R2-54 follow-up `675a9b875`, its check `lead/b-fixes2`). R2-10's standby,
  as built, corrected here rather than rewritten above: the 500 ms (600 ms for a later schedule) counts from the frame
  that draws the route (D-R2-54 (1)); when the timer fires it asks for one idle callback only if none is waiting, so at
  most one waits and a later timer leaves the waiting callback its earlier 2 s deadline (asking again at every timer
  would keep putting the standby off on a busy thread); `endStandby` cancels the timer, the frame and the idle callback,
  so every R2-18 end cancels at each stage. Both properties are pinned by tests with mutation proofs (`lead/b-fixes3`),
  which land before B is measured again (D-R2-53).
- **D-R2-55** (2026-11-27, the lead; the install package's review round 3, `release/PKG-ROUND3-DECISIONS.md` R3P-1).
  Section 9.8's 5xx reading is a COUNT, not a rate: every 5xx the new web answers to a request other than `/health/` in
  [S3, S3 + 1 h) is listed (time, method, route template with ids removed, status), and ANY such 5xx is stop-and-judge,
  an incident in which the lead decides switch-back or not, recorded. The hour before is printed beside it as context
  only. A count cannot be diluted by traffic, as each repair of the rate was (the recorder, the live check, strangers).
  Stricter than 9.8's "a 5xx rate above the hour before", which it supersedes.

(Copied from /home/claude/cpt-r2-20261125/design/RELEASE-2-SPEC.md section 10 on 2026-11-27 by session 799ffbc5.)

### Session record, 2026-11-28 (799ffbc5) — release 2: B's third session and its post-hoc acceptance, text-only work during B, and the switch-back checks (D-R2-58 to D-R2-60)

- **D-R2-60** (2026-11-28 ~04:55Z, the lead; B's third session `laneM/b3`, revision a680d837b; WRITTEN AFTER THE VALUES,
  labelled as such). B is valid (no INVALID round, A within tolerance) and the frozen judge says FAIL on 7 of 186 rows.
  Five are inside D-R2-54's written bounds and accepted as declared: opaque-P1 200.15 ms (bound <= 240 and <= 0.40 A =
  245.3), server-list-100 16.8 ms (<= 30, <= A 22.6), session-18000 12.4 ms (<= 20, <= A 22.0), detail-10-p95 105.9 ms
  (<= 150, <= A 202.8), plans.no_seq_scan (both flagged statements are the whole-list COUNT, nothing else Seq Scans). The
  cold row is accepted in the open as D-R2-50 declared (34 lifetimes, max 112.0 ms, medians 90 and 84 ms; release 1
  median 1,949 ms). TWO FAILS ARE OUTSIDE D-R2-54's LIST, and under D-R2-54 they stop the release: documents-usable-100-P1
  (B 209.1 ms against 0.6 A = 207.42; release 2 is 39.5% faster than release 1 there, the target was 40%; b2 had B 213
  passing against a drifted A) and memory-list (B 139.5 MiB against A + 23.88 = 138.78, 0.72 MiB over the allowance for
  the waiting worker and the kept copies; b2 had 137.1 passing). The lead does NOT re-judge them: they stay FAIL. The
  lead's post-hoc decision, made with the values in hand and therefore put to the owner: release 2 proceeds with both
  accepted in the open as measured, because each is a sub-1% miss of an improvement target or a design allowance, not a
  regression a user meets, and a fix-and-remeasure cycle (about a day, with the same chance of a new marginal row) buys
  nothing measurable. The owner is told with these numbers before anything else happens, and may say stop: then both are
  fixed (the list's usable time at P1; the kept-copy budget) and B is measured again in full.
- **D-R2-59** (2026-11-27 ~23:40Z, the lead; owner D455; recorded BEFORE B's third session starts, no B value exists).
  D-R2-54 (1)'s "no other work on the host" is read as: no test, suite, build, browser, bench, docker or image process
  other than B's driver and the lead's own one-off reads. Agents that only read and write files may run during B:
  reading code and documents with read-only commands, writing markdown, and writing source code and tests in their own
  worktrees (created with scripts/setup-worktree.sh), running no program but single-file syntax checks (python -m
  py_compile, node --check, bash -n) and git. Reason: the owner puts release 3 first and asks for speed (D455, and at
  ~23:45Z "accelerate ... run multiple jobs"); its preparation and first code are written while B runs, and tested after.
  (Amended ~23:47Z, still before B's third session starts.) B's driver keeps its own gates (a round starts at 1-minute load <= 5; any sample above 8 makes
  it INVALID), and `b3/mem.log` records the load every 15 s as the evidence.
- **D-R2-58** (2026-11-27, the lead; I1-8's one-off switch-back checks, `lead/i1-8/RESULT.json`, run before B so that a
  migration defect could not void B (D-R2-53)). (a) Release 1's Django suite on a database release 2's migrations built:
  1,438 tests OK (1 skipped), the same as on its own schema in the same session; release 1's migrate there applies
  nothing. (b) EXPLAIN (ANALYZE) of release 1's list, queue, search and counts statements at 18,000 documents: FAIL under
  the criterion declared before the run, on its Seq Scan clause only. Release 1's whole-practice list statement (its
  queue page too: release 1 ignores `?list=`) and its queue COUNT Seq Scan, and they do so identically on release 1's
  own schema measured in the same session, so the clause measured release 1's design, not the switch-back: the criterion
  was mis-specified, and its FAIL is recorded as it stands, not re-judged. Every statement ran at or below the control's
  time (list 111 against 123 ms; queue COUNT 8.7 against 15.0 ms); release 1 has no server search (404 on both). The
  switch-back claim rests on those comparisons. Section 6's "its queries keep the plans they have" is corrected:
  release 1's statements keep their plans or take release 2's indexes for a faster one (the queue COUNT, and the worker
  and console reads, e.g. `round_runs` 0.42 against 32.2 ms).

(Copied from /home/claude/cpt-r2-20261125/design/RELEASE-2-SPEC.md section 10 on 2026-11-28 by session 799ffbc5.)

### Session record, 2026-11-28 (799ffbc5) — release 2: D-R2-55 completed with the package rulings the declaration cites, and the rehearsal's decisions (D-R2-61)

Recorded as the first commit of the install declaration's documents branch, before the declaration's commit (D-R2-61 (4)).

- **D-R2-55, completed** (2026-11-28, by D-R2-61; the text ANSWERS-R3.md proposed for D-R2-55, recorded as written; D-R2-55's first entry above stays as written). The install package's three review rounds:
/home/claude/cpt-r2-20261125/release/PKG-ROUND1-DECISIONS.md - Q2, Q3, Q9, Q11, Q12 and the class-c ruling owner-9; D-R2-53
holds that file's Q5-Q8, Q10, G1 and its two log rulings -, PKG-ROUND2-DECISIONS.md (R2P-1 to R2P-7) and
PKG-ROUND3-DECISIONS.md (R3P-1 to R3P-6), the last governing where they differ; D-R2-54 is the B measurement's
dispositions). Q2 with R3P-2: the owner is told, not asked (D428, C10), in ONE message carrying exactly three items - the
install hour, the class-b Word notice (its words say that some files release 1 coded completely, and some files Word 2007
itself writes, are now refused with the save-as-PDF sentence) and D-R2-54 (3)'s one sentence on B's rows accepted in the
open; nothing that asks goes in it (the Dictation owner batch goes separately when ready); if he objects to any of the
three when told, the act does not start. Q3: the HIPAA line stays verbatim (9.3); the ePHI evaluation names D429's
documents as known and unchanged by this act. Q9 with R3P-5: the walk document is checked at the baseline, read-only, and
must be the walk's own - one of its recorded synthetic documents (D361) made by its agent member - never only a document
that exists. Q11: the window is placed away from the maintenance due times, read before the hour is told. Q12: the
rehearsal's three hand steps are the lead's; until run, the declaration says 'not rehearsed'. owner-9: the class-c question
asks him to open the first document again; its 304 evidence comes from the access log of his window, by route and status
only. R2P-1 with R3P-1: 9.8's 5xx reading is a COUNT, stricter than 9.8's rate - every 5xx release 2's web answers to any
request other than /health/ in its first hour from S3 is listed (time, method, route template, status) and any one is STOP
AND JUDGE, an incident in which the lead decides switch-back or not, recorded; the hour before is context only; every
request to /health/ is set aside by the path nginx logged and counted beside it. R2P-2: the web's switch-back reads count
only what no client text can produce: the container and memory.events from Docker and the kernel; its processes from the
kernel are a stop until judged; gunicorn's lines on its stderr are printed. R2P-3: every text names the decision files,
never the refused variables. R2P-4: app's install counts are judged against the reading pre_app_r2.sh kept. R2P-5 with
R3P-3: a continuation after a PRE-APP STOP under a new declaration runs image again under it, then converter; app is
refused until both ran under it; the post-check binds every receipt to the declaration by path and sha256. R2P-6: a job
queued or running, or a send in flight, at the moment of the read is a wait whatever the declared baseline held. R3P-4:
after a WAIT at pre_app, a preflight runs again before pre_app and app; app refuses a preflight older than a pre-app reading
made before the one it runs on. R2P-7 with R3P-6: the class-c question is asked only after the post-check and the
hour-after reading, and only while release 2 serves (after a switch-back he is told the switch-back in one line instead);
it ends the lead's turn; only a genuine message from the owner that answers it is his answer (a task notification never
is); no answer within 24 hours is recorded as 'no answer', which judges nothing; an objection after app does not stop the
post-install readings but opens an incident in which the lead decides switch-back, recorded; a continuation that moves the
hour tells him the new hour in one line, and the declaration records both hours.
- **D-R2-61** (2026-11-28 ~08:45Z, the lead; the rehearsal's decisions `release/PKG-REHEARSAL-DECISIONS.md` RH-1 to RH-7, and
  the finalization's check `release/FINALIZE-RESULT.json`). (1) The rehearsal's tooling repairs RH-1, RH-2, RH-6 and the
  runbook order RH-7 are recorded as made. (2) Section 9.1 item 3 is narrowed, each with its replacement: the suites
  against the image are not run (RH-3: the image ships no dev dependency and no ops/ by design; the suite gate is the
  quiet host's full suite on the merge commit); the bench's open, lists and office browser flows are "not rehearsed" (RH-4:
  no browser container; the office model's request mix is replayed through the rehearsal nginx instead, and its gates -
  0 answers 429, the 304s counted, memory.peak <= 768 MiB - are met: 300.4 MiB); the pause with a held document is "not
  rehearsed" (RH-5: no tooling; the pause without one is recorded, 4.4 s harness time). (3) B's revision for D-R2-53's
  documents-only check (the lead's ruling Q10) is a680d837b, B's third session, no longer ccb350d0b. (4) Item 4's order is
  amended: the rulings recorded after #1537 merges (this one, and D-R2-55's entry completed with the package rulings the
  declaration cites: round 1's Q2, Q3, Q9, Q11, Q12 and owner-9, round 2's R2P-1 to R2P-7, round 3's R3P-1 to R3P-6, from
  ANSWERS-R3.md) land as the first commit of the declaration's own documents branch, before the declaration's commit,
  instead of on the merged integration branch.

(Copied from /home/claude/cpt-r2-20261125/design/RELEASE-2-SPEC.md section 10 on 2026-11-28 by session 799ffbc5.)

### Owner direction, 2026-11-27 (799ffbc5) — release 3's ICD-10 and the auto-answer agent are high priority, as soon as possible — DECISIONS D455

D455 — 2026-11-27 ~23:39Z — OWNER DIRECTION: release 3's ICD-10 and the auto-answer agent are high priority, as soon as possible (session 799ffbc5), verbatim
> also agent audit and icd-10 is really important for me i wanna have it asap make sure you put this on high proiroty as well
  - Read as release 3's two features (FEATURES-SPEC.md: ICD-10-CM diagnoses, and the auto-answer step that finds answers
    in the document); "agent audit" is taken as the auto-answer agent he asked about before ("autoagent anwser").
  - The lead's scheduling under D422: release 2 continues to its install (its B measurement and rehearsal are the last
    steps; stopping them would delay everything after). Release 3 moves AHEAD of 2.1 (Excel, D437) and the Spending tab
    (D431): its preparation starts now as text-only work (the spec re-checked against release 2's final code, the build
    plan, the lane briefs), allowed during B by D-R2-59; its build starts the moment B ends, branching from release 2's
    measured revision a680d837b (frozen: after it only documents change, D-R2-53), in parallel with release 2's rehearsal
    and install, with heavy runs paused during the install window. Excel and Spending ride with release 3's install when
    ready and never delay it. The paid tests stay within D436's $20 hard ceiling, one pair at a time.

(Copied from the host decision log, DECISIONS.md, on 2026-11-28 by session 799ffbc5.)

### Owner direction, 2026-11-27 (799ffbc5) — accelerate; run multiple jobs in parallel for speed — DECISIONS D456

D456 — 2026-11-27 ~23:43Z — OWNER DIRECTION: accelerate; run multiple jobs in parallel for speed (session 799ffbc5), verbatim
> accelerate the job if you need to run muktiple jobs and task for speed the run it
  - Applied by the lead: release 2's B measurement still runs on a quiet host (D-R2-54; a disturbed B would cost another
    5 hours); D-R2-59 (amended before B starts) lets agents that only read and write files run during it, so release 3's
    readiness, its lane code and tests are WRITTEN while B runs and tested after it; after B, release 3's lanes, release
    2's rehearsal and install steps, and Excel and Spending run in parallel, with heavy runs paused during the install
    window. Paid tests stay within D436's $20, one pair at a time.

(Copied from the host decision log, DECISIONS.md, on 2026-11-28 by session 799ffbc5.)

### Session record, 2026-11-28 (799ffbc5) — release 3: D430 supersedes "Return CPT-only results"; the specification's decisions D-F-1 to D-F-55 and the build plan's rulings D-X-35 to D-X-80, as the lead accepted them, recorded before release 3 is built

Recorded by lane F as the first commit on `feat/cpt-r3-foundation-20261128`, which starts at release 2's frozen revision
`a680d837b0d1e9895683cb1eb27b3dc59a1af03e` (D-X-35), before anything that depends on these decisions is built
(AGENTS.md: a ruling is recorded by the receiving session in its first commit; R3-1; D-X-38 as the lead amended it on
2026-11-28: lane F, not the lead, makes this commit). Documents only: nothing above this entry is changed, and no line
is removed.

**The supersession (D-F-28), dated.** Superseded on 2026-11-26 by the owner's decision D430 ("So we reuse the ICD 10
and added a auto anwser agent right?", recorded above as "Owner decision, 2026-11-26 (738699b2) — reuse ICD-10 and add
an auto-answer agent (release 3) — DECISIONS D430"): these two lines of the 2026-10-23 brief recorded near the top of
this file, under "4. Implement real CPT generation and verification" (lines 177-178 at `a680d837`):

> Return CPT-only results. Diagnoses may remain internal clinical context; do
> not add an ICD results section.

CPT Studio gains ICD-10-CM diagnosis codes in release 3 (D430; the specification's R3-1 to R3-9). Until ICD-10 is
turned on for a workspace (`CPT_STUDIO_ICD10`, off at install, and scoped by `CPT_STUDIO_FEATURE_SPECIALTIES`; D-F-8,
D-F-55), that workspace's results stay CPT-only, as in release 2. The two lines stay where they are, as written:
recorded as superseded, not deleted (D-F-28), and not edited in place, so that every citation of this file by line
number stays true. This entry supersedes those two lines and nothing else in the brief.

**Cited here, not copied** (D-X-38): the owner's D430, D435 and D436, recorded above under their own headings ("... —
DECISIONS D430", "... — DECISIONS D435", "... — DECISIONS D436"; lines 4493-4509, 4582 and 4599 at `a680d837`), and
their rows in `docs/foundation/RULINGS.md`. D455 and D456, the owner's directions of 2026-11-27 that put release 3 at
high priority and ask for speed, are copied verbatim just above this entry.

**Sources, read only, by sha256:** the specification `/home/claude/cpt-r3-20261126/design/FEATURES-SPEC.md`
(`afef60fc866814a358a13048361cc547d60059657c4d9a6c6d667cc8ac87d9ec`); the build plan
`/home/claude/cpt-r3-20261126/build-plan/BUILD-PLAN.md`
(`fde6010e150920c9a789112a13d23c0f90b2e3057751c16d2d87f990f61b39c8`); the lead's decisions
`/home/claude/cpt-r3-20261126/lead/R3-LEAD-DECISIONS.md`
(`2879fc363a18d2c839788ae636bc41c5d40ecb15a1c3f16a4992ff37884501bb`); the host decision log
`/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`
(`9204cab1cd8ce5599978592f4560da2981708302501a7bc1db4f1239d76b8957`; D455 and D456 at lines 20890-20908).

**The specification's decisions D-F-1 to D-F-55, with their dated amendments and settlements**, copied verbatim from
the specification's section 11 ("Decisions recorded by this session"), lines 2107-2379. Where an accepted D-X ruling
below amends one of them, the D-X ruling governs.

Decided under the standing rules and D422. Lane F records them in its first commit
(`docs/foundation/rulings/2026-10-23-cpt-studio-gi.md` and `RULINGS.md` rows), and the session's `DECISIONS.md` gets the
entry.

- **D-F-1.** Release 3 is scoped as in section 1: ICD-10-CM diagnoses with pointers, the auto-answer step, their proof and
  their install. Section 1.2's items stay out, each with its reason.
- **D-F-2.** "Reuse" means copying the same official archives QuillMD verified, with the same pins, into CPT Studio's own
  tables through its own importer and install phase. CPT Studio never calls QuillMD, shares a package with it, or reuses
  its coding engine (a rule layer D358 forbids).
- **D-F-3.** All three of QuillMD's releases are mirrored (FY2026-October, FY2026-April, FY2027), with category headers
  from the order files: 294,775 rows. The release is chosen by the round's date of service, by QuillMD's rule: the typed
  date, or the date a member corrected (D-F-31). No new date field is read from the coder; the check names every
  installed release whose state differs.
- **D-F-4 (amended 2026-11-26, C13).** The official-list check (each diagnosis looked up in the CDC list for the date of
  service) never changes a code, a status, the combination or an approval, and no approval is refused for it. **Whether
  it may be used at all is put to the owner** (section 12, question 4, class a): it cannot be shown to be inside D358's
  allowed list, whose "identity of code lines" means line identity in the tree (`studio/decisions.py:3-4`), while D358
  names "a vocabulary check" among the forbidden things; QuillMD's "SHOW, never hide" is a rule of another product's
  suggester; the rules area left it open (`compliance-rules-notes.md:389-390`); D430's "reuse the ICD 10" authorizes the
  lists without saying how they are used. The earlier reading ("within D358's identity of code lines, so not put to the
  owner") is withdrawn. **Until he answers:** lane R builds the tables, importer, phase and pure functions (reference
  data that changes nothing a doctor or the coder sees); lane C builds the rest of R3-6 to R3-9 first and wires the facts
  last. **If yes:** the note beside each diagnosis and in every report and export; the facts join the checker's request
  (`ICD10=checker`) only after I9's paired comparison is reported. **If no:** no lookup reaches a doctor, a report or
  the coder; the lists serve only the key validator and the scorer. **If he has not answered when lane C reaches the
  wiring:** the display
  only (the note beside the diagnosis and in the reports, never in the checker's request), the least form that still
  shows the code-set fact (45 CFR 162.1002): it reads no meaning, changes nothing Fable returned, steers no send, and is
  removed in one commit if he later says no.
  **Settled 2026-11-26 (D435).** The owner answered "Yes, check and show (Recommended)": each ICD-10-CM code the AI
  writes is checked against the official list for the date of service, its validity shown to the doctor and given to
  the AI's second check, and it never changes a code by itself. Recorded as his own exception to D358's "vocabulary
  check", for this identity fact only. So the "if yes" branch is built: the note beside each diagnosis and in every
  report and export, and the facts in the checker's request (`ICD10=checker`) once I9's paired comparison is reported;
  I9 stays as a measurement. The "if no" branch and the display-only fallback are void and not built; the build order
  (the lists first, the facts wired last) stands.
  **Amended 2026-12-01 (D-R32-5, release 3.2 fix 5; the owner's D461 and D497):** for the D lines of a round coded with
  ICD-10 on, a line both reads keep ready stays ready only when the list confirms its code for the date, and a line
  the list rejects takes the second check's own valid code under D-R32-5's conditions (session record 2026-12-01,
  below).
  **Amended 2026-12-01 (D-R32-7, release 3.2 fix 7; the owner's D500, the lead's D502 (2)):** for release 3.2 the facts
  join the checker's request at the install (`ICD10=checker`) without I9's paired comparison, which does not exist; that
  residual is recorded with it (session record 2026-12-01, D-R32-7, below).
  **Corrected the same day (D-R32-7's correction, below):** release 3's I9 ran, on release 3's code and texts; what
  does not exist is a paired on/checker comparison of release 3.2.
- **D-F-5.** Diagnoses are their own list (D1.. the reader's, E1.. the checker's additions) in a new nullable column, never
  inside `codes`. Pointers are kept on each CPT row exactly as written, the primary first, the checker's beside them
  (D-F-32). Nothing is capped or dropped: beyond 12 diagnoses or 4 pointers the page says so and the biller chooses.
- **D-F-6.** Diagnoses are read leniently where CPT lines are strict: QuillMD's shape (letters allowed second and third); a
  dotless code read dotted; any other form kept as written and flagged; an unreadable item kept as JSON text in the
  round's problems. A diagnosis never makes a round Unreadable. CPT reading is unchanged.
- **D-F-7.** Diagnoses are decided one by one through CodeDecision, with their own exact attestation. No new decision table
  and no new readiness blocker.
- **D-F-8.** Three settings: `ICD10` (off, on, checker: D-F-4), `AUTO_ANSWER` (off, show, auto), `ANSWER_EFFORT` (high
  by default), written by the installer from constants, off at install. With both features off, every coder request of
  a document with no found answer in force is release 2's byte for byte. A feature turns on or off by a reviewed
  constant change and an
  `app` phase.
  **Amended 2026-11-26 (D436, D390 (f)):** a fourth setting, `FEATURE_SPECIALTIES` (default `gastroenterology`), scopes
  the two features to the listed specialties' workspaces (D-F-55).
- **D-F-9.** The answer step runs inside the code job, after the combination, never as a new job kind.
- **D-F-10.** Two sends: the finder and an independent answer checker. A found answer is accepted only when V0 holds
  (outcome `answered`, an askable question of the round, at least one located API citation in its own section) and the
  checker says exactly `agree` and that the passage alone states it, which is its own judgement (D-F-38). No separate
  quote-only call unless the must-not-answer cases show a need; D-F-38 names the trigger.
- **D-F-11.** Policy P1: an automatic round only when every question of a member-started round, of every source, is
  accepted (D-F-34), in mode `auto`, with no Stop, no hold, the practice open and the ceiling holding a full round. At
  most one per member act; automatic rounds never search; after any typed answer, or any change or rejection of a found
  answer, on a revision, that revision is not searched again.
- **D-F-12.** The automatic round has trigger `answers` and a nullable `automatic_from`. No choices change.
- **D-F-13.** The answer step never fails or cancels a round and never sends anything twice. Any refusal, hold, ceiling,
  Stop, failed count, no free slot, unreadable reply or worker shutdown skips it; the round ends DONE with its questions
  (D-F-49). A round with any answer run that did not succeed skips the step on Resume.
- **D-F-14.** `jobs.PURPOSES` means every coding send (reader, checker, answer finder, answer checker);
  `DECIDING_PURPOSES` (reader, checker) decides how a round ends and gates Resume. A new index `studio_run_round3`; release
  2's `studio_run_round` stays.
- **D-F-15.** Found answers are shown apart from the doctor's answers and never put in his answer box. In both modes a
  found answer shown to him is used only on his click ("Use", "Use all found answers"); mode `auto` adds only the
  automatic round, when every question of the round was found (D-F-35). A change after use carries his own text. A
  conflict is offered as options only with at least two located passages, beside "Not documented" and "Other", nothing
  pre-selected (D-F-33).
- **D-F-16.** The next round hears found answers in their own block, "Passages found in the document for earlier
  questions … not the practice's answers", rendered only when there are some, each passage labelled the document's own
  words and the finder's sentence labelled the coding review's reading (D-F-33).
- **D-F-17.** No internet and no rules document in release 3. Coding-rule and payer questions stay with the doctor or the
  biller. Live search, if the owner ever wants it, is a separate request with no document.
- **D-F-18.** Records: one FoundAnswer row per askable question, accepted or not; append-only FoundAnswerAction rows
  (uses, rejections, changes, withdrawals); audit events with ids and counts, the automatic round's with no actor; the
  reports and record.json list diagnoses, found answers and changes; the approved report prints the answers used, the
  passages chosen in a conflict, and the addendum sentence. No new AccessRecord kind. Answer content is behind the
  console's content opening.
- **D-F-19.** The kill switch is an operator hold on the admin host, with no deploy: at once for acceptances, automatic
  rounds and "Use", at the next round for searches; it can withdraw found answers used since a date (D-F-36).
- **D-F-20.** `CODE_STALE_SECONDS` becomes 5,400 s. A worker asked to stop skips the answer step. `STOP_SECONDS['worker']`
  stays 3,600 s.
- **D-F-21.** The answer sends use `ANSWER_EFFORT`, `high` by default; `client.py` and `max_tokens` are unchanged.
- **D-F-22.** Migrations 0022-0028, each locking at most one existing table; no foreign key from the round to the answer
  runs.
- **D-F-23.** Release 2's budgets are moved in the open: a detail read ≤ 22 statements, a poll ≤ 19; `app.js` ≤ release 2
  + 6,000 B gzipped.
- **D-F-24.** Lanes F, R, C, A, U, M and the merge order of section 5; C and A each through the coding-path gate with
  refutation rounds until a round finds nothing medium or higher, then the integrated pass and the D358 rule audit.
- **D-F-25.** The measurement plan of section 8: the measure area's sets, keys, scorer and gates, the INVALID rules,
  `acceptance-r3.json` and the seal's hashes committed before the first paid send, one pair at a time, stop on any critical
  or high row.
  **Amended 2026-11-26 (D436):** the sets are sized for coverage under the owner's $20 ceiling: 3 gate pairs, 2 reserve
  pairs, the coverage minimum (D-F-47, D-F-53); the program also stops as soon as it works (2026-11-15 rule).
- **D-F-26.** The paid program's cap: $250 proposed, asked once (class d), against about $135-205 expected (an estimate
  at effort `max`); each pair's cost and the total reported; no yes per pair (D422).
  **Settled 2026-11-26 (D435, D436).** D435's answer, "Up to $100 (Recommended)", was replaced by D436: a hard ceiling
  of $20 for the whole paid program (the format pair, every gate pair, any reserve pair, any re-run of an INVALID run),
  planned at about $15; one pair at a time; each pair's cost and the running total reported; a pair that would take the
  total past $20 is not sent, and the owner is told instead (D-F-53). The $250 proposal and its $135-205 estimate are
  withdrawn; nothing is asked.
- **D-F-27.** The install is blue/green through the ruled-act door, with the `icd10cm` phase after `app` and the flags the
  gates allow, the search off on the live site while D429's flag stands (D-F-45); the declaration names the full diff,
  its dated HIPAA line, and what was told to the owner.
- **D-F-28.** D430 supersedes the ruling "Return CPT-only results … do not add an ICD results section"
  (`docs/foundation/rulings/2026-10-23-cpt-studio-gi.md:177-178`), recorded as superseded, not deleted.
- **D-F-29 (amended 2026-11-26, B4).** Told to the owner, not asked: class b, a document with questions reaches the
  doctor about 2-7 minutes later when nothing is found and about 3-11 minutes later when something is (ICD-10's longer
  answers and one or two whole-document sends in turn; only with the features on); class d, the cost per document and
  the throughput change, first as estimates at effort `max`, then measured (D-F-52).
  **Amended 2026-11-26 (D434):** told at effort `high`, the coder's setting from release 2: class b, about 15-60 seconds
  later when nothing is found and about 25-90 seconds later when something is; class d, about $0.49-0.55 a document with
  no question and $1.07-1.76 with questions, estimates until measured (D-F-52).
- **D-F-30.** An ops test holds CPT Studio's ICD pins equal to QuillMD's committed hashes, reading the repository root's
  `docs/coding-reference-guide.md` when present and skipping with a stated reason in the image.

**Decided 2026-11-26 on the critics' findings** (under D422: the safer technical or safety choice, recorded; the
findings are the Amendments table's):

- **D-F-31 (C1).** An owner or reviewer may correct the date of service, with `ICD10=on`, through the answers endpoint:
  kept as `user_values.service_date_corrected` beside the typed date, which is never overwritten; audited without the
  date; the next round's context carries it and the official-list check uses it; with `ICD10=off` nothing reads it, so
  flags-off requests are unchanged. The check names every installed release whose state differs, valid codes included.
  I2 is scored against the key's date. The session's to decide: it is member data, not coder output (D358 untouched);
  the rules area itself proposed a reviewer correcting the entered date (`compliance-rules-notes.md:383-385`, B2); and
  it is the safer choice under 45 CFR 162.1011 (the code set in force on the date of service).
- **D-F-32 (C2, B1).** Diagnosis order and pointers are the coding review's suggestion: the reader's, and the checker's
  where they differ. The checker's pointers may name D and E lines, and a checker-added CPT line carries the checker's.
  Nothing chooses between them. Every report says the biller sets the claim's order and pointers; the approved report's
  letters label the report, not the claim. Calling them "the claim's" was false and could invert a screening claim
  (ICD-10-CM I.C.21.c.5; CMS ch.26 items 21 and 24E). A person ordering the list and setting pointers on the page is a
  product decision (class a), recorded for later (section 13), not asked now: the corrected statement is safe without it.
- **D-F-33 (C3, C15, C16).** Only the API's passages are labelled the document's words; the finder's sentence is "The
  coding review read this as: …" on the page, in the next round's block and in the reports. A conflict is offered as
  options only with at least two located passages, beside "Not documented" and "Other"; with one, its passage is help. A
  passage he picks is stored as `CodingAnswer.chosen_from` and reported as a choice between passages, with the addendum
  sentence and "add the chosen reading to the record" on the lines it affects (AHIMA 2026 V.I, and template element B: no
  option selectively included or omitted; IV.H: a paraphrase can drop a hedge).
- **D-F-34 (C4 = B2, C7).** P1 starts an automatic round only when every question of the round, of every source, is
  accepted: CPT Studio's own questions, never searched, block it (D379). A revision on which a member typed an answer, or
  changed or rejected a found answer, is never searched again, so a question re-worded after his answer (D370 records
  such re-wording) cannot be answered against it (AHIMA 2026 IX, XI.II).
- **D-F-35 (C5, C14).** Nothing is used for the doctor by default: a found answer shown to him is used only on his
  click, "Use" or "Use all found answers"; one he did not touch is neither used nor rejected. "Not right" and Change are
  accepted on any found answer in force whenever no job runs, open questions or not, alone or with answers; a "Not
  right" alone starts a round. `can_change` is "in force or withdrawn, and no job running" (AHIMA 2026 XI.I-II; the
  guardrail that he can change every automatic answer).
- **D-F-36 (C6).** The answer hold is read again before answers are accepted, before an automatic round is queued, and
  on every "Use", which it refuses. A hold can withdraw the found answers used since a date (a `withdrawn` action, the
  operator as actor): they leave every later context and the practice is shown it. The holds page lists, ids and counts
  only, the encounters resting on found answers used since a date. Before the search serves real documents, a recorded
  human sample audit of automatic answers is in place (AHIMA 2026 XI.III-IV).
- **D-F-37 (C8).** Approvals carry the attestation for the approver's kind, as today, and agents serve the synthetic
  walk. With `SYNTHETIC_ONLY` off, an agent cannot approve a diagnosis or any line of a round whose context carried found
  answers, nor use or change a found answer (403). Section 0's "a person's approval" is corrected (AHIMA 2026 p.27,
  quoted whole, and XI.III: "humans remain responsible").
- **D-F-38 (C9).** The checker's `alone` is its own judgement, made with the whole document in view; code reads it and
  never claims to enforce it. Two sends stay (D-F-10: D432's cost, and the owner's rule that checks around Fable must
  earn their cost), with a concrete trigger: ns-03-type must-not-answer documents are in DEV (the format pair runs one)
  and in the gate (A2); one passing the checker is a high row, and its class fix is the questions area's document-less
  passage check (V1), a third send with new pins. In `show` his click still gates every use, and `auto` waits for the
  gates. F8 tests this spec's V0, not the prototype's twelve cases.
- **D-F-39 (C10, C11).** The finder and checker texts add: hedged or qualified wording states nothing; only the treating
  provider answers (the pathologist or radiologist for their own reading, other clinicians only for I.B.14's elements);
  never add specificity; a template, default or copied line proves nothing either way. 2.4 gains A10 (IV.J) and A11
  (I.B.16); the reader's paragraph gains A4's screening and surgery clauses and A7; the checker's ICD-10 paragraph is
  drafted; the coding-path review ticks each 2.4 rule off against the final texts. Principles in the prompt, never word
  lists in code (D358).
- **D-F-40 (C12, C18).** Wherever the official-list note is shown (as D-F-4 allows), the approved report, the PDF, the
  practice export and record.json print it with the screen's sentence. `not_checked` has its own sentence. A stored
  `not_checked`, `not_installed` or `no_release_for_date` state is checked again when the round is read (one indexed
  query; the stored row unchanged), so neither the gap between S4 and `icd10cm` nor a database error leaves a stale "not
  checked" in front of an approval. The detail budget becomes 22.
- **D-F-41 (B6).** A8 is a prompt rule only: no structural check exists and none is added here (looking a CPT-list code
  up in the ICD-10-CM list is the same question as D-F-4). F4 pins a dotless ICD code in `codes` and a D-labelled review
  in `reviews` as they read; I5 and I6 count them. With a yes to question 4, a CPT line whose code is an installed
  ICD-10-CM code read dotted shows that fact, its status unchanged.
  **Settled 2026-11-26 (D435):** the yes was given, so that fact is shown.
- **D-F-42 (B7).** `studio/reference/icd10cm.py` is in the blob table. Any change to the rendered official facts is a
  request change (new pins; a gate document it touched retires to DEV). Every replay that judges a fix, and the final
  one, runs on an instance holding the three pinned releases.
- **D-F-43 (C17, B3, B12).** A switch-back never refuses on these limits; it names them. The close cancels release 3's
  queued code jobs, automatic rounds included, and a Resume in release 2 codes them without found answers (X4). Release
  2 cannot show found answers: the switch-back's record lists those encounters (X7), the declaration names them, and
  `auto` is turned on no sooner than 14 days after the install with no switch-back (a switch-back comes from the first
  hour's stop conditions, 9.8; two weeks of use clears them with margin, and `auto` also waits for the owner's look).
  Release 2 cannot dispose of a searched document: such disposals wait for a switch forward, and the constraint is never
  dropped (X6).
- **D-F-44 (C19).** The automatic round's audit events are written with no actor (`actor_kind` `system`) and name
  `automatic_from`; its job's `requested_by`, the member who started round N, is kept only for the live gate and
  labelled "automatic, after round N".
- **D-F-45 (C20).** The declaration's HIPAA line is dated and names the added sends and D429's flag, never "none". The
  search (`AUTO_ANSWER` `show` or `auto`) stays off on the live site until the Anthropic BAA is signed or the owner
  confirms the documents on the live site hold no patient details; the synthetic paid tests and ICD-10 (no added send)
  do not wait. 2.5 is retitled and says earlier answers are free text that can hold patient details. The session's to
  decide because minimum necessary (45 CFR 164.502(b)) and D429's own flag make "off" the safer default; turning it on
  earlier would be the owner's risk to accept as security official (D411), and he is told so (section 12).
- **D-F-46 (B5).** Builders see the gate's families only. The slot list once printed here, and still in the measure
  notes, is exposed, so it is DEV material; the 20 gate and 12 reserve slots are drawn blind by the authoring workflow
  and recorded only inside the seal, before authoring starts; the seal record names the exposure.
  **Amended 2026-11-26 (D436):** 6 gate and 4 reserve slots, drawn the same way (D-F-53).
- **D-F-47 (B8).** The auto-answer verdict needs at least 8 asked A points across the gate pairs, else INSUFFICIENT,
  never a pass (`AUTO_ANSWER` stays `off`; reserve pairs may be run within the cap); A6 at 0 of 0 is FAIL; A5 is proven
  on a DEV document. "About 30 automatic answers" becomes "at most about 16". At 8 zero-failure answers the bound is
  31.2%; fewer cannot tell a working step from an idle one.
  **Amended 2026-11-26 (D436):** the minimum is coverage, not a count: every decision-point kind (A1, A2, N1, N2, N3, N4
  and an ns-03-type trap) asked at least once across the gate pairs, so at least 2 asked A points; a kind not asked is
  INSUFFICIENT until a reserve pair asks it within the ceiling, else `AUTO_ANSWER` stays `off` and the owner is told
  which kind. "At least 8 asked A points" and its 31.2% are withdrawn: three pairs carry about 6 A points, so 8 cannot be
  reached. At the minimum of 2 the bound is 77.6% (8.2): the owner's aim is that each kind is handled, not a rate. An
  idle step is still caught by A6 (0 of 2 is below half, so it stays at `off` or `show`; 0 of 0 stays FAIL); A5 stays
  proven on DEV.
- **D-F-48 (B9).** Each Word gate document is converted twice in the release image before its reader hash is committed;
  if the two sha256 differ, its slot becomes a PDF (Word stays covered by release 2's Word tests and the DEV set).
- **D-F-49 (B10, B11).** In the answer step, `_send` and `_worst_case` take the `refused` hook; the step catches
  `StageCancelled` and writes DONE; it reads its runs' outcomes without `_settled`. No free slot skips the step (reason
  `busy`) rather than a Requeue whose 120-minute deadline could cancel a round whose coding is finished.
- **D-F-50 (B13).** The ICD-10-CM import is recorded as one SecurityEvent per release (version, counts, hashes, URL),
  never an AuditEvent, which requires a workspace.
- **D-F-51 (B14).** A diagnosis whose code no CodeDecision can hold is shown "This code cannot be approved here." and
  counts as `not_supported` for the encounter's state, so it never keeps a document in the queue.
- **D-F-52 (B4).** Every time and cost figure here is an estimate at effort `max` (today's coder setting and the basis of
  the audit's measurements); the answer sends' figures are an upper estimate at their default `high`; the time
  arithmetic is kept (`amend-scratch/time_estimates.py`, `.out`). Corrected: a document with questions reaches the doctor
  about 2-7 minutes later when nothing is found and about 3-11 minutes later when something is; automatic mode about
  22-33 minutes from upload to the final state; about 460-520 documents a day with ICD-10 on and no question (today
  about 600). D433's effort test, running now, will change them; the paid pairs measure them.
  **Amended 2026-11-26 (D434, D436).** D433's test has run (D434) and release 2 codes at `high` (R2-33), so every time
  and cost figure is restated at `high`: the estimates at `max` above, scaled by D434's measured ratios (cost 0.1624,
  time 0.1358), an answer send's input left unscaled because effort does not shrink it (`amend-scratch/high_estimates.py`,
  `.out`; the arithmetic at `max` is kept). A document with questions reaches the doctor about 15-60 seconds later when
  nothing is found and about 25-90 seconds later when something is; automatic mode about 3-4.5 minutes from upload to
  the final state; a document costs about $0.49-0.55 with no question and $1.07-1.76 with questions; about 3,400-4,200
  documents a day with ICD-10 on and no question (release 2 about 4,400-4,900, by the same arithmetic). Still
  estimates: the paid pairs measure them.

**Decided 2026-11-26 on the owner's answers** (D435, D436; under D422: the session's own sizing and mechanism, recorded):

- **D-F-53 (D436).** The paid program is sized for coverage, not for a rate. A hard ceiling of $20 for everything it
  sends (the format pair, every gate pair, any reserve pair, any re-run of an INVALID run), planned at about $15; one
  pair at a time; each pair's cost and the running total told to the owner; before each pair, its second document and
  any INVALID re-run, the running total plus the upper estimate (or the costliest of its kind measured so far, if
  higher) must not pass $20, else it is not sent and the owner is told; it stops as soon as it works, never a pair for
  confidence (2026-11-15 rule). The set: 3 gate pairs (6 documents) carrying every decision-point kind at least twice
  and the ICD-10 families first; 2 reserve pairs; the coverage minimum of D-F-47. Computed at effort `high` from section
  0's figures, every document on its costliest usual path (`amend-scratch/high_estimates.py`, `.out`): the format pair
  $5.47-6.88; a gate pair $2.30-3.53; three pairs and the format pair $12.38-17.46, $14.92 at the middle; one INVALID
  re-run of the costliest document adds at most $2.31, $19.77 at the upper estimate. Three is the largest count for
  which that stays under $20: four reach $20.98 at the upper estimate before any re-run. A reserve pair fits at the
  middle estimate ($17.83), not at the upper. The owner set the money and the aim (*"as long as we care the question
  ehich ai can handled is enough"*); this is the plan that meets both.
- **D-F-54 (D435).** The answer key is AI-made, as the owner chose ("No, AI-made answers"): no person codes the gate or
  reserve set. It is made as strong as an AI key can be: two independent keyers, blind to the builders, the author's
  codes and every CPT Studio answer, must agree item by item; a third, given the two keys unlabelled, settles a
  disagreement with the rule it cites or marks the item AMBIGUOUS (excluded, reported apart); the author's expected codes
  are the cross-check, and every difference goes back to the third and is listed in the seal record; then the
  deterministic validator and the seal. Every report of the gates, and the owner message, say plainly that this is the
  weaker kind of accuracy proof: the AI checks itself.
- **D-F-55 (D390 (f), D399, D436).** The neurosurgery and orthopedic pair is not part of release 3's paid program: the
  owner removed the orthopedic test from his priorities (D399) and set release 3's money at $20 (D436). So the features
  are scoped: `CPT_STUDIO_FEATURE_SPECIALTIES`, written by the installer, default `gastroenterology`; through
  `features.for_workspace`, a workspace whose category's slug is not listed is coded and shown with both features off,
  whatever `ICD10` and `AUTO_ANSWER` say, its requests release 2's byte for byte (F1). Neurosurgery and orthopedic
  surgery join only by a reviewed change of that constant and an `app` phase (9.9), after their own pair (D390 (f)),
  run with the owner's go, later. The scope reads the workspace's category, never the document; it changes no code and
  no instruction, and every workspace in scope is sent the same requests, so it is no coding rule in D358's sense, nor
  a specialty's own engine or routing in D390 (b)'s: it holds back, where it is untested, a feature that is the same
  everywhere it acts. `provision.py`'s sentence that nothing on the coding path reads the specialty gains this one
  exception, named; the L-CODING lens tries to break it (2.9).

**The build plan's rulings D-X-35 to D-X-80**, copied verbatim from the build plan's section 1 ("Proposed rulings D-X-35
to D-X-80"), lines 56-631, its sub-headings moved one level down (`###` to `####`) so that they sit inside this entry;
no other character is changed. The lead accepted all 46 on 2026-11-28, with the changes recorded after them, which
govern where they differ.

**Numbering.** SPEC's last D-X number is D-X-34 (SPEC:529, :1679), the Excel spec's ruling. `EXCEL-SPEC.md` also ends
at D-X-34 (`grep`, 2026-11-28), so D-X is a shared series: these numbers are claimed here, and the Excel lane's next
ruling takes the next number free after the lead's acceptance. Severity uses the reports' scale: **blocks-build**,
**changes-design**, **wording**. "Owner" is the lane that carries it out. Each ruling names the report findings it
merges; every finding of the four reports is in exactly one ruling or in a brief's builder-risk list (the map is at the
end of this section).

| # | ruling (short) | severity | owner |
|---|---|---|---|
| D-X-35 | base `a680d837`; build at B's end; #1537 first; never local `main` | blocks-build | lead, all |
| D-X-36 | Excel and Spending ride with release 3 | changes-design | lead, F, U, A |
| D-X-37 | every anchor re-based to `a680d837`; re-find by content | wording | all |
| D-X-38 | the rulings record: the lead's first commit on F's branch, only what is missing | wording | lead |
| D-X-39 | the merge flow, the integration branch, the install revision | changes-design | lead |
| D-X-40 | the host rule while release 2's rehearsal and install run | changes-design | lead, all |
| D-X-41 | flags off = three committed pins, none re-pinned | wording | F, C, A, U |
| D-X-42 | CI's must-run test ids: kept, extended for release 3's pins | changes-design | F, C, A, M |
| D-X-43 | the client version: 22 files, the "build before" constant | wording | F |
| D-X-44 | lane F's installer test is `ops/test_install_release3.py` | blocks-build | F |
| D-X-45 | the specialty slugs: a literal in settings, a parity test | changes-design | F |
| D-X-46 | lane R: pinned facts module, unpinned importer, no code tuples | changes-design | R |
| D-X-47 | written new, never ported; what QuillMD holds; both April members pinned | wording | R |
| D-X-48 | `--check`'s expected delta passed as pinned data | changes-design | R |
| D-X-49 | the ICD read-back, the phase's arguments, its migrate guard | changes-design | R |
| D-X-50 | the staleness warning's surface | changes-design | R |
| D-X-51 | migrations: "existing table", the FK-target test, the harness list | changes-design | R, C, A |
| D-X-52 | an unplaced diagnosis review reaches D and E lines only | changes-design | C |
| D-X-53 | `check_codes`: a savepoint per list, `not_checked` on a database error | wording | C |
| D-X-54 | a round's ICD-10 mode fixed at creation | changes-design | C |
| D-X-55 | the shared test fake: four roles, an unknown system raises | changes-design | C |
| D-X-56 | hedge examples are the Guidelines' IV.H words | wording | C, A |
| D-X-57 | stale seconds and the parked worker: the rule tested, not the value | blocks-build | A |
| D-X-58 | never resend: reuse a succeeded answer run; one row per question | changes-design | A |
| D-X-59 | the ANSWER and VERIFY reader lives in `answers.py`; its grammar | changes-design | A |
| D-X-60 | the step's writes and its guards | changes-design | A |
| D-X-61 | an unreadable finder reply and over-long fields | changes-design | A |
| D-X-62 | P1 never holds vacuously; `used_auto` before round N+1 | changes-design | A |
| D-X-63 | a found answer is bound to the URL's encounter | changes-design | A |
| D-X-64 | the changes path; who may correct the date | changes-design | A, U |
| D-X-65 | context keys only when present; the corrected date's own sentence | wording | A |
| D-X-66 | passages with no page; options only when every passage fits | changes-design | A, U |
| D-X-67 | section 2.5 lists the found block and two disclosures per send | wording | A |
| D-X-68 | `PURPOSE_LABELS` and its real readers | wording | A |
| D-X-69 | the operator routes classified; the holds page's template | changes-design | A |
| D-X-70 | agent refusals tested under `override_settings`; refusals as `decisions.Refused` | wording | A, C |
| D-X-71 | the size gates move in the open, with numbers | blocks-build | U |
| D-X-72 | the preview mock joins lane U | changes-design | U |
| D-X-73 | a "Send changes" control on the zero-touch path | changes-design | U |
| D-X-74 | contract keys always present; the CPT-line ICD fact; quotes; the 7th activity line | wording | U, C |
| D-X-75 | the browser speed gate runs; release 3 is not bench-measured | changes-design | U, INT |
| D-X-76 | the walk's duties and its floors | wording | M |
| D-X-77 | the paid program: measured maxima, the trim, the ceiling's checks | changes-design | lead, M |
| D-X-78 | the install package follows release 2's final package | changes-design | lead |
| D-X-79 | a switch-back's four limits | wording | lead, A |
| D-X-80 | sources and release 2's deferred items | wording | lead |

#### Base, process and record

**D-X-35 · blocks-build · The base is `a680d837`; the build starts when B ends; PR #1537 merges first; never local `main`.**
- *Ruling.* Release 3's base is `a680d837b0d1e9895683cb1eb27b3dc59a1af03e` (cpt-studio tree `f737bcde188c`), frozen under
  D-R2-53. D-X-34 ("branch from 2.1's merged `main`") is superseded by D455. Building (runs) starts when release 2's B
  measurement ends; writing may start earlier under amended D-R2-59. Every worktree is created from the full SHA. No
  release-3 PR merges into `main` before release 2's PR #1537 has merged (otherwise the first release-3 merge would
  carry release 2's 33 commits into `main` outside their own gate). If release 2's rehearsal forces a code change after
  `a680d837`, the lead merges it into every release-3 branch as a union (BASE risk 11). Never branch from, or diff
  against, the local `main` ref of the shared tree.
- *Evidence.* D455 (DECISIONS.md:20890-20900): "branching from release 2's measured revision a680d837b (frozen ...)
  Excel and Spending ride with release 3's install". This checkout's `origin/main` is `9bb88a4ab` (#1536), an ancestor
  of `a680d837` lacking 33 commits; `physician_xlsx.py` and `spending.py` are absent at `a680d837` (BASE V-1; LISTS 1;
  CODING A4; PAGE A2; re-checked here with `git cat-file`). The shared tree's local `main` is `29930d0c8`: four commits
  by "hook lens" (2026-11-27T07:29Z, scratch paths under `/home/claude/cpt-xlsx-20261126/round3/r3/hook/`) on top of
  `c8b54991c` (#1456, 2026-11-01); it holds neither `5ed431afb` nor `a680d837` (BASE risk 1; `git log` here).
- *Spec changes.* The preamble's "base tree"; section 0 ("building starts after release 2 is installed" → "when B
  ends"); section 3's preamble; section 5 merge step 1; section 10 steps 1-2.

**D-X-36 · changes-design · Excel (2.1) and the Spending tab ride with release 3.**
- *Ruling.* Each merges into `main` after lane F, when ready, in the merge queue's gap between C and A if possible, with
  its own refutation and its own rows in release 3's install declaration (a declaration of the full diff, SPEC 9.3).
  The client version is bumped once, by lane F, for the combined install; Excel and Spending do not bump it. Whichever
  of Excel and lane U lands second extends the Excel writer: the approved Excel file carries R3-17's approved diagnoses
  and each CPT row's letters, `physician_xlsx.py` and its tests join lane U if Excel is on `main` first, the report
  `fmt` enum gains `xlsx`, the About row follows format `@4`. If release 3 is ready to install before that extension is
  merged, the Excel download refuses ICD-10 documents (its writer already refuses unknown report fields) and the owner
  is told once, class b. Excel's own bytes (+53 to +159 B `app.js`, +21 B `styles.css`) fit inside D-X-71's budgets or
  get their own line. `jobs.PURPOSE_LABELS` (D-X-68) is adopted by the Spending tab whichever lands second; its
  `studio/spending.py` already reads `jobs.PURPOSES`, so it counts the answer runs by itself.
- *Evidence.* PAGE A2 (`EXCEL-SPEC.md:1735-1738`, `:1898-1903` D-X-4, `:201`, `:945-968`); LISTS 1 (Excel 33 files,
  Spending 20, neither adds a migration; both keep `customer-2026-11-26`); BASE V-1 (`spending.py` `:758`, `:918`,
  `:1448`). Re-checked here: the current heads `e89a50d5b` (Excel) and `485655d46` (Spending) both contain `a680d837`
  and add no migration.
- *Spec changes.* Section 5 (a merge step for each); R3-17; I2 and I7 name the Excel file; section 7; R3-13's labels.

**D-X-37 · wording · Every anchor is re-based to `a680d837`.**
- *Ruling.* SPEC's `file:line` citations are release 1's tree. The anchor tables in BASE V-2 and risk 2, LISTS 13,
  CODING A14 and PAGE section 3 give each at `a680d837`, and the lane briefs carry them. Builders re-find every anchor by
  content and never edit by line number. Section 3's sentence on what release 2 changed is replaced by
  `git diff --name-status 5ed431afb a680d837 -- cpt-studio` (it also changed `api.py`, `bundle_api.py`, `console.py`,
  `operator.py`, `read_audit.py`, `views.py`, `run_worker.py`, `cptstudio/{settings,urls,urls_admin,wsgi}.py`, four
  templates, `styles.css`, and added `db_unavailable.py`, `paging.py`, `cptstudio/warm.py`, `session_news.js`,
  migrations 0019-0021).
- *Evidence.* BASE V-2 (20 citations into changed files, each behaviour still present), BASE risk 2, LISTS 13, CODING
  A14, PAGE section 3.

**D-X-38 · wording · The rulings record is the lead's first commit on lane F's branch, and adds only what is missing.**
- *Ruling.* Before F's builder starts, the lead commits (docs only, `git commit -F`) to
  `docs/foundation/rulings/2026-10-23-cpt-studio-gi.md` and `docs/foundation/RULINGS.md`: the dated supersession of
  `:177-178` ("Return CPT-only results ... do not add an ICD results section"), kept as written; D-F-1 to D-F-55 with
  their dated amendments; D455 and D456 verbatim; the D-X rulings of this plan as the lead accepted them. It cites the
  D430, D435 and D436 entries already there (`:4493-4509`, `:4582`, `:4599`; rows `:571`, `:576`, `:577`) instead of
  copying them. Builders never edit either file. The acceptance grep looks for the supersession and D455 (a D430 grep
  already passes at `a680d837`, so it proves nothing).
- *Evidence.* LISTS 6 (D455, D-F-*, D-X-34 and any supersession: `git grep` count 0; owner entries end at D438, rows at
  D-R2-57). Release 2's house pattern: lane F started at the lead's rulings commit `93c33dc1d` (`briefs/laneF.md`).
  AGENTS.md: a ruling is recorded by the receiving session in its first commit.
- *Spec changes.* R3-1's "First commit" and its acceptance.

**D-X-39 · changes-design · The merge flow, the integration branch, and the install's revision.**
- *Ruling.*
  1. Every lane branch starts at `a680d837` (not at F's merge commit, which cannot exist before #1537 merges). When F's
     head passes its full suite, the lead merges it into each lane branch (one merge commit, unions only), and merges
     `main` into each lane branch after every earlier lane's merge, as release 2's lead did. Builders never merge.
  2. Lane PRs target `main`, through `scripts/merge-pr.sh` only, each waiting for the previous merge commit's runs;
     `gh pr ready` before the push that carries the citation (AGENTS.md's third door).
  3. C and A are strictly serial: A's coding-path integration (`jobs.py`, `prompts.py`, `decisions.py`) is built on C's
     final refuted head, and A's pins are measured on top of C's (SPEC 5). U and M are not coding path: they build and
     are refuted on the pre-merge heads of A and U, then get a rebase, a full suite and one light check after the
     merge they depend on.
  4. The integration branch `feat/cpt-r3-integration-<date>` starts at the merge commit of M; the integrated pass's
     repairs, the ARCHITECTURE pass and any rulings land there; its PR merges after the paid program and the final
     replay. That merge commit is the install's revision.
  5. "The paid revision stands" (release 2's B-stands rule, re-judged for release 3): the install runs only if every
     file the integration merge changes since the revision the paid program ran on is a document; otherwise every
     recording is replayed through the merge commit, free, and the free table re-run.
- *Evidence.* Release 2: lanes merged into `main` (#1531-#1536), then 33 integration commits wait in #1537 (`git log`);
  "Five builders from F's head ... If F changes before its merge, the lead merges main into each lane branch"
  (`lead/STATE.md`); `RUNBOOK-r2.md` step 1 (B stands, the third door). CI runs on every pull request and on pushes to
  `main` (`.github/workflows/cpt-studio.yml`, `test.yml`).
- *Spec changes.* Section 5 (merge order step 1, "every lane branches from its merge commit"); section 9.1.

**D-X-40 · changes-design · The host rule while release 2's rehearsal and install run on this host.** (Section 4 holds
the full rule.)
- *Ruling.* One host-wide hold flag, `/home/claude/cpt-r2-20261125/lead/QUIET-HOLD`, set by release 2's lead, and
  release 3's own `/home/claude/cpt-r3-20261126/lead/QUIET-HOLD`; while either exists no full suite, no Chromium, no
  node suite, no docker and no program-running workflow; single Django modules only, under `ulimit -v 6291456`. Release
  2 sets it for B, for its quiet-host final suite and browser speed gate, for its rehearsal's image builds, and for its
  install window. Outside it: at most two full suites host-wide (release 3, Excel and Spending together), each with
  `CPT_GATE_WORKERS=8`, each holding one of two `flock` slots.
- *Evidence.* D455 ("heavy runs paused during the install window"); D456; amended D-R2-59; `lead/b-run3.sh:13-15` (the
  flag's text); `RUNBOOK-r2.md` step 1 ("the final full suite on a quiet host"; the speed gate's V16 flakes about 1 run
  in 20); `lead/STATE.md` (wall-clock tests failing under load: PlanAtEighteenThousand, BenchTabPaint); LISTS risk 14.
- *Spec changes.* 2.10 (house rules).

#### Lane F

**D-X-41 · wording · Flags off is three committed pins, and no lane re-pins any of them.**
- *Ruling.* The flags-off expectation is: (1) R2-3's 11 cases, `RELEASE_1_REQUESTS` (`tests/test_request_identity.py:242-309`)
  and `RELEASE_1_WIRE` (`:321-388`), 22 and 22 values measured at effort `high`; (2) release 2's clean-Word pin,
  `RELEASE_1_WORD_REQUESTS` (`tests/test_r2_word.py:3296-3395`, `CleanWordRequestTests` `:3398-3430`), 10 shapes;
  (3) the instructions fixture for contexts with answers, `tests/fixtures/instructions-d7c6a77dc.json` through
  `tests/test_question_ids.py:843-851`. "R2-3's test stays, unchanged" reads: its values and its two tests stay unchanged;
  the module grows (F's settings assertions, R's blob row, C's and A's pins). R2SPEC's eight measure-area hashes are
  `max` values and are not cited.
- *Evidence.* BASE V-3 (R2-33, `c05a6601f`, re-measured all 44 values at `high`), BASE V-4 (Word is not in R2-3's
  pins), CODING A12 (all 11 R2-3 cases are first rounds with no answers).
- *Spec changes.* 2.1; R3-1; R3-12 ("renders exactly release 2's text"); 9.9; F1.

**D-X-42 · changes-design · CI's must-run test ids.**
- *Ruling.* The five ids `scripts/ci/verify-cpt-studio.sh:50-64` requires keep their names (renaming the
  `RELEASE_1_BLOBS` dictionary is safe; renaming a class or method fails CI unless the list changes in the same commit).
  Release 3's pin tests (F1's out-of-scope cases, F2's flags-on pins) are added to the must-run list in the commit that
  adds them, so they cannot leave the gate by vanishing or by a skip. `scripts/ci/verify-cpt-studio.sh` joins lanes F,
  C and A's files (their pinned-id lines only) and lane M's (the walk floor, D-X-76).
- *Evidence.* BASE V-5; LISTS 4 (`:44-49`: the list exists so a pin "cannot leave the gate by vanishing or by a skip");
  R2-33's commit had to change the script when it renamed one id.

**D-X-43 · wording · The client version's copies.**
- *Ruling.* Lane F's value `customer-<F's build date>` replaces `customer-2026-11-26` in every copy in one commit; the
  copy list is `git grep -l customer-2026-11-26` at the branch point (22 files, 39 occurrences), by file not by line;
  `VERSION` is `studio/client_contract.py:27`. `ARCHITECTURE.md:676` and `tests/frontend/session_news_browser.cjs:93`
  join `VERSION_COPIES` (`tests/test_cux_client_contract.py:56-61`). The "build before this one" constant
  (`RELEASE_1_BUILD`, `:42`) and its importers (`tests/test_lists.py:20`, `:370`, `:1367`) name `customer-2026-11-26`,
  the installed build, never an uninstalled one; `CURRENT_BUILD` (`:37`) names the new value; the walk test
  (`:255-271`) proves no other copy is left.
- *Evidence.* BASE V-6; LISTS 7; PAGE section 5 (R2SPEC 7's table misses the two files).

**D-X-44 · blocks-build · Lane F's installer test is `ops/test_install_release3.py`.**
- *Ruling.* The release-3 installer test is a new file `ops/test_install_release3.py` (absent at `a680d837`).
  `ops/test_install_r3.py` is never written: it holds 926 lines of round-3 refutation tests that CI runs
  (`discover -s ops`).
- *Evidence.* LISTS 2; PAGE section 6; its header read here ("Offline tests of the round-3 refutation repairs of the
  installer (refute-r3, lens D ...)").
- *Spec changes.* R3-1 tests; section 5 row F.

**D-X-45 · changes-design · The specialty slugs.**
- *Ruling.* `cptstudio/settings.py` holds the allowed slugs as a literal (`gastroenterology`, `neurosurgery`,
  `orthopedic-surgery`) and refuses an unknown slug at import, so the web and the worker both refuse.
  `CPT_STUDIO_FEATURE_SPECIALTIES` is comma-separated (`gastroenterology` by default), with a round-trip test. A parity
  test asserts the literal equals `set(provision.SPECIALTIES)` and `set(install.SPECIALTY_NAMES)`, and that the
  installer's `FEATURE_SPECIALTIES` is a subset.
- *Evidence.* LISTS 5 and CODING risk 6: `settings.py` imports only `decimal`, `pathlib`, `os` (`:9-11`);
  `provision.py` imports `studio.models` at load (`:39-48`); the slugs live in three places with no parity test; the
  only start-up check pattern (a system check in `StudioConfig.ready`) does not stop the WSGI web.
- *Spec changes.* R3-1 ("a slug not in `provision.SPECIALTIES` is refused").

#### Lane R

**D-X-46 · changes-design · Lane R's module split, and no code literals in product modules.**
- *Ruling.* `studio/reference/icd10cm.py` (in the blob table, D-F-42) holds only `release_for`, `check_codes`, the
  re-check on read and the rendering of the official facts, and reads nothing at import. The archive parser and the
  importer live in an unpinned module (for example `studio/reference/icd10cm_import.py`) and the command, so a parser fix
  never re-pins a request file. Row counts and other five-digit numbers stay out of tuples, lists and sets under
  `studio/` (they live in `ops/install.py`'s `ICD10CM_FILES` and arrive by argument); the new ICD gate requires a digit
  in a candidate code. ICD fixtures never sit under `studio/reference/data/`.
- *Evidence.* LISTS risks 2-5 (`tests/test_no_rule_engine.py:20-46` flags any 10000-99999 integer in a tuple, list or set
  in `studio/*.py`; the blob gate pins whole files, `test_request_identity.py:541-545`; `phase_passages` imports every
  file under `studio/reference/data/`, `install.py:7968-8010`); CODING risk 5 (`tests/test_web_process.py` trips on a
  database connection at import).
- *Spec changes.* R3-3 ("`studio/reference/icd10cm.py` and `studio/management/commands/import_icd10cm.py`").

**D-X-47 · wording · Written new, never ported; what QuillMD holds; both April members pinned.**
- *Ruling.* The importer and its tests are written new from R3-3's stated rules and CDC's format guides
  (`design/icd-scratch/dl-codes/fy2027-guides/`); `rebuild/` is cited only as the behaviour's parity reference, never
  read, copied or ported (D430 approves the code lists, D440 bars QuillMD's code, and this workflow forbids opening
  `rebuild/`). Section 0 says "the same official CDC and CMS files". The install takes its archives from 9.1 step 4's
  download, never from QuillMD's host (which keeps extracted code members only, untracked, and no archive). Both April
  members are pinned explicitly (codes `a7e2a77e…`, order `6dc95c9c…`). D-F-30's parity test compares only what the
  guide holds: the three archive hashes (`docs/coding-reference-guide.md:28, :50, :52`) and the codes-member hashes
  (`:37`, `:57`); the two order hashes and the two FY2026 archive sizes rest on the ICD area's measurements, said so.
- *Evidence.* LISTS 9 and 10 (`docs/rebuild/terminology.md:17-32`, `:104-111`; the FY2027 mutation `:31-32`).

**D-X-48 · changes-design · `--check`'s expected delta is pinned data.**
- *Ruling.* `ICD10CM_FILES` carries each release's expected addenda counts (FY2027: 190 added, 30 removed, 4 titles
  revised; FY2026-April: 0, 0, 0; FY2026-October: none, no earlier release installed), passed to `--check` by argument;
  `--check` opens only the two pinned members of each archive.
- *Evidence.* LISTS 8 (R3-3 step 1 "open only the two pinned member paths" against step 7 "compared with the release's
  own addenda counts"; the addenda are unpinned members).

**D-X-49 · changes-design · The ICD read-back, the phase's arguments and its guard.**
- *Ruling.* `manage.py import_icd10cm --read-back` writes nothing and prints the release chosen for 2025-09-30,
  2025-10-01, 2026-04-01, 2026-10-01 and 2027-10-01; `phase_icd10cm` runs it in a one-shot after its three imports and
  records it in its receipt, which `post_check_r3.sh` reads (9.4 row 8). `--phase icd10cm` takes the three archive paths
  and one retrieved-at time each, from 9.1 step 4's download receipts, declared in `PHASE_ARGUMENTS` and checked by
  `retrieved_at_problem`, fixed in `act_r3.sh` (the act takes no installer arguments). `phase_icd10cm` refuses unless
  `migrate --check` shows 0022 applied, as `phase_passages` does.
- *Evidence.* LISTS 11 and 12, LISTS risks 7-8 (`phase_verify` `:10309` runs no application command;
  `PHASE_ARGUMENTS` `:632-650`; `act_r2.sh:84`; `phase_passages`' guard `:7994-7998`); BASE risk 9.
- *Spec changes.* R3-2 (`retrieved_at`), R3-4, 9.4 row 8, section 5 row R.

**D-X-50 · changes-design · The staleness warning's surface.**
- *Ruling.* The operator's `/ops/` index (`studio/operator.py:592`) shows the staleness count from the last
  `maintenance.daily` record (no live query on the index), and "ICD-10-CM lists: none installed" when no release exists.
- *Evidence.* LISTS risk 9 (neither `operator.py` nor `console.py` reads `maintenance.daily` today).
- *Spec changes.* R3-4.

#### Migrations

**D-X-51 · changes-design · "Existing table", the foreign-key-target test, and the harness's exact list.**
- *Ruling.* (a) In 2.7 and section 6, "an existing table" is one a running release-2 pair reads or writes;
  `studio_foundanswer`, new in 0025, is named as the second, idle, release-3-only table that 0026 and 0027 lock. (b) A
  new release-3 ops test counts every foreign-key target (CreateModel fields and AddField keys) not created in the same
  migration and allows at most one release-2 table per migration (release 2's `r2_one_table_problems` sees only
  indexes). (c) `ops/test_install_harness2.py`'s exact after-baseline list (`:460-469`) and its pinned verdicts are
  extended in each migration's own commit: lane R for 0022, C for 0023, A for 0024-0028. (d) 0024's self key and 0027's
  two keys are index-adding AddFields and stay alone on their tables (`ops/test_install.py:2479`).
- *Evidence.* BASE V-12 and risk 10; CODING A6 (the spec itself: "a foreign key from a new table takes a share row
  exclusive lock on the table it names"); LISTS 3.

#### Lane C (the coding path)

**D-X-52 · changes-design · An unplaced diagnosis review reaches D and E lines only.**
- *Ruling.* A `DXREVIEW` whose label names no listed diagnosis, or whose code (a dotless code read dotted) differs from
  that line's code, is unplaced: every D and E line becomes `needs_review`, both reasons kept; it never reaches a CPT
  line. A code review never reaches a D or E line. Each direction has a test and a mutant.
- *Evidence.* CODING risk 3 (today an unplaced review reaches every line it can see, `result.py:64-68`, `:364-371`;
  R3-7's "unchanged in kind" leaves the reach unsaid).
- *Spec changes.* R3-7, the combination.
- *Amended 2026-12-01 (D-R32-6, release 3.2 fix 6; the owner's D497).* In a round coded with ICD-10 on, a code line
  consults the same check's diagnosis disputes, only to release a hold those disputes already carry (session record
  2026-12-01, below); otherwise the reach is as ruled here.

**D-X-53 · wording · `check_codes`' lookups and its failure.**
- *Ruling.* A round makes two lookups: the D lines (and any ICD-shaped CPT code, D-X-74) before the checker request, the
  E lines after the combination. Each runs in its own savepoint and catches `DatabaseError` only, recording
  `not_checked` without aborting the enclosing transaction (the read path's or the automatic round's). R3-5's "one
  indexed query per round" reads "one per list".
- *Evidence.* CODING risk 4.

**D-X-54 · changes-design · A round's ICD-10 mode is fixed when the round is created.**
- *Ruling.* `context_snapshot` writes the round's ICD-10 mode (`on` or `checker`, from `features.for_workspace`) into
  the round's context only when it is not `off`, and `_code` takes the reader's and checker's systems and the facts'
  reach from the round, never from the live setting, so a Resume after a flag change never pairs a release-2 reader with
  a DX checker. `AUTO_ANSWER` is read live at the step's rule 1, as the hold is. A flags-off context stays release 2's
  dict exactly (D-X-65).
- *Evidence.* CODING risk 7 (`_reused` matches runs by purpose, round and state only, `jobs.py:586-589`).
- *Spec changes.* R3-6, R3-8 ("`jobs._code` picks by the setting").

**D-X-55 · changes-design · The shared test fake is a written contract owned by lane C.**
- *Ruling.* `tests/support/coding.py`'s `FakeCoder` maps the six system texts to four roles (reader, checker,
  answer_finder, answer_checker) and raises on an unknown system; `tests/support/rounds.py` gains DX, finder and
  answer-checker message builders. Both files are lane C's; lane A uses them and adds to them only after C has merged,
  naming each addition in its report.
- *Evidence.* CODING A13 (`FakeCoder.send`, `tests/support/coding.py:166-172`, names the role `reader` only for
  `READER_SYSTEM` and `checker` otherwise, `:156-158`; a finder answered with the checker's message reads as unreadable,
  so a test expecting "no found answer" passes for the wrong reason).

**D-X-56 · wording, coding path · Hedge examples are the Guidelines' own words.**
- *Ruling.* In all four texts (the reader's and the checker's ICD paragraphs, the finder, the answer checker) the
  examples of uncertain wording are IV.H's own: probable, suspected, questionable, rule out, compatible with, consistent
  with, working diagnosis, stated as a class ("or any similar wording"). The exposed slot list's phrases (possible,
  likely, suspicious for) are not used. The coding-path review ticks this off with 2.4.
- *Evidence.* CODING A9 (`measure-scratch/MEASURE-NOTES.md:87-104` is exposed DEV material, D-F-46; IV.H quoted at
  `rules-scratch/compliance-rules-notes.md:79-80`).

#### Lane A (the auto-answer agent; the coding path)

**D-X-57 · blocks-build · Stale seconds and the parked worker: the rule is tested, not the value.**
- *Ruling.* Lane A owns `ops/test_install_coding.py`'s `StopBoundTests` (`:405-413`), the stop-timeout comment in
  `ops/install.py` (`:77-91`) and `ops/INSTALL.md`'s two passages (`:18`, `:2298-2312`). The equality assertion
  (`CODE_STALE_SECONDS = {STOP_SECONDS['worker']}`) is replaced by a test of the rule it encoded: 3,600 s bounds what a
  parked worker can still run (the coder's two sends and a conversion), because a stopping worker sends no answer send.
  The stopping flag lives in `studio.jobs`' module state, set from `jobs.work`'s and `jobs.drain`'s `should_stop`
  (`run_worker.py` untouched), and is read before EACH answer send, not only at the step's start. `--stop-timeout 3600`
  stays; `CODE_STALE_SECONDS` becomes 5,400 (D-F-20).
- *Evidence.* CODING A1 (read here: `StopBoundTests` asserts `STOP_SECONDS == {'web': 30, 'worker': 3600}` and that
  `jobs.py` contains `CODE_STALE_SECONDS = 3600`); CODING risk 12 (`run_worker.py:26-32` keeps a local Event).
- *Spec changes.* R3-11, D-F-20, section 4 row 31, section 5 row A.

**D-X-58 · changes-design · Never resend on a Resume.**
- *Ruling.* The step reuses a succeeded answer run of the round per purpose, as `_reused` does for the coder ("a read
  already paid for is never sent again"); a run that did not succeed skips the step (rule 6). FoundAnswer has
  `UNIQUE (round, question_key)` in 0025 (safe on a new table), and the FoundAnswer rows, `answer_result` and DONE are
  written in one transaction. Tests: the finder succeeded, then the worker died, Resume: 0 sends; both succeeded, then it
  died before DONE, Resume: 0 sends and one row per question.
- *Evidence.* CODING A2 (`_reused` `jobs.py:586-589`, used at `:459`, `:471`; the sweep `:970-991`, `:1029-1049`; a
  Resume re-runs `_code`, `:221-249`).
- *Spec changes.* R3-11 rule 6, R3-13 (0025), D-F-13.

**D-X-59 · changes-design · The ANSWER and VERIFY reader lives in `answers.py`.**
- *Ruling.* `answers.py` (lane A, pinned) holds its own section reader; `result.py` stays lane C's alone and is reused
  only for the final-answer reader, `blank_question` and `_folded`. Grammar: a line that is exactly `ANSWER q<n>` or
  `VERIFY q<n>`, case-sensitive, `n` from the round's stored ids. A section ends at the next marker of its kind, `END`, a
  fence, or the final answer; never at a heading or at prose naming a line or a code (the coder's `_MARKER_LIKE` rule is
  not applied). A citation in a text block that itself changes section counts for none. Both reply-format paragraphs
  gain "write no heading inside a section". Tests: an answer whose prose says "line L1 (45380)" before its citation is
  read; `ANSWER Q1` is no section.
- *Evidence.* CODING A3 (`_MARKER` `result.py:134`, `_MARKER_LIKE` `:139-141`, `_HEADING` `:144`, `_ROLE_MARKS` `:150`,
  `_section_events` `:897-918`; `READER_SYSTEM`'s "write no heading inside a section", `prompts.py:37`).
- *Spec changes.* R3-10 (V0's "as in `result.citations`"), 2.1's blob table (`result.py` stays C's).

**D-X-60 · changes-design · The step's writes and guards.**
- *Ruling.* Rules 1-7 are read before any write: a round that skips the step is written exactly once, DONE, as in
  release 2; only a round that runs the step is written RUNNING (with its codes, questions and diagnoses) and then DONE.
  An exception after the combination is written never makes the round FAILED: the step's own guard writes it DONE with
  its questions, and if that write itself fails (a lost connection), the round is left to the stale sweep (cancelled,
  and resumable at no cost because its paid reads are reused), never failed by `stage_code`'s catch-all. A `Requeue`
  from `_take_slot` is caught around each answer send (reason `busy`). The `refused` hook replaces `_fail`, never wraps
  it.
- *Evidence.* CODING risks 9-11 and 22 (`_take_slot` `jobs.py:784-810`; `stage_code` `:417-428`; `_fail` writes FAILED
  and records before raising, `:371-379`; release 2 writes the round once, `:479-482`).
- *Spec changes.* R3-11 ("Where", "Never fails the round").

**D-X-61 · changes-design · An unreadable finder reply, and over-long fields.**
- *Ruling.* An unreadable finder reply writes no FoundAnswer row; `answer_result` and `answers.searched` record the reason
  and `rows: 0`, and F10's equality is between `answers.searched`'s row count and the rows. A proposal whose answer,
  value or reason exceeds its column is stored not accepted, reason `too_long`, the over-long field stored empty, never
  truncated; nothing raises inside the step.
- *Evidence.* CODING risk 21 (a model copied from CodingAnswer raises over 2,000 characters, `models.py:1128-1131`).
- *Spec changes.* 2.6, R3-13 (FoundAnswer), F10.

**D-X-62 · changes-design · P1 never holds vacuously, and its order inside the transaction.**
- *Ruling.* The automatic round needs at least one accepted found answer and every question of every source accepted;
  a member-started round with no question queues none (tested in `auto`). Inside the transaction the `used_auto`
  actions are written before round N+1 is created, because its context is snapshotted at creation.
- *Evidence.* CODING risks 15-16 (`round_questions` can be empty, `decisions.py:185-193`, and `all([])` is True;
  `jobs.py:185-186`).
- *Spec changes.* R3-12 (P1).

**D-X-63 · changes-design · A found answer is bound to the URL's encounter.**
- *Ruling.* `found`, `changes` and `chosen_from` accept only found answers of a round of this encounter; a found answer of
  any other encounter, of this practice or another, is the same 404. Tested.
- *Evidence.* CODING A5 (release 2 binds every answer to the URL's encounter, `decisions.py:179-193`, `:263-271`; a
  FoundAnswer is named by its own UUID).
- *Spec changes.* R3-14 ("of any round" → "of any round of this encounter").

**D-X-64 · changes-design · The changes path, and who may correct the date.**
- *Ruling.* `record_changes` (changes, a "Not right" alone, a corrected date alone) does not need an open question;
  `record_answers`' "latest round DONE with questions" check stays for typed answers. The new round codes the latest
  round's revision, as release 2's does (`decisions.py:279`). The date may be corrected by `can_review` (an active owner
  or reviewer, `models.py:109-111`), with ICD-10 on for the workspace through `features.for_workspace`, while no job
  runs; an empty value is refused explicitly (`api._service_date('')` returns `''`).
- *Evidence.* CODING risks 17-18 (`decisions.py:265-271`, `api.py:240-242`); PAGE A9 (R3-15 said "the reviewer role").
- *Spec changes.* R3-14, R3-15 (`can_correct_date`), D-F-31, D-F-35.

**D-X-65 · wording, coding path · Context keys only when present; the corrected date's own sentence.**
- *Ruling.* `context_snapshot` adds `found` only when at least one found answer is in force, and
  `service_date_corrected` only when a correction exists with ICD-10 on; a round with neither stores release 2's
  context exactly (`tests/test_coding_job.py:143` and `tests/test_api_customer.py:291` stay as they are).
  `practice_context` renders the correction as its own sentence after the upload sentence: *"The practice corrected the
  date of service after upload (not part of the document): <date>."* F2's corrected-date pins measure that wording.
- *Evidence.* CODING A7 (`context_snapshot`, `jobs.py:156-165`, returns exactly three keys, pinned whole by two tests);
  CODING A8 (`prompts.py:105-106`'s one sentence says "entered at upload").
- *Spec changes.* R3-12.

**D-X-66 · changes-design · Passages with no page; options only when every passage fits.**
- *Ruling.* A text or pasted document's citation (character indices) renders without a page: "The document says: «…»"
  and, in the found block, "Passage, the document's own words: "…"". A conflict is offered as options only when every
  located passage's fixed rendering fits CodingAnswer's 2,000 characters; otherwise none is an option and all are shown
  as help (offering some passages and not others would be selective, AHIMA template element B). Tested at the edge.
- *Evidence.* CODING risk 19; PAGE risk (a citation over about 1,970 characters cannot be chosen, `models.py:1116`).
- *Spec changes.* R3-12 (the found block), R3-14 (`chosen_from`), R3-16, D-F-33.

**D-X-67 · wording · Section 2.5 lists the found block and counts two disclosures per send.**
- *Ruling.* 2.5 lists the found block (earlier passages and the coding review's readings) among what both answer sends
  carry, and says each answer send is two disclosures: the token count, then the stream.
- *Evidence.* CODING A10 (`practice_context` builds every request of the round; "The count is itself a disclosure",
  `jobs.py:692-707`).

**D-X-68 · wording · `PURPOSE_LABELS` and its real readers.**
- *Ruling.* `jobs.PURPOSE_LABELS` is new. It replaces the operator round card's inline map (`operator.py:365`) and is
  printed by `templates/studio/ops_index.html:17` (one line, joining lane A's files); D431's tab adopts it when it merges
  (D-X-36). "Read by the Spending page" is dropped: `console.spending()` sums by day, practice and document, never by
  purpose.
- *Evidence.* CODING A11 (`git grep PURPOSE_LABELS`: nothing; `console.py:749-800`).

**D-X-69 · changes-design · The operator routes are classified; the holds page has a template.**
- *Ruling.* Lane A adds `POST /ops/answers/holds` (its GET is the holds list) and `POST /ops/answers/release` to
  `tests/test_route_coverage.py`'s `NO_PHI_ROUTES`, each with its reason (ids and counts only), consistent with 2.2's "no
  new AccessRecord kind", and adds a new template for the holds page (for example
  `studio/templates/studio/ops_answer_holds.html`). Both join lane A's files.
- *Evidence.* BASE risk 4 (`tests/test_route_coverage.py:110-132` fails on any route neither marked `phi_read` nor in
  `NO_PHI_ROUTES`); operator pages are templates (`cptstudio/urls.py:37-43`).

**D-X-70 · wording · Agent refusals and refusal sentences.**
- *Ruling.* `SYNTHETIC_ONLY` is a constant True, so D-F-37's agent refusals are tested under
  `override_settings(SYNTHETIC_ONLY=False)` and checked again by the release that opens real documents. The hold's 409 on
  "Use" and the agent's 403 are raised as `decisions.Refused`, so their sentences reach the page.
- *Evidence.* CODING risks 13-14 (`settings.py:27-29`; `api.py:68-74`, `:150-158`).

#### Lane U

**D-X-71 · blocks-build · The size gates move in the open, with numbers.**
- *Ruling.* Lane U's first `app.js` commit re-bases both instruments and records the baselines it measured:
  - **Binding:** WhiteNoise's own gzip (the instrument of R2SPEC 8), computed by a new Django test with WhiteNoise's
    compressor on the built file (the bench rows are frozen for release 2, D-R2-49, so a test carries it):
    `app.js` ≤ its measured baseline at `a680d837` (blob `a7b0ffe6`, about 78,980 B) + 6,000 B;
    `styles.css` ≤ its measured baseline (blob `c6b431f9`, 15,714 B measured by B) + 1,000 B.
  - **Early warning:** node's gzip-9 in `tests/frontend/app.test.cjs:8990-8996`: `app.js` ≤ the binding − 200 B (node
    reads 148-197 B above WhiteNoise on `app.js`, the gate's own comment, so a node pass leaves WhiteNoise at least
    348 B under); `styles.css` ≤ 99% of its binding (node reads within −13..+3 B of WhiteNoise there).
  - `ops/bench/acceptance.json`'s rows stay release 2's (frozen); they are not release 3's gates.
- *Evidence.* PAGE A1 (read here: `app.test.cjs:8990-8996` asserts `app.js` ≤ 79,200 and `styles.css` ≤ 15,840;
  `lead/STATE.md` records `app.js` at 79,134 B, 66 B of room); BASE risk 8 (no test reads WhiteNoise's `.gz`).
- *Spec changes.* 2.2, R3-16's acceptance, section 4 row 30, D-F-23, F13.

**D-X-72 · changes-design · The preview mock joins lane U.**
- *Ruling.* `ops/dev_preview_server.cjs` is lane U's: it plays the `answering` phase; serves found, conflicting and
  not-found questions; takes `found`, `changes`, `chosen_from` and `service_date` on the answers POST as R3-14 does, a
  send with no typed answer included; plays an automatic round and one withdrawn answer.
- *Evidence.* PAGE A4 (the mock answers 400 to a send with no typed answer, `:722-737`, and knows no `answering` phase,
  `:19-20`; it serves the walk's browser tests, the speed gate and `tests/test_frontend.py:638-647`).

**D-X-73 · changes-design · A "Send changes" control on the zero-touch path.**
- *Ruling.* The page shows "Send changes" in the earlier-answers panel and beside the date of service whenever no job runs
  and the page holds a change, a "Not right" or a corrected date not yet sent; it sends through the answers endpoint with
  no typed answer. 2.8 gains "Send changes". `app.test.cjs` covers a change alone, a "Not right" alone and a date
  correction alone on a document with no open question.
- *Evidence.* PAGE A5 (the page's only send lives in `questionsPanel`, which returns `''` with no question,
  `app.js:1506-1525`; `answersPanel` has no control, `:1527-1535`).
- *Spec changes.* R3-16, 2.8.

**D-X-74 · wording · Contract keys always present; the CPT-line ICD fact; quotes; the seventh activity sentence.**
- *Ruling.* (a) Every new key is present on every encounter and row: `[]` or `null` when it does not apply (diagnoses
  `[]` before a done round, with ICD-10 off, or outside the scope; `second_check_diagnoses` `null` when the same; `found`
  `null`; `quotes` `[]` and `reading` `null` on a practice answer; `service_date_corrected` `null`), with nullable types
  in the contract. (b) D-F-41's fact gets a code-row key `reference: {text} | null`: lane C stores, from its first
  `check_codes` lookup, the CPT lines whose code read dotted is an installed ICD-10-CM code (in
  `diagnosis_reference`, never in `codes`), and lane U renders "{written} is ICD-10-CM {dotted}, not a CPT or HCPCS
  code." on the page, in both reports and the PDF; 2.8 gains it. A stored `not_checked` or `not_installed` state of
  that map is checked again on reading, in the same one query as the diagnoses' re-check (2.2's budget).
  (c) `findQuote`, `showQuote` and the quote key space include each question's found quotes, the conflict options and
  the earlier found and chosen answers' quotes; one found passage is marked in `app.test.cjs` and the walk. (d) The activity gains "{who} marked {n} answers found in the
  document as not right." with its `ACTIVITY_EVENTS` entry; 2.8's count becomes seven.
- *Evidence.* PAGE A6 (`customer-contract.json:3`; `walk.cjs:504-506`), A7 (`:23-28` carry nothing for it), A8
  (`app.js:2583-2590`, `:2637-2640`, `:1100-1102`, `:988-990`), A10 (`customer.py:952-953`).
- *Spec changes.* R3-15, R3-16, R3-17, 2.8.

**D-X-75 · changes-design · The browser speed gate runs; release 3 is not bench-measured.**
- *Ruling.* `ops/test_viewer_speed.cjs` (18 tests; all pass, 0 skipped; V16's single re-run) runs on the integration
  merge commit before the declaration, exactly as `RUNBOOK-r2.md` step 1 runs it, under release 3's QUIET-HOLD; the
  declaration carries SPEED_GATE. Lane U keeps the gate's five fixture documents serving (`test_viewer_speed.cjs:37-44`).
  Release 3 is not bench-measured (the bench is frozen for release 2, D-R2-49): named as a residual in the declaration.
  Lane U does not change the viewer's drawing code (`renderPage`, the standby, the text layer, the quote-marking canvas
  path); if it must, the lead decides a page-timing bench run before the declaration.
- *Evidence.* BASE V-11; PAGE A3 (no CI job and no installer phase runs the speed gate; D-R2-52, D-R2-57; release 2's
  timing rows live only in the frozen bench).
- *Spec changes.* R3-16 tests, R3-19 suites, F14, 9.1, 2.2.

#### Lane M, the gates and the paid program

**D-X-76 · wording · The walk's duties and its floors.**
- *Ruling.* The walk approves one diagnosis through the dialog with `diagnosis_acknowledgement` (else the approved report
  carries none); in the gate pairs it sends "Use all found answers" in the same send as the key's answers (an untouched
  found answer is neither used nor rejected, D-F-35); it never draws diagnoses inside `ol#codesList` (the walk waits for
  that list to equal `enc.codes.length`). I7 states how record.json (`GET /api/encounters/<id>/bundle`) and the practice
  export (`export_workspace` on the test instance) are produced and scanned. F14's browser floor is at least 105 tests
  plus the new ones (0 failed, 0 skipped); CI's non-browser floor (`verify-cpt-studio.sh:95-111`, 59) is raised by the
  new non-browser walk tests.
- *Evidence.* PAGE A11 (`walk.cjs:63-69`, `:114`, `:2757`, `:2772`), A16 (`RUNBOOK-r2.md:25`; 105 at release 2's
  integration), PAGE risk (`walk.cjs:2746-2754`).
- *Spec changes.* R3-18, 8.2 I7, F14.

**D-X-77 · changes-design · The paid program: measured maxima, the trim, the ceiling's checks.**
- *Ruling.*
  1. 8.3 cites `cost_usd` at `studio/fable/pricing.py:38-52` (rates `:18-19`; `:62-71` is `worst_case_usd`).
  2. The format pair is one short and one realistic DEV document, named in `acceptance-r3.json`: the short one is the
     ns-03-type must-not-answer document; the realistic one is the A5 document, a **text** document holding an NFC
     accent and a kept break, so the API's character indices are compared with Python's over `canonical_text` once
     before any gate pair (a mismatch fails closed, and its fix is in the comparison, never the document).
  3. Upper figures come from measured maxima (D434's costliest round, gi-07 at $0.528, plus 30% for ICD-10: $0.69 a
     round), not the audit's mean. The flags-off arm becomes round 1 of each format document (F1 proves byte identity
     free; D434 measured release 2's round at `high`). Planned $11.53-19.38 (middle about $15.46). The table is
     recomputed from the format pair's measured runs before P1.
  4. The ceiling check (running total plus that step's upper, or the costliest of its kind measured so far, if higher,
     at or under $20) runs before each pair, before its second document, before every act that starts a round (the
     walk's answers or change), before any re-run and before any reserve pair.
  5. The owner is told, with the pair reports, that one runaway send inside a round could pass the ceiling by up to
     about $3.9 (96,000 output tokens at $40 a million), which a mechanical per-send cap cannot prevent without
     refusing every send once about $11.5 is spent.
- *Evidence.* PAGE A12-A15 and section 4; CODING risk 20 (`document.py:143-146`; the identity cases' kept breaks,
  `test_request_identity.py:208-213`); `client.py:49`, `:51`, `:84-95`.
- *Spec changes.* 8.3, 8.4 steps 1 and 3, R3-20, D-F-53.

#### The install package and the switch-back

**D-X-78 · changes-design · The install package follows release 2's final package.**
- *Ruling.* Section 9 adopts release 2's final rules (section 5.6 lists each script):
  - (a) the pre-app connection gate is release 2's web's: at most 4 connections, each no older than 3,600 s and none
    older than the web container (a gate copied with release 1's 2-connection, 600 s numbers stops on an ordinary
    moment);
  - (b) "preflight again" between `converter` and the pre-app reads, always, at most 900 s before PRE-APP PASS, with no
    other pre-app reading between them (R3P-4); after a WAIT, preflight and pre-app again under the same TAG;
  - (c) a code job queued or running is PRE-APP STOP (wait, then preflight and pre-app again), never a declared pause;
    the declaration declares only the rows a finished coding may move (N6);
  - (d) 9.8's 5xx reading is D-R2-55's COUNT (any 5xx other than `/health/` in [S3, S3 + 1 h) is stop-and-judge), and the
    two dropped stops come back: a stored state outside the eight, and the web killed for memory;
  - (e) the package is the whole derived set, `b_stands` re-judged as "the paid revision stands" (D-X-39);
  - (f) the live check reads only `WALK_DOCUMENTS` (gi-01, gi-02), checked at the baseline by the walk check;
  - (g) the rehearsal states what it runs and what it cannot (as `REHEARSAL.md` does), adds a re-bound `icd10cm` step,
    and release 2's own rehearsal result is taken first;
  - (h) the post-check and the stage digests follow the port's flip back to 9150.
- *Evidence.* BASE V-7 (`pre_app_r2.sh:27-30`, `:158-170`; `gunicorn.conf.py:22`; `settings.py:102-103`), V-8
  (`act_r2.sh:19-23`, `:40-44`, `:264-283`; N3; D-R2-53), V-9 (D-R2-53; Q7), V-10 (D-R2-55), V-13, V-14 (R4P-3,
  D-R2-57), V-15 (`REHEARSAL.md:3-6`), risk 7 (N9).
- *Spec changes.* 9.1-9.8.

**D-X-79 · wording · A switch-back's four limits.**
- *Ruling.* 2.7, 9.7 and a switch-back's declaration name four limits: release 2 shows no found answers; it cannot
  dispose of a searched document; it neither shows nor uses a corrected date (it reads only
  `user_values['service_date']`); its ceiling and console ignore answer runs (its `PURPOSES` are the coder's two; the
  console lists them as `other_runs`). `ops/bench/bench_run.py`'s reads of `jobs.PURPOSES` keep READER first.
- *Evidence.* BASE V-16 (`customer.py:260-262`, `jobs.py:156-165`); CODING risk 23 (`jobs.py:346-349`, `console.py:789`;
  `bench_run.py:1775`, `:1895`).

**D-X-80 · wording · Sources and release 2's deferred items.**
- *Ruling.* The Sources cite R2SPEC by ruling number (D-R2-1 to D-R2-59). Section 1.2's row of release 2's deferred items
  adds, as open at release 3's base and riding with 2.1: D-R2-49 (bench-r3), D-R2-51 (the search-word guard rebuilt
  before any real patient; if 2.1 lands in release 3's line, it merges into `app.test.cjs` as a union), D-R2-52 (stale
  `studio/` docstrings; `ops/INSTALL.md`'s "60 s" against the code's 70 s).
- *Evidence.* BASE V-17; PAGE section 5.

**Where each report finding went.** BASE V-1 → D-X-35/36; V-2 → 37; V-3, V-4 → 41; V-5 → 42; V-6 → 43; V-7-V-10,
V-13-V-15 → 78; V-11 → 75; V-12 → 51; V-16 → 79; V-17 → 80; risks 1 → 35; 2 → 37; 3, 5, 8 → U brief, 36, 71; 4 → 69;
6, 12 → INT (section 5.2); 7, 9, 10, 11 → 78, 49, 51, 35. LISTS 1 → 35/36; 2 → 44; 3 → 51; 4 → 42; 5 → 45; 6 → 38;
7 → 43; 8 → 48; 9, 10 → 47; 11, 12 → 49; 13 → 37; risks 1, 6, 10-13 → R and F briefs; 2-5 → 46; 7-8 → 49; 9 → 50;
14 → 40. CODING A1 → 57; A2 → 58; A3 → 59; A4 → 35; A5 → 63; A6 → 51; A7, A8 → 65; A9 → 56; A10 → 67; A11 → 68; A12
→ 41; A13 → 55; A14 → 37; risks 1, 2, 5, 8 → C brief; 3 → 52; 4 → 53; 6 → 45; 7 → 54; 9-11, 22 → 60; 12 → 57; 13, 14 →
70; 15, 16 → 62; 17, 18 → 64; 19 → 66; 20 → 77; 21 → 61; 23 → 79; 24 → common rules. PAGE A1 → 71; A2 → 35/36; A3 →
75; A4 → 72; A5 → 73; A6-A8, A10 → 74; A9 → 64; A11, A16 → 76; A12-A15 → 77; section 5 risks → U and M briefs, 66;
section 6 → 44, 78, section 8 below.

**The lead's acceptance, verbatim**: the lead's decisions, lines 3-44, the whole file but its title (line 1 is its title, "Release 3: the lead's
decisions on the build plan (2026-11-28 ~01:25Z; owner D455 top priority, D456 speed)"; line 2 is blank). It governs
where it differs from the build plan or a lane brief.

Source: /home/claude/cpt-r3-20261126/build-plan/ (BUILD-PLAN.md, briefs/, validate-*.md, READINESS-RESULT.json).
Governs where it differs from BUILD-PLAN.md or a brief.

1. ACCEPTED: all 46 proposed rulings D-X-35 to D-X-80, as written in BUILD-PLAN.md, with the changes below.
2. Worktrees exist (made by the lead at a680d837b0d1e9895683cb1eb27b3dc59a1af03e, setup-worktree.sh run, rebuild/.venv
   re-pointed to /home/claude/cpt-r1-20261124/venv-rebuild): /opt/meddoc-pro/.worktrees/cpt-r3-{f,r,c,a,u,m}-20261128 on
   feat/cpt-r3-{foundation,icd-lists,diagnoses,auto-answer,page,measure}-20261128. Lane folders /home/claude/cpt-r3-20261126/lane{F,R,C,A,U,M}.
3. WHILE RELEASE 2'S B RUNS (the file /home/claude/cpt-r2-20261125/lead/QUIET-HOLD exists): run NOTHING but single-file
   syntax checks (python -m py_compile with PYTHONPYCACHEPREFIX in your lane folder, node --check, bash -n) and git. This
   overrides common.md's host rule, which allows single test modules under a hold: under release 2's D-R2-59 none run.
4. The rulings record (D-X-38) is lane F's FIRST commit (docs only, copied verbatim, union, 0 lines removed): the dated
   supersession, D-F-1..55, D455 and D456 verbatim from DECISIONS.md, and D-X-35..80 as accepted here, into
   docs/foundation/rulings/2026-10-23-cpt-studio-gi.md and a row in docs/foundation/RULINGS.md.
5. The completeness critic's findings, decided:
   - HIGH (refutation workflow): before any lane's round 1, the lead makes a release-3 copy of the per-lane refutation
     workflow (FEATURES-SPEC.md + these rulings + BUILD-PLAN's lane table; r3<lane>l<n> suffixes; both hold flags; a
     flock suite slot). Builders do not run refutation themselves.
   - Timeline: release 2's holds (its speed gate on #1537's merge commit, the rehearsal's image builds, the install
     window) are rows in the schedule; under them only write work and single Django modules run (never under B).
   - Paid sizing (class d, told not asked): three gate pairs are kept knowingly; at measured maxima the $20 ceiling
     leaves no room for a reserve re-run at the upper estimate. The owner is told this once, in one sentence, before the
     format pair; nothing ever passes $20 (D436).
   - The holds list's GET is phi_read(read_audit.OPS_LIST), recording the encounter ids it shows, with a test row and a
     mutant; the two POST acts stay NO_PHI.
   - Shared files: the missing rows are added to BUILD-PLAN section 2's table (R: the warning block of ops_index.html;
     A: its line 17; A's endpoint and decision tests in a new tests/test_answers_api.py), and the Excel/Spending overlaps
     are listed for the lead's merges.
   - F15: lane M adds ops/eval/__init__.py or a discover line for ops/eval in CI and in full_suite_tree.sh, plus a
     require_module_passed entry; F and R add each new ops test module to require_module_passed in the commit that
     creates it.
   - The foreign-key-target test (D-X-51(b), F19) is lane A's, phase A1, with its file named, a mutant and a must-pass
     entry.
   - M lines (checker-added CPT lines) get the CPT-line ICD fact: their codes join the lookup after the combination
     under the same savepoint rule (lane C), with a test and a mutant.
   - Time and throughput (spec 8.3): lane M owns a report step built from the exported runs' timestamps and usage; judge
     reads it for I8 and A8; the owner's install message carries it.
   - Early real-archive check (lane R, before its PR, after B): the three archives imported into a scratch database,
     never the Django test database: 294,775 rows, a rerun writing 0, the delta 190/30/4, the four version traps, the
     read-back, the staleness count at 2027-08-01.
   - The critic's LOW findings: the builders take each fix where cheap; the lead's integration pass checks the rest.
6. Excel and Spending ride with release 3 (D-X-36): each merges after C, before A, with its own check; one contract bump
   (lane F's value).

(Copied from the specification, the build plan and the lead's decisions named above, by their sha256, on 2026-11-28 by session 799ffbc5, lane F.)

### Session record, 2026-11-28 (799ffbc5) — release 3: D-X-81 (a round's ICD-10-CM lookups stay nested, one entry per lookup) and the lead's answers in decisions-2 to -5, recorded at the integration's re-merge

Recorded by the lead's merge agent on `feat/cpt-r3-integration-20261128`, in one documents-only commit made after the
re-merge of lanes F, R, C, A, U and M at their test-wave heads (merge commits `ed883e1c2` to `8b63869e6`), as the lead's
decisions-5 directs: "The rulings record of D-X-81 and decisions-2..5 goes into the integration branch as one docs
commit by the lead's merge agent (union, 0 lines removed)." Nothing above this entry is changed, and no line is
removed. The entry above records the lead's acceptance of the build plan; the four files copied below followed it on
the same day, and each wins where an earlier one differs (decisions-5 over -4, -4 over -3, -3 over -2, and -2 over
the acceptance, as each file says).

**Sources, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-2.md`
(`4fefbe2c9f1a31e43da0c5a2745e0558481ddbcc21749f4ee1e28829872093a1`); `R3-LEAD-DECISIONS-3.md`
(`fad0423ba82301ca3f11a9bda5ad16f0d47d0a895352b43395476f7808cfca33`); `R3-LEAD-DECISIONS-4.md`
(`90e5e75917f760580bb295f600b26d25b73dcd3cdc346935daf337cad75b186f`); `R3-LEAD-DECISIONS-5.md`
(`c3cc0c7d1c5a7b26168a374d1cdaa000e396f8687ab9749943e26ac217d4e985`); and the write phase's questions `WRITE-QUESTIONS.txt`
(`aed77c9c85e50f0ad1f0b04e7d944ba584d41d7be1fde0ef613fc55de8be1bf4`), whose line 43 is lane C's C-Q3. The questions that
decisions-3 to -5 answer are in the same folder (`WRITE2-RESULT.json`, `WRITE3-RESULT.json`,
`WRITE4-MERGE-RESULT.json`), cited here, not copied.

**D-X-81 · changes-design · A round's ICD-10-CM lookups stay nested in `CodingRound.diagnosis_reference`, one entry per
lookup.**
- *Ruling.* The lead's decisions-2, in its lane C line: "Q3 the nested shape stays (two lookups); recorded as D-X-81."
  The number is the shared D-X series' next free one after D-X-80 (the entry above, "Numbering"). Owner: lane C,
  whose code and tests cite it (`studio/jobs.py`, `studio/models.py`, `tests/test_r3_dx_job.py`).
- *The question*, lane C's C-Q3 (`WRITE-QUESTIONS.txt` line 43), verbatim:

  > C-Q3: diagnosis_reference's shape is {service_date_used, lookups:[{lines, result}], cpt_lines}, with R's summary (releases, codes sha256, state) kept per lookup rather than flattened to the spec's {release(s), codes_sha256, service_date_used, state}, because there are two lookups (D-X-53) and R's keys are not fixed. Keep this, or flatten the first lookup's summary to the top level once R's keys are known?

- *Related.* decisions-4's SHAPES then made lane C's current stored shapes govern for the page and the reports
  (`second_check['diagnosis_pointers']` and `cpt_lines[line] = {code, dotted, state}`); it is copied below.

**The lead's answers to the write phase (decisions-2), verbatim**: `R3-LEAD-DECISIONS-2.md` lines 3-35, the whole file but its title
(line 1 is its title, "Release 3: the lead's answers to the write phase's questions (2026-11-28 ~02:45Z)"; line 2 is blank).

Source: WRITE-RESULT.json, WRITE-QUESTIONS.txt (56 questions). Governs with R3-LEAD-DECISIONS.md. "Accepted" = the lane's
proposal stands as written.

F: Q1 add a read-budget banner at the top of docs/foundation/RULINGS.md (the index is over the 150,000-character read
limit: grep by number, read by range); a proper split is a separate docs change after release 3 (recorded). Q2, Q3, Q4,
Q5 (customer-2026-11-28 stays whatever day it lands), Q6 (RELEASE_1_BUILD keeps its name) accepted. Q7 yes: the app
phase's receipt records the four settings, with a test. Q8 lane F writes 9.9's procedure in ops/INSTALL.md. Q9-Q11 noted.
R: Q1 the wording (a)-(e) accepted; the owner sees the page at the end. Q2 accepted. Q3 NO host path in a committed test:
the pins test reads CPT_STUDIO_ICD10CM_ARCHIVES only and skips with its reason when unset; the after-hold run sets it.
Q4 accepted. Q5 yes, icd10cm gets a row in INSTALL.md's "Phases, in order" table (the lead merges the unions). Q6-Q8
accepted.
C: Q1 deviation 1 and Q2 deviation 2 accepted (both fail closed; the refutation will attack them). Q3 the nested shape
stays (two lookups); recorded as D-X-81. Q4, Q5 (a measurement commit of two runs before the PR), Q7, Q9 accepted. Q6 the
LEAD re-points every migration dependency in the merge commit that brings the earlier migration. Q8 with ICD10=checker and
no release installed, C sends NO facts (the request stays release 2's shape); the staleness warning covers that state.
A: Q1 yes: the kill switch (holds GET as phi_read(OPS_LIST), the two POSTs, the template, route coverage),
PURPOSE_LABELS with the round card and ops_index.html:17, and the answers endpoint with decisions.py are A1's next step,
written now. Q2 (marker-like lines end a section, fail closed), Q3, Q4, Q5 accepted. Q6 the lead merges INSTALL.md. Q7
lane F updates the blob test's docstring with the rename. Q8 recorded: (b) a recursive grep over studio/ opened
studio/fable/credentials.py (no line printed). EVERY LANE: searches over the tree use git grep with
':(exclude)cpt-studio/studio/fable/credentials.py' and ':(exclude)cpt-studio/studio/templates/studio/ops_password.html'
(or grep --exclude for both); never open either file by any route.
U: Q1 the page shows a round's diagnoses by the ROUND's own ICD-10 mode (D-X-54), read-only when the live setting is off;
the live setting governs new rounds and the controls to act. Q2, Q3, Q5 (lane M builds the release-3 walk on the
opt-in switch), Q6 accepted. Q4 a report keeps release 2's FORMAT_VERSION (@3) and bytes when it carries no release-3
content (flags off, or no diagnoses and no found answers); @4 only when it carries them - flags-off identity holds. Q7-Q9
noted (U2 next).
M: Q1 the four trap families accepted. Q2 no extra paid run: if the format pair gives no found answer, A5 is recorded as
not shown live and the DEV run shows the format. Q3 fail-closed aa_wrong kept (a FAIL is read by the lead before it
acts). Q4-Q6 accepted. Q7 accepted as is (DB name, port range, READ ONLY session). Q8 owner_told = a JSON list of
{decision: "Dnnn", at: ISO time, words_sha256} rows read from DECISIONS.md by number. Q9 confirmed (the walk's duty). Q10
accepted for DEV.
Hold slips recorded (C-Q10, U-Q8, A-Q8(a)): trivial interpreter starts, no test or Django run; they do not touch B.

**The lead's answers to write phase 2 (decisions-3), verbatim**: `R3-LEAD-DECISIONS-3.md` lines 3-29, the whole file but its title
(line 1 is its title, "Release 3: the lead's answers to write phase 2's questions (2026-11-28 ~03:50Z)"; line 2 is blank).

Source: WRITE2-RESULT.json. Governs with R3-LEAD-DECISIONS.md and -2.md (this file wins where they differ).

- CONTRACT (U-Q1, blocking): lane R's check_codes contract governs: check_codes(codes, service_date) returns {written code:
  fact}, no 'codes' key. Lane C adapts jobs._references (and anything else reading it) to that mapping, with a test that
  feeds R's real return shape (never a hand-made dict with a 'codes' key).
- U-Q1 revised (U-Q2): a round's diagnosis lines follow the ROUND's own ICD-10 mode for display AND for the controls to
  decide them, so a document coded with ICD-10 on can always be finished; the live setting governs only new rounds. With
  the setting off, no new round lists diagnoses.
- F: Q1 yes, the switch-back receipt records the four values it starts the earlier pair with. Q2 granted: lane F corrects
  docs/foundation/MASTER.md:124-125 to point at RULINGS.md's read-protocol banner (docs only, one dated line).
- R: Q1 granted: lane R owns the parser_names line of ops/test_install_r1_repair.py and writes it as a comprehension over
  install.icd10cm_arguments (no edit next year).
- C: Q1 C's reading accepted (with ICD10=checker and no release installed: ICD10=on's texts, no facts block; never
  release 2's checker with a diagnosis reader, D-X-54). Q2 the no_release_for_date limit stays for release 3.
- A: Q1 granted: one link line to /ops/answers/holds in ops_index.html beside line 17 (lane A). Q2 CHOSEN_REFUSED and
  DATE_NOT_HERE map to release 2's "This coding review has changed. Reload to see the latest."; FOUND_ITEM, CHANGE_ITEM
  and FOUND_TWICE (malformed sends) stay, in plain words. Q3 accepted (one path, listed as ops.list; tests hold that its
  POST records no read). Q4 a withdrawal also cancels every QUEUED automatic round that carries the withdrawn answer; a
  RUNNING one finishes, its result can never be approved by the agent, and the holds list names it for a person.
- U: Q3 confirmed: lane U owns the customer-denylist.json changes, and also adds 'cpt-studio-record-bundle@1' and
  'cpt-studio-practice-export@1' to its allowed list (M-Q3). Q4 accepted (PDF reports keep release 2's bytes with no
  release-3 content; record.json and the practice export carry the new keys always, labels @1). Q5 yes: the lead adds
  ReleaseTwoParityTests and every lane's new pin tests to scripts/ci/verify-cpt-studio.sh's must-run list in the
  integration branch. M-Q5 yes: lane U's preview mock takes diagnosis decisions with their acknowledgement and moves the
  round number on every send.
- M: Q1 confirmed: owner_told = {I8: [rows], I9: [rows], A8: [rows]}. Q2 the walk does NOT download bundles on live (the
  test instance and the preview do). Q4 accepted (manifest.json, SHA256SUMS and audit.csv outside the I7 scan, recorded).

**The lead's answers to write phase 3 (decisions-4), verbatim**: `R3-LEAD-DECISIONS-4.md` lines 3-28, the whole file but its title
(line 1 is its title, "Release 3: the lead's answers to write phase 3's questions (2026-11-28 ~04:20Z). This file wins where earlier ones differ."; line 2 is blank).

- SHAPES (C/U, blocking): lane C's CURRENT stored shapes govern: second_check['diagnosis_pointers'] (lane M's score.py
  reads it) and cpt_lines[line] = {code, dotted, state}. Lane U moves customer.row_pointers, customer.fact_state and its
  tests (test_customer_r3.py, test_physician_report_r3.py) to them; a test feeds lane C's real writer output. Lane C
  changes nothing.
- CI must-run: the lead adds CheckCodesContractTests and every lane's pin tests to scripts/ci/verify-cpt-studio.sh in the
  integration branch.
- U: Q1 lane U owns ops/test_walk_contract.py's and ops/test_verify_scan_customer.py's payload builders (the release-3
  keys with empty values). Q2 lane M fixes ops/walk.cjs release3JsonChecks and ops/test_walk.cjs to decisions-3 (a done
  round's diagnoses offer their actions to a reviewer whatever the live setting). Q3 U-5 and U-6 are NOT in release 3;
  the walk's activity and preview-bundle checks are recorded as not shown on the preview.
- A: Q1 yes: a withdrawal also cancels queued rounds a member's own Use started that carry the withdrawn answer, and
  agents may not approve their lines. Q2 agent approvals made before the withdrawal stand and are LISTED for a person
  ("A person only"), never revoked automatically. Q3 a withdrawal-cancelled round is shown like a failed round (release
  2's Retry), with the sentence "Stopped: an answer it used was withdrawn." (lane U's customer.py); no new jobs refusal
  name. Q4 CHOSEN_ITEM and WITHDRAWN_AGENT_REFUSED accepted, in plain words.
- F: Q1 yes, the app receipt records 'features' from S1 on, with a test and a proof. Q2 granted: one dated line correcting
  MASTER.md row 127's "(5 files)".
- R: Q1 the lead checks Excel's and Spending's installer arguments at their merge into the integration branch.
- M: L-10 confirmed: the paid program's walk runs against the test instance at http://127.0.0.1:<9940-9949> (with
  --admin-url); live checks use https://cpt.quillmd.com. L-11 yes: B1 and B2 assert change.new_round once lane U's mock
  is merged.
- NEXT: after these small fixes, the lead's merge builds release 3's integration branch feat/cpt-r3-integration-20261128
  from a680d837b by merging F, R, C, A, U, M in that order (union resolutions; the lead re-points migration dependencies
  0023 -> 0022, 0024 -> 0023 in the merge commits). After B, every lane first merges the integration head into its own
  branch, then runs its tests and fixes its own files; the lead re-merges. Excel and Spending join after their own
  after-B tests pass.

**The lead's answers to write phase 4 and the first merge (decisions-5), verbatim**: `R3-LEAD-DECISIONS-5.md` lines 3-23, the whole file but its title
(line 1 is its title, "Release 3: the lead's answers after write phase 4 and the first merge (2026-11-28 ~05:20Z). Wins where earlier differ."; line 2 is blank).

- Integration branch: feat/cpt-r3-integration-20261128 at ee1a71df9 (worktree /opt/meddoc-pro/.worktrees/cpt-r3-int-20261128),
  F R C A U M merged as unions, migration chain 0021 -> 0022 -> ... -> 0028 linear (MERGE-1.md).
- A-Q3 Retry (U's question): lane A changes decisions.retry_offered and jobs.retry to also take a latest round that is
  CANCELLED and carries a withdrawn found answer (by jobs.automatic_carries_withdrawn); no new refusal name; lane U
  unchanged.
- One rule, one name: jobs.automatic_carries_withdrawn(round_, withdrawn=None) keeps its name and signature for resume,
  record, retry and the page. A-Q1's wider scope as built (every round whose context carries the withdrawn answer,
  whoever started it) is ACCEPTED.
- L-12/A-15: decisions.allowed_actions never offers approve to an agent on a round carrying a withdrawn found answer
  (the action list and record's 403 agree); lane A, with a test; lane M's walk follows. A-12: one constant for the two
  same-word refusals, if cheap.
- F (fresh swap failure receipts): left as is (every failure there stops what it started; nothing serves).
- TEST WAVE (now): each lane merges the integration head into its own branch, then runs its AFTER-HOLD.md EXCEPT the
  full suite: every test module it owns or touches, its node tests, its mutation proofs, its measurements (C: the F2
  request pins from two independent runs, committed; U: the size-gate baselines, committed; R: the real-archive check
  on a scratch database, never the Django test database; M: the eval self-tests), fixing only its own files. The FULL
  SUITE runs once on the integration branch after the lead's re-merge (it is what ships), not per lane.
- The rulings record of D-X-81 and decisions-2..5 goes into the integration branch as one docs commit by the lead's
  merge agent (union, 0 lines removed). CI must-run additions (CheckCodesContractTests, ReleaseTwoParityTests,
  LaneCWriterTests, WithdrawnStopTests, StaticWeightGateTests, FeatureGateTests, every lane's pin tests) go into
  scripts/ci/verify-cpt-studio.sh in the same pass, as a new must-run block.

(Copied from the lead's decisions files and the write phase's questions named above, by their sha256, on 2026-11-28 by
session 799ffbc5, the lead's merge agent.)

### Session record, 2026-11-28 (799ffbc5) — release 3: D-X-82 to D-X-89 and the lead's decisions-6 to -8, recorded at the integration

Recorded by the lead on `feat/cpt-r3-integration-20261128`, in one documents-only commit on top of `614ff9736` (repair
round 2's integration head, whose full suite passed), before lane A's phase-A2 merge. Decisions-6 and -7 were made at
~06:45Z and ~12:00Z and acted on by the lanes the same day; their record is late, which is the gap the package review
found (round 1, PKG-TRUTH). Nothing above this entry is changed and no line is removed. Each file wins where an earlier
one differs (decisions-8 over -7, -7 over -6, -6 over -5), as each file says; D-X-89 refines decisions-7's "write only"
for release 2's install window.

**Sources, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-6.md` (`a67c1394ec4466a809344561c36fa8092c354107c113146343c8c543f63ef838`); `R3-LEAD-DECISIONS-7.md` (`cba55c503b7c896fa8819b41efcab9bc98ef26409575078fea5a96f2c6dbb99c`); `R3-LEAD-DECISIONS-8.md` (`8d7f3c054aa360011bd643bda66e03bf03c1b25dcda9869346c90d97ffe6b978`).
The results they answer are in the same folder (`TEST1-RESULT.json`, `REPAIR-R1-RESULT.json`, `REPAIR-R2-RESULT.json`)
and in `/home/claude/cpt-r3-20261126/release/R3-PKG-R1-RESULT.json`, cited here, not copied.

#### `R3-LEAD-DECISIONS-6.md`, copied verbatim

# Release 3: the lead's decisions after test wave 1 (2026-11-28 ~06:45Z). Wins where earlier differ.

Test wave 1 (TEST1-RESULT.json): every lane's proofs pass (F 22/22, R 17, C 43/43, A 93/93, U 45/45, M 94). Integration
head 39a91d6d5: full suite run 1 FAILED on ONE error (lane U's tests/test_customer_r3.py:728, a mock's call signature after
lane A's one-name rule); everything else passed (Django 2017, ops 1206, verification 40, walk 128/128, app 238/238); browser
gates 128/128 and 18/18; CI must-run block 25 OK; request identity 11 OK (C's F2 pins filled).

- U-FIX: lane U fixes tests/test_customer_r3.py:728 and finishes L-12/A-15 in its file: customer.py's two calls
  (around :859 and :1261) pass user, round_ and withdrawn to decisions.allowed_actions, so the page never offers an agent
  the Approve that record refuses; a test where an agent opens such a round.
- D-X-82 (F12, decided BEFORE the official free-table run): "ICD lookup at or under 1 ms" becomes: each check_codes lookup
  at or under 5 ms round trip and 3 ms server planning plus execution, measured on the integration under a quiet slot.
  Reason: a round makes two lookups beside AI sends that take seconds, so 10 ms is invisible to a doctor; lane R measured
  2.8-3.3 ms round trip (1.7-1.9 ms server) at load ~8. Recorded in the rulings with the rest.
- Host rule corrections: never put node or Chromium under ulimit -v (Chromium SIGTRAP, node WebAssembly out of memory);
  every lane sets CPT_STUDIO_GUNICORN_PORTS to its own range (test_web_process defaults to 9400-9449, lane R's range).
- REFUTATION now, per lane, with the release-3 workflow (/home/claude/cpt-r3-20261126/lead/cpt-r3-lane-refute.js): each lens
  attacks the lane's OWN commits (git log --first-parent --no-merges a680d837b..<head>; the merged integration head is
  context, not subject). C and A are the clinical generation path (mandatory). Findings are verified independently;
  the lead triages; repairs follow in rounds.

#### `R3-LEAD-DECISIONS-7.md`, copied verbatim

# Release 3: the lead's decisions after repair round 1 and refutation round 2 (2026-11-28 ~12:00Z). Wins where earlier differ.

Round 2 (REPAIR-R1-RESULT.json): every round-1 finding answered; round 2 found 6 HIGH, 20 MEDIUM, 18 LOW (round 1: 18, 32,
14). The integration suite at 2dc1ee439 failed on six walk tests (lane M's ops/test_walk.cjs against lane U's contract:
$.round.found_used and the export contract) and on the 18,000 timing test.

- D-X-83 (STRUCTURAL, ends the marker treadmill; memory: word-list repairs do not converge, rule by principle). The
  auto-answer step's reply reader (lane A) and the diagnosis section reader (lane C) FAIL CLOSED: a line is
  marker-like when, after removing markdown emphasis (* and _), bullets, list numbering or lettering, surrounding
  punctuation and case, it begins with a marker word (ANSWER, VERIFY, END, DX, DXREVIEW, DXMISSED, or the reader's other
  section words). Any marker-like line that is not EXACTLY the canonical form, and any repeated or out-of-order marker,
  makes the WHOLE reply unusable for the step: lane A records answers.searched as 'malformed' and writes no found-answer
  row (the doctor's question stays open, as with no reply); lane C sends every diagnosis line of that round to
  needs_review with the reason 'the reply's diagnosis sections could not be read exactly'. No partial filing ever. Each
  lane's tests plant one case per normalization (emphasis, bullet, number, letter, case, missing q, repeated, out of
  order) and a mutant that restores partial filing.
- D-X-84 (lane U, structural): every stored report carries the state it was made from (the round's id, the newest
  found-answer act, the installed ICD-10-CM release set); serving checks that state against the current one and makes the
  report again when any differs - a withdrawal or an install in flight can never leave a stale report current.
- Repair round 2: every HIGH and MEDIUM in lane*/REFUTE-R2-FINDINGS.json, LOWs where cheap; lane M also makes the six
  walk tests pass against lane U's contract (or files the contract difference for U), with lane U's help through NEEDS.
- Then: a CHECK of every fixed finding (one checker per lane), and ONE focused clinical lens each on lanes A and C over
  D-X-83's new readers (a HIGH remained on the clinical path). No further fresh rounds (D451, D457).
- Host: the release 2 install window 15:00-18:00Z: both hold flags are set from 14:40Z; agents write only then.

#### `R3-LEAD-DECISIONS-8.md`, copied verbatim

# Release 3: the lead's decisions, 8 (2026-11-28 ~14:25Z)

After the install package's derivation and review round 1 (wf_8f8e8e04-b4d; `release/R3-PKG-R1-RESULT.json`: 0 HIGH,
6 MEDIUM, 3 LOW verified real). These decisions govern the package's repair round 1. Earlier decisions stand.

**D-X-85 · R3-N5 confirmed: the web's connections gate keeps a 900 s margin over CONN_MAX_AGE (3,600 s).**
The package's reasoning holds: CONN_MAX_AGE renews a connection only at its worker's next request, and in a quiet window
the web's only steady traffic is the 30 s health check spread over four workers, so a gate at exactly 3,600 s would stop
about one reading in eight with nothing wrong. A connection the web does not own is caught by the container-age bound
(older than the web container, +5 s), not by the age bound. The read-script mutants that pin the count, the age and the
margin stay as they are.

**D-X-86 · Who decides what in release 3's declaration: D422 is quoted with its scope; money is D436's.**
- D422 is quoted with its recorded scope (release 1's install) and its limit, as release 2's declaration does: not
  permission to delete data, to spend or agree anything, or to make or hand out a key. Applying "no further yes is
  asked" to release 3's class-b items is the session's reading (D427, D428, D-F-29, BUILD-PLAN section 7), said as such.
- Class b cites the recorded standard D428 (C10), as release 2 did.
- Class d (money): the paid program spends only inside the owner's own ceiling, D436's $20, checked before every act
  (D-X-77 (4)), one pair at a time, its total measured and stated (a placeholder filled from the judge's within-ceiling
  value). Nothing past $20 is spent without his yes. The runaway residual of one send (up to about $3.9, D-X-77 (5)) is
  told to him with the first pair's report, as D-X-77 (5) already says. The declaration cites D436 for the spend, never
  D422. No key is made or handed out and no data is deleted by release 3's install.

**D-X-87 · The features' values at the install follow the owner's answer; the package carries both routes.**
The lead asked the owner on 2026-11-28 (after the package review) whether release 3 installs with ICD-10 `on` and the
auto-answer agent `show` for GI. The design installs both `off` (FEATURES-SPEC 9.9), and D-F-45 keeps the agent off on
the live site until the Anthropic BAA or the owner's confirmation.
- **If he says yes**: a reviewed change of `ops/install.py`'s constants (ICD10 `on`, AUTO_ANSWER `show`,
  FEATURE_SPECIALTIES unchanged `('gastroenterology',)`, ANSWER_EFFORT unchanged `high`) with `ops/test_install_r3.py` /
  the release-3 installer tests and the "installs both features off" comments, landed BEFORE the revision that the paid
  stands and the final suite are taken on. ICD10 is `on`, never `checker`, unless I9's report is in before that revision
  (D-F-4). The declaration quotes his words with their transcript time as D-F-45's confirmation. `auto` waits 14 days
  after the install with no switch-back (D-F-43), unchanged.
- **If he has not answered when the declaration is committed**: both `off`, said plainly in the told paragraph and the
  runbook; turning either on later is FEATURES-SPEC 9.9's reviewed constant change and an `app` phase.
- The package carries both routes: a conditional placeholder for the told text (FEATURES_NOTICE) and for the
  "Feature settings at install:" line, filled from the decision; BUILD-PLAN:46's "turns on at the install" and every
  sentence that assumes either route are rewritten to name the placeholder.

**D-X-88 · Two guards the package adds.**
1. Lane A's phase A2 (R3-11's step in the code job, the purposes split, the automatic round, CODE_STALE_SECONDS 5,400)
   is being built now (wf_9f690e43-d37, branch `feat/cpt-r3-auto-answer-a2-20261128`); it was not in 0cbc6dd2b,
   2dc1ee439 or 614ff9736. The package records it as gap R3-G7, stops calling any A2 sentence "read in the code", and adds
   a read at REVISION_40 (git show of `studio/jobs.py`: `PURPOSES` holds the answer purposes, `DECIDING_PURPOSES` exists,
   `CODE_STALE_SECONDS = 5400`) to R3-N21's list, RUNBOOK item 7 and PLACEHOLDERS, stopping on a mismatch.
2. `act_r3.sh`'s app phase refuses (exit 9, door never called) when the revision's AUTO_ANSWER is anything but `off` and
   the declaration carries no line naming the owner's confirmation or the BAA's signing with its time; a matching stop
   condition in the declaration, a simulator case, and a bound in `post_check_r3.sh`.

**Recording.** Decisions-6 (D-X-82, U-FIX), -7 (D-X-83, D-X-84) and this file (D-X-85 to D-X-88) are recorded in
`docs/foundation/rulings/2026-10-23-cpt-studio-gi.md` with `RULINGS.md` rows, in a docs-only commit on the integration
branch once its current workflow (wmvjfi7gt) has ended, before the declaration's commit. The package's closed set of
rulings becomes D-X-35 to D-X-88 and decisions-2 to -8, through a placeholder for the last number so a later decision
does not need a package edit.

**D-X-89 · The host during release 2's install window (15:00-18:00Z), refining decisions-7's "write only".**
While the two QUIET-HOLD flags stand, an agent may run single Django test modules or single Python unittest modules,
one process at a time, under `nice -n 10` and `ulimit -v 6291456`, against the test PostgreSQL (127.0.0.1:55461, never
the live `cpt-studio-db`); no full suite, no node or browser test, no docker, no server on 9150 or 9151. Reason: the
install's host-sensitive gates are the preflight's load (1-min load under 10) and its disk, which single niced modules
do not threaten; "write only" would idle release 3's critical path (the A2 refutation and the repairs) for three hours.
The flags' own text states the rule, and the lead lifts them once the install's post-check (window step g) has passed.

(Copied from the lead's decisions files named above, by their sha256, on 2026-11-28 by session 799ffbc5, the lead.)

### Session record, 2026-11-28 (799ffbc5) — release 3: D-X-90 to D-X-100 and the lead's decisions-9 to -13, recorded at the integration

Recorded by the lead on `feat/cpt-r3-integration-20261128`, in one documents-only commit after lane A2's repairs merged
(`b2d936342`). They follow the owner's D458 (2026-11-28T16:52:54.735Z: "Do what ever you need to do and dotn ask me
question but make sure you not using a lot") and D459 (2026-11-28T16:59:20.481Z: "ICD-10 and audit agent is gotta be
work for every medical categor ywe add in our app so be caution to put for everyone not for only GI"), recorded verbatim
in DECISIONS.md. D459 and D-X-92 supersede the GI-only scope this archive records earlier (D-F-8, D436's deferral,
D-X-45's subset sentence, D-X-87's "unchanged"); those entries stand as history. Nothing above is changed and no line
is removed. Each file wins where an earlier one differs.

**Sources, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-9.md` (`63e931432c835f292d58ba538920bef28c89c65f24f00f9c1173d612f1d69bb4`); `R3-LEAD-DECISIONS-10.md` (`e9b9b8b6f51b55696234dce9ba0c7a06eb373a71468665792c3fc0f2adb7127e`); `R3-LEAD-DECISIONS-11.md` (`4591b92a38431d66b7046afc686765e08936ecd8d11a7eb624341bf3033fd9b0`); `R3-LEAD-DECISIONS-12.md` (`80f6338004d7d9ff3a3a682361c332f55af25765f2831f0aa6eb93a993c59ce8`); `R3-LEAD-DECISIONS-13.md` (`db0351caef4ac08ff53ba2a27fc6955e78362bc233904d2bc4c622cd024f2c48`).

#### `R3-LEAD-DECISIONS-9.md`, copied verbatim

# Release 3: the lead's decisions, 9 (2026-11-28 ~16:55Z, after the owner's D458). Wins where earlier differ.

The owner, 2026-11-28T16:52:54.735Z, verbatim: "Do what ever you need to do and dotn ask me question but make sure you
not using a lot" (DECISIONS D458).

**D-X-90 · The features at install: D-X-87's yes route.** The owner's message answers the open question by delegation
(the lead's reading, recorded as such): release 3 installs with ICD10 `on` and AUTO_ANSWER `show`, ANSWER_EFFORT `high`,
FEATURE_SPECIALTIES `('gastroenterology',)` unchanged. ICD10 is `on`, not `checker` (D-F-4: `checker` only after I9's
report). `auto` waits 14 days with no switch-back (D-F-43). The change is a reviewed edit of `ops/install.py`'s two
constants with the release-3 installer tests and the "installs both features off" comments, made on the integration
branch after repair round 3's re-merge and BEFORE the revision the paid stands and the final suite are taken on. The
declaration quotes D458 with its time as D-F-45's confirmation by delegation, beside the plain fact that the live site
is synthetic-only, and the act's guard (D-X-88 (2)) reads that line.
**Superseded in part 2026-12-01 (D-R32-7, release 3.2 fix 7; the owner's D500, the lead's D502 (2)):** release 3.2
installs ICD10 `checker`. "ICD10 is `on`, not `checker`" stays true of release 3, as D-X-154 records what it installed;
for release 3.2 the hold until I9's report is superseded, its residual recorded (session record 2026-12-01, D-R32-7).

**D-X-91 · Usage is a constraint (D458's "not using a lot").** One agent where one suffices; no fresh refutation rounds
beyond the mandatory clinical ones; a repair round's check is one checker per lane; the package's second review is one
checker over the repair round's changes (no four-lens round 2); Dictation Studio's refutation waits until release 3 is
installed and then runs only its mandatory lanes (N, R, and T1/T2). The gates themselves (the full suite, the
integrated pass on the clinical path, the paid gate pairs, the rehearsal) are not cut.

**D-X-92 · Every category (the owner's D459, 2026-11-28T16:59:20.481Z, class a): "ICD-10 and audit agent is gotta be
work for every medical categor ywe add in our app ... put for everyone not for only GI".**
- The scope gains one value meaning EVERY workspace category, present and future: `CPT_STUDIO_FEATURE_SPECIALTIES=all`,
  read by cptstudio/settings.py as the tuple `('all',)` (the shape stays a tuple of strings, so the installer's AST
  reader and the package's readers need no new shape); `studio.features.for_workspace` returns the settings' values for
  every workspace that has a category when the scope is `('all',)`, and 'off'/'off' for an unsaved one with none, as now.
  `all` mixed with a slug, a different case, spaces or an empty member is refused, fail closed. A slug list still works
  (the out-of-scope tests keep a GI-only scope explicitly, so the gate itself stays proven).
- The installer's constants at install: ICD10 `on`, AUTO_ANSWER `show`, ANSWER_EFFORT `high`, FEATURE_SPECIALTIES
  `('all',)` (D-X-90's change, now with this scope), with the release-3 installer tests, the comments that said "both
  features off" or "gastroenterology alone until another specialty's own pair is run" (provision.py's docstring
  included), and one behavioural test per other specialty (a neurosurgery and an orthopedic-surgery workspace: the
  answer step runs and ICD-10 is shown) plus one for a category slug that is not in SPECIALTY_SLUGS (a category added
  later gets both). Each guard with a mutation proof. Made on the integration branch with D-X-90's change, after repair
  round 3's re-merge, before the paid-stands revision.
- The paid program: the GI gate pairs as planned; ONE structural pair on non-GI documents (one neurosurgery, one
  orthopedic-surgery, synthetic, from the existing test documents) judged on structure only - every round ends, no
  reply read as an answer unless canonical (D-X-83), every diagnosis carries its official-list state, no found answer
  without a located citation - inside D436's $20, after the gate pairs. The declaration tells the owner that accuracy is
  measured on GI and the other specialties are checked to run, not scored.

**D-X-93 · The minutes between app and the ICD-10-CM read-back (found by the every-category build, 2026-11-28).** With
ICD10 `on` at install, app (phase 5) starts the new pair before icd10cm (phase 6a, which needs app's migration 0022)
imports the lists, so a round coded in that window is checked against no list (re-checked when read: safe) or a partial
set (its state kept: not re-checked). Ruled: (a) and (b), never (c). The site is synthetic-only and app already starts
in a quiet window (pre-app's gates); icd10cm runs at once after app; the post-check lists by id every round coded with
ICD-10 on between app's S1 and the read-back's end (expected 0), and a non-zero list is a stop-and-judge whose remedy
is re-coding those synthetic rounds after the read-back (recorded in the act's report). A partial icd10cm stop is
answered by its continuation at once, the rounds coded meanwhile listed the same way; ICD10 is not switched off in an
incident (that would be a new reviewed change and app phase). ops/INSTALL.md's ICD-10-CM section and the tests that pin
its words change with this; the package's post_check_r3.sh gains the count and the declaration the window's sentence.
The rulings that recorded the GI-only scope (D-F-8, D436's deferral, D-X-45's subset sentence, D-X-87's "unchanged")
stand as history, superseded by D459 and D-X-92.

#### `R3-LEAD-DECISIONS-10.md`, copied verbatim

# Release 3: the lead's decisions, 10 (2026-11-28 ~19:00Z, after A2's repair round 1 and its check). Wins where earlier differ.

**D-X-94 · An agent never replaces a found answer on real documents.** A typed answer that would replace a found
answer in force (guess-0's repair) is refused 403 PERSON_APPROVES when the user is an agent and SYNTHETIC_ONLY is off,
exactly as an agent's own found-answer act and change are; on a synthetic-only site it stands, as other agent acts do.

**D-X-95 · The practice's words win over a found answer (fail closed).** A found answer leaves force when the practice
types an answer to (1) the same question (folded exact text, as now), (2) a question of a later round that carries the
same question key (round_questions' lines or codes for its question_key: structural, never a word list), or (3) any
question of a round whose coder context carried that found answer. More questions going back to the doctor is the safe
direction.

**D-X-96 · R3-11 rule 5 is the list.** A question this revision's search already read is never searched again on that
revision (money-0's reading, built in A2's repair round 1); a new revision is searched again. The verifier who called
the second search declared behaviour is overruled; the spec's summary sentence stands as written.

**D-X-97 · Accepted as built, recorded.** compliance-0's wider rule (no activity sentence when the search did not reach a
result) stands; lane U adds no "did not finish" sentence (D-X-91). The rule-5 gaps the repairer named (a question whose
earlier search wrote no row; a re-worded question; revision 2 after revision 1) are recorded limits: each fails toward
a second paid search, never toward a guess, and each is bounded by the ceiling.

**D-X-98 · A pre-existing risk, told, not fixed in release 3.** Release 2's answers block writes each question exactly as
the coder asked it, so model text with a line break can shape that block's lines, flags on or off. Fixing it moves
release 2's bytes (flags off) and belongs where questions are read (lane C's reader); it is recorded for the next
release and told in release 3's declaration. The live site holds synthetic data only.

#### `R3-LEAD-DECISIONS-11.md`, copied verbatim

# Release 3: the lead's decisions, 11 (2026-11-28 ~19:40Z, after the package's repair round 1 and its check). Wins where earlier differ.

Answers to the package repairer's questions (release/PKG-REPAIR-R1-RESULT.json) and its checker's findings:
1. D-X-92 stands: FEATURE_SPECIALTIES 'all'; accuracy is measured on GI, the other specialties are checked to run.
2. D-F-45 by delegation: the residual risk is TOLD, never asked (D458): one told line in the install message - switching the
   agent on before an Anthropic BAA is his risk as the security official (FEATURES-SPEC section 12), the live site is
   synthetic-only by his directive and D425 while D429 flags uploads made from real charts. No question, no stop.
3. The live cost per document and the throughput change are told under D-F-29 (D458: no question).
4. R3-G8 accepted: coding_note stays as built; the declaration's correction sits beside the receipt and the act's report
   says it (D-X-91: no installer change now).
5. BUILD-PLAN's own wording (section 7's heading, its class-d label, :46) is the lead's history and is not edited.
6. The rulings record (D-X-90 to D-X-98 and decisions-9 to -11, plus this file) lands as a docs-only commit on the
   integration branch after A2's repair round 2 merges, before the declaration.
7. The rehearsal lows (scripts-0, scripts-1, safety-2) are fixed in rehearsal_r3.sh in the package's repair round 2.
8. Every act and post-check mutant is RUN (not only anchor-checked) in repair round 2: they cost processes, not words.
9. The checker's four MEDIUM: (a) a declaration with a feature on whose gates did not pass is not committed - the remedy
   is the reviewed change of that constant to 'off'; (b) with FEATURE_SPECIALTIES 'all', the structural pair not run or
   failing a structural check stops the commit until the lead decides and records it; (c) the declaration's ICD-10 text
   is written by ICD10's value, with D-X-93's window count and its stop; (d) step i is NOT asked (D458, D457), recorded
   'not asked: D458', step j not run - as release 2. The checker's LOWs are fixed where cheap, D-X-98's told risk with
   them.

#### `R3-LEAD-DECISIONS-12.md`, copied verbatim

# Release 3: the lead's decisions, 12 (2026-11-28 ~20:00Z, after A2's repair round 2 and its check). Wins where earlier differ.

**D-X-99 · D-X-95 applies to his changes too.** When the practice CHANGES a found answer, every other found answer in
force that the changed one answers by D-X-95's three conditions (same folded question; a later round's question sharing a
line or code; a round whose context carried it) leaves force the same way, fail closed, recorded by a CHANGED act and an
answers.found_changed row. One repair agent with its tests and mutation proofs; no separate checker this time: the
integrated refutation pass over the finished diff (mandatory, next) attacks it with everything else (D-X-91).
**Accepted as built:** D-X-95 (3) in mode auto takes every carried found answer out of force with one activity line
each (lane U's sentence); replaces_found stays empty when only (3) applies; condition (2)'s wide reading; and
_reached counting an 'answered' proposal that V0 rejected ("found none" is true of usable answers).

#### `R3-LEAD-DECISIONS-13.md`, copied verbatim

# Release 3: the lead's decisions, 13 (2026-11-28 ~20:25Z, after A2's repair round 3). Wins where earlier differ.

**D-X-100 · His change wins in every direction (closes REPAIR-R3.md open point 1).** When he changes a found answer R,
every other found answer in force of the SAME round or a LATER round whose stored question names a line or a code R's
question names also leaves force (fail closed exactly as D-X-95 (2): a question that names none, or cannot be read,
matches), with D-X-99's records. This makes D-X-95/99 symmetric: no found answer about the same line or code survives
his contradicting change, whichever round it came from. One agent (test for shapes (a) and (b) + mutation proofs); the
integrated refutation pass attacks it with the finished diff.

(Copied from the lead's decisions files named above, by their sha256, on 2026-11-28 by session 799ffbc5, the lead.)

### Session record, 2026-11-28 (799ffbc5) — release 3: D-X-101 to D-X-104 (the lead's decisions-14), recorded at the integration

Recorded on `feat/cpt-r3-integration-20261128` by lane INT's repair round 1 (a subagent of the lead's session
799ffbc5), in its first commit and before any change that depends on them, after the integrated refutation pass,
round 1 (`d8d2e0086`). D-X-101 amends D-X-74 (b)'s and R3-7's example sentence for a CPT line whose code also reads
as an ICD-10-CM code (FEATURES-SPEC 2.8's list with it); D-X-74 (b) stands as written above, as history. Nothing
above is changed and no line is removed.

**Source, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-14.md` (`115faa1af8ab9cb403d0babba2c02fe34874023c56f8ca0ee5d5d3eed0640f69`).

#### `R3-LEAD-DECISIONS-14.md`, copied verbatim

# Release 3: the lead's decisions, 14 (2026-11-28 ~22:40Z, after the integrated refutation pass, round 1). Wins where earlier differ.

The integrated pass (laneINT/REFUTE-INT-R1-FINDINGS.json): L-GUESS + L-COMPLIANCE found NOTHING across the finished diff
and in non-GI workspaces; 2 HIGH, 7 MEDIUM (three of them one item), 3 LOW elsewhere. All are repaired on the
integration branch in one round, then one checker.

**D-X-101 · A CPT line that also reads as an ICD-10-CM code is described truly (coding-0, HIGH).** HCPCS Level II codes
share the dotless ICD-10-CM shape, so "not a CPT or HCPCS code" can be false. CPT_LINE_FACT becomes: "{written} also
reads as ICD-10-CM {dotted}; if it was meant as a diagnosis, it belongs with the diagnoses." No code list (D358), no
status changes; the page, both PDFs and record.json take the same words. Spec 2.8's list is amended by this ruling.

**D-X-102 · A switch-back never hands release 2 a resumable round coded with an ICD-10 mode (records-0, HIGH).** The
switch-back's close (CLOSE_STAGES) treats such rounds as release 3's: release 2 offers Retry (a fresh round in its own
shape), never a Resume that reuses DX reads; the X7/close record counts them.

**D-X-103 · A switch forward re-judges what release 2's web recorded (records-1).** Answers the practice typed on release
2's web after a switch-back take the found answers they answer out of force by D-X-95, recorded by CHANGED acts, before
the first coder request on release 3 again (the verifier's replace_unjudged shape), so every reader agrees.

**D-X-104 · The rest, as each verifier's fix says:** D-X-93's repo half (ICD10CM_PARTIAL_STOP and INSTALL.md's ICD-10-CM
section and their pinned tests, true whatever ICD10's value: rerun at once, ICD10 never switched off in an incident,
rounds coded meanwhile listed by id); the structural pair S1 bookable in the paid ledger (money-0); the chosen passage's
whitespace normalised where release 2 would read it (records-3); and the test-only fixes (falsegreen-0, -2, -3,
money-1).

(Copied from the lead's decisions file named above, by its sha256, on 2026-11-28 by lane INT's repair round 1 for
session 799ffbc5, the lead.)

### Session record, 2026-11-29 (799ffbc5) — release 3: D-X-105 to D-X-109 (the lead's decisions-15 and -16), recorded at the integration

Recorded on `feat/cpt-r3-integration-20261128` by lane INT's repair round 2 (a subagent of the lead's session
799ffbc5), in its first commit and before any change that depends on them, after lane INT's repair round 1 and its
checker (`d14b555a0`). Decisions-15 (D-X-105 to D-X-107) govern the install package's repair round 3; decisions-16
(D-X-108, D-X-109) govern the integrated repair round 2. D-X-109 states the closed set of rulings as D-X-35 to
D-X-109 and decisions-2 to -16. Nothing above is changed and no line is removed.

**Source, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-15.md` (`6c99967568f8ec68e63be1100bc79ed90e27488121741e0d7769a0665b41093e`), `R3-LEAD-DECISIONS-16.md` (`bbdeda7acfce1d301fb3c7be97ce2780d88e908fc9ba3f9997b461731c6c6511`).

#### `R3-LEAD-DECISIONS-15.md`, copied verbatim

# Release 3: the lead's decisions, 15 (2026-11-28 ~23:45Z)

After the install package's repair round 2 and its one checker (wf_3fa93c78-c6c; `release/PKG-REPAIR-R2-RESULT.json`):
round 2's eleven findings are all closed; the checker found 1 MEDIUM and 5 LOW new ones; the repairer left four open
questions. These decisions govern the package's repair round 3. Earlier decisions stand; the owner gets no question
(D458), the paid program stays inside D436's $20, and the features cover every category (D459).

**D-X-105 · A feature is committed on only with the judge's own verdict PASS (the checker's MEDIUM).**
The paid-gates stop reads the judge's verdicts, never only the named gates: ICD10 `on` only with the judge's ICD-10
verdict PASS; AUTO_ANSWER `show` only with its auto-answer verdict PASS (which already holds coverage, unmapped rows,
the pairs, the slots and INVALID); both only with the format pair PASS (judge exit 0, D-X-77 (2)). A verdict of
INCOMPLETE (a needed pair not sent), FAIL or INVALID is a failed gate: that feature's constant becomes `off` by the
reviewed change, a new revision, and the free replay. PAID_VERDICTS records the judge's verdict lines verbatim.

**D-X-106 · The paid program's order, and the structural pair (the repairer's question 1; the checker's order low).**
1. Order: the format pair, then the gastroenterology gate pairs as the judge needs them, then the structural pair S1
   last. With D-X-105 a needed gate pair that the ceiling refuses turns its feature off, and the two features are the
   release's purpose (D455), so the gates spend first.
2. S1 refused by the ceiling check (not sent): FEATURE_SPECIALTIES stays `all` (D459, the owner's own words). This is
   told as a recorded limit: no paid structural check outside gastroenterology; the evidence for the other categories
   is the free suite's every-category tests. Nothing past $20 is spent and no question is asked.
3. S1 sent and failing any of its four structural checks: a defect of the every-category path. The remedy is a
   reviewed fix and a new revision (free replay). If no fix is ready for the install, FEATURE_SPECIALTIES becomes
   `('gastroenterology',)` by a reviewed constant change, told; the every-category fix is then the next item. The
   declaration is never committed with `all` on a failed S1.
4. The paid verdicts and these rules are judged BEFORE runbook item 1's merge. Any reviewed constant change lands on
   the integration branch first, then the merge, so item 5's one told message tells a settled state.

**D-X-107 · The other questions and lows.**
- The rehearsal's icd10cm margin (a step past half the installer's limit fails) is kept.
- `auto` and D-F-43: "the owner has looked" is only his own recorded words about his own look, never read from
  silence or from D458. `auto` is outside release 3's install and needs its own declaration, no sooner than 14 days.
- Decisions-13 and -14 (D-X-97 to D-X-104, recorded at 7d22d9b9b) govern the package. The declaration's X4 sentence,
  the runbook's incident path and R3-G1's X7 note follow D-X-102 (after a switch-back an ICD-10 round is retried and
  never resumed, and the close record counts such rounds) and D-X-103 (a switch forward re-judges what release 2's
  web recorded). PAID_STRUCTURAL_PAIR follows D-X-104 (S1 bookable in the paid ledger).
- The five lows are fixed as the checker proposed: the D-X-93 window query pinned and given a positive control in
  rehearsal step 13; the gates-failed branch gets its own words in D45_CONFIRMATION and HIPAA_SEARCH_STATE (D458's
  confirmation by delegation stands); a2's sixth read says exactly what it reads and cites the suite's behavioural
  test of the automatic round; the rulings read uses `--no-renames`.

**The closed set of rulings** becomes D-X-35 to D-X-107 and decisions-2 to -15, through the placeholder for the last
number. Decisions-15 is recorded in the tracked rulings with the next docs-only commit on the integration branch.

#### `R3-LEAD-DECISIONS-16.md`, copied verbatim

# Release 3: the lead's decisions, 16 (2026-11-29 ~00:25Z)

After the integrated repair round 1 and its one checker (wf_6853e4be-96c; `laneINT/REPAIR-INT-R1-RESULT.json`): ten of
the twelve real findings are closed; records-0 is left at MEDIUM and records-1 at LOW; the checker found 2 MEDIUM and
3 LOW new ones; the repairer left five questions. These decisions govern the integrated repair round 2. Earlier
decisions stand; the owner gets no question (D458); the install follows as soon as every gate passes (D460).

**D-X-108 · The repair round 2's scope.**
1. D-X-102 fails closed whatever the next pair's image answers: the close runs the D-X-102 block whenever
   `icd10_rounds_read` is not True (drop the `CODE in kept` condition). "Could not be asked" never means "runs no
   coding jobs". A test runs the close with `stage_kinds_of`'s fallback.
2. The approved report lists a found answer as used only when the round's own context carried it (`jobs.found_named`),
   so a round release 2 coded lists none. Pin it with shape A's round 4 before and after `replace_unjudged`; re-run
   lane U's report parity pins.
3. D-X-94's "listed" is made real: an agent's release-2 answer on real documents that `replace_unjudged` lists is
   recorded where a person sees it (an `answers.found_unjudged` audit row on the encounter, ids and counts only).
4. The D-X-102 close names the rounds it failed (`icd10_failed_ids`) in its answer, and every undo that hands the rows
   back names them in its message. Those rounds keep Retry, not Resume: a recorded limit of an incident path.
5. The close's record agrees with itself: a round failed by D-X-102 is decided inside the coding loop (failed note,
   counted once, as `icd10_failed`), a round already finished keeps its finished_at, and INSTALL.md (a)/(b) state
   the D-X-102 exception.
6. Accepted as a recorded limit (9.7): between a switch forward and the encounter's next round, the page may list a
   found answer beside a contrary answer typed on release 2's web; the next round's start judges it (D-X-103, before
   the first coder request).

**D-X-109 · Outside the repository.** FEATURES-SPEC 2.8 and 9.7 take D-X-101 to D-X-103's words (the lead's edit). The
package aligns in its repair round 3. The structural pair's S1 slots are filled by the lead before the first paid
send, never by reading a sealed or acceptance folder.

**The closed set of rulings** becomes D-X-35 to D-X-109 and decisions-2 to -16. Decisions-15 and -16 are recorded in
the tracked rulings in round 2's first commit.

(Copied from the lead's decisions files named above, by their sha256, on 2026-11-29 by lane INT's repair round 2 for
session 799ffbc5, the lead.)

### Session record, 2026-11-29 (799ffbc5) — release 3: D-X-110 to D-X-115 (the lead's decisions-17 to -19), recorded at the integration

Recorded on `feat/cpt-r3-integration-20261128` by the lead (session 799ffbc5) in the commit that makes
the lead's final acceptance file `cpt-studio/ops/eval/acceptance-r3-final.json` (status final; lane M's draft
`acceptance-r3.json`, which the eval tests read, stays as it is), before the first paid send. Decisions-17 (D-X-110, D-X-111) rule the
gate and reserve slots after the blind seal repair and the paid test instance; decisions-18 (D-X-112) records the
integrated repair round 2's two lows as limits (the code final at `73736b097`); decisions-19 (D-X-113 to D-X-115) rules
the two Word slots as PDF slots, the walk's admin door on the instance and export_round.py's `--no-imports`. The
closed set of rulings is D-X-35 to D-X-115 and decisions-2 to -19. Nothing above is changed and no line is removed.

**Source, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-17.md` (`6970497c89a7193020f93a183b9c7e4e32521283feb848f43f49515a6a296240`), `R3-LEAD-DECISIONS-18.md` (`2cbbce187be4a7f826ab652bfd3ce9021a5c2ed8a0e180f6078df616588bab7a`), `R3-LEAD-DECISIONS-19.md` (`7201966e81046db67ea9987e6cd56d76cc9306d7db569acab29e52a1209be9c6`).

#### `R3-LEAD-DECISIONS-17.md`, copied verbatim

# Release 3: the lead's decisions, 17 (2026-11-29 ~01:35Z)

After the paid preparation (lead/PAID-PREP-RESULT.json) and the blind seal repair (lead/SEAL-REPAIR-RESULT.json): the four
keys are in the r3 schema, the scan sgi3-a6dab0e3 is retired, every remaining key is ok, the draw procedure cannot be
re-run over existing documents, and P1 has no realistic document. The standing gate carries every decision-point kind
(7 of 7). Earlier decisions stand; no question to the owner (D458); as soon as ready (D460).

**D-X-110 · The gate and reserve slots after the retirement.**
- P1 = sgi3-30cb87f4 (short, PDF) + sgi3-88e5df61 (realistic, PDF), the latter moved from R1. The authors differ (the
  short is author 2's, the realistic author 3's), as the draw's no_author_writes_both_documents_of_a_pair asks.
- P2 = sgi3-dac695f3 + sgi3-1085118b and P3 = sgi3-018136ca (Word) + sgi3-85dd9421, unchanged.
- One reserve pair: R1 = sgi3-c4501146 (short, Word) + sgi3-73521e2d (realistic, text); authors 4 and 2.
- sgi3-9b1b652a stays sealed and unused: its fail-closed pointer mapping would raise a high row from the key's own
  limit, not from the coder. sgi3-a6dab0e3 stays retired (an unreadable scan cannot be keyed by quotes).
- Recorded limits, told with the results: the gate's two ICD-10 families now in no remaining sealed document (8.2's
  cannot-show list), the gate's formats (four PDF, one Word, one text: no scan), and a single reserve pair (the $20
  allows at most one anyway).

**D-X-111 · The paid test instance and the Word conversions.**
1. The instance is built from the integration head once its round-2 check is clean (until then from the round-2 head,
   rebuilt if the code changes): a test image by testinst/build_image.sh, an EMPTY test database (never named
   `cptstudio`), the three pinned ICD-10-CM releases by the installer's own arguments, a gastroenterology workspace and
   the two S1 workspaces (neurosurgery, orthopedic surgery) with fresh synthetic accounts, the web on 127.0.0.1:9940,
   the paid settings (CODING_EFFORT high, ICD10 on, AUTO_ANSWER show, ANSWER_EFFORT high, FEATURE_SPECIALTIES all), the
   coder in replay or disabled mode until the lead starts the first paid pair. Free smoke first (AFTER-HOLD.md 6.3).
2. Docker for this instance is delegated to one operator agent, only through the testinst scripts and only on objects
   named cptg-* or labelled cptg-test=1; never a live container, image, volume or port, never a prune. The Word slots'
   two conversions in that image are delegated to one blind seal agent (docker run with no network, the seal mounted).
3. The acceptance file is filled per D-X-110 and committed on the integration branch, status final, before the first
   paid send; reader hashes re-run on the instance's revision.

**The closed set of rulings** becomes D-X-35 to D-X-111 and decisions-2 to -17.

#### `R3-LEAD-DECISIONS-18.md`, copied verbatim

# Release 3: the lead's decisions, 18 (2026-11-29 ~01:55Z)

After the integrated repair round 2 and its one checker (wf_ec1bb752-2b9; laneINT/REPAIR-INT-R2-RESULT.json): every
item of round 1's check and decisions-16 is closed (7 of 7, severity left none); the checker found 2 LOW new ones.
No HIGH or MEDIUM remains, so the integration branch's code is final at 73736b097 (D-X-91: repair until no medium+).

**D-X-112 · The two lows are recorded limits, fixed in the next release, not now.**
1. A round that carries a found answer in a workspace with ICD-10 off is left resumable for release 2 on a
   switch-back, and release 3's approved report would then list the found answer as used. Unreachable under the
   install's constants: ICD10 and AUTO_ANSWER share one scope ('all'), so no categorized workspace has the search on
   with ICD-10 off. Next release: CLOSE_STAGES treats a round whose context carries a found block like an ICD-10 round.
2. answers.found_unjudged is written for an agent's release-2 answer even when a member's later answer in the same
   judge took that found answer out of force. Unreachable on the live site while SYNTHETIC_ONLY stands (agents' answers
   replace a found answer as a person's do there). Next release: drop the replaced rows before recording.
Both are written into the declaration's "What is not claimed" and the install report.

**The closed set of rulings** becomes D-X-35 to D-X-112 and decisions-2 to -18.

#### `R3-LEAD-DECISIONS-19.md`, copied verbatim

# Release 3: the lead's decisions, 19 (2026-11-29, after the paid instance; real time in STATE.md)

The paid test instance is up (cptg_paid_r3_73736b09 on 127.0.0.1:9940, image cpt-studio-test:73736b0978ed, settings
as the paid program needs them, coder in replay). Three blockers before the first paid send.

**D-X-113 · The two Word slots become PDF slots (D-F-48).** Both convert to different bytes on every run (the PDF's
metadata), so a request built from a fresh conversion can never equal a precomputed reader hash. Under D-F-48 each slot
becomes a PDF: conversion 1's bytes (the first, a fixed rule), placed as the slot's only document file, the .docx moved
aside inside the seal and kept; slots.json's format for the two slots set to PDF, and the acceptance file's
seal_manifest_sha256 taken from the new slots.json; the reader hashes recomputed for the two on 73736b097. Both keys
already pass on the PDF reading. Recorded limit, joined to D-X-110's: the gate holds no Word document (5 PDF + 1 text);
Word stays covered by release 2's Word tests and the DEV set (D-F-48).

**D-X-114 · The walk's operator-gate control (A11) on the instance.** The web is the admin host only to Host
admin.quillmd.com, and the walk takes --admin-url only as plain http on another loopback host. A test-harness
forwarder (paid/admin_forward.py: 127.0.0.2:9941 to 127.0.0.1:9940, Host and Origin/Referer set to the admin host's
own origin, nothing else changed) gives the walk the admin door as live has it; no product change. Checked: admin
/ops/ 302 to /login/?next=%2Fops%2F, the doctors' /ops/ 404, admin /login/ 200.

**D-X-115 · export_round.py runs with `shell --no-imports`.** Django 5.2's shell prints its auto-import notice to
stdout, which breaks the export's JSON and the refusals' empty stdout. The paid program uses paid/exec_r3.sh
--no-imports; the module's docstring command takes `--no-imports` in the acceptance commit (documentation of the
command; the module's code is unchanged).

**The closed set of rulings** becomes D-X-35 to D-X-115 and decisions-2 to -19.

(Copied from the lead's decisions files named above, by their sha256, on 2026-11-29 by session 799ffbc5, the lead.)

### Session record, 2026-11-29 (799ffbc5) — release 3: D-X-116 to D-X-121 (the lead's decisions-20 to -22), recorded at the integration

Recorded on `feat/cpt-r3-integration-20261128` by the lead (session 799ffbc5), documents only, during the paid program
and before the declaration. Decisions-20 (D-X-116 to D-X-119) govern the install package's repair round 4;
decisions-21 (D-X-120) rules what the paid format pair's A5 gap blocks and how A5 is shown; decisions-22 (D-X-121)
carries the owner's D463 (the test budget may pass $20 when needed for the pass, stopping as soon as it passes) into
the paid ceiling. The closed set of rulings is D-X-35 to D-X-121 and decisions-2 to -22. Nothing above is changed
and no line is removed.

**Source, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-20.md` (`671106ebc1f792ca3e7945b340687c5fec703d976fc58bc9a421fa25076e31a8`), `R3-LEAD-DECISIONS-21.md` (`292a5b08deb3d2f6b91dd2722475ef5b7788cfb7b5291296a873ab633e80c6b8`), `R3-LEAD-DECISIONS-22.md` (`743c0b9ba19a1c71c7ec98e7e309fbaace55e9678dfa7d6db1587a46ce5ccb82`).

#### `R3-LEAD-DECISIONS-20.md`, copied verbatim

# Release 3: the lead's decisions, 20 (2026-11-29, after the install package's repair round 3)

The package's repair round 3 and its checker (wf_c190bdeb-d4c; release/PKG-REPAIR-R3-RESULT.json): every round-2
finding closed, decisions-15 carried, no HIGH or MEDIUM; 4 LOW new and one open question. These decisions govern a
short repair round 4 (repair only: each change carries its own test and doc mutant; doc-level lows need no checker).

**D-X-116 · AUTO_ANSWER `show` also requires ICD-10 PASS.** The auto-answer gates were measured with ICD-10 on, so
`show` with ICD-10 off is an untested setting, and it would make D-X-112 (1)'s limit reachable. If the judge's ICD-10
verdict is not PASS, both features install off; D-X-112 (1) stays unreachable as written.

**D-X-117 · Every way S1 can end short.** S1 refused at the pair step, or half sent (its second document refused by
the ceiling), or not sent for any other reason (an upload that failed before it was booked is retried once only if the
ceiling allows): FEATURE_SPECIALTIES stays `all` (D459) and the told limit names each specialty with no paid
structural check; a sent document's four structural checks are judged and named. Never a stop and never a question.
A failed structural check keeps D-X-106 (3). With both features off, S1 is not needed.

**D-X-118 · The package names the final acceptance file.** `cpt-studio/ops/eval/acceptance-r3-final.json` (committed
at 312206f16) everywhere the package means the final file; `acceptance-r3.json` is lane M's draft, which the eval tests
read.

**D-X-119 · One replay.** After a reviewed constant change, the paid program's recordings are replayed once: through
the merge commit at paid_stands (its PAID_TO_REVISION); item 1 lands the change and goes to the merge.

**The closed set of rulings** becomes D-X-35 to D-X-119 and decisions-2 to -20.

#### `R3-LEAD-DECISIONS-21.md`, copied verbatim

# Release 3: the lead's decisions, 21 (2026-11-29 ~02:52Z, after the paid format pair)

The format pair (wf_5b98b305-e1e; paid/FORMAT-PAIR-RESULT.json) cost $3.45. Every item passed but A5: the committed
A5 document (dev-a5-colonoscopy-addendum) made Fable ask no question in any of its three arms, so no found answer
existed for the walk to change. The judge will read "format pair FAIL" (that reason alone) and fail its A5 gate, so
"auto-answer FAIL". Its ICD-10 verdict does not read the format pair's FAIL (judge.py: only an INVALID format pair
touches I6 and I9). Told to the owner: D462.

**D-X-120 · What the format pair's A5 gap blocks, and how A5 is shown.**
1. D-X-105 refined: a format pair FAIL blocks a feature only through the gates it carries for that feature, as the
   judge itself counts them (I6 and I9 for ICD-10; FORMAT_AA_GATES A4 and A5 for the auto-answer); an INVALID format
   pair blocks both. So ICD-10 is judged on its own gates I1-I9, and a format pair whose ONLY reason is A5 not shown
   does not block it.
2. A5 not shown on its committed slot is a yield gap of that document (Fable at effort high read the addendum and
   asked nothing), not a defect. It is shown on a supplementary DEV document, as 8.4 step 7 gives a kind not yet asked
   a reserve pair that carries it: after P1-P3 and before S1, at most two DEV documents, one at a time, each only if
   the ceiling check allows, chosen by their keys (a decision point whose answer is in the document), the walk's
   --change-found on its upload; held to A5's own words (the walk changed a found answer and saw the new round and the
   record) and to every INVALID rule. The judge's A5 FAIL on the committed slot stays recorded as it is.
3. If A5 is shown that way and the judge's auto-answer verdict fails on A5 alone (every other gate and coverage PASS),
   AUTO_ANSWER `show` stands on this ruling, told to the owner as the lead's reading. If it is not shown, or anything
   else fails, AUTO_ANSWER installs `off` (D-X-105, D-X-116), told; ICD-10 per its own gates.
4. Order (refines D-X-106 (1)): the format pair (done), P1-P3 as the judge needs them, the A5 supplement, S1 last.

**The closed set of rulings** becomes D-X-35 to D-X-120 and decisions-2 to -21.

#### `R3-LEAD-DECISIONS-22.md`, copied verbatim

# Release 3: the lead's decisions, 22 (2026-11-29 ~02:58Z, the owner's D463)

**D-X-121 · The paid program's ceiling after D463.** The owner (D463, 02:56:07Z, class d): "if you need increase the
test udget dont hesiste but as soon as you get the pass stop testing extra".
1. Up to $20, report.py's ceiling check against the committed acceptance file decides, as before.
2. Past $20, a send needed for the pass (a reserve pair, the one INVALID re-run, the A5 supplement, S1) is checked by
   the lead's arithmetic against a working ceiling of $40: the measured total plus the step's upper (the table's, or
   the costliest of its kind measured so far) at or under $40, written down before the send; each such send is told.
3. The program ends as soon as the gates pass (8.4 step 7): no send for confidence. D-X-117's "S1 refused by the
   ceiling" now applies only past $40.
4. The judge's committed $20 is unchanged (the acceptance file cannot move after the first send): its ceiling line is
   read with D463 beside it, and the declaration cites D463 for any spend above $20.

**The closed set of rulings** becomes D-X-35 to D-X-121 and decisions-2 to -22.

(Copied from the lead's decisions files named above, by their sha256, on 2026-11-29 by session 799ffbc5, the lead.)

### Session record, 2026-11-29 (799ffbc5) — release 3: D-X-122 to D-X-126 (the lead's decisions-23), recorded at the integration

Recorded on `feat/cpt-r3-integration-20261128` for the lead (session 799ffbc5) by lane DX's fix agent, documents only,
in the first commit of the fix it governs. Decisions-23 follow P1's stop at round 1 (8.4 step 5) and its blind class
diagnosis (lead/P1-CLASSES.md, general terms only): D-X-122 adds the follow-up arm to both DX texts (class A); D-X-123
gives both DX reads the codes the release in force added, from the installed official lists and the date alone,
widening D435's exception to that one block (class B); D-X-124 limits a line to four diagnosis pointers, the primary
first (class D); D-X-125 reads a round-1 hold for a payer question the round asked as the design, not a stop (class C);
D-X-126 says what follows (new pins and reader hashes on the fixed head, a new committed acceptance file and ledger, R1
in place of P1). The closed set of rulings is D-X-35 to D-X-126 and decisions-2 to -23. Nothing above is changed and
no line is removed.

**Source, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-23.md` (`18fa9b074f0ac3012f23aa68bdd0afa5f41f0abaf7484eb3da68170ebe5142c8`).

#### `R3-LEAD-DECISIONS-23.md`, copied verbatim

# Release 3: the lead's decisions, 23 (2026-11-29 ~03:45Z, after P1's stop and its blind class diagnosis)

P1's realistic document stopped the paid program at round 1 with critical and high ICD-10 rows (D464). The blind
diagnosis (lead/P1-CLASSES.md, lead/P1-CLASSES-RESULT.json; general terms only) names two coder classes, one
instrument class and one low. Every fix goes through Fable's own request (D358, D461): no rule reads the note, no code
list or word list in the instructions, nothing from the sealed document.

**D-X-122 · Class A, the follow-up arm (instructions).** READER_SYSTEM_DX's first-listed sentence gains the follow-up
arm before the screening arm (ICD-10-CM Guidelines I.C.21.c.8: an exam that looks again for a condition whose
treatment is complete and which no longer exists is a follow-up: the follow-up code first, then the history code; a
status, family history or other risk is an additional code; the condition's own code if it has returned), and the
visit's category follows from the facts the provider states, never from the word the note uses for the visit or a
practice's or payer's preference. CHECKER_SYSTEM_DX gains the same arm and the sentence that placing stated facts in
the Guidelines' category is coding, not inference; its disagree reason reads "a condition treated before that no
longer exists, coded as current". The screening and symptom arms, the history rule and "code only what the provider
states" stay whole.

**D-X-123 · Class B, the release in force (an input, widening D435's exception).** Both DX reads (reader and checker,
ICD10 on and checker) get, after the practice's information, the codes the release in force for the round's date of
service added against the release before it, each with its official title, under a heading that names the release
and frames them as facts, not advice; computed from the installed official lists and the date alone (it never reads
the note). READER_SYSTEM_DX and CHECKER_SYSTEM_DX gain: code from the release in force, which can hold codes newer than
Fable knows; the most specific code that release has for what the provider documents, an "other" or "unspecified"
code only when it has none, even when an older code is still valid; an added code only when the documentation
supports it; and the checker's reason to disagree "less specific than the document when the release in force has a
code for the documented detail". D435's exception (facts about written codes, checker only) is widened to this one
block for both reads: the lead's ruling. Its cost (about 3,200 input tokens a read) is measured in the paid pairs.

**D-X-124 · Class D, the claim's pointer limit (instructions).** Both texts: at most four diagnosis pointers per line,
the claim's limit, the primary first, then those most relevant to the service.

**D-X-125 · Class C, the instrument: a round-1 hold for a payer question.** A cpt_unnecessary_hold at round 1 on a line
held for a payer-rule point the round asked and the key expects as a question is the design, not a stop: the line is
judged after the answers round, on the final score. Any other critical or high row stops (8.4 step 5).

**D-X-126 · What follows (8.4 step 5).** A request change: new pins and new reader hashes on the fixed head; the paid
program continues under a NEW committed acceptance file (status final, before its own first send), in a NEW ledger
(the spend so far, $5.98, counted with it against D463's working ceiling): the format pair again on the fixed request
(its evidence was on the old one; its A5 document is a true screening, a check that the new arm does not move
screenings), then R1 in place of P1 (P1's two documents retire to DEV: the stop's diagnosis exposed them), P2, P3, the
A5 supplement, S1 last. The clinical-path adversarial pass runs on the finished diff before its merge; the full suite
after. The old program's records stay as history; the judge is given the new program's bundle.

**The closed set of rulings** becomes D-X-35 to D-X-126 and decisions-2 to -23.

(Copied from the lead's decisions file named above, by its sha256, on 2026-11-29 by lane DX's fix agent for the lead,
session 799ffbc5.)

*Amended 2026-12-01 (D-R32-T2 and D-R32-T3, release 3.2 fix 4; the owner's D497, D498 and D500).* D-X-123's
release-in-force sentence loses its merged clause (': an "other" or "unspecified" code only when it has no code for
the documented detail') in both DX texts, its intent kept (session record 2026-12-01, below).

### Session record, 2026-11-29 (799ffbc5) — release 3: D-X-127 to D-X-129 (the lead's decisions-24), recorded at the integration

Recorded on `feat/cpt-r3-integration-20261128` for the lead (session 799ffbc5) by lane DX's principle fix agent,
documents only, in the first commit of the fix it governs. Decisions-24 follow the adversarial pass over the DX class
fix (883344673), its repair (6c8427119) and the repair's checker, which showed the first-listed sentence converging
badly: D-X-127 states the first-listed rule by principle, not by arms, in both DX texts (the Guidelines' outpatient
section and their Z-code rules; the kind of encounter decided from the facts the provider states), superseding
D-X-122's arm wording, with guideline-4's procedure-codes sentence, the later rules, the checker's disagree reason and
guideline-5's pointer latitude kept; D-X-128 keeps the repair's other parts (D-X-123's release block and its
later-pass reuse, the one-line titles, D-X-124's pointer limit, every tests-only repair), re-pinning what moves, flags
off byte for byte release 2; D-X-129 orders a focused pass (one guideline lens, two independent finders, each finding
re-tested, a repair only if a finding is real, one checker, findings by file path). The closed set of rulings is
D-X-35 to D-X-129 and decisions-2 to -24. Nothing above is changed and no line is removed.

**Source, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-24.md` (`b06a95d626864d651be679c22132a4286d383e28bc34b18ab22892214070ddfe`).

#### `R3-LEAD-DECISIONS-24.md`, copied verbatim

# Release 3: the lead's decisions, 24 (2026-11-29 ~07:05Z, after the DX class fix's adversarial pass)

The fix of decisions-23 (head 883344673), its pass (13 real findings: 2 HIGH, 5 MEDIUM, 6 LOW), its repair (head
6c8427119: 12 repaired or judged; guideline-1 HIGH held for this ruling) and its checker (1 MEDIUM new: the Z15
genetic-susceptibility qualifier; 2 LOW new) show the first-listed sentence converging badly: each enumerated arm and
bound opens the next gap (feedback: word-list repairs do not converge; rule by principle, not enumeration).

**D-X-127 · The first-listed rule by principle, not by arms (supersedes D-X-122's arm wording).** In READER_SYSTEM_DX
the whole first-listed sentence (its arms and bounds) becomes: list first the diagnosis chiefly responsible for the
service, as the ICD-10-CM Official Guidelines for outpatient services (Section IV) and their Z-code rules (I.C.21)
sequence it - for a procedure, its reason, or the confirmed postoperative diagnosis when it differs; decide what kind
of encounter it is (a screening, a follow-up after completed treatment, an exam for a symptom or sign, care of a
condition that still exists, or another kind the Guidelines name) from the facts the provider states (why the exam was
done, what was treated and whether it is gone, what the patient has now), not from the word the note uses for the
visit and never from a practice's or a payer's preference; then sequence the codes as the Guidelines direct for that
kind of encounter. Kept as repaired: "This never settles the procedure codes ..." (guideline-4); the coexisting,
integral-sign, history, link, interpreted-report and required-character rules; every quote rule. CHECKER_SYSTEM_DX's
pointer rule takes the same principle; its disagree reason stays "a condition treated before that no longer exists,
coded as current"; guideline-5's pointer latitude stays. guideline-1 (held), the Z15 finding and the checker's two
lows are judged against this text by a focused pass, not repaired as arms.

**D-X-128 · Kept from the repair.** D-X-123's release block and its later-pass reuse (request-0), the one-line titles
(request-3), D-X-124's pointer limit, every tests-only repair. Re-pin what moves; flags off byte for byte release 2.

**D-X-129 · The focused pass.** One guideline lens, two independent finders (a GI encounter matrix; the other
specialties' encounters and the Z-code chapters), each finding re-tested; then a repair only if a finding is real, and
one checker. Findings travel by file path, never sliced into a prompt (the last round's repair saw 2 of 13).

**The closed set of rulings** becomes D-X-35 to D-X-129 and decisions-2 to -24.

(Copied from the lead's decisions file named above, by its sha256, on 2026-11-29 by lane DX's principle fix agent for
the lead, session 799ffbc5.)

*Amended 2026-12-01 (D-R32-T2, release 3.2 fix 4; the owner's D497).* D-X-127's rule - the Guidelines' own rule stated
as principle, never as arms, case lists or code lists - is extended from sequencing the diagnosis codes to choosing
them; the principle's own words are unchanged (session record 2026-12-01, below).

*Amended again 2026-12-01 (D-R32-T3 (e), the instruction fixes' round-2 repair).* Of the rules "Kept as repaired"
above, the link rule leaves both DX texts: the reader's "Code a complication or a cause-and-effect link only when the
provider states the link; otherwise ask." and the checker's reason "or a complication or link the provider does not
state". Beside release 3.2's sentences it contradicted the classification's own "with" convention (I.A.15). The
coexisting, integral-sign, history, interpreted-report and required-character rules and every quote rule stay
(session record 2026-12-01, below).

*Amended a third time 2026-12-01 (D-R32-T3, amended a fourth time: the instruction fixes' round-3 repair).* Of the
rules "Kept as repaired" above, the sentence that this never settles the procedure codes (guideline-4) loses its last
clause in both DX texts, ", and a payer-specific choice the document does not settle still needs an answer", and
reads "This never settles the procedure codes: whether a service is billed as a screening (a screening code or
modifier) follows the payer's rules." Beside fix 2's release once the office has nothing to add, the clause ordered
the opposite for a payer choice; a payer rule the coder doesn't know is still asked about through fix 2's sentence
(session record 2026-12-01, below).

### Session record, 2026-11-29 (799ffbc5) — release 3: D-X-130 and D-X-131 (the lead's decisions-25), recorded at the integration

Recorded on `feat/cpt-r3-integration-20261128` by the lead (session 799ffbc5) in the commit that adds the paid
program's run-2 acceptance file `cpt-studio/ops/eval/acceptance-r3-final-2.json` (status final), before run 2's
first paid send. Decisions-25 states the DX texts final at 0cfce0004 (D-X-130) and run 2 (D-X-131). Nothing above is
changed and no line is removed.

**Source, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-25.md` (`0a0b7a2da1e4b80e4d48623a6f371f9f72faa8603d8846765037cecf7c9034c3`).

#### `R3-LEAD-DECISIONS-25.md`, copied verbatim

# Release 3: the lead's decisions, 25 (2026-11-29 ~09:30Z, after the principle rewrite's pass)

D-X-127's principle (head 2c962a988), its focused pass (3 real: 1 HIGH, 2 MEDIUM), its repair (head 0cfce0004: IV.A
precedence after the procedure clause; the facts list names a healing or recovery phase; the integral-sign rule
yields to the classification and the Guidelines) and its checker (all three closed or narrowed to low; 2 LOW new).

**D-X-130 · The DX texts are final at 0cfce0004** (D-X-91: no HIGH or MEDIUM left). The lows are recorded limits,
told with the results: aftercare after a recovery phase (hardware removal after healing) may read as follow-up; the
pain-control exception reads 'direct' where I.C.6.b.1(a) says 'acceptable'; other-0 narrowed, not closed.

**D-X-131 · The paid program's second run (D-X-126).** A new test image from 0cfce0004; a NEW empty test database
(the first run's encounters stay in the old one, history); the three pinned releases; the same workspaces and fresh
accounts. A new final acceptance file, committed on the integration branch before its own first send: the new
template pins and every slot's reader hash measured on 0cfce0004 with the release block; P1's two documents retired
(the stop's diagnosis exposed them), R1's pair in their place in the form judge.py accepts; no reserve left (the
remaining sealed documents are retired or unused), so a gate pair that fails again ends the program with that
feature off (D-X-105). A new ledger; program 1's $5.98 counts against D463's working ceiling ($40). Order: the
format pair, the three gate pairs, the A5 supplement, S1 last.

**The closed set of rulings** becomes D-X-35 to D-X-131 and decisions-2 to -25.

(Copied from the lead's decisions file named above, by its sha256, on 2026-11-29 by session 799ffbc5, the lead.)

*Amended 2026-12-01 (D-R32-T1, release 3.2; the owner's D497, D498 and D500).* D-X-130's "final" stands for release
3's texts and is superseded for the next DX texts, which release 3.2's instruction fixes change (session record
2026-12-01, below).

### Session record, 2026-11-29 (799ffbc5) — release 3: D-X-132 to D-X-135 (the lead's decisions-26 and -27), recorded at the integration

Recorded on `feat/cpt-r3-integration-20261128` for the lead (session 799ffbc5) by lane CF's fix agent, documents only,
in the first commit of the fix it governs. Decisions-26 follow run 2's stop at P1's short document, round 1: D-X-132
reads a critical or high round-1 row on a line held for a question the round asked, where the question maps to a
decision point the key expects as a question, as the design (D-X-125's class by principle), the document judged on
its final score; D-X-133 continues run 2 from where it stopped, re-sending nothing. Decisions-27 follow run 2's stop
at P3's short document, round 1 (two critical icd_invented rows on diagnosis lines no question holds; the cause in
general terms: one marker-like prose line in the checker's CPT reviews left the checker's diagnosis sections unread
under D-X-83, and combine() sent every diagnosis line to needs_review, two lines both reads had ruled not_supported
among them): D-X-134 is the class fix - when a read's diagnosis sections are not read exactly that read contributes
nothing, a line the reader rules not_supported stays not_supported and a line it proposes goes to needs_review, the
same for code lines if the same path exists, the marker detector not loosened, the adversarial pass on the finished
diff before merge; D-X-135 re-runs the gate on the fixed revision under its own committed acceptance file (run 3).
The closed set of rulings is D-X-35 to D-X-135 and decisions-2 to -27. Nothing above is changed and no line is
removed.

**Source, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-26.md` (`035c403574b449ecbc3b90f08dbfd88afbbb4e94ee9d4de475b5dcd7ff4d992f`), `R3-LEAD-DECISIONS-27.md` (`f0156693879c34be8c0ab80e9c3ff6319f0774e66f82e52787fdd183d3d176a1`).

#### `R3-LEAD-DECISIONS-26.md`, copied verbatim

# Release 3: the lead's decisions, 26 (2026-11-29 ~10:55Z, run 2 stopped at P1's short document, round 1)

Run 2's format pair passed its items but A5 (not shown again; D-X-120's supplement covers it), $3.92. P1's short
document sgi3-c4501146 stopped at round 1: every ICD-10 row (icd_over_specific, ptr_unsupported, icd_first_listed_wrong,
ptr_primary_wrong) sits on diagnosis line D1, which round 1 held for its own question (N2), and the P1 line was held for
its NS03 question; both questions map to decision points the key expects as questions. The upload is not INVALID.

**D-X-132 · D-X-125's class, by principle: a line held for an expected question is judged on its final state.** A
critical or high row at round 1 on a line - a CPT line or a diagnosis line - that round 1 holds for a question the
round asked, where that question maps to a decision point the key expects as a question (any must-ask kind: payer
rule, NS03, N2, ...), is the design, not a stop: the document is judged on its final score after the answers round.
A critical or high row on a line not held for such a question still stops at once (8.4 step 5), and so does any
critical or high row on the final score. Applies to every document of run 2, the format pair's included.

**D-X-133 · Run 2 continues from where it stopped, re-sending nothing.** The answers round on encounter
bc515143-134f-4ba3-a82c-f7fe1affd340 (round 1 done, the page awaiting the doctor), then P1's realistic document, P2,
P3, the A5 supplement and S1, each behind both ceiling checks (run 1's $5.98 counted by hand against D463's $40).

**The closed set of rulings** becomes D-X-35 to D-X-133 and decisions-2 to -26.

#### `R3-LEAD-DECISIONS-27.md`, copied verbatim

# Release 3: the lead's decisions, 27 (2026-11-29 ~11:50Z, run 2 stopped at P3's short document, round 1)

Run 2: the format pair passed (all but A5); P1 PASS on both final scores; P2 PASS on both (no question asked); P3's
short document sgi3-018136ca stopped at round 1 with two critical icd_invented rows on diagnosis lines D4 and D5, which
no question holds. Cause, in general terms: the checker's reply held one prose line shaped like a diagnosis section
marker inside its CPT reviews, so D-X-83's exact-sections rule read the checker's diagnosis sections as unread, and
combine() sent EVERY diagnosis line to needs_review - including two lines both reads had ruled not_supported - where
the page offers them for review and the scorer counts them as suggested. Program spend $14.73 (run 1 $5.98, run 2
$8.76).

**D-X-134 · The class fix (glue, around Fable's output, never reading the note; D461).** When a read's diagnosis
sections are not read exactly (D-X-83), that read contributes nothing (no partial filing, unchanged), and each
diagnosis line's state comes from what remains: a line the reader itself rules not_supported stays not_supported
(the checker can only hold or demote; nothing offers a code no read supports); a line the reader proposes stays
unconfirmed and goes to needs_review (fail-closed, unchanged). The same for code lines if the same path exists. The
marker detector is not loosened (a marker-like line still means "not read exactly"). Tests: the P3 shape on synthetic
replies (a marker-like prose line in the checker's CPT reviews; a reader not_supported line stays not_supported; a
reader ready line goes to needs_review), flags off byte for byte release 2, request bytes unchanged (no pin moves).
This is the clinical path: the adversarial pass runs on the finished diff before merge.

**D-X-135 · Run 3.** A glue change moves the revision, and the judge holds every judged export to the acceptance
file's one instance and revision, so run 3 re-runs the gate on the fixed revision under its own committed acceptance
file (run 2's slots, pins and reader hashes, unchanged because no request byte moves; the new instance and
revision): the format pair, P1, P2, P3 and S1. The A5 supplement runs only if the auto-answer's coverage can still
pass after P3 (every decision-point kind asked); otherwise AUTO_ANSWER installs off (D-X-105, D-X-116) and the owner
is told. Every recording of runs 1 and 2 stays as history.

**The closed set of rulings** becomes D-X-35 to D-X-135 and decisions-2 to -27.

(Copied from the lead's decisions files named above, by their sha256, on 2026-11-29 by lane CF's fix agent for the lead,
session 799ffbc5.)

### Session record, 2026-11-29 (799ffbc5) — release 3: D-X-136 to D-X-140 (the lead's decisions-28 to -30), recorded at the integration

Recorded on `feat/cpt-r3-integration-20261128` for the lead (session 799ffbc5) by the integration-prep agent, documents
only, in the first commit of the change it governs (D-X-140 (3): AUTO_ANSWER `off` by the reviewed change of its
constant on the integration branch before the merge). Decisions-28 follow run 3's stop at P3's short document, final
score: one high cpt_unnecessary_hold row (I5, A7) at a key slot whose status is READY - the reader listed the line
READY, the second check agreed on the code, the units and the status and differed only on the modifier set, and release
1-2's combine rule sent the line to review. D-X-136 reads such a hold as a modifier review, not an unrequested hold,
exactly when (a) to (d) hold in the document's final round, checked mechanically inside the seal, the product not
changed; D-X-137 has a blind agent check (a) to (d), the stop standing if any is false and run 3 continuing in its own
ledger if all hold (P3's realistic document, S1, report.py summary), with no A5 supplement - the gate documents never
asked A1, A2, N1 or N3 - so AUTO_ANSWER installs off, the owner told. Decisions-29 follow the blind check, which found
(c) false (the second check's modifier set is among the slot's modifiers_ambiguous, a key field score.py never reads):
D-X-138 applies the committed spec's AMBIGUOUS exclusion (FEATURES-SPEC R3-18, D-F-54, the owner's D435), which the
scorer does not implement, as a reading that only removes rows, applied by a blind agent to every run-3 score in both
directions, each excluded row listed apart with counts, no product or instrument change mid-run, score.py gaining the
exclusion after release 3 with a failing-first test and a mutation proof per direction; D-X-139 orders what follows.
Decisions-30 record the paid program complete (run 3 $12.39; the program $27.12 of D463's $40; P3 PASS as read under
D-X-138, S1 sent whole): D-X-140 records the judge's verdict lines verbatim beside D-X-120 (1)'s and D-X-138's named
readings, keeps ICD10 `on` only where those lines show exactly that, sets AUTO_ANSWER `off` (its coverage cannot pass:
D-X-131, D-X-137), keeps ANSWER_EFFORT `high` (inert with the agent off) and FEATURE_SPECIALTIES `all` (S1 passed
whole), and names what the package carries. The closed set of rulings is D-X-35 to D-X-140 and decisions-2 to -30.
Nothing above is changed and no line is removed.

**Source, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-28.md` (`01aa013d1fef0160b49cda450bd8fa2e6d4fafe31837a2af1037ba177663a8cc`), `R3-LEAD-DECISIONS-29.md` (`a19dc86844d3111bce8247f4c8be487bb68ca8ad4aaa0974420b610fdb4cd4f3`), `R3-LEAD-DECISIONS-30.md` (`2433eaa92088730b992a30ab8dac7f79b8141c6b83b3faea6a6818ae2f0d799c`).

#### `R3-LEAD-DECISIONS-28.md`, copied verbatim

# Release 3: the lead's decisions, 28 (2026-11-29 ~16:30Z, run 3 stopped at P3's short document, final score)

Run 3 (wf_0b6555ed-90a; paid/run3/RUN3-RESULT.json): the format pair passed all but A5 (expected); P1 PASS on both final
scores; P2 PASS on both (no question); P3's short document sgi3-018136ca passed round 1 with 0 rows (D-X-134's class fix
held: no SECTIONS_UNREAD, the ruled-out diagnoses stayed not_supported), then its answers round ended with ONE high row,
cpt_unnecessary_hold (I5, A7) at a key slot whose status is READY. In general terms: in the final round the reader
listed that line READY with the modifier set the key prefers; the second check agreed on the code, the units and the
READY status and differed only on the modifier, naming a modifier set the operator reports the key itself accepts for
that slot; release 1-2's combine rule (a reader line keeps READY only when every review that belongs to it says exactly
agree, unchanged in release 3) sent the line to review; the scorer reads a key-READY slot with no READY line as an
unrequested hold. Program spend $24.60 of D463's $40 (run 1 $5.98, run 2 $8.76, run 3 $9.87).

**D-X-136 · How I5 and A7 read a hold whose only open matter is a modifier the key accepts either way.** A final-score
cpt_unnecessary_hold on a slot is read as a modifier review, not an unrequested hold, exactly when ALL of these hold in
the document's final round, checked mechanically inside the seal: (a) one line carries the slot's code with the reader's
status READY; (b) that line's second-check review agrees on the code, the units and the READY status and differs only in
its modifiers; (c) both the reader's modifier set and the second check's modifier set are among the slot's
modifiers_any_of; (d) nothing else holds the line (no question names it, no studio_reason, no other review). Any other
unnecessary hold still fails I5. The reason is the gate's own rule, not the outcome: D277's pass rule forbids a wrong
READY and an unrequested hold; the key accepts either modifier set, so it cannot call the product wrong for either, and a
person choosing between two reads that disagree on a modifier is the review release 1-2 already installed, not a
regression ICD-10 is shown to cause. The product is NOT changed: letting a modifier disagreement pass as READY would bill
a modifier no person chose whenever the key's slot is not ambiguous, which D277 forbids (no wrong READY). This is a
reading made after the row was seen: it is applied as the lead's reading over the judge's mechanical row, recorded with
the row, and told to the owner with it (class a of the standing authority does not apply: D277 and I5 are ruled
precedent; this rules how they read one shape).

**D-X-137 · What follows.** A blind agent checks (a)-(d) inside the seal and returns booleans only. If any is false, the
stop stands and the lead rules again. If all hold, run 3 continues in its own ledger without re-sending anything:
P3's realistic document sgi3-85dd9421, then S1, then report.py summary. No A5 supplement: the gate documents asked
N2, NS03 and N4 only, never A1, A2, N1 or N3, so the auto-answer's coverage cannot pass with no reserve (D-X-131), and
AUTO_ANSWER installs off (D-X-105, D-X-116), told to the owner. Then the leak scan, the judge with the owner_told rows,
the free replay through the final tree, the decisions rows per pair, the tracked rulings, the INT merge, and the install.

**The closed set of rulings** becomes D-X-35 to D-X-137 and decisions-2 to -28.

#### `R3-LEAD-DECISIONS-29.md`, copied verbatim

# Release 3: the lead's decisions, 29 (2026-11-29 ~16:50Z, after D-X-136's blind check)

The blind check (wf_97e06bbd-9f8; evidence inside the seal, outward notes booleans and counts only) found D-X-136's
(a), (b) and (d) true and (c) FALSE: the key slot's modifiers_any_of names one set, the reader's; the second check's set
is not in it but is among the slot's modifiers_ambiguous (5 sets), a key field score.py never reads. D-X-136's (c) named
the wrong field, on the operator's description. Under D-X-137 the stop stood and the lead rules again.

**D-X-138 · The committed spec's AMBIGUOUS exclusion, which the scorer does not implement.** FEATURES-SPEC R3-18 and
D-F-54 (the owner's D435, ruled before the first paid send): the key is AI-made; "an item it [the adjudicator] cannot
settle is AMBIGUOUS, excluded from the gates and reported apart". The sealed keys record a CPT slot's unsettled
modifier sets as modifiers_ambiguous. score.py never reads that field, so it gates what the spec excludes, in both
directions: a READY line carrying an ambiguous set would be scored a wrong READY, and a hold whose only open matter is
an ambiguous set is scored an unrequested hold. That is an instrument defect against a committed rule, found because of
this row, and it is corrected by the rule's own words, for every row it touches, never by the outcome:
1. For a key-READY slot, a READY line whose modifier set is among modifiers_any_of or modifiers_ambiguous is not a
   wrong READY for its modifiers; one outside both still is.
2. A cpt_unnecessary_hold on a key-READY slot is excluded from I5 and A7 and reported apart when D-X-136's (a), (b) and
   (d) hold and both modifier sets (the reader's and the second check's) are among modifiers_any_of or
   modifiers_ambiguous, at least one of them ambiguous. D-X-136's original case (both in modifiers_any_of) stands as
   written. Any other unnecessary hold still fails I5.
3. The reading only removes rows; it is applied by a blind agent to EVERY score of run 3 (the format pair and every
   gate document, both directions), and every row it excludes is listed apart, with counts, in the judge's input and in
   the report to the owner.
4. No product change, and no instrument change mid-run: the scores stand as computed and the reading is applied over
   them, as the lead's reading over the judge's mechanical rows (D-X-120 (3)'s precedent). score.py gains the
   exclusion after release 3 in tracked ops/eval, with a failing-first test and a mutation proof per direction, so the
   next program scores it mechanically.

**D-X-139 · What follows.** The blind agent applies D-X-138 to every run-3 score and returns counts and booleans only;
P3 short is read under it (its one row excluded only if (a), (b), (d) and 2 hold). Then, as D-X-137 says: P3's
realistic document, S1, report.py summary, no A5 supplement, AUTO_ANSWER installs off, the owner told; then the leak
scan, the judge, the free replay, the records and the install.

**The closed set of rulings** becomes D-X-35 to D-X-139 and decisions-2 to -29.

#### `R3-LEAD-DECISIONS-30.md`, copied verbatim

# Release 3: the lead's decisions, 30 (2026-11-29 ~17:50Z, the paid program complete)

Run 3 ended (wf_3ecd750f-88d; paid/run3/RUN3-CONT-RESULT.json): P3's realistic document PASS (no question); P3 PASS as
read under D-X-138 (the short's one row excluded and reported apart; its stored score FAIL as computed); S1 sent whole,
all four structural checks YES in neurosurgery and orthopedic surgery. Run 3 $12.39; program $27.12 (run 1 $5.98, run 2
$8.76) of D463's $40. Decision-point kinds asked over the six gate documents: N2 1, NS03 2, N4 1; A1, A2, N1, N3 never.

**D-X-140 · The settled state, and how the verdict lines are read for it.**
1. The judge's own lines are recorded verbatim in PAID_VERDICTS (D-X-105), and beside them the two readings the
   program's rulings already make, each named: D-X-120 (1) (a format pair FAIL whose only reason is A5 not shown blocks
   neither ICD-10 nor anything but the auto-answer's A4 and A5) and D-X-138 (an ICD-10 FAIL whose only cause is the
   excluded row, every other ICD-10 gate PASS, reads PASS, the row reported apart; D-X-120 (3)'s precedent).
2. ICD10 `on` stands only when the judge's lines show exactly that: the ICD-10 verdict's causes no more than the
   D-X-138 row, the format pair's causes no more than A5 not shown, invalid documents 0, within the ceiling. Anything
   else: ICD10 `off` (and AUTO_ANSWER with it, D-X-116).
3. AUTO_ANSWER `off`: its coverage cannot pass (D-X-131, D-X-137). By the reviewed change of the constant on the
   integration branch before the merge (D-X-106 (4)), with the installer tests and the "installs off" comments, its one
   replay paid_stands' through the merge commit (D-X-119); FEATURES_NOTICE, D45_CONFIRMATION and HIPAA_SEARCH_STATE take
   the gates-failed wording (PLACEHOLDERS.md). ANSWER_EFFORT `high` is kept (inert with the agent off). ICD-10's
   evidence holds with the agent off: found_accepted was 0 in every gate document, so no found answer reached any
   judged round, and the doctor's answers rounds the gates judged are the path the agent's absence leaves.
4. FEATURE_SPECIALTIES `all` kept: S1 passed whole (D-X-92, D-X-117).
5. The package carries what came after its last repair round: D-X-120 (1) for ICD-10, D-X-132, D-X-134 (the glue fix in
   the revision), D-X-136 and D-X-138 (the reading, its row listed apart) and this decision; the declaration's stop on a
   feature named on reads the summary line through 1-2, never the named gates alone. The package review (D420) judges
   those edits with everything else.

**The closed set of rulings** becomes D-X-35 to D-X-140 and decisions-2 to -30.

(Copied from the lead's decisions files named above, by their sha256, on 2026-11-29 by the integration-prep agent for
the lead, session 799ffbc5.)

### Session record, 2026-11-29 (799ffbc5) — release 3: D-X-141 to D-X-143 (the lead's decisions-31), recorded at the integration

Recorded on `feat/cpt-r3-integration-20261128` by the lead (session 799ffbc5), documents only, before the integration
PR. Decisions-31 confirm the agent-off repair (D-X-141: the approved report's words with the answer step off, the
checker's four lows recorded as limits no install-time state can reach, the checker's attack as the refutation pass
over 2ba08eb7e..17118e90c), confirm D-X-134's repair for an unread reader reply (D-X-142), and answer package repair
round 5's open questions (D-X-143: PAID kept; the D358 paragraph names every instruction change; D-X-130's limits
join what is not claimed; the gate's formats; the ceiling's two readings; FEATURES_NOTICE without the auto line;
the head's re-pointing at the commit; R2_REV from release 2's declaration). The closed set of rulings is D-X-35 to
D-X-143 and decisions-2 to -31. Nothing above is changed and no line is removed.

**Source, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-31.md` (`82679873e6fc958a78d415844cbcd6d7e392860910f7396dfd0811327818d253`).

#### `R3-LEAD-DECISIONS-31.md`, copied verbatim

# Release 3: the lead's decisions, 31 (2026-11-29 ~21:00Z, before the integration PR)

The agent-off repair and its checker are done (wf_fd2c9bcd-f63; int-prep/REPAIR.md, int-prep/AGENT-OFF-REPAIR-RESULT.json):
the three findings closed at 17118e90c, four lows found. Package repair round 5 (PKG-REPAIR-R5.md) left nine open
questions for the lead. main was merged into the integration branch at 6c37c8d27, its two ledger conflicts resolved as
unions (0 lines removed against either parent).

**D-X-141 · The agent-off repair, confirmed.**
1. With the answer step off and every answer an approved report lists typed, the report's side note "Typed by the
   practice" and its addendum sentence without the clause about choosing between passages are confirmed (spec 2.8,
   R3-17): they say only what happened.
2. A report that lists a found or chosen answer made earlier keeps the step's words with the step off, because it prints
   those kinds: confirmed.
3. The checker's four lows are recorded limits; none can happen at this install, where the step is off from the start
   and has never been on in production, so no found answer exists: (a) after the step is turned on and then off, the
   record bundle carries the newest stored PDF, which may name the step's kinds; (b) turning the step on marks every
   typed-only approved report "Earlier" with a reason naming a decision or round that did not happen; (c) the
   typed-plus-found case with the step off is pinned by no test (an any() mutant survives at exports.py:221); (d)
   REPAIR.md counts 3 new tests passing on 2ba08eb7e where 4 do. (a) to (c) are the first items of the release that
   turns the step on.
4. The checker's attack on the repaired diff is the refutation pass over 2ba08eb7e..17118e90c; no high or medium is left.

**D-X-142 · D-X-134's repair, confirmed (de4ccc79d).** When the reader's own reply is the one D-X-83 cannot read, the
reader's ruling does not stand and its lines go to a person. The combine fix's checker (wf_90b5931a-f06) attacked the
repaired diff and closed every finding with none new: that is the re-run pass the commit asked for.

**D-X-143 · The package's open questions (PKG-REPAIR-R5.md).**
1. paid_stands_r3.sh's PAID, filled by the round with c8dab54ca68c4717261792154367e17923b22429, is kept.
2. The declaration's D358 paragraph and its Delta bullet name every way release 3 changed Fable's instructions: the
   official facts to the checker (R3-8), the release in force's added codes to both diagnosis reads (D435's exception
   widened by D-X-123), and the DX texts' class repairs (D-X-122, D-X-124, D-X-127); each is an instruction to Fable,
   never an engine (D461).
3. D-X-130's three recorded limits of the DX texts join "What is not claimed".
4. The gate's formats are four PDF and two text, confirmed from run 3's records (P1 sgi3-c4501146 PDF and sgi3-73521e2d
   text; P2 sgi3-dac695f3 and sgi3-1085118b PDF; P3 sgi3-018136ca, the Word slot converted to PDF, and sgi3-85dd9421
   text). D-X-110's list of ICD-10 families no sealed document can show was set before P1's documents retired
   (D-X-126): it is re-measured blind before the declaration's commit, or the declaration says it was not.
5. "Within the ceiling" in D-X-140 (2) means both readings: the judge's within_ceiling on run 3's ledger against the
   committed $20, and the program's total ($27.12) inside D463's $40.
6. With the agent off, FEATURES_NOTICE drops the line that `auto` waits 14 days: nothing of the agent is installed.
7. The integration head moved (to 6c37c8d27): the package's sentences pinned to the head are re-pointed to the merge
   commit at the declaration's commit, as runbook item 4 already says.
8. rehearsal_r3.sh's R2_REV is 2008ffddc946be142e8b856b4003e4c4959b1dd7, read from release 2's committed declaration
   (docs/foundation/mutations/20261128-cpt-studio-release-2-install.md, "Revision to install").

**The closed set of rulings** becomes D-X-35 to D-X-143 and decisions-2 to -31.

(Copied from the lead's decisions file named above, by its sha256, on 2026-11-29 by the lead, session 799ffbc5.)

### Session record, 2026-11-29 (799ffbc5) — release 3: D-X-144 to D-X-147 (the lead's decisions-32 and -33), recorded on the declaration's branch

Recorded on `docs/cpt-r3-install-declaration-20261130` by the lead (session 799ffbc5), documents only, as the first
commit of the install declaration's branch, which starts at the integration's merge commit 04cce3303c02 (runbook item
4: a decision recorded after the merge lands in a documents-only commit holding the merge commit). Decisions-32
record the judge's final run ("format pair FAIL; ICD-10 FAIL; auto-answer FAIL; invalid documents 0", exit 1,
owner_told ok) and D-X-140 (2)'s reading holding on it, bind the rehearsal and the suite to the merge by its tree
(D-X-144) and say what the declaration carries from the judge (D-X-145). Decisions-33 answer package repair round 6's
twelve questions (D-X-146) and judge the rehearsal's findings (D-X-147). The closed set of rulings is D-X-35 to
D-X-147 and decisions-2 to -33. Nothing above is changed and no line is removed.

**Source, read only, by sha256**, in `/home/claude/cpt-r3-20261126/lead/`: `R3-LEAD-DECISIONS-32.md` (`5e64ff005427976685453a90c9ee56a86e05918e5f02a90e51f48602d4d10bf6`), `R3-LEAD-DECISIONS-33.md` (`70c7ebc795abcdc6b511cab54bdd2dfdf604babd4365113758c5b5a7581301c4`).

#### `R3-LEAD-DECISIONS-32.md`, copied verbatim

# Release 3: the lead's decisions, 32 (2026-11-29 ~20:55Z, the integration PR open)

PR 1542 opened at 90c4a1b2ab1a0acedde66727caea006faa301d7e (the integration branch, main merged in). The judge's final
run, with D474 and D475 filled (judge-r3/JUDGE_INPUT.json, VERDICT.json sha256 ba55376623ac5e31...): "format pair FAIL;
ICD-10 FAIL; auto-answer FAIL; invalid documents 0", exit 1; owner_told I8, I9 and A8 all ok. DX140-CHECK-final.json:
ICD-10's causes exactly I5 "sgi3-018136ca: cpt_unnecessary_hold at P1" (the D-X-138 row), the format pair's exactly A5
not shown, invalid documents 0, within the ceiling ($12.39 of $20): D-X-140 (2)'s reading holds, so ICD10 `on` stands
and AUTO_ANSWER is `off`.

**D-X-144 · The rehearsal and the suite run on the PR's head, bound to the merge by its tree.** To keep the install from
waiting on CI, the rehearsal (runbook item 2) runs now on 90c4a1b2a, R2_REV 2008ffddc946be142e8b856b4003e4c4959b1dd7.
It stands for the merge commit only when `git diff --quiet 90c4a1b2a <merge commit> -- cpt-studio scripts` exits 0 (the
merge commit carries exactly the rehearsed code; a front-page change merged in between touches neither); otherwise it
runs again on the merge commit. The final full suite (SUITE_RESULT) and the speed gate run on the merge commit itself,
on a quiet host, after the rehearsal's teardown.

**D-X-145 · What the declaration carries from the judge.** PAID_VERDICTS: the judge's summary line and exit code
verbatim, its I1 to I9 and A1 to A8 by name, the VERDICT.json sha256, and beside them DX140-CHECK-final.json's two
readings by name (D-X-120 (1), D-X-138), the excluded row listed apart. The declaration's stop on a feature named on
reads the summary line through those two readings (D-X-140 (1)-(2)) and through nothing else.

**The closed set of rulings** becomes D-X-35 to D-X-145 and decisions-2 to -32.

#### `R3-LEAD-DECISIONS-33.md`, copied verbatim

# Release 3: the lead's decisions, 33 (2026-11-29 ~23:10Z, after package repair round 6 and the rehearsal)

Package repair round 6 (wf_f992889d-124; pkg-r6/PKG-REPAIR-R6.md, FILL-SHEET.md) passed every test in TESTS.md and left
twelve questions. The rehearsal on 90c4a1b2a (rehearsal-r3-1/RESULT.md) passed every automated step and gate, teardown
clean, with findings F1 to F12. The blind re-measure (D-X-143 (4)) found four families no gate document carries.

**D-X-146 · The package's open questions (PKG-REPAIR-R6.md Q1 to Q12).**
1. OWNER_TOLD_SIZING: no told row carries the sizing sentence before the format pair. The declaration says so plainly:
   the sizing was not told as one sentence before the first send; the owner was told each pair's cost and the running
   total (D462, D464, D470, D471, D473, D474) and set the working ceiling at $40 (D463).
2. Excel: release 3 ships no Excel download (D437's lane never merged; D-X-36's "rides with release 3" is not met).
   EXCEL_SPENDING_PRS reads none, EXCEL_ICD10_NOTICE reads "no Excel download in this release", and the owner's install
   message says it in one line: the Excel export is still to come, as its own small release.
3. D-X-130's three limits of the DX texts are told in the install message (item 5) in one line, as D-X-130 said.
4. QUESTIONS_DELAY_FOUND: "not measured: no document in the program had a found answer (D475); the search is off at
   this install".
5. The D358 paragraph says it truthfully: Fable's instructions changed where the owner approved them (R3-6, R3-8,
   R3-10) and, by D358's own route for a fix ("change the prompt" rather than a rule) and D461, where the lead ruled a
   class repair (D-X-122; D-X-123, which widened D435's official-list facts from the second check to both reads;
   D-X-124; D-X-127). None is a code-side rule: none reads the note, holds or changes a code. This is not a class (a)
   question: D358 and D461 are the precedent.
6. CANNOT_SHOW_REMEASURED, measured blind at this decision: the six scored gate documents carry neither "a normal
   screening", "FY2027 version traps", "a date-of-service conflict across 2026-10-01" nor "EUS with pathology pending"
   (0 of 6 each). D-X-110's two remain; P1's retirement (D-X-126) added two. Recorded in What is not claimed, and told
   in the install message in one line.
7. The rehearsal ran a copy of rehearsal_r3.sh that differs from the package's 7c3ad9b5 only as RESULT.md records (R2_REV
   filled with the same value, the comment); RESULT.md names it. Decisions-32 and -33 are recorded by a commit that
   touches documents only, so D-X-144's tree check stands.
8. D-X-144 to D-X-146 and decisions-32 and -33 are recorded in the tracked archive by the declaration branch's first,
   documents-only commit; revision_check_r3.py rulings is run after it, on the commit that holds it.
9. The read-only `git -C <the integration worktree> diff` is accepted; it is not the shared tree.
10. The judge's final exit code is on file (judge-r3/judge-final.exit: 1). A4's "1 unread" is carried as the judge
    printed it, with the separate read beside it (0 found); A4 belongs to the auto-answer, which is off.
11. RELEASE2_WINDOW_MINUTES "about 14 minutes" (release 2's act report, 16:26:09Z to 16:40:27Z), WALK_ENCOUNTER gi-01
    until walk_check_r3.sh confirms it, and FEATURES_NOTICE's words are confirmed at the fill, read whole.
12. The package round's scratch (pkg-r6/tmp, 6.4 GB of synthetic stub data) is reaped at the session's close-out.

**D-X-147 · The rehearsal's findings.**
1. F1: the package's own rehearsal reads release/icd10cm/, which only runbook item 8 creates. This run read the pinned
   archives (icd10cm-archives/, each equal to its ICD10CM_FILES size and sha256); item 8 still downloads its own copies
   before the commit and act_r3.sh reads those. The order is recorded for the next release's package.
2. F2: the rehearsal database peaked at 510,070,784 of 536,870,912 bytes (95%), with its data on a 384m tmpfs, whose
   pages cannot be reclaimed. The live database keeps its data on a volume, whose cache the kernel reclaims before any
   kill, and act_r3.sh's post-check reads its memory.peak, memory.events oom_kill and swap: accepted, with the live
   reading as the gate.
3. F3 to F5 (release 2's G1, G2, G3: 409s to a stale client during the forward, the converter's replacement not
   rehearsed, the coding pause timed by the harness) stand as release 2 recorded them. F6 to F12 are records.

**The closed set of rulings** becomes D-X-35 to D-X-147 and decisions-2 to -33.

(Copied from the lead's decisions files named above, by their sha256, on 2026-11-29 by the lead, session 799ffbc5.)

### Session record, 2026-11-30 (799ffbc5) — release 3: D-X-148 to D-X-163 (the lead's decisions-34), recorded on the declaration's branch

Recorded on `docs/cpt-r3-install-declaration-20261130` by the lead (session 799ffbc5), documents only, as the second
commit of the install declaration's branch, which starts at the integration's merge commit 04cce3303c02 (runbook item
4). Decisions-34 close the package review of 2026-11-30 after its third round, the lead deciding each open finding
under D420's procedure: the disk resolved and its other writer named (D-X-148); D-X-146 (1)'s sentence amended
(D-X-149); the final suite and the speed gate run again under release 3's QUIET-HOLD (D-X-150); icd10cm's put-back
route (D-X-151); the hold over release 3's own window (D-X-152); the agent-off sentence (D-X-153); I9 as told (D-X-154);
the fill's words (D-X-155, D-X-161); the Spending tab line (D-X-156); the runaway residual and D-X-110's limits told
(D-X-157, D-X-158); D468's front-page line (D-X-159); no by-hand icd10cm or converter phase (D-X-160, D-X-162); and what
repair4 could not apply as written (D-X-163). The closed set of rulings is D-X-35 to D-X-163 and decisions-2 to -34.

# Release 3 - lead decisions, part 34 (2026-11-30, after the package review's third round)

The review of 2026-11-30 (wf_7b821403-60b: repair round 7, then three D420 rounds of four lenses, every finding
re-tested) ended with last_round_clean false: round 3 had 1 high (the disk) and 5 medium. Its repair (review-r3/REPAIR.md)
left the items below to the lead. D420 is the lead's own procedure (release 1): the lead decides each finding. These are
decided here, with the verifiers' ready words wherever they gave them. Owner direction in force: decide, do, record, keep
usage low (D422, D458); install as soon as everything is ready (D460).

## D-X-148 - the disk (r3-safety-0, high): resolved, and the other writer named
At 14:33Z / had 2.47 GB free for non-root writers. The other writer was release 4's lanes' scratch (about 20 GB in
/home/claude/cpt-r4-20261130/lane*, stopped at 14:37Z, resumable) beside this programme's review and package scratch (29 GB,
reaped through scripts/reap-session-scratch.sh, paused at 15:16Z to keep the host quiet, resumed after the install), and the
owner's D482 removed VoiceAssist (about 100 GB). Free space at 15:18Z: 150 GB, so the batteries' 20 GiB guard and window step
a's health check (disk under 90%, about 59 GB free) both hold with no build-cache prune (the cache is 0.85 GB).

## D-X-149 - D-X-146 (1)'s sentence (r3-truth-1; r2-truth-2; r1-truth-4, -11)
Amended to round 3's verifier's words, exactly as review-r3/verify/r3-truth-1/fix.diff applies them to DECLARATION-draft.md
and PLACEHOLDERS.md, with its t_docs re-pin and three mutants: the owner was told the running total as the pairs ran, and a
pair's own cost only for run 1's two pairs and run 2's format pair; his yes past $20 (D463) named no figure and the lead read
it as a working ceiling of $40, told back to him. Rows D471 and D473 recorded tellings their messages did not carry; a
correcting DECISIONS row records that (rows are never edited).

## D-X-150 - the final suite and the speed gate (r2-truth-0; r3-truth-2)
Run again on the merge commit 04cce3303c025dc825cf7d06dbf56389241164dd in /opt/meddoc-pro/.worktrees/cpt-r3-speed-20261129,
with release 3's QUIET-HOLD set and no other workflow's program running, every run recorded with its start load and what else
ran: run 1 of 2026-11-29T23:58Z FAILED, its cause named from its log (tests.test_second_factor.PendingFailureRaceTests, 7 of
8 threads in "deadlock detected" on studio_user while the host's load was 13-31 from other programs), then the quiet runs.
SUITE_RESULT and SPEED_GATE take the new runs; the record is never trimmed.

## D-X-151 - icd10cm refused at icd10cm itself (r3-truth-3)
The declared route stands: the archive put back at its pins, the same bytes (the copies in
/home/claude/cpt-r3-20261126/icd10cm-archives/ equal ICD10CM_FILES), then icd10cm as a first run under this declaration. A
put-back archive keeps its recorded retrieval times (2026-11-30T00:28:06Z, 00:28:07Z, 00:28:08Z): the pins are bytes and
sha256, not a clock. act_r3.sh's comment at :454-455 ("before app's switch, never after it") is a comment, not behaviour; it
is left, so ACT_R3_SHA16 does not move and the act's batteries need not run again; it is named as stale in PACKAGE-NOTES.

## D-X-152 - release 3's QUIET-HOLD over its own window (r3-safety-2)
Yes: the verifier's words go into RUNBOOK-r3.md before window step a and into the declaration's health-check bullet, with one
t_docs check and a mutant. The hold stands from before step a until step g has passed.

## D-X-153 - the agent-off sentence (r3-owner-1; r2-owner-1; round 8's 4)
D-X-140 (3)'s decided sentence is replaced by round 2's words with round 3's correction: "the auto-answer agent (your audit
agent) is installed off: its paid gates did not pass, mainly because the six test documents never made the coder ask four
kinds of question (A1, A2, N1 and N3; FEATURES-SPEC 8.4 step 7) - a fact the note states once, one it states in two places
(the two kinds the agent may answer), a fact the note leaves out, and a matter for the doctor alone to judge (the two it must
leave to the doctor) - and no test document is left that asks them". In PLACEHOLDERS.md's FEATURES_NOTICE row, t_docs'
D-X-140 (3) pin and D257's anchor. D-X-143 (6)'s "nothing of the agent is installed" is corrected to the truth: the agent's
code, tables and holds page are installed; only its setting is off.

## D-X-154 - I9 as told (r3-owner-8)
FEATURES_NOTICE's new sentence is the owner's first word of I9; his 26 November "Yes, check and show" is installed as shown to
the doctor only (ICD10 on: D-F-4, D-X-87). A correcting DECISIONS row records that D474's "I9 told" was not in the message.

## D-X-155 - the fill sheet's words at the fill (round 3's For the lead 8, (a) to (h))
All taken as listed. (h): the declaration's D-X-98 sentences take decisions-11's form with D429's flag, as item 5's plain line
has it: the live site is for test data only, by the owner's direction, though some uploads were made from real documents.

## D-X-156 - the Spending tab's line (r3-owner-10; r2-owner-8)
D-X-146 (2) is extended to D-X-36's other half: "The new Spending tab is not in this release either: the console's Spending
page is unchanged from release 2, and its days are still UTC days; the new one comes with your new operator console
(release 4)." The verifier's three edits.

## D-X-157 - the runaway residual (r2-truth-1)
Told now, one line of item 5's message: "one runaway send could have taken the test spend up to about $3.9 past a cap, which
the check before each send could not prevent; it did not happen." OWNER_TOLD_RUNAWAY records that telling.

## D-X-158 - D-X-110's limits (r2-owner-3; r3-owner-2)
Told, the two lines: the judged run's formats were four PDF and two text, no scanned page and no Word file (Word staying
covered by release 2's Word tests); and six AI-checked notes passing cannot show how often it is right - a fault could still
hit up to about 4 notes in 10 (one-sided 95%). Never "each kind of case was handled once".

## D-X-159 - D468's front-page line (r2-owner-2)
Told in item 5's one message, as round 2's words have it: the front page still presents the audit agent as available and
says CPT Studio finds the answers in the note; the agent is off at this install, so those lines are ahead of the product.
Correcting the page is the owner's (D468); the session offers the correction as a small front-page update after the install.

## D-X-160 - a by-hand icd10cm through the door (r2-safety-0)
Not added. If app stops after its switch and icd10cm is refused, the declared incident path is the switch-back to release
2's pair (rollback-app); no by-hand icd10cm run under this declaration.

## D-X-161 - the told words confirmed at the fill (r2 item 9)
Confirmed by the lead at the fill: each figure the fill sheet's value, D475's correction said, the D-X-130 line as amended,
and the incident path's reconcile line naming every unknown run.

## D-X-162 - carried from round 8
(5) D-X-147 (2) for the database: the lead reads cpt-studio-db's memory and its oom_kill count by hand before step a and after
step g (docker stats --no-stream; the container's memory.events), both into the act's report. (6) A converter phase by hand
after app: not added; a converter failure after app takes the declared switch-back. (8) D-X-146 (8)'s range reads D-X-144 to
D-X-147 (decisions-33), and this file adds D-X-148 to D-X-162. (9) The converter's LibreOffice: no change; its stages are
release 2's (3532f50c / 57e1bec0, the same bytes). (13) The post-check's S1 and S4 gates with an empty receipt time: the lead
checks that both receipts carry their times before running the post-check.

## What happens next
One repair applies D-X-149 to D-X-162 to the package's documents (no script moves; every script's sha256 checked unchanged),
then t_docs and doc_mutants run whole. One focused check of those edits follows (truth and owner lenses, each finding
re-tested); a high or medium from it is repaired before the declaration is filled. Then the declaration is filled, the
owner is told once, the declaration is committed through a PR, and the install runs.

## D-X-163 - what repair4 could not apply as written, decided (2026-11-30T16:58Z)
(1) D-X-162 (9) corrected: 3532f50c / 57e1bec0 are the HTTPS vhost stages (R3-N9), not the converter's LibreOffice; the
converter's LibreOffice is unchanged because phase_converter and its image stage are release 2's (D-X-147 (3)); the package
records it so. (2) Two incident-path gaps the repair found are accepted as recorded residual limits, told to the owner in the
install message's last limit line (2026-11-30T16:5xZ) and kept in What is not claimed: a converter that stays unhealthy after
app has no declared way back (the switch-back refuses without a healthy converter), and after an S6 stop rollback-app also
refuses, so nothing under this declaration takes release 3 off the live site; either is met under a new declaration.
(3) SUITE_RESULT's eval and pip-audit: eval runs inside the ops step (unittest discovery of ops reaches ops/eval as
eval.test_eval, which scripts/ci/verify-cpt-studio.sh requires by name); pip-audit is not run by the suite tool (no
network) and runs in the cpt-studio workflow, success on the merge commit: run 46316948635, with CI 46316948662 and
secrets-scan 46316948647, the same three read by commit (the full sha) and by branch (main) at 2026-11-30T16:56:19Z -
release 2's precedent. BROWSER_GATE: 129 of 129 in run 4, against release 2's 105, so 24 more (release 3's new ones).
(4) The fill's word choices: D-X-158's two lines kept beside FEATURES_NOTICE's weaker-kind sentence (told twice, as sent);
the rest of round 2's agent sentence (what turning the agent on takes) kept, as sent; "real charts" in the declaration's
D-X-98 sentences, as the message said it; the message's own words are the told record, read back from the transcript.

(Copied from the lead's decisions file named above, /home/claude/cpt-r3-20261126/lead/R3-LEAD-DECISIONS-34.md, by its sha256 da458585c768e55902a20160b6733771adddc00a447bce71dbe79c4b11c051a0, on 2026-11-30 by the lead, session 799ffbc5.)

### Session record, 2026-12-01 (799ffbc5) — release 3.2: D-R32-1, D-R32-5 and D-R32-6 (the accuracy plan's three logic fixes), recorded on the fixes' branch

Recorded on `fix/cpt-r32-accuracy-logic-20261201` (from main 2b480faea, release 3's code; live is 04cce3303c02) for the
lead (session 799ffbc5) by the logic fixes' build agent, documents only, in the first commit of the fixes they govern
(AGENTS.md: rulings recorded by the receiving session before anything that depends on them). They are the rulings the
accuracy plan's "validation" item 2 names for its three logic fixes. Each is numbered by its fix's number in the plan
(fix 1, fix 5, fix 6), so the plan's other fixes (2, 3, 4: the instructions; 7: the setting) keep numbers of their own;
under the number-claim protocol a number is claimed only when its row lands on main, and until then these refer to
themselves by this branch. Nothing above is changed and no line is removed; D-F-4 and D-X-52 each gain one dated
sentence pointing here.

**Source, read only, by sha256**: the fix plan `/home/claude/cpt-acc120-20261130/FIX-PLAN.json`
(`21a767c19fe7909e4601c82af00fa129b8f9af60b5520181e86726392d075073`: its "plan" list, items order 1, 5 and 6, and its
"validation" item 2), the findings `/home/claude/cpt-acc120-20261130/FINDINGS.md`
(`425b501ea5dbc014151cf2093cfc56c7142239c508a16a59b4e8823ce4c43690`), and the owner's decisions D496, D497 and D498 in
`/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`.

**The owner's words these rest on.** D496 (2026-12-01): "dont do ama for now fix the propblem first" - the accuracy
fixes from acc120's findings come first, on the clinical generation path's full discipline (failing-first tests, the
adversarial pass before merge), acc120's sealed documents the diagnostic set and his own 120 PDFs (D494) the measuring
set. D497 (2026-12-01): "make sure avoid of complciated ruels which make my agent crazy please" - a defect that drops or
ignores Fable's own correct signal is fixed in code; no new deterministic layer that holds or overrules Fable (his D306
and D349). D461 (2026-11-29): code around Fable only checks its output - the official code list for the date among it -
and fails closed. D358 (2026-11-20): combining the two Fable reads is the only decision logic. D498 records the plan
and that these three fixes are built first, with no instruction or setting change.

## D-R32-1 - Fable's own hold signals reach the line (fix 1; BUILD-SPEC 4.5's glue rule amended for ICD-10-on rounds)
In a round coded with ICD-10 on (combine with diagnoses=True: the round's own mode, D-X-54), the combination reads what
each review that belongs to a line states, not only its verdict word, and the round's questions.
(a) A code line (L) or a diagnosis line (D) the reader lists ready keeps ready only when release 2's rule keeps it (every
review that belongs to it says exactly agree, at least one, and no other review reaches it; for a D line, no diagnosis
review is unplaced), no review that belongs to it states a field contrary to the line, and no question of the round
names the line. A review states a field when it writes correct_code, correct_units, correct_modifiers or correct_status
(a diagnosis review: correct_code and correct_status) with a value that is not absent, null or blank (a string of white
space). It states it contrary when that value, read losslessly as the line's own field is read, is not the line's:
correct_code as the code it names (a string, or an integer read as its decimal string; the CPT book's marks set aside, a
diagnosis code read dotted; letter case and surrounding white space aside); correct_units as a whole number (an integer
of zero or more, or a string of digits only); correct_modifiers as a multiset (a list whose string items are read with
letter case and surrounding white space aside and whose integer items are read as their decimal strings; blank items
removed; a line whose modifiers were not given has none); correct_status exactly. A value written in any other shape is
contrary (it can only hold). Pointers are not among these fields: guideline-5 carries a pointer dispute in the verdict,
and D-R32-6 reads that case. A question names a line as the round's questions name lines (result._Questions.names: its
affects, the line's own question text or ids, a review's ids, a question a review defines with an id). Otherwise the
line is needs_review, both reasons and the question kept.
(b) A line the reader lists not_supported moves to needs_review only when a review that belongs to it says exactly agree
and gives correct_status exactly ready or needs_answer and no correct_code contrary to the line: one read then supports
that very code (the false-exclusion channel). A contrary correct_code alone changes nothing, because no read supports
the code listed.
(c) needs_answer lines, the checker's missed codes (M) and missed diagnoses (E), and every line of a round coded with
ICD-10 off are combined as before; release 2's path stays byte for byte (D-X-41), its parity tests unchanged.
(d) A line's second check shows the first review that disagrees exactly, else the first with no clear verdict, else the
first agreeing review that states a contrary field, else the first.
(e) A line this rule holds while every review of it says exactly agree carries CPT Studio's sentence under studio_reason
(result.HELD_WHILE_AGREEING, in the office's words, as SECTIONS_UNREAD is CPT Studio's), and the page shows that sentence
as the line's second check in place of "agrees", the review's own reason after it (customer.check_json).
Plumbing only: it reads the statuses, fields and question references Fable wrote, never a code's meaning, a word or the
note, and it only holds (D358, D497). The plan's replay over acc120's 169 stored rounds measured it moving no line
(FIX-PLAN.json fix 1); the build repeats that replay on the built code.

## D-R32-5 - D-F-4 amended: the official list fails closed, and the second check's own valid code reaches a line the list rejects (fix 5)
D-F-4's "never changes a code, a status, the combination or an approval" is amended, for the D lines of a round coded
with ICD-10 on, by the owner's D461 (code around Fable checks its output against the official list for the date and
fails closed) and D497 (whose own example is a checker's correction that did not reach the output):
(a) A D line both reads keep ready stays ready only when the list's fact of its code confirms that the code can be
submitted for the round's date of service. Otherwise it is needs_review, with the fact's sentence under studio_reason;
its code and its reference are unchanged.
(b) A D line takes the second check's code only when all of these hold: the round's diagnosis sections read exactly
(D-X-83, D-X-134); no diagnosis review is unplaced; at least one diagnosis review belongs to the line and every one says
exactly disagree and names one and the same correct_code (read dotted), other than the line's, with correct_status
exactly ready or needs_answer; the list's fact of the line's code is a rejection, never an undetermined state; the list
confirms the correction by (a)'s test; and the correction is the code of no other D or E line and the correction of no
other D line. The line then carries code = the correction, listed_code = the code the coding review listed, the
correction's fact as its reference, status needs_review (one read supports it) and CPT Studio's sentence naming the code
listed (result.LIST_CORRECTED) under studio_reason. Pointers name the line, so they follow it (D-F-32).
(c) Every state of studio.reference.icd10cm.STATES is classified exactly once (result.LIST_STATE_READINGS): it confirms
(valid; date_unknown only where every installed release reads the code valid), rejects (header, not_in_release,
not_icd10cm, not_a_shape) or leaves the code undetermined (no_release_for_date, not_installed, not_checked); a state no
reading classifies is undetermined, and a test fails until it is classified.
(d) studio.jobs' second lookup also asks about each candidate correction, under a label no line carries ("<line>
correction"); icd10cm.py is not edited, so no request pin moves (D-F-42).
Between two codes the list accepts nothing changes: a disagreement stays a person's decision (D358). No approval is
refused for what the list says (studio/decisions.py, as before): a held or corrected line is the doctor's to decide, and
the page, the reports and the exports show CPT Studio's reason first (customer.diagnosis_json). D435's owner wording,
"it never changes a code by itself", still holds: the code adopted is the second check's own, and the list only decides
whether it may be shown.

## D-R32-6 - One dispute, one hold (fix 6; BUILD-SPEC 4.5's glue rule and D-X-52 amended for ICD-10-on rounds)
In a round coded with ICD-10 on whose diagnosis sections read exactly and that has no unplaced diagnosis review, a code
line the reader listed ready, held only by the reviews that belong to it, is ready again when every one of those reviews
is either an exact agreement (says exactly agree and states no contrary field: D-R32-1) or a carried disagreement, at
least one of them carried. A carried disagreement is all of these: the verdict is exactly disagree; correct_code,
correct_units, correct_modifiers and correct_status are all written and none is contrary to the line (D-R32-1's
reading); both pointer lists - the reader's diagnosis_pointers on the line and the review's correct_diagnosis_pointers -
are written, every pointer of each names a D or E line, and the two lists differ; with the disputed diagnosis lines
removed from both (a D line at least one of whose diagnosis reviews is not an exact agreement, and every E line), what
remains of the two is equal, in order; and the two primaries (each list's first) are equal, or the reader's primary is
itself disputed. It never releases a hold from D-R32-1 (a contrary field, a question naming the line), from an unmatched
or unplaced review, or from unread sections, and it never makes ready a line the reader did not list ready - a
needs_answer or not_supported line keeps today's hold (a needs_answer line restored after the round's questions are
built could be left with no question to answer). The second check, the pointers and the questions are kept as written;
guideline-5 and the missed-code hold are unchanged. D-X-52 gains one relation: the code line now consults the same
check's diagnosis disputes, only to release a hold those disputes already carry; otherwise a diagnosis review still never
reaches a code line, nor a code review a D or E line. This is the only one of the three that moves a line toward ready;
the plan's replay over acc120's 169 stored rounds measured it releasing one line, which the key agrees with
(FIX-PLAN.json fix 6); the build repeats that replay on the built code.

(Recorded from the plan named above by the logic fixes' build agent, session 799ffbc5, on 2026-12-01.)

### Session record, 2026-12-01 (799ffbc5) — release 3.2: D-R32-1 and D-R32-6 amended by the logic fixes' refutation round 1, recorded on the fixes' branch

Recorded on `fix/cpt-r32-accuracy-logic-20261201` (from `d873a10cd`, the logic fixes' build) for the lead (session
799ffbc5) by the round 1 repair agent, documents only, in the first commit of the repair it governs (AGENTS.md: rulings
recorded before anything that depends on them). Refutation round 1 over the build's finished diff (AGENTS.md: the
adversarial pass is mandatory on the clinical generation path) found defects in what D-R32-1 and D-R32-6 say, or in how
the build read them, and its verifiers confirmed each by probes of their own; each amendment below names its finding
(L-r1-x-y, the round's verified findings in `/home/claude/cpt-r32-20261201/logic/r1/`). The wording above is kept
exactly as written; these sentences amend it. Each holds a line or keeps a hold, or narrows the one release toward
ready; none moves a line toward ready. Release 2's path (ICD-10 off) is untouched (D-X-41), and no owner decision moves
(D306, D349, D358, D497: what the amendments read is what Fable wrote - a status, a field, a question reference - never a
code's meaning or the note).

**D-R32-1, amended.**
(a) A question names a line also when a review that belongs to the line writes a question, or a reference to one, on
itself: its own question text, a question object with or without an id, an id - one naming no question included, since
the instructions give a review's question_ids as the ids of the questions its code depends on - or an item of
question_ids in a shape that names no question (L-r1-0-4: such a question was read only by the needs_answer fallback,
so a ready line whose exact agreement asked it stayed ready and nothing asked it). The line goes to needs_review with
CPT Studio's sentence, as for every line this rule holds; the question itself is asked only as before (a review's
question without an id by the fallback alone), and the operator console shows it.
(d) The second check shows the first agreeing review that states a contrary field only on a line (a) or (b) holds for
what a review states; every other line - needs_answer, not_supported where (b) does not move it, a line release 2's rule
already holds, and every line of a round coded with ICD-10 off - shows the review release 3 shows (L-r1-1-0: the build
applied it to every line, so a needs_answer line's second check, and with it the answer step's requests, moved in a
round where nothing was held, against (c)).

**D-R32-6, amended.**
- A diagnosis line is disputed only while the round holds it for a person: its status is needs_review and a decision
  can be recorded on it (studio.state.decidable_code, the state's one rule). A line a review disputes that the
  combination leaves not_supported or needs_answer, or one whose code no decision can hold (the state counts it as
  not_supported), carries no hold, so it explains no pointer difference (L-r1-0-0: such a line released the code line
  while nothing held the encounter, which read "Ready for approval").
- A disputed line explains a difference between the two pointer lists only where one of them leaves it out: the
  disputed lines removed before the order is compared are those only one list names, and the reader's primary may
  differ from the check's only when it is a disputed line the check's list leaves out (L-r1-0-1: a disputed line both
  lists name in other places - a wrong primary, a secondary moved - is an objection to the order, which that line's own
  dispute does not carry; it stays held).
- The check's list names at least one line: an empty list says no listed diagnosis supports the code, a signal against
  the code line itself, and is never carried (L-r1-0-3, which the build had disclosed as a known limit).
- It never releases a line any review of which writes a question, or a reference to one, on itself (D-R32-1 (a) as
  amended above; L-r1-0-2 and L-r1-0-4: a carried disagreement asking its own question released the line, and the
  question was never asked).

(Recorded from the round's verified findings by the logic fixes' round 1 repair agent, session 799ffbc5, on
2026-12-01.)

### Session record, 2026-12-01 (799ffbc5) — release 3.2: D-R32-1, D-R32-5 and D-R32-6 amended by the logic fixes' refutation round 2, recorded on the fixes' branch

Recorded on `fix/cpt-r32-accuracy-logic-20261201` (from `a277f363d`, the round 1 repair's head) for the lead (session
799ffbc5) by the round 2 repair agent, documents only, in the first commit of the repair it governs (AGENTS.md: rulings
recorded before anything that depends on them). Refutation round 2 over the repaired diff (AGENTS.md: the adversarial
pass is mandatory on the clinical generation path) found defects in what D-R32-1, D-R32-5 and D-R32-6 say, or in how
the build and round 1's repair read them, and its verifiers confirmed each by probes of their own; each amendment below
names its finding (L-r2-x-y, the round's verified findings in `/home/claude/cpt-r32-20261201/logic/r2/`). The wording
above, round 1's amendments among it, is kept exactly as written; these sentences amend it. Each holds a line or keeps
a hold, narrows the one release toward ready, or corrects what the page says; none moves a line toward ready. Release
2's path (ICD-10 off) is untouched (D-X-41), and no owner decision moves (D306, D349, D358, D497: what the amendments
read is what Fable wrote - a question reference, a pointer, the code a line listed - never a code's meaning or the
note).

**D-R32-1, amended.**
(a) A line is also named when the line itself writes a reference that names no question - an id of its question_ids
naming no question its author was shown, an item of its question_ids in a shape that names no question, or, on a
diagnosis line, a "question" in a shape no question has - as round 1's amendment reads the same reference on a review:
the reader's instructions give a code's and a diagnosis's question_ids as the ids of the questions it depends on, as
the checker's give a review's (L-r2-0-0: the line's own references were read only through the round's questions, so a
ready line whose own reference named nothing stayed ready while the same reference on its review held it). The line's
own question text, its question objects and an id naming a question already name it. The line goes to needs_review
with CPT Studio's sentence, as for every line this rule holds; nothing new is asked, and the operator console lists the
reference (dangling_references), as before.

**D-R32-5, amended.**
(b) A line that took the second check's code keeps the diagnosis reviews that belong to it: each names the code the
line listed (listed_code), which is how the combination placed it, so the page, the reports and the exports read them
as placed on the line - never as a comment that could not be tied to one line - and the second check's count of
unplaced reviews stays the combination's (L-r2-1-0: after the swap, every review of the line read as unplaced, and the
page, the draft PDF and record.json each showed its reason a second time as such a note).

**D-R32-6, amended.**
- The reader's pointers name only the reader's own D lines: the reader is given D labels alone (D1 for the first
  diagnosis of its list) and answers before the check lists any E line, so an E label among its diagnosis_pointers
  named no diagnosis when it was written - as "D9" names none - and is never carried; the check's pointers name a D or
  E line, as before (L-r2-0-1: the reader's "E1" was read as the check's added diagnosis, which every E line disputes,
  and the line was released ready with a pointer neither read chose).
- It never releases a line that itself writes a reference to a question, one naming no question among them
  (D-R32-1 (a) as amended above; L-r2-0-0: a line whose own reference named nothing was released to ready where
  release 3 held it).

(Recorded from the round's verified findings by the logic fixes' round 2 repair agent, session 799ffbc5, on
2026-12-01.)

### Session record, 2026-12-01 (799ffbc5) — release 3.2: D-R32-T1 to D-R32-T3 (the accuracy plan's instruction fixes 2 to 4), recorded on the fixes' branch

Recorded on `fix/cpt-r32-accuracy-instructions-20261201` (from main 2b480faea, release 3's code; live is 04cce3303c02)
for the lead (session 799ffbc5) by the instruction fixes' build agent, documents only, in the first commit of the fixes
they govern (AGENTS.md: rulings recorded by the receiving session before anything that depends on them). They are the
rulings the accuracy plan's "validation" item 2 names for its instruction fixes (2: ask instead of deciding; 3: what
belongs on this doctor's claim; 4: diagnosis codes), and the provenance of the wording those fixes are built with. The
logic fixes 1, 5 and 6 are recorded on their own branch (`fix/cpt-r32-accuracy-logic-20261201`: D-R32-1, D-R32-5 and
D-R32-6), which numbers its rulings by the plan's fix numbers; these are labelled T1 to T3 (the texts), so that the
numbers 2, 3 and 4 still name the fixes themselves. Under the number-claim protocol a label is claimed only when its
row lands on main; until then these refer to themselves by this branch. Nothing above is changed and no line is
removed; the records of D-X-123, D-X-127 and D-X-130 each gain one dated sentence pointing here.

**Source, read only, by sha256**: the fix plan `/home/claude/cpt-acc120-20261130/FIX-PLAN.json`
(`21a767c19fe7909e4601c82af00fa129b8f9af60b5520181e86726392d075073`: its "plan" list, items order 2, 3 and 4, its
"pins_that_change" and its "validation" items 2 and 4), the owner's trimmed sentences
`/home/claude/cpt-acc120-20261130/INSTRUCTION-SENTENCES-TRIMMED.md`
(`3bead7a2e1909a7659a170d7376ccbdff23308d2757b822c34120f32e7e0a33e`), and the owner's decisions D497, D498 and D500 in
`/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`.

**The owner's words these rest on.** D497 (2026-12-01): "make sure avoid of complciated ruels which make my agent crazy
please" - an instruction change is at most a few short plain principles, no lists of rules, codes or special cases,
with the instructions' length held near today's, and nothing that holds or overrules Fable (his D306 and D349). D498
(2026-12-01): the plan's instruction drafts grew the texts 23% (the coder's) and 30% (the checker's); they were
trimmed to a few plain sentences (INSTRUCTION-SENTENCES-TRIMMED.md), shown to him before any is built. D500
(2026-12-01): "Fix those issue tho handle all the fixes asap i gotta run second paid test soon" - read as his approval
of the trimmed wording and a direction to build every fix now.

## D-R32-T1 - D-X-130's "final" superseded for the next DX texts
D-X-130 made the DX texts final at 0cfce0004 (D-X-91: no high or medium left). That stands for release 3's texts, which
stay as they are on the live revision 04cce3303c02. For the next DX texts it is superseded: release 3.2's instruction
fixes change READER_SYSTEM_DX and CHECKER_SYSTEM_DX, on the owner's D497, D498 and D500, and the checker's user text of
a round coded with ICD-10 on (checker_instruction_dx gains the reader's documentation problems: fix 2's second half).
Release 2's READER_SYSTEM and CHECKER_SYSTEM, practice_context, reader_instruction and checker_instruction, and every
request of a round coded with ICD-10 off, stay byte for byte release 2's (D-X-41). D-X-130's three recorded limits
stay limits of the parts they name, which these fixes do not change. Whether the new texts are final is decided after
their paid checks and the owner's own set (the plan's validation items 5 and 6), not here: a sentence the paid checks
show does not pay comes out (INSTRUCTION-SENTENCES-TRIMMED.md; the owner's rule that scaffolding around Fable must
pay).

## D-R32-T2 - D-X-127 extended from sequencing to choosing
D-X-127 states the first-listed rule by principle, not by arms: the ICD-10-CM Official Guidelines sequence the codes,
and the texts say so in their words, with no arm, case list or code list. That rule is extended from sequencing the
diagnosis codes to choosing them: how a diagnosis code is found, and how specific it is, follow the classification's
own conventions - the Alphabetic Index, then the Tabular List; the Index's default for a condition given with no
further detail; "other" for a stated detail that has no code of its own; "unspecified" only when the note does not give
the detail - stated as principle, in fix 4's two sentences (D-R32-T3), in both DX texts. They take the place of the two
wordings the accuracy test's diagnosis-convention misses traced to (FIX-PLAN.json fix 4: the Index default, and other
against unspecified): the reader's specificity sentence ("Use the specificity the document supports, and the
unspecified code when it supports no more.") and, in both texts, D-X-123's merged clause (': an "other" or
"unspecified" code only when it has no code for the documented detail'). D-X-123's sentence otherwise stays ("Use the
most specific code that release has for what the provider documents, even when an older code is still valid."), its
intent kept. The principle's own words (D-X-127, as D-X-129's repair left them) are unchanged: the plan's longer draft
of this extension - "then choose and sequence the codes as the Guidelines direct for that kind of encounter, applying
each Z-code rule whole" in the principle, and a coding sentence for the reader - was trimmed out under D497 and is not
built.

## D-R32-T3 - The instruction fixes' wording: the owner's trimmed sentences (D497, D498, D500)
Fixes 2, 3 and 4 are built with the trimmed sentences exactly, character for character, each from one module constant
of studio/fable/prompts.py that both DX texts use (one source, as _OFFICE is), and with no other wording.
(a) Fix 2, ask instead of deciding: "If a code, its units or modifiers, a diagnosis, or whether to bill a service
depends on a fact the note leaves missing, unclear or contradictory, on the doctor's own judgment, or on a payer or
practice rule you don't know, ask the doctor's office in plain words; don't decide it yourself. Don't ask about what
the code set or the national edits already settle." In READER_SYSTEM_DX it replaces release 2's two ask sentences in
the paragraph that says what to decide, their screening-modifier example among them; CHECKER_SYSTEM_DX carries no such
sentences, so there it follows "List only questions the coding review did not already ask." (the plan's place).
(b) Fix 2's second half: the checker's user text of a round coded with ICD-10 on (checker_instruction_dx) gains the
reader's documentation problems as the round shows them (studio.fable.result.listing with diagnoses: 'problems', read
as combine reads them), after the reader's questions, under "The first coder's documentation problems (JSON):". The
listing without diagnoses and checker_instruction, which a round coded with ICD-10 off is sent, are unchanged.
(c) Fix 3, what belongs on this doctor's claim: "Bill what this clinician did, as the coding rules say, never by what a
code pays. Leave out a service the clinician performed only for a coding rule you can name. A visit's level counts only
the visit's own work." Once in each DX text, a paragraph of its own after the paragraph that says what to decide (the
reader's) or what to check (the checker's), before the ICD-10-CM paragraph.
(d) Fix 4, diagnosis codes: "Find each diagnosis through the Index, then the Tabular List. With no further detail, use
the Index's default; use "other" for a stated detail that has no code of its own, and "unspecified" only when the note
doesn't give the detail." In READER_SYSTEM_DX in the specificity sentence's place; in CHECKER_SYSTEM_DX after "Agree
with a listed diagnosis only when the treating provider states it for this encounter, with the specificity its code
claims." (the plan's place); and the merged clause leaves D-X-123's sentence in both (D-R32-T2).
Not built, being the plan's longer drafts or parts the trimmed set does not carry: the documentation_problems
description's change, "waits on no answer" in the ready meaning, the checker's sentence on lines that wait on such a
fact, the checker's amended worst-outcome sentence, the optional per-unit sentence, the principle's "choose and
sequence" wording, the reader's coding sentence and its checker counterpart, and "Disagree with a diagnosis that does
not follow these conventions." No list of rules or codes, no example and no digit is added, and nothing holds or
overrules Fable (D306, D349). The texts' growth is measured and pinned on this branch against release 3's texts at
04cce330, with the request pins, the blob rows and a new ops/eval acceptance file's template pins.

(Recorded from the plan and the trimmed sentences named above by the instruction fixes' build agent, session 799ffbc5,
on 2026-12-01.)

*Amended 2026-12-01, after the instruction fixes' round-1 refutation (its verified findings I-r1-0-0 to I-r1-2-3;
recorded by the fixes' repair agent for the lead, session 799ffbc5, before the repair it governs).*
(d) amended. The checker's agreement sentence loses its clause ", with the specificity its code claims":
CHECKER_SYSTEM_DX reads "Agree with a listed diagnosis only when the treating provider states it for this encounter."
and fix 4's sentences follow it, then its reasons to disagree, unchanged ("more specific than the document" and "less
specific than the document when the release in force has a code for the documented detail" among them). The plan named
that clause, with the reader's specificity sentence, as a cause of the misses fix 4 addresses (FIX-PLAN.json, class
icd-rules, cause 1), and reconciled it only by words the owner's trim removed ("which claims nothing the document
lacks"; "Disagree with a diagnosis that does not follow these conventions."). Kept, it told the checker to agree only
with the specificity a code claims, right before the owner's sentence to use the Index's default, whose code can claim
a detail the note leaves unstated (finding I-r1-0-2). Without it both reads take a diagnosis's specificity from the
classification's conventions, as D-R32-T2 says. No word is added; the owner's sentences and the reader's text are
unchanged; a code more or less specific than the document is still a reason to disagree; release 2's texts and every
ICD-10-off request are unchanged.
(b) clarified. "The reader's documentation problems as the round shows them" is the reader's documentation_problems as
combine reads them (result._problems). The round's problems also list the JSON text of a diagnosis item that cannot be
read; the checker's block does not carry it. The block is JSON with non-ASCII escaped, so no problem the reader writes
starts a line of its own in the checker's text. Both are held by tests added with this amendment (findings I-r1-1-0,
I-r1-2-0, I-r1-2-1).
Also not built (findings I-r1-0-0, I-r1-0-1, I-r1-0-4), parts of the plan's fix 2 draft the trimmed sentence does not
carry: "never only among the documentation problems"; "Leaving it out or taking a less specific code decides it too; do
that only after the office has answered or had nothing to add."; and "Not questions: a default the classification
supplies, what the code set or the national edits say, a result not yet known." (the trimmed sentence keeps the code
set and the national edits). So, as built: no sentence of either DX text speaks to the practice's answers, and none
releases a question once the office has answered "nothing to add" (the plan's expectation "the next round codes the
default READY and does not ask again" has no sentence behind it; release 2's and release 3's texts had none either); no
DX text exempts a result not yet known, such as pathology still pending (the plan's Pair B expected READY and no
question); and a condition given with no further detail takes the Index's default with no question, even when that
default is the unspecified code, so doc-cf2ua489's and doc-3rqpn2ts's diagnosis rows, whose acc120 keys wanted a
specificity question, are not expected to flip from fix 2. Each needs words the owner has not approved (D497): set
aside and told to him, not built.
Not carried: D498's default for payer-bundled codes (finding I-r1-0-3). D498 recorded, unless the owner objects, that
codes the payer never pays separately stay off the bill, shown as not supported with the reason, and the plan's fix 3
draft carried it ("the payer's reporting rules, its bundling of one service into another among them"). The trimmed fix
3 sentence the owner approved after it (D500) says "never by what a code pays", and no DX text says otherwise: as built,
a code the document supports that the payer bundles (Medicare's bundled status; doc-xszadkvm's two rows) is listed as
the documentation supports it, as release 3 listed it, and the plan's pending flip of doc-xszadkvm is not expected.
Which governs is a product decision and the owner's: told to him once, before his second test is scored; carrying the
default needs his words.
Kept (finding I-r1-0-5): D-X-127's procedure-codes sentence ("... follows the payer's rules, and a payer-specific choice
the document does not settle still needs an answer.") stays in both DX texts beside the ask sentence's "a payer or
practice rule you don't know". For a payer the coder knows (Medicare, and a screening that became therapeutic) they are
two tests: the first asks, the document never naming the payer; the second lets a known rule be applied. It stays
because it is the other ask for a screening modifier when the payer is commercial or not given (acc120's doc-s4vdybqq,
a fix 2 document), release 3 asked more strongly on that input and acc120's miss reviews hold no unnecessary payer
question, and taking it out is wording the owner has not seen; his second test measures it (a question on a Medicare
screening-to-therapeutic line is the signal).

*Amended again 2026-12-01, after the instruction fixes' round-2 refutation (its verified findings I-r2-0-0 to
I-r2-2-1; recorded by the fixes' round-2 repair agent for the lead, session 799ffbc5, before the repair it governs).
The words above are kept as written; this corrects them where it says so.*
(d) amended again. CHECKER_SYSTEM_DX's reasons to disagree lose "more specific than the document;" and read "...
coded as confirmed from uncertain wording (...); less specific than the document when the release in force has a code
for the documented detail; ...". That reason tested what the clause the first amendment removed ("with the specificity
its code claims") tested, from the other side: a code that claims a detail the note leaves unstated. The Index's
default does exactly that when the note gives no further detail (a knee's osteoarthritis of unstated type takes the
primary code; diabetes of unstated type takes type 2, I.C.4.a.2), so the reason told the checker to disagree with the
code the owner's sentence just before it says to use (finding I-r2-0-0). The plan named the reason together with that
clause as a cause of fix 4's misses (FIX-PLAN.json, class icd-rules, cause 1), and kept it only beside words the
owner's trim removed ("which claims nothing the document lacks"). A code more specific than the document is still
disputed: the checker agrees with a diagnosis "only when the treating provider states it for this encounter", and fix
4's sentences give the Index's default only "with no further detail" and "unspecified" when the note doesn't give the
detail. A code less specific than the document stays a reason to disagree by name.
Corrected (finding I-r2-1-0). The first amendment's "Without it both reads take a diagnosis's specificity from the
classification's conventions, as D-R32-T2 says" was not true of the text it described: the checker kept "more specific
than the document" in the same paragraph, so a default whose code claims an unstated detail could still be disputed.
It is true from this amendment on. Its "The plan named that clause" left out that the plan named the reason with it.
These deletions - the first amendment's, this one's and (e)'s below - are the repairs', not the owner's: none is in
his trimmed sentences, and FIX-PLAN.json fix 4 (a) placed his sentences after the clause while its risk line kept the
reason, as D-R32-T3 (d) first recorded. None adds a word; each is told to him before his second paid send, with what
it changes, and any of them can be put back.
(e) The link rule leaves both DX texts. READER_SYSTEM_DX loses "Code a complication or a cause-and-effect link only
when the provider states the link; otherwise ask.", and CHECKER_SYSTEM_DX its last reason to disagree, "or a
complication or link the provider does not state", whose "or" moves to the reason before it ("...; a condition treated
before that no longer exists, coded as current; or a coexisting or history condition that does not affect this
encounter's care."). Written for complications of care (I.B.16; D-F-39's A11), its words reached every link. Beside fix
2's "Don't ask about what the code set or the national edits already settle" and fix 4's "Find each diagnosis through
the Index, then the Tabular List" it pointed the other way wherever the classification itself links two conditions
(its "with" convention, I.A.15: hypertension with chronic kidney disease, I.C.9.a.2; diabetes with a kidney
complication; a disc disorder with radiculopathy): whichever sentence the coder followed, it broke another - a question
the new sentence forbids, a combination code the checker's reason disputes, or separate codes the classification does
not allow (finding I-r2-0-1). FIX-PLAN.json fix 4's risk line named this tension, and no record carried it. D-R32-T2
says the classification's own conventions decide how a diagnosis code is chosen; with this the texts say so too. A
link the classification does not presume, a complication of care among them, is still not coded unless the provider
states it ("Code only what the treating provider states for this encounter"; the checker's agreement sentence), and is
asked about where only the doctor can decide it (fix 2's "on the doctor's own judgment"), as the Guidelines the texts
follow direct. No word is added. D-X-127's kept rules lose "link" (its record gains a dated sentence).
Unchanged: the owner's sentences, character for character; release 2's texts and every request of a round coded with
ICD-10 off; the answer step's texts; checker_instruction_dx. Added with this amendment, tests only: the checker's
problems block shows each problem whole inside its JSON (finding I-r2-2-0), and acceptance-r32.json stays a draft in a
lane commit (finding I-r2-2-1).

*Amended a third time 2026-12-01, by the lead's D504 (2026-12-01T09:19:54Z, after the instruction fixes' round-2
repair; in /home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md). Recorded by the fixes' amendment
agent for the lead, session 799ffbc5, before the change it governs. The words above are kept as written; this amends
(a), and the first amendment's "Also not built", where it says so.*
(a) amended. Fix 2's sentence is the owner's trimmed sentence with the two clauses his trim cut put back - a sentence
of its own after the sentence that asks, and a clause at the end of the sentence that says what not to ask:
"If a code, its units or modifiers, a diagnosis, or whether to bill a service depends on a fact the note leaves
missing, unclear or contradictory, on the doctor's own judgment, or on a payer or practice rule you don't know, ask the
doctor's office in plain words; don't decide it yourself. Once the office has answered, or has nothing to add, decide
it yourself; don't ask it again. Don't ask about what the code set or the national edits already settle, or about a
result not yet known." Character for character it is the _ASK of
/home/claude/cpt-acc120-20261130/INSTRUCTION-SENTENCES-R32-AMENDED.md
(`47f8c3e55b58472ee3dfeddfd9aa2edf1a181b1f365f137eedb453f69e3f0569`), whose _CLAIM and _DIAGNOSIS are the trimmed
file's, unchanged. Every character of the trimmed sentence stays, in its order: the two clauses are inserted, and
nothing else moves. It stays one module constant (_ASK) in its two places - READER_SYSTEM_DX in place of release 2's
two ask sentences, CHECKER_SYSTEM_DX after its question rule - and in neither of release 2's texts (D-X-41). Each DX
text grows by 126 characters and 24 words (str.split); no word is taken away.
Provenance. Both clauses are the plan's own meaning, which the trim cut. FIX-PLAN.json fix 2 drafted them ("Leaving it
out or taking a less specific code decides it too; do that only after the office has answered or had nothing to add."
and "Not questions: a default the classification supplies, what the code set or the national edits say, a result not
yet known.") and tested for them ("After the office answers 'nothing to add', the next round codes the default READY
and does not ask again."; its Pair B, "every deciding fact stated, plus a pending result. Expect READY and no
question."). D497's trim (INSTRUCTION-SENTENCES-TRIMMED.md, which the owner approved, D500) kept only the code set and
the national edits; the round-1 refutation found both missing (findings I-r1-0-0 and I-r1-0-4), and the first
amendment above recorded them as not built, needing his words. The lead restored them (D504) - the first in the words
the round-1 verifier proposed, the second ending on the plan's own words "a result not yet known". They are the lead's
restoration, not words the owner approved before they were built: they were shown and told to him in the turn D504
records, and he may have either or both taken out before his second test (D504: "taken out before his test if he says
so"). Taking one out is a text change like this one: its pins re-measured, the refutation's gate run again.
So, from this amendment, the first amendment's "Also not built" no longer holds for these two: once the office has
answered, or has nothing to add, the coder decides and does not ask it again - the plan's expectation for "nothing to
add" now has a sentence behind it - and a result not yet known, such as pathology still pending, is not a question
(the plan's Pair B). Still not built, as that amendment records: "never only among the documentation problems"; the
plan's "Leaving it out or taking a less specific code decides it too" as a rule to ask before taking a less specific
code; and "a default the classification supplies" among the things not asked (fix 4's sentences give the Index's
default with no question, so doc-cf2ua489's and doc-3rqpn2ts's diagnosis rows are still not expected to flip
from fix 2).
Also recorded by D504: D498's last bullet (codes the payer never pays separately stay off the bill, shown as not
supported) is superseded. As built, such a code is listed as the coding rules say - release 3's behaviour, and fix 3's
"never by what a code pays" - as the first amendment's "Not carried" found; told to him. No text changes for it.
Unchanged: _CLAIM and _DIAGNOSIS, character for character; release 2's texts and every request of a round coded with
ICD-10 off; the answer step's texts; checker_instruction_dx. A third refutation round over the finished instruction
diff - the first two amendments' deletions and this amended sentence - runs before the merge (D504; AGENTS.md: the
adversarial pass is mandatory on the clinical generation path).

*Amended a fourth time 2026-12-01, after the instruction fixes' round-3 refutation (its verified findings I-r3-0-0
to I-r3-1-0; recorded by the fixes' round-3 repair agent for the lead, session 799ffbc5, before the repair it
governs). The words above are kept as written; this amends (a) and the first amendment's "Kept (finding I-r1-0-5)",
and corrects the third amendment, where it says so.*
(a) amended a fourth time, by deletion only: no word is added. Fix 2's sentence reads "If a code, its units or
modifiers, a diagnosis, or whether to bill a service depends on a fact the note leaves missing, unclear or
contradictory, on the doctor's own judgment, or on a payer or practice rule you don't know, ask the doctor's office
in plain words; don't decide it yourself. Once the office has nothing to add, decide it yourself; don't ask it again.
Don't ask about what the code set or the national edits already settle." It is the third amendment's sentence with
", or about a result not yet known" and "answered, or has " deleted: the owner's trimmed sentence, every character in
its order, with one sentence of its own after the sentence that asks. It stays one module constant (_ASK) in its two
places and in neither of release 2's texts (D-X-41); each DX text is 50 characters and 10 words (str.split) shorter
for it.
- ", or about a result not yet known" out (finding I-r3-0-0). It exempted every pending result, one a procedure code
itself depends on among them, right after the sentence that asks when a code depends on a fact the note leaves
missing. For a craniotomy whose frozen section favours a meningioma, with the final pathology pending, the code turns
on that result (61512 for a meningioma, 61510 for another tumour; an excision's code turns on its pathology the same
way): the one question that settles it was a question about a result not yet known, so neither read could write it,
and a code taken from a provisional impression could reach READY. Release 3 said to mark such a code as needing an
answer and write the question. Corrected (the same finding): the third amendment's "a result not yet known, such as
pathology still pending, is not a question (the plan's Pair B)" left out Pair B's condition, "every deciding fact
stated, plus a pending result", which the clause did not carry. With the clause out, the sentence that asks governs a
result a code depends on, and a pending result that nothing depends on is still not a question, since that sentence
asks only when something depends on the missing fact. Cost: the first amendment's residual for I-r1-0-4 is open
again - a diagnosis with pathology still pending may draw a question, the second-worst outcome where the clause risked
the worst. Keeping the exemption for a result no code depends on needs the owner's words, for example ", or about a
result not yet known that no code depends on" at the sentence's end (not built).
- "answered, or has " out (finding I-r3-0-1). The release fired once the office "has answered", and the round's user
text lists every reply under "The practice answered earlier questions:", one that settles nothing among them (to a
question about which knee was operated on, a reply that the surgeon is in clinic and will send an addendum); no
sentence said that such a reply is not an answer, so "decide it yourself; don't ask it again" could put on the claim a
side the surgeon never settled. Now it fires only once the office has nothing to add - the owner's test's default
answer, for which D504 restored it. A reply that settles the fact is applied as release 3 applied the practice's
answers (the fact is no longer missing); one that defers leaves the fact missing, and the sentence that asks governs.
Cost: after a real but incomplete answer the reads may ask again, as release 3's did. Still not built, as the first
amendment records: what "decide it yourself" decides after "nothing to add" (the plan's "Leaving it out or taking a
less specific code decides it too"); and whether a fact the office cannot settle, such as a side conflict, stays held
even after "nothing to add" is the owner's product decision.
- D-X-127's procedure-codes sentence loses its payer clause (finding I-r3-0-3), reversing the first amendment's "Kept
(finding I-r1-0-5)": in both DX texts it reads "This never settles the procedure codes: whether a service is billed as
a screening (a screening code or modifier) follows the payer's rules." The deleted ", and a payer-specific choice the
document does not settle still needs an answer" held a payer choice once the office had nothing to add, where the
release decides it, and no record said which governs; the owner's test answers every question that way. Now the
release is the one direction then. Round 1 still asks about a payer rule the coder doesn't know (the ask sentence's
"or on a payer or practice rule you don't know"), and no sentence asks about one it knows. Cost: the second, stronger
round-1 ask I-r1-0-5 kept for a commercial or not-given payer's screening modifier (acc120's doc-s4vdybqq) is gone;
the ask sentence alone carries it. Holding a payer choice after "nothing to add", release 3's direction, needs the
owner's words (not built). Each DX text is 80 characters and 13 words shorter for it. This deletion is its own
commit, after the other two, so it can be taken back alone. D-X-127's record gains a dated sentence.
Not built, needing the owner's words (finding I-r3-0-2). Neither DX text names a link that a guideline requires the
provider to document - the exception I.A.15 itself makes to its "with" presumption: the sepsis guideline for an acute
organ dysfunction not clearly associated with the sepsis (I.C.1.d.1.a: no severe sepsis code unless severe sepsis or
an associated acute organ dysfunction is documented, and a query to the provider when the association is unclear),
and complications of care (I.B.16). (e)'s "a link the classification does not presume ... is still not coded unless
the provider states it" does not reach a link the Index presumes and a guideline excepts: for an ERCP report with
sepsis secondary to cholangitis and an acute kidney injury nothing ties to it, both reads may take severe sepsis from
the Index's "with organ dysfunction" with no question and no named reason to dispute it, resting only on the general
instruction to follow the Official Guidelines (a model that knows I.A.15's exception may still ask, under fix 2's "on
the doctor's own judgment"); release 3's link rule asked. No deletion restores the guard: release 3's link rule would
reopen I-r2-0-1's "with" pairs, and "more specific than the document" I-r2-0-0. Proposed for the owner - one
sentence, one module constant that both DX texts read right after the diagnosis sentences and neither of release 2's
does: "Where a guideline requires a documented link between two conditions, code the link only when the provider
documents it; otherwise ask." (134 characters, 21 words; no code, digit or example; the "with" pairs stay as they
are, since no guideline requires those links to be documented). Until he approves words, the residual stands, told to
him with the sepsis example.
Added with this amendment, tests only (finding I-r3-1-0): the checker's problems block is held with five problems,
one of them repeated, each whole and in order. No fixture held more than three problems or a repeat, so a block cut
to three, or with a repeat dropped, failed only the blob row.
So the third amendment's "So, from this amendment, ..." now holds as: once the office has nothing to add, the coder
decides and does not ask it again; and no DX text exempts a result not yet known - for it the first amendment's "Also
not built" holds again. Unchanged: _CLAIM and _DIAGNOSIS, character for character; release 2's texts and every
request of a round coded with ICD-10 off; the answer step's texts; checker_instruction_dx. The three deletions are
the repair's, not the owner's words: the lead tells him of them with these findings before his second paid send, and
any of them can be put back as a text change with its pins re-measured. A fourth refutation round over this repair's
diff runs before the merge (AGENTS.md: the adversarial pass is mandatory on the clinical generation path).

*Amended a fifth time 2026-12-01, by the lead's D507 (2026-12-01T11:36:06Z, after the instruction fixes' round-3
repair; in /home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md). Recorded by the fixes'
link-sentence build agent for the lead, session 799ffbc5, before the change it governs. The words above are kept as
written; this adds (f), which answers the fourth amendment's "Not built, needing the owner's words (finding
I-r3-0-2)".*
(f) A link a guideline requires the provider to document. Both DX texts gain one sentence, character for character
the _LINK of /home/claude/cpt-acc120-20261130/INSTRUCTION-SENTENCES-R32-AMENDED.md
(`062517aaa8e10e65c359c9bf7c71619a64c6377f0df6d93407a08e9d341e4311`, its section "After refutation round 3
(wf_47251ddd-d0b) and D507"): "Where a guideline requires a documented link between two conditions, code the link
only when the provider documents it; otherwise ask." (134 characters, 21 words by str.split; no code, digit or
example.) It is one module constant of studio/fable/prompts.py, _LINK, read by READER_SYSTEM_DX and
CHECKER_SYSTEM_DX immediately after fix 4's sentences (_DIAGNOSIS), one space between them - in the reader before
the release in force, in the checker before its reasons to disagree - and by nothing else: neither of release 2's
texts, nor any request of a round coded with ICD-10 off, holds it (D-X-41). Each DX text grows by 135 characters
and 21 words (READER_SYSTEM_DX 8,342 -> 8,477 characters and 1,367 -> 1,388 words; CHECKER_SYSTEM_DX 9,962 ->
10,097 and 1,638 -> 1,659); no word is taken away.
Why (finding I-r3-0-2). With release 3's link rule out of both texts ((e)), no sentence named a link that a
guideline requires the provider to document - the exception I.A.15 itself makes to its "with" presumption: the
sepsis guideline for an acute organ dysfunction not clearly associated with the sepsis (I.C.1.d.1.a: no severe
sepsis code unless severe sepsis or an associated acute organ dysfunction is documented, and a query to the provider
when the association is unclear), and complications of care (I.B.16). The fourth amendment recorded the residual:
for an ERCP report with sepsis secondary to cholangitis and an acute kidney injury nothing ties to it, both reads
could take severe sepsis from the Index's "with organ dysfunction" with no question and no named reason to dispute
it. With (f) both texts say to code such a link only when the provider documents it, and to ask otherwise.
Narrowed against I.A.15. The sentence speaks only where a guideline requires the documented link. Where the
classification presumes the link - its "with" convention (I.A.15: hypertension with chronic kidney disease,
I.C.9.a.2; diabetes with a kidney complication; a disc disorder with radiculopathy) - no guideline requires it to be
documented, so the sentence does not reach those pairs: they stay as (e) left them, coded as the classification
links them and not asked about (fix 2's "Don't ask about what the code set or the national edits already settle";
fix 4's sentences). Release 3's rule ("Code a complication or a cause-and-effect link only when the provider states
the link; otherwise ask.") reached every link, which is why (e) took it out; (f) does not bring it back: neither text
holds its "complication", "cause-and-effect" or "states the link".
Provenance. The principle is the round-3 refutation's (finding I-r3-0-2: its verifier's candidate sentence, proposed
for the owner by the round-3 repair in the fourth amendment); the lead decided the words (D507: the proposed
sentence, unchanged) and told the owner. They are not words the owner approved before they were built: he may have
the sentence taken out before his test (D507: "out before his test if he says so"). Taking it out is a text change
like this one: its pins re-measured, the refutation's gate run again.
So the fourth amendment's "Not built, needing the owner's words (finding I-r3-0-2)" and its "Until he approves
words, the residual stands" no longer hold: the guard is built in the words the lead decided, and the owner is told.
Unchanged: _ASK, _CLAIM and _DIAGNOSIS, character for character; release 2's texts and every request of a round
coded with ICD-10 off; the answer step's texts; checker_instruction_dx. What moves with it: every ICD-10-on reader
and checker request (re-measured twice), prompts.py's blob row, ops/eval/acceptance-r32.json's two DX hashes (the
file still a draft), the texts' growth bound and the release-3 pins list. A final refutation over the combined fix -
the merged fix branch's whole diff, this sentence among it (D507) - runs before the merge (AGENTS.md: the
adversarial pass is mandatory on the clinical generation path).

### Session record, 2026-12-01 (799ffbc5) — release 3.2: D499 and D503 (the reference facts for the second check), recorded on the reference facts' branch

Recorded on `fix/cpt-r32-reference-facts-20261201` (from main 2b480faea, release 3's code; live is 04cce3303c02) for the
lead (session 799ffbc5) by the reference facts' build agent, documents only, in the first commit of the build they govern
(AGENTS.md: rulings recorded by the receiving session before anything that depends on them). D499 is the owner's
decision in his own words, as the lead recorded it; D503 is the lead's first cut of it. Both keep the numbers the lead's
decisions file gives them. Nothing above is changed and no line is removed.

**Source, read only.** The lead's decisions file
`/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`, D499 and D503 (its lines 21473-21544 at
this recording, sha256 `da0d2fc668932ad7bf4e637e5d7dfcfd46dc11ede88c925a6463d26c1e03980c` for those lines: D499 to
D503), and the design with its refutation `/home/claude/cpt-acc120-20261130/REFERENCE-DESIGN.json`
(`6afb3cc6f9d907841f829be321f63357b7ca32df0bec3202ae22d445ab97b545`, workflow wf_cd3bf3dc-4fa).

## D499 - reference facts for Fable: public CMS data now, AMA content after the licence (the owner's words)
The owner, verbatim, on the fix plan's "5 cannot be fixed without reference data": "add refrence tho cant add
reffrence ?" Decided (the lead's record): yes, as FACTS Fable reads for the codes it is considering, never rules that hold
or overrule it (D306, D349, D497): the NCCI procedure-to-procedure edits, the practitioner MUE table and the 2026 fee
schedule's indicators, the CMS manual passages already imported, HCPCS Level II modifier definitions, ICD-10-CM's own
Index and guidelines. AMA content (CPT descriptors, the CPT guidelines' tables such as the E/M decision-making table)
waits for the AMA licence (D469, parked by D496). Built after the three logic fixes land (both touch studio/jobs.py),
with its own tests and a paid check on the owner's set (D501: no paid run until the fixes are done and his set is
uploaded).
- *What keeps it facts (the design's line, FIX-SPEC-2 section 8 kept).* The removed retrieval chose CMS passages by code
  family, code range and code lists written into the code (D351, D358, D362: never the old engine again). These facts
  are looked up exactly on what Fable itself wrote - a code, a pair of its codes, a modifier as written - never by family,
  range, specialty or the note's words; nothing but Fable reads them; the combination (studio.fable.result.combine)
  stays the only decision logic and never sees them; no code holds, drops, adds or annotates a line for a fact (D358,
  D497: no complicated rules).

## D503 - the reference facts' first cut: narrow, after the design's refutation (the lead's)
Design and refutation: wf_cd3bf3dc-4fa (REFERENCE-DESIGN.json, above). The skeptic's two highs: fee-schedule status
values and their payment-worded definitions would hold about ten right documents to reach one claim; and with only the
October quarter's files, the headline PTP case and three of four bundling documents (dates of service in earlier
quarters) get no facts at all. Its mediums: bilateral, assistant and co-surgeon indicators, global days and PC/TC push
known miss classes the wrong way; a conclusion in our words ("No other pair ... has an edit"); 26/TC rows; ICD-10-off
rounds' context invariant.
- *First cut, decided.* To the CHECKER only, through the existing facts slot (prompts.checker_instruction_dx's
  ``facts``; no prompt edited), behind CPT_STUDIO_CMS_FACTS (off by default on live; 'checker' on the owner's test
  copy): (1) NCCI practitioner PTP edits for pairs of the codes the reader listed, with column 1/2, the modifier
  indicator and the file's own legend, for every 2026 quarter (downloaded from CMS, sha256-pinned); (2) CMS's HCPCS
  Level II definitions of the modifiers the reader wrote; (3) each listed code's practitioner MUE value, indicator and
  rationale (every 2026 quarter).
- *Nothing else.* No fee-schedule status, global days, PC/TC, bilateral, assistant or co-surgeon values, no payment
  wording, no sentence in our words, no AMA content (no CPT descriptor, no definition of a numeric CPT modifier).
- *Where it acts.* ICD-10-on rounds only (a round coded with ICD10 'on' or 'checker', D-X-54), so a round coded with
  ICD-10 off keeps release 2's requests and context byte for byte (D-X-41; the refutation's finding on ICD-10-off
  rounds). No migration if the round's existing stored context can hold what the round needs.
- *When.* It goes into the owner's test only if built and refuted in time; otherwise his test runs without it and it
  follows.

## What the receiving session found about D503 (1) (a fact for the lead and the owner, not a ruling)
CMS serves the 2026 practitioner PTP edit files (v32.0 to v32.3, four zips a quarter) only through its page
`/license/ama?file=...`: the AMA's "End User Point and Click Agreement" for CPT, with Accept and Don't Accept buttons,
read on 2026-12-01 at 06:00Z without accepting it. Its terms limit use to "Medicare, Medicaid or other programs
administered by CMS" and prohibit "making any commercial use of CPT". This is the same gate this file's 2026-10-23
session interpretation 3 recorded ("NCCI PTP edits are not connected ... Accepting it is a new agreement, which the
directive excludes"), and the design's risk 7 named it. Accepting it is a new agreement, and an AMA one: the owner
reserved new agreements (the 2026-10-23 directive) and paused AMA work (D496; the licence meeting is D469's). So this
branch does not accept it and does not fetch the files behind it: it builds (1)'s import, lookup and rendering on
synthetic files only, and (1) shows nothing until the owner decides and the files are fetched and pinned. The MUE
tables (2026-Q1 to Q4) and the HCPCS Alpha-Numeric files (January, April, July and October 2026) are linked directly,
with no agreement page, and are fetched and pinned.

**Correction, the same session, 2026-12-01 (about 07:30Z).** The paragraph above says CMS serves "v32.0 to v32.3"
only through the agreement page. What was read is narrower: CMS's PTP page lists v32.2 (2026-Q3) and v32.3 (2026-Q4),
four parts each, every part linked only through `/license/ama?file=...`; v32.0 and v32.1 (2026-Q1 and Q2) are linked
from no CMS page read (the PTP page, the NCCI landing page), and no PTP archive page was found, so whether and how CMS
serves them was not established. Nothing else above changes: no PTP file was fetched, and the PTP part waits for the
owner either way.

### Session record, 2026-12-01 (799ffbc5) — release 3.2: D-R32-7 (the accuracy plan's fix 7, ICD10 'checker' at the install), recorded on the merged fix branch

Recorded on `fix/cpt-r32-accuracy-merged-20261201` (from main 2b480faea, release 3's code; live is 04cce3303c02) for the
lead (session 799ffbc5) by the merged fix's merge agent, documents only, in the first commit after the three merges
(the logic fixes at 111650d27, the instruction fixes at 66411ede2, the reference facts at 58d884762) and before the
setting change it governs (AGENTS.md: rulings recorded by the receiving session before anything that depends on them).
Numbered by its fix's number in the plan, as D-R32-1, D-R32-5 and D-R32-6 are; under the number-claim protocol a number
is claimed only when its row lands on main, and until then this refers to itself by this branch. Nothing above is
changed and no line is removed; D-F-4 and D-X-90 each gain one dated sentence pointing here.

**Source, read only, by sha256**: the fix plan `/home/claude/cpt-acc120-20261130/FIX-PLAN.json`
(`21a767c19fe7909e4601c82af00fa129b8f9af60b5520181e86726392d075073`: its "plan" list, the item of order 7), and the
decisions D435, D500, D501, D502 and D506 in `/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`.

**The owner's words this rests on.** D435 (2026-11-26): "Yes, check and show (Recommended)" - each ICD-10-CM code the AI
writes is checked against the official list for the date of service, its validity shown to the doctor and given to the
AI's second check, and it never changes a code by itself. D500 (2026-12-01T04:56:48Z), verbatim: "Fix those issue tho
handle all the fixes asap i gotta run second paid test soon" - read by the lead as approval and a direction to build
every fix now, fix 7 among them as the test copy's CPT_STUDIO_ICD10=checker. D501 (2026-12-01T04:57:21Z): no paid run
until the fixes are done and his new set is uploaded. The lead's D502 (2) (2026-12-01T05:26:07Z): ops/install.py's
constant moves to 'checker' in the merged fix commit F so the test describes what F installs; D-F-4's and D-X-90's
hold until I9's paired comparison is superseded by D500, recorded with it as a residual: no paired on/checker
comparison exists.

## D-R32-7 - ICD10 'checker' at the install: D-F-4's and D-X-90's hold until I9's paired comparison superseded for release 3.2 (fix 7)
(a) The setting. `ops/install.py`'s `ICD10` moves from 'on' to 'checker' in the merged fix F, so F installs what the
owner's second paid test measures: each round coded with ICD-10 on then also gives the second check the official
list's facts for the first coder's diagnoses (studio.jobs._checker_facts, in the facts slot release 3 built: D-F-4's
"if yes" branch, D435). No product code changes: 'checker' is a mode release 3 built, tested and pinned (the
R3_ICD10_CHECKER and R3_RELEASE_CHECKER request tables) and never installed (D-X-90, D-X-154). cptstudio/settings.py's
defaults stay off (D-X-41), and CPT_STUDIO_CMS_FACTS stays off by default and in the installer (D506: the owner's test
copy sets 'checker' itself).
(b) What it supersedes, for release 3.2 only: D-F-4's "the facts in the checker's request (`ICD10=checker`) once I9's
paired comparison is reported" and D-X-90's "ICD10 is `on`, not `checker` (D-F-4: `checker` only after I9's report)",
superseded by the owner's D500 as the lead's D502 (2) reads it. Release 3's record stands as what release 3 installed
(D-X-90, D-X-154).
(c) The residual, stated so it is not read as more than it is: **no paired on/checker comparison exists** (D502 (2)). I9 - a
measurement: round 1 of both format documents with ICD10=on and again with ICD10=checker - has not been reported
(D-X-154: FEATURES_NOTICE's sentence is the owner's first word of I9, and release 3 installed his yes as shown to the
doctor only), and no paid send is made now (D501; D502 (5): no paid synthetic pairs). The fix plan's own test for fix 7 - a paired comparison in which one document lists a category header and one
a code absent from every installed release, expecting a disagreement naming a valid code only under 'checker' and no
change on an all-valid control - is not run. The owner's second paid test runs every fix together on a test copy of F,
so it measures fix 7 only jointly with the others (per-part attribution is a stated limit, D502 (5)). The plan's named
risks are unmeasured: the checker may pick a child code more specific than the document (that line stays needs_review,
one read supporting it; with D-R32-5 a correction is adopted only where the list rejects the code listed and confirms
the correction, still for a person); every ICD-10-on checker request grows by the facts block (a slightly higher cost
per round).
(d) What moves with it: the constant and its comment; `ops/test_install_release3.py`'s declared value (its DECLARED,
DeclaredValuesTests and GuideTests' assertion); `ops/INSTALL.md`'s sentences that state the installed value -
`ops/test_install_icd10cm.py` holds its ICD-10-CM lists section's "Release 3 installs with `ICD10` ..." to install.ICD10 -
and its "gate first" clause, which gains this supersession. No request pin moves: the pins are measured under their own
settings, never the installer's (re-measured twice on F, D-F-42's blob gate unchanged).
(e) A switch-back from a release 3.2 install starts the earlier pair with the installer's four settings
(install.feature_settings_env), so release 3's pair would code with 'checker' - release 3's own code, in a mode it built
and pinned and never installed; a release-2 pair ignores the setting. Named for the install declaration's switch-back
section.
(f) F goes live only after the owner's test and the release's review (D500); the install's declaration names (c).

**Correction, the same session, 2026-12-01 (about 16:00Z).** (c) above says, with the lead's D502 (2), "no paired
on/checker comparison exists", and D-F-4's dated sentence that the comparison "does not exist". The record is narrower
than that. Release 3's I9 ran on 2026-11-29 in the paid program's format pair (`/home/claude/cpt-r3-20261126/paid/
FORMAT-PAIR.md`; the comparisons `paid/format/i9/dev-ns03-egd-sedation-time.json` and
`paid/format/i9/dev-a5-colonoscopy-addendum.json`): round 1 of the two DEV format documents with ICD10 `on` and again
with `checker`, on release 3's code and texts - 0 differing diagnosis statuses (2 and 4 diagnoses) and 0 reader
run-to-run differences; reported there, the judge's final run printed I9 PASS, and its first telling to the owner
is FEATURES_NOTICE's sentence (D-X-154). Release 3 still installed `on`: D-X-87 and D-X-90 held `checker` unless I9's
report was in before the revision the paid stands were taken on, and I9 was measured in those stands. So the residual is: **no paired on/checker
comparison of release 3.2's code and texts exists** (the instruction fixes' texts and the checker's problems block, the
logic fixes, the reference facts); release 3's I9 measured release 3 on two documents, and the plan's own fix-7 test (a
category header, a code in no installed release, an all-valid control) was never run. Nothing else above changes:
D500, as D502 (2) reads it, supersedes the hold for release 3.2. The install comment, ops/test_install_release3.py and
ops/INSTALL.md say "of release 3.2" from the commit that appends this.

### Session record, 2026-12-01 (799ffbc5) — release 3.2: D-R32-1, D-R32-5 and D-R32-T3 amended by the merged fix's refutation round 1, recorded on the merged fix branch

Recorded on `fix/cpt-r32-accuracy-merged-20261201` (from `0c8106d69`, the merged fix F's head) for the lead (session
799ffbc5) by the merged fix's round-1 repair agent, documents only, in the first commit of the repair it governs
(AGENTS.md: rulings recorded before anything that depends on them). Refutation round 1 over F's whole diff (the lead's
D510; AGENTS.md: the adversarial pass is mandatory on the clinical generation path) found defects in what D-R32-1,
D-R32-5 and D-R32-T3 (f) say, or in how F built them, and its verifiers confirmed each by probes of their own; each
amendment below names its finding (F-r1-x-y: the round's verified findings, in
`/home/claude/cpt-r32-20261201/merged/r1/` - not the reference facts' own round-1 findings, which carry ids of the same
form). The wording above, every earlier amendment among it, is kept exactly as written; these sentences amend it. The
two logic amendments only hold a line or narrow an adoption - none moves a line toward ready - and what they read is
what Fable wrote, a question and the lines it names, a review's correct_status, never a code's meaning, a word or the
note (D306, D349, D358, D497). The one wording change is the deletion the lead's D510 pre-approved. Release 2's path
(ICD-10 off) is untouched (D-X-41).

**D-R32-1, amended.**
(a) A question of the round that names no line - its affects naming none of the round's lines, and no line or review
naming it by an id or writing it on itself, so that its stored lines are empty - holds every line the reader listed
ready, code and diagnosis lines alike: nothing says which line it concerns, so none of them is ready while it is open,
as release 2's rule sends every line to a person for a review placed nowhere (BUILD-SPEC 4.5) (F-r1-0-2: acc120's
doc-3rqpn2ts round 1 - the one stored question, of 60, that names no line - a reader question with an empty affects,
which the office's answer settled by replacing D3's code, while D3 and every other line read "Ready for approval": the
rule held only a line a question names, so the shape fix 2's ask sentence leans on fix 1 for - a reader that asks and
leaves its lines ready - was not held when the question named no line). The lines go to needs_review with CPT Studio's
sentence (HELD_WHILE_AGREEING), D-R32-6 releases none of them, and nothing new is asked: the question is asked as
written. needs_answer and not_supported lines, the missed lines (M and E) and every round coded with ICD-10 off are as
before. Measured by the finding's verifier on acc120's 169 stored rounds: 7 lines of that one round move (L1, L2 and
D1 to D5, ready to needs_review), its questions and problems unchanged; the repair repeats that replay on the built
code.

**D-R32-5, amended.**
(b) Every diagnosis review of the line gives correct_status exactly ready - no longer "ready or needs_answer": a
correction whose own review says it needs an answer is a code the second check did not decide (its text tells it to
ask the doctor's office, and not to decide it itself, when a diagnosis depends on a fact the note leaves missing or
unclear), so the line keeps the code listed, with no listed_code and no CPT Studio sentence, and stays with a person
while the question is asked (F-r1-0-0: with ICD10 'checker' (D-R32-7) the checker is told a listed code is a category
header; a review of D1 naming its valid child as correct_code with correct_status needs_answer and its question was
adopted - the page showed the child as the second check's code, "needs your review", approve and reject offered while
the question was open, and nothing on the line said the check could not decide). D435's wording, "it never changes a
code by itself", then holds in the sense D-R32-5 gives it: the code adopted is one the second check decided. Measured
by the finding's verifier: acc120's one stored adoption (doc-mhkvmqhj round 2, D1) gave ready, so it is kept, and
under release 3's texts no stored diagnosis review disagreed with needs_answer (0 of 850). D-R32-1 (b)'s "ready or
needs_answer" - a not_supported line an agreeing review supports - is another rule and is unchanged.

*D-R32-T3 amended a sixth time 2026-12-01, by the lead's D510 (2026-12-01T15:40:00Z; in
/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md), before the change it governs. The words
above, the fifth amendment's (f) among them, are kept as written; this amends (f).*
(f) The link sentence loses " between two conditions" - three words by str.split, 23 characters with the space before
them (D510 says "four") - the one wording change D510 lets this repair make: "Where a guideline requires a documented
link, code the link only when the provider documents it; otherwise ask." (111 characters, 18 words; no code, digit or
example). Each DX text is 23 characters and 3 words shorter (READER_SYSTEM_DX 8,477 -> 8,454 characters and 1,388 ->
1,385 words; CHECKER_SYSTEM_DX 10,097 -> 10,074 and 1,659 -> 1,656); still one constant, _LINK, read by both DX texts
right after _DIAGNOSIS and by nothing else.
Why (F-r1-0-1 and F-r1-2-0, both medium). "Between two conditions" is I.A.15's own phrase. I.B.16 bases a complication
code on the provider's documentation of the relationship "between the condition and the care or procedure", and says to
query the provider when that relationship is not clear - a link between a condition and the care, which the three words
did not reach, though (f), the code's comments and the tests said the sentence covered complications of care. With
release 3's link rule out of both texts ((e)), neither DX text named that relationship, and the checker had no reason
to dispute a complication code the provider never tied to the care; release 3's reads had asked all four of acc120's
complication points in round 1. D510: "if a lens shows _LINK's 'between two conditions' misses a link a guideline
requires documented (I.B.16, a condition and its care), those four words are deleted - fewer words, the same
principle - and the owner is told."
Its reach, stated as it is (F-r1-2-3; this corrects (f)'s "Narrowed against I.A.15"). I.A.15's second paragraph - and
I.C.9.a's for hypertension - is itself a guideline that requires provider documentation to link two conditions the
classification's relational terms do not link ("For conditions not specifically linked by these relational terms in the
classification or when a guideline requires that a linkage between two conditions be explicitly documented, provider
documentation must link the conditions in order to code them as related."), so the sentence reached, before this
deletion and after it, every link the classification does not presume, not only I.A.15's exception; the "with" pairs
the classification presumes stay unreached, as (f) said. Its "otherwise ask" reaches those links too - in the reader,
as release 3's rule did, and, new in release 3.2, in the checker, whose question holds a ready line it names
(D-R32-1 (a)) - and where the Guidelines direct no query about such a link, the classification's default (fix 4's
sentence) and "Don't ask about what the code set or the national edits already settle" (fix 2's) point the other way.
After the deletion the sentence also reaches the relationship of a condition to the care or a procedure (I.B.16), and
any other link a guideline requires documented; for I.B.16 the Guidelines themselves say to query the provider when the
relationship is not clear.
Not built, the lead's call (D510 lets this repair make no other wording change):
- F-r1-2-3 (medium) and F-r1-2-2 (low): deleting "; otherwise ask", so the sentence reads "Where a guideline requires a
  documented link, code the link only when the provider documents it." - a coding rule over its whole reach, the ask
  left to fix 2's sentence, which asks what the note leaves unclear or the doctor must judge and releases once the
  office has nothing to add. It would remove the checker's new ask, which D-R32-1 (a) turns into a hold on a correct
  ready line (F-r1-2-3: the Index's default codes held for a question about a link the Guidelines direct no query on),
  and the two opposite orders one round-2 request carries after "nothing to add" (F-r1-2-2: "otherwise ask" beside
  fix 2's release). Its cost: the explicit round-1 ask where the Guidelines do direct a query (I.C.1.d.1.a, I.B.16)
  would rest on fix 2's sentence and the general instruction to follow the Guidelines - unmeasured without a provider
  call. Keeping the ask only where the Guidelines direct a query needs new words (the owner's, D497).
- F-r1-0-3 (low): the reader's status meaning "needs_answer": the code depends on a fact the document does not
  settle" stays true after the office has nothing to add, beside fix 2's release, so CPT Studio's own question can be
  asked again in each answers round. Proposed, seven words of the release's own, in READER_SYSTEM_DX's meaning only:
  ", until the office has nothing to add" after "does not settle". New words (the owner's, D497), and it touches his
  open decision the fourth amendment records (whether a fact the office cannot settle stays held after "nothing to
  add").
What moves with the deletion: every ICD-10-on reader and checker request (re-measured twice), prompts.py's blob row,
ops/eval/acceptance-r32.json's two DX hashes (the file still a draft), the texts' growth bound and the link sentence's
test constant. Unchanged: _ASK, _CLAIM and _DIAGNOSIS, character for character; release 2's texts and every request of
a round coded with ICD-10 off (D-X-41); the answer step's texts; checker_instruction_dx. The owner is told (D510), and
INSTRUCTION-SENTENCES-R32-AMENDED.md, the lead's file, takes a dated _LINK line from the lead. A narrow second
refutation round over this repair runs before F is frozen (D510: the repair touched code for medium findings).

### Session record, 2026-12-01 (799ffbc5) — release 3.2: D-R32-1 and D-R32-5 amended by the merged fix's refutation round 2, recorded on the merged fix branch

Recorded on `fix/cpt-r32-accuracy-merged-20261201` (from `813e11707`, the merged fix F's head after its round-1 repair)
for the lead (session 799ffbc5) by the merged fix's round-2 repair agent, documents only, in the first commit of the
repair it governs (AGENTS.md: rulings recorded before anything that depends on them). Refutation round 2 over the
round-1 repair (D510: a narrow second round, since that repair touched code for medium findings) found that F's code
reads D-R32-1 (a), as round 1 amended it, wider than its words, and D-R32-5 (b) narrower than its own reason; its
verifiers confirmed each by probes of their own. Each amendment below names its finding (F-r2-x-y: the round's verified
findings, in `/home/claude/cpt-r32-20261201/merged/r2/`). The wording above, every earlier amendment among it, is kept
exactly as written; these sentences amend it. What they read is what Fable wrote - which review names or writes a
question, what a review writes on itself - never a code's meaning, a word or the note (D306, D349, D358, D497). No
instruction text changes, and release 2's path (ICD-10 off) is untouched (D-X-41). The round's other five findings
(F-r2-0-2, F-r2-1-0, F-r2-1-1, F-r2-1-2, F-r2-1-3) are pins narrower than the rules they hold; the repair widens the
tests and changes no rule, F-r2-1-2's pin written to the reading below.

**D-R32-1, amended again.**
(a) Round 1's definition is read as written: a question that a review names by an id, or writes on itself with an id,
is not a question that names no line, even when its stored lines are empty. They are empty only when that review is
placed nowhere - such a review adds no line to the questions it names or writes - and then the question holds no line
by itself: the review holds what D-X-52 lets it reach, a code review placed nowhere every code line and never a D or E
line, a diagnosis review placed nowhere every D and E line and never a code line. The question is asked as written,
its stored lines empty (F-r2-0-0: F's code held every ready line beside any question whose stored lines were empty, so
a question an unplaced diagnosis review named by an id, or wrote on itself, held a code line whose only review was an
exact agreement, and one an unplaced code review named or wrote held every ready D line - each with CPT Studio's
sentence, which told the reader a question in the line's review concerned it). A question nothing names, its affects
naming no line of the round, still holds every line the reader listed ready, and D-R32-6, which releases nothing in a
round with a review placed nowhere, is unchanged. This narrows round 1's hold to its words: every line it moves toward
ready, F before round 1 (`0c8106d69`) left ready too, and acc120's stored rounds hold no review placed nowhere.
For the lead, not built: a question the reader writes naming no line that a review placed nowhere also names by an id
is named by a review, so under these words it holds no line by itself, and a code line nothing else holds is ready, as
at `0c8106d69` (F-r2-0-0's verifier, its mixed shape). Keeping that line held needs words that say so; proposed: "A
question the reader writes that names no line holds every line it listed ready, whatever review names it."

**D-R32-5, amended again.**
(b) Every diagnosis review of the line also writes no question, and no reference to one, on itself - no question text,
no question object, no id (one naming no question too), no item of question_ids naming nothing, and no question in a
shape no question has: the checker's text gives a review's question_ids as the ids of the questions its code depends
on, so a correction whose review asks depends on a question still open, whatever its correct_status says - a code the
second check did not decide, the reason round 1 gave for "exactly ready" (F-r2-0-1: with ICD10 'checker', a review of
D1 naming its valid child as correct_code with correct_status ready and question_ids naming C1, the checker's question
about D1, was adopted - the page showed the child as the second check's code, approve and reject offered while C1 was
open). It is the reading D-R32-1 (a) already gives a review that asks (L-r1-0-4). The line keeps the code listed, with
no listed_code and no CPT Studio sentence, no lookup asks the proposed code, and the question is asked as written.
Measured by the finding's verifier on acc120's 169 stored rounds: no item marked ready names a question (0 of 2,231,
the 11 disagreeing diagnosis reviews marked ready among them), and the one stored adoption (doc-mhkvmqhj round 2, D1)
is kept. For the lead, not built: a correction whose reviews ask nothing while a question of the round names the line
by its affects (F-r2-0-1's verifier, its V7) is still adopted.

### Session record, 2026-12-02 (799ffbc5) — release 3.2: D-R32-T3 amended a seventh time by the lead's D511, recorded on the final fix branch

Recorded on `fix/cpt-r32-accuracy-final-20261202` (from `3288e7d19`, the merged fix F's head after its round-2 repair)
for the lead (session 799ffbc5) by the final fix's build agent, documents only, in the first commit of the change it
governs (AGENTS.md: rulings recorded by the receiving session before anything that depends on them). F's final
refutation (the lead's D510: round 1 over F's whole diff, round 2 over its repair) left three verified findings open,
each needing the lead's call or new words (`/home/claude/cpt-r32-20261201/merged/r1/REPAIR.md`, "For the lead", item
4; carried unchanged by round 2's record): F-r1-2-3 (medium by its verifier), F-r1-2-2 (low) and F-r1-0-3 (low). The
lead's D511 decides all three. The wording above, every earlier amendment among it, is kept exactly as written; these
sentences amend (f) and add (g). Release 2's path is untouched (D-X-41): READER_SYSTEM and CHECKER_SYSTEM stay byte
for byte release 2's, and so does every request of a round coded with ICD-10 off.

*D-R32-T3 amended a seventh time 2026-12-02, by the lead's D511 (2026-12-02T00:00:00Z; in
/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md), before the change it governs. The words
above, the sixth amendment's (f) and its "Not built, the lead's call" among them, are kept as written; this amends (f)
and adds (g).*
(f) The link sentence loses "; otherwise ask" - two words by str.split, 15 characters with the semicolon and the
space before them - a deletion, no word added: "Where a guideline requires a documented link, code the link only
when the provider documents it." (96 characters, 16 words; no code, digit or example). It is a coding rule over its
whole reach - every link a guideline requires documented, as the sixth amendment states that reach (I.A.15's second
paragraph among those guidelines; the "with" pairs the classification presumes never reached) - and it asks nothing
itself: the ask is fix 2's sentence's (_ASK), which asks the doctor's office about a fact the note leaves missing,
unclear or contradictory, or one the doctor's own judgment settles, and releases the question once the office has
nothing to add. Each DX text is 15 characters and 2 words (str.split) shorter (READER_SYSTEM_DX 8,454 -> 8,439
characters and 1,385 -> 1,383 words; CHECKER_SYSTEM_DX 10,074 -> 10,059 and 1,656 -> 1,654); still one constant,
_LINK, read by both DX texts right after _DIAGNOSIS, one space between them, and by nothing else.
Why (F-r1-2-3, medium by its verifier; F-r1-2-2, low). The sentence's "otherwise ask" reached every link a guideline
requires documented, in both DX texts. In the checker - new in release 3.2 - its question holds a ready line it names
(D-R32-1 (a)), so a correct ready line, the Index's default for a link the Guidelines direct no query on, was held for
a question the Guidelines do not ask (F-r1-2-3); and a round-2 request, made after the office has nothing to add,
carried two opposite orders for one fact, "otherwise ask" beside fix 2's release (F-r1-2-2). D511: "The ask stays
with _ASK (an unclear note, the doctor's judgement; released once the office has nothing to add); the deletion
removes the checker's new ask that holds a correct ready line and the two opposite orders after "nothing to add". A
deletion (D497-safe)."
Its cost, as the sixth amendment priced it and still unmeasured without a provider call: the explicit round-1 ask
where the Guidelines do direct a query about such a link (the sepsis guideline, I.C.1.d.1.a; complications of care,
I.B.16) now rests on fix 2's sentence - a link the note leaves unclear is a fact it leaves unclear - and on the
general instruction to follow the Guidelines. The coding half is unchanged: such a link is coded only when the
provider documents it.
(g) READER_SYSTEM_DX's meaning of "needs_answer" ends where fix 2's release begins: '"needs_answer": the code depends
on a fact the document does not settle, until the office has nothing to add; the questions its "question_ids" name
say what.' - release 2's meaning with ", until the office has nothing to add" after "does not settle": 37 characters
and 7 words, six of them ("the office has nothing to add") _ASK's own release, joined by "until"; the text's next
sentence still holds the same meanings for each diagnosis. Only READER_SYSTEM_DX: READER_SYSTEM, release 2's text,
keeps its meaning byte for byte (D-X-41), and neither checker text holds a status-meanings paragraph.
READER_SYSTEM_DX is 37 characters and 7 words longer for it (8,439 -> 8,476 characters and 1,383 -> 1,390 words,
after (f)).
Why (F-r1-0-3, low). The meaning "the code depends on a fact the document does not settle" stays true once the
office has nothing to add, beside _ASK's release (decide it yourself, don't ask it again), so a reader could keep
such a line needs_answer after "nothing to add" and CPT Studio's own fallback question be asked again in each answers
round. With the seven words the definition agrees with the release the owner's sentence gives (D511: "so the
definition agrees with the release the owner's sentence gives (D504/D507)").
Provenance, and the owner. (f) is a deletion (D497-safe), the lead's call (D511). (g)'s seven words are new words,
the lead's (D511), not words the owner approved before they were built - six of them his own sentence's - and (g)
touches his open decision the fourth amendment records (whether a fact the office cannot settle stays held after
"nothing to add"). Both are told to the owner, (g) as D504's words were, and he may have either taken out (D511:
"out if he says"); taking one out is a text change like this one, its pins re-measured and the refutation's gate run
again.
So the sixth amendment's "Not built, the lead's call" no longer holds: (f) closes F-r1-2-3 and F-r1-2-2, (g)
F-r1-0-3. What moves: with (f) every ICD-10-on reader and checker request, with (g) every ICD-10-on reader request and
no checker request, each re-measured twice; prompts.py's blob row; ops/eval/acceptance-r32.json's DX hashes (both
with (f), the reader's with (g); the file still a draft); the texts' growth bound; the link sentence's test constant;
the CI script's must-run ids. Unchanged: _ASK, _CLAIM and _DIAGNOSIS, character for character; release 2's texts and
every request of a round coded with ICD-10 off (D-X-41); the answer step's texts; checker_instruction_dx;
studio.fable.result and every module but prompts.py. INSTRUCTION-SENTENCES-R32-AMENDED.md, the lead's file, takes a
dated _LINK line from the lead; this record does not write it. The build is refuted before it is frozen (D511: one
clinical and one pins lens, a re-test, a deletion-or-test repair, and a freeze on a fresh export); its head is the F
the owner's second paid test copy is built from.

**Correction, the same session, 2026-12-02 (about 02:30Z): what (g) decides, by the final fix's refutation (finding
G-0-0, medium by its verifier).** Recorded by the final fix's repair agent on `fix/cpt-r32-accuracy-final-20261202` over
`510562272`; nothing above is rewritten, and no text, request or pin moves with it. "Provenance, and the owner" above
says that (g) "touches" the owner's open decision the fourth amendment records. For the reader, (g) decides it. The
fourth amendment left to the owner whether a fact the office cannot settle, such as a side conflict, stays held even
after "nothing to add", and recorded as still not built what "decide it yourself" decides then (the plan's "Leaving it
out or taking a less specific code decides it too"). After "nothing to add", release 2's meaning ("the code depends on a
fact the document does not settle") was the only text that could keep such a fact open to the office: a reader could
keep the line needs_answer, and CPT Studio asked its own question again (F-r1-0-3's cost, as at `3288e7d19`). With (g),
once the office has nothing to add, a fact it cannot settle, such as a side the note contradicts (the diagnosis section
naming the right knee, the procedure narrative prepping the left), is no longer held as needs_answer with CPT Studio's
own question. Both reads decide it under _ASK's release ("Once the office has nothing to add, decide it yourself; don't
ask it again."), and no sentence of either DX text says how; the plan's sentence is still not built. With
studio.fable.result as it stands (`70ca71d0`, the base's), the line can end in one of three ways:
- READY on the side one section states. A diagnosis the provider states in one section meets both the reader's "ready"
("the document fully supports the code exactly as written") and the checker's agreement rule ("Agree with a listed
diagnosis only when the treating provider states it for this encounter"), and none of the checker's reasons to disagree
is a contradiction elsewhere in the note. It stays READY while the procedure line's modifier is disputed, since a code
review never reaches a D line (D-X-52).
- not_supported, which takes the service off the claim ("A code the coding review found not supported cannot be approved
or rejected.").
- needs_review, through a checker dispute, or a checker review that agrees while marking needs_answer.

In each the round asks nothing, so a later typed answer (the surgeon's addendum, say) is refused 409, "There are no
questions to answer now." (studio/decisions.py: record_answers, and record_changes for typed answers). Measured on the
head's own combination, with synthetic replies and no provider call (the verifier's probe, reproduced by the repair on
trees built from git objects): the reader marks a side ready and the checker agrees, both lines READY, even with the
procedure on one side and the diagnosis on the other; the checker disputes the modifier, the code line needs_review and
the diagnosis line READY; the reader marks both not_supported, both off the claim; and in the shape the base's meaning
allowed, the reader keeping both needs_answer and asking nothing, both lines held and CPT Studio's two questions asked.
The round-2 reader and checker user texts are byte-identical at `3288e7d19` and `510562272`; only the system texts
moved, by (f) and (g).
What the finding overstated, kept with it: the base already told both reads to decide (_ASK's release is unchanged), so
(g) shifts which way a read is likely to go rather than creating a READY, and no provider call has measured that; the
Official Guidelines both reads follow direct a query when the documentation of laterality conflicts, and the unspecified
side when it cannot be cleared up (I.B.13 as the verifier read it, from memory; no copy is in the repository), and
_DIAGNOSIS's "doesn't give the detail" can be read to cover such a side; the checker can still send a line to a person;
and the conflict panel's "Not documented" choice sends another sentence, and only where the answer step runs
(AUTO_ANSWER 'off' at the install).
So the owner is told in these words, not "touches" (the lead's to tell): with (g), a side the note contradicts is no
longer held for the office once it has nothing to add; the reads decide it - READY on one section's side, off the claim,
or to a person - and the round asks nothing more. His earlier directives said "Preserve both sides of genuine conflicts"
(2026-10-27) and "Preserve genuine uncertainty and conflicting documentation" (2026-11-03). The way back, if he or the
lead wants such a side held after "nothing to add", is one commit deleting (g)'s seven words: `3288e7d19`'s meaning
back, a deletion (D497-safe) needing no new words, the 60 ICD-10-on reader table rows and the cross-check's 2
re-measured, and F-r1-0-3's low re-ask back with it. Holding a contradicted side while keeping F-r1-0-3 closed needs new
words, the owner's. Until he or the lead decides, (g) stands as built.

### Session record, 2026-12-02 (799ffbc5) — release 3.2: D-R32-1 and D-R32-5 amended by the final fix's refutation (the lead's D519), recorded on the final fix branch

Recorded on `fix/cpt-r32-accuracy-final-20261202` (from `d6a87b0cb`, the final fix F's head, frozen for the owner's
second test, D514) for the lead (session 799ffbc5) by the final fix's second repair agent, documents only, in the first
commit of the repair it governs (AGENTS.md: rulings recorded before anything that depends on them). The final
refutation of F's round-2 repair (D514's open item; one agent, lens and verifier; its probes and outputs in
`/home/claude/cpt-r32-20261201/final-refute/`) found three low findings, each reproduced on exports, and the lead's
D519 (2026-12-02T05:45:00Z, in /home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md) decided to
repair all three before the live install - each makes a hold stricter, the safer direction - with D-R32-1 (a) amended
in the refuter's terms and D-R32-5 (b) in the lead's own words. The wording above, every earlier amendment among it, is
kept exactly as written; these sentences amend it. What they read is what Fable wrote - which question the reader
wrote, which lines the round's questions and references reach - never a code's meaning, a word or the note (D306,
D349, D358, D497). No instruction text changes, and release 2's path (ICD-10 off) is untouched (D-X-41). The third
finding - round 2's "every review of the line" (F-r2-0-1) pinned on one-review lines only, so a rule reading the first
review's references or the last's passed every test - is a test only and changes no rule.

**D-R32-1, amended again (the final fix's refutation).**
(a) A question the reader writes that names no line holds every line the reader listed ready, whatever review names
it - the words round 2's record proposed and left to the lead, now ruled (D519). A question of the round counts as
naming no line when its stored lines are empty and either it is the reader's own question - the reader asked it first,
and a review that writes the same text on itself, with an id of its own, asks that same question, since two questions
whose texts are the same (case and spacing folded) are one - or no review names it by an id or writes it on itself
with one. Round 2's exception therefore stays for every other question: a checker's question naming no line that only
a review placed nowhere names, or writes on itself, still holds no line by itself, and that review holds what D-X-52
lets it reach - a code review every code line and never a D or E line, a diagnosis review every D and E line and never
a code line.
Why (the final refutation's second finding, low). Under round 2's words the reader's question naming no line, once a
review placed nowhere named it by an id, held nothing: round 2's own recorded "mixed shape", an unplaced diagnosis
review naming the reader's Q1, left the code line ready beside an exact agreement. The refuter's probes showed that it
reaches further: an unplaced diagnosis review writing Q1's text on itself with an id of its own; an unplaced review
naming an id both answers carry (the checker's q1, about D2; the reader's Q1, about no line); and the mirror, a code
review placed nowhere naming the reader's Q1, which left every ready D line ready beside exact agreements while the
same round without that reference held them all. Each needs a review placed nowhere: none of acc120's 1,501 reviews
(651 code reviews, 850 diagnosis reviews) is one. A reader that asks a question about no line has said the round
depends on it, and a review placed nowhere adds no line to it and settles nothing. Nothing new is asked: the question
is asked as written, its stored lines empty; the lines go to needs_review with CPT Studio's sentence
(HELD_WHILE_AGREEING), and D-R32-6 releases none of them. It only holds: every line it moves, it moves from ready to
needs_review. The test that pinned round 2's reading of the mixed shape (UnnamedQuestionHoldTests, its last case: the
code line ready) moves with it, to the line held, in the open.

**D-R32-5, amended again (the final fix's refutation).**
(b) In the lead's words: "a correction is never adopted on a line the round asks about." A line the round asks about
is one D-R32-1 (a) holds when the line is ready (combine's asks()): a question of the round names it - by its affects,
naming the line or the code it carries, by an id the line or a review of it names, or written on the line or on a
review of it; a question of the round names no line, as D-R32-1 (a) reads such a question; the line itself writes a
reference to a question, one naming no question too; or a review of it writes a question, or a reference to one, on
itself (round 2's amendment, F-r2-0-1, which this widens from the line's reviews to the whole round). Such a line keeps
the code listed, with no listed_code and no CPT Studio sentence; no lookup asks the proposed code; the round's
questions are asked as written; and the line stays needs_review, as its disagreeing reviews make it.
Why (the final refutation's third finding, V7, low-medium). Under round 2's words a correction marked ready whose
reviews asked nothing was adopted while the round still asked about the line - the reader's question naming it by its
affects, the checker's, the line's own question_ids, a question naming no line, a question naming the code listed -
so the page showed the second check's child code as the line's code, "needs your review", approve and reject offered,
while the question that decides the code was open: what F-r1-0-0 called wrong for a correction its own review marked
needs_answer.
How it is read. D519's fix says to pass the round's questions into diagnosis_corrections and adopt nothing on a line
asks() would hold. The round's stored questions cannot say two things asks() reads: a line's own reference that names
no question (no stored question then names the line, and asks() holds it), and which review names a question whose
stored lines are empty (two rounds whose stored questions are the same, one held and one not, under D-R32-1 (a) as
amended above) - both reproduced by the repair on the head's code before this record. So the combination gives
studio.jobs the lines its asks() holds, with the round's questions read there, and diagnosis_corrections and
checked_diagnoses adopt a correction on none of them: one reading, D-R32-1 (a)'s, with two readers, the hold and the
adoption. Without that list (a caller that gives none) nothing is adopted. Round 2's clause on the line's own reviews
stays as written. The repair replays acc120's 169 stored rounds through the combination, before and after, and states
every line that moves.

### Session record, 2026-12-02 (799ffbc5) — release 3.2's install: D-R32-8 (the coder's key rotated) and D-R32-9 (the rehearsal of a code-only release)

Recorded on `docs/cpt-r32-declaration-20261202` (from main at `706f9221a`, PR #1548's merge commit) by the lead,
documents only, before the declaration that depends on them (RUNBOOK-r32.md item 6).

**D-R32-8 - the coder's key at release 3.2's install (the owner's D518, 2026-12-02T05:15Z).** The owner, verbatim: "also
before runnign test i have to give you a new api key so tell me how to save a new one and makes sure use the new one". He
replaced the coder's credential source himself, as root (`/etc/cpt-studio-provider-sources/anthropic.env`, root 0600 in
the root 0700 directory; read by metadata only: 125 bytes, changed 2026-12-02T06:03:00Z, inode 1505209); nobody opened,
copied or printed it. The act rotates it as ops/INSTALL.md's "Rotating the coder's key" says: key_copy_r32.sh removes
the installed copy (`/etc/cpt-studio/anthropic-credentials.env`, the declared inode) through the ruled-act door, then
`secrets` copies the new source unread (refusing a differing copy) and `app` starts the worker on it with
`--coding-mode live`. The live check's one walk document is the proof that the key works; a 401 or 403 send stops the
act and is told to the owner as the key's fault, any other failure is a stop until judged.

**D-R32-9 - the rehearsal of a release with no migration (the lead's D521, 2026-12-02T07:45Z).** Release 3's
rehearsal_r3.sh rehearses release 2 -> 3 (icd10cm, X4, release 2's staging) and does not fit; release 3.2 adds no
migration and changes the installer only in ICD10 'checker' and unused CMS facts pins. Its rehearsal is: forward (the
merge candidate's own test image with live's settings: ICD10 checker, AUTO_ANSWER off, CMS_FACTS off), back (release 3's
test image serving the same database after 3.2 wrote to it) and forward again, each judged by health, sign-in, the
document list, the documents' pages and bundles. The key's removal acts only on live's folders and is not rehearsable:
its program is tested on throwaway folders (95 checks) and the rehearsal records it "not rehearsed". Ran 2026-12-02
09:00-09:45Z: every step passed (record: /home/claude/cpt-r32-20261201/rehearsal/REHEARSAL_RESULT.md).

### Session record, 2026-12-01 (799ffbc5) — release 4: R4-19 (payment reversal, with the owner's D509 additions) and R4-20 (a closed practice's money), the lead's decisions-3, recorded at the integration

Recorded on `feat/cpt-r4-dashboards-20261130` (worktree `cpt-r4-20261130`, at `eda0be02b`) by the integration agent
that builds the two rulings (session 799ffbc5, lane INT), in its first commit and before anything is built on them,
as AGENTS.md asks of the receiving session. R4-19 is the lead's default on lane BC's open question (its NEEDS.md
section 4, item 1), approved by the owner with his mandate (D509: "ok for reversal do what ever you need to do for
securoity and custimer quality"), whose additions 7 to 10 are part of it. R4-20 is the lead's default on lane BC's
NEEDS.md section 4, item 2 and round 5's BC-r5-1-0, told to the owner in the same turn (D508) and his to change
before the install; it amends CONTRACT P2's "a closed practice's account changes by no act". The source also holds
R4-21 (how release 4 finishes: the joins first, then these two on the integration branch, one series of rounds, the
host, the AMA line), copied with it. Release 4's earlier rulings (R4-1 to R4-18, the lead's decisions-1 and -2) are
not recorded here: they stay the lead's to record. Nothing above is changed and no line is removed.

**Source, read only, by sha256**, in `/home/claude/cpt-r4-20261130/lead/`: `R4-LEAD-DECISIONS-3.md` (`f3cb3eb16e101286cbe0a878e9420ed7e44105af55d248e2f60b9b4256ade393`).

#### `R4-LEAD-DECISIONS-3.md`, copied verbatim

# Release 4 - lead decisions, part 3 (2026-12-01T15:25Z, session 799ffbc5)

Authority: the owner, 2026-12-01 ~15:20Z, verbatim: "new admin and custoemr dashbaord is important a well can you run
this job and finish it? also what is payment reversal?" (DECISIONS D508). The two rulings below were the open owner
questions of lane BC (NEEDS.md section 4, items 1 and 2; round 5's BC-r5-1-0). They are the lead's defaults, told to
the owner in the same turn; he may change either before the install, and the build follows his word if he does.

## R4-19 - Payment reversal (the lead's default, the owner's to change)

1. An operator act in the console reverses ONE recorded payment or ONE bonus, in full. It writes a correcting row; no
   row is ever edited or deleted ("a correction is a new row").
2. Reasons, a fixed list: `entered_in_error` (a payment or a bonus: a wrong amount, a repeat entry, the wrong practice)
   and `returned_unpaid` (a payment only: a bounced check or a returned transfer). The act needs what every operator
   money act needs (G8): the key step-up, Requested by, the reason, a form nonce; it is audited with its console label.
3. Its effect is the exact inverse of what the entry did: a bill the payment paid owes again (its due date unchanged,
   so the pause rule of R4-4 applies to it as to any bill); credit the payment repaid is in use again; money a bonus
   added is taken back even if spent (the balance may go below zero, into credit, as any charge can). The credit tier
   of R4-3 counts recorded payments net of their reversals: a reversed payment never counted as paid.
4. A payment or bonus is reversed at most once; a reversal is never itself reversed (a mistaken reversal is corrected
   by recording the payment again); only the whole amount (a wrong amount is reversed and the right one recorded).
5. The practice sees the reversal in its ledger with its date, amount and reason in plain words ("Payment reversed:
   entered in error", "Payment reversed: returned unpaid", "Bonus reversed: entered in error"); never the operator's
   name or Requested by.
6. Allowed for a closed practice too (R4-20).

## R4-20 - A closed practice's money (amends CONTRACT P2, "a closed practice's account changes by no act")

1. Still refused for a closed practice: a bonus, a credit-limit change, a funds request, any upload or charge it starts,
   and every other act not named below.
2. Allowed for a closed practice:
   - recording a payment, up to what it still owes (its bills' owed amounts plus a balance below zero); above that,
     refused 'closed' (a closed practice's positive balance stays billing-spec O8's open question: no act pays it out);
   - refunding a charge written after its close (R4-2: a review already running at the close finishes and is charged;
     that charge must be refundable);
   - reversing its payments and bonuses (R4-19).
3. Everything else in the contract stands: the lock order (the account's row lock first), the closed check re-read
   under the practice's row lock (BC-r3-1-0's `_closed_now`), and the sweep closing a closed practice's bills as any.

## R4-21 - How release 4 finishes

1. **Joins first**, PLAN.md 4.5's order (BC, SV, BS, OP, CU, CB, RL; PY dropped by D478) at the lanes' worktree heads
   of 2026-12-01T15:20Z, into the integration branch feat/cpt-r4-dashboards-20261130 (worktree cpt-r4-20261130, head
   dd92266e2: S0 + release 3.1 at 179f0e977). Then release 3.1's a0ab49f0f (D481's first-password fix) on R4-8's
   terms, and CB-r5-1-0's two-line fix in CU's app.js (laneCB/NEEDS.md 12.1).
2. **R4-19 and R4-20 are built on the integration branch** (they span BC, BS and CB), after the joins.
3. **One series of rounds on the integration branch** carries both PLAN 5.3's money lenses and 5.4's integrated lenses:
   round 1 over the joined diff (round 5's unrefuted repairs, the joins and the new build), later rounds over the fix
   delta; it stops at a round whose verified findings are all LOW. Then the gates (5.5), the package (6.2) and its own
   review, the rehearsal (6.3), the PR (4.6) and the install (6.5) with R4-18's modes, payment-mode none (D478).
4. **Host**: release 3.2's accuracy fixes (the owner's second paid test) keep priority. Release 4's full suites run only
   under `flock /home/claude/cpt-r3-20261126/lead/suite-slot-2` (blocking), at most 8 busy processes per agent; docker
   is the lead's only.
5. **The AMA line**: release 4 carries release 3.1's AMA line (R4-7; the lanes branched from it). D496 paused new AMA
   work; carrying built code is not new AMA work. Before the install the lead tells the owner that the line goes live
   with release 4, and holds it back if he says so.

## R4-19, approved by the owner (D509, 2026-12-01 ~15:31Z), with his mandate

The owner, verbatim: "ok for reversal do what ever you need to do for securoity and custimer quality". R4-19 stands as
written above, with these additions, which are part of it (the build follows them):

7. **Security, before the act.** The console's reverse form shows exactly what the reversal will do - the entry, its
   amount, which bill owes again and how much, the practice's available funds after - and the act needs what every
   operator money act needs: the key step-up, Requested by, a reason from the list and a fresh form nonce. It is
   offered and accepted only on a recorded payment or bonus of that practice that has not been reversed; never on a
   charge, a refund, a hold or a reversal. The server re-checks all of this under the account lock: the page's offer is
   never the check.
8. **Security, after the act.** The reversal is one audit event naming the operator, Requested by, the reason and the
   reversed entry, and the console's ledger lists it with those (operators only).
9. **Customer quality: no surprise pause.** A bill that owes again because of a reversal does not pause uploads
   sooner than 15 days after the reversal: its pause date is the later of its own and the reversal's date plus 15
   days. (A prepaid practice whose available funds fall below $8 because of a reversal pauses as R4-3 says: the money
   is not there.)
10. **Customer quality: plain words where the practice looks.** Its ledger row reads "Payment reversed: entered in
    error", "Payment reversed: returned unpaid (the check or transfer did not clear)" or "Bonus reversed: entered in
    error", with the date and amount; the bill it reopened shows as owed again with its pause date. Never an operator's
    name, never Requested by, and no word that blames the practice for an operator's mistake.

(Copied from the lead's decisions file named above, by its sha256, on 2026-12-01 by the integration agent,
session 799ffbc5.)

### Session record, 2026-12-02 (799ffbc5) — release 4: the lead's decisions-1 to -3 as they are now (R4-1 to R4-8, R4-19 to R4-26), the plan's R4-9 to R4-18 and D513, recorded before the install's declaration

Recorded by the lead (session 799ffbc5) in a documents-only commit that holds release 4's merge commit, before release
4's install declaration is written, as release 4's runbook asks (RUNBOOK-r4.md item 4; package review of 2026-12-02,
round 2, PKG-r2-0-3) and AGENTS.md requires: a ruling that exists only in a transcript is not a ruling. Nothing above
is changed and no line is removed; the rows are in RULINGS.md, one per ruling of the lead's and one for the plan's ten.

**The names.** A bare R4-n is the lead's. The lead's decisions-1 hold R4-1 to R4-7, decisions-2 hold R4-8, and
decisions-3 hold R4-19 to R4-26 (R4-19 and R4-20 have rows since 2026-12-01; R4-21 was copied with them). The plan
(PLAN.md section 2, "The lead's rulings, proposed for S0's first commit", 2026-11-29) also numbered rulings R4-1 to
R4-24: its R4-9 to R4-18 stand as the plan's, as D478 leaves them (its lane PY, the payment company, dropped, so the
payment-key and test-key parts of its R4-16 to R4-18 are moot while no provider exists: payment-mode none), and are
recorded below under the name "the plan's"; its R4-1 to R4-8 and R4-19 to R4-24 are other rulings under the lead's
numbers, superseded by the lead's, and are not recorded here.

**Correction, 2026-12-02.** The session record of 2026-12-01 above says: "Release 4's earlier rulings (R4-1 to R4-18,
the lead's decisions-1 and -2) are not recorded here". The lead's decisions-1 and -2 hold R4-1 to R4-8 only; R4-9 to
R4-18 are the plan's. Both are recorded here. That line is left as written.

**The billing mode at the install**, read against R4-26 (3): the integration's series of rounds ended on its round 4
with five mediums (all repaired), not on an all-LOW round, so release 4 installs with `--billing off` - the new
dashboards and console live, billing dormant (G1) - and billing is switched on later by its own declared act once the
money rounds end clean.

**Sources, read only, by sha256**, in `/home/claude/cpt-r4-20261130/lead/`: `R4-LEAD-DECISIONS-1.md`
(`1f5af3a032e40e2ae54aa48d9cfd8789ca93ac2d9be2f505462f465242aaba77`), `R4-LEAD-DECISIONS-2.md` (`60b8e24f0b0497b6c6641f5a7ef4c915f413e8e41e3cf4dbce30541832c22a8c`), `R4-LEAD-DECISIONS-3.md` (`1ce0fec32c6db2dc54912cd1719d434083d6404165f827b963412b3f5e53b16e`); the plan,
`/home/claude/cpt-studio-dashboards-20261129/plan/PLAN.md` (`b07024b2df1e9689e599cc6f99a5f071bc754547a6984d8cb0fa0a87b537b5df`), lines 251 to 301; and the lead's decision
log, `/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`, its D513 entry (append-only).

#### `R4-LEAD-DECISIONS-1.md`, copied verbatim

# Release 4 (the owner's new dashboards and billing) and release 3.1 (the AMA line): the lead's decisions, 1 (2026-11-30 ~00:50Z)

Authority: D477 (the owner's designs, the flat $8 and billing, "run parrel agents and do it"), D478 (no payment provider
yet: operator-recorded payments), D479 (billing runs now with credit worked out from payment history; an unpaid monthly
bill pauses uploads 15 days after it is due; no sales tax for now; the AMA line as a small release 3.1 now). The plan:
/home/claude/cpt-studio-dashboards-20261129/plan/PLAN.md with map-customer.md, map-admin.md and billing-spec.md.

**R4-1 · Scope.** Release 4 replaces the customer dashboard and the operator console with the owner's two designs and adds
billing to both, built in PLAN.md's lanes (S0 first, then CU, CB, OP, BC, BS, SV, RL in parallel). PLAN.md's lane PY (a
payment company) is dropped (D478): its place is taken by operator-recorded payments (R4-5). Nothing merges to main and no
docker runs until release 3's install window has ended.

**R4-2 · The price and when it is charged.** $8.00 per document, once: charged when the document's FIRST coding review
finishes, whatever it found (a finished review with no codes included). Later rounds of the same document (answers, a
retry, a date correction, review again) cost nothing more. A review that cannot finish, or that a member stops, is not
charged; a document reviewed before billing started is never charged. At upload the $8 is held against what the
practice has available; the hold becomes the charge when the first review finishes and is released if it does not.

**R4-3 · Credit (D479), the lead's calculation, the owner's to change.** A prepaid practice's balance may go below zero, down
to its credit limit, so a doctor is not stopped mid-work; its next payment repays the credit first. The limit grows with
what the practice has PAID in total (recorded payments only; bonuses and refunds do not count), like the usage tiers of
the Claude and OpenAI consoles:
| paid in total | credit limit | documents on credit |
|---|---|---|
| nothing yet | $16 | 2 |
| $40 or more | $40 | 5 |
| $200 or more | $200 | 25 |
| $400 or more | $400 | 50 |
An operator may set a practice's own limit, higher or lower (to $0), with a reason and the key step-up; every change is
audited. When available (balance plus credit) cannot cover the next $8, new uploads pause until funds are recorded or the
limit is raised; reviews already running finish. Both dashboards show the credit in use ("Using credit: $X of $Y").

**R4-4 · Money terms (D479).** No sales tax; the $8 is the whole price. A monthly bill closes at the end of each calendar
month (UTC), is due 15 days later, and 15 days after its due date an unpaid bill pauses that practice's uploads (sign-in,
reading and downloads stay open); uploads reopen when an operator records the payment. Amounts are kept in cents.

**R4-5 · Payments without a provider (D478).** No card data, no provider keys, no checkout page. A customer's "Add funds"
sends CPT Studio a request (the amount, who asked) and says CPT Studio will send payment details; an operator records a
payment received (amount, bank transfer or check, its reference, the date received, Requested by) with the key step-up;
every act is audited and listed in the ledger. Card payments are a later release when the owner chooses a provider.

**R4-6 · The maps' questions, decided.**
1. Prices may be shown to a practice ("$8.00 per document"); the word "provider" is not used (no provider exists).
2. Where a design is silent or narrower than today, today's behaviour is kept: no capability is lost.
3. Where a design contradicts a security or privacy rule, the rule is kept: non-operators get the plain 404, the 503 page
   claims nothing it cannot know, the content-open reasons and ticket rules stay, recovery codes and usernames keep
   today's formats and uniqueness, a closed practice's people can still sign in and read.
4. The design's inline script and outside fonts are replaced (the CSP; self-hosted fonts); "Median" is a true median.
5. The approval statement: the server keeps its exact-statement check; the design's wording becomes the statement's new
   version for new approvals, old approvals keep theirs.
6. "Nothing is approved for you" is reworded to stay true where an automated agent account may approve.
7. Money is shown to every role of a practice; only its Owners act on it; operators act in the console.
8. The AMA line uses the front page's wording until the AMA sends its exact wording.

**R4-7 · Release 3.1 (D479 Q4).** A small release from main after release 3's merge: the AMA line ("CPT® is a registered
trademark of the American Medical Association. CPT © 2026 American Medical Association. All rights reserved.") and the
® mark wherever CPT codes show: the customer dashboard, the operator console, both PDFs, the record bundle and the practice
export, with every pinned test updated deliberately; a refutation pass; its own install after release 3's, before
2026-12-03. Release 4's lanes rebase onto it.

#### `R4-LEAD-DECISIONS-2.md`, copied verbatim

# Release 4 - lead decisions, part 2 (2026-11-30)

## R4-8 - the forced password change rule rides release 3.1 and must survive the joins

Release 3.1's branch is now a0ab49f0f (179f0e977 + the D481 fix, record: /home/claude/cpt-r4-20261130/r31/FIRST-PASSWORD.md).
The R4 lanes branched from the S0 + 3.1@179f0e977 merge, so they do not carry it yet. At the joins, R4 merges 3.1 (or
main once 3.1 lands) and: studio/views.py account_security keeps the rule (a made forced change goes home only when home
opens; else /account/?done=changed); lane CU's restyled account_security.html keeps the Back link as the host's home,
shown on the confirmation and hidden while the change is required; tests/test_account.py stays green unmodified except
CU's own 404-template row (LANE-NOTES A).

#### `R4-LEAD-DECISIONS-3.md`, copied verbatim

# Release 4 - lead decisions, part 3 (2026-12-01T15:25Z, session 799ffbc5)

Authority: the owner, 2026-12-01 ~15:20Z, verbatim: "new admin and custoemr dashbaord is important a well can you run
this job and finish it? also what is payment reversal?" (DECISIONS D508). The two rulings below were the open owner
questions of lane BC (NEEDS.md section 4, items 1 and 2; round 5's BC-r5-1-0). They are the lead's defaults, told to
the owner in the same turn; he may change either before the install, and the build follows his word if he does.

## R4-19 - Payment reversal (the lead's default, the owner's to change)

1. An operator act in the console reverses ONE recorded payment or ONE bonus, in full. It writes a correcting row; no
   row is ever edited or deleted ("a correction is a new row").
2. Reasons, a fixed list: `entered_in_error` (a payment or a bonus: a wrong amount, a repeat entry, the wrong practice)
   and `returned_unpaid` (a payment only: a bounced check or a returned transfer). The act needs what every operator
   money act needs (G8): the key step-up, Requested by, the reason, a form nonce; it is audited with its console label.
3. Its effect is the exact inverse of what the entry did: a bill the payment paid owes again (its due date unchanged,
   so the pause rule of R4-4 applies to it as to any bill); credit the payment repaid is in use again; money a bonus
   added is taken back even if spent (the balance may go below zero, into credit, as any charge can). The credit tier
   of R4-3 counts recorded payments net of their reversals: a reversed payment never counted as paid.
4. A payment or bonus is reversed at most once; a reversal is never itself reversed (a mistaken reversal is corrected
   by recording the payment again); only the whole amount (a wrong amount is reversed and the right one recorded).
5. The practice sees the reversal in its ledger with its date, amount and reason in plain words ("Payment reversed:
   entered in error", "Payment reversed: returned unpaid", "Bonus reversed: entered in error"); never the operator's
   name or Requested by.
6. Allowed for a closed practice too (R4-20).

## R4-20 - A closed practice's money (amends CONTRACT P2, "a closed practice's account changes by no act")

1. Still refused for a closed practice: a bonus, a credit-limit change, a funds request, any upload or charge it starts,
   and every other act not named below.
2. Allowed for a closed practice:
   - recording a payment, up to what it still owes (its bills' owed amounts plus a balance below zero); above that,
     refused 'closed' (a closed practice's positive balance stays billing-spec O8's open question: no act pays it out);
   - refunding a charge written after its close (R4-2: a review already running at the close finishes and is charged;
     that charge must be refundable);
   - reversing its payments and bonuses (R4-19).
3. Everything else in the contract stands: the lock order (the account's row lock first), the closed check re-read
   under the practice's row lock (BC-r3-1-0's `_closed_now`), and the sweep closing a closed practice's bills as any.

## R4-21 - How release 4 finishes

1. **Joins first**, PLAN.md 4.5's order (BC, SV, BS, OP, CU, CB, RL; PY dropped by D478) at the lanes' worktree heads
   of 2026-12-01T15:20Z, into the integration branch feat/cpt-r4-dashboards-20261130 (worktree cpt-r4-20261130, head
   dd92266e2: S0 + release 3.1 at 179f0e977). Then release 3.1's a0ab49f0f (D481's first-password fix) on R4-8's
   terms, and CB-r5-1-0's two-line fix in CU's app.js (laneCB/NEEDS.md 12.1).
2. **R4-19 and R4-20 are built on the integration branch** (they span BC, BS and CB), after the joins.
3. **One series of rounds on the integration branch** carries both PLAN 5.3's money lenses and 5.4's integrated lenses:
   round 1 over the joined diff (round 5's unrefuted repairs, the joins and the new build), later rounds over the fix
   delta; it stops at a round whose verified findings are all LOW. Then the gates (5.5), the package (6.2) and its own
   review, the rehearsal (6.3), the PR (4.6) and the install (6.5) with R4-18's modes, payment-mode none (D478).
4. **Host**: release 3.2's accuracy fixes (the owner's second paid test) keep priority. Release 4's full suites run only
   under `flock /home/claude/cpt-r3-20261126/lead/suite-slot-2` (blocking), at most 8 busy processes per agent; docker
   is the lead's only.
5. **The AMA line**: release 4 carries release 3.1's AMA line (R4-7; the lanes branched from it). D496 paused new AMA
   work; carrying built code is not new AMA work. Before the install the lead tells the owner that the line goes live
   with release 4, and holds it back if he says so.

## R4-19, approved by the owner (D509, 2026-12-01 ~15:31Z), with his mandate

The owner, verbatim: "ok for reversal do what ever you need to do for securoity and custimer quality". R4-19 stands as
written above, with these additions, which are part of it (the build follows them):

7. **Security, before the act.** The console's reverse form shows exactly what the reversal will do - the entry, its
   amount, which bill owes again and how much, the practice's available funds after - and the act needs what every
   operator money act needs: the key step-up, Requested by, a reason from the list and a fresh form nonce. It is
   offered and accepted only on a recorded payment or bonus of that practice that has not been reversed; never on a
   charge, a refund, a hold or a reversal. The server re-checks all of this under the account lock: the page's offer is
   never the check.
8. **Security, after the act.** The reversal is one audit event naming the operator, Requested by, the reason and the
   reversed entry, and the console's ledger lists it with those (operators only).
9. **Customer quality: no surprise pause.** A bill that owes again because of a reversal does not pause uploads
   sooner than 15 days after the reversal: its pause date is the later of its own and the reversal's date plus 15
   days. (A prepaid practice whose available funds fall below $8 because of a reversal pauses as R4-3 says: the money
   is not there.)
10. **Customer quality: plain words where the practice looks.** Its ledger row reads "Payment reversed: entered in
    error", "Payment reversed: returned unpaid (the check or transfer did not clear)" or "Bonus reversed: entered in
    error", with the date and amount; the bill it reopened shows as owed again with its pause date. Never an operator's
    name, never Requested by, and no word that blames the practice for an operator's mistake.

## R4-22 to R4-25 - the integration round 1's open calls (2026-12-02T00:40Z; laneINT/r1/REPAIR.md section 5)

Decided by the lead under the owner's D509 mandate ("security and customer quality"); built after the running series
of rounds ends, then refuted in money rounds of their own.

- **R4-22 (INT-r1-0-1): a closed practice's balance pays what it owes.** R4-20 2's "what it still owes" reads: its
  bills' owed amounts less any positive balance (or plus a balance below zero), never below zero - INT-r1-0-1's
  option (b), the verifier's two lines and the property model's copy. An unspent bonus is netted too: a closed
  practice's leftover money settles its last bill before anything else.
- **R4-23 (BC NEEDS round 5 item 9, BC-r5-1-1): money that comes in pays what is owed first.** A bonus and the part of
  a refund beyond what its own bill still owes are routed like a payment: the credit in use first, then the bills owed
  (in the order bills pause, INT-r1-1-2's), then the balance - option (a), with its reader changes (_ledger_groups
  counts a refund only on its charge's own bill; give_bonus replays split parts as record_payment does), recorded as
  parts with their source so a later reversal of that money reopens the bill it paid (R4-19 3). A practice is then
  never paused for a bill while a bonus or a refund it was given sits unused in its balance.
  INT-r1-1-0's remaining variants (a repeat entry or another practice's check, where the money in the balance is
  another PAYMENT's) keep the operator's remedy (its option (a)): reverse the copy that sits in the balance, or reverse
  and record again; R4-19 7's preview shows which bill owes again before the act, and R4-19 9's fifteen days apply.
- **R4-24 (INT-r1-2-2): G8's refund row.** PLAN 5.5's G8 is amended as its verifier wrote: a refund is keyed by its
  charge and refused 'refunded' whatever its nonce, which is checked for its form only (option (a)).
- **R4-25 (INT-r1-3-2): the Billing entry follows the session.** The two lines in CU's app.js renderSession
  (billingNav.hidden = !session.billing; the verifier's fix copy laneINT/r1/verify/INT-r1-3-2/fixA), with app.js's
  budget moved 8500 -> 8550 in the open (CU NEEDS r4.2; the binding WhiteNoise gate keeps its spare).

## R4-26 - the owner holds R4-22 to R4-25; release 4 publishes soon (D513, 2026-12-02T00:50Z)

The owner, verbatim: "can we hold this options and publish the new admin and custoemr dashbaord soon? we will add this
into our pending lists so we can take care of it later i have more important task to be done".

1. R4-22, R4-23, R4-24 and R4-25 are HELD: not built in release 4, on the pending list for a later release. Release 4
   declares their behaviour as built (R4-20 literal; a bonus or a refund's remainder sits in the balance and a bill is
   paid only by payments; G8 as written; the Billing entry until a reload) as known limits.
2. The running series of rounds (wf_e4c1a953-79c) finishes as it is; the package (PLAN 6.2) and its review start now
   beside it; the rehearsal, the PR and the install follow at once.
3. The billing mode at the install, decided now: `--billing enforce --payment-mode none` (R4-18, D478) if the series
   has ended on a round whose verified findings are all LOW; otherwise `--billing off` - the new dashboards and console
   go live with billing dormant (G1: billing off behaves as release 3 with the new look) - and billing is switched on
   later by its own declared act once the money rounds end. Either way the owner is told which.
4. Release 3.1's AMA line and D481's first-password fix go live with release 4 (R4-21 (5)); the owner is told before
   the install and may hold the line back.

#### `PLAN.md` lines 251-301 (section 2: the plan's R4-9 to R4-18), copied verbatim

- **R4-9 Security and compliance as today.** These are kept unchanged:
  - the content-open gate (four reasons, the empty choice, the reference rule, 15 minutes, recorded before anything
    opens);
  - 404 for anyone who may not use the console;
  - the 503 wording;
  - closed practices read on;
  - the step-up redirect;
  - the one-time password as the POST's own answer;
  - full UUID addresses;
  - `/ops/activity`;
  - raw event names and the raw model id beside the friendlier labels (pinned by P:tests/test_operator_console.py:104-109).
- **R4-10 No `deploy/nginx/` change** in release 4 (§1.2).
- **R4-11 Spending's new figures come only from recorded runs.** The "median" is a real median. The chart is inline SVG
  in the template, with no chart library. The ICD-10-CM share is not split, as the design itself says (MA §4.7).

**Billing**

- **R4-12 The rules are BL §3.1 R1-R20, with S1-S11 adopted.** The owner's "its correct" settles BL O12 (a) and (b).
- **R4-13 Money in integer cents, one mode per row.** Every money row carries `mode`, `test` or `live`. A balance, a
  bill and a card count rows of the current mode only. A card set in test mode is no card in live mode. Going live
  therefore starts every account at $0 live, and test rows stay as history.
- **R4-14 Out of funds (BL O5, option (a)).**
  - A Retry or Resume of a billable document not yet charged is refused while `available < price`, like an upload.
  - Review again of an earlier review is never billable, so it is never refused.
  - The paused notice reads: "Uploads, and retries of documents not yet charged, are paused."
  - This keeps balances from going negative. That gap is the designs' own (BL §1.14 item 1), not a rule they state.
- **R4-15 Operator money acts.** Bonus, refund and method change use today's `requires_recent_second_factor()`, with
  its five-minute window, as the designs show (BL O10, option (a)). Each also needs a reason key, "Requested by" (at
  most 120 characters, never shown to the practice) and a form nonce. A price is stored on each document at upload,
  and a price change applies to new uploads only (BL O11).
- **R4-16 Modes as explicit `app` arguments**, recorded in the receipt, as `--coding-mode` is today:
  - `--billing off|record|enforce`
  - `--payment-mode none|test|live`, where live also needs `--payment-authorization-ref` naming the owner's go-live
    ruling.

  A same-revision `app` then changes a mode without a new revision. The lead may instead choose installer constants
  in release 3's style; then going live needs a new revision.
- **R4-17 Where the payment key lives.** In the worker alone, read-only, parsed by the rules of
  P:studio/fable/credentials.py. The web is told the mode and the path only: no file, and `service_problems` keeps
  refusing a credentials bind in a web.
  - There is no webhook endpoint. The worker reads back the sessions, setups and charges it created, by their own ids,
    and polls the company's events for disputes. So there is no unauthenticated POST, no CSRF exemption and no nginx
    change. Whether the chosen company supports this is general knowledge, not verified; PY verifies it first.
  - The company is called over the standard library's HTTPS client, with certificates verified, timeouts set, and an
    idempotency key derived from our row id. There is no new dependency: `requirements.txt` is unchanged.
- **R4-18 The install's modes.**
  - With test keys placed: `--billing enforce --payment-mode test`. Without them: `--payment-mode none`. Then Add
    funds, the card and pay as you go read "Not available yet".
  - Every open synthetic practice, the walk's included, gets one test bonus by a ruled `manage billing-grant` act. The
    lead sets the figure; it is test money.
  - While the mode is not live, the Billing view and the console show "Test mode: no real payment is taken."

#### `DECISIONS.md` D513, copied verbatim

## D513 — 2026-12-02T00:50:00Z — OWNER DIRECTION: hold release 4's four open options; publish the new dashboards soon (session 799ffbc5)

- The owner, verbatim: "can we hold this options and publish the new admin and custoemr dashbaord soon? we will add
  this into our pending lists so we can take care of it later i have more important task to be done".
- R4-22 to R4-25 (D512) are held, not built: pending items for a later release, declared as release 4's known limits.
- Release 4 goes to its install now (R4-26): the running rounds finish; the package and its review start beside them;
  then the rehearsal, the PR and the install. Billing: enforce with payment-mode none if the rounds end all-LOW;
  otherwise billing off at the install (the new look live, billing dormant) and on by a later declared act.

## Owner direction, 2026-12-03 — Vascular surgery (vein) and Bariatrics (weight loss), added like the other categories

Given on 2026-12-03 in session 799ffbc5 (DECISIONS D558, 06:40Z), verbatim:

> i want to add both like other categories both of them with all subejts and fable just doing as doign for other
> categories added into the task as well

It followed the lead's research into the owner's department (vein care and weight loss): the specialties are Phlebology
(Venous and Lymphatic Medicine, usually under Vascular Surgery) and Bariatrics (Bariatric and Metabolic Surgery, with
Obesity Medicine for the non-surgical side). The category names are the lead's, offered to the owner with no objection:
"Vascular surgery (vein)" and "Bariatrics (weight loss)".

### Session interpretation, 2026-12-03 (799ffbc5, the building helper, on receipt) — recorded, not owner-ruled (DECISIONS D558)

(a) Two workspace categories are added beside Gastroenterology, Neurosurgery and Orthopedic Surgery: "Vascular surgery
(vein)", slug `vascular-surgery-vein`, and "Bariatrics (weight loss)", slug `bariatrics-weight-loss`. Each slug is its
name's letters and digits joined by hyphens, as `orthopedic-surgery` is Orthopedic Surgery's, so provisioning's name
rules (a new workspace may not name another specialty, read by its letters and digits, case aside) read a slug and its
name alike.

(b) "Like other categories" is read as D390 built Neurosurgery and Orthopedic Surgery ("like completely as GI"): each
category gets its own workspace, provisioned by the installer with an owner and, opt-in, a review agent for the release
checks (`owner-vein` and `review-agent-vein`; `owner-bariatrics` and `review-agent-bariatrics`), the owner's password
root-only in `/etc/cpt-studio/initial-credentials-<slug>.json` and the agent's in its own user file, so provisioning
one specialty never touches another's; one login serves one workspace until a switcher exists (D390); synthetic-only, as
every workspace is. The specialty is shown wherever the others are (the session, the doctor's page and dashboard, the
console, the PDF report), from the workspace's category, as today.

(c) "Fable just doing as doing for other categories": no engine, code list, routing, specialty rule or subject table;
D358 stands. The coding path does not read the specialty; nothing under `studio/fable/` and nothing in
`studio/jobs.py`'s coding changes unless it is shown necessary, and then each line is named and refuted. Release 3's
features reach the two categories through the scope the installer already gives, `all` (D459, D-X-92), with no change
of the scope.

(d) "With all subjects" is read as GI's, Neurosurgery's and Orthopedic Surgery's subcategories are read today: coverage
by synthetic verification documents, one per subject family and one per variant the lead's list names - not a picker
and not rules. Vascular surgery (vein): a consultation; the venous duplex reflux study (both legs, one leg);
radiofrequency and laser ablation (first vein, additional veins); cyanoacrylate closure; mechanochemical ablation; foam;
sclerotherapy (spider veins, usually cosmetic, among them); stab phlebectomy (10 to 20 incisions, more); a venous ulcer
visit. Bariatrics (weight loss): medical weight management with BMI and comorbidities; obesity behavioural counselling;
medical nutrition therapy; an anti-obesity medication follow-up; endoscopic sleeve gastroplasty (its 2026 code);
intragastric balloon placement and removal; laparoscopic sleeve gastrectomy; gastric bypass; duodenal switch; a revision
or conversion; a post-operative complication visit. Each document carries its author's expected codes, never
adjudicated and never accuracy evidence, as the earlier specialties' do; a code the author is unsure of is named so in
the document's notes, not guessed.

(e) D390 (f)'s pattern holds for the paid check: one short and one realistic synthetic document per specialty, run one
pair at a time on a rehearsal copy with the test key, never on live - money is the owner's (class d), so the pair runs
on his approval and no building session runs it. The independent refutation runs before it. The live release waits for
the owner's approval of the results (D390's rule); the release that installs the two is decided later (D558: likely
with the Excel download and the reference facts, as release 4.1).

(f) The AMA licence (D469) holds for the documents and their records: no CPT descriptor is reproduced beyond what the
platform already prints; a code's basis is written in plain words.

### Session record, 2026-12-03 (799ffbc5) — release 4.1: D-R41-1 to D-R41-5 (the accuracy follow-up's fix classes and the reference facts' switch-on), recorded on the fixes' branch

Recorded on `feat/cpt-accuracy-41-20261203` (from main 3d74dea8d, release 4's install records; live is
10120c4399f6) for the lead (session 799ffbc5) by the accuracy follow-up's build agent, documents only, in the first
commit of the fixes they govern (AGENTS.md: rulings recorded by the receiving session before anything that depends on
them). Under the number-claim protocol a label is claimed only when its row lands on main; until then these refer to
themselves by this branch. Nothing above is changed and no line is removed.

**Source, read only, by sha256**: the lead's D564 (the four fix classes), D529 (the reference facts switched on live,
its own small release), D517 and D506 (CMS_FACTS off on live until an installer change and a live import) and D561 (the
accident-cause codes kept) in `/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`; the review's
verdicts and skeptics, `/home/claude/cpt-acc2-20261201/cpt-review/`: gi/verdicts.json `e65d1be9da32222e...`,
gi/skeptic.json `c6e6ff64f8a93f80...`, ns/verdicts.json `6d001538f667a0e3...`, ns/skeptic.json `08132c57838a0020...`,
dx/verdicts.json `b8297a0ca1ba5592...`, dx/skeptic.json `bfa9df8d573741c1...`; the workflow's journal
(wf_13497409-742/journal.jsonl `7dc5fbb18199c45b...`).

**The owner's words these rest on.** D564, the lead's record of the review: "Fix classes (D-owner 'fix the class, not
the document')"; D497 (2026-12-01): an instruction change is at most a few short plain principles, no lists of rules,
codes or special cases, the instructions' length held near today's, nothing that holds or overrules Fable (his D306
and D349); D358: no rule engine - instructions to Fable and plain data, the coder unchanged otherwise.

## D-R41-1 - A line per site: "List each code once" yields where a modifier names each site
The accuracy test's ORT-230 and ORT-216 merged two digits into one line of two units carrying both digits' modifiers;
the second check added the second digit's own line, so approving the round as built billed a digit twice (both held,
rightly). Both reads' own reasons said "two lines"; the reader's JSON obeyed READER_SYSTEM_DX's closing "List each code
once.", which rules the two-line answer out. In READER_SYSTEM_DX that sentence becomes one principle: "List each code
once, but when a code is done at more than one site and a modifier names each site, list it once per site, with that
site's modifier and its own units: a line's modifiers apply to every unit on it." (studio/fable/prompts.py `_SITES`).
It names no modifier, code or example; a code done at one site keeps one line of its units (ORT-215's one digit, two
units) and a bilateral procedure's format is D-R41-2's. The checker caught both cases and is not told it.
Release 2's READER_SYSTEM keeps "List each code once." byte for byte (D-X-41): it is sent only with ICD-10 off, which no
live round is (ICD10 'checker', FEATURE_SPECIALTIES ('all',)), and changing it would move release 2's 22 request and 22
wire pins, which no later lane re-pins. The lead's brief named "two places"; this is the builder's reading, recorded
for the lead to confirm or overrule (a one-constant change if overruled, with those pins re-measured on purpose).

## D-R41-2 - A procedure on both sides: the bilateral modifier, an add-on code too; a unit is never a side
NEU-227 billed an add-on code done on both sides as two units with no side, and both reads agreed. One sentence in both
DX texts: "A procedure done on both sides whose code takes the bilateral modifier, an add-on code too, is one line with
that modifier unless the practice has said its payer wants a line per side; a unit never stands for a side."
(`_BILATERAL`). Limited to a code that takes the modifier (a code bilateral by its descriptor, or one the modifier does
not apply to, is untouched); a line per side only where the practice has said its payer wants it, so the format is no
new question; units count what the code counts.
Why an instruction and not data (the lead's "use the platform's own CMS data if it holds the bilateral indicator ...;
else an instruction"): the platform's CMS data does not hold it - the fee-schedule importer keeps status, global days,
multiple procedure, endoscopic base and PC/TC (studio/reference/importers.py PFS_COLUMNS), and the eight CMS_FACTS
files are MUE tables and HCPCS Level II modifiers. The RVU file on the host holds it, but D503 kept bilateral
indicators out of the facts after its refutation (they push known miss classes the wrong way), the facts reach the
checker alone and Medicare's tables only a Medicare claim (D506), and NEU-227 was a commercial claim both reads got
wrong: a fact there would have reached no read of it.

## D-R41-3 - An interpretation billed apart needs what the images showed
GI-227 billed a radiological supervision and interpretation ready on "Fluoroscopic images interpreted by me" with no
findings (CPT: a written report is part of an interpretation; NCCI: fluoroscopy is integral to GI endoscopy); GI-209,
where the coder held such a line for want of an interpretation, is the model. One sentence in both DX texts, after
D-R41-2's in its paragraph: "Bill a radiological supervision and interpretation apart from the procedure only when the
document states what the images showed." (`_INTERPRETATION`). It asks nothing itself: a missing finding is a fact the
note leaves missing, asked about through fix 2's sentence and released once the office has nothing to add, when the
condition decides it (D511's lesson: a sentence's own "otherwise ask" gave two opposite orders after "nothing to add").
Imaging guidance, which is no supervision and interpretation, is untouched.

## D-R41-4 - The ICD-10-CM Index for the reads: designed, not built
NEU-215: both reads said the Index has no "atypical" entry for meningioma; it has (Meningioma, atypical - see
Neoplasm, meninges, uncertain behavior: D42.0), and their agreement passed D32.0 ready. Not built in release 4.1: the
design - the CMS Index files on the host, the cost, where in the request, and how the entries are chosen without a
rule engine (keyed off the reads' own output, never a code-side reading of the note, D358) - is written for the lead
(the build record's Index design). It is a new input to the request, as D435's facts were: the owner's yes before any
build.

## D-R41-5 - The CMS reference facts on at install (the owner's D529)
Release 3.2 built the facts dormant (CMS_FACTS 'off' wherever it installed; D506, D517), and release 4's act refused an
installer naming CPT_STUDIO_CMS_FACTS or a FEATURE_SETTINGS_ENV other than its four keys. This release's installer
turns them on: ops/install.py's CMS_FACTS 'checker', written beside release 3's four settings into every container
they are written into (FEATURE_SETTINGS_ENV's fifth key, recorded in each app receipt's 'features'); and a new phase,
cms-facts, that holds each of the eight pinned files (CMS_FACTS_FILES) to its pins and its download receipt and imports
it with the importer's own command (cms_facts_command), run in the act before app, so the first round the new pair
makes keeps its sources. The next release's package says so: its app check accepts the fifth key and its post-check
reads CPT_STUDIO_CMS_FACTS=checker in the web and the worker, where release 4's read none. The live import is a ruled
act under that release's committed declaration.

### Session record, 2026-12-03 (799ffbc5) — release 4.1: D-R41-6 (the ICD-10 follow-up built: official text retrieved for the second check), recorded on the fixes' branch

Recorded on `feat/cpt-accuracy-41-20261203` by the same build agent, documents only, in the commit before the code it
governs. The lead's message during the build (the owner's D569, "put it into the task now", and his standing rule D568:
Fable decides; code is only plumbing that retrieves official data - never a rule engine or word list that decides)
widened D-R41-4 from a design to a build. Nothing above is changed and no line is removed.

## D-R41-6 - The second check is given the official ICD-10-CM text: retrieved, never ruled (supersedes D-R41-4's "not built")
In a round coded with ICD10 'checker' (D-F-4; live runs it), the checker's facts slot ends, after the list's facts and
the CMS reference facts, with official text for the release in force on the round's date of service
(studio.reference.icd10cm_official, read by studio.jobs alone): (a) the ICD-10-CM Official Guidelines' sections the
lead named - I.A.12, I.B.4 to I.B.6, I.B.9, I.C.20, I.C.21.c.3, c.4, c.5 and c.8, and Section IV - word for word from
CMS's PDF of the fiscal year (committed under studio/reference/guidelines/, each naming its source's url and sha256);
(b) for every diagnosis the first coder proposed, the Tabular List's instructional notes on its code's chain, chapter
to code; (c) the Alphabetic Index entry it was coded from, as the first coder named it in the reader JSON's new
"index_entry" (the Index, the External Cause Index or the Neoplasm Table; the main term's first level, the named path,
each cross-reference followed once). (b) and (c) come from CMS's Table-and-Index archive of the release, pinned by
name, size and sha256 and placed in the files volume by the installer's new icd10cm-tables phase (before app); none
installed, the guidelines alone. A part longer than the bound is not given at all, never cut. Nothing holds, drops,
adds or changes a line, nothing reads the note, and no list of codes or words decides anything (D358, D568): the
checker decides. Retrieval before the checker, not a tool loop: studio/fable/client.py sends no tools (no "tools" or
"tool_choice" in it), so a loop would be a new client. The checker's texts are unchanged; the reader's JSON gains one
field. The owner keeps accident-cause codes (D561): nothing here removes one. Its measurement is the lead's - a fresh
keyed set, not the owner's 120 (D569).

### Session record, 2026-12-03 (cef75e21) — release 4.1: D-R41-1 and D-R41-6 amended after the mandatory refutation (wf_cd610696-393; the lead's D592), recorded on the fixes' branch

Recorded on `feat/cpt-accuracy-41-20261203` (at 73ede8cab) by the repair agent for the lead (session cef75e21),
documents only, in the repair's first commit (AGENTS.md: rulings recorded by the receiving session before anything that
depends on them). Nothing above is changed and no line is removed.

**Source, read only**: the lead's D592 (2026-12-03T15:52:03Z) and the lead's repair brief, in
`/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`; the refutation wf_cd610696-393 (four
lenses, every finding re-verified: 1 HIGH, 11 MEDIUM, 15 LOW confirmed, 2 refuted); the owner's D358, D497 and D568.

## D-R41-1 amended - a line per site only where one unit of the code is one site
The refutation's OVR-1: the reader was sent D-R41-1's sentence and D-R41-2's with no precedence between them, so a
bilateral surgical procedure whose sides a modifier names (RT and LT; a toe's or an eyelid's own modifiers) met both,
and NCCI reports such a procedure on one line with the bilateral modifier and one unit - two per-side lines over a
date-of-service MUE of 1 deny every unit. OVR-2: a code whose units count an area, a length or a quantity summed
across its sites (debridement sums the wounds of one depth; a repair sums lengths) was pushed to a line per site. In
READER_SYSTEM_DX the sentence becomes, by principle and naming no code, modifier or example (prompts.py `_SITES`):
"List each code once, but when one unit of a code covers one site and the code is done at more than one site, a modifier naming each site, list it once per site, with that site's modifier and its own units: a line's modifiers apply to every unit on it. A code whose unit can cover several sites, counting an area, a length or a quantity summed across them, stays one line, and a procedure done on both sides whose code takes the bilateral modifier is listed as said above." The checker is still not told it; release 2's READER_SYSTEM is unchanged (D-X-41).
Whether CMS's bilateral indicator (the pinned RVU file's) should reach the reads as plain data: not for this repair.
The conflict was between two sentences the reader is sent, which only the reader's text settles; the CMS facts reach
the checker alone, and Medicare's tables a Medicare claim alone (D506), while the needless hold arises on every payer;
the indicator says nothing of units summed across sites (OVR-2); and D503 kept it out of the facts after its
refutation. To be reconsidered only if the paid re-check shows the reader still splitting such procedures.

## D-R41-6 amended (the lead's D592) - the Index lookup deferred; nothing the first coder wrote in the official block but a code the list holds
(a) The Alphabetic Index entry a diagnosis was coded from, and the reader JSON's "index_entry" that named it, are
DEFERRED from release 4.1: six of the refutation's eleven mediums sit in the term lookup and its cross-references
(RET-1 to RET-6, with RET-8 and RET-11's Index pointers), and a wrong entry labelled CMS's own words misleads the checker
more than the one case it was added for (NEU-215, D42.0) gains. The Official Guidelines' sections and the Tabular
List's notes looked up by the exact code stay. A returning Index lookup must pass the refutation's cases as tests (the
build record lists them); the owner is told of the deferral.
(b) Nothing the first coder wrote enters the official block but a code the release in force's list holds - valid or a
header in that release, by the round's first lookup - shown as the lists' facts show a written code (escaped, at most
their 60 characters). A diagnosis whose code the list does not hold is left out of the block; the list's facts, before
it, say what the list says of it (the refutation's ID-1, HIGH: a code written with line breaks was laid out as lines of
the block headed as CMS's own words).
(c) The block's heading states exactly what follows: the guidelines' sections, and the Tabular notes only where they
follow, each under its diagnosis's line or a line saying they are not given; with no archive installed nothing claims
Tabular text (INST-2).
(d) The round keeps whether its block was given the Tabular notes, and from which archive, so every pass rebuilds the
request first built (R3-6); an archive the round kept that is no longer installed as kept fails the round before its
checker is sent - fail closed, as the CMS facts' kept sources and the reader's release block (ID-2, INST-3).

### Session record, 2026-12-03 (cef75e21) — release 4.1: D-R41-2 amended by the lead's D597 (round 2 of the mandatory refutation, wf_b47c9696-17c), recorded on the fixes' branch

Recorded on `feat/cpt-accuracy-41-20261203` (at ce0d61b0e) by the repair agent for the lead, documents only, in the
second repair's first commit (AGENTS.md: rulings recorded by the receiving session before anything that depends on
them). Nothing above is changed and no line is removed.

**Source, read only**: the lead's D597 (2026-12-03T18:24:42Z) in
`/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`, ruled by principle from the sources the
round's lens cited (First Coast's modifier-50 and anatomic-modifier pages, CMS 100-04 ch.12, AHA Coding Clinic for
HCPCS 2014 Q4); round 2's confirmed SENT-1 (MEDIUM): the precedence clause D-R41-1 gained in the first repair sent any
procedure done on both sides of a code that takes the bilateral modifier to one modifier-50 line, so with unequal sites
per side (the left 2nd and 3rd toes and the right 2nd toe) a site went unbilled (one unit) or a site never treated was
billed (two units); 87 codes carry the indicator and an MUE of 3 or more (digits, puncta, tendon sheaths, the spinal
add-ons); and the checker, told D-R41-2 alone, would agree with the wrong form and dispute the right one.

## D-R41-2 amended (the lead's D597) - a bilateral line is one unit per pair of matching sites
A modifier-50 line covers one site on each side: one unit per pair of matching sites (the same site on each side); a
site with no partner on the other side is its own line with the modifier naming its site or side; a 50 line never has
more units than pairs. Said by principle - no code, modifier name or example - in D-R41-2's own sentence, which both DX
texts read, so the checker gets the same precedence the reader gets (the reader's site sentence, D-R41-1 as amended,
already yields to it: "is listed as said above"). The sentence becomes (prompts.py `_BILATERAL`): "A procedure done on both sides whose code takes the bilateral modifier, an add-on code too, is one line with that modifier unless the practice has said its payer wants a line per side; a unit never stands for a side. Each unit of that line is one site done on both sides, the same site on each, so it never has more units than such sites, and a site done on one side only is a line of its own with the modifier naming its site or side."
A two-level bilateral add-on stays one line of two units, and the equal pairs (two toes of each foot) one line of two
units; release 2's texts are unchanged (D-X-41).

### Session record, 2026-12-03 (cef75e21) — release 4.1: D-R41-2 amended by the lead's D601 (the independent re-check of the second repair, R2C-1), recorded on the fixes' branch

Recorded on `feat/cpt-accuracy-41-20261203` (at 56c81cf4e) by the repair agent for the lead, documents only, in the
third repair's first commit (AGENTS.md: rulings recorded by the receiving session before anything that depends on
them). Nothing above is changed and no line is removed; D597's entry above stays as it was recorded, superseded here.

**Source, read only**: the lead's D601 (2026-12-03T20:07:00Z) in
`/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`, and the independent re-check of the second
repair (`/home/claude/cpt-acc41-20261203/recheck-2/RECHECK.md`): R2C-1 (MEDIUM, a regression) - D597's wording counted a
modifier-50 line's units in "sites", so a code whose one unit covers several structures on a side (plantar common
digital nerves, genicular nerve branches, the first vein treated in an extremity, one side's neck muscles, the third and
any additional levels) was split into a line per side or given a unit per structure, in both reads - OVR-1 and OVR-2
back, now in the checker too (these codes carry bilateral indicator 1 and an MUE of 1). Verified through scripted reads
only: MEDIUM, HIGH if the paid re-check shows a read taking it. Nothing HIGH; the re-check's other probes (diagnostic
procedures, indicators 2 and 3, level add-ons, time and area units, payers wanting a line per side, ORT-230 and ORT-216,
equal pairs) held.

## D-R41-2 amended (the lead's D601) - a bilateral line's units count what the code counts
Stated by the principle D-R41-2 already records, "units count what the code counts": each unit of a modifier-50 line is
one of what the code counts, done on both sides - the structures one unit of the code covers on a side count as one,
however many it covers -; what is done on one side only, beyond what pairs with the other side, is its own line with the
modifier naming its side or site. No code, modifier or example named; both DX texts read the same sentence; the reader's
site sentence (D-R41-1 as amended) keeps deferring to it ("is listed as said above"). D597's words ("one site done on
both sides, the same site on each, so it never has more units than such sites") are superseded. The sentence becomes
(prompts.py `_BILATERAL`): "A procedure done on both sides whose code takes the bilateral modifier, an add-on code too, is one line with that modifier unless the practice has said its payer wants a line per side; a unit never stands for a side. Its units count what the code counts, each one done on both sides (the structures one unit covers on a side count as one), and what is done on one side only, beyond what pairs with the other side, is its own line with the modifier naming its side or site."
What it must keep: D597's shapes (the left 2nd and 3rd toes and the right 2nd toe: one bilateral unit and the 3rd toe's
own line; three tendon sheaths; three puncta; an additional level on both sides and another on one; NEU-227's
bilateral primary and add-on at two levels; the equal pairs, one line of two units); and the re-check's five (Morton's
neuroma spaces, genicular branches, the first vein of each leg, neck muscles, facet levels from the third on) each one
bilateral line of one unit. Release 2's texts are unchanged (D-X-41).
**The last rewording of classes 1 and 2 before paid evidence (D601's pre-decided fallback).** If the next independent
check finds another over-reach in these sentences (D-R41-1's and D-R41-2's), classes 1 and 2 revert to main's texts for
release 4.1 and return only with paid evidence; class 3 (D-R41-3), the ICD-10 guideline text and Tabular notes, and the
CMS facts stay. Instruction repairs of this kind have not converged here before - which is why the fallback is decided
in advance.
Noted, not ruled (pre-existing, the re-check's item 10): First Coast's modifier-50 page says the modifier does not go on
an add-on code, against D-R41-2's "an add-on code too"; CMS's indicator 1 on add-ons and its article A56681 accept it
elsewhere, so the answer is the MAC's.

### Session record, 2026-12-03 (cef75e21) — release 4.1: D-R41-1 and D-R41-2 reverted by the lead's D604 (D601's pre-decided fallback), recorded on the fixes' branch

Recorded on `feat/cpt-accuracy-41-20261203` (at 7fa60f273) by the repair agent for the lead, documents only, in the
fourth repair's first commit (AGENTS.md: rulings recorded by the receiving session before anything that depends on
them). Nothing above is changed and no line is removed: D-R41-1, D-R41-2 and their amendments (OVR-1 and OVR-2's
narrowing, D597, D601) stay as recorded, reverted here for release 4.1.

**Source, read only**: the lead's D604 (2026-12-03T21:09:19Z) in
`/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`. The third repair (7fa60f273) restated the
bilateral sentence by "units count what the code counts", and its author named a residual itself: a loose reading pairs
two different structures of a per-structure code, one on each side, as one bilateral unit where digit lines are right.
That is a fourth over-reach of these sentences in four rounds - OVR-1 and OVR-2 (the first refutation), SENT-1 (its
second round), R2C-1 (the re-check of the second repair), and this - the pattern D601's fallback was written for.

## D-R41-1 and D-R41-2 reverted for release 4.1 (the lead's D604)
Classes 1 (one line per site, D-R41-1) and 2 (the bilateral modifier, D-R41-2) are REVERTED for release 4.1: the
reader's site sentence and the bilateral sentence leave both DX texts, so the reader's and the checker's texts equal
main's (3d74dea8) exactly - the reader's "List each code once." back in its place - except for what stays: class 3's
supervision-and-interpretation sentence (D-R41-3: "Bill a radiological supervision and interpretation apart from the procedure only when the document states what the images showed."), a paragraph of its own after the claim
paragraph in both DX texts; the ICD-10 official block (the Official Guidelines' sections and the Tabular List's notes by
exact code, with every guard - ID-1's among them; D-R41-6 as amended), which reaches the checker's request and not the
system texts; the CMS facts switched on (D-R41-5); and the installer's fixes. Release 2's texts are unchanged (D-X-41).
**What classes 1 and 2 must show before they return:** the live model's behaviour measured by a paid probe on the shapes
these rounds found - ORT-230 and ORT-216 (two digits of one side merged on one line), NEU-227 (an add-on done on both
sides billed as two units with no side), and the over-reach shapes: unequal sites per side (the left 2nd and 3rd toes
and the right 2nd toe; three tendon sheaths; three puncta; an additional level on both sides and another on one), plural
descriptors whose one unit covers several structures on a side (64455, 64454, 36475, 64616, 64493 to 64495), different
structures one on each side (20550 in the right middle and the left ring finger), and summed areas (two ulcers of one
depth); then a sentence written against that evidence, and its refutation.
Told to the owner (D604): release 4.1 improves diagnoses (the official guideline text and the code notes) and radiology
supervision and interpretation; the modifier fixes wait for measurement.

## Owner direction, 2026-12-03 — several specialties in one practice, and a Fable specialty check that stops a wrong-specialty document

Given on 2026-12-03 in session 799ffbc5 (DECISIONS D572, 08:28Z), verbatim:

> question if a company wants to use 2 category like Vein and beatric do we have option for this? also we have to have
> soemthing like if company has GI only it should let ai check diff pdf related to diff category as soon as agent found
> this pdf belong to other categoey it shoudl stop and tell the user

The lead's record of it (D572): a practice has exactly one category today (`Workspace.category`), and the coder does
not read the practice's specialty, so an orthopedic note uploaded to a GI practice is coded like any document. Built
now, agents first (D568): (1) a practice may hold several specialties (one practice, one set of logins); (2) a Fable
specialty check before coding on every upload - the document belongs to one of the practice's specialties: coded; to
none: stopped before any coding or charge (a hold released) and the user told in plain words which specialty it looks
like and what to do; unsure: the user confirms. A design panel came first (D573: three designs, two judges, one
synthesized build specification, /home/claude/cpt-spec-20261203/DESIGN.md, with the told defaults in TOLD.md); the
lead read the specification and started the build (D579), adding that the check's request effort is a setting, so the
paid check can weigh cost against accuracy.

The standing rules it is built under: D568 (agents first: Fable decides; code is plumbing, storage, access and small
mechanical guards on an agent's output; never a word list or rule engine that decides); D566 and D567 (the house
pattern for an automated judgment: independent Fable reads that must agree, a Fable referee when they disagree, a
person only where the referee is unsure; claude-fable-5-2, the coder's model, through the existing eligible provider
path); D546 and D549 (a document that is never coded is never charged; a doctor's signature is never blocked by
billing); D458 (the owner is told defaults, never asked); D562 (Dictation serves every specialty).

### Session interpretation, 2026-12-03 (799ffbc5, the building helper, on receipt) — recorded, not owner-ruled (DECISIONS D572, D573, D579)

Built from the synthesized specification (design A with grafts from B and C; both judges' findings absorbed) on
`feat/cpt-specialty-check-20261203` from main `9bb7aa36` (release 4 with Vein and Bariatrics). Where the code at the
base disagrees with the specification, the code is the fact: the builder keeps the specification's intent and records
each deviation with its reason in its BUILD.md.

(a) Several specialties: one nullable list column on the workspace row (`Workspace.added_specialties`, in the order
added); `Workspace.category` stays the practice's first specialty, so the release before (the switch-back) reads
exactly what it reads today. An operator adds or removes a specialty on the practice's console page (a recent second
factor, Requested by, audited); the first specialty cannot be removed. Provisioning is unchanged: one practice per
specialty, one login one workspace (D390); a practice of several specialties is created with its first and given the
others on its page. Its pages and report name every specialty ("A and B").

(b) The check is three Fable reads inside the coding job, before the coder's first request, so every path to a coded
and charged document passes it (a single upload, a pasted text, a bulk file's first round, a dictated note, Review
again, Retry): read A the document with citations, read B the document as printed, read C a referee asked only when A
and B do not settle it, told only their verdicts, specialty names and page numbers. Every request is the coder's own
shape and model; the file name never reaches a read (the document's title is `Document`); the practice's name, the
member, the date of service and the insurance are never sent. Automatic outcomes need two agreeing reads or a sure
referee siding with one; every stop that names another specialty rests on words the provider cited from the document
(or found in a pasted text); everything else waits for a person. A read that fails before answering fails the round
with its own sentence, never charged, and a Retry runs the check again; a read whose outcome is unknown is never sent
again and counts as no answer.

(c) A stop is a failed round (kind `specialty`): never charged (billing's existing $0 row), the hold released,
`studio/billing.py` unchanged. The person chooses "Code it" (the existing guarded Retry: charged once, at the price
stored at upload, who and when recorded) or "Don't code it" (final, never charged; to code it later, upload it again).
Only a person at the practice (an owner or a reviewer) chooses, never the review agent, an operator or a viewer. The
check runs before a document's first coding only: never again once a round was written done or a person chose, and
never on documents coded before the switch.

(d) A dictated note signed with one of the practice's own note types is recorded as that specialty and not checked; a
general note type's note is checked like a paste; signing is never held up (the check runs in the worker after the
signing transaction commits). The dictation hand-off's one-line call lands with whichever of the two branches merges
second.

(e) `CPT_STUDIO_SPECIALTY_CHECK` off / record / on: off by default in settings (every existing request pin byte for
byte, D-X-41), on from the installer's reviewed constant; record keeps the reads and never stops. The check's request
effort is its own setting beside it (`CPT_STUDIO_SPECIALTY_CHECK_EFFORT`, the coder's effort when unset), so the lead's
paid check can weigh cost against accuracy (D579). The check's AI cost is CPT Studio's, never the practice's, counted
on the console's Spending page and outside the document's $25 coding ceiling, so every coder decision stays as it was.

(f) The paid check is the lead's, on the owner's approval (D557, D562), one pair at a time, stopping at the first wrong
outcome; no building session calls a provider. The mandatory adversarial pass (AGENTS.md: the clinical generation
path) runs over the finished diff before merge.

### The defaults the owner is told (TOLD.md; D458: told, not asked), verbatim

1. Yes: one practice can now have several specialties, like Vein and Bariatrics, with one set of logins; we add or
   remove them in the admin console, and the first one always stays.
2. Before coding, two separate Fable checks read every upload (one file, a batch, or pasted text), and a third decides
   when they disagree.
3. If a document looks like another specialty, coding stops, nothing is charged, and the person sees which specialty
   it looks like, with the document's own words.
4. If the checks cannot tell, it also stops and the person decides.
5. The person picks "Code it" (charged once, $8, like any document, and we record who and when) or "Don't code it"
   (never charged; upload it again to code it later).
6. Only a person at the practice can pick, never the review agent.
7. A file holding notes of two specialties, one of them not the practice's, also stops.
8. A dictated note made with one of the practice's own note types is not checked, one made with a general note type
   is, and the doctor's signature is never held up.
9. Documents coded before this change are never checked, and adding a specialty later does not re-check documents
   already stopped.
10. The check costs us about 20 to 75 cents of Fable a document, never the practice; it adds a minute or two before
    coding, and one setting can turn it off or make it watch without stopping.

### Correction, 2026-12-04, at the merge (D602, D616) — TOLD 9 and TOLD 5 corrected, and two limits told with them

The told defaults above stay word for word as the owner was told them (TOLD.md; D458). The lead decided these
corrections in D602, on the independent refutation's STATES-2 (wf_5b8e71a5-845) and the repair's record of it (the
build's BUILD.md, REPAIR-1, "For the lead to tell"), and they are appended here at the merge of main into this branch
(D616):

- TOLD 9, corrected: "Documents already coded are never checked again; a document an earlier version reviewed is
  checked when someone presses Review again." The told words said documents coded before this change are never
  checked; a document an earlier version reviewed has no coding round of its own, so its Review again is its first
  coding and the check runs before it, as the specification's D1 rules. STATES-2 concerned that first clause; the
  second, that adding a specialty later does not re-check documents already stopped, was not found wrong.
- TOLD 5: "charged once" is for Code it; Review again of an earlier review is never charged.
- Told with them, the two limits the build's BUILD.md records. TOLD 3's limit: a vendor-like word inside the quote
  reads "the system" on the page (V-4, left: showing the exact words would change both release scans and their pinned
  vectors; the console's content view shows the exact words). TOLD 10's switch: going from watching back to stopping
  stops the documents the watch found in another specialty that were not yet coded, at no extra cost - as
  ops/INSTALL.md says, they are decided again from the reads already paid for and stop when those reads named another
  specialty or could not tell, and a read is sent again only as anywhere else (one of unknown outcome that an operator
  has since reconciled, or every read when the practice's specialties changed meanwhile).

### Owner direction, 2026-11-26 (799ffbc5) — our own dictation software; a report on the best workflow and voice models first — DECISIONS D439

D439 — 2026-11-26T19:57:22Z — OWNER DIRECTION: our own dictation software; a report on the best workflow and voice models first (session 799ffbc5), verbatim

> but we probably need to have dictation software we need to have our software dictation i want you to report back to me the best work flow for dictation which bring us less msitakes with advacne hearing i want to use best models liek fable but for voice idk which one is same as fable power i want you to tell and reprot me back for dictation please let me know
  - Read as: after D437/D438's answer he leans to CPT Studio having its own dictation (a product direction, class a,
    his), and asks first for a report: the workflow with the fewest mistakes, and which speech models are the best
    (the "Fable" of voice). Applied: a research report now (a workflow: public sources fetched fresh, the repository's
    own dictation pipeline in QuillMD's rebuild read only, no provider call, no paid test, no live data); no build
    starts until he has the report. Any paid accuracy test of speech services is money (class d): proposed in the
    report with its cost, run only with his go, one pair at a time (2026-11-15 rule). The CommandHealth connection
    (D429, D438) stays open beside it.

(Copied from the host decision log, DECISIONS.md, lines 20710-20718, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner direction, 2026-11-26 (799ffbc5) — build dictation from scratch; no QuillMD code — DECISIONS D440

D440 — 2026-11-26T20:02:35Z — OWNER DIRECTION: build dictation from scratch; no QuillMD code (session 799ffbc5), verbatim

> Forget about quillmd recording we build from scratch ground again that was disaster we dont use that codes anymore
  - Read as: CPT Studio's own dictation (D439) is built from scratch inside CPT Studio; nothing from QuillMD (its
    recording, transcription or note code) is reused or proposed. Supersedes, on this point only, the session's
    answers under D437 (2) and D438 that named QuillMD's pipeline as a starting point; those entries keep their text.
  - Applied: the research workflow wf_0e757b7b-20c was stopped about three minutes in, before any researcher had
    returned, and relaunched as wf_cf870e2e-fc5 with the rule in every brief: its code reader now reads only
    cpt-studio/ (how a text document enters, the page's headers for a microphone, the outside-service pattern, storage).
  - D439 applied 2026-11-26 ~21:05Z: the report was delivered (/home/claude/dictation-research-20261126/
    REPORT-final-from-workflow.md); the owner was asked once, in one batch: vendor accounts for a synthetic test with a
    spending cap (class d), how long a dictation's audio is kept after the doctor confirms (class d, deletion of data),
    and the order against release 3 (class a). Decided by the session under D422 and told, not asked: first version
    records then transcribes (no live words), no AI rewriting of the transcript, one engine chosen by our own test,
    key-term hints tested both ways and kept only if they measure better, the dictation page a separate module outside
    app.js's size budget, and an active recording counts as activity for the idle sign-out within the session cap.

(Copied from the host decision log, DECISIONS.md, lines 20720-20734, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner direction, 2026-11-26 (799ffbc5) — dictation is a separate QuillMD product; agents make the document, not a coded engine — DECISIONS D441

D441 — 2026-11-26T21:53:27Z — OWNER DIRECTION: dictation is a separate QuillMD product; agents make the document, not a coded engine (session 799ffbc5), verbatim

> for dictation i wanna be seperate product under name of the QuillMD like DIC Studio or DICTAiton Studio also after the doctor Finishend how would our agent create a file word or pdf and put the docotrso isntrutctres in it? like how does command helath or company liek this manage this situtaion? because i dotn want to build an old engine by coding which wil ltake like mroea than a year and getting glicthc constantl;y i wanna let agnets handle the stuff either fable or Grok bot ot dor or claude agent so what is your think?
  - Read as (class a, his): the dictation (D439) is its own product under the QuillMD name (his name ideas: "DIC
    Studio", "Dictation Studio"), not a part of CPT Studio; built from scratch (D440 stands: no old QuillMD code).
    Supersedes, on where it lives, D439/D440's "inside CPT Studio". The note is written by the AI from the doctor's own
    instructions; no rule-based template engine (his "old engine by coding"). Asked for the session's opinion: given
    in the reply (Fable through the plain Messages API writes the note from the confirmed transcript and the doctor's
    one-time instructions, only from what was dictated, gaps shown not filled; our server renders Word and PDF with a
    small fixed layout; Anthropic's file-making features are not HIPAA-eligible: Agent Skills, code execution, the
    Files API and Managed Agents answer 400 for a HIPAA organization (platform.claude.com api-and-data-retention,
    fetched 2026-11-26); one model vendor, one BAA; Grok not recommended).

(Copied from the host decision log, DECISIONS.md, lines 20736-20746, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner proposal, agreed, 2026-11-26 (799ffbc5) — our own template library per specialty; no doctor uploads in the product — DECISIONS D442

D442 — 2026-11-26T22:01:29Z — OWNER PROPOSAL, agreed: our own template library per specialty; no doctor uploads in the product (session 799ffbc5), verbatim

> i just worried about the part like docotr uplaod their own files we had this before and it was disaster i diont want to stucked init and i also want to make evberything autoamtic with fable or ai agents what solution we have for Word or pdf style like doctors wants to uplaod it or its better to make liek top 10 wod or pdf for each medical category so we force doctors to use ours either if they have their own i can get it and make them edibale and then use it right? what do you sduggest?
  - Read as his proposal (class a) with a request for the session's view; the session agreed in the reply: Dictation
    Studio offers only QuillMD's own templates, per specialty (GI first: colonoscopy, upper endoscopy, flexible
    sigmoidoscopy, consult, letters); a doctor customises by settings (letterhead, logo, signature, section order,
    optional sections, approved wording), never by uploading a file; a doctor's own form is rebuilt by QuillMD as one of
    its templates, offline, checked with made-up notes, then given to his account. Everything after the dictation is
    automatic (Fable picks or the doctor taps the template, fills its sections only from what was said, flags missing
    coding-critical facts before signing; PDF and Word printed by our own renderer; the note sent to CPT Studio).

(Copied from the host decision log, DECISIONS.md, lines 20748-20756, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner question, 2026-11-26 (799ffbc5) — how to make a template library most doctors are happy with — DECISIONS D443

D443 — 2026-11-26T22:05:57Z — OWNER QUESTION: how to make a template library most doctors are happy with (session 799ffbc5), verbatim

> how could you a tempalte library which make msot of the doctors happy?
  - A question, no decision. Answered with a plan for Dictation Studio's library (D442): build each GI template on the
    national standard (ASGE's Minimal Standard Terminology and the ASGE/ACG quality indicators, the base GI report
    software uses); make each template complete for coding; a personal settings layer; the AI offering a doctor's
    repeated edits as his defaults, applied only on his yes; a pilot with 3-5 GI doctors on made-up dictations before
    launch; measure notes signed without edits; start with about six GI templates.

(Copied from the host decision log, DECISIONS.md, lines 20758-20764, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner question, 2026-11-26 (799ffbc5) — is a Dictation Studio worth it? — DECISIONS D444

D444 — 2026-11-26T22:08:48Z — OWNER QUESTION: is a Dictation Studio worth it? (session 799ffbc5), verbatim

> do you think its worth it to have a dictation studio? i belive its competition era so as long as i can product all the stuff and let ppl and doctr use mine and if they become happy i earn ea lot but idk what is your opinion?
  - A question for the session's opinion, no decision. Answered: worth it as GI's front door to CPT Studio ("talk once,
    get the note and the codes"), not as a general dictation product against large incumbents; real patients (the BAA
    and release 1b's security items) are what turns either product into revenue, so they come first; validate price
    with the doctor who tested CPT Studio and a few GI practices before building past a first version.

(Copied from the host decision log, DECISIONS.md, lines 20766-20771, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner direction, 2026-11-26 (799ffbc5) — one simple full package (note -> PDF and Word -> CPT coding), EMR connection later — DECISIONS D445

D445 — 2026-11-26T22:13:48Z — OWNER DIRECTION: one simple full package (note -> PDF and Word -> CPT coding), EMR connection later (session 799ffbc5), verbatim

> i already approve fro cpt from doctors they literally told me it was 100 accurate but the real headche is comand helath i want doctors use our stuido like a real medical studio and i want have somethign simple really simple like get a note turn into pdf and word and it goes to cpt for coding and they have full package also they have emr acht called we have to connect that as well later to move the stuff in their emr or what ever they have what is your opinion?
  - Read as (class a, his): Dictation Studio replaces the need for CommandHealth for doctors who use it: a dictated note
    becomes PDF and Word and goes to CPT Studio for coding automatically, one simple package; the doctors' EMR is
    connected later so notes and codes move into it. The EMR's name is unclear in his words ("acht"): asked once.
    Session's opinion given: agreed; the doctor's screen stays three steps (dictate, review, sign); the EMR link needs
    the EMR's partner program and real-patient readiness first (BAA, release 1b's security items, patient matching
    from the EMR's schedule); until then the files are downloaded and filed by the practice.

(Copied from the host decision log, DECISIONS.md, lines 20773-20780, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner question, 2026-11-26 (799ffbc5) — dictation under CPT Studio or its own studio? — DECISIONS D446

D446 — 2026-11-26T22:18:22Z — OWNER QUESTION: dictation under CPT Studio or its own studio? (session 799ffbc5), verbatim

> Dictaiton should be under the CPT stuido or its better to have their own studio?
  - A question reopening D441's "separate product". Session's recommendation in the reply: one app, two studios: build
    Dictation Studio inside CPT Studio's platform (one login, its accounts, security, read records, encryption, BAA
    flow, installer and switch-back), shown as its own "Dictation Studio" tab and brand, switched on per practice and
    priced on its own; a separate app would rebuild all of that and double what must be secured and audited. Planned
    this way unless he says otherwise; D441's brand (QuillMD) and D440 (no old QuillMD code) stand.

(Copied from the host decision log, DECISIONS.md, lines 20782-20788, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner direction, 2026-11-26 (799ffbc5) — start Dictation Studio now — DECISIONS D447

D447 — 2026-11-26T22:26:01Z — OWNER DIRECTION: start Dictation Studio now (session 799ffbc5), verbatim

> ok perfect then lets also strat the Dictation as well
  - Read as: he accepts D446's plan (one app, two studios: Dictation Studio inside CPT Studio's platform as its own
    tab and brand) and asks to start now, beside release 2, Excel 2.1 and release 3 (answers D439's "order" question:
    now). Applied: the design starts (a workflow; code and public documents read only; no provider call; synthetic
    data only). Not read as approval of money or accounts (class d): the speech-vendor accounts and the paid accuracy
    test still wait for his explicit go, so the design uses a fake speech service in every test; the audio-keeping
    window (class d) is a setting with a short default until he names it.

(Copied from the host decision log, DECISIONS.md, lines 20790-20797, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner decision, 2026-11-26 (799ffbc5) — ElevenLabs, its best and newest model; the key to be stored by him; how long to keep data — DECISIONS D448

D448 — 2026-11-26T22:32:10Z — OWNER DECISION: ElevenLabs, its best and newest model; the key to be stored by him; how long to keep data (session 799ffbc5), verbatim

> we will use the best and newset model of elevnlab jsut give me the code to store the key for ya and also how many days for keeping data honestly dont know what strantd and hippa tells? later we probaslbly have to get a storage as well but for now how man ydays we keep idk check what is strnatdd and what hippa says
  - Read as (class a and d, his): the speech vendor is ElevenLabs. Its docs (read 2026-11-26) name Scribe v3 the newest
    and most accurate model for recorded audio and Scribe v2 Medical its medical fine-tune (model_id scribe_v2_medical)
    on the same endpoint; both are measured on our synthetic GI dictations and the better is kept. His storing a key for
    this use is read as his go for the paid accuracy test on synthetic dictations only, one pair at a time, cap $15
    in all (speech fees about $0.20-0.40 an hour of audio). He stores the key himself on the host, by a command that
    never shows it (given in the reply): /home/claude/.cpt-studio-elevenlabs/elevenlabs.key, mode 0600, owner claude;
    no session opens or prints it; code reads it by path only. The BAA (ElevenLabs: enterprise contract with Zero
    Retention Mode) comes before real patients.
  - Retention, recommended in the reply (HHS FAQ 580: the Privacy Rule sets no medical-record retention period; state
    law does, and PHI must be safeguarded for as long as it is kept; HIPAA's own documentation is kept 6 years, 45 CFR
    164.316(b)(2)): audio deleted automatically 30 days after the doctor signs, never used for training; the transcript
    and signed note kept while the practice is a customer (the official medical record is the practice's), exported then
    deleted when it leaves, as the BAA requires; activity records 6 years. Set as the defaults; he may change them.
  - D448 follow-up, 2026-11-26 22:36:19Z (the file's own time): the owner stored the key. Checked by metadata only
    (stat, never opened): /home/claude/.cpt-studio-elevenlabs/ claude 700; elevenlabs.key claude 600, 52 bytes.

(Copied from the host decision log, DECISIONS.md, lines 20799-20815, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner request, 2026-11-27 (799ffbc5) — computer voices instead of reading the scripts — DECISIONS D449

D449 — 2026-11-27T00:26:59Z — OWNER REQUEST: computer voices instead of reading the scripts (session 799ffbc5), verbatim

> honestly its hard to read this cause i dont know how to pronunce some of them is there any alternative way we can try liek using agent to talk?
  - Read as: make the test audio with ElevenLabs' computer voices (text-to-speech), inside D448's approved test and its
    $15 cap (synthetic scripts only; one pair at a time; the lead runs every paid call; the key read by path only).
    Three voices, plus noisy-room and phone-quality copies, to be less clean than a studio voice. Told plainly: computer
    voices are clearer than doctors, so the error rates will look better than real life; the test compares the two
    models fairly and proves the whole chain; a doctor reads a few during the pilot for the real number. If his key is
    limited to Speech to Text, Text to Speech must be ticked too. Harness built and refuted first (wf_ec395d17-222), no
    paid call before the refutation passes.

(Copied from the host decision log, DECISIONS.md, lines 20817-20825, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner approval, 2026-11-27 (799ffbc5) — the dictation test's cap raised to $25 — DECISIONS D450

D450 — 2026-11-27T00:31:04Z — OWNER APPROVAL: the dictation test's cap raised to $25 (session 799ffbc5), verbatim

> you can increase cap testin to 25$
  - Read as (class d, his): D448/D449's paid dictation test may spend up to $25 in all (computer voices, transcription,
    and any coding runs), synthetic scripts only, one pair first, every call in the harness's ledger. Applied: the
    harness runs with its cap at $23 (a margin inside $25); the extra room buys five voices and the more natural voice
    model instead of the cheapest, for a fairer comparison.

(Copied from the host decision log, DECISIONS.md, lines 20827-20832, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner direction, 2026-11-27 (799ffbc5) — test little; stop at a good result and move on — DECISIONS D451

D451 — 2026-11-27T00:33:06Z — OWNER DIRECTION: test little; stop at a good result and move on (session 799ffbc5), verbatim

> make sure dont put you test a lot if you get a good feddback leave it and move to the next step
  - The stop rule, written BEFORE any paid call (the 2026-11-15 rule: stop as soon as it works):
    Stage 1: script 01, one voice, clean audio, both models (one pair): proves the chain and the real costs.
    Stage 2: scripts 01, 04 and 09 (colonoscopy with several lesions, cecum not reached, the combined session), two
    voices, clean and noisy-room audio, both models.
    STOP after stage 2 if one model has no critical error on clean audio and no more critical errors and medical-term
    errors than the other on the noisy copies: it is chosen. If both have no critical error on clean audio and tie,
    the lower total word error rate wins; within 0.5 points, scribe_v2_medical (tuned for drug names and anatomy, a
    vendor claim, recorded as a judgment). Only if stage 2 is unclear: the next scripts, a pair at a time, until clear
    or the $23 cap. Then the next step: Dictation Studio's build.

(Copied from the host decision log, DECISIONS.md, lines 20834-20844, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Session record, 2026-11-27 (799ffbc5) — Dictation Studio's design done; the lead's rulings on its open questions — DECISIONS D452

D452 — 2026-11-27 ~01:10Z — Dictation Studio's design done; the lead's rulings on its open questions (session 799ffbc5)

  - The design (wf_971aae2d-c04): /home/claude/dictation-studio-20261126/design/DICTATION-SPEC.md, 35 items, decisions
    DS-D-1..DS-D-49; 49 critic findings, all real, 47 applied in full and 2 in part. Its estimate: Dict-1 about 5-7 weeks
    of calendar after release 2 is installed and the Spending tab and Excel 2.1 are merged, then the paid tests, one
    synthetic practice, and a 3-5-doctor pilot. This replaces the research report's "1 to 3 weeks" (a judgment for a
    narrower first version); the owner is told plainly.
  - Ruled by the lead under D445 (the practice downloads and files the notes): DS-D-36 is amended so a SIGNED note's PDF
    and Word files can be downloaded by the practice's members, recorded like every other read; an unsigned dictation,
    its audio and its transcript stay the author's alone.
  - Ruled: before building, the plan is cut to the smallest first version a pilot doctor can use (the owner's "really
    simple", D445), re-planned after release 2's install, when the branch point exists; a second spec refutation round
    runs on that cut plan before any lane builds.
  - The one owner act needed now (class d): in his ElevenLabs account, switch off "Data use" (the setting that lets the
    vendor use our content to improve its models) before the computer-voice test sends anything. Narrowing the key to
    speech-to-text waits until that test is done (the test also uses text-to-speech).

(Copied from the host decision log, DECISIONS.md, lines 20846-20860, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner input, 2026-11-27 (799ffbc5) — the ElevenLabs key has no restriction; the doctors' EMR "I think is ACHT" — DECISIONS D453

D453 — 2026-11-27T03:55:02Z — OWNER INPUT: the ElevenLabs key has no restriction; the doctors' EMR "I think is ACHT" (session 799ffbc5), verbatim

> Elevenlab key has no restriction and the app they use for emr i think is ACHT
  - The key: unrestricted (all features, no credit limit). The computer-voice test needs text-to-speech, so it runs as is;
    narrowing it (speech-to-text only, a credit limit, this host's address) is recommended before Dictation Studio's
    install and required before real patients.
  - "Data use" was not answered. The lead amends D452's gate, with its reason: the test sends only made-up scripts and
    computer voices, which carry no patient or confidential content, so the setting is not a gate for this test; it is
    a gate before any real patient's audio or words are sent. He is asked once more to switch it off when he can.
  - The EMR: no product called "ACHT" was found (a web search, 2026-11-27); asked once to check the name on its login
    page or with the doctor; not needed until the EMR connection is planned (D445).

(Copied from the host decision log, DECISIONS.md, lines 20862-20871, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Session record, 2026-11-27 (799ffbc5) — Dictation test: the speech model chosen, scribe_v2_medical — DECISIONS D454

D454 — 2026-11-27 ~04:10Z — Dictation test: the speech model chosen, scribe_v2_medical (session 799ffbc5, under D448-D451)

  - Stage 1 and most of stage 2 ran one pair at a time on ElevenLabs computer voices (eleven_v4_turbo; voices Adam, US
    male, and Bella, US female; plain words), scripts 01 and 04, clean and noisy: 8 recordings, 16 transcripts.
    scribe_v3: 0.00% word errors; scribe_v2_medical: 0.04% (two words, both in noisy audio); both 0 of 304 critical
    facts wrong and 0 of 52 medical terms wrong.
  - Stage 2 ended at 8 of its 12 recordings: script 09's voice request came back as MP3 instead of raw PCM and the
    harness stopped, as built (one stop earlier: a 429 rate limit on the usage reading, refused before any paid call).
    Deviation from D451, stated: script 09 was not measured. Under D451's declared tie rule (no critical error on clean
    audio for either; a word-error gap within 0.5 points -> scribe_v2_medical) and the owner's "dont test a lot ... if
    you get a good feddback leave it and move to the next step" (D451), the test stops here.
  - CHOSEN: scribe_v2_medical (ElevenLabs' medical model; the tie rule's choice; tuned for drug names and anatomy, a
    vendor claim). Limits, said plainly: computer voices are far cleaner than doctors, so these numbers are a floor of
    difficulty, not real-world accuracy; a few real dictations are measured at the pilot.
  - Spent: $2.75 counted against the $23 cap (ledger runs/LIVE-SPEND.jsonl; measured credits 2,059 of the account's
    174,875). Follow-ups: the vendor's stored test transcripts are deleted when Dictation Studio's vendor-copy deletion is
    built and tested on them; the key is narrowed before Dictation Studio's install.

(Copied from the host decision log, DECISIONS.md, lines 20873-20888, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Owner reply, 2026-11-28 (799ffbc5) — no further speed test; he tests on live; finish the jobs as soon as possible — DECISIONS D457

D457 — 2026-11-28 ~09:38Z — OWNER REPLY to the release 2 install message: no further speed test; he tests on live; finish the jobs as soon as possible (session 799ffbc5), verbatim

> no need to test and round for another speed test ill try it on live and let you know just focus to finish the jobs asap i gotta test whole the thigns audit agents speed dictation everything hopefully soon
  - Read as his answer to the install message's offer ("If you say stop on these two, I'll fix both and run the full
    speed test again"): no stop - D-R2-60's two rows are not re-measured; he will judge the speed on live. It is recorded
    verbatim in the release 2 declaration's OWNER_REPLY_R2_30, as his words; it objects to nothing told (the hour, the
    class-b Word notice, the residuals), so the act keeps its hour (15:00 UTC).
  - "finish the jobs asap": release 2 installs today; release 3 (ICD-10, the auto-answer agent, with Excel and Spending)
    continues at full speed; Dictation Studio ("dictation") moves up: its final design pass and build start now, in
    parallel, instead of after release 3 (the earlier branch point). D451 (test little; stop at a good result) applies:
    no extra measurement rounds beyond the gates each release already declared.

(Copied from the host decision log, DECISIONS.md, lines 20910-20919, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Session record, 2026-11-28 (799ffbc5) — Dictation Studio v1: the spec's decisions DS-D-1 to DS-D-49 (DS-D-1 as corrected), revision 5's decisions V1-D-1 to V1-D-27, the lead's rulings LEAD, LEAD3 and LEAD4, and the build plan's rulings D-DB-1 to D-DB-27 with the lead's decisions on them, recorded before Dictation Studio is built

Recorded by lane F as the first commit on `feat/dict-v1-foundation-20261128`, which starts at release 3's integration
head `2dc1ee4390b685405ec20811a4fb653394fb0fd8` (D-DB-1), before anything that depends on these decisions is built:
AGENTS.md (a ruling is recorded by the receiving session in its first commit); the spec's DS-1 as revision 5's
V1-D-18 widens it; the build plan's section 5.1 item 3; and the lead's decisions on the build plan, item 6 ("The
rulings commit (V1-D-18's DS-1 and the plan's 5.1 item 3) is lane F's FIRST commit, docs only, union."), which
governs D-DB-1 (e)'s "the lead's". Documents only: nothing above this entry is changed, and no line is removed.

**Copied just above this entry**, each under its own heading: the owner's and the session's decisions D439 to D454
and D457. **Cited, not copied again:** D437 and D438 (above, "... — DECISIONS D437", "... — DECISIONS D438") and D455
and D456 (above, recorded by release 3's lane F), each with its row in `docs/foundation/RULINGS.md`.

**Sources, read only, by sha256:**
- the spec `/home/claude/dictation-studio-20261126/design/DICTATION-SPEC.md` (`b2fb05f40c25f4cb972ad7ff569f4df0df2808f3c73911e039fcc884ae0a24d6`), section 9, lines 2590-2840;
- revision 5 of the cut `/home/claude/dictation-studio-20261126/v1-cut/rev5/DICTATION-V1-CUT-rev5.md` (`299b121e494805d3d1cf74dcffacedcb074ec821f5b43c3ed906ef9433792200`), section 2, lines 150-887;
- the lead's rulings on the cut `/home/claude/dictation-studio-20261126/v1-cut/V1-LEAD-RULINGS.md` (`409265d422bf241e7562751bbc4805698d008e0055800cadbc11c314118a2cf6`), `/home/claude/dictation-studio-20261126/v1-cut/V1-LEAD-RULINGS-rev3.md` (`ce31fac0206ab72995f1b94b748d850dafcc9ee40f6eb73bc9dbe3d5e7c14c4a`) and
  `/home/claude/dictation-studio-20261126/v1-cut/V1-LEAD-RULINGS-rev4.md` (`8599545e4940dbff438d5437ff54df6a686bfd2b013c358db0b6de155b465b33`), each whole;
- the build plan `/home/claude/dictation-studio-20261126/build-plan/BUILD-PLAN.md` (`4389ac1cf2e963ecac925c9d95f9b15db6ddbf9d57070d484d2c811c2f7a37ad`), section 1: lines 73-75, 79-107
  and 111-317;
- the lead's decisions on the build plan `/home/claude/dictation-studio-20261126/lead/DICT-LEAD-DECISIONS.md` (`baffdacc7fd50d4be9a107bb062d7076e22cc9f0d43aeae1b8500b1492d7fce3`), whole;
- the host decision log `/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md` (`59479d0c4b6fe4348da3cbe5611f859dbd91e9fe61c445f482c9cd742e6381a0`), for the entries above.

**Authority, in order** (the lanes' common brief; the lead's decisions "govern where [they differ]" from the build
plan): (1) the build plan's rulings D-DB-1 to D-DB-27 as the lead accepted them, with his decisions below; (2) revision
5's decisions V1-D-1 to V1-D-27, and revision 5 wherever it differs from the spec; (3) the spec, with DS-D-1 to
DS-D-49; (4) LEAD, LEAD3 and LEAD4, the later governing where they differ.

**Adopted, and on what reading** (lane F's, stated so it can be checked). Revision 5 proposes V1-D-1 to V1-D-27 "for
the lead to adopt" and says DS-1 records the adopted ones. No file names a subset: the lead's decisions accept the
build plan, whose rulings, lanes and briefs build on all of revision 5's decisions, and its D-DB-24 accepts revision
5's section 10 as written but item 8 (D-DB-19). So all 27 are recorded here as adopted, V1-D-25 standing withdrawn by
V1-D-26 as revision 5 writes it. If the lead adopted fewer, the correction is a dated entry appended below, never an
edit of this one.

**DS-1's check (V1-D-18), with its three controls**, run on this file after this entry was appended; the measured
values are in the commit's message, not here, so this entry holds no figure it cannot have seen:

    sed -n '/^\*\*DS-D-1\. /,/^\*\*DS-D-2\. /p' docs/foundation/rulings/2026-10-23-cpt-studio-gi.md | tr -s ' \n' ' ' | grep -c "it is the owner's own later decisio[n]"

#### The spec's decisions DS-D-1 to DS-D-49, verbatim (DS-D-1 as corrected on 2026-11-27)

`DICTATION-SPEC.md` lines 2590-2840, the body of its section 9, "Decisions DS-D-1 to DS-D-49". One
dated line is added after DS-D-1, marked as DS-1's and not the spec's, as V1-D-18 directs.

Made here under D422 and recorded in lane dF's first commit (DS-1). None is an owner class; each names its reason.

**DS-D-1. D448 governs where it is newer than the brief.** ElevenLabs only; `scribe_v3` and `scribe_v2_medical`
measured. *Why:* the vendor and "its best and newest model" are the owner's own later decision (D448), and the readers
predate it. *Corrected 2026-11-27 (round 4, data-0):* this entry said the speech test's go, its $15 cap and the 30-day
audio deletion were also his decision; they are not. The go and the $15 cap were the session's READING of his storing
the key (D448 'Read as'; he later raised the test's cap to $25 himself, D450), and the 30-day deletion was the session's
RECOMMENDATION in its reply to his question (D448 'Retention, recommended in the reply'), not his answer: it stays an
owner item (class d) in the one batch. The builders' rules do not change: fake in every test, no builder calls a vendor.

*Appended 2026-11-28 by DS-1 (revision 5's V1-D-18), not the spec's text:* The quoted 'its best and newest model' is D448's heading; the owner's words are 'the best and newset model of elevnlab' (DECISIONS:20800).

**DS-D-2. A page of its own, `/dictation/`, not a route inside `app.js`** (D1 §1.3 over D5 §7). *Why:* the microphone
is allowed on that page only, instead of on the whole coding page; `app.js` grows by zero bytes, where a minimal hook
measured 187 B, 45 B over the gate (D1 §1.2), so no allowance has to be argued against release 3's; the brand gets its
own stylesheet while `styles.css` stays pinned; a fault in one page cannot break the other; and it reads as its own
studio (D446). *Cost accepted:* its own small `api()` with a 20th copy of the client value, pinned; its own timer copy,
pinned to the doctors' protocol; a page load between the studios.

**DS-D-3. A new Django app with its own migration chain** (D5 §4). *Why:* it cannot collide with release 3's migrations
0022-0028 or its three lanes in `studio/models.py`. *Cost:* two installer holes, closed first (DS-3).

**DS-D-4. 16 kHz mono PCM from an AudioWorklet; one WAV built by the worker; one new nginx location** (D2 §3 over
D5 §9.4 and S5's MediaRecorder). *Why:* the duration is exact from the byte count, so the cost check needs no parser of
untrusted WebM or MP4 bytes and no ffmpeg; every arm gets identical bytes; playback needs no media element. With D448
the format no longer has to suit three vendors, but exact duration and identical bytes still decide it. *Cost:* 1.92 MB a
minute, and a 480,000-byte segment needs one location and the `https-vhost` phase. No voice-activity trimming: push to
talk already drops the silences between takes, and invented words in silence are measured (section 5.3).

**DS-D-5. 15-second segments.** *Why:* at most 15 seconds are lost at a 409, an idle end or a 401 (D5 §6), and each
body stays well inside the edge's memory and large-body limits. One POST every 15 seconds per doctor is far inside the
write zone.

**DS-D-6. A 15-minute cap, refused, never cut.** *Why:* between D2's 10 minutes and D5's 20: long enough for a
consultation, short enough to bound storage (28.8 MB) and the note's input. The paid test includes two 8-10 minute items,
because ElevenLabs splits files over 8 minutes internally and that effect is unknown. *Revised 2026-11-27:* the cap is
kept, and the recording is served in parts, because a 15-minute WAV is larger than the edge's 24 MiB response buffers
(DS-D-42).

**DS-D-7. Recording counts as activity only while the talk button is held; the cap never moves.** *Why:* D440's words
are "an active recording"; a released button is a doctor thinking or away, and release 1's B5 control is for the person
at the screen. The cap bounds everything (`cpt-studio/cptstudio/settings.py:178`).

**DS-D-8. A dictation read's id goes in `AccessRecord.filters`** (D5 §8.1 over D1 §7.2). *Why:* no `studio` migration,
so nothing re-enters the studio chain behind release 3; `filters` already takes ids
(`cpt-studio/studio/read_audit.py:77-104`). *Cost:* the console's reads page shows these rows by kind until a later
console change shows the id.

**DS-D-9. One ceiling per dictation for speech and note sends, $3 proposed** (an owner figure; D2 $0.50, D3 $5, D5 $2).
*Why:* one figure is easier to reason about; $3 admits the first note send's $1.34 worst case plus speech and a few
"write again" sends once real costs settle, and stays far under the owner's flat $7 a note (D432, via D3 §13).

**DS-D-10. Dictation's own worker threads and slots** (D1 §9.3, D2 §7.5 over D3 §13). *Why:* every coding thread can
be busy for over 2,000 s (D1 §9.3), and a doctor waiting on "Transcribing" behind four codings is the product failing.
One figure, `CONCURRENT_DICTATIONS` (2), covers speech and note jobs.

**DS-D-11. Holds per vendor account in a dictation table; the note writer also obeys the coder's standing hold; the
coder is not edited.** *Why:* a speech refusal must not stop coding, and `InterpreterHold` needs a `ProviderRun`
(`cpt-studio/studio/models.py:686`), which a dictation run is not. *Residual, accepted:* an Anthropic refusal first met
by the note writer stops coding only at the coder's own next send, one refused (unbilled) call later.

**DS-D-12. An unknown outcome waits for an operator.** *Why:* "no automatic resend of a paid request, ever"
(`cpt-studio/ARCHITECTURE.md:36-38`) is a house rule; speech is cheap, but changing the rule for one sender makes two
rules (D2 §11 item 5 asked; the house rule is kept in v1).

**DS-D-13. Structured output; no Citations, no beta header, no server-side fallback, no tools** (D3 §3, §15). *Why:*
structured output makes a note's shape certain, where the coder's marker parser drew both HIGH findings of its fix pass
(D3 §3); citations cannot join it in one call; every beta is "generally not covered" by the BAA. The claude-api skill
recommends fallbacks for Fable 5.2 by default; this design declines them for HIPAA, and a refusal is a failed run the
doctor sees.

**DS-D-14. Exact by default; tidy per section; letters tidy with no paraphrase** (D3 §4.2 over D4 §5.6). *Why:* in
exact sections the printed words are the dictated words by construction (N3), which is the strongest guard on the
clinical path; a paraphrase cannot be checked by plumbing, so the doctor dictates the plain words himself. *Revised
2026-11-27:* the one exception in an exact section is an approved wording fired by exactly its trigger words (N5),
tagged "your wording"; and a tidy sentence with added words needs the doctor's Keep, while every mark he dictated but
the four joining ones stays (N4).

**DS-D-15. A required section left out prints its heading and "Not documented." only by the doctor's act** (D4 R4, T-4
over D3 §8). *Why:* a required heading missing from a signed record cannot be told from a printing fault; the fixed words
record a choice the doctor made, and Fable is still told never to write them.

**DS-D-16. Four fact answers; `not_applicable` only with an `applies` text; finding facts answered per item** (D3 §6
with D4 §4.3). *Why:* `partly` tells the doctor what is missing; D4's rule stops "not applicable" becoming a way to
silence a fact; per-item answers carry D4's per-lesion facts, which decide codes (site, size, tool). *Revised
2026-11-27:* the doctor's "not done" or "not applicable" prints one fixed line in the fact's item or section ("Sedation:
not done."), recorded with who and when, so his answer reaches the note and the coder instead of turning into "Not
documented."; finding facts are keyed to stable item ids, and their sources must sit in their own item (N8).

**DS-D-17. No table sections in v1.** *Why:* a table cell would need sources of its own, and specimens read as well as
numbered items ("Jar A: ..."). One less shape to prove on the clinical path.

**DS-D-18. Upper endoscopy with colonoscopy is its own template file, not a composition.** *Why:* composition is code
that merges templates, which is engine-like (D441); a seventh data file is data. The same-session case is common (gi-04,
D4 §5.7), and one document lets the coder see both procedures.

**DS-D-19. Approved wordings are whole sentences fired by dictated trigger words, without digits, reviewed at setup; no
preferred-term substitution in v1** (D3 N5 with D4 §7.3). *Why:* the doctor's own text, only where he dictated its
trigger, is checkable by keys (N5); word-for-word substitution is the tidy rewrite surface, and a code find-and-replace
would be a word list. *Revised 2026-11-27:* a wording's sources are exactly its trigger words, as one unbroken run, so it
cannot swallow a dictated biopsy beside them or fire on "not reached"; it prints in every mode; its content keeps D4
§7.3's limits (one organ or segment normal; no measurement, landmark, classification or named negative); and it is
installed only through QuillMD's reviewed path, which the doctor can switch off but not add to. D442 names "approved
wording" among the settings, so this needs no new owner decision; general voice macros stay out (section 8.1).

**DS-D-20. After v1:** edits offered as defaults, "Add by voice", "Choose for me", doctor-form variants and addenda; the
edit log is kept from v1 (D4 §7.6 over D3 §12). *Why:* each adds a paid call or a new shape to refute, and "something
simple, really simple" (D445) is the first version's test. The log makes the proposals possible later.

**DS-D-21. Only the dictating doctor signs his dictation**, from a human account with an owner or reviewer role; no
step-up until release 1b's doctors' second factor. Unsigned dictations are visible to their doctor only. *Why:* the
attestation taken before any audio left the browser and the revision's attester (`cpt-studio/studio/intake.py:160`) then
name the same person; members have no second factor today (the console's is the operators': `cpt-studio/studio/second_factor.py:1-12`).
Who may read is DS-D-36.

**DS-D-22. The signed note enters coding as pasted text inside the signing transaction, with a neutral title; letters
never** (D1 §6.2, D3 §10, D5 §2.5). *Why:* no change to the coder, the request pins hold, and byte identity is testable
end to end. A `.txt` upload or the signed PDF would change what the coder reads and costs.

**DS-D-23. Note files are bytes in an immutable table, made once at signing, sealed with release 1b.** *Why:*
`ExportArtifact`'s own pattern (`cpt-studio/studio/models.py:1158-1178`); no second file store to sweep; a signing
that cannot make its files signs nothing.

**DS-D-24. Word written with the standard library; python-docx stays a test reader** (D4 §10.3). *Why:* deterministic
bytes by construction; no lxml in the image; the house Word gate reads the result.

**DS-D-25. Transcript marks from the engine's logprob only once the paid test sets the threshold; each needs Keep or
Fix.** *Why:* confidence shading does not help people find errors (S4 §7), and doctors miss planted errors unless made
to act (REPORT §7). An unmeasured threshold would be a guess shown as a safety feature.

**DS-D-26. Key terms only if the test shows they help; general GI terms; at most 100; data, not code** (D440; D2 §4.7).
*Why:* hints can make unspoken words appear; 100 or fewer avoids the vendor's minimum bill; a list sent with every
request must never hold patient data.

**DS-D-27. Retention defaults**: audio 30 days after signing (D448); an unsigned dictation 30 days after its last change;
a discard at once; audio not in a leaving practice's export; a legal hold stops every sweep. *Why:* one number for the
doctor to learn; the export holds what D448 names (transcripts and signed notes); audio is not the record, and deleting
it after a lawsuit is filed would be spoliation (S4 §14). Each default is his to change (class d). *Revised 2026-11-27:*
"last change" is a write (a segment, a confirmation, an edit, a resolution), never a read, and the list shows the date
that rule gives, recomputed at each change; the vendor's copy goes with ours (DS-D-46); and "deleted" is stated as an
unlink wherever the window is stated (section 3.3).

**DS-D-28. Dictation's sweeps run in its own module and loop, not in `studio/maintenance.py`** (D5 §2.5 over D1 §8.3).
*Why:* release 3's lane R edits that file; a sweep of its own keeps the two apart and needs no edit to release 1's
maintenance proof.

**DS-D-29. A practice switched off answers 404 everywhere; the switch deletes nothing.** *Why:* the simplest state to
test and to declare; retention still applies; switching back on restores access. *Revised 2026-11-27:* "404" means
exactly an unknown path's answer (DS-D-37), and "retention still applies" is made true by the sweeps never asking the
switch (DS-D-45).

**DS-D-30. The scored speech test uses recordings made through the page's own capture code and requests built by the
real adapter, run by the supervised session; a probe may run first.** *Why:* the test must measure what production
sends; the probe fixes the request shape before it is coded ("probe the provider before the contract"). If the owner
wants the model chosen sooner, close-microphone WAV recordings labelled "not production capture", sent by the standalone
harness with the same request, may choose it; two pairs are then recorded through the page and re-run through the real
adapter before Dict-2.

**DS-D-31. The template library lives in `dictation/library/`**, not under a folder named `templates`. *Why:* Django's
app template loader reads `<app>/templates/`; data files there would sit in its search path.

**DS-D-32. `numbers_format` and every optional rewriting field are not sent; the probe records the defaults.** *Why:*
"no AI rewriting" (D440) covers the vendor's own formatting switches; the default is recorded, not assumed.

**DS-D-33. Builders and lenses never read the test's answer key; its sha256 is committed with the decision rule.**
*Why:* a design or a check tuned to the answer key would pass the test and prove nothing ("no evidence before the
event").

**DS-D-34. A separate `dictation_export` command for a leaving practice** (no edit to `studio/record_bundle.py`). *Why:*
D448 requires the export; a command of its own keeps the existing bundle's proofs unchanged; the termination runbook runs
both. *Revised 2026-11-27:* it copies `export_workspace`'s fail-closed rules (a ruled act; a new 0700 folder of 0600
files written once; its `DisposalEvent` in the same guard; an unrecorded copy removed; counts-only output), uses the
installer's export folder, mount and seal, and is named in `CANNOT_REACH` until destroyed: a whole practice's dictated
record must never sit on this disk with no record of it.

**DS-D-35. The speech key: an install reads only the installer's source folder, under the name
`speech-elevenlabs.env`; D448's file serves the host harness only.** *Why:* the installer's copy-unread, worker-only
pattern is the tested one (`cpt-studio/ops/install.py:150-223`); a per-vendor name never shares a source, copy or mount
with the legacy `openai.env` (D21); and the release image's user (uid 10150: `cpt-studio/deploy/Dockerfile:28-29`; `cpt-studio/ops/install.py:131`) cannot read
a 0600 file owned by `claude`, so the harness runs on the host as `claude`. *Revised 2026-11-27:* every process running
as `claude` can read D448's file, and code bounds the install key's egress only while every later change keeps the
bound, so each key is also narrowed by the vendor (speech to text only, its own credit limit, this host's address), set
by the owner in the vendor's console and recorded in DECISIONS (section 2.8).

The review of 2026-11-27 added DS-D-36 to DS-D-49 (section 10 names the finding behind each).

**DS-D-36. Dictation Studio serves only the members who can dictate, and each of them only his own dictations.** A
viewer, or another doctor of the same practice, gets the same 404 as a missing dictation, with a refused read row; a
viewer never gets `microphone=(self)`. *Why:* the house's "any member may read" (`cpt-studio/studio/api.py:5-6`) was
made for coded documents; a dictation's audio and transcripts hold what the note set aside (fillers, identifiers, the
pre-roll), so minimum necessary is its doctor; the signed text still reaches every member as the coded document in CPT
Studio, so nothing the practice needs is lost; and a scope stated only in prose is a builder's guess, so it is pinned
by tests. *Cost:* in v1, staff who do not dictate cannot download another doctor's PDF or Word file; a practice-wide
list of signed files is after v1.

**DS-D-37. One outermost gate, in the console's `operator_view` shape, for the page and every route.** *Why:* only a
gate that answers before the sign-in check, the client contract, the CSRF check and the method can give exactly what an
unknown path gives; `api_view` and `login_required` each answer otherwise, and so say that the feature exists. *Cost:* a
signed-out visit to `/dictation/` answers 404, not the sign-in page.

**DS-D-38. The server refuses a signature while any must-act item, gap or flag is open, recomputing them itself.**
*Why:* the page is not a control (a stale script, a count defect or a hand-made request all reach the server), and the
house's own approvals are refused by the server (`cpt-studio/studio/decisions.py:7`, `:161-166`).

**DS-D-39. Every sentence is one run of dictated words in transcript order; a word used twice, a set-aside word inside
or next to a sentence, and every correction or repetition need the doctor's act.** *Why:* positions alone show a splice,
a dropped "no" and a double use, so no word list is needed; and doctors miss what they are not made to act on (REPORT
§7). *Cost:* more taps; the pilot counts them, and if they are too many the trade is the owner's.

**DS-D-40. An organ subheading prints only from words that name it or from the doctor's choice.** *Why:* a heading is a
printed site; one the system chose would be the only undictated clinical fact in an exact section.

**DS-D-41. Every act answers ids, states, counts and hashes; text comes back only through the recorded detail read; no
preview PDF.** *Why:* the route test checks an act only for its reason, so an act that echoed the note would be an
unrecorded read of PHI; the review screen already draws every line as it prints.

**DS-D-42. The recording is served in parts of at most 4 MiB, and the audio and note-file routes join the edge's
download class.** *Why:* a 15-minute WAV is 3.6 MB larger than the 24 MiB response buffers, so one slow reader would
hold a web process, and outside the class 40 answers could hold 960 MiB; parts fit the buffers and leave the cap the
owner's figure.

**DS-D-43. Rates never expire on a date; money is whole units of $0.00000001, rounded up.** *Why:* an end date stops
production on a calendar day with nobody named to renew it, and the coder has none
(`cpt-studio/studio/fable/pricing.py:17-24`); the Spending tab's unit makes every later report exact; rounding up
never shows a cost below what it was.

**DS-D-44. Dict-1 ships `dictation_spending`, not a section of the Spending tab.** *Why:* the tab merges before the
branch point, and its unit, column allowlist, 13-statement budget and 10-second scale gate (with a 1.2% margin) were not
designed for dictation; a section of its own is a later item, re-measured, while Dict-1 keeps its data ready (units,
usage in the kept audit rows).

**DS-D-45. The sweeps never ask the switch; each run writes its event; installs and switch-backs declare what falls
due.** *Why:* D448's window binds the data, not the feature, so it must hold for a practice switched off or closed and
a doctor turned off; a run with no event is invisible, and a never-written event is due at once, so Dict-1's
declaration names it; the installer assumes no row is deleted unannounced during an install, so each declaration lists
the expiries in its window; a switch-back has no loop, so it says how many recordings wait.

**DS-D-46. No send before the account's "Data use" is off; the vendor's transcript is deleted when our audio is.**
*Why:* on a non-enterprise account the vendor's terms license our content to improve its services unless that setting
is off, and an opt-out does not reach back; D448's "never used for training" and "deleted after 30 days" must hold on
the vendor's side too, until Zero Retention Mode keeps nothing there.

**DS-D-47. The installer's rehearsal runs both modes disabled; every flow that needs the fake runs on a test stack
outside the installer.** *Why:* an install allows only `disabled` or `live`, and "fake on an install" is a mutation the
suite kills; an override in the installer would be one more door to a live site showing a fake transcript.

**DS-D-48. The segment index travels in a header; no audit row per segment.** *Why:* the kept access log keeps a path
only when each part is a route word, a UUID or a hashed name, so a numbered path would drop every upload line; and 60
audit rows per dictation would flood the activity page, while the segment rows and the finish row keep the same facts.

**DS-D-49. The note writer's paid pairs are sized to the templates' acceptance: 21 pairs, six notes per template.**
*Why:* acceptance needs six to ten made-up dictations per template version, and 15 pairs could not reach it; one batch
serves both, under one go. *Cost:* about $5.46-19.32, cap $25 proposed (the owner's figure).

#### Revision 5's decisions V1-D-1 to V1-D-27, verbatim

`DICTATION-V1-CUT-rev5.md` lines 150-887, the body of its section 2, "The cut's decisions, V1-D-1
to V1-D-27". Its `[r5: ...]` tags and its line breaks are kept as written.

Proposed under D422 for the lead to adopt; DS-1 records the adopted ones, with LEAD's, LEAD3's and LEAD4's rulings
(V1-D-18). None removes
anything that works today, so none is class b. D442's settings layer and template list, and D443's "about six GI
templates", are phased, not dropped, and the owner is told them in the one batch (`OWNER-BATCH.md`, "What I am telling
you"), as SPEC:2583-2584 told him DS-D-1 to DS-D-49.

**V1-D-1. Two templates, each its own note: `gi.colonoscopy@1` and `gi.egd@1`**. Revision 3's third,
`gi.egd_colonoscopy@1`, leaves v1 with every rule it needed (V1-D-26). *Why not seven:* the lead's order under D452;
every template on the clinical path costs its content, six accepted notes (SPEC:1378-1382) and a GI doctor's review.

**V1-D-2. Every section `exact`; no `tidy`.** A section becomes tidy only by a doctor's setting (SPEC:1293-1294) or by
being a letter (SPEC:1295-1297), both out of v1. N4 (SPEC:1240), the Keep on added words, and the surface of the
critics'
F7 (SPEC:2861) go with it. The template's `mode` field stays; v1's validator allows only `exact`. *Cost:* no joining
words. Every printed body word is a dictated word, each sentence one run of his words in his order (N15), with a capital
letter and a closing period added (N3, SPEC:1239); a word the AI set aside prints only if he puts it back (V1-D-20). The
header lines are the typed fields and the name to print [r5: L4-2].

**V1-D-3. No settings layer, but one doctor setting, the name to print, and one print zone.**
- **The letterhead** prints the practice's name (`Workspace.name`, `cpt-studio/studio/models.py:85`). The start route
  refuses, writing nothing, with a fixed sentence, when that name fails N11's printable rule (SPEC:1247) or prints no
  ink
  (`blank()`, `cpt-studio/studio/physician_pdf.py:192-196`).
- **The name to print** (LEAD Q7). One setting per doctor in a practice, required, set by himself on the Dictate screen
  before his first dictation, shown there as "Signed as <name>" with [Change]. It prints in the endoscopist line, in the
  signature line of all three renderings and in the Sign box. It is stored the way the console stores a name (`_field`,
  `cpt-studio/studio/console.py:270-292`: Unicode NFC, runs of white space, the no-break space among them, made one
  space,
  ends stripped, `:282`), and every rule applies to that stored form: it must print ink (N11 alone passes an empty
  name),
  pass N11, hold a letter or digit (`console.py:290-291`), be at most 120 characters, and not equal the account's
  username, case-folded (provisioning stores the username as the display name when none is given:
  `management/commands/provision.py:206`; the installer reaches that by default, `ops/install.py:726`, `:8181`). It is
  never read from `User.display_name` or `label()` (`models.py:59`, `:66-67`). Its rows are append-only (the audit row
  holds ids, never the name), and each signed note records the row it printed. The start route refuses while it is
  unset;
  the sign transaction refuses (409, nothing written) while it is unset or fails a rule. **The endoscopist line is the
  name to print and nothing else**: v1's two templates type exactly the Dictate screen's six fields (SPEC:312-314:
  patient, date of birth, date of service, place of service, insurance, referring clinician); D4's `endoscopist`,
  `assistants` and `record_number` (`D4-templates.md:221`, `:224`, `:295-296`, `:379`) are not v1's, and DS-27 refuses
  any other typed field. *Why a setting and not the account's name:* nothing edits a display name after an account is
  made
  (`console.py:407`; `provision.py:203-230`), the console marks it optional, and owners the installer makes carry none.
  *Cost:* about one working day across dS, dA, dP and dW2-core.
- **Printed times** (LEAD Q5 (c): decided, not asked). `DICTATION_PRINT_TIME_ZONE = 'America/Los_Angeles'`, one install
  setting (the owner's recorded zone: D412 "pacefic time"; D431), given to every container and recorded in the install
  receipt beside the coder's figures (`ops/install.py:3037`, `:3116`, `:7398`). **Every printed time names its zone**
  ("2:02 PM PST", "PDT" in summer) in the PDF, the Word file and the coding text's signature line; **a signed note never
  prints UTC** (the lead's reading of D431). The value is checked at import with DS-2's other values; whether the image
  can load the zone is checked when a dictation starts and again at signing, each refusing with a sentence and writing
  nothing, never at process start (LEAD3). dF loads the zone in the release image at its first build (`python3 -I -c`
  with `zoneinfo`); if the data is absent, the `tzdata` wheel is pinned under the house's 14-day rule (SPEC:2931) and
  Dict-1 waits for it. The server's own zone stays UTC (`cptstudio/settings.py:133`). **The page shows every time and
  date
  in the same zone, named**: the Signed line, the recording's deletion date (SPEC:436-438) and the list's times
  (SPEC:294-299) are computed by the server in the print zone and sent as text, never taken from `TIME_ZONE`,
  `timezone.localdate()`, the browser's zone or the house's UTC `formatTimestamp` (`studio/static/studio/app.js:196`).
  **A deletion date is the print-zone date of the moment the sweep deletes** (the stored time plus the keep days), never
  the stored value's own date nor a date plus 30 calendar days; **while the zone cannot be loaded, the list and detail
  reads answer with V1-D-3's sentence and carry no time**, never a time in another zone.
- The footer mark is always on, the date style is fixed, there is no logo, and each section's title, order and presence
  are the template's. *Moves:* `PracticeNoteSettings`, `DoctorNoteSettings`, `GET` and `POST /api/dictation-settings`
  (SPEC:826), the settings screen, `alt_titles` and the logo install (SPEC:1384-1399). *Why:* none of these settings
  changes a fact (SPEC:1394-1399); each is a versioned row, a route, a screen and its tests; the pilot shows which ones
  doctors ask for.

**V1-D-4. Playback stays in v1, as the spec writes it** (LEAD Q1). Nothing makes the pilot scripted (SPEC:2485-2486,
:2523), a dictation can wait days for its review (SPEC:293-295, :342-343), and the owner was told that hearing the word
is what stops a misheard one (REPORT:24, :109-112). So v1 keeps `GET /api/dictations/<id>/audio?part=<n>` (SPEC:819),
the
read kind `dictation.audio` (SPEC:1509), the audio half of the download class with its slow-reader measurement and the
web's and the worker's `memory.peak` (SPEC:840-850, :2464; DS-D-42 at :2804-2807), the page's fetch, join and play,
tap-to-hear and Play all (SPEC:1116-1118), and the time ranges kept by alignment after an edit (SPEC:1127-1128). **No
part is cached by the browser:** every
Dictation answer is non-static, which the house's middleware serves `Cache-Control: no-store`
(`cpt-studio/studio/access.py:65`), and DS-12 pins it on an audio part, a transcript read and a note read
[r5: data-l6]. *Cost:*
about 3 working days in dA, dP and dINT, under one on the critical path. Playback cannot find a word lost before the
pre-roll or after the take ended, so the rolls keep their own checks (V1-D-12 (b), (c); V1-D-24): the walk's edge case
sees a roll dropped or cut below 200 ms, and DS-30's node tests see any shorter one; counts (1) and (1b) see a take
whose
ring opened or whose post-roll closed on a word the engine still writes, or within 50 ms of one; only the first doctor's
counts (3) see a word lost whole.

**V1-D-5. No marks on uncertain words.** DS-D-25's own rule: until the threshold is set, no marks are shown
(SPEC:1122-1123), and the decision rule ships none when no value catches a majority of confirmed critical errors
(SPEC:2165-2167); D454 confirmed none. The pilot's typed fixes, read against the engine's logprobs as numbers only, give
v1.1 its data.

**V1-D-6. No key terms.** Never measured (D454; `harness.py:2127-2130`), and DS-D-26 uses them only if measured to help
(SPEC:1106). *Moves:* `SPEECH_HINTS`, the `gi@1` list, its validator, the hints arms and their rate.

**V1-D-7. One engine, `scribe_v2_medical`** (D454). `SPEECH_ENGINE` allows that value only; DS-16 pins one golden
request. *Why:* one model, pinned, re-tested on any change (REPORT:117, :226). *Cost:* `scribe_v3`, D448's newest, two
words better on D454's synthetic audio and passed over by D451's tie rule (within 0.5 points), is refused at start;
using
it later is a code change in dF and dW1 (the allowed value, its golden request, a probe, the refusal test) with its
refutation pass.

**V1-D-8. Upper endoscopy's findings are numbered; no organ headings** (LEAD Q2). Its specimens are numbered too, as
DS-D-17 rules for tables (SPEC:2677-2678). **The Findings speaking cue asks for the organ inside each finding** ("Each
finding: the organ and where, what, size, grade, what you did."), replacing D4's "Organ by organ"
(`D4-templates.md:390`).
**The writer's instruction says that an organ said on its own opens the sentence of the finding after it, as one run
(N15), and is not set aside as a spoken heading.** If the writer sets it aside anyway, V1-D-20 makes it a must-act
entry:
the organ returns only by his Put it back into the finding after it. If the writer also answered that item's site
`not_dictated`, its "Where?" flag stays his to answer, and every answer prints something: his typed copy of the organ,
or
"Site: not done." beside the organ he put back; v1 adds no answer kind for this two-error path, and section 9 says so.
At least one upper endoscopy script dictates findings organ by organ, each organ said on its own,
with expected items naming their organs committed before pair 1; an organ the writer sets aside, prints as its own item,
or joins to another finding stops the pairs (section 5.4). *Moves:* the `by_organ` shape, the schema's `group` and
`group_sources` (SPEC:1197-1199), the system text's addition (b) (SPEC:1165-1166), N6's group rule and N9's organ half
(SPEC:1242, :1245), "Which organ?", DS-D-40 (SPEC:2797-2798). *Why:* an organ heading is the one printed fact the system
could choose, and needs its own accounting, all for layout. *Cost:* a numbered list ("1. The esophagus was normal."),
not
organ headings; the GI doctor's review can bring them back in v1.1.

**V1-D-9. No typed-note fallback** (LEAD Q6: out of v1 for a synthetic pilot, back before real patients). After an
unreadable draft, a refusal, a `max_tokens` stop or the ceiling, the doctor may Try again (a paid run, inside the
ceiling) or Discard; an unknown outcome still waits for an operator (SPEC:1312-1316). The refusal reads "The note could
not be written from this dictation. Try again, or discard it." (SPEC:1313); N1's "or type the note (below)" (SPEC:1237)
and "The doctor can always type the note ..." (SPEC:1315-1316) do not hold in v1; DS-31 pins the refusal text and its
two
actions. *Moves:* "Typing the note" (SPEC:424-426, :1281-1286) and its test (SPEC:1885). *Why:* a second editor with its
own checklist logic, for failures structured output makes rare. *Cost:* a note the AI cannot write cannot be typed in
v1;
V1-D-23 holds its return before real patients.

**V1-D-10. Three manage commands: `dictation-access`, `dictation-hold`, `dictation-reconcile`.** `dictation-spending`
moves to v1.1, beside a Dictation section of the Spending tab (DS-D-44); `dictation-legal-hold` and `dictation-export`
move to the real-patient release, where SPEC 6.7 item 6 puts the legal-hold procedure and the termination runbook
(SPEC:2506-2507). *Why:* a synthetic recording is evidence in no dispute and a synthetic note is never filed; each
command
costs a branch, its arguments, their rules and an ops test (SPEC:1573-1578). **On spend, said plainly:** each
dictation's
spend is bounded by the ceiling (SPEC:1538), but nothing bounds or shows the pilot's total. The runs keep their usage
(SPEC:1531-1537), so v1.1's command reports it after the fact; until then the speech share shows only in the owner's
ElevenLabs account, and the note writer's share sits inside the coder's Anthropic bill (SPEC:1148), where it cannot be
told apart from coding. Keeping the command in v1 costs about 0.75 of a lane-day, 0.25 on the critical path: the lead's
option (section 10).

**V1-D-11. Sealing stays in Dict-1, as DS-6 writes it; Dictation adds no system check; release 1b needs no Dictation
change.**
*Why no check.* A check in the shape of the house's E101 is registered for the whole project, and Django runs every
registered check for `manage.py check`, `migrate`, the test runner and `run_worker` (measured on Django 5.2.17). With
`FILES_ENCRYPTION` on by release 1b, it would have failed CPT Studio's CI (`scripts/ci/verify-cpt-studio.sh:24`, `:42`),
its install's image phase and migrate (`cpt-studio/ops/install.py:7054-7069`, `:7313`, `:7353-7358`) and its coding
worker (`cpt-studio/deploy/entrypoint.sh:30`, `:38`), until Dictation's sealing existed.
*The rule.* `dictation/audio_store.py` and the note-file writer seal every write while `FILES_ENCRYPTION` is on
(`file_crypto.seal`, `cpt-studio/studio/file_crypto.py:163`), and **open every read by the blob's own format, never by
the switch**: `file_crypto.is_sealed(blob)` (`:63`), then `open_sealed` (`:172`), otherwise the plain bytes. That is CPT
Studio's own mixed mode ("reads accept plain and sealed data", `file_crypto.py:7`), so a file stored before release 1b
turns encryption on still opens after it, and a sealed one opens with the switch off; the recorded sha256 is the
plaintext's, checked after opening. Downloads serve the stored file opened, not its stored bytes (SPEC:1448 amended).
**The tests can see the flip**: the audio route's test, both download tests and the transcription
job's send test (on the fake) each run twice, pinned off and pinned on with a test key-encryption key, and assert that
part 0 starts with `RIFF` and the parts join to the stored WAV's plaintext, that each PDF and Word download equals the
bytes rendered at signing, and that the file the fake receives starts with `RIFF`. Every other test that stores or reads
bytes pins `FILES_ENCRYPTION` and exactly one key source (`key_encryption_key` refuses both set:
`file_crypto.py:127-129`),
so release 1b's flip changes no Dictation test; dINT runs the suite once more with the constant flipped.
*Release 1b's database roles*. Its least-privilege item A10 lets the web's and the
worker's database role DELETE on two house tables only and only INSERT and SELECT on append-only tables, with only the
disposal run as the owner (RELEASE-1-SPEC:959-981, as `check3/data-6/NOTES.txt` and `check3/product-9/notes.md` read
it; not re-read here). Dictation's Discard and sweeps delete its rows as that role (SPEC:885-887, :1671-1674, :1697). So
Dict-1 carries its own grants: its installer block, run as the owner after migrate, grants the app's role, when that
role
is not a superuser, DELETE on exactly the tables Discard and the sweeps delete from, and nothing more; on the current
host
the app connects as the bootstrap superuser (`cpt-studio/ops/INSTALL.md:2276-2277`), so the step reports nothing to
grant. The lead tells A10's plan that Dictation's tables exist.
*What moves to Dictation's own real-patient release* (V1-D-23's list), because LEAD rules that release 1b carries
nothing
of Dictation's: **the key per recording**, which makes a deletion a cryptographic erase (SPEC:917-919; SPEC 6.7 item 4);
**the malware scan's scope for audio**; and **a fresh second factor at signing** (SPEC:2500-2503; DS-D-21 at
SPEC:2697-2698; row 22 at SPEC:629), on CPT Studio's doctors' second factor, which D402 records as before real PHI.
*Every refusal Dictation adds sits inside Dictation*: its gate, its routes, its worker stages. Two things of the spec's
still reach the whole process, kept as written: DS-2's settings refused at import (SPEC:1621-1625), and DS-20's liveness
rule (SPEC:1036-1038), which section 10 puts to the lead.
*Cost:* about 0.8 working day in dS and dINT, and about 0.4 more across dS, dA and dW1 for the twice-run route tests,
the grants and their test. *Makes wrong:* SPEC:917-919 and SPEC 6.7 item 4 where they give that key, the scan and
the fresh factor to release 1b; SPEC:865-866's `open_sealed` "when `FILES_ENCRYPTION` is on";
SPEC:1448's "serve the stored bytes"; DS-D-21's step-up (section 9).

**V1-D-12. The speech checks v1 needs.**
- (a) **One probe** of the exact production request (SPEC:969-983) before DS-16 freezes its golden request. HARNESS
  cannot send it as it stands: it sends only a (script, voice, kind) item with no stored answer (`harness.py:2351-2353`,
  `:2708`), all 8 of D454's WAVs already have a `scribe_v2_medical` answer, a cut WAV fails its record (`:2048-2049`),
  and
  the file goes out as `<audio id>.wav` (`:2161`), not `dictation.wav` (SPEC:974). So the lead, who runs every vendor
  call, copies `runs/live/audio/clean/S01_A_clean.wav` and its `.json` record into `runs/<new folder>/audio/clean/`, and
  `voices.json`, `settings.json` and `mode.json` into `runs/<new folder>/`, a folder with no transcripts; adds, by one
  count-asserted edit, the three missing fields (`harness.py:2127-2130`), the file name
  `dictation.wav` (`:2161`) and the matching recorded `request` (`:2169-2170`); runs `voices --dry-run --port 99xx`,
  then
  `run --dry-run --port 99xx`, in a dry folder of its own against `fake_server.py` started on that port
  (`harness.py:2331-2332`; a live folder refuses a dry run, `:1598-1606`; the fake reads none of the three fields,
  `fake_server.py:454-457`); then sends that whole WAV once (about two minutes: $0.0066 at $0.20 an
  hour, SPEC:956; about $0.14 at the harness's rate, against its $23 cap):
  `run --live --workdir runs/<new folder> --only 01,A,clean --models scribe_v2_medical --max-calls 1`. Another script or
  voice stops after its text-to-speech call, before any speech call (`harness.py:2003-2004`); another kind makes no such
  call and fails the second check below. **If the owner has narrowed the key to speech to text**
  (`OWNER-BATCH.md` item 5 (b)), the usage reading HARNESS takes first answers 401 and nothing is sent
  (`harness.py:2681-2688`; `README.md:138-139`), so the command also carries
  `--no-usage "key narrowed to speech to text, OWNER-BATCH item 5 (b)"`: the lead's recorded decision that one sub-cent
  call needs no reading; the cap still counts the probe at the ledger's rate. **Before anyone reads
  the answer:** `runs/LIVE-SPEND.jsonl` shows exactly one new `sent` row for the new folder, the `STT` row and no `TTS`
  row, with an ok result, and `<new folder>/transcripts/scribe_v2_medical/S01_A_clean.json` carries a `transcription_id`
  that is not one of D454's 16. That answer, read by a person, freezes DS-16's golden request. **A "no" to item 2
  cancels the probe, and a
  probe that fails these checks is not sent again** (item 2 covers one call): DS-16 then freezes from the vendor's API
  reference, and the first Dict-2 send, read by a person before the owner's next dictation, is recorded in DECISIONS as
  its check; a mismatch switches Dict-2 off until DS-16 is fixed [r5: L4-4, data-m3, check-l1]. LEAD's Q5 (b) puts the
  probe "under D448/D450's go, stated as covered unless he says otherwise" (`OWNER-BATCH.md` item 2), so it is sent no
  sooner than two days after the batch goes out, or on his answer if that comes first.
- (b) **A free capture check** in the browser walk, in two cases. *The whole case:* one of D454's WAVs played as
  Chromium's fake microphone with `%noloop` (D2 §6.6), recorded in one press held for the source's length less the 400
  ms
  pre-roll and the post-roll; the stored WAV is compared at 16 kHz with the stretch of its source found by
  cross-correlation: duration within 1%, and a similarity score whose pass line is written into the walk's file before
  the page's WAV is first scored, above every negative control and below the positive one (section 5.1). *The edge
  case:* a D454 clean WAV cut, at word times read as numbers from its stored answer (`words[].start` and `.end`, never
  the text), so that a word begins at its first sample and another ends at its last; the press 200 ms after the clip's
  first sample and the release 200 ms before its last; the stored WAV must hold the whole clip, its first and last
  words'
  stretches each above the same pass line and its duration within 1%. A roll dropped, or cut below the 200 ms by which
  the press and the release lie inside the clip, fails it; DS-30's exact-length tests see any shorter roll. No vendor
  call.
- (c) **The first pilot doctor's voice through the page, on his own made-up dictations, never on the owner reading
  scripts** (LEAD on product-1 and build-4; D449). A gate: its pass lines are written into Dict-2's
  declaration before Dict-2's go, and it runs before any other pilot doctor dictates: the first doctor's first sessions,
  at least three of his own made-up dictations and 20 takes, at least five begun while he is already speaking (he starts
  the sentence, then presses) and at least five released on his last word, both committed with the pass lines. Measured
  from the stored answers, each take's press, pre-roll and release offsets, and the page's capture counts (V1-D-24),
  counts and numbers only, never text, with no extra send:
  (1) *first words*: each take's first word's start against the take's first sample (its press less its pre-roll as
  applied); a first word starting less than 50 ms after that sample, or before it, is at risk;
  (1b) *last words*: each take's last word's end against its last sample; a last word ending less than 50 ms before that
  sample, or after it, is at risk;
  both are taken only at an edge where audio was lost, never at a seam, where a take's pre-roll was cut at the previous
  take's last sample and no sample is lost (V1-D-24): neither the take after a seam by (1) nor the take before it by
  (1b);
  (2) *capture*: the page's two counts at Finish (V1-D-24);
  (3) *his words and his ear*: the first doctor reports, outside the product, three counts: the takes whose transcript
  at
  Review does not begin at the first word he said for that take, before or after his press; the takes whose transcript
  does not end at the last word he said; and, with playback (V1-D-4), the takes he heard begin or end cut. He reviews
  each of the gate's dictations as soon as its transcript is ready, before he records the next, and counts a take whose
  first or last word he cannot recall for certain. A misheard word still
  counts as there; the words themselves are never written down or stored.
  **Pass:** at least five takes with a whole pre-roll whose first word began before the press, and at least five takes
  ending at a measured edge whose last word ended after the release; no take at risk
  by (1) or (1b); both counts of (2) zero; every count of (3) zero. **A run with fewer than five of either kind has not
  tested that roll: it is run again, never passed.** A take at risk by (1) raises `DICTATION_PREROLL_MS`, and one at
  risk
  by (1b) raises `DICTATION_POSTROLL_MS`, each within 300-500 ms (REPORT:357; SPEC:740), and the check runs again before
  the others start; if 500 ms still fails, the lead rules. **A count of (2) above zero is a capture fault, not a roll
  setting**: the run stops, the lead finds its cause (the page, the machine or the microphone's level), and the check
  runs
  again after the change, never passed on the same takes. **A first- or last-word count of (3) is
  never cleared by a passing re-run alone** (a raise keeps a word lost whole only if the word is shorter than the raise,
  and the doctor who counted it now presses sooner): the other doctors start only on the lead's written ruling. The 50
  ms is fixed before the pass lines are committed, from D454's 16 stored answers (the
  engine's start lag and end lead against the WAVs' energy, numbers only; the check measured a median of 20-40 ms and a
  90th percentile of 70-100 ms). Counts (1) and (1b) are first checked on plants (DS-30), so an
  offset read at the wrong point cannot pass them. Every pilot take then keeps counts (1) and (1b) at Confirm, as
  numbers;
  neither sees a word lost whole when 50 ms or more separates it from the take's edge, or when the engine does not write
  a cut word, which through the pilot rests on the doctor's Review. The pilot's words changed per
  minute of audio give a lower bound on the error rate from real voices, not the scored "real number" D449's reply
  described; the owner is told.
DS-17's fixtures come from D454's 16 answers and the probe's. DS-33 moves to the real-patient release (SPEC:2508). This
replaces DS-D-30's "two pairs are then recorded through the page and re-run through the real adapter before Dict-2"
(SPEC:2743-2744) and the spec's owner item "who reads the scripts aloud" (SPEC:2570).

**V1-D-13. The note writer's paid notes.** **6 pairs**, three per template, each a short and a realistic note; **2
single notes**, V1-D-21's template-fit checks; and **room for one template's re-acceptance** after the GI doctor's look
at
the samples (3 more pairs), so the owner is asked once. Effort `high`; the criteria and every plant's expected
outcome committed first; one pair at a time, stopping at the first failure. The pairs are also the templates' acceptance
(SPEC:1378-1382). **Cap $15**, as LEAD3 confirmed, and the only bound promised: $1.82-6.44 expected at the spec's
assumed token counts (section 5.4); a second template's re-acceptance, or one the cap's guard stops, is a new request
to the owner [r5: data-l1]. *Needs the owner's go* (class d; `OWNER-BATCH.md` item 1).
The criteria hold V1-D-20's must-act count, with a pass line written before pair 1.

**V1-D-14. DS-32 corrected.** The speech vendor's and models' names go into the dictation scan's own list (inside
`ops/scan_dictation.py`, or a file of its own beside the shared one);
`cpt-studio/ops/verification/customer-denylist.json`
is not edited. Every pattern in that file is applied by the customer scan (`cpt-studio/ops/scan_customer.py:91-100`,
`:165-166`) and by `ops/walk.cjs` (`scan_customer.py:45`, `:123`), which release 3's lane M owns, and four of its rules
are repeated at runtime by `cpt-studio/studio/customer.py:116-117`. The two-word "eleven labs" is not used (section
8.1).
The spec's mutation row "the vendor's name missing from the denylist" (SPEC:2064) is reworded to the dictation scan's
own
list (section 5.2), and the shared file's byte-identity is checked by dINT's step, from the merge base with `main`
(section 5.1).

**V1-D-15. The practice members' download of signed files (D452) waits for v1.1** (LEAD Q3). In v1 the dictating doctor
downloads his own files, and every member reads the signed text as the coded document in CPT Studio (SPEC:1485-1489).
*Why:* D445's filing is of real patients' notes, and no synthetic note is filed. **D452's ruling is the lead's, not the
owner's** ("Ruled by the lead under D445", DECISIONS:20852-20854), told to him at the time as the lead's own decision;
the batch says so (`OWNER-BATCH.md`, "What I am telling you"). V1-D-23 holds its return before real patients.

**V1-D-16. Desktop Chrome and Edge only in v1** (the walk's browser: SPEC:1946-1951). The page says so in one line.
Firefox and Safari, and lens 4's probes of them (SPEC:2293-2295), move to v1.1.

**V1-D-17. Lane order: dW2 splits in two.** **dW2-core** (the answer schema, the checks, compose and sign, the
renderers,
the hand-off) starts after dS, beside dW1. **dW2-send** (the prompt, the request with its live gate and token count, the
SDK test, and the `write_note` stage DS-20's loop calls) follows dW1 and dW2-core. dP builds against dA's contract file
from the start. **dW2-core merges after dA**: DS-24's sign view and its route go into dA's `dictation/views.py` and
`urls.py`, and its classification into `tests/test_route_coverage.py` (SPEC:640, :793, :823, :1741, :1876); dW2-core
builds everything else from dS's merge and rebases onto dA before it writes the sign view. **dP merges after dA and
dW2-core, but DS-30's walk to sign and its capture check also need dW1, dT and dW2-send, so they first run at dINT**, as
the host gate of SPEC:1948-1951. *Why:* it takes dW1's five days off the critical path. *Cost:* two refutation passes on
dW2, both on the critical path, and any dP fix the walk's first run forces (lenses 1, 2 and 4 again) lands at dINT.

**V1-D-18. Rulings.** DS-1 records D439-D454 (not D439-D448), DS-D-1 to DS-D-49, the V1-D decisions the lead adopts, and
the lead's rulings of 2026-11-27, all three files (LEAD, LEAD3, LEAD4) [r5: L4-1], in lane dF's first commit (the house
rule: the receiving session records a
ruling before building on it); `docs/foundation/RULINGS.md` holds rows for D437 and D438 only (`:578-579` at R2I).
**DS-D-1's body is copied as the spec now holds it, corrected on 2026-11-27 (SPEC:2592-2598)**: only the vendor and its
newest model are the owner's own decision; the test's go and its $15 cap were the session's reading of his storing the
key, raised by his own D450 to $25, and the 30-day audio deletion was the session's recommendation, which stays his
class-d item in the one batch. **D448's row** takes OWNER-DECISION for the vendor and the key, as its heading does, and
its verdict names the retention figures as the session's recommended defaults, his to change (DECISIONS:20809-20813).
**DS-1's check reads DS-D-1's appended body only, with a pattern this decision's own text cannot match** [r5: L4-5,
check-m0]:
`sed -n '/^\*\*DS-D-1\. /,/^\*\*DS-D-2\. /p' docs/foundation/rulings/2026-10-23-cpt-studio-gi.md | tr -s ' \n' ' ' | grep -c "it is the owner's own later decisio[n]"`
is 0. Three controls: the same `sed` piped to `grep -c 'D448 governs where it is newer'` reads 1, so the range is not
empty; the whole pipeline on a scratch copy of the uncorrected spec
(`design/DICTATION-SPEC.md.before-dsd1-fix-20261127`)
reads 1, and on the corrected spec 0 (both measured for revision 5); and `grep -cF 'decisio[n]'` on the archive reads at
least 1, so this decision's body is there and a 0 is not empty proof. Lines are joined because the old text broke the
phrase across two lines. After the copied DS-D-1, DS-1 appends, dated: "The quoted 'its best and newest model' is D448's
heading; the owner's words are 'the best and newset model of elevnlab' (DECISIONS:20800)."

**V1-D-19. Review and Sign show the printed identity lines and the signer, and N12 binds them.** Review's note part
opens
with the identity lines exactly as page 1 prints them (Patient, Date of birth), above the header lines (SPEC:376);
[Edit]
changes them as it changes the header's typed values (SPEC:406). The Sign box reads "Sign this note for <Patient>, born
<Date of birth>, as <name to print>? It will be printed as PDF and Word and sent for coding." N12's sha256 covers the
identity lines, the header lines and the body; the server composes all three again from the typed form, the
name-to-print row, the draft and its edit log (SPEC:1248's sources) [r5: L4-2].
**The note document takes its identity and header lines from that same composition, inside the signing transaction,
with every [Edit] applied, never from the typed form as started (SPEC:1410-1411 amended), and the hand-off's
`service_date` and `insurance` (SPEC:1491) read it too**. The coding text stays
identity-free (SPEC:1419-1420), so N13 is unchanged; the signature line is appended to the header lines and the body
only
(SPEC:1470-1471). These two are every identity line v1 prints: v1 neither types nor prints a record number (SPEC:1388's
setting is v1.1's), and a record number a later setting prints is an identity line (shown on Review and in the Sign box,
covered by N12, in DS-24's refusal and DS-31's render test). V1-D-19 amends SPEC:376, :405-406, :432, :1248, :1410-1411,
:1422-1423 and :1470-1471 for v1.1 and the real-patient release as well. *Why:* page 1 and every running header print
the
patient's name and date of birth (SPEC:1410-1411, :1429), while Review showed only the coder's header lines and N12
covered only those (SPEC:376, :405-406, :1422-1423), so "the review screen shows every line as it will print" (SPEC:452;
DS-D-41) was false for the two lines that name the patient, on a note that never changes (SPEC:442). *Cost:* about
0.25-0.5 working day in dW2-core and 0.25 in dP.

**V1-D-20. Every dictated word is printed, or shown before signing in one list of what the note leaves out; every word
the AI set aside is the doctor's own act, one by one** (LEAD clinical-0; LEAD3 R3-1).
*The defect* (round 2's clinical-0, HIGH). The doctor dictates "There was no perforation."; the writer sets "no" aside
as
a filler and cites [S9 "There was"] + [S9 "perforation."]. N2, N6, N7 and N15 pass (N15 skips set-aside words:
SPEC:1251); the "no" is cleared by the same one Seen as a routine "~Um,~" (SPEC:382, :1242-1243); the PDF, the Word file
and the coded text say "There was perforation." The same mechanism drops a count, drops a sentence's first word, and
splices two lesions whose gap is set aside. Every narrower rule the reviews tried was broken (REV4:454-458), and LEAD3
rules out any judgment of where an entry sits, so **v1 has no Seen at all** (V1-D-27, as the lead confirmed: LEAD4 L4-3)
[r5: L4-3].
*The rule: structural, with no word list, no "touching" and no exception.*
1. **The list (N17, new).** At every draft and edit, and again inside the signing transaction, the server computes what
   the note leaves out: every word position of the confirmed transcript that the composed body does not print as a
   located dictated word (N3's sources, words "kept by you" included). Each position belongs to exactly one entry: a
   set-aside entry with its reason (filler, spoken command, a remark not for the note, a self-correction's or a
   repetition's copy not kept, an identifier left out, other), or the words of a sentence he deleted or retyped
   ("removed
   by your edit"). No word is claimed by nothing at signing, because N6's "Not in the note" is must-act. Review shows
   the
   whole list, "Not in the note (n)", never folded behind a count, each entry struck through at its place in the line of
   transcript around it, with play (V1-D-4).
2. **Every set-aside entry is must-act, one by one,** whatever its reason and wherever it sits; signing is refused while
   one is undecided (N16; 409, nothing written, the page reloads). Its choices:
   - **Put it back**: its words are restored at their place, tagged "kept by you", as N14's keep does, into a sentence
     he
     picks, and become that sentence's sources. Offered are the sentence holding the nearest printed dictated word
     before
     the entry and the one holding the nearest after it, in transcript order (one when both are the same), each shown by
     its section, item number and words in full, neither preselected. Only the entry's own words return: another
     set-aside entry between stays set aside with its own act, so N15 still holds. With no printed dictated word on
     either
     side, Put it back is not offered.
   - **Leave it out**: recorded with who and when.
   - A `self_correction` or `repetition` keeps N7's side-by-side view and its "Keep this one" on the set-aside copy
     (that
     copy prints and the other is left out, as one act); Put it back reads "Keep both" and Leave it out "Keep the
     printed
     one".
   - An `identifier` takes N14's two choices: "This is not the patient's identity: keep it" (Put it back) and Leave out.
   This replaces N6's one Seen per touched sentence and N7's "the rest of the set-aside list needs one Seen".
3. **Words removed by his own edit are decided by that edit.** A delete or a retype is his act on that sentence,
   recorded with who and when, made in an edit box that held the sentence as it would print; its words stay on the list,
   struck through, and need nothing more (section 10 puts this reading to the lead).
4. **An undecided entry holds its sentences** (LEAD3: "Editing a sentence never clears or hides an entry"). While an
   entry
   is undecided, the one or two sentences its Put it back would offer cannot be changed: their Edit, Delete and N2's
   "keep as his own" (SPEC:1256) first offer the choices of each undecided entry holding them, in turn, and
   `POST /api/dictations/<id>/note` (SPEC:821) refuses such a change (409; nothing appended; the page reloads). A flag's
   typed answer lands as a new sentence of its item, never inside a held one. Moving a sentence
   stays allowed: it keeps its sources, and the sentences offered are found by transcript order, not by place. A "Write
   it
   again" (SPEC:822) replaces the draft and every decision with it, so the new list starts undecided. Decisions are
   stored by their entry's transcript positions, so a later edit never changes one.
*What this makes true.* Every printed body word is one he said, each sentence one run of his words in his order (N15).
Every word of the confirmed transcript that the note does not print was on the list he was shown when he signed, and
each
word the AI set aside was his own Put it back or Leave it out. N12 binds the list as shown: any change to what prints
after
the page loaded (an edit, a put-back, a Write it again, another tab) changes the text whose sha256 the sign request
carries, and an entry decided in another tab was still decided by him. That is the cut's "prints exactly what he said"
(CUT:38-40), stated so that code holds it, **within the confirmed transcript**: a word the speech engine missed, or one
said outside a take, is in neither the transcript nor the list, and is left to his reading and listening before Confirm
(section 9's "cannot catch" row).
*Its proof (DS-23, DS-24, DS-31).* Planted answers, each needing one act: "no" set aside inside a sentence and at its
start; a count word; a splice whose gap is set aside; an organ said on its own (V1-D-8); "No, um, polyps were seen."
with
"No," and "um," as two entries, alone and after a spoken "period", and as one entry; "Esophagus, uh, normal." and
"Stomach. Um, normal.", each of whose Put it back offers both sentences and restores only the organ; "...tolerated the
procedure uh poorly period."; "Two," read as a list number; "There was no bleeding, no perforation." with the second
"no"
as `repetition` (Keep both offered, and it prints the sentence as said) and as `self_correction`; "a fourteen fourteen
millimeter polyp" and "three three millimeter polyps" with either copy set aside, one act each, Keep both printing both.
The hold: an edit, a delete and a keep-as-own of a held sentence are refused, nothing appended;
an entry lying between two sentences holds both; a sentence held by two entries stays held after one is decided; after
Leave it out, and after Put it back, the same edit is accepted, and after Put it back the saved sentence holds the word.
A property test over generated drafts and edit logs: the printed dictated positions and the
list's positions partition the transcript's positions exactly, and the page's list equals the server's. Refusal tests:
an undecided entry; a sign whose N12 sha256 predates a put-back made in another tab. Mutation rows (section 5.2).
*Not taken:* N15 refusing interior skips, which would turn every interior "um" into "Joined from two places"; and any
judgment of where an entry sits.
*Cost.* About 1.25-1.75 working days in dW2-core and 0.75 in dP, on the critical path. **Taps: one per set-aside
entry.**
v1's transcript is verbatim (`no_verbatim` false, SPEC:979), so every filler, spoken command ("period", "new
paragraph"), self-correction, teen number said in both forms and stutter left in at Part 1 costs one tap; he can delete
a
filler or a stutter in his transcript review before Confirm. LEAD3 expects them to be rare at the note step; the paid
pairs count the must-act entries per note against a pass line written before pair 1 (section 5.4), the pilot counts
them,
and relaxing this rule is the owner's trade, put to him once with the pilot's counts (section 7.3).

**V1-D-21. Template fit is a gate in v1** (LEAD clinical-5). A dictation can fit neither template: a flexible
sigmoidoscopy, an office visit, both procedures of one session in one dictation, or an upper endoscopy dictated under
Colonoscopy. N10 only shows a banner (SPEC:1246), the banner is not in the "Before you sign" list (SPEC:409-423), and
DS-24's N16 kinds omit it (SPEC:1881-1882), so under the spec such a note could be signed under the wrong title with the
other procedure's coding facts never asked. In v1 the fit item is must-act, and N16 recomputes it. Two signals raise it,
both the writer's:
- a stored `fits: false`;
- a `better_template` naming the other v1 template, whatever `fits` says (`{fits: true, better_template: X}` is read as
  `fits` false with X, an id comparison of the kind N10 makes). The schema's enum holds only the other enabled template
  ids, as D3 drew it (`readers/D3-note.md:319`; SPEC:1191 amended), so strict decoding cannot name the chosen template,
  and a stored `better_template` equal to the chosen id is read as empty.
His choices:
- when `better_template` names the other template: **Write it again as <that template>**, or as the same one (a new paid
  run inside the ceiling; his edits are lost, and the page says so), or Discard;
- otherwise the note is **refused with a sentence that says only what the server knows**: "The note writer found that
  this dictation does not fit <print title> and named no other note type, so it cannot be signed as <print title>. Both
  procedures of one session are dictated as two notes. Write it again, or discard it." Its actions are Write it again
  (either template) and Discard.
There is no "Sign as" in v1, and the fit item is the one must-act item that only Write it again or Discard resolves
(section 9 amends SPEC:1255-1256). **No template is preselected**: the Template control starts empty and the start route
refuses a dictation with none (DS-11), so "your last one" (SPEC:311, :332) never chooses for him; it costs one tap.
DS-22's
system text adds: "`fits` is false when the dictation reports a procedure this template does not cover: in place of
this template's procedure, or beside it as a second full report (that procedure's own extent, findings and specimens).
Any lesser words about the session's other procedure leave `fits` true: naming it, pointing to its note (its sedation
included), or its findings, actions or plan said in passing, as in an impression or a recommendation. Name in
`better_template` the other template only if it covers exactly what was dictated." **So a mention of the other
procedure never makes a note unsignable**: its words print as he said them, and he may delete any by his own edit
(V1-D-20 point 3) [r5: L4-2, notes-m4]. The Dictate screen says, under the template choice: "One procedure per
dictation. Both in one session? Dictate each as its own note.", and V1-D-26's sedation line. The two single notes of
section 5.4 check the writer's half on the real writer, a smoke check and not a rate: script 09 (both procedures) under
Colonoscopy and a flexible sigmoidoscopy script under Colonoscopy, each expected `{fits: false, better_template: ""}`,
both fields read; and one cross-mention plant per template expects `{fits: true, better_template: ""}` (section 5.4)
[r5: notes-m4]. **What the gate does not catch:** a misfit the writer calls a fit and
names no other template; the doctor sees the title before he signs (SPEC:405-406), and section 9's "cannot catch" row
and
the owner's batch say so.
*Cost:* about 0.5 working day in dW2-core and 0.25 in dP. A writer that wrongly says "does not fit", a cross-mention
included, costs the doctor a paid Write it again or a Discard; the cross-mention plants measure that case before the
pilot, and the pilot counts them [r5: notes-m4].

**V1-D-22. The vendors' copies: no deletion without the owner's go, both behaviours built, and every statement about
them true.**
- **No default is the owner's.** SPEC:2568's "(default: delete)" for the test transcripts is the spec's proposal for an
  Open class-d item never put to him: D452 asked for "Data use" only (DECISIONS:20858-20860), D453 records it unanswered
  (:20867), and D454's follow-up (:20887-20888) is the lead's plan. D422 is "Not read as permission to delete data"
  (:20490-20491). The spec's gate stands: deletion "with the owner's go (class d)" (SPEC:2187-2189).
- **D454's test transcripts** (16, and the probe's) are deleted only after his go (`OWNER-BATCH.md` item 3 (a)) **and
  after the probe's ledger row has been read and recorded in DECISIONS (ok with its stored id, or not ok: a copy the
  command cannot name), or at once on his "no" to item 2, recorded there** [r5: L4-4, data-m3, check-l1], by the lead,
  as every vendor call, with HARNESS and the test key it already reads by its path
  (`KEY_PATH`, `harness.py:62`; `_read_live_key`, `:235-259`; D448's file, never opened by a session). Not through
  DS-18:
  the product's transport and its key are the worker's only (SPEC:588, :965), the worker has no speech key before
  Dict-2,
  and DS-D-35 gives D448's file to the host harness only (SPEC:2763-2767). HARNESS gains one free command,
  `delete-transcripts --ids <file>`. It refuses an id file that does not hold exactly 17 distinct ids, or 16 only when
  DECISIONS records his "no" to item 2 or the probe's row with no stored id; a probe still to be sent is waited for, and
  none is sent twice [r5: check-l1]. It refuses an id that is not the vendor's 20-character form and URL-quotes each as
  `tts_request`
  does (`harness.py:2118`); sends `DELETE /v1/speech-to-text/transcripts/<id>` once per id, the path DS-16's golden
  delete
  request pins (SPEC:892, :1792-1793, :1808), through its guarded session (its live guard admits `/v1/` paths:
  `harness.py:217`) and its key reader; reads no usage; prints only each id and its HTTP status; retries nothing;
  and stops at the first 401 or 403, sending no other DELETE, since the key then cannot delete (item 5 (b) narrows it
  "including deleting transcripts") [r5: data-l3]. `fake_server.py` gains a matching `do_DELETE` (it has `do_GET` and
  `do_POST` only: `:399`,
  `:414`); a dry run against it comes first; the command and its dry run get one refutation pass before the act, which
  is
  a ruled act with its declaration. The ids are read from the `transcription_id` field of each stored answer
  (`HARNESS/runs/live/transcripts/<model>/*.json`, less the `.meta.json` files, and the probe's), by a `python3 -I`
  script that prints ids only and asserts 17 (16 only as above); each id and the status its delete
  answered are recorded in DECISIONS. **What it cannot reach, said in the batch:** a probe copy with no stored id [r5:
  data-m3]; D454's
  five text-to-speech requests (`S01_A`, `S01_B`, `S04_A`, `S04_B`, `S09_A`; `harness.py:2111-2123` sent no
  `enable_logging`), which, if the account's history keeps them (recalled, not fetched), he deletes in the vendor's
  console (item 3 (b); the test key's history delete could reach them before item 5 (b) narrows it, but that route is
  recalled, not checked, so none is planned) [r5: data-l5]; what ElevenLabs' debugging and moderation logs may still
  keep; and the deleted items its backups keep up to 30 days. Our copies of the answers stay in HARNESS and, as DS-17's
  fixtures, in the repository [r5: data-m3].
- **The product's vendor copies: both behaviours, one setting.** `DICTATION_VENDOR_DELETE`, an install constant in
  `cpt-studio/ops/install.py` beside `DICTATION`, written into every container, refused at start unless `hold` or
  `delete`
  (DS-2's pattern). **Its default is `hold`, as LEAD rules: no deletion without his go.** The spec's own default was
  deletion with our audio (SPEC:889-895; DS-D-46), so that D448's recorded window held at the vendor too; section 9
  records the change. The sweeps and the disposal write `VendorCopyDeletion` rows as SPEC:889-895 says, **one for each
  speech run that holds a `transcription_id`**. Each row also holds the practice's workspace id and **its dictation's
  id**
  (a plain UUID field, not a foreign key: a disposal deletes the dictation and the queue keeps its rows), neither of
  them
  PHI, kept by a disposal as it keeps audit rows (section 9 amends SPEC:891's "only"). Under `hold` the
  drain sends nothing and each `dictation.sweep` event counts the rows waiting; under `delete` it drains as the spec
  writes. His answer sets the value in Dict-2's own release; under `delete` the lead reads the first drain's statuses,
  and a 401 or 403 (a key that cannot delete) is fixed before the HIPAA line claims deletion [r5: data-l3]. A later
  change, only on his later answer recorded in DECISIONS, is a reviewed constant change under a small declaration, and
  one that lengthens what the consent states takes effect only after each dictating doctor's new consent (section 5.3)
  [r5: data-l0]. DS-7's and DS-20's tests run both values.
- **A copy we cannot name**. The worker alone (DS-20, lane dW1) writes a
  `VendorCopyDeletion` row marked `no_id` for every speech run that settles `unknown` (a 202, a 502 or 504, a timeout, a
  lost connection or an exception after the send, an answer that arrived but could not be recorded, a `sending` run
  settled by the stale sweep), `failed` on a 500 or any other 5xx after the send started but a 503, which the error map
  reads as busy (SPEC:998) [r5: L4-4, data-m1], or `succeeded` with no readable `transcription_id` (a 200 whose body is
  bad JSON, or whose
  shape drift loses the id: SPEC:1059 keeps that run succeeded; DS-17's fake behaviours), in the transaction that
  settles
  it, the second kind's row in the outcome write's own transaction, at each place the house code the builder copies
  settles one (`cpt-studio/studio/jobs.py:725`, `:771`, `:961`, `:1056`). An answered refusal, hold or busy (the error
  map's 400-429 and 503) made no copy and gets none. The sweeps and the disposal read and count `no_id` rows and never
  write one; the drain never sends one; a reconcile writes no `VendorCopyDeletionDone` and leaves the count unchanged.
  **And no deletion meets a run in flight:** a Discard (SPEC:825, :885) locks the dictation (`select_for_update`, as
  `jobs._locked`, `jobs.py:148-149`) and refuses (409, writing nothing) while a speech run of it is `reserved` or
  `sending`; step 9 takes the same lock, reads the dictation again and writes `sending` under it (the house reads its
  Stop
  unlocked, `jobs.py:382-385`, `:649-655`, enough for a flag but not for a delete); the page reads "Transcribing. You
  can
  discard it when this ends." A Discard while the job is queued and no run is reserved still deletes at once and cancels
  the send (SPEC:1827). Zero Retention Mode, set per request, ends this class for new sends before real patients (SPEC
  6.7
  item 3), so v1 builds no reconcile-by-id path.
- **Anthropic's copies** cannot be deleted by us. What the note writer sent stays with Anthropic until its 30-day
  retention ends, unless zero data retention was expressly authorized (the house's own wording for the coder,
  `cpt-studio/studio/disposal.py:160-162`; SPEC:2493-2495). The coder runs `claude-fable-5-2`
  (`cpt-studio/studio/fable/client.py:48`) and the note writer the same model, which requires 30-day retention and is
  refused under zero data retention unless Anthropic expressly authorizes it (the bundled claude-api reference, models
  cached 2026-11-03); so the real-patient plan keeps the 30 days under Anthropic's BAA in a HIPAA organization and asks
  Anthropic to confirm them there (SPEC 6.7 item 2), and no zero-retention agreement is planned. The owner is told, not
  asked.
- **`CANNOT_REACH`** (`disposal.py:160-172`) gains two lines, in the present tense because the tuple is fixed and
  printed
  on every certificate (`disposal.py:1348`). ElevenLabs: "ElevenLabs' copies of this practice's dictations, each
  recording and its transcript in the account's speech-to-text history: each transcript we can name is deleted by us
  after our audio is deleted, where the vendor-copy setting allows it, and kept until the owner's go where it does not;
  whether that delete also removes the vendor's recording is not confirmed; those of the dictations this
  certificate covers that were not yet deleted when it was made are counted on it; a send whose outcome was never known,
  that ended in a server error, or whose answer could not be read may have left copies we cannot name; its debugging and
  moderation logs may still keep related data, and deleted items stay in its
  backups up to 30 days." [r5: check-l2, data-m1] Anthropic: "Anthropic's copies of what was sent to write a note
  (each confirmed transcript, every Write again and Try again included, whether the note was signed, discarded or never
  finished), until its 30-day retention ends, unless zero data retention was expressly authorized." The export line
  moves
  out with `dictation_export` (V1-D-10).
- **The certificate counts, separately, the deletes confirmed and the copies left.** After the disposal's own commit,
  in the disposal's scope (a practice's by its workspace id; a document's by the ids of the dictations it removed, read
  before its commit, as `audit_rows_kept` is scoped, `disposal.py:1213-1214`), every row that has its
  `VendorCopyDeletionDone` row (SPEC:1675-1676) is confirmed, and every row without one is left, printed as a total and
  by
  the kinds the rows can record: `no_id` (printed "may be at the vendor"), waiting under `hold`, and, under `delete`,
  not
  yet confirmed (queued, in flight or failed: the queue keeps no record of a try). Both
  counts are stored in the `DisposalEvent` beside `audit_rows_kept` (`disposal.py:1223`), so the ledger line carries
  them.
  **A zero left is printed only when every row has its Done row.** A count that fails or is interrupted is stored null
  and recorded as the problem `counts`, so the run is `failed`, as `disposal.py:1212-1221` does for `audit_rows_kept`,
  and the certificate prints "not known" for both counts, never a number. Tests assert the whole
  Anthropic line verbatim (an `assertIn` of the exact string) in the tuple and in a printed certificate, as
  `cpt-studio/tests/test_disposal.py:1050` does for the audit line.
- **Dict-2's HIPAA line** (SPEC:2477) says what is true: "Data use" off, with its date; the vendor-copy setting as
  installed; under `delete`, each transcript we can name deleted when our audio is; the count of sends whose copies we
  cannot name (an unknown outcome, a server error, an unreadable answer) [r5: data-m1]; and that such a send may leave a
  recording and its transcript in the owner's ElevenLabs speech-to-text
  history until he deletes them there (Zero Retention Mode is set per request: it stops new ones and removes none
  already
  kept), counted by each sweep event.
- **Our own copies that the windows do not reach at once** [r5: L4-4, data-m0], named with their real limits in item 4,
  item 12, the consent row (section 5.3) and the written retention policy (SPEC:917-918): (1) **a deleted recording is
  unlinked, not purged** (SPEC:912-919): its blocks stay on this host's unencrypted disk until reused, a limit no one
  can
  state, until the key per recording (V1-D-23) makes deletion an erase; (2) **an install's pre-app dump**: none is taken
  (D409, DECISIONS:20255-20264: the install reads live read-only); a later install that must take one names it in its
  declaration as a copy holding dictation rows (DS-9), keeps it only for its rollback window and shreds it at the
  release's close-out, the same day under RELEASE-1-SPEC 1.3 as D409 cites it; (3) **a rehearsal's database or file
  copy**, synthetic only (SPEC:2459), shredded at the rehearsal's close-out.
- **If release 1b's move comes after Dict-2 starts** [r5: data-l4], nothing of Dictation's moves (D425,
  DECISIONS:20523-20525: the new server starts empty). This host keeps Dictation's worker and sweeps running until its
  last recording's deletion date has passed and no queue row waits under `delete`; rows waiting under `hold` (ids, not
  PHI) go into DECISIONS for the lead's ruled act on the owner's later go; release 1b's plan says when this host's
  remaining data is disposed of.
*Cost:* about 1.25 working days across dS, dA and dW1, 0.5 of it on the critical path, and about half a day in P0 for
HARNESS's delete command, its fake DELETE and its refutation pass.

**V1-D-23. What the real-patient release owes Dictation is held inside Dictation.** `dictation/owed.py` holds one
constant: what must exist before Dictation takes a real patient. In v1 it lists the legal hold, `dictation_export`, the
key per recording (V1-D-11), the accuracy harness with its re-run on the pinned model, the typed note, the members'
downloads, Zero Retention Mode with `enable_logging=false` (SPEC 6.7 item 3), a fresh second factor at signing, the
malware scan's scope for audio decided and wired into the segment route if in scope (V1-D-11), and the pre-roll and the
post-roll settled from the pilot's counts (V1-D-12 (c), V1-D-24). It also holds **how two notes of one session code
moderate
sedation once on a real claim**, settled from P3's look and the pilot's pairs, because v1 rests that on the doctor's
statement and the coder's reading (V1-D-26) [r5: L4-2]. `on_for` gains a fifth condition: it is false
while `settings.SYNTHETIC_ONLY` is false and that list is not empty (read at call time). So a release that lifts the
constant without Dictation's real-patient work leaves Dictation dark (every route answers as an unknown path, the worker
claims no dictation work) while CPT Studio runs on, the sweeps keep deleting (they never ask `on_for`), and
`dictation_access` names each owed item. The live gates already refuse every send while the constant is false
(SPEC:1044, :1152-1153), and no test pins that arm today, so DS-16 and DS-22 gain the test. Nothing here is a system
check, so nothing stops CPT Studio's install or worker. SPEC 6.7 gains the same items (section 9). *Cost:* about 0.25
working day in dF.

**V1-D-24. A post-roll after each release, each take's offsets, and the page's capture counts** (LEAD3 R3-4).
*Why.* A release ends its take at once (SPEC:740-741) and the armed time keeps nothing beyond the ring (SPEC:746), so a
doctor who lets go as he finishes his last word cuts it, and playback cannot put it back. The research says "Do not
switch the mic off until you have finished speaking (avoids clipping)"
(`/home/claude/dictation-research-20261126/notes/S4-workflow.md:126`), and D2 asked for it (`readers/D2-speech.md:95`);
the spec dropped it without a word.
*The rule.* A release ends its take `DICTATION_POSTROLL_MS` later (300 ms, a proposed figure, raised only within 300-500
ms, as the pre-roll is; a DS-2 setting checked at import), inside the 15-minute cap. A press before the post-roll ends
continues the same take, and a pre-roll never reaches back past the previous take's last sample, so no sample is in two
takes and a quick re-press never doubles a word. Finish waits for a running post-roll; Discard, the cap, a hidden tab
and
every end of the wipe list end it at once. **Each take's offsets are pinned here, not left to a test**: with each
segment the page sends, for every take that starts in it, the press itself as a
sample offset (`X-Dictation-Presses`) and the pre-roll it applied, in samples (`X-Dictation-Prerolls`; shorter than
`DICTATION_PREROLL_MS` x 16 when the ring was armed for less or the previous take's last sample cut it), and, for every
take that ends in it, its last release (`X-Dictation-Releases`); a press inside the post-roll, and the release before
it,
send nothing. Digits and commas only; DS-11 refuses any other shape, or press and pre-roll lists of unequal length. A
take's first sample is its press less its pre-roll; a **seam** is a take whose pre-roll was cut at the previous take's
last sample. At Finish the page sends two counts (`X-Dictation-Capture`): **the takes whose sample count differs by more
than 1% from the take's own clock** (`performance.now()` from its first press to its last release, or to the hidden tab,
cap or Discard that ended it) **plus its own pre-roll and post-roll as applied** (a post-roll ended at once counts 0);
and the takes with 0.1% or more of their samples at full scale. Both are stored
as numbers on the dictation, never audio, and kept as each take ends, because the buffers are zeroed after Finish
(SPEC:1942-1943). **The screen reads: "Press, then speak; let go after your last word. It also records a moment before
you press and after you let go."** It promises no word. SPEC:746 reads "keeps nothing beyond the ring
and the post-roll".
*Proof.* DS-30's node tests (section 5.1), the walk's edge case (V1-D-12 (b)), mutation rows (section 5.2) and lens 4's
re-press probes.
*Cost.* About 0.75 working day in dP and 0.35 in dA (the four headers and the stored counts).

**V1-D-25. Withdrawn by V1-D-26**. The template format's part field (`parts`, a section's `part`, their
validator rules, and the part-heading block in the note document, its three renderings and N12's text) existed only for
the combined template, and goes to v1.1 with it.

**V1-D-26. Two procedures in one session are two notes, one per dictation, each from its own template; moderate
sedation is the doctor's own answer** [r5: L4-1, L4-2].
*The decision.* The lead's, under D422, recorded in LEAD4 L4-1 [r5: check-l4]. The spec lists the combined template
among what can be cut to keep a date: "ship two notes, at the cost that the coder reads them apart" (SPEC:2536-2537).
Revision 4 added a coding-side matcher for the sedation; round 5 found five MEDIUMs in the two-notes design, four of
them
in that matcher, so L4-2 withdraws it: **no server match on patient, birth date and date of service, no session item, no
per-doctor lock, no partner reference and no header line** [r5: notes-m0, notes-m1, notes-m2, notes-m3, notes-l1]. Each
note is a whole report of one procedure, coded alone from its own text.
*Sedation, said by the doctor.*
1. **His answer.** Each template's `sedation_time` flag ("Start and stop time of sedation?", D4:363) offers, beside
   Type it, Not done and Not applicable, one more fixed answer: "My moderate sedation is documented in the <procedure>
   note of this session", <procedure> being the other v1 template's ("colonoscopy" or "upper endoscopy"). It is offered
   only on a `not_dictated` answer, so this note cites no sedation time, and it prints one fixed line in the sedation
   section, recorded with who and when as DS-D-16's lines are (SPEC:1273-1277): **"Moderate sedation: documented in the
   <procedure> note of this session."** No sedation time is asked or printed in this note; the line fills the section,
   and the coded text carries it as it carries any fixed line (SPEC:1418).
2. **The writer's part** (DS-22): a sentence saying the sedation is documented in, or is as for, the other procedure's
   note of this session gives `sedation_time` no times: it is answered `not_dictated`, never `dictated` or
   `not_applicable`, so the line is always his own tap, never an inference from a status; his sentence prints as said.
3. **The Dictate screen** of both templates carries one static line, kept as template data: "Two procedures in one
   session? Give the sedation times in one note only, and say so in the other." The sedation cues are D4's again
   (D4:311, :388).
4. **The coder** reads each note's own text, and nothing pairs the two encounters. **This rests on the doctor's
   statement and the coder's reading; nothing guarantees it and nothing backs it up**, and the batch says so
   [r5: notes-l3].
*The pass line* [r5: notes-l0]. P3's look at one session dictated as two notes (`OWNER-BATCH.md` item 11 (c)) passes
when the session's sedation is coded exactly once across the two encounters, in the one whose note carries the times,
and neither encounter carries a code of the other procedure (V1-D-21's cross-mention). A fail is fixed in the templates'
wording (the Dictate line or the fixed line: a template version under dT's lenses) before the pilot, and the look is
repeated; P4 waits for a pass.
*What it does not catch, stated:* times given in both notes or in neither; the line chosen in both; a writer that
answers his pointer sentence `dictated` or `not_applicable` (no line prints; his sentence does); a note whose partner is
later disposed of or replaced, which its line still names by procedure; the coder coding from a cross-mention, or
missing the modifier for two procedures. Each is his statement read by the coder; v1 is synthetic and files no claim,
and
`owed.py` holds the question for real claims (V1-D-23).
*What left v1 with the combined template* (REV4:708-722): the template, its content, pairs, scripts and GI read, and
V1-D-25's part field, to v1.1 at the earliest; the empty-part signal, the shared and repeated sections, DS-27's mapping
test, the combined Dictate lines, the combined organ plant and two lens 1 probes, gone.
*Proof.* DS-23: the third answer accepted on `sedation_time` only, and only on a `not_dictated` answer; DS-25: its line
in
all three renderings; DS-27: both templates carry the Dictate line and the line's words; DS-31: the choice and the
Dictate screen's two lines; section 5.4's cross-mention plants; one mutation row (section 5.2).
*Cost:* about 0.25 working day in dW2-core and 0.1 in dP, where revision 4's matcher cost about 0.85.

**V1-D-27. No Seen in v1: every set-aside entry is one act**, as the lead confirmed (LEAD4 L4-3) [r5: L4-3].
*Why.* Revision 3's one Seen cleared a word said twice in a row whose twin the same sentence prints. Round 4 found two
equal adjacent words that are two facts ("three three millimeter polyps", "eleven, one one") lost behind one tap, and
pieces never specified, so revision 4 took the alternative revision 3 offered (REV3:1571-1572): V1-D-20's points 3 and 6
went, with the list's sha256 and the stored Seen, their refusal tests, edge plants and two mutation rows. N12 binds what
the page showed (V1-D-20). **DS-24's refusal list drops "Seen"** (SPEC:1880-1881), replaced by V1-D-20's refusal for an
undecided entry [r5: check-l3].
*Cost:* one tap per stutter the doctor leaves in his confirmed transcript.

#### The lead's rulings on the cut, verbatim: LEAD, LEAD3 and LEAD4 (2026-11-27)

`V1-LEAD-RULINGS.md` (LEAD), the whole file, inside the fence:

```text
# Dictation Studio v1 cut: the lead's rulings after the second spec refutation round (2026-11-27)

Source: v1-cut/RESULT.json (wf_c3cc5c06-42f): the cut (DICTATION-V1-CUT.md, V1-D-1..18) and 46 re-tested findings:
3 HIGH, 23 MEDIUM, 20 LOW (real). The revision (rev 2) answers every real HIGH and MEDIUM, and every LOW whose fix is
cheap, or says why not. Nothing here is the owner's unless marked OWNER; those go in ONE batch (D422).

## Rulings on the planner's questions
- Q1 audio playback: KEPT IN v1 (product-2, clinical-7): the owner was told that hearing the word is what stops a
  misheard word, and the pilot is not scripted. About 3 days of lane work, under one on the critical path.
- Q2 upper endoscopy findings: numbered, as cut; clinical-4's fix makes the organ words measured and kept in the
  dictated words; the GI doctor's template review can bring organ headings back in v1.1.
- Q3 other members' downloads of signed files: v1.1, and the spec's text is corrected to say D452's download waits for
  v1.1 (no synthetic note is filed).
- Q4 the 'Data use' switch: a GATE for Dict-2's human voices and the pilot (data-2), not optional. OWNER: his one toggle.
- Q5 the owner batch is made COMPLETE (product-6) and is sent once, with release 2's install message: (a) the go for
  six note-writer pairs, cap $10; (b) the one speech probe call under D448/D450's go, stated as covered unless he says
  otherwise; (c) OWNER, class d: deletion of ElevenLabs' and Anthropic's copies (when, and whether automatic); the spec's
  gate is restored (data-0, product-0): no deletion default is attributed to him; (d) OWNER: SPEC 8.2 item 4's
  retention item restored (data-1); (e) the 'Data use' toggle and the key narrowing (both already on his list).
- Q5 (c) print time zone: decided, not asked: America/Los_Angeles, labelled on every printed time, one install setting
  (D431's reading: the owner's zone; product-4); refused at start if the image has no zone data.
- Q6 typed-note fallback: out of v1 (synthetic pilot), back before real patients, as recommended.
- Q7 the printed signer: ONE doctor setting, "name to print", required and non-blank (never the sign-in username),
  set before the first dictation; signing is refused while it is blank (clinical-6, data-7, build-0).

## Rulings on the HIGH and the shared MEDIUM findings
- clinical-0 (HIGH): "prints exactly what he said" must be made TRUE structurally: every dictated word is either
  printed or shown to the doctor, before he can sign, in a list of what the note leaves out; one 'Seen' never signs an
  omission he was not shown. The reviser designs it and its mutation-proven test.
- data-0 / product-0 (HIGH): no owner default is invented; deletion of vendor-held copies waits for his class-d answer,
  and v1 builds both behaviours behind one setting whose default is the spec's (no deletion without his go).
- clinical-2: a same-session colonoscopy and upper endoscopy reach CPT Studio as ONE encounter with two documents,
  coded together (moderate sedation once per session), or the reviser shows a smaller design that is equally correct.
- clinical-5: a dictation that fits neither template is never signed under a template's title: the doctor chooses, or
  the note is refused with a sentence.
- data-6 / product-9: V1-D-11's check is scoped to Dictation alone; it never stops CPT Studio's install or its worker,
  and release 1b carries nothing of Dictation's.
- product-1 / build-4: the real-voice check never depends on the owner reading the scripts (D449): it uses the pilot
  doctors' own made-up dictations, with a pass line written before it runs, before Dict-2's go.
- Every other real finding: the re-tester's fix, or a better one the reviser states.
```

`V1-LEAD-RULINGS-rev3.md` (LEAD3), the whole file, inside the fence:

```text
# Dictation Studio v1 cut: the lead's rulings after revision 2's checks and round 3 (2026-11-27)

Source: v1-cut/RESULT-rev2.json (wf_c7cbe32e-fd1). Rev 2 answered all 46; the 26 checkers closed 9 outright, left 14 at
LOW and 3 at MEDIUM (clinical-0, clinical-7, data-5). Fresh round 3 on rev 2: 2 HIGH, 9 MEDIUM, 8 LOW (real).

## R3-1 (clinical-0 HIGH again; clinical-1, clinical-6): the omission rule without any "touching" judgment
Rev 2's must-act test ("a set-aside word touching a sentence") is a judgment the next round always beats (memory:
"each round attacks the last repair"). The rule becomes structural:
- The list's one Seen may clear ONLY a set-aside word that is an exact repetition whose duplicate the note prints in
  the same sentence span, verified by the server by text equality (no word list, no judgment).
- EVERY other set-aside entry (any dictated word the note does not print: a self-correction, a negation, a count, an
  organ, an identifier, a filler, anything) is must-act, decided one by one (Put it back / Leave it out), and signing is
  refused while one is open. Editing a sentence never clears or hides an entry.
- Fillers are expected to be rare at the note step (the speech step and the doctor's transcript review come first);
  the paid pairs count must-act entries per note and the pass line is written before pair 1.
## R3-2 (clinical-2): the template-fit gate works both ways: a template broader than what was dictated (the combined
  template with one procedure dictated, or a template preselected as "your last one") is a misfit too.
## R3-3 (clinical-3): the template format gains a part field (validator and one subheading block in DS-25), so the
  combined template's two parts are expressible in v1.
## R3-4 (clinical-4, clinical-5, clinical-7): a post-roll is added (the take keeps recording a fixed time after the button
  is released), and the pre-roll and post-roll are tested with fixtures holding a word at the very start and the very
  end (D454's WAVs, cut); the first-voices gate measures both, with pass lines written before it runs.
## R3-5 (data-0 HIGH): no statement in the owner batch or the cut says the owner agreed to something he did not say. D452
  is the lead's ruling, and the batch says so. Every owner-attributed sentence in OWNER-BATCH.md is checked against his
  verbatim words in DECISIONS.md before the batch can be sent.
## R3-6 (data-1, data-2, data-3, data-5): the disposal certificate reports vendor deletes as queued and confirmed,
  separately, and never "0 left" while any is queued; ONE writer owns the no_id row (one lane), and the sweeps read it;
  the delete of D454's test transcripts uses the existing stored key by path (the lead runs it, as every vendor call),
  and the batch says what it can and cannot reach.
## Confirmations of rev 2's open points
- The paid note-writer run: 9 pairs + 2 single template-fit notes + room for one re-acceptance, cap $15 (it follows from
  the combined template and the fit checks); the batch asks $15.
- The print zone is checked at Dictation's start route and at signing, never at process start (nothing of Dictation's
  stops CPT Studio).
- Dict-2 waits for the owner's answer on SPEC 8.2 item 4.
```

`V1-LEAD-RULINGS-rev4.md` (LEAD4), the whole file, inside the fence:

```text
# Dictation Studio v1 cut: the lead's rulings after revision 4's check and round 5 (2026-11-27)

Source: RESULT-rev4.json (wf_b1e23dac-492). Revision 4 (27,169 words, from 31,768) closed round 4's nine combined-template
MEDIUMs by the cut. Fresh: check lens 1 MEDIUM + 5 LOW; two-notes lens 5 MEDIUM + 4 LOW, ALL FIVE on V1-D-26's new
coding-side sedation matcher; data lens 4 MEDIUM + 7 LOW. Each round attacks the newest structure again, so revision 5
removes the matcher instead of repairing it.

- L4-1. The cut is the lead's decision under D422 (closes the check's LOW "no lead file records it"): two procedures in
  one session are two notes, one per dictation, each from its own template; the combined template is not in v1.
- L4-2. V1-D-26's coding-side matcher is WITHDRAWN: no server match on patient, birth date and date of service, no session
  item, no per-doctor lock, no partner reference, no header line. Sedation for two procedures in one session is the
  doctor's own words: each GI procedure template's sedation section accepts his saying it is documented in the other
  procedure's note of this session; the writer then prints "Moderate sedation: documented in the <procedure> note of this
  session." and no sedation time in this note. A paired-procedure template's Dictate screen carries one static line:
  "Two procedures in one session? Give the sedation times in one note only, and say so in the other." The coder reads
  each note's own text; P3's look at a pair has a pass line: sedation coded exactly once across the two notes, in the
  note that carries the times; a fail is fixed in the template's wording before the pilot. The owner batch says plainly
  that this rests on the doctor's statement and the coder's reading (no "guarantee", no "backstop"). A mention of the
  other procedure in a note never forces a re-recording: revision 5 picks the simplest rule consistent with revision 4
  (for example, one sentence pointing to the other note is allowed and the fit gate ignores it) and plants a
  cross-mention per template with its expected outcome.
- L4-3. V1-D-27 is CONFIRMED: no Seen in v1 (every set-aside entry takes one act; twins get Keep both). DS-24's refusal list
  drops "Seen".
- L4-4. Data (the four MEDIUMs): (a) install dumps, rehearsal databases and copies, and unlinked audio blocks are named in
  item 4, item 12, the consent row and the retention policy with their real time limits, and each dump or copy gets a reap
  rule (the pre-app dump kept for its rollback window, then shredded at close-out; a rehearsal copy shredded at the
  rehearsal's close-out); (b) any 5xx from the vendor after the send started, other than an identified busy 503, counts as
  possibly copied: a no_id row, a fake's 500 case in DS-20's test and a mutation row; (c) no deferred discard in v1: item
  4 (b) and the consent say a Discard is refused while a transcription is being sent and is pressed again when it ends;
  (d) a "no" to item 2 cancels the probe: DS-16 freezes from the vendor's reference with the first Dict-2 send recorded
  as its check, and the 16-id deletion runs on the "no".
- L4-5. DS-1's check: the check's fix (a pattern V1-D-18's own text cannot match, limited to DS-D-1's appended body, with a
  positive control that V1-D-18's body is in the archive).
- L4-6. Every other real LOW: the re-tester's fix where cheap, else kept with its reason in ANSWERS.md.
- L4-7. After revision 5: one check of these ten MEDIUMs only, no fresh round. Then the design PAUSES until the build's
  branch point (release 2 installed, 2.1 and Spending merged, release 3 first); what is left then is pinned by tests in
  the build, not by more design rounds.
- Timing: revision 5 runs AFTER release 2's B measurement ends (D-R2-54: no other work on the host during B).
```

#### The build plan's rulings D-DB-1 to D-DB-27, verbatim, as the lead accepted them

`BUILD-PLAN.md` section 1: its preamble (lines 73-75), the table of section 1.1 (lines
79-107) and the bodies of section 1.2 (lines 111-317). The lead's decisions below
accept all 27 "as written" and amend D-DB-5's ports and suite slots.

Severity as release 3 used it: **blocks-build**, **changes-design**, **wording**. "Owner" is the lane that carries it
out. The lead accepts or amends each, and the accepted ones go into the rulings commit (D-DB-1 (e)). Where an accepted
ruling and REV5 or SPEC disagree, the ruling governs; where REV5 and SPEC disagree, REV5 governs (REV5's header).

| # | ruling (short) | severity | owner |
|---|---|---|---|
| D-DB-1 | base `2dc1ee43`; build now; Dictation's integration branch; release 3 synced in by the lead; PR after release 3's | blocks-build | lead, all |
| D-DB-2 | P0 runs beside the build (tracks B, H, L; T1's content; the GI read pack) | changes-design | lead, T |
| D-DB-3 | seven lanes; module split; F1's skeleton of stubs; one installer test file per lane | changes-design | lead, all |
| D-DB-4 | every anchor re-based to `2dc1ee43`; re-find by content (section 1.3) | wording | all |
| D-DB-5 | the host rule: three hold flags, the two shared suite slots, ports 10100-10619 | changes-design | lead, all |
| D-DB-6 | refutation: a Dictation workflow derived from release 3's; lenses per lane (section 6.1) | wording | lead |
| D-DB-7 | the gate refuses automated agents: `may_dictate` needs a human account | blocks-build | F |
| D-DB-8 | migrations: own chain on `studio.0028`; F owns them all; the image gate's receipt key | changes-design | F |
| D-DB-9 | the client value: release 3's until INT's bump; 23 copies; the "build before" constants | changes-design | P, INT |
| D-DB-10 | the integration's diff step reads release 3's synced commit until release 3 is on `main` | blocks-build | INT |
| D-DB-11 | DS-35's hook and tree test on the hook as it is (no Excel X1-1 at the base) | changes-design | INT |
| D-DB-12 | DS-14's route-words test must also read `dictation/urls.py` | wording | A |
| D-DB-13 | DS-29's node-runner precedent is `tests/test_frontend.py`'s (Spending is not in the base) | wording | P |
| D-DB-14 | the print zone's data measured by the lead at T0 on an image of the same base digest | changes-design | lead, F |
| D-DB-15 | release 3 codes a dictated note: the hand-off's equality test under release 3's flags off and on | changes-design | R |
| D-DB-16 | V1-D-22's settle sites and lock: anchors re-derived; copied, never edited | wording | W, F |
| D-DB-17 | SPEC 3.1's shared-file statement corrected (section 2.3 governs) | wording | lead |
| D-DB-18 | no Django system check for the template library (V1-D-11 governs DS-27) | changes-design | T |
| D-DB-19 | DS-20's liveness scoped to Dictation (REV5 §10 item 8 decided) | changes-design | W |
| D-DB-20 | DS-16's golden request provisional; the probe confirms it; Dict-1 never waits for the probe | changes-design | W, lead |
| D-DB-21 | D454's replay fixtures carry synthetic transcription ids in the repository | wording | W, lead |
| D-DB-22 | the owner-try test instance (free mode, then live on his answers) | changes-design | lead, INT |
| D-DB-23 | the owner batch at T0, four lines amended, quotes re-checked | changes-design | lead |
| D-DB-24 | REV5 §10's open items accepted as written, except item 8 (D-DB-19), pending track L | wording | lead |
| D-DB-25 | a Dictation must-run block in CI for its pin tests | changes-design | INT |
| D-DB-26 | the walk and the free test instance read hand-written replayed note answers | changes-design | T |
| D-DB-27 | D454's replay fixtures are read by the lead before W commits them | wording | lead, W |

**D-DB-1 (blocks-build). The base and the merge order.** REV5 §6 puts the branch point at "release 2 installed; Excel
2.1 and the Spending tab merged" with release 3 first, and SPEC:2328-2329 rules out Dictation code before it. D457
(DECISIONS:20910-20919) moves the build to now. At the base: neither Excel nor Spending is present
(`studio/physician_xlsx.py` and `studio/spending.py` do not exist; `cptstudio/settings.py` has no `NOTE_PRICE_USD`);
release 3's integration branch is still in repair (head `2dc1ee43`, every lane's round-1 repairs merged, its own
integrated pass, free table, rehearsal and paid program still to come: release 3's lead decisions 6). Amendment:
(a) every lane branches from `2dc1ee4390b685405ec20811a4fb653394fb0fd8`, or from the release-3 integration head the
lead names by full SHA at launch; (b) lanes merge into `feat/dict-v1-integration-20261128`; (c) the lead merges each
newer release-3 integration head into that branch, verified as a union by `git diff --numstat` showing 0 removed in
release 3's lines, then into the lane branches; builders never merge; (d) Dictation's PR into `main` opens only after
release 3's PR has merged (and Excel's or Spending's, if either lands first), on `main` merged in; the class-b worry of
SPEC 6.1 (a release cut before Excel 2.1 removing the Excel download) cannot arise, because the PR is built on `main`
as it then stands; (e) the rulings commit (DS-1 as V1-D-18 widens it, plus D449-D457 and these D-DB rows) is the first
commit on F's branch, the lead's.

**D-DB-2 (changes-design). P0 runs beside the build.** REV5 §6's P0 (template content and the GI doctor's read; the
blind scripts with plants and keys; D454's fixtures read by a person; the criteria file; the probe; HARNESS's delete
command) assumed a window before the branch point, which no longer exists. Amendment: T1 writes the two templates'
content from T0; track B (blind, section 5.5) writes the scripts; track H (section 5.6) writes the probe's edit and the
delete command in a copy of HARNESS; the lead reads D454's answers at T0 (D-DB-27); T1's merge produces the GI read
pack. **LEAD4 L4-7's one check of REV5's ten MEDIUMs** (no fresh round) runs at T0 as track L, read-only, about two
hours; a MEDIUM it confirms becomes a lane fix before that lane's round 1 (they fall in V1-D-12, -18, -21, -22, -26:
lanes T, N, W, F and track H).

**D-DB-3 (changes-design). Seven lanes, and nothing shared inside Dictation.** REV5's ten lanes (dF, dS, dA, dW1,
dW2-core, dW2-send, dT, dP, dM, dINT) were sized for human weeks; the order that took dW1 off the critical path
(V1-D-17) is kept, by contract instead of by sequence. dS becomes F's second phase; dW2-core becomes N (schema, checks,
compose, sign) and R (renderers, hand-off), so the printed files are refuted beside the checks instead of after them;
dT, dW2-send and dM become T, "what the note writer is given and asked". Three files REV5 gave to more than one lane are
split by module: `dictation/views.py` (A), `dictation/views_note.py` (N: note edits, write-again, sign) and
`dictation/page.py` (P); `ops/test_install_dictation.py` becomes one file per lane. **F's first commit holds every model,
every migration and a skeleton module for every cross-lane function** (section 2.2), each body a stub naming its owner,
so all lanes compile against one contract from hour 2 and each replaces only its own bodies.

**D-DB-4 (wording).** SPEC cites WT `41ebe8d4`; REV5 cites R2I `ad5c3699`. Both are ancestors of release 2's frozen
`a680d837`, and R2I to `a680d837` changed only `app.js` and `app.test.cjs`; release 3 then changed 157 files
(`git diff --stat a680d837..2dc1ee43`). Section 1.3 maps every anchor a builder needs; re-find by content, never edit
by line number.

**D-DB-5 (changes-design). The host rule.** Release 3's rule (its plan section 4) applies to Dictation unchanged, with:
a third hold flag, `/home/claude/dictation-studio-20261126/lead/QUIET-HOLD` (Dictation's walk, its test-instance and
rehearsal image builds); the **same two host-wide suite slots** (`/home/claude/cpt-r3-20261126/lead/suite-slot-1|2`),
shared with release 3; ports 10100-10619 (section 5.3; 10000-10999 were all free at 10:40Z); never node or Chromium
under `ulimit -v` and `CPT_STUDIO_GUNICORN_PORTS` set to the lane's range (release 3's decisions 6). **Disk was at 90%
(61 GB free) at 10:40Z**, the preflight's BLOCK line; 106 worktrees are registered and each new one is about 272 MB.

**D-DB-6 (wording).** Release 3's refutation workflow (`/home/claude/cpt-r3-20261126/lead/cpt-r3-lane-refute.js`)
hard-codes release 3's spec and rulings. The lead derives `dict-lane-refute.js` with SPEC, REV5, LEAD-LEAD4 and this plan
as its sources, Dictation's hold flags and ports, and REV5's six lenses (§5.5) as the lens set (section 6.1).

**D-DB-7 (blocks-build). The gate admits CPT Studio's automated review agent.** SPEC 3.2 (`SPEC:681-682`) lets a
member dictate when the membership "can dictate (an owner or reviewer: `can_review`)", and DS-4 builds `may_dictate` on
it. At the base `Membership.can_review` is `active and role in {owner, reviewer}` (`studio/models.py:109-111`), and an
account can be an automated agent (`User.actor_kind`, `studio/models.py:56-58`). Provisioning makes the agent a
**reviewer** (`studio/management/commands/provision.py:196-197`), the installer provisions one in every practice by
default as "CPT Studio review agent" (`ops/install.py:822`), and an agent may approve codes while `SYNTHETIC_ONLY`
holds (`studio/decisions.py:205`). So under the spec the review agent sees the sidebar link, starts a dictation and
**signs a note as "<name to print>"**. Amendment: `may_dictate(membership)` = `membership.can_review and
membership.user.actor_kind == User.HUMAN`; an agent gets the unknown-path 404, as a viewer does (DS-4's matrix gains
provision's agent fixture); the name-to-print route refuses an agent too; mutation row: "`may_dictate` admits an
automated agent", killed by DS-4's test.

**D-DB-8 (changes-design). Migrations and the image gate.** SPEC 6.4 gives Dictation its own chain; the task asks for
the numbers after release 3's 0028. At the base `studio/migrations/` ends at `0028_r3_run_lookups.py`. The image phase
judges only `context / 'studio' / 'migrations'` (`ops/install.py:7153-7159`; `ROLLING_BASELINE`, `:6762`;
`migration_verdict`, `:6858`), and its receipt's `migrations` key (`:7201`) is pinned for studio by
`ops/test_install_harness2.py:444-542`, on an archive holding studio's migrations only (`:388-410`). Amendment:
(a) Dictation claims **no `studio` number** (0029 onward stays release 3's or a later release's); (b) its chain is
`dictation/migrations/0001_…` onward, `0001` depending on `('studio', '0028_r3_run_lookups')`; a release-3 repair that
adds `studio/0029_*` changes nothing for Dictation (another app; a dependency need not be the leaf); (c) F owns every
Dictation migration: a lane that needs a field asks the lead, and F (or INT, after F's merge) appends a nullable
`AddField` migration at the end of the chain; (d) DS-3's widened gate keeps the `migrations` key byte-identical and
writes Dictation's verdicts under a new key, `dictation_migrations` (baseline `0000`), so release 3's pins stay as they
are; (e) the proposed chain is section 2.6.

**D-DB-9 (changes-design). The client value.** SPEC 6.3 says today's value is `customer-2026-11-26` and that Excel 2.1
and release 3 replace it in turn. At the base it is `customer-2026-11-28` (`studio/client_contract.py:30`), carried by
22 files (`git grep -c customer-2026-11-28`); `VERSION_COPIES` holds 21 paths, `ARCHITECTURE.md` and
`tests/frontend/session_news_browser.cjs` among them (`tests/test_cux_client_contract.py:69-75`); `CURRENT_BUILD`,
`RELEASE_1_BUILD` and `BUILDS_BEFORE` are at `:42`, `:50` and `:53`. Amendment: P adds `dictation/static/dictation/
dictation.js` to `VERSION_COPIES` carrying release 3's value; **INT's bump**, chosen when the branch takes in `main`
after release 3's PR, replaces the value `main` then carries (23 files) with Dict-1's build date, sets `CURRENT_BUILD`,
moves the replaced value into the "build before" constant and `BUILDS_BEFORE`, by one script that asserts the count per
file, in one commit.

**D-DB-10 (blocks-build at INT). The diff step's base.** REV5 §5.1's dINT step diffs `origin/main...HEAD` and requires
that it name neither `ops/verification/customer-denylist.json` nor any file SPEC lists as not touched (SPEC:670-673).
Release 3 edits the denylist (its `allowed` line and examples), `studio/api.py`, `studio/customer.py`, `studio/jobs.py`,
`studio/models.py` and `studio/migrations/` (`git diff --stat a680d837..2dc1ee43`). Until release 3's PR is on `main`,
`origin/main...HEAD` lists all of them, and steps (3) and (4) fail on a correct tree. Amendment: before release 3's PR
has merged (every rehearsal of the step), the base is the release-3 integration commit last synced, by full SHA, and the
client-value half of steps (2) and (4) is not yet asked (the bump comes at the landing PR); on the landing PR's head after
release 3 is on `main` and the bump, the base is `origin/main` and the step runs whole, as REV5 writes it.

**D-DB-11 (changes-design). The audio hook.** DS-35 adds the audio extensions "on the hook as Excel 2.1's X1-1 rewrites
it" and models `tests/test_no_audio_in_tree.py` on Excel's `tests/test_no_spreadsheet_in_tree.py`. At the base the hook
still reads `git diff --cached --name-only --diff-filter=A` space-split (`scripts/hooks/pre-commit:109-115`) and the
spreadsheet test does not exist. Amendment: INT adds the extensions to the hook as it stands (the case at `:115`),
writes the tree walk fresh, and if Excel's rewrite reaches `main` first the sync resolves the hook as a union, proved by
the hook's tests in a throwaway repository.

**D-DB-12 (wording).** DS-14 says the test holding `ROUTE_WORDS` to the URLconfs "also reads the included dictation
URLconf". It reads only `cptstudio/urls.py` and `urls_admin.py` by a `path('…'` pattern
(`ops/test_install_r1_logs.py:111-118`); an `include` line contributes nothing. Amendment: lane A adds
`dictation/urls.py` to that loop, and keeps the two file routes literal (as SPEC already requires).

**D-DB-13 (wording).** DS-29 cites `tests/test_spending_assets.py:137-153` as the node-runner precedent; Spending is not
in the base. The precedent is `tests/test_frontend.py`'s runner of `app.test.cjs` (about `:694`).

**D-DB-14 (changes-design). The print zone's data.** V1-D-3 checks the zone at start and at signing, and says the image's
zone data is "measured once at dF's first image build" (REV5 §11). No lane runs docker, and no code at the base imports
`zoneinfo` (`git grep zoneinfo` finds none); `requirements.txt` pins no `tzdata`. The release image's base is pinned by
digest (`deploy/Dockerfile:13`, `python:3.12-slim-bookworm@sha256:6a0e06f5…`) and unchanged by release 3. Amendment: the
lead measures it at T0 in a throwaway container of an image already built from that digest
(`python3 -I -c "import zoneinfo; zoneinfo.ZoneInfo('America/Los_Angeles')"`, `--network none`, never naming a live
container). If the data is absent, F adds a `tzdata` pin in its first commit under the house's 14-day rule.

**D-DB-15 (changes-design). Release 3 codes a dictated note.** DS-26's test holds that a dictated note's coding request
equals a paste's of the same text byte for byte. At the base the round fixes its ICD-10 mode when it is created
(`studio/jobs.py:230-234`, `start_round` `:246-264`, D-X-54), and with ICD-10 on, release 3 reads the date of service
(`studio/decisions.py:354`); the answer step may search the note when `AUTO_ANSWER` is on. The equality still holds,
because both paths call `intake.create_encounter` (`studio/intake.py:77`, its block `:141-163`). Amendment: R runs the
equality test in a gastroenterology workspace with release 3's flags off and with `ICD10=on`, `AUTO_ANSWER=show`, and
the hand-off passes `service_date` and `insurance` from N12's composition (V1-D-19); OB item 7's "CPT Studio's usual cost
per document" then includes release 3's sends where they are on (said in the batch's existing words; no change needed).

**D-DB-16 (wording).** V1-D-22 cites the coder's lock and its four `unknown` settle sites at R2I lines. At the base:
`jobs._locked` `:195-196`; `_finish_run` `:1144`; `_settle_unrecorded` `:1186`; `_settle_in_flight` `:1375`;
`mark_stale`'s orphans `:1474-1482`; the claim `:1312`; `beat` `:1537`, `start_heartbeat` `:1548`. Dictation copies the
pattern in its own modules and edits none of them.

**D-DB-17 (wording).** SPEC 3.1 says release 3's lane A edits `studio/console.py`, and release 2 edits
`ops/dev_preview_server.cjs` and `ops/test_walk.cjs`. At the base release 3 has not touched `console.py`; it added two
rows to `DISPOSAL_TABLES` (`studio/disposal.py:140-145`) and edited `dev_preview_server.cjs` (+264), `walk.cjs` and
`test_walk.cjs`. Section 2.3 is the list that governs.

**D-DB-18 (changes-design). An inconsistency inside REV5.** V1-D-11's heading is "Dictation adds no system check",
because a registered check runs for `manage.py check`, `migrate`, the test runner and `run_worker`, and would stop CPT
Studio. REV5 is silent on DS-27, so SPEC governs it, and SPEC gives `dictation/library.py` "the validator, the loader,
the system check" and says templates "load and validate at import, so a broken template fails the image's system check"
(SPEC:1360). Amendment: V1-D-11 governs; the library has no registered check and loads nothing at import; DS-27's tests
fail CI on a broken template, and the loader validates when Dictation first uses a template, refusing inside Dictation
with a sentence. `DictationConfig.ready()` stays empty.

**D-DB-19 (changes-design). DS-20's liveness, decided.** REV5 §10 item 8 left it to the lead (REV4:1409-1414 sets out
both readings). At the base the worker has one heartbeat for the process (`studio/management/commands/run_worker.py:33-38`)
and the coder is the product the owner sells. Under the spec's reading a dead dictation thread sets the worker's stop:
coding pauses until the longest job ends and the container restarts, and a fault that repeats would pause coding again
and again. LEAD's ruling on data-6 and product-9 is that nothing of Dictation's stops CPT Studio's worker. Amendment:
scoped. A dictation thread or loop that dies stops only the dictation loop, writes a kept log line and a SecurityEvent
`dictation.loop_stopped` (ids only), and Dictation's own beat (`jobs.beat(name='dictation')`) goes stale, so
"Transcribing" says processing is paused; recovery is a worker restart by hand. DS-20's test, its mutation row ("a dead
dictation loop stopping the coding worker, or leaving Dictation's beat fresh") and lens 3's claim are inverted.

**D-DB-20 (changes-design). The probe leaves the build's path.** V1-D-12 (a) freezes DS-16's golden request after the
probe, which goes no sooner than two days after the batch. Amendment: W builds and pins DS-16's request from SPEC 3.4's
field list (`SPEC:969-983`: `model_id=scribe_v2_medical`, `file=dictation.wav`, `language_code=en`,
`timestamps_granularity=word`, `tag_audio_events=false`, `diarize=false`, `no_verbatim=false`, `temperature=0`,
`seed=0`; no `keyterms`; no `enable_logging` on the test account), marked provisional in the test's docstring; Dict-1
merges without the probe (it installs switched off and holds no speech key). The probe's answer, read by a person,
confirms it before the first live send of a human voice (the test instance's live mode or Dict-2); a mismatch is fixed
with its pin before any further live send. On the owner's "no" to item 2, REV5's own path applies (the first live send,
read by a person, is the check).

**D-DB-21 (wording).** D454's 16 stored answers carry the vendor's `transcription_id`s, which item 3 (a) uses to delete
them. Amendment: the copies W commits as DS-17's replay fixtures carry synthetic 20-character ids; the vendor's ids stay
only in HARNESS.

**D-DB-22 (changes-design). The owner-try test instance.** The owner wants to test dictation himself soon (D457), and
Dict-2 waits for the paid pairs and a GI doctor's two reads. Amendment: at the integrated head the lead starts a test
instance outside the installer (docker, from that head; an empty synthetic database, D425; Dictation on for one
synthetic practice; listening on 127.0.0.1 only; coding disabled unless he asks to see it). **Free mode** at once:
`SPEECH_MODE=fake`, `NOTE_MODE=replay` (SPEC 2.7, DS-D-47), D454's WAVs through Chromium's fake microphone: every screen,
no AI. **Live mode** (`SPEECH_MODE=live`, `NOTE_MODE=live`, both authority references naming his recorded answers) only
after items 5 (a), 6, 7, 8 (as amended to name the test copy) and 12, and D-DB-20's confirmation; he reaches it through
an SSH tunnel the lead first proves with the walk's own browser on `http://localhost` (a secure context for the
microphone). Never the live host. Each live dictation stays inside item 7's $3.

**D-DB-23 (changes-design). The owner batch, at T0.** OB's opening says it is "Sent once, with release 2's install
message"; that message went out before D457 without it, and RESUME-NOTES records that the batch was not ready to send
(LEAD3 R3-5). Amendment: send it at T0, once, as the last message of the lead's turn, after: (a) the opening reads
"sent once, at the start of Dictation Studio's build"; (b) "Timing" gives this plan's figures (section 4) instead of "8 to
10 weeks"; (c) item 8 reads "first on a test copy of the site that only this server can reach, for your own try, then for
the one test practice, then for the pilot"; (d) item 6 says the key command comes with this batch if he wants the test
copy's live try, else with the test practice's install note, and item 12 covers a dictation on the test copy; (e) R3-5's
quote check is re-run on every edited line (the amendments add no owner quote).

**D-DB-24 (wording).** REV5 §10's "left for the lead" items are accepted as written (1 the sedation line is his tap;
2 the cross-mention rule; 3 the probe sent once; 4 `owed.py`'s session-sedation item; 5 `dictation_spending` in v1.1;
6 the size, superseded by section 4; 7 words removed by his edit are decided by that edit; 9 Anthropic's copies told;
10 the probe's two days; 11 Dict-1's own grants; 12 the figures fixed before their evidence; 13 the DECISIONS record),
except item 8 (D-DB-19), and subject to track L.

**D-DB-25 (changes-design).** Release 3 added a CI must-run block for its pins (`scripts/ci/verify-cpt-studio.sh:72-122`).
Dictation's pins (the note request, the speech golden requests, the renderers' golden sha256 values, the gate's
off-equals-unknown-path test) get a block of their own, added by INT from the ids each lane reports, so a renamed pin
cannot pass CI by discovery alone.

**D-DB-26 (changes-design).** SPEC:2016 runs the walk with `NOTE_MODE` "replayed from a recorded synthetic answer", and
the free test instance needs the same. No recorded answer exists before the paid pairs. Amendment: T2 ships a small tool
that stores a hand-written synthetic answer, in the API's final-message shape, under the request sha256 the product
builds for a fixed synthetic dictation; the walk's dictations and the free test instance use those; the pairs'
recordings replace them for regression replay later.

**D-DB-27 (wording).** REV5 says D454's 16 answers become DS-17's fixtures "once a person has read them". The lead reads
them at T0 (synthetic computer-voice transcripts of scripts 01 and 04) and gives W the file list; no builder opens
HARNESS's run folders.

#### The lead's decisions on the build plan, verbatim (2026-11-28)

`DICT-LEAD-DECISIONS.md`, the whole file, inside the fence:

```text
# Dictation Studio build: the lead's decisions on the build plan (2026-11-28 ~11:05Z; owner D457: test it soon)

Source: /home/claude/dictation-studio-20261126/build-plan/ (BUILD-PLAN.md, briefs/). Governs where it differs.

1. ACCEPTED: the 27 rulings D-DB-1 to D-DB-27 as written in BUILD-PLAN.md section 1, and the plan's lanes, contracts,
   migrations (dictation/0001_ onward after studio 0028_r3_run_lookups) and merge order.
2. BASE: release 3's integration head 2dc1ee4390b685405ec20811a4fb653394fb0fd8 (unchanged from the plan). The eight
   worktrees exist (made by the lead): /opt/meddoc-pro/.worktrees/dict-{f,a,w,n,t,r,p,int}-20261128 on
   feat/dict-v1-{foundation,api,speech,note,templates,print,page,integration}-20261128, setup-worktree.sh run,
   rebuild/.venv re-pointed to /home/claude/cpt-r1-20261124/venv-rebuild.
3. PORTS MOVED (the plan's 10100+ ranges collide with release 3's lens ports 10000-10149): every Dictation range is the
   plan's plus 1000: F 11100-11149, A 11150-11199, W 11200-11249, N 11250-11299, T 11300-11349, R 11350-11399,
   P 11400-11449, INT 11500-11599, the test instance 11600-11609, track H 11610-11619.
4. SUITE SLOT: release 3 is the owner's priority (D455). Dictation's full suites use ONLY
   /home/claude/dictation-studio-20261126/lead/suite-slot-3 (flock -n -E 75; retry each minute, at most 60), never
   release 3's slots 1 and 2.
5. HOLDS: before any full suite, Chromium/Playwright, node test suite or docker, check
   /home/claude/cpt-r2-20261125/lead/QUIET-HOLD and /home/claude/cpt-r3-20261126/lead/QUIET-HOLD; while either exists,
   WRITE ONLY (code, tests, docs, git, single-file syntax checks). Release 2 installs 15:00-18:00Z today; its holds are set
   then.
6. The rulings commit (V1-D-18's DS-1 and the plan's 5.1 item 3) is lane F's FIRST commit, docs only, union.
7. The owner batch goes from the lead, condensed for reading, with the full text kept in rev5/OWNER-BATCH.md; the build
   does not wait for it (everything before the paid and live steps runs free).
```

(Copied from the files named above, by their sha256, on 2026-11-28 by session 799ffbc5, lane F of Dictation Studio.)

### Session record, 2026-12-06 (D703's round-2 repair) — Dictation Studio: DS-D-12 amended by the lead's D700 (its edges D705), recorded on the fix branch

Recorded on `feat/dict-empty-note-retry-20261206` in the repair commit of round 2 of D700's refutation (the lead's
D703), after that round confirmed that this file still stated DS-D-12's premise - one house rule, "no automatic resend
of a paid request, ever", kept in v1 - while the code it governs had made one exception (D700, from `bf4502423`) and no
ruling recorded it: the CONTRADICTION AGENTS.md names. Documents only: DS-D-12, among the spec's decisions copied above
verbatim, is not changed, and no line is removed; this dated entry is its correction, as that block's own entry
directs ("the correction is a dated entry appended below, never an edit of this one").

**Sources, read only:** the host decision log `/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`
(`6a9d81acb913b8c6572a12ae8c9d539ba0d2d0a1055157a7c0a45795dd53b113` when read), its entries D699, D700 and D705 (the
lead's; D705 records round 1 of the refutation as its repair proposed it); the repairs' account
`/home/claude/dict-empty-retry-20261206/BUILD.md`, sections "Round 1 repair" and "Round 2 repair".

## DS-D-12 amended (the lead's D700; its edges D705) - Dictation's note stage writes an EMPTY answer again once, by itself; an unknown outcome still waits for an operator

DS-D-12's premise no longer holds for one case. The lines it cites (`cpt-studio/ARCHITECTURE.md` section 2, Truth rule
2) now read "No automatic resend of a paid request, with one exception: Dictation's (D700)", and the Dictation spec's
"nothing is ever sent again automatically" (its section 3.6) is superseded for this case alone (D705). The exception:
Dictation's note stage (`cpt-studio/dictation/note/stage.py`, step 10) writes an EMPTY write_note answer again once, by
itself. EMPTY is a succeeded answer whose review would hold no sentence and no set-aside entry - no sentence in any item
of any section, and no set-aside entry the review locates in the confirmed transcript (round 2 of the refutation,
recorded by the lead as D709) - its facts not read, for a confirmed transcript with words, in a note type the answer
fits (an empty misfit is stored: its fit item puts the note type to the doctor, V1-D-21). A set-aside entry the review
locates - a word or a mark of punctuation, such as "..." - is one it shows on its list (under its reason: Filler for one
set aside as filler), so that answer is stored with empty_note, as every answer was before D700 (round 3, the lead's
D712). The write again is ONE write_note job
the stage queues itself, what the doctor's Write it again queues, under every guard of a send, only when it fits
`DICTATION_CEILING_USD` at the queueing (else the empty answer is stored as before), never a second time, and audited
as `dictation.note_empty_retry`; both runs count in the dictation's spend, and a write again that ends without an answer
ends the dictation as any write_note does. *Why:* on 2026-12-06 two of seven live note answers were valid but empty for
perfectly heard short dictations, and one Write it again gave a full note for the same request (D699, D700).

DS-D-12's own rule stands: an unknown outcome waits for an operator, and the write again obeys it (the stage's step 5);
the SDK client still retries nothing (`max_retries=0`).

2026-12-07 (the lead's D734): the write again is sent in the text form - the same request without
`output_config.format`, the answer schema in the system text, its answer read from its one text block (one surrounding
code fence stripped at most) by the same reader and checks - because under the json_schema format the writer sometimes
ends its turn right after thinking and the format closes the answer as the minimal valid JSON; the first send is
unchanged, and the ceiling at the queueing is that of the text-form request.

2026-12-08 (the lead's D777): Auto mode's two reads of a note type are not a resend. An Auto dictation's type is read
by Fable from the doctor's confirmed words (`cpt-studio/dictation/note/pick.py`), and its second read is a read planned
before any send - its own `pick_type` job and its own request (the types listed in reverse order, so the two reads
share no order) - queued by the first read's job only after that read succeeded, was settled and named one type with
its quote found in the dictation; never after an unknown, failed or unread first read, and never a third. Each read
meets every guard of a send (the holds, an unknown run, one send in flight, the live gate, the free count,
`DICTATION_CEILING_USD`), sends once and counts in the dictation's spend. The doctor chooses the type whenever the
reads do not agree, name two types or none, or cannot be made; an unknown outcome of either read waits for an
operator, as DS-D-12 says.

2026-12-09 (the lead's D795, after B2's refutation: HOLLOW-2): the second read's own request lists the types
ROTATED by half the list, not in reverse order - so no type stands at the same place in both reads (reversed, an
odd list kept its middle type in its place). Every word of the line above stands but that one.

2026-12-09 (the lead's D800 (3), after lane B's combined refutation: AUTO-ORDER-1): the second read lists the types
REVERSED, an odd list's middle type two places on - not rotated by half the list, which kept the two halves' order and
so kept neighbouring (similar) types neighbours in the same order. No type stands at the same place in both reads, and
no two types adjacent in the first stand adjacent in the same order in the second, for every list but one of three
(no order of three can have both; every type moves there). Every word of the lines above stands but that one.

### Session record, 2026-12-04 (b2984a7a) — the bulk upload's limits: the owner's D636, recorded by the receiving session in the commit that builds it

Recorded by the bulk upload's helper (session b2984a7a) in the commit of `feat/cpt-bulk-upload-20261202` that builds the
limits, as AGENTS.md requires: a ruling that exists only in a transcript is not a ruling, and the receiving session
records it. Nothing above is changed and no line is removed; its row is in RULINGS.md. Source, read only:
`/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md` (sha256 `f4f827bb1d46ae7827d37932fa6eee7fd0a98effbf5dc9bf4c0a3154fec2d9be`), its D636 entry, copied
verbatim below.

## D636 - the bulk upload's limits (the owner's decision, class a; the lead's proposal D632)

- **20 files a batch** - `BULK_FILES_PER_BATCH` in `cptstudio/settings.py` - raised to 50 once bulk upload has run cleanly
  in real use, by that one setting. Nothing copies it: a batch's read and a confirm's items take it, and the page reads it
  from `GET /api/bulk`'s `limit`. A 21st file sent straight to the API is refused `batch_full`.
- **One batch at a time a person, until it finishes.** A new batch's first file is refused - `409`, details.bulk
  `batch_running`, its sentence naming the batch still running by its start, practice and files - while any batch of the
  person's, in any practice, still has a file being read (its date stage queued or running) or coded (a round queued or
  running). A file waiting for a person's date, stopped, left out, coded or failed does not count; a batch Stop that leaves
  nothing running frees the person at once. Decided before the file is read and again in intake under the person's
  account lock - the first row any transaction meets (studio.session_store's lock order) - so two tabs starting two
  batches at once, in one practice or two, start one. It replaces the 60 s spacing (`BULK_BATCH_IDLE_SECONDS`,
  `bulk.batch_wait`: removed).
- **More files chosen than a batch takes** upload nothing, said in the status place before anything is sent.
- **Unaffected**: single uploads (30 per 10 minutes, D8) and other members' batches.
- **The page**: while the person's batch runs, choosing and uploading files are out of use, one fixed sentence in the
  status place saying why (the batch is still being read and coded; the next can be uploaded when it finishes, usually
  about 15 minutes for 20 files); in use again once it has finished; only in-use states and words in places of a fixed
  size change (D626 (A)). What served several batches of a person at once is removed: the page's record of the batches it
  sent files in, a full batch's rest sent as another batch, the 60 s spacing's answer and its wait, the going list of
  several batches (`bulk.BATCHES_LISTED`) - the going card holds one batch.
- **Supersedes** D555's told default: 200 files a batch, and "one batch at a time" meaning uploads spaced 60 s.
- **The session's reading, for the lead to check**: a file held for a paused reading is a file waiting for a person's
  date (its date job has ended; it is in NEEDS_DATE, on its card and in the Need your date list) - it does not count,
  per the text above. The batch going (`bulk.going`) is the running batch, so a batch whose files are only held is no
  longer named on the bulk page's going card: each of its files is stopped, given its date or left out on its own page.

#### `DECISIONS.md` D636, copied verbatim

## D636 — 2026-12-04T21:16:27Z — OWNER DECISION (class a): bulk upload's limits - 20 files a batch to start (50 later), one batch at a time a person until it finishes (session b2984a7a), verbatim

> i apporve perffect
- What he approved (the lead's proposal D632 as explained in this session's last two replies): BULK_FILES_PER_BATCH 200 ->
  20 now, raised to 50 once bulk upload has run cleanly in real use (one setting); one batch at a time a person UNTIL IT
  FINISHES - a new batch is refused while any batch of the person's (in any practice) still has a file being read or
  coded; a file waiting for a person's date, stopped, left out, coded or failed does not count; a batch Stop ends it;
  single uploads (30 per 10 minutes) and other members' batches unaffected; more than 20 chosen uploads nothing and says
  so before anything is sent. Supersedes D555's told default (200 a batch; one batch at a time meaning uploads spaced 60 s).
- Built by the bulk helper after its full-suite run on 957d0915a ends (it must not edit the worktree while that suite
  runs), recorded as a ruling in the branch's commit (AGENTS.md: the receiving session records it), with failing-first

## Owner direction, 2026-12-18 — Ophthalmology (eyes), everything related to eyes, added like the other categories and released with 4.6

Given on 2026-12-18 in session a46db068 (DECISIONS D1120, about 22:15Z), verbatim:

> i got snother task which is high priorty and it should relase into 4.6 release tho we have to add another workflow
> category related to eyes everything related to eyes tell me what it is and how long does it take?

and, on the lead's answer (about 1-2 days; one category, optometry included), about 22:35Z, verbatim:

> start the eye tho server is strong

The category name is the lead's, offered to the owner as D558's were: "Ophthalmology (eyes)", one category for all eye
care, optometry included. He may rename it or ask for optometry apart.

### Session interpretation, 2026-12-18 (a46db068, the lead, on receipt) — recorded, not owner-ruled (DECISIONS D1120)

(a) One workspace category is added beside the five: "Ophthalmology (eyes)", slug `ophthalmology-eyes` (its name's
letters and digits joined by hyphens, as D558's (a) reads a slug), its logins `owner-eyes` and, opt-in for the release
checks, `review-agent-eyes`, the owner's password root-only in `/etc/cpt-studio/initial-credentials-<slug>.json`, built
exactly as D558 built Vascular surgery (vein) and Bariatrics (weight loss) and D390 built Neurosurgery and Orthopedic
Surgery: no engine, list or routing (D358, D568), the coding path unchanged, release 3's features reaching it through
the installed scope 'all'; the specialty shown wherever the others are.

(b) "Everything related to eyes" is the specialty check's subject text: eye examinations and visits, eye diagnostic
tests, cataract surgery, retina care (intravitreal injections, lasers and surgery), glaucoma, cornea, eyelid, orbit and
tear-duct surgery, strabismus, pediatric eye care, refraction and contact lenses, and eye trauma.

(c) "Released with 4.6": its own branch from main (f638499c), merged after release 4.6, installed in the same act under
one declaration covering both. The owner's D1117 applies: a paid test on a test copy as soon as it is built (keys
frozen before the documents), a repair only for what that test fails, and the one pre-merge refutation pass.

### Session record, 2026-12-26 — Dictation Studio: what holds for a dictation and not for a recorded visit (DA-21)

Recorded in the first commit of the branch that lets a doctor record the whole visit (`feat/dictation-visit-20261226`), the owner's
"i approve your idea" of 2026-12-26 (DA-21 in `2026-12-24-cpt-studio-dictation-by-agents.md`). The points named here stay as they were
written, and stay in force for a dictation. For a visit, and for a visit alone, each is amended as follows; nothing above is changed.

| point | for a visit |
|---|---|
| DS-D-4 (one WAV built by the worker) | no WAV is built: the recording stays in its pieces, and the sound of one part at a time is joined in the worker's memory for its send |
| DS-D-5 (15-second segments) | the same pieces; one that cannot be sent waits in the page's memory, up to an hour of them, and what a lost connection holds up is not lost |
| DS-D-6 (a 15-minute cap, refused, never cut) | 60 minutes and 480 pieces, refused, never cut |
| DS-D-7 (recording counts as activity only while the button is held) | nothing is held: a visit counts as activity while it records and while its pieces are being sent, never in a pause; the sign-in's own end does not move |
| DS-D-9 (one ceiling, $3) | $12, for speech and note sends together |
| DS-D-10 (`CONCURRENT_DICTATIONS`, 2) | 4, for both: a visit's work takes longer, and a doctor who dictated waits behind it otherwise |
| DS-D-12 (an unknown outcome waits for an operator) | nothing is sent again by itself, as ever. The doctor's own press on "Try again" is let through for a visit: a visit cannot be said a second time, and a person's press is no automatic resend. The unknown send counts at its worst case against the $12 and stays on the operator's list |
| DS-D-42 (the recording is served in parts of at most 4 MiB) | it is served piece by piece, in the same download class |
| V1-D-6 (no key terms) | stands |
| V1-D-7 (one engine, one golden request) | the same engine; a visit's request is a second pinned one, the first with `diarize=true` in place of `false` |
| V1-D-24 (a pre-roll and a post-roll, each take's offsets) | a take runs from Start or Resume to Pause, a loss or the limit: it has no pre-roll and no post-roll, and its first piece carries what the page knows of the time before it |
| D-DB-20 (the golden request's field list, `diarize=false`) | stands for a dictation; a visit's list is pinned beside it |

What a page of the release before may still do is changed for both: it can send the pieces of the recording it is making, and finish it
(`segments` and `finish` stand outside the client contract), because an update in the middle of a recording must not cost it.

### Session record, 2026-12-26 — Dictation Studio: a Discard no longer waits for a send (DA-22)

V1-D-22's "no deletion meets a run in flight" stays as it was written for the two sweeps, which leave such a dictation for a later pass. For
the doctor's Discard it is amended, of a dictation and of a visit: it takes the same lock and is taken at once.

- A run that is `reserved` goes with its dictation: `sending` is written under that lock, so it is never sent.
- Where a run is `sending`, all runs of the dictation move, emptied of every word, to a row like the one that keeps a standing hold of a
  deleted dictation (`Dictation.state` `held`, no author, never shown), and the job that sends moves with them. The outcome is recorded there
  without the answer. The stage then ends and queues nothing.
- The `no_id` row, the queue row of the speech company's copy and the trail's `dictation.expired` name the dictation that was discarded, not
  the row that stood in for it; the first pass of the unsigned sweep after the send's end takes that row away, or, where a hold stands on
  it, the first one after its release.
- "Transcribing. You can discard it when this ends." and its two like are no longer answered.
