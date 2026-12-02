"""Release 4 (lane BS; PLAN 3.5 and R4-18, as the lead's R4-5 leaves them): the installer's ruled act that funds named
synthetic practices with a bonus - test money: every practice is synthetic (settings.SYNTHETIC_ONLY), and nothing is
paid on this site.

    manage.py billing_grant --workspace <id> [--workspace <id> ...] --amount-cents <one of BONUS_AMOUNTS>
        --bonus-reason <a BONUS_REASONS key> --grant-ref <the act's reference> --by <the person who runs the act>
        --reason-file <path> [--note <the words the practice reads with its bonus>]

Each named practice gets one bonus through lane BC's give_bonus (its ledger row and its billing.bonus_given event,
CONTRACT P2 and A), keyed by a nonce made from the grant's reference and the practice (uuid5 of GRANT_NAMESPACE), so the
same act run again grants nothing more: lane BC answers the row the nonce already keys - a bonus an operator reversed
since (R4-19) included: it stays reversed (a reversal is never undone; another reference, or the console's bonus form,
gives it anew), and the act says so and counts it in its SecurityEvent ('reversed'), never as money the practice holds
(round 1 of the integration's refutation, INT-r1-1-4). The reference is read case and
spaces aside - upper case, every space removed (folded; round 3, BS-r3-1-3) - so the same reference typed another way
is the same act, and that one spelling is what the act keys, records and shows. Because the reference keys it,
the act run again with another amount, reason or note is another act under that key, and is refused (ANOTHER) with
nothing granted - never reported, nor recorded in its SecurityEvent, as that amount already granted - and each
practice's bonus is looked for under its account's lock, so two runs of one act at once count it once (round 2,
BS-r2-1-2). The practice reads the bonus as
"Bonus from CPT Studio" with its reason's sentence and the note; the console reads "Ruled act <reference>" as who asked,
and CPT Studio as who acted (a server act has no account).

The whole act is one transaction - every bonus and the act's own SecurityEvent (billing.grant_recorded: the person who
ran it, the grant's reference, the reason file's sha256 and length, the amount and the counts) - or none of it: a
refusal anywhere grants nothing. Refused, with nothing granted: while billing is off; an amount or a reason outside lane
BC's lists; a grant reference that is not a reference; a note longer than 200 characters or holding a character no one
can see; a practice that is unknown, named twice, closed or not synthetic; a --by that names no person; a reason file
that cannot be read. The plan's "refused in live mode" names a payment mode the lead's R4-5 removed with the payment
company: there is no live mode left to refuse.

The output names ids, amounts and counts only - never the reason, the note or a name.
"""
import uuid

from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, transaction

from studio import billing, billing_api, console, models, security_events
from studio.management.commands.grant_operator import reason_from
from studio.management.commands.issue_enrolment import person, reason_digest
from studio.operator import clean_reference

GRANT_NAMESPACE = uuid.UUID('6f1d2c3b-4a59-4e7d-8c1b-2a3e4f5d6c7b')  # the grants' nonces: uuid5 of '<ref>:<practice>'
EVENT = 'billing.grant_recorded'
NOTE_CHARS = 200
NOTHING = 'nothing was granted.'
# round 2, BS-r2-1-2: the grant reference keys each practice's bonus, so the act run again with another amount, reason
# or note is another act under the same key
ANOTHER = f'This grant reference already granted a practice another amount, reason or note; {NOTHING}'


def nonce_of(grant_ref, workspace_id) -> uuid.UUID:
    """The nonce a grant keys a practice's bonus by: the same grant and practice, the same nonce, so the act is
    repeatable."""
    return uuid.uuid5(GRANT_NAMESPACE, f'{grant_ref}:{workspace_id}')


def folded(grant_ref) -> str:
    """The grant reference as the act keys, records and shows it - upper case with every space removed - so the same
    reference typed in another case or with other spaces is the same act and grants nothing more (round 3, BS-r3-1-3;
    "case and spaces aside", as billing_console.reference_key reads a payment's reference). The one spelling feeds the
    nonce, Requested by ("Ruled act <reference>", which lane BC's writer compares on a replay), the act's SecurityEvent
    and the output alike."""
    return grant_ref.upper().replace(' ', '')


def clean_note(text) -> str:
    """The note as stored and shown: runs of white space made one space; refused when too long, when it holds a
    character no one can see or type (studio.console.hidden_in), or when, given, it holds no letter or digit."""
    if console.hidden_in(text or ''):
        raise CommandError(f'--note holds a character that cannot be seen or typed; {NOTHING}')
    note = ' '.join(str(text or '').split())
    if len(note) > NOTE_CHARS:
        raise CommandError(f'--note is at most {NOTE_CHARS} characters; {NOTHING}')
    if note and not any(char.isalnum() for char in note):
        raise CommandError(f'--note needs a letter or a digit; {NOTHING}')
    if billing_api.never_read(note):  # the practice reads it with its bonus
        raise CommandError(f'--note holds a word the practice never reads (credit, token, cost, provider, an AI '
                           f"vendor's name, or a system detail such as a trace, a request id or an HTTP status); "
                           f'{NOTHING}')
    return note


