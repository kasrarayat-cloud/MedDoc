"""Export documents' coding rounds for scoring (FEATURES-SPEC R3-18; 8.4 step 4): run INSIDE the synthetic test
instance's container, it writes one JSON document (schema cpt-studio-eval-export@1) to stdout - every round of each
named encounter as stored, every run with its usage, its final message and the console's own figure for it, the found
answers and their actions, the answers and decisions, the audit and security rows, the page's own JSON
(studio.customer.encounter_json), the official ICD-10-CM rows for every code the rounds hold, and the instance it ran
on. It is content (the documents' text, quotes, answers): it goes into the seal, never into the repository.

``ops/`` is not in the image (deploy/.dockerignore), so the script is fed on stdin to the image's own Django shell (the
lead's command, from the integrated tree on the host):

    docker exec -i \\
        -e CPT_EVAL_EXPORT='{"expect_db": "<the test instance database name>", "instance_port": <its web port on the
            host>, "expect_revision": "<the integrated head, 40 hex>", "encounters": ["<uuid>", ...]}' \\
        <the test instance web container> python manage.py shell --no-imports -c \\
        "import sys; exec(compile(sys.stdin.read(), 'export_round.py', 'exec'), {'__name__': '__main__'})" \\
        < ops/eval/export_round.py > <seal folder>/export-<doc id>.json

It refuses, before it reads anything, unless the database is the synthetic test instance's - the name the operator
gives, never live's (``cptstudio``), never live's database container (``cpt-studio-db``), never live's published port
(127.0.0.1:55451) - the web port the operator gives is not live's (9150, 9151), the site is synthetic-only, and, when an
expected revision is given, the image is that revision. Then it reads inside one READ ONLY transaction, so it can write
nothing. A refusal prints one line to stderr and exits 3; nothing is written to stdout.

On the host, ``python -B ops/eval/export_round.py replay-files EXPORT.json OUT_DIR`` writes each succeeded run's final
message as OUT_DIR/<request sha256>.json - the recordings, read by the product's replay coder
(studio.fable.client.ReplayCoder) for every free replay through the final tree (8.4 steps 5 and 7).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import uuid
from pathlib import Path

EXPORT_SCHEMA = 'cpt-studio-eval-export@1'
PARAMS_ENV = 'CPT_EVAL_EXPORT'
# Live, as ops/install.py names it: the database and its user (DB_NAME = DB_USER), the database container, its port
# published on the host, and the web's two ports.
LIVE_DB_NAMES = frozenset({'cptstudio'})
LIVE_DB_CONTAINERS = frozenset({'cpt-studio-db'})
LIVE_DB_PORT = '55451'
LOOPBACK = frozenset({'127.0.0.1', 'localhost', '::1', ''})
LIVE_WEB_PORTS = frozenset({9150, 9151})
REVISION = re.compile(r'[0-9a-f]{40}')
PARAM_KEYS = ('model', 'max_tokens', 'output_config', 'betas', 'fallbacks')
REFUSED_EXIT = 3


def refusal(params, database: dict, *, synthetic_only, release_sha=None) -> str | None:
    """Why the export will not run here, or None. ``params`` is the operator's CPT_EVAL_EXPORT object, ``database``
    settings.DATABASES['default'], ``synthetic_only`` settings.SYNTHETIC_ONLY, ``release_sha`` settings.RELEASE_SHA."""
    if not isinstance(params, dict):
        return f'{PARAMS_ENV} must be a JSON object naming expect_db, instance_port and encounters'
    expected = params.get('expect_db')
    if not isinstance(expected, str) or not expected.strip():
        return 'name the test instance database (expect_db)'
    port = params.get('instance_port')
    if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
        return 'give the web port the test instance publishes on the host (instance_port, a number)'
    if port in LIVE_WEB_PORTS:
        return f'port {port} is a live web port; the export runs only on the synthetic test instance'
    encounters = params.get('encounters')
    if not isinstance(encounters, list) or not encounters:
        return 'name the encounters to export (encounters, a list of ids)'
    for value in encounters:
        try:
            uuid.UUID(str(value))
        except ValueError:
            return 'an encounter id is not a UUID'
    database = database if isinstance(database, dict) else {}
    name, host, db_port = str(database.get('NAME') or ''), str(database.get('HOST') or ''), str(database.get('PORT') or '')
    if name in LIVE_DB_NAMES or expected in LIVE_DB_NAMES:
        return 'the database is named as live\'s; the test instance database has its own name'
    if name != expected:
        return 'this database is not the test instance database named'
    if host in LIVE_DB_CONTAINERS:
        return 'the database is live\'s database container'
    if host in LOOPBACK and db_port == LIVE_DB_PORT:
        return 'the database is on live\'s published port'
    if synthetic_only is not True:
        return 'the site is not synthetic-only'
    wanted = params.get('expect_revision')
    if wanted is not None:
        if not isinstance(wanted, str) or not REVISION.fullmatch(wanted):
            return 'expect_revision is a full 40-character revision'
        if release_sha != wanted:
            return 'the image is not the expected revision'
    return None


# --- what is read (inside the container) ----------------------------------------------------------------------------

def _iso(value):
    return value.isoformat() if hasattr(value, 'isoformat') and value is not None else None


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def request_parts(body) -> dict:
    """What is said of a stored request, and the document it sent: the role's system text's sha256 and the parameters,
    which the judge's pin check compares; the sha256 of a code year's sheet standing before that text
    (studio.reference.code_year; None: no sheet), which it does not compare, as one trial may hold documents of two
    years; whether it carries tools; and the document block's kind and sha256 (its text kept apart)."""
    body = body if isinstance(body, dict) else {}
    system, sheet = body.get('system'), None
    if isinstance(system, list) and all(isinstance(block, dict) and block.get('type') == 'text' for block in system):
        if len(system) == 1:  # the prompt cache's marked text (the bench patch): its text, its marker apart
            system = system[0].get('text')
        elif len(system) == 2 and system[0].get('cache_control'):  # the sheet, always marked, then the role's text
            sheet, system = (block.get('text') for block in system)
    out = {'system_sha256': _sha256_text(system) if isinstance(system, str) else None,
           'sheet_sha256': _sha256_text(sheet) if isinstance(sheet, str) else None,
           'params': {name: body.get(name) for name in PARAM_KEYS if name in body},
           'tools': bool(body.get('tools')), 'document': None, 'text': None}
    for message in body.get('messages') or []:
        for block in (message or {}).get('content') or []:
            if not isinstance(block, dict) or block.get('type') != 'document':
                continue
            source = block.get('source') or {}
            if source.get('type') == 'text' and isinstance(source.get('data'), str):
                out['document'] = {'kind': 'text', 'sha256': _sha256_text(source['data'])}
                out['text'] = source['data']
            elif source.get('type') == 'base64':
                pointer = source.get('data') if isinstance(source.get('data'), dict) else {}
                out['document'] = {'kind': 'pdf', 'sha256': pointer.get('$original_sha256'),
                                   'converted': bool(pointer.get('$converted_from'))}
            return out
    return out


