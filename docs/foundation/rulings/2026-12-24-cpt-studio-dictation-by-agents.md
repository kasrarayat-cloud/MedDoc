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

**Added 2026-12-24, with the pull request that begins the real-patient work (the wording above stands as it was written).**

- *DA-10. Every signed document opens for the practice*, not only the coded ones: a letter, a schedule, another kind that is never coded, or
  a note whose coding waits stands on a page of its own (`/signed/`) for every member, open while the practice's Dictation is off, each page
  and each file recorded as read before it is served. This ends DA-8's second sentence. The recording, its words and an unsigned document
  stay their doctor's alone.
- *DA-11. A leaving practice's export holds its signed dictations* (the owner's D448): the files, the text, the words the doctor confirmed
  and the note as data, coded or not. No recording; of what is not signed, the count. They go into the one export CPT Studio already makes,
  not into a command of its own as the design's DS-D-34 had it: one act, one record of it, nothing an operator can forget to run.
- *DA-12. A real recording is sent only where the vendor keeps nothing.* The moment an installation allows real patients, the address a
  recording goes to asks for Zero Retention Mode, and the sender refuses any other. An account without the vendor's enterprise contract is
  refused by the vendor. What such an answer says of a copy to delete is seen only on that account, so the item stays in `owed.py`.
- *DA-13. A recording is not scanned for malware.* It arrives as bare sound samples, at most 15 seconds in a piece, and is never opened
  as a file of any kind: CPT Studio writes its own header before the samples, sends them to the speech service, and returns them to
  the doctor who made them alone, as bytes their browser plays as sound. A scanner reads file formats, and there is none to read. The scan
  of uploaded documents (D5) is another question and still open.
- *DA-14. A practice's legal hold stops every deletion of its records* (the design's V1-D-10), not Dictation's alone: the recording's and the
  unsigned dictation's windows, a doctor's Discard, the speech vendor's copy, a file no row names, and the disposal of a document or of the
  practice. It is set and released only by a declared act of the installer, each a row that stays, and the console shows it. A practice that
  is held works on as before, and its doctors are told that their records are kept; they are offered no Discard. The act is answered once
  the deletions under way have ended. After a restore from a backup the holds are set again, and the disposals' ledger is replayed, before
  anything of CPT Studio serves; both acts bring an older backup's database to the installed release's tables themselves. What the ledger
  says was destroyed of a held practice stays as the restore brought it back, until its hold is released and the ledger is replayed again.
- *DA-15. A recording has a key of its own, and its deletion destroys the key* (V1-D-11). It is built and sleeps: stored files are not
  sealed yet (`FILES_ENCRYPTION` is off; its key belongs on the server first, and an older release could not read a sealed file). The owed
  item now asks for that switch.

**Added 2026-12-24, with the pull request that asks for a passkey at signing.**

