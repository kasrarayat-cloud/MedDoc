# CPT Studio — Dictation Studio live: speech sends to ElevenLabs and note sends to Anthropic — 2026-12-06

The owner's recorded go for Dictation Studio's live sends (Dictation's specification, section 8.2 item 14, class d),
recorded by the receiving session (b2984a7a) per AGENTS.md, in the commit that also switches the installer's global
Dictation switch on (DECISIONS D682). CPT Studio's installer names this file twice on release 4.2's app phase:

- `--speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md` (`--speech-mode live`);
- `--note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md` (`--note-mode live`).

The installer refuses either unless this file is tracked at the revision it installs (`ops/install.py`, `phase_app`),
and the application refuses a live send while the matching setting is empty (`SPEECH_AUTHORIZATION_REF`,
`NOTE_AUTHORIZATION_REF`). The coder's authority (`2026-10-23-cpt-studio-gi.md`) is not reused: it covers no new
vendor. D448's go covers the paid accuracy test only and is not this authority.

## The owner's messages, verbatim

D676, 2026-12-05 (the go for live):

> also put Dication to tasks we have to finish it asap and bring into live AS WELL

D562, 2026-12-03 (every medical category; live, then his own trial):

> Dictaiton should be for all medical categories remmeber this and also test the dication with another ai either paid
> from elevn lab or anything you want i just want to have it asoon in live walk then ill try alter by my self

D545, 2026-12-02 (the live speech key, placed by him at `/etc/cpt-studio-provider-sources/speech-elevenlabs.env`):

> i put a new key full access on that lcoation you told me dont worry about ful laccess i put ootion if the key goes
> leaked out autoamticlly disable it

D448, 2026-11-26 (the vendor and its newest model; the BAA comes before real patients):

> we will use the best and newset model of elevnlab jsut give me the code to store the key for ya and also how many
> days for keeping data honestly dont know what strantd and hippa tells? later we probaslbly have to get a storage as
> well but for now how man ydays we keep idk check what is strnatdd and what hippa says

## What this authorizes

1. **Speech sends**: a doctor's recorded dictation is sent to ElevenLabs' speech-to-text (`scribe_v2_medical`, D454)
   with the key the owner placed (D545), copied by the installer's secrets phase into `/etc/cpt-studio` and bound
   read-only into the worker alone.
2. **Note sends**: the doctor's confirmed transcript and the chosen note type are sent to Anthropic (Claude Fable, the
   coder's model and credential) to write the note, and the line check runs before Sign.
3. **Where**: CPT Studio's live install from release 4.2, in each practice that its own ruled act has switched on
   (`--phase manage --command dictation-access`), every medical category CPT Studio codes (D562).

Added 2026-12-28 (DA-25 of `2026-12-24-cpt-studio-dictation-by-agents.md`, decided by the session): a note send carries
the day of the recording as well, its weekday and its date, because the year of a dated schedule is a guess without it.
The header that the doctor types is still sent to nobody.

## Its bounds, each held by code already on main

- **Synthetic only.** `settings.SYNTHETIC_ONLY` is `True`, and while it is false and `dictation.owed.OWED` is not
  empty, Dictation is off for every member (`dictation.access.on_for`). Each dictation is attested synthetic by its
  own doctor before a note is sent (the note's live gate). OWED names, among others, Zero Retention Mode with
  `enable_logging=false` on every speech send, the legal hold, the per-recording key, and a fresh second factor at
  signing.
- **Real patients need more first**: the ElevenLabs enterprise contract with a BAA and Zero Retention Mode, and a
  separate Anthropic HIPAA organization (Dictation's specification, section 8.2 item 7; D448). Neither is authorized
  or implied here, and lifting `SYNTHETIC_ONLY` is the owner's own decision (item 13).
- **Money**: at most $3 of speech and note sends per dictation (`DICTATION_CEILING_USD`, item 5), two dictations at
  once, 15 minutes at most per dictation.
- **Each practice stays off** until its own ruled act switches it on; the global switch opens nothing by itself.
- **No vendor copy is deleted** without the owner's go (`DICTATION_VENDOR_DELETE = 'hold'`).
- **Not authorized**: any real patient's audio or words, any purchase or new agreement, deleting data, or paid tests
  beyond the caps the owner set for them (D450).

## Recommended to the owner, not a gate for synthetic dictations (D453)

In the ElevenLabs account: switch "Data use" off, and narrow the key (speech-to-text only, a credit limit, this
server's address). Both become gates before any real patient's audio is sent.

## Added 2026-12-26: a recorded visit

The owner's go of 2026-12-26 (DA-21 in `2026-12-24-cpt-studio-dictation-by-agents.md`), verbatim: "i approve your idea", to
this: "today the note comes from what the doctor dictates. It could also listen to the whole visit, doctor and patient
together. That's a bigger step: the patient has to agree to be recorded, and each visit would cost more."

- **Speech sends** (point 1) cover the recording of a whole visit too, everybody in the room who agreed to it: the same
  vendor, model, key and address, in parts of about fifteen minutes at most, with the voices told apart (`diarize`).
- **Note sends** (point 2) cover what was said in that visit as the machine wrote it down, with the voices' numbers: no
  confirmation of the words stands before them. The doctor reads the note, corrects it and signs it, as ever.
- **Money and length**, for a visit: at most $12 of speech and note sends (`VISIT_CEILING_USD`) and 60 minutes
  (`VISIT_MAX_SECONDS`). A dictation keeps its $3 and 15 minutes. Four of either are worked on at once, no longer two.
- **Unchanged:** made-up patients only, here a role play in which everybody who can be heard agreed to be recorded; every
  other bound above. Before a real patient's visit the list `dictation.owed.VISIT` must be empty as well as `OWED`.
