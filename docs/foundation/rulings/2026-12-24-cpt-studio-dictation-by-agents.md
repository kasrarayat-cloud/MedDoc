# CPT Studio: Dictation is finished by agents, with a library of the ten documents doctors make most in every specialty (2026-12-24)

**Owner decision, 2026-12-24, about 04:30 UTC, verbatim:** "then go ahead and finish the dictation as far as you know no more old rules with
20K codes use ai agents to handle things remmeber and dont forget no more oldmoney way also for dictaioin we use like top 10 in us world
wide and put it into out dictaion liabrary and is should be autoamted dected when doctor trying to make procedure with patiernt or on
report we have to support tables schudle any hting that related to any category of medical but not with old ruels and coding a lot with
agents".

It repeats, for Dictation, the owner's D568, D679 and D1300: a feature, a workflow or a fix is an agent's read; code carries, stores,
controls access and makes small checks of what an agent gave.

**DA-1. Agents hear, write and check the note.** One agent hears which document was dictated, one writes it, one that did not write it
checks it line by line against the doctor's confirmed words, one corrects what was found and it is checked again. The coded note path of
December (its word rules, its fixed forms, its table reader) is removed, not extended.

**DA-2. The library is the ten documents doctors make most in each specialty**, in the United States first and in general use worldwide: 49
specialties, with ten general documents and ten schedules any doctor may use, 510 kinds in all, each with its usual headings, tables and what
is usually said, in our own words. It is an example to the writing agent, never a form that has to be filled. Any other document a doctor
dictates is written too.

**DA-3. The kind of document is heard automatically** (a visit, a procedure, a report, a letter, a schedule). The doctor sees which one it
was taken for and may choose another, before or after.

**DA-4. A table or a schedule stands in any document of any specialty**, with the columns that fit what was said.

**DA-5. A mistake of the agents is cured by a better instruction, another agent's read or the doctor's own edit, never by a rule that reads
language in code.** What code still refuses is mechanical: an answer whose shape cannot be stored, a character the files cannot print, a word
too wide for its column, a header date that is no date, a note with an open question, a page that is not the one signed.

**What does not change.** The recording, the confirmed words, the signature, the PDF and Word files, the hand-off to coding (letters and
schedules are never coded), the money limit per dictation, one send at a time and never twice, the holds, discard and the deletion of audio.
Made-up patients only, until every item of `cpt-studio/dictation/owed.py` is done and the owner's contracts with the two vendors are signed.

**DA-6. Dictation is switched on in the practices that do not have it yet**, each by its own declared act, after this release is installed.

**Added 2026-12-24, with the same release's second pull request (the wording above stands as it was written).**

- *Which documents are never coded.* "Letters and schedules are never coded" is true and is not all of them: 59 of the 510 kinds are never
  sent to coding. They are the 39 schedules, the 9 letters and 11 others the library's research marked so: the anesthesia evaluations before
  and after an anesthetic, the hospice plan of care review, certification and recertification encounter, the dietitian's inpatient
  assessment and follow-up, the therapist's progress report and discharge summary, the psychologist's discharge summary and the radiation
  oncology completion summary. Each kind says it in its own file (`coded`), and the page says it before the doctor signs.
- *DA-7. The doctor can always write the document themself.* Whatever stops the agents, the words the doctor confirmed become the document,
  every sentence a line, and the doctor changes lines and adds headings. Nothing is sent, so no limit keeps them from it.
- *DA-8. A signed note is the practice's* (the owner's D452, now built): every member downloads its signed PDF and Word file from the coded
  document, each download recorded. A letter, a schedule and the other kinds that are never coded become no coded document and still open
  for their doctor alone; that is an item of `cpt-studio/dictation/owed.py`.
- *DA-9. What Dictation costs is shown* on the operator's Spending page, apart from what coding costs, and stays there when a dictation is
  discarded or deleted. One that an operator destroys (`studio/disposal.py`, with its document or its whole practice) does not count any
  more, as the coding of a destroyed document never has.