- *DA-16. A doctor approves each signature with a passkey* (the design's V1-D-11). Every use checks the person by a fingerprint, a face
  or a PIN, so a computer left open signs nothing. Once real patients are allowed, every signature asks for one. While only made-up patients
  are taken, it asks from the day the doctor sets one up, and goes on asking after CPT Studio removed it: the next one is set up first. What
  is approved is the very text on the screen, once. The first is set up with the account's password, each next one with a passkey the account
  has, ten at most; the doctor removes none themself, because whoever holds a lost device could too, and CPT Studio's console removes all
  of a person's by a recorded act, while what they signed still names the passkey. It is asked for at a signature alone, not at the sign-in
  (D402 stays open).

**Added 2026-12-24, with the pull request that seals the stored files.**

- *DA-17. Stored files are sealed with a key that only this server and the owner hold* (the owner's D16, release 1's F1). Every original,
  converted PDF, report, recording and signed file is sealed with its practice's own key, which the database keeps wrapped by one key that is
  never in it. It is built and sleeps: nothing is sealed until a release switches it on, and that release waits for the owner's safe copy of
  the key, because without it nothing sealed opens again. The stored bytes say what they are, never the switch, so plain and sealed files
  stand side by side and both read. What is stored already is sealed by a recorded act, one file at a time, the old file kept until the
  sealed one was read back and found the same. A practice's disposal destroys its key last. No way leads back to a release that cannot read
  what is sealed, and no pair starts without the key that opens it.

**Added 2026-12-25, with the pull request that lets a doctor add to a document they signed and prints a practice's letterhead.**

- *DA-18. A signed document is corrected by an addendum, never by changing it.* A doctor who finds a mistake in a document they signed, or
  has something to add, dictates an addendum on that document's page: a document of its own, dated and signed on the day it is made, that
  stands beside the first. The first one's files stay byte for byte. The addendum's header is that document's as it was signed, its title is
  "Addendum: " and that document's title, and a line under the header names the document, its reference and when it was signed; neither the
  doctor nor an agent changes any of these. The agents read the signed document, without its header, and the addenda to it that are signed
  already. They are told to say, for a correction, where it stands, what stands there and what is right, to repeat nothing else, and to put
  to the doctor what contradicts the signed document without being called a correction. No code reads any of it. Only the doctor who signed a
  document adds to it; it can have several addenda, and an addendum has none of its own. Wherever the document is shown or listed as signed
  it says when an addendum was signed and leads to it, and the addendum leads back. An addendum is never sent to coding: the page of the
  coded document says that its codes are made without it, and coding a document again together with its addenda is not built. Who destroys
  the document destroys its addenda with it, a legal hold keeps all of it, and a leaving practice's export holds each addendum in its
  document's folder.
  *Added 2026-12-25, with the pull request that shows an addendum to the person who bills.* That an addendum was signed is said, with the
  date, the time and its zone, wherever the coded document or its codes are met: on its page, in the box a code is approved or rejected in,
  in the word after an act when one was signed since, on its row in every list, on the start page, and above the codes of every report made
  from then on; a report made before is an earlier one. The start page tells of it for seven days, or since the member's previous sign-in
  where that is longer ago, and leads to every such document. The document's record bundle holds each signed addendum's files beside the
  note's. No code changes and no act is refused for any of it: the practice decides. An addendum begun and not signed is named to its doctor
  alone, on the signed document's page and where another one is begun.
  *Added 2026-12-25, with the change that codes a note again with its addenda:* it is built now, and the sentence that says it is not no
  longer stands. A member who may start a coding presses "Code again with the addendum" on the coded note's page; nothing starts by itself,
  and on real documents the automated agent cannot press it. The next coding review of the same document reads the note and every signed
  addendum to it, one after the other, exactly as they were signed: no code composes, marks or reads them, and the agents that code are told
  nothing new. Approvals stay with the review they were given on, so the new codes need their own. It is the same document, charged once.
  Afterwards the page, the report and the Excel file say the codes were made from the note and its addendum, and only an addendum signed
  later is told of as left out. Where the coding asks a question, the note's own doctor reads beside it that an answer can also go into the
  record of the note, by an addendum. The start page's time is this from now on: it tells a member of an addendum for seven days from their
  first sign-in after it was signed, so nobody who comes back after a longer absence is told only once.
- *DA-19. A signed document carries its practice's letterhead, and an owner of the account sets it.* Under the practice's name, on page 1 of
  the PDF and the Word file, stand its address (at most three lines), its phone and its fax, each only where one is given; a logo is not
  built. Every change is kept as a new entry: the latest is in force, each signature names the entry it printed, and a document already signed
  keeps what it printed. The doctor sees the letterhead above the document they sign, and one that changed since is shown again before
  anything is signed. The signed text, which is the text that is coded, holds none of it. "Copy text" puts a signed document's text on the
  clipboard exactly as it was signed; it is asked for at the press and recorded as a read, like the document's files.

**Added 2026-12-25, with the pull request that opens Dictation to phones and to every current browser.**

- *DA-20. A doctor dictates in any current browser, on a phone or a tablet too.* It replaces the design's V1-D-16, desktop Chrome and Edge
  alone, which the page said and nothing held anyone to. The whole way, from the first press to the signed file, is walked in Chromium, in
  Firefox and in WebKit, the engine of Safari, and the recording with a finger on a phone's screen. What no trial on this server shows is
  said where it is announced: a real phone's call or lock in mid-sentence, and an iPhone's own microphone and passkey sheet. A microphone
  that goes while the doctor speaks ends the take where it was. What was said is kept and sent, the page says it at once and asks for the
  microphone again; one that is gone again within seconds, or that the browser does not give, waits for the doctor's press. A press on a
  muted microphone records nothing and says why. The button opens only once the first sound has come: until then a microphone that starts
  slowly would lose what is said into it. One that gives no sound is said to be silent. Nobody dictates into nothing. Another window in
  front of the page ends the take in the same way, and is said. What is said of the microphone has a place of its own: it covers no other
  message, and nothing is called kept that was not. A second finger on the screen ends no take. What the server has of a recording is what
  the next take goes on after, whatever ended the last.

**Added 2026-12-26, with the pull request that lets a doctor record the whole visit (the wording above stands as it was written).**

**Owner decision, 2026-12-26, 03:13 UTC, verbatim:** "i approve your idea". It answers this, the last paragraph of what they were told at
02:43 UTC the same night: "One idea, not started: today the note comes from what the doctor dictates. It could also listen to the whole
visit, doctor and patient together. That's a bigger step: the patient has to agree to be recorded, and each visit would cost more. If you
ever want it, tell me." At 03:48 UTC they were told how it will work, and that a rough estimate for a visit of 20 minutes is 30 to 80 cents
before coding. No paid test and no real patient is part of that word.

- *DA-21. A doctor may record the whole visit instead of dictating, and the agents write the note from it.* The two ways stand side by side.
  A dictation stays what it was, to the byte of what is sent for it, but for one request: the agent that corrects a note is told what the
  document names as not said, so that a correction no longer shortens that list. What the session decided under the owner's word:
  - *Who speaks, and what a sentence of a visit means, is an agent's read.* The speech service gives every voice a number, names nobody and
    is sometimes wrong. No code turns a number into a person, joins two of them or drops a line for one. The agent that writes the note says
    whom it took each voice for, the agent that checks it reads that as a claim, and the doctor sees it beside every quote.
  - *Everybody in the room agrees first.* The doctor asks them and confirms it at every visit, in a box that is empty every time; without it
    nothing is recorded, sent or signed. The time and the wording that was confirmed are kept. One rule for every state, the strictest
    one's. The note never says of itself that anybody agreed to be recorded.
  - *Nobody confirms an hour of talk.* The note is written from what the machine wrote down, and every line of it shows what was said, by
    which voice, and plays it. The talk is no document of the doctor's, so DA-7 (the doctor can always write the document themself, from
    their own words) does not hold for a visit: where no note can be made, they try again or dictate it.
  - *What is left out harms as much as what is invented.* The agent that checks the note first lists the facts of the talk and looks for each
    of them in the note, and only then takes the note's sentences back to the talk.
  - *Nobody talks into nothing.* While a visit runs the page shows that it records, and says it loudly when it does not. Whatever was not
    recorded, or could not be written down, is told to the agents in its place and to the doctor above the note, in minutes.
  - *Limits of its own:* 60 minutes and 12 dollars for a visit; a dictation keeps its 15 minutes and 3 dollars.
  - *It is written down in parts.* A visit is sent to the speech service in parts of about fifteen minutes at most, each a send like a
    dictation's, and trying again sends only the parts that are missing.
  - *The recording stays in the pieces it came in*, and is kept and deleted as a dictation's: thirty days after the signature, which is the
    default the session set under D448, not a number the owner chose.
  - *Real patients wait for more than a dictation does:* the list `VISIT` in `cpt-studio/dictation/owed.py`, each item with the work or the
    word that settles it.
  - *Not built:* a visit by video or telephone, one in another language, correcting the written-out talk, and naming the voices by hand.
  The older points that hold for a dictation and not for a visit are named in one entry of 2026-12-26 at the end of
  `2026-10-23-cpt-studio-gi.md`; the authority to send stands in `2026-12-06-dictation-studio-live.md`, with its own addition.