def final_message(raw) -> dict | None:
    """The final message a run stored (ProviderRun.response_bytes), or None (an error body, nothing, or not JSON)."""
    try:
        value = json.loads(bytes(raw).decode('utf-8'))
    except (TypeError, ValueError):
        return None
    return value if isinstance(value, dict) and value.get('type') == 'message' else None


def _codes_in(rounds) -> set:
    """Every code a round holds that the official lists can answer for: diagnoses (D and E lines, both reads), and
    CPT-list codes of ICD-10-CM shape (D-F-41), read dotted."""
    found = set()
    shape = re.compile(r'[A-Z][A-Z0-9]{2}(?:\.?[A-Z0-9]{1,4})?')

    def add(code):
        if isinstance(code, str) and shape.fullmatch(code.strip()):
            text = code.strip()
            found.add(text if '.' in text or len(text) == 3 else f'{text[:3]}.{text[3:]}')
    for round_ in rounds:
        for row in round_.get('diagnoses') or []:
            add((row or {}).get('code'))
        for result in (round_.get('reader_result'), round_.get('checker_result')):
            for name in ('diagnoses', 'missed_diagnoses', 'codes', 'missed'):
                for row in (result or {}).get(name) or []:
                    add((row or {}).get('code') if isinstance(row, dict) else None)
        for row in round_.get('codes') or []:
            add((row or {}).get('code'))
    return found


