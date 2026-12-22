# CPT Studio - the coding step moves to Claude Opus 5.6 where a paid test has shown it - 2026-12-21

Recorded by the receiving session (6407a8c0) per AGENTS.md. The working record is the lead's decision log (D1255-D1260).
Every document named here is synthetic.

## The owner's messages, verbatim (2026-12-21)

> ok then run test for Opus 5.6 and report me asap we have around $49.80 left i need to know if Opus5.6 works better since it has higher accuracy tho

> if opus 5.6 doing less lrice with higher accuracy then run it tell me what is the new workflow i dont wanna waste time

## Rulings

**R49-1 - the order and its condition.** The app's coding moves from Claude Fable 5.2 to Claude Opus 5.6 if the paid test
shows it costs less and is as accurate or better. The rule was fixed before the hard documents were sent (D1256): better is
fewer wrong codes than Fable and at least as many right; as good is no more wrong codes and a right count within two;
more wrong codes, or three or more fewer right, is not good enough and nothing moves.

**The test's result (D1256 to D1260).** On the 25 hard documents both models coded: Opus 5.6 20 right, 4 held for a
person, 1 wrong code; Fable 5.2 21, 3 and 1. "As good", not better: one run each, so one or two documents are luck. On
one of them (an incomplete colonoscopy to the splenic flexure, insurance unknown) the two models gave the two codes that
two published rules give, and three readers who were not told which model wrote which answer called them equal, so both
count as right. On twelve easier and nine more documents Opus 5.6 was right on all 21. A document costs about $0.43
against $0.96 and takes about a minute less.

**R49-2 - only what was tested moves.** The reader, the checker and the quote check of a document's own round go to
Claude Opus 5.6. The specialty check, anesthesia rounds, the reader and the checker of a round made after the practice
answered a question or corrected the date of service, the bulk upload's date reads and the document search stay on
Claude Fable 5.2, their requests byte for byte release 4.8's, each until its own paid test. Such a later round's quote
check is told nothing the practice said, so it goes where the document's own does. Dictation is not touched.

**R49-3 - nothing else changes.** The same instructions, the same effort, the same documents, no cache: each moved
request is release 4.8's with the model's name alone changed. The paused cost release (its cache, its cheaper specialty
check, its speed changes) is not part of this.

**R49-4 - a round's reader and checker are one model's**: an install between the two never pairs a reader of one model
with a checker of another. (A switch-back to release 4.8 can: that release finishes a round stopped between the two with
its own Fable checker.) A quote check already paid for is reused whichever model made it.

**R49-5 - each run is priced and recorded as the model it was sent to**, so the Spending pages and a document's ceiling
read the true cost.

## Added 2026-12-22 - the three kinds of send R49-2 left on Claude Fable 5.2 (D1268 to D1273)

The same order and the same condition: each moves only on its own paid test, its rule written before its first send.

**R50-1 - they move.** The specialty check, anesthesia rounds, and the reader and the checker of a round made after the
practice answered a question or corrected the date of service go to Claude Opus 5.6, each request release 4.8's with the
model's name alone changed.

- The specialty check: 10 of 10 made-up documents of another specialty stopped (D1268, D1269), and 21 of 21 of the
  practice's own let through.
- Anesthesia rounds (D1270, D1272, D1273): four made-up anesthesia records, two rounds each, every keyed line exact after
  the office's answer and no priced modifier released before it; two records of another specialty sent to an anesthesia
  practice, both stopped, neither coded as anesthesia when sent on. $5.00 for the six; Claude Fable 5.2 had cost about $12
  for the same six.
- Rounds after an answer, outside anesthesia (D1271, D1273): three made-up operation reports that ask one question each,
  all three exact after the answer.

One run of each document, so this says "as well", not "better". No round after a corrected date was sent; it takes the same
setting and the same texts but for the date.

**R50-2 - what stays on Claude Fable 5.2:** the bulk upload's date reads and the document search, which is off: not tried.
Dictation is not touched.

**R50-3 - a switch-back takes the models back too.** The earlier pair is started with the nine models its own revision's
installer names, read from that revision's tree, never with this installer's. Without it, going back to release 4.9 would
have brought back its program and left these three sends on the model the switch-back is meant to undo.