def practices(values) -> list:
    """The practices named, each once, open and synthetic, in a stable order (the accounts are locked in it)."""
    found, seen = [], set()
    for value in values:
        try:
            workspace_id = uuid.UUID(str(value))
        except ValueError:
            raise CommandError(f'A --workspace is not a workspace id; {NOTHING}') from None
        if workspace_id in seen:
            raise CommandError(f'Workspace {workspace_id} is named twice; {NOTHING}')
        seen.add(workspace_id)
        workspace = models.Workspace.objects.filter(pk=workspace_id).first()
        if workspace is None:
            raise CommandError(f'No workspace has the id {workspace_id}; {NOTHING}')
        if workspace.closed_at is not None:
            raise CommandError(f'Workspace {workspace_id} is closed; {NOTHING}')
        if not workspace.synthetic_only:
            raise CommandError(f'Workspace {workspace_id} is not a synthetic practice; {NOTHING}')
        found.append(workspace)
    return sorted(found, key=lambda workspace: str(workspace.pk))


class Command(BaseCommand):
    help = ('Fund named synthetic practices with one bonus each (test money), repeatable by its grant reference; the '
            'reason is read from a file.')

    def add_arguments(self, parser):
        parser.add_argument('--workspace', action='append', required=True, help='A practice to fund; repeat it.')
        parser.add_argument('--amount-cents', type=int, required=True, help='One of the bonus amounts, in cents.')
        parser.add_argument('--bonus-reason', required=True, help='The bonus reason the practice reads.')
        parser.add_argument('--grant-ref', required=True, help="The act's reference: it keys the grant's bonuses.")
        parser.add_argument('--by', required=True, help='The person who runs the act (never a role).')
        parser.add_argument('--reason-file', required=True)
        parser.add_argument('--note', default='', help='The words the practice reads with its bonus (optional).')

    def handle(self, *args, **options):
        if not billing.enabled():
            raise CommandError(f'Billing is off (CPT_STUDIO_BILLING=off), so there is no account to fund; {NOTHING}')
        by = person(options['by'])
        reason = reason_from(options['reason_file'])
        amount = options['amount_cents']
        if amount not in billing.BONUS_AMOUNTS:
            raise CommandError(f'--amount-cents is one of {", ".join(map(str, billing.BONUS_AMOUNTS))}; {NOTHING}')
        bonus_reason = options['bonus_reason']
        if bonus_reason not in billing.BONUS_REASONS:
            raise CommandError(f'--bonus-reason is one of {", ".join(billing.BONUS_REASONS)}; {NOTHING}')
        try:
            grant_ref = folded(clean_reference(options['grant_ref']))  # case and spaces aside (round 3, BS-r3-1-3)
        except ValueError:
            raise CommandError('--grant-ref is at most 60 letters, digits, spaces and . _ : / # -, with at least one '
                               f'digit; {NOTHING}') from None
        note = clean_note(options['note'])
        workspaces = practices(options['workspace'])
        requested_by = f'Ruled act {grant_ref}'
        granted, already, taken_back = [], [], []
        try:
            with transaction.atomic():
                for workspace in workspaces:
                    nonce = nonce_of(grant_ref, workspace.pk)
                    # the account's lock first (CONTRACT P2), then the look for the bonus this reference keys: a run
                    # of the same act at once is judged after the other's commit, and counted as already granted
                    account = billing.account_for(workspace, create=True, lock=True)
                    before = models.LedgerEntry.objects.filter(idem_key=f'nonce:{nonce}').exists()
                    try:
                        entry = billing.give_bonus(account, amount_cents=amount, reason=bonus_reason, note=note,
                                                   requested_by=requested_by, by=None, nonce=nonce)
                    except ValueError:  # lane BC's writer: the reference's key already names another act
                        raise CommandError(ANOTHER) from None
                    if (entry.amount_cents, entry.reason, entry.note) != (amount, bonus_reason, note):
                        raise CommandError(ANOTHER)  # the contract's writer answered an earlier, other bonus
                    (already if before else granted).append(workspace.pk)
                    # R4-19: a bonus an operator reversed since stays reversed - a replay never gives it again - and is
                    # never reported as money the practice holds (INT-r1-1-4); read under the account's lock, which a
                    # reversal takes first
                    if before and models.LedgerEntry.objects.filter(reverses_id=entry.pk).exists():
                        taken_back.append(workspace.pk)
                security_events.record(EVENT, actor_label=by, grant_ref=grant_ref, amount_cents=amount,
                                       workspaces=len(workspaces), granted=len(granted), already=len(already),
                                       reversed=len(taken_back), reason_sha256=reason_digest(reason),
                                       reason_chars=len(reason))
        except billing.ActRefused as refused:
            raise CommandError(f'A bonus was refused ({refused.code}); {NOTHING}') from None
        except DatabaseError as exc:
            raise CommandError(f'The database refused the act or its record ({type(exc).__name__}); {NOTHING}') from None
        self.stdout.write(
            f'Billing grant {grant_ref}: a bonus of {billing_api.money(amount)} recorded for {len(granted)} '
            f'practice(s){": " if granted else ""}{", ".join(map(str, granted))}; {len(already)} already granted by '
            f'this reference{": " if already else ""}{", ".join(map(str, already))}.'
            + (f' {len(taken_back)} of them reversed since (none of that bonus is held now, and this reference never '
               f'gives it again): {", ".join(map(str, taken_back))}.' if taken_back else ''))