def _features(workspace):
    """The two flags in force for a workspace (lane F's studio.features.for_workspace, D-F-55), as {icd10,
    auto_answer}; None where the tree has no such module."""
    try:
        from studio import features
    except ImportError:
        return None
    value = features.for_workspace(workspace)
    if isinstance(value, dict):
        return {'icd10': value.get('icd10', value.get('ICD10')), 'auto_answer': value.get('auto_answer',
                                                                                          value.get('AUTO_ANSWER'))}
    if isinstance(value, (tuple, list)) and len(value) == 2:
        return {'icd10': value[0], 'auto_answer': value[1]}
    return {'icd10': getattr(value, 'icd10', None), 'auto_answer': getattr(value, 'auto_answer', None)}


def export(params: dict) -> dict:  # pragma: no cover - runs inside the test instance's container
    from django.conf import settings
    from django.db import connection, transaction

    from studio import customer, models, spend

    Round, Run = models.CodingRound, models.ProviderRun
    FoundAnswer = getattr(models, 'FoundAnswer', None)
    FoundAnswerAction = getattr(models, 'FoundAnswerAction', None)
    DiagnosisRelease = getattr(models, 'DiagnosisRelease', None)
    DiagnosisCode = getattr(models, 'DiagnosisCode', None)
    database = settings.DATABASES['default']
    out = {'schema': EXPORT_SCHEMA, 'instance': {
        'db_name': database.get('NAME'), 'db_host': database.get('HOST'), 'db_port': str(database.get('PORT')),
        'instance_port': params['instance_port'], 'release_sha': getattr(settings, 'RELEASE_SHA', None),
        'synthetic_only': settings.SYNTHETIC_ONLY, 'coding_mode': settings.CODING_MODE,
        'coding_effort': getattr(settings, 'CODING_EFFORT', None),
        'answer_effort': getattr(settings, 'ANSWER_EFFORT', None),
        'feature_specialties': list(getattr(settings, 'FEATURE_SPECIALTIES', ()) or ()),
        'document_ceiling_usd': str(getattr(settings, 'DOCUMENT_CEILING_USD', '')),
    }, 'encounters': [], 'security_events': [], 'official_lists': None}
    # Every transaction of this process's session is read-only and reads one snapshot: set before the first one
    # starts, so it holds whatever the connection's own set-up ran first. The session ends with the process.
    with connection.cursor() as cursor:
        cursor.execute('SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
        cursor.execute('SHOW transaction_read_only')
        if cursor.fetchone()[0] != 'on':
            raise RuntimeError('the session could not be made read-only; nothing was read')
    with transaction.atomic():
        all_rounds = []
        for encounter_id in params['encounters']:
            encounter = models.Encounter.objects.select_related('workspace', 'workspace__category').get(pk=encounter_id)
            values = encounter.user_values if isinstance(encounter.user_values, dict) else {}
            rounds = []
            for item in Round.objects.filter(encounter=encounter).order_by('number'):
                row = {'id': str(item.pk), 'number': item.number, 'trigger': item.trigger, 'state': item.state,
                       'failure_kind': item.failure_kind, 'revision': str(item.revision_id), 'context': item.context,
                       'codes': item.codes, 'questions': item.questions, 'problems': item.problems,
                       'citations': item.citations, 'reader_result': item.reader_result,
                       'checker_result': item.checker_result,
                       'reader_run': None if item.reader_run_id is None else str(item.reader_run_id),
                       'checker_run': None if item.checker_run_id is None else str(item.checker_run_id),
                       'created_at': _iso(item.created_at), 'started_at': _iso(item.started_at),
                       'finished_at': _iso(item.finished_at)}
                for name in ('diagnoses', 'diagnosis_reference', 'answer_result'):  # release 3's columns (0023, 0024)
                    row[name] = getattr(item, name, None)
                automatic = getattr(item, 'automatic_from_id', None)
                row['automatic_from'] = None if automatic is None else str(automatic)
                rounds.append(row)
            all_rounds.extend(rounds)
            runs, documents = [], {}
            for run in Run.objects.filter(encounter=encounter).order_by('created_at', 'pk'):
                parts = request_parts(run.request_body)
                if parts['text'] is not None:
                    documents[parts['document']['sha256']] = parts['text']
                cost, reserve = spend.run_spend(run)
                scope = run.scope if isinstance(run.scope, dict) else {}
                runs.append({'id': str(run.pk), 'round': scope.get('round'), 'purpose': run.purpose,
                             'state': run.state, 'sent': run.sent, 'endpoint': run.endpoint,
                             'http_status': run.http_status, 'request_sha256': run.request_sha256,
                             'system_sha256': parts['system_sha256'], 'sheet_sha256': parts['sheet_sha256'],
                             'params': parts['params'],
                             'tools': parts['tools'], 'document': parts['document'],
                             'message': final_message(run.response_bytes), 'usage': run.usage,
                             'console_cost': None if cost is None else str(cost),
                             'console_reserve': None if reserve is None else str(reserve),
                             'worst_usd': scope.get('worst_usd'), 'effort': scope.get('effort'),
                             'mode': scope.get('mode'), 'created_at': _iso(run.created_at),
                             'started_at': _iso(run.started_at), 'finished_at': _iso(run.finished_at),
                             'latency_ms': run.latency_ms, 'requested_model': run.requested_model,
                             'returned_model': run.returned_model, 'error': run.error})
            answers = [{'id': str(item.pk), 'round': str(item.round_id), 'question': item.question,
                        'answer': item.answer, 'by_kind': getattr(item.answered_by, 'actor_kind', None),
                        'replaces_found': None if getattr(item, 'replaces_found_id', None) is None
                        else str(item.replaces_found_id),
                        'chosen_from': None if getattr(item, 'chosen_from_id', None) is None else str(item.chosen_from_id),
                        'answered_at': _iso(item.answered_at)}
                       for item in models.CodingAnswer.objects.filter(encounter=encounter).order_by('answered_at', 'pk')]
            decisions = [{'round': str(item.round_id), 'line': item.line, 'code': item.code, 'action': item.action,
                          'reviewer_kind': item.reviewer_kind, 'sequence': item.sequence,
                          'created_at': _iso(item.created_at)}
                         for item in models.CodeDecision.objects.filter(encounter=encounter).order_by('sequence')]
            found = []
            if FoundAnswer is not None:
                for item in FoundAnswer.objects.filter(round__encounter=encounter).order_by('created_at', 'pk'):
                    actions = []
                    if FoundAnswerAction is not None:
                        actions = [{'action': action.action, 'created_at': _iso(action.created_at),
                                    'actor_kind': 'system' if action.actor_id is None
                                    else getattr(action.actor, 'actor_kind', None)}
                                   for action in FoundAnswerAction.objects.filter(found_answer=item).order_by('created_at', 'pk')]
                    found.append({name: getattr(item, name, None) for name in (
                        'question_key', 'question', 'outcome', 'answer', 'value', 'quotes', 'checker_citations',
                        'verdict', 'alone', 'accepted', 'reason')}
                        | {'id': str(item.pk), 'round': str(item.round_id), 'created_at': _iso(item.created_at),
                           'actions': actions})
            audit = [{'event': item.event, 'actor_kind': item.actor_kind, 'data': item.data,
                      'created_at': _iso(item.created_at)}
                     for item in models.AuditEvent.objects.filter(encounter=encounter).order_by('created_at', 'pk')]
            page, problem = None, None
            membership = (models.Membership.objects.select_related('user')
                          .filter(workspace=encounter.workspace, active=True, role__in=['owner', 'reviewer'])
                          .order_by('created_at').first())
            if membership is None:
                problem = 'no active owner or reviewer in the workspace'
            else:
                try:
                    page = customer.encounter_json(encounter, membership)
                except Exception as exc:  # noqa: BLE001 - the export records why the page could not be read
                    problem = type(exc).__name__
            category = encounter.workspace.category
            out['encounters'].append({
                'id': str(encounter.pk), 'created_at': _iso(encounter.created_at),
                'destroyed_at': _iso(encounter.destroyed_at),
                'workspace': {'id': str(encounter.workspace_id),
                              'category': getattr(category, 'slug', None) or getattr(category, 'name', None)},
                'features': _features(encounter.workspace),
                'user_values': {name: values.get(name) for name in ('service_date', 'insurance', 'service_date_corrected')},
                'revisions': [{'id': str(item.pk), 'number': item.number, 'kind': item.kind,
                               'media_type': getattr(item.source_file, 'media_type', None),
                               'created_at': _iso(item.created_at)}
                              for item in models.SourceRevision.objects.filter(encounter=encounter).order_by('number')],
                'rounds': rounds, 'runs': runs, 'documents': documents, 'answers': answers, 'decisions': decisions,
                'found_answers': found, 'audit': audit, 'customer': page, 'customer_problem': problem})
        out['security_events'] = [{'event': item.event, 'data': item.data, 'created_at': _iso(item.created_at)}
                                  for item in models.SecurityEvent.objects.order_by('created_at', 'pk')]
        if DiagnosisRelease is None or DiagnosisCode is None:
            out['official_lists'] = {'releases': [], 'codes': {}, 'complete': False,
                                     'why': 'this tree has no ICD-10-CM tables'}
        else:
            wanted = sorted(_codes_in(all_rounds))
            rows = {code: {} for code in wanted}
            for item in DiagnosisCode.objects.filter(code__in=wanted).values('code', 'valid', 'release__version'):
                rows[item['code']][item['release__version']] = 'valid' if item['valid'] else 'header'
            out['official_lists'] = {
                'releases': [{'version': item.version, 'effective_start': _iso(item.effective_start),
                              'fiscal_year_end': _iso(item.fiscal_year_end), 'codes_sha256': item.codes_sha256}
                             for item in DiagnosisRelease.objects.order_by('effective_start')],
                'codes': rows, 'complete': True}
    return out


def main_in_container() -> int:  # pragma: no cover - runs inside the test instance's container
    from django.conf import settings
    try:
        params = json.loads(os.environ.get(PARAMS_ENV, ''))
    except ValueError:
        params = None
    why = refusal(params, settings.DATABASES.get('default'), synthetic_only=getattr(settings, 'SYNTHETIC_ONLY', None),
                  release_sha=getattr(settings, 'RELEASE_SHA', None))
    if why:
        print(f'export_round refused: {why}', file=sys.stderr)
        return REFUSED_EXIT
    sys.stdout.write(json.dumps(export(params), ensure_ascii=False, sort_keys=True, default=str) + '\n')
    return 0


# --- on the host: the recordings --------------------------------------------------------------------------------

def write_replay_files(exported: dict, folder) -> list:
    """Each succeeded run's final message as <folder>/<request sha256>.json (the replay coder's recordings), as the
    product stores a message (studio.fable.client.canonical: sorted keys, no spaces, UTF-8); the names written."""
    if not isinstance(exported, dict) or exported.get('schema') != EXPORT_SCHEMA:
        raise ValueError(f'not an export of schema {EXPORT_SCHEMA}')
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for encounter in exported.get('encounters') or []:
        for run in (encounter or {}).get('runs') or []:
            name, message = (run or {}).get('request_sha256'), (run or {}).get('message')
            if run.get('state') != 'succeeded' or not isinstance(message, dict) or not isinstance(name, str) \
                    or not re.fullmatch(r'[0-9a-f]{64}', name):
                continue
            data = json.dumps(message, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
            (folder / f'{name}.json').write_bytes(data)
            written.append(name)
    return written


def main_on_host(argv) -> int:
    if len(argv) != 3 or argv[0] != 'replay-files':
        print('usage: export_round.py replay-files EXPORT.json OUT_DIR (the export itself runs in the container: see '
              'the module docstring)', file=sys.stderr)
        return 2
    try:
        written = write_replay_files(json.loads(Path(argv[1]).read_text(encoding='utf-8')), argv[2])
    except (OSError, ValueError) as exc:
        print(f'no recordings written: {type(exc).__name__}', file=sys.stderr)
        return 2
    print(f'{len(written)} recordings written', file=sys.stderr)
    return 0


if __name__ == '__main__':
    if os.environ.get(PARAMS_ENV) is not None:
        sys.exit(main_in_container())
    sys.exit(main_on_host(sys.argv[1:]))