**Added 2026-12-26, with the pull request that lets a doctor discard a dictation while a step of it is under way (the wording above stands
as it was written).**

- *DA-22. A Discard is taken at once, whatever step of the dictation is under way.* It was refused while a send of it was out (V1-D-22),
  because a deletion would have taken along what the send costs and the id of the copy it leaves at the speech company. A visit's steps last
  minutes, and a patient who takes their yes back asks for the deletion now, so it stood on the list `VISIT` of what must exist before real
  patients; it holds for a dictation too. The dictation, its sound and its words go with the doctor's press. What is out, or going
  out at that very moment, cannot be called back and is paid for; its answer is not kept, and nothing more is sent. The ids, counts,
  checksums and costs of its sends stand on a row that is nobody's and holds no word, until the send has ended and no hold stands on it:
  neither one the send set at its company, which waits for an operator, nor a legal hold. Then the costs are written into the trail under
  the id of the dictation that was discarded, the copy at the speech company is queued as any other, and the row goes too. A legal hold and
  a signed document refuse a Discard as before. Decided by the session: nobody loses anything by it.
  *Added 2026-12-27, with the pull request of the small things after release 6.7:* the row goes at the first pass of the sweeps after that.
  Where a hold stood at the press it had stayed for thirty days at least, and with it the name and the note of the operator who released
  that hold.

