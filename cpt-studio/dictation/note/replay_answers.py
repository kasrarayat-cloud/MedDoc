"""Hand-written synthetic note answers for free replay (lane T, T2; the build plan's D-DB-26). A tool, never a send.

SPEC:2016 runs the walk with NOTE_MODE "replayed from a recorded synthetic answer", and the free test instance needs the
same, before any paid answer exists. So this module holds three fixed synthetic dictations - a colonoscopy, an upper
endoscopy, and a flexible sigmoidoscopy dictated under Colonoscopy (the misfit: `fits` false, no better template, V1-D-21)
- each with a hand-written answer in the shape of the answer schema (SPEC 3.6 less revision 5's cuts), and stores each
answer as an API final message under the sha256 of the request the product itself builds for that dictation
(dictation.note.request.build with lane N's answer_schema), in NOTE_REPLAY_DIR, where ReplayNoteWriter reads it. Every
answer exercises the "Not in the note" list (V1-D-20): fillers, spoken commands, a self-correction, an identifier; the
upper endoscopy's carries an organ said on its own (V1-D-8) and a cross-mention with the sedation pointer, answered
`not_dictated` (V1-D-21, V1-D-26).

The request depends on the confirmed transcript, both enabled templates, the system text and lane N's schema, so the
keys are computed when the tool runs, never written down: run it again after any of them changes. Before storing, each
answer is read by lane N's own read_answer (the stage's N1), so the tool never stores an answer the stage would call
unreadable - and read again with its template, as the review reads a stored draft, so it never stores one the review
could not read (a table template's answer without its tables: lane B's T9). The paid pairs' recordings replace these
for regression replay later.

A walk or the test instance reaches a fixed dictation's request by confirming exactly ``confirmed_text(name)`` under its
template: its sentences are the segments (each ends with a period and a space, so segments@1 cuts them back as given).

    cd cpt-studio && DJANGO_SETTINGS_MODULE=cptstudio.settings python -B -m dictation.note.replay_answers <directory>

Synthetic only: no patient, no real record number, no real name.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


class ReplayAnswerRefused(Exception):
    """An answer cannot be stored (lane N's reader refuses it, or another file holds its name)."""


def _sentence(text, *sources):
    return {'text': text, 'sources': [{'segment': segment, 'words': words} for segment, words in sources]}


def _section(key, *items):
    return {'section': key, 'items': [{'sentences': list(sentences)} for sentences in items]}


def _fact(key, status, *sources, missing='', item=0):
    return {'fact': key, 'item': item, 'status': status,
            'sources': [{'segment': segment, 'words': words} for segment, words in sources], 'missing': missing}


def _aside(segment, words, why, *kept_as):
    return {'segment': segment, 'words': words, 'why': why,
            'kept_as': [{'segment': kept, 'words': kept_words} for kept, kept_words in kept_as]}


@dataclass(frozen=True)
class FixedDictation:
    template: tuple  # (id, version)
    segments: tuple  # the confirmed transcript's segments, S1..Sn
    answer: dict  # the hand-written answer
    category: str = 'gastroenterology'  # the practice's category: what it is offered is what the request names (D562)


COLONOSCOPY = FixedDictation(
    template=('gi.colonoscopy', 2),
    segments=(
        'Procedure was a colonoscopy with cold snare polypectomy.',
        'Indication is screening in an average risk patient.',
        'Um, the record number is nine nine one.',
        'Sedation was moderate sedation given by me with a trained observer from ten oh two to ten twenty.',
        'The bowel preparation was good.',
        'The scope was advanced to the cecum, identified by the appendiceal orifice.',
        'Withdrawal time was eight, no, nine minutes.',
        'Findings.',
        'A six millimeter sessile polyp in the sigmoid colon was removed with a cold snare and retrieved.',
        'There were no complications.',
        'Impression, one sigmoid polyp removed.',
        'Await pathology.',
        'Period.',
    ),
    answer={
        'template_fit': {'fits': True, 'better_template': '', 'why': ''},
        'sections': [
            _section('procedure', [_sentence('Procedure was a colonoscopy with cold snare polypectomy.', ('S1', ''))]),
            _section('indication', [_sentence('Indication is screening in an average risk patient.', ('S2', ''))]),
            _section('sedation', [_sentence('Sedation was moderate sedation given by me with a trained observer from '
                                            'ten oh two to ten twenty.', ('S4', ''))]),
            _section('preparation', [_sentence('The bowel preparation was good.', ('S5', ''))]),
            _section('technique', [
                _sentence('The scope was advanced to the cecum, identified by the appendiceal orifice.', ('S6', '')),
                _sentence('Withdrawal time was nine minutes.', ('S7', 'Withdrawal time was'), ('S7', 'nine minutes.'))]),
            _section('findings', [_sentence('A six millimeter sessile polyp in the sigmoid colon was removed with a cold '
                                            'snare and retrieved.', ('S9', ''))]),
            _section('complications', [_sentence('There were no complications.', ('S10', ''))]),
            _section('impression', [_sentence('One sigmoid polyp removed.', ('S11', 'one sigmoid polyp removed.'))]),
            _section('recommendations', [_sentence('Await pathology.', ('S12', ''))]),
        ],
        'facts': [
            _fact('indication_type', 'dictated', ('S2', 'screening')),
            _fact('screening_risk', 'dictated', ('S2', 'average risk')),
            _fact('screening_risk_reason', 'not_applicable', ('S2', 'average risk')),
            _fact('stool_test_follow_on', 'not_dictated',
                  missing='Whether a positive stool-based test came first was not said.'),
            _fact('prior_colonoscopy', 'not_applicable', ('S2', 'screening')),
            _fact('prior_colonoscopy_findings', 'not_applicable', ('S2', 'screening')),
            _fact('planned_procedure', 'not_dictated', missing='Whether a full colonoscopy was planned was not said.'),
            _fact('extent_reached', 'dictated', ('S6', 'advanced to the cecum,')),
            _fact('cecal_landmarks', 'dictated', ('S6', 'identified by the appendiceal orifice.')),
            _fact('incomplete_reason', 'not_applicable', ('S6', 'advanced to the cecum,')),
            _fact('prep_quality', 'dictated', ('S5', 'The bowel preparation was good.')),
            _fact('sedation_by', 'dictated', ('S4', 'given by me with a trained observer')),
            _fact('sedation_time', 'dictated', ('S4', 'from ten oh two to ten twenty.')),
            _fact('lesion_site', 'dictated', ('S9', 'in the sigmoid colon'), item=1),
            _fact('lesion_size', 'dictated', ('S9', 'six millimeter'), item=1),
            _fact('lesion_shape', 'dictated', ('S9', 'sessile'), item=1),
            _fact('lesion_action', 'dictated', ('S9', 'was removed'), item=1),
            _fact('lesion_tool', 'dictated', ('S9', 'with a cold snare'), item=1),
            _fact('lesion_retrieval', 'dictated', ('S9', 'and retrieved.'), item=1),
            _fact('lesion_jar', 'not_dictated', missing='The jar was not said.', item=1),
            _fact('same_or_separate_lesion', 'not_applicable', ('S9', 'was removed with a cold snare')),
            _fact('other_interventions', 'not_dictated', missing='No other intervention was said.'),
            _fact('clip_reason', 'not_dictated', missing='Whether a clip was placed was not said.'),
            _fact('antithrombotics', 'not_dictated', missing='Whether the patient takes blood thinners was not said.'),
            _fact('antithrombotics_restart', 'not_dictated',
                  missing='Whether the patient takes blood thinners was not said.'),
            _fact('withdrawal_time', 'dictated', ('S7', 'nine minutes.')),
            _fact('ibd_score', 'not_dictated', missing='No disease activity score was given.'),
            _fact('follow_up_interval', 'not_dictated', missing='No interval was given.'),
        ],
        'set_aside': [
            _aside('S3', 'Um,', 'filler'),
            _aside('S3', 'the record number is nine nine one.', 'identifier'),
            _aside('S7', 'eight, no,', 'self_correction', ('S7', 'nine')),
            _aside('S8', 'Findings.', 'spoken_command'),
            _aside('S11', 'Impression,', 'spoken_command'),
            _aside('S13', 'Period.', 'spoken_command'),
        ],
    },
)

UPPER_ENDOSCOPY = FixedDictation(
    template=('gi.egd', 2),
    segments=(
        'Procedure was an upper endoscopy with biopsy.',
        'Indication is dysphagia.',
        'Sedation is documented in the colonoscopy note.',
        'The scope was advanced to the second part of the duodenum.',
        'Esophagus.',
        'Uh, there was a ring at thirty six centimeters from the incisors, biopsied, jar A.',
        'Stomach normal.',
        'Duodenum normal.',
        'No complications.',
        'Impression, esophageal ring.',
        'Await pathology and repeat the colonoscopy as planned in the other note.',
    ),
    answer={
        'template_fit': {'fits': True, 'better_template': '', 'why': ''},
        'sections': [
            _section('procedure', [_sentence('Procedure was an upper endoscopy with biopsy.', ('S1', ''))]),
            _section('indication', [_sentence('Indication is dysphagia.', ('S2', ''))]),
            _section('sedation', [_sentence('Sedation is documented in the colonoscopy note.', ('S3', ''))]),
            _section('technique', [_sentence('The scope was advanced to the second part of the duodenum.', ('S4', ''))]),
            _section('findings',
                     [_sentence('Esophagus there was a ring at thirty six centimeters from the incisors, biopsied, jar '
                                'A.', ('S5', 'Esophagus.'),
                                ('S6', 'there was a ring at thirty six centimeters from the incisors, biopsied, jar A.'))],
                     [_sentence('Stomach normal.', ('S7', ''))],
                     [_sentence('Duodenum normal.', ('S8', ''))]),
            _section('complications', [_sentence('No complications.', ('S9', ''))]),
            _section('impression', [_sentence('Esophageal ring.', ('S10', 'esophageal ring.'))]),
            _section('recommendations', [_sentence('Await pathology and repeat the colonoscopy as planned in the other '
                                                   'note.', ('S11', ''))]),
        ],
        'facts': [
            _fact('indication', 'dictated', ('S2', 'dysphagia.')),
            _fact('extent_reached', 'dictated', ('S4', 'advanced to the second part of the duodenum.')),
            _fact('incomplete_reason', 'not_applicable', ('S4', 'the second part of the duodenum.')),
            _fact('repeat_planned', 'not_applicable', ('S4', 'the second part of the duodenum.')),
            _fact('sedation_by', 'not_dictated', missing='Who gave sedation is not said in this note.'),
            _fact('sedation_time', 'not_dictated', missing='No sedation times are given in this note.'),
            _fact('finding_site', 'dictated', ('S6', 'at thirty six centimeters from the incisors,'), item=1),
            _fact('finding_site', 'dictated', ('S7', 'Stomach'), item=2),
            _fact('finding_site', 'dictated', ('S8', 'Duodenum'), item=3),
            _fact('finding_class', 'not_applicable', ('S6', 'there was a ring'), item=1),
            _fact('finding_class', 'not_applicable', ('S7', 'normal.'), item=2),
            _fact('finding_class', 'not_applicable', ('S8', 'normal.'), item=3),
            _fact('finding_action', 'dictated', ('S6', 'biopsied,'), item=1),
            _fact('finding_action', 'not_applicable', ('S7', 'normal.'), item=2),
            _fact('finding_action', 'not_applicable', ('S8', 'normal.'), item=3),
            _fact('biopsies', 'not_dictated', missing='The number of biopsies was not said.', item=1),
            _fact('biopsies', 'not_applicable', ('S7', 'normal.'), item=2),
            _fact('biopsies', 'not_applicable', ('S8', 'normal.'), item=3),
            _fact('biopsy_sites', 'dictated', ('S6', 'at thirty six centimeters from the incisors, biopsied,'), item=1),
            _fact('biopsy_sites', 'not_applicable', ('S7', 'normal.'), item=2),
            _fact('biopsy_sites', 'not_applicable', ('S8', 'normal.'), item=3),
            _fact('biopsy_jar', 'dictated', ('S6', 'jar A.'), item=1),
            _fact('biopsy_jar', 'not_applicable', ('S7', 'normal.'), item=2),
            _fact('biopsy_jar', 'not_applicable', ('S8', 'normal.'), item=3),
            _fact('dilation_detail', 'not_dictated', missing='Whether a dilation was done was not said.'),
            _fact('dilation_sizes', 'not_dictated', missing='Whether a dilation was done was not said.'),
            _fact('dilation_fluoroscopy', 'not_dictated', missing='Whether a dilation was done was not said.'),
            _fact('hemostasis_result', 'not_dictated', missing='Whether bleeding was treated was not said.', item=1),
            _fact('hemostasis_result', 'not_applicable', ('S7', 'normal.'), item=2),
            _fact('hemostasis_result', 'not_applicable', ('S8', 'normal.'), item=3),
            _fact('antithrombotics', 'not_dictated', missing='Whether the patient takes blood thinners was not said.'),
            _fact('antithrombotics_restart', 'not_dictated',
                  missing='Whether the patient takes blood thinners was not said.'),
            _fact('photo_landmarks', 'not_dictated', missing='Photographs of the landmarks were not said.'),
            _fact('plans', 'not_applicable', ('S11', 'Await pathology')),
        ],
        'set_aside': [
            _aside('S6', 'Uh,', 'filler'),
            _aside('S10', 'Impression,', 'spoken_command'),
        ],
    },
)

MISFIT = FixedDictation(
    template=('gi.colonoscopy', 2),
    segments=(
        'Procedure was a flexible sigmoidoscopy.',
        'Indication is rectal bleeding.',
        'The scope was advanced to forty centimeters, uh, from the anal verge.',
        'Internal hemorrhoids were seen.',
        'There were no complications.',
    ),
    answer={
        'template_fit': {'fits': False, 'better_template': '', 'why': 'The dictation reports a flexible sigmoidoscopy.'},
        'sections': [
            _section('procedure', [_sentence('Procedure was a flexible sigmoidoscopy.', ('S1', ''))]),
            _section('indication', [_sentence('Indication is rectal bleeding.', ('S2', ''))]),
            _section('technique', [_sentence('The scope was advanced to forty centimeters from the anal verge.',
                                             ('S3', 'The scope was advanced to forty centimeters,'),
                                             ('S3', 'from the anal verge.'))]),
            _section('findings', [_sentence('Internal hemorrhoids were seen.', ('S4', ''))]),
            _section('complications', [_sentence('There were no complications.', ('S5', ''))]),
        ],
        'facts': [
            _fact('indication_type', 'partly', ('S2', 'rectal bleeding.'),
                  missing='Screening, surveillance or diagnostic was not said.'),
            _fact('screening_risk', 'not_applicable', ('S2', 'rectal bleeding.')),
            _fact('screening_risk_reason', 'not_applicable', ('S2', 'rectal bleeding.')),
            _fact('stool_test_follow_on', 'not_dictated',
                  missing='Whether a positive stool-based test came first was not said.'),
            _fact('prior_colonoscopy', 'not_applicable', ('S2', 'rectal bleeding.')),
            _fact('prior_colonoscopy_findings', 'not_applicable', ('S2', 'rectal bleeding.')),
            _fact('planned_procedure', 'not_dictated', missing='Whether a full colonoscopy was planned was not said.'),
            _fact('extent_reached', 'dictated', ('S3', 'advanced to forty centimeters,')),
            _fact('cecal_landmarks', 'not_applicable', ('S3', 'advanced to forty centimeters,')),
            _fact('incomplete_reason', 'not_dictated', missing='Why the exam stopped there was not said.'),
            _fact('prep_quality', 'not_dictated', missing='The preparation was not described.'),
            _fact('sedation_by', 'not_dictated', missing='Who gave sedation was not said.'),
            _fact('sedation_time', 'not_dictated', missing='No sedation times were given.'),
            _fact('lesion_site', 'partly', ('S4', 'Internal'), missing='The segment was not said.', item=1),
            _fact('lesion_size', 'not_dictated', missing='No size was given.', item=1),
            _fact('lesion_shape', 'not_dictated', missing='No shape was given.', item=1),
            _fact('lesion_action', 'not_dictated', missing='What was done was not said.', item=1),
            _fact('lesion_tool', 'not_dictated', missing='No tool was said.', item=1),
            _fact('lesion_retrieval', 'not_applicable', ('S4', 'were seen.'), item=1),
            _fact('lesion_jar', 'not_applicable', ('S4', 'were seen.'), item=1),
            _fact('same_or_separate_lesion', 'not_applicable', ('S4', 'were seen.')),
            _fact('other_interventions', 'not_dictated', missing='No other intervention was said.'),
            _fact('clip_reason', 'not_dictated', missing='Whether a clip was placed was not said.'),
            _fact('antithrombotics', 'not_dictated', missing='Whether the patient takes blood thinners was not said.'),
            _fact('antithrombotics_restart', 'not_dictated',
                  missing='Whether the patient takes blood thinners was not said.'),
            _fact('withdrawal_time', 'not_dictated', missing='No withdrawal time was given.'),
            _fact('ibd_score', 'not_dictated', missing='No disease activity score was given.'),
            _fact('follow_up_interval', 'not_dictated', missing='No interval was given.'),
        ],
        'set_aside': [_aside('S3', 'uh,', 'filler')],
    },
)

FIXED = {'colonoscopy': COLONOSCOPY, 'upper_endoscopy': UPPER_ENDOSCOPY, 'misfit': MISFIT}


def confirmed_text(name: str) -> str:
    """What a doctor confirms to reach fixed dictation ``name``'s request: its segments, one space between."""
    return ' '.join(FIXED[name].segments)


def segment_rows(name: str) -> list:
    """Fixed dictation ``name``'s segments as TranscriptVersion.segments holds them: labels S1..Sn, the text."""
    return [{'label': f'S{index}', 'text': text} for index, text in enumerate(FIXED[name].segments, 1)]


def request_for(name: str):
    """The request the product builds for fixed dictation ``name``: dictation.note.request.build over its template,
    the other templates its practice's category is offered and lane N's answer schema (the same three for_draft
    takes)."""
    from dictation import library
    from dictation.note import request as note_request
    from dictation.note import schema as note_schema

    fixed = FIXED[name]
    template = library.load(*fixed.template)
    others = library.other_templates(template, fixed.category)
    answer_schema = note_schema.answer_schema(template, tuple(other.id for other in others))
    return note_request.build(template, others, segment_rows(name), answer_schema)


def answer_json(name: str) -> str:
    """The answer's text as the writer's one text block would carry it."""
    return json.dumps(FIXED[name].answer, ensure_ascii=False, separators=(',', ':'))


def final_message(name: str) -> dict:
    """The answer in the API's final-message shape, as ReplayNoteWriter reads it (usage zero: a replay bills nothing)."""
    from dictation.note import request as note_request

    return {'id': f'msg_synthetic_replay_{name}', 'type': 'message', 'role': 'assistant',
            'model': note_request.NOTE_MODEL, 'content': [{'type': 'text', 'text': answer_json(name)}],
            'stop_reason': 'end_turn', 'stop_sequence': None, 'usage': {'input_tokens': 0, 'output_tokens': 0}}


def checked(name: str) -> dict:
    """Fixed dictation ``name``'s answer as lane N's read_answer reads it - the stage's reading of a first send's
    answer, without the template (the json_schema format holds it to the template), which is what is stored - and read
    again with its template, as the review holds the stored draft to it: its sections, facts, tables and columns the
    template's own (lane B's T9: an answer the format could never give a table template - today's four keys, a table
    or a column it lacks - is read without the template, and the review could not read it). A better template the
    practice is not offered is not read here: the review reads it and never offers it (N10). ReplayAnswerRefused when
    N refuses it either way. The stored answer is the first reading, whatever the template."""
    from dictation import library
    from dictation.note import schema as note_schema

    template = library.load(*FIXED[name].template)
    try:
        stored = note_schema.read_answer(answer_json(name))
        note_schema.read_answer(answer_json(name), template=template)
    except NotImplementedError:
        raise
    except Exception as exc:  # noqa: BLE001 - N's refusal, by whatever exception N raises
        raise ReplayAnswerRefused(f'lane N\'s reader refuses the answer of {name} ({type(exc).__name__})') from None
    if not isinstance(stored, dict):
        raise ReplayAnswerRefused(f'lane N\'s reader returned no stored answer for {name}')
    return stored


def store(name: str, directory) -> str:
    """Fixed dictation ``name``'s answer written to ``directory``/<request sha256>.json, after lane N's reader accepted
    it; the sha256. A file already there with other bytes is refused, never overwritten."""
    checked(name)
    request = request_for(name)
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f'{request.sha256}.json'
    data = json.dumps(final_message(name), ensure_ascii=False, indent=2).encode('utf-8') + b'\n'
    if path.exists():
        if path.read_bytes() != data:
            raise ReplayAnswerRefused(f'{path.name} already holds another answer')
        return request.sha256
    path.write_bytes(data)
    return request.sha256


def store_all(directory) -> dict:
    """Every fixed dictation's answer stored in ``directory``: {name: request sha256}."""
    return {name: store(name, directory) for name in FIXED}


def main(argv=None) -> int:
    import argparse
    import os

    import django

    parser = argparse.ArgumentParser(description='Store the hand-written synthetic note answers for free replay.')
    parser.add_argument('directory', help='the NOTE_REPLAY_DIR to write into')
    args = parser.parse_args(argv)
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cptstudio.settings')
    django.setup()
    for name, sha256 in store_all(args.directory).items():
        print(name, sha256)
    return 0


if __name__ == '__main__':  # pragma: no cover - the tool's own entry
    raise SystemExit(main())
