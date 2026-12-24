# Ruled mutation 2026-12-24 - CPT Studio: Dictation switched on in the five practices that do not have it

## Authority

The owner's order of 2026-12-24 (D1304; docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md, DA-6: switched on in the
practices that do not have it yet, each by its own declared act, after the release is installed). Made-up patients alone, as for
every practice, until every item of cpt-studio/dictation/owed.py is done and the two vendors' contracts are signed.

## What it does

Five runs of the installer's allow-listed act `dictation-access`, one a practice, through the ruled-act door. Each writes one append-only row
(dictation_dictationaccess: on, who ran it, the sha256 of the reason) and one security event `dictation.access_set` in one transaction. No
container is started, stopped or replaced but the installer's own one-shot of the serving image; no migration, no image, no setting, no
reference data, no send to a model. From then on an active owner or reviewer of that practice who is a person sees Dictation at the next
page; the practices' review agents never do (cpt-studio/dictation/access.py).

Revision installed and serving: `019b5b58c1becb61bb450e69b460227b19325c0a` (release 6.0)

Dictation access at this act: `bariatrics-weight-loss 10b11fd4-3bd7-4db3-aeeb-2a9f177c2bde` (West Medical).
Dictation access at this act: `orthopedic-surgery 22d897fa-f6b7-4ebf-80ec-d33ba181b236` (NeuroSpine).
Dictation access at this act: `gastroenterology a2ce9b87-5a80-46fa-89f7-8eb30b18e527` (Gastroenterology Associates of Beverly Hills).
Dictation access at this act: `ophthalmology-eyes ff9fa40e-fcc2-40b2-87d0-ee74f24089c5` (Ophthalmology (eyes)).
Dictation access at this act: `anesthesia d5b0242e-83cc-44dd-b2c7-d7c3f10996aa` (Anesthesia).

## The act

In release 6.0's act checkout at the commit that carries this declaration, in the order above, each run once the one before ended with exit 0:

    bash scripts/run-ruled-mutation.sh --declaration docs/foundation/mutations/20261224-cpt-studio-dictation-access-five-practices.md -- \
      python3 -I -B cpt-studio/ops/install.py --phase manage --revision 019b5b58c1becb61bb450e69b460227b19325c0a \
      --receipts /home/claude/cpt-studio-install-20261023 --command dictation-access --workspace-id <the line's id> --access on \
      --reason-file <a 0600 file, an absolute path, one sentence that names DA-6 and no person> --by <the person who runs it, never a role>

## Before (read-only; any difference stops it)

Release 6.0's post-check and live check passed, no switch-back since, no other act under way. The Baseline taken within the hour: ten
workspaces, none closed; r42_table dictation_dictationaccess 5; r42_security_events dictation.access_set 5; the five ids above each `none` in
r46_access, the other five `on`.

## Expected delta (declared before the act)

    r42_table dictation_dictationaccess 5 10
    r42_security_events dictation.access_set 5 10
    r46_access 10b11fd4-3bd7-4db3-aeeb-2a9f177c2bde none on
    r46_access 22d897fa-f6b7-4ebf-80ec-d33ba181b236 none on
    r46_access a2ce9b87-5a80-46fa-89f7-8eb30b18e527 none on
    r46_access ff9fa40e-fcc2-40b2-87d0-ee74f24089c5 none on
    r46_access d5b0242e-83cc-44dd-b2c7-d7c3f10996aa none on

and the same five in r42_access, by category. MUST NOT change: the three containers' ids and start times, the image, every setting; every count
of documents, codes, decisions, users, memberships and workspaces but what the members' own use adds; the five rows that were `on`.

## Verification (read-only)

Each run's exit 0 and its receipt (the act, the reason's sha256, who, the one-shot's exit and its printed line "Dictation for practice <id>: on
(row N; no earlier row (off))."); a baseline after, compared with the table above. No sign-in to a practice, and no dictation made on live to try it.

## If a run does not end with exit 0

Its receipt is read first, then the practice's r46_access row: `on` means the act was done and is not repeated; `none` means nothing was
written, and it is run again. The practices after it wait until that is known.

## Undoing it

The same act with `--access off`, under a declaration of its own: one more row, nothing deleted. Dictation is then unknown (404) to the
practice's members again, none of its queued dictations is taken up, a signed note's coded document stays among its encounters, and an unsigned
dictation is still deleted after its 30 days.