**Added 2026-12-28, with the pull request that carries what the first whole accuracy test with the live agents showed (the wording above
stands as it was written).**

- *DA-23. A dose or a measurement said without its unit gets the unit it always comes in at such a number.* Doctors say "metoprolol 50
  daily" and "aortic root 3.6". The agents kept such a number bare and named its unit beside the document as not said, so the doctor had
  to type it, in nearly every note: that is what the first run of the whole accuracy test with the live agents showed on 28 December
  2026, on the owner's word "test it". Now the writer and the corrector write the unit. Where more than one is possible they leave it out
  and name it, as before, and the second reader knows that it is right there. Which unit a number "always" comes in is the agents' own
  judgement: no code and no list of ours names one (DA-5). It holds for a dictation and an addendum. The agents of a recorded visit have
  been told the same of a dose since they were made, and nothing they are told moves. The doctor reads every line before they sign, as
  ever. Decided by the session.
- *DA-24. What the dictation leaves in doubt is asked, also where the writer has named it as not said.* In one dictation of that test every
  finding is on the left and the planned operation is called right. The writer kept both and named the conflict in the list of what was
  not said, and the second reader, who is told not to repeat what already waits for the doctor, reported nothing. So the doctor would have
  read of it and could have signed without settling it. The second reader of a recorded visit has been told since DA-21 that of such a
  list the doctor is told, not asked, and that a doubt which stands only there is reported all the same; the second reader of a dictation
  is told the same now, in the same words. Such a doubt is then a question that must be answered before the signature. What an addendum
  leaves in doubt (it contradicts what stands without saying that this is a correction, corrects what stands nowhere, or leaves open which
  place is meant) counts as such a doubt too, in so many words: a reader who took the sentence alone would have had to pass over it.
  Decided by the session.
  *Both seen with the live agents the same day*, on sixteen made-up documents: every bare number got its unit, and the two that could
  have been either of two units were left open and named. The operation on the other side was asked in three runs of three, and so was an
  addendum that starts amoxicillin and says "no drug allergies" for a patient whose signed note lists penicillin.

**Added 2026-12-28, with the pull request that gives a dictated schedule its dates (the wording above stands as it was written).**

- *DA-25. Where the doctor dates one step of a schedule, the steps still to come have their dates.* A doctor says "twelve cycles, every
  14 days, starts January 11". The calendar that the live agents wrote on 28 December 2026 dated the first cycle, said "Day 15", "Day 29"
  and so on of the others, and named the year beside the document as not said, so the doctor had to reckon eleven dates by hand. No agent
  knew what day it was. Now the writer reckons the date of every step still to come from the one the doctor dated, wherever there can be
  no doubt about the day, and the second reader reckons each of them itself and compares. That holds for a dictation, an addendum and a
  recorded visit. Where the doctor dates no step, the schedule stands in their own terms, as before. All of this is the agents'
  judgement: no code reads or reckons a date (DA-5). Decided by the session.
  *The principle: a date is reckoned only where there can be no doubt about the day.* There is doubt where the rule can be counted in two
  ways ("monthly"), where a step after the dated one had come due by the day they spoke, and where anything else they say puts in
  question whether the course still runs by the rule, as "he's still on the 40" when the 30 was due. There, and for a step that lay
  behind them, only the dates that were given stand, with the rule below. The doctor lifts the doubt by saying how it goes on: on
  schedule, the others stay, the later ones move with it, or from a new date.
  *Why,* in two cases. "Started FOLFOX January 11, planned for twelve cycles, every 14 days. Continue", said on March 22: nobody says how
  the course went, and one cycle held for a week makes every date from April 5 on wrong. "Weekly for four weeks, then every eight weeks,
  first dose January 5" gives after January 26 either February 2 or March 23.
  *How it came to this.* Three rounds of readers told to refute the words found, the same day and before the merge, first the course under
  way ("today is cycle three", two days later than the rule had it), then "he's still on the 40", which stood in no list of such words,
  then the course of which nobody says how it went and the rule that can be counted in two ways. Each time the words asked for dates that
  may be wrong, and told the second reader that they had been said. One principle stands now in the place of a rule with its exceptions.
  *Known limits.* A date too few: a schedule in months, one that can be counted in two ways (from the change on) and one without an end
  stay undated, and so does a course already past its second step when they spoke, even where it runs on time, unless they say so. A date
  that is no longer right: when the doctor changes the first one by hand, the others stay as they were until the doctor asks for them in
  writing.
  *Asked of the doctor since then:* which is right where a weekday does not fit its date ("Monday January 5th" in 2027, a Tuesday), with
  a word on the dates that were reckoned from it, and whether the later steps move too where an addendum moves or holds one dated step of
  a signed schedule and does not say. A single appointment that hangs on no rule may draw that question too: one question too many,
  accepted.
  *What is new in what goes to the AI:* the day of the recording, its weekday and its date, stands now as a line of its own above the
  dictation or the talk ("RECORDED ON Monday, December 28, 2026"), in every request to the writer, the second reader and the corrector.
  Without it the year of a dated schedule is a guess: "starts January 11" names none, and an agent does not know in which year it was
  said. It is the day the recording was begun, as it was where the practice is; no hour and no place goes with it. The agent that hears
  the kind is not told it. The day shows which year is meant and which steps are still to come, and serves for nothing else: it is not
  written down, no other date gets a year from it, and "tomorrow", "next Thursday" and "in two weeks" stay as they were said. The header
  that the doctor types (the patient's name, the dates of birth and of service, the place, the insurance, the referring clinician) is
  still sent to no agent. Where the practice's time zone cannot be loaded they are told no day, and nothing stops for it.
  *With it, what the doctor typed is still told after a request in writing.* A doctor settles a doubt by changing the line. When they then
  asked for something in writing and the corrector wrote that line anew, it was an agent's line again, nothing said that they had settled
  it, and the check after it could ask the same once more. Now each line they had typed that is no longer theirs in the new document is
  told to the agents among what the doctor decided: that until the request listed next it was their typed line, under which heading, and
  its words, which stood in the document that was sent with the request. "Until", because it stands no longer: a request may have been
  "take the last line out", and no later correction may put it back.
  *Tried without a send.* On 28 December 2026 the words that stand were put to 38 fixed cases, their answers written down before an agent
  saw one: of 152 answers of fresh readers to the app's own requests, the 76 of the writer hold every date that has to stand and none that
  may be wrong, and the second reader found each of the 38 planted mistakes and put no wrong date into a right document. The day of the
  recording stands in none of the 76. Tried earlier that day, with the wording before this one: a line that a request in writing had taken
  out stayed out at the next; what is told of such a line has not moved since. The live agents have not written a document under these
  instructions yet.
  *Corrected later the same day, after the merge.* Two sentences above say more than the code does: "as it was where the practice is" and
  "where the practice's time zone cannot be loaded". No practice has a zone of its own here. The day is reckoned for every practice in the
  one zone that the site is set to (`DICTATION_PRINT_TIME_ZONE`, Pacific time), the same in which the times on a signed document are
  printed; where that zone cannot be loaded the agents are told no day. So a recording begun in New York between midnight and three in the
  morning carries the day before. A zone for each practice is not built.
- *DA-26. What the doctor changes by hand after a check, that check has not read: the page says so and offers another, which asks
  about a slip of the hand.* The second reader reads the document as it stands at that moment. When the doctor changed a line
  afterwards, the page went on saying "Checked against your words.", and offered no new check: one could be had only by asking for
  some change in writing. Now the server tells the page whether the document was changed by hand after the check that stands. The
  page then says "Checked against your words before you changed it.", and beside Sign, once nothing else is open there, "You
  changed it after the check." with "Check again", which has the document read once more as it stands, for about a cent.
  *What counts as a change by hand* is what alters what the second reader is given: a line, a title, a heading or a column's title typed
  anew, a line added, deleted or put under a new heading. A field of the typed header does not (it is sent to no agent), nor does a line
  saved as it was, nor "Use the correction" or "Keep it as it is" beside a finding: that is the doctor's answer to the reader's own words.
  What was changed and then changed back still counts: one offer too many.
  *It is an offer and no condition.* The doctor may sign what they typed without another check, as before: they answer for it, and most
  changes by hand need none. Nothing is sent without their pressing it. The check asked for this way changes nothing by itself: what it
  finds is shown to the doctor, and no corrector is sent for. Where it gets no answer, the check that stands goes on to stand, the
  doctor can sign as before, and the page brings them back beside Sign, where it says that the document was not checked again, and why;
  who reads the conversation of a visit or types meanwhile is told and stays there. While it cannot be had the page says so in place of
  the offer: something sent before waits for somebody to look at it, the last try met the limit for this document, or the service does
  not respond.
  *A slip of the hand is asked about.* The reader was told never to report what the doctor typed as wrong, so 250 mg typed for a
  dictated 25 mg would have stood under "Checked against your words." Now the reader asks about what they typed, in a line, the title
  or a heading, that says something else than was dictated, would harm if it were a mistake, and by nothing shows that it was meant: as
  a question to the doctor, never as a correction. What may as well be a change of mind is theirs and is not asked about. What they
  have answered is not asked again: that they kept a line although it was pointed out, or typed it anew or took it out after it was, is
  told to every later check. But a new slip is a new question, in the same line too, for a line that is typed because of a question can be mistyped as
  any other. For this the second reader's instruction has three sentences more, for a dictation and for a visit
  (`dictation-agents@7`). No code compares a dose, a side or a date.
  *What it is good for besides.* DA-25 left open that a first date changed by hand does not move the others. The agent that checks sees
  that.
  *Tried without a send.* On 28 December 2026 fresh readers answered the app's own checking requests for made-up documents, the right
  answers written down before. With the words that stand, each of 14 slips drew its question, five of them in a line that had been
  asked about before, one in a title and one in two headings; none of 25 changes that a doctor makes on purpose was asked about, nor any
  of 15 answers, titles and headings that were meant so. A wording before that one, which called everything settled that had been asked
  about once, had asked about all of 22 slips in lines not asked about before; the words of the release before asked about 1 of 14. In six
  schedules whose first date had been changed by hand the one question was whether the later dates stay or move too, with the dates they
  would have. The live agents have not been asked yet.
  *Corrected later the same day, after the merge.* "For about a cent" above was never measured, and it is too low. The paid test of
  28 December 2026 made 79 such checks: 2.6 cents each on average, 1.5 cents or less for 7 of them, and 3.6, 5.6, 8.6 and 11.3 cents
  for the four recorded visits. The instruction has grown by three sentences since. The page names no price.
- *DA-27. A practice has a time zone of its own, and a document keeps the one it was started in.* Until now Dictation printed Pacific
  time for every practice, and the coding pages and the reports printed UTC, which no office here counts in. A recording begun in New
  York between midnight and three in the morning carried the day before.
  *The practice's zone.* An owner of the practice sets it on the Team page, and CPT Studio on the console, where a practice is made. On
  offer are the zones of the United States (Eastern, Central, Mountain, Arizona, Pacific, Alaska, Hawaii, Puerto Rico); never UTC. A
  practice that has chosen none has the site's, Pacific time. It is one nullable column of the practice, so a release before this one
  goes on without it. A person can own two practices and is in one of them at a time: the request names the practice its page shows, and
  where that is no longer the one, nothing is set.
  *A document that was dictated keeps the zone in which it was started*, with the document itself: every time and day that is shown,
  printed or told to an agent of it, its signature, its files, the day of the recording, the day on which the recording is deleted, and
  the line of an addendum that names the document and when it was signed. So nothing that was signed can come to say another time than its
  paper, no document that is open changes under the doctor, and one agent cannot be told another day than the next. A new choice holds for
  what is started from then on. The one exception is a release before this one, put back: it knows no zone of a document, prints the
  site's on what is signed there, and this release then tells that moment in the document's own (ops/INSTALL.md).
  *The coding pages* show every time in the practice's zone as it is now, by its name, in the form that Dictation prints: 14 Jan 2027,
  9:30 PM PST. *A report* carries the zone it was made in. One that was made before stays as it was made and downloads as before: its
  times name their zone, and none of them is wrong. Asked for again, a PDF still current is given out as it is; an Excel file is made
  anew in the practice's zone, as after every change of its writer (EXCEL-SPEC D-X-29), and the older one stays listed beside it.
  *What stays in UTC:* what is stored; what one machine reads from another (the contracts, the exported record, a file's own properties);
  and the bill, whose months, due days and pause days are counted in UTC and say so. Dates without a time (the date of service, of birth)
  are no moments and are never converted. The operator's console keeps the operator's zone.
  *Nothing falls back to another zone without a word.* Whether the image can load every zone on offer is checked before a release is
  installed; where one cannot be loaded all the same, Dictation refuses as before, and a report is not made.
