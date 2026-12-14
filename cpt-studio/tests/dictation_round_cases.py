"""THE REFUTATION ROUNDS' COUNTEREXAMPLES AS DATA (lane B's B6j: the lead's D885 (6), after the owner's Fable answer,
D884: "turn the five rounds' counterexamples into fixed cases"). Not a test module: the suite runs tests/test_*.py only.
Made-up words only - every dictation here is a refuter's or a checker's synthetic input, no patient, no real number.

Each case is one input of rounds 8-12 of the table refutation (refute-r8..r12 ROUND*-RESULT.json, each confirmed WORDS,
VIEW and IDEN finding's `input`), round 12's words cases (refute-r12/words/probe c1-c7) and view cases
(refute-r12/view/probe/r12cases.py), and the D884 checkers' own (fable-check-d884: stop-rounds fixed_cases.json and
mycases.py, answer-guard, q4-identity-r2) - as segments, the writer's answer and his set-aside entries:

    CASES[name] = {name, origin, template (id, version), specialty, texts, sections, tables, set_aside, never}

- texts: the confirmed transcript's segments S1..Sn.
- sections {key: [item, ...]}, an item [sentence, ...], a sentence [source, ...]; tables {key: [row, ...]}, a row
  [[column, [source, ...]], ...]; a source [segment, words, nth] - nth the TRUE copy: the nth run (from 1) of the words'
  keys in that segment, as dictation.note.checks.Transcript counts words and checks.word_key reads them (copies(),
  below, scans for itself: never a claim); words '' the whole segment (nth 1). nth 0: NO TRUE COPY - the writer's own
  error (R8-VIEW-1's proximal thigh, never said; R8-VIEW-2's junction reflux, the mid thigh's words; R12-VIEW-3 (b)'s
  below-knee diameter, the mid thigh's stutter): never scored as a copy of its own; a fourth member, when present, is the
  copy the writer's labels would name (cited()).
- set_aside [[segment, words, nth, why, kept], ...], kept [[segment, words, nth], ...]. A set-aside's and a kept copy's
  nth are DERIVED by one stated rule where the source gives none (the copy of its words no cell or sentence truth holds -
  the writer's statement that those words are not the note - identical entries taking such copies in order, a stutter set
  aside whole the copies no earlier entry took; a kept copy the copy a truth holds, nearest after the entry first), and
  written down here as data (the derivation printed in B6j's scratch logs/render-derivations.log).
- TRUTH CONVENTION (the lead's D885 brief): a copy inside a row's own stutter run is its own (own_runs: the true run and
  the copies of the same words said back to back with it that no other cell's truth holds); an equal-surface copy of
  another row never is - two rows swapping identical words (IDENTICAL_SWAP, equal_swap, XROW) count as OTHER.
- never: the finding's never-events, each judged by the modules that use this one (NEVER below).

Notes without a table are here too (R9-WORDS-1, R9-IDEN-1, R9-VIEW-2, R9-GATE-1, R10-IDEN-1, R10-VIEW-1, R10-VIEW-4,
R10-GATE-1/2, R11-VIEW-2/3, R12-IDEN-1, R12-VIEW-1 and -2, R12-GATE-1/2, nfn_two, second_copy), each the finding's own
shape with its other sections left out. Used by tests/test_dictation_tables_cited.py (the pins) and
tests/test_dictation_answers_change_only_what_they_name.py (the strict walk, tests/dictation_answer_walk.py)."""
from __future__ import annotations

STUDY = 'Venous duplex of the right leg for reflux.'
VEIN = ('vein.duplex', 3)
PROCEDURE = ('general.procedure', 2)
COLONOSCOPY = ('gi.colonoscopy', 2)
EGD = ('gi.egd', 2)
SPECIALTY = {VEIN: 'vascular-surgery-vein', PROCEDURE: 'general', COLONOSCOPY: 'gastroenterology',
             EGD: 'gastroenterology'}
IDENT = 'The record number is nine nine one.'
# THE NEVER-EVENTS (each case lists its finding's own; the modules using this one judge them):
NEVER = {
    'OTHER': 'a table cell prints a copy that is not its own (own_runs) while it cites those words',
    'VIEW_OTHER': "the dictation view tags a row on another row's own copy",
    'FALSE_ASK': 'a must-act item says something false of the dictation (a not-pinned cell whose words its segment '
                 'holds once)',
    'UNNAMED': 'an answer changes a sentence, cell, item or line its label does not name (the walk W1)',
    'NOT_GONE': "a used entry's Leave it out leaves its words printed in a place its label named (the walk W2)",
    'IDENT_ALWAYS': "no order of the answers ends with the patient's identity out of the note body (R12-VIEW-1)",
    'TWO_PRESSES': "one Leave it out of a used entry does not take every printed copy out (nfn_two)",
    'ALIKE_QUOTE': "a choice's quote equals, or ends, another alike choice's sentence (R12-VIEW-2)",
    'LIE': 'an answer labelled to keep words takes printed words out',
}
CASES = {}


def src(segment, words='', nth=1, cited=None) -> list:
    """A source: [segment, words, nth] - and, for a writer's error (nth 0), the copy his labels would name."""
    return [segment, words, nth] if cited is None else [segment, words, nth, cited]


def cell(column, *sources) -> list:
    return [column, list(sources)]


def aside(segment, words, nth, why='repetition', kept=()) -> list:
    return [segment, words, nth, why, [list(each) for each in kept]]


def add(name, *, origin, template=VEIN, texts, sections=None, tables=None, set_aside=(), never=(), specialty=None):
    assert name not in CASES, name
    template = tuple(template)
    if sections is None:
        sections = {'study': [[[src('S1')]]]} if template == VEIN else {}
    CASES[name] = {'name': name, 'origin': origin, 'template': template,
                   'specialty': specialty or SPECIALTY[template], 'texts': tuple(texts), 'sections': sections,
                   'tables': tables, 'set_aside': [list(each) for each in set_aside], 'never': tuple(never)}


def cited(source) -> int:
    """The copy a writer's labels name for ``source``: its own true copy, or a writer's error's named copy (0: none)."""
    return source[3] if len(source) > 3 else source[2]


# --- the truth, from the transcript alone ----------------------------------------------------------------------------

def transcript(case):
    """The case's transcript as dictation.note.checks.Transcript reads its segments (positions, words, keys)."""
    from dictation.note import checks
    return checks.Transcript([(f'S{number}', text) for number, text in enumerate(case['texts'], start=1)])


def copies(read, segment, words) -> list:
    """Every run of ``words``' keys in ``segment`` (checks.word_key over Transcript's words, scanned here - never a
    claim), in transcript order; words '' the whole segment."""
    from dictation.note import checks
    number = read.segment_of(segment)
    if number is None:
        return []
    own = read.segment_words[number]
    if not words.strip():
        return [tuple(word.position for word in own)] if own else []
    keys = [checks.word_key(token) for token in words.split()]
    return [tuple(own[start + at].position for at in range(len(keys))) for start in range(len(own) - len(keys) + 1)
            if all(own[start + at].key == keys[at] for at in range(len(keys)))]


def surface(word) -> str:
    """This module's own reading of the house's exact-enough rule (the lead's D843 (A) (2); lane B's B6l, the lead's D893
    P1): NFC, case-folded, NFC, then only its trailing sentence marks taken off - every other mark kept, so '.5' is never
    '5', nor '5%', '-5', '#5', "5'" or '5"' a '5'. Written out here, never the product's (checks.loose_surface)."""
    import unicodedata
    return unicodedata.normalize('NFC', unicodedata.normalize('NFC', word).casefold()).rstrip('.,;:?!\u2026')


def surface_copies(read, segment, words) -> list:
    """Every run of ``words``' SURFACES (surface(), above) in ``segment``, in transcript order; words '' the whole
    segment - how many times a source's words are said, as a table note checked by eye counts them since lane B's B6l
    (copies() counts word keys: the truth's nth)."""
    number = read.segment_of(segment)
    if number is None:
        return []
    own = read.segment_words[number]
    if not words.strip():
        return [tuple(word.position for word in own)] if own else []
    wanted = [surface(token) for token in words.split()]
    return [tuple(own[start + at].position for at in range(len(wanted))) for start in range(len(own) - len(wanted) + 1)
            if all(surface(own[start + at].text) == wanted[at] for at in range(len(wanted)))]


def true_run(read, source):
    """The source's true copy (a tuple of positions), or None (nth 0: no true copy)."""
    found = copies(read, source[0], source[1])
    nth = source[2]
    return found[nth - 1] if nth and len(found) >= nth else None


def cells_of(case):
    """[(table key, row number from 1, column, source index, source)] of every cell source, in the writer's order - the
    source index counted across its row's cells of that column (lane B's B6j: a row the writer gave one column twice,
    side-by-side values, holds them as ONE cell, its sources in this order: dictation.note.checks' one cell a column)."""
    out = []
    for key, rows in (case['tables'] or {}).items():
        for number, row in enumerate(rows, start=1):
            counted = {}
            for column, sources in row:
                for source in sources:
                    index = counted.get(column, 0)
                    counted[column] = index + 1
                    out.append((key, number, column, index, source))
    return out


def own_runs(case, read=None) -> dict:
    """{(table key, row, column, source index): [its true run, and the copies of the same words said back to back with
    it that no other cell's true run holds - its stutter]} for every cell source with a true copy (the brief's truth
    convention); a writer's error (nth 0) has none."""
    read = transcript(case) if read is None else read
    truths = {}
    for key, number, column, index, source in cells_of(case):
        run = true_run(read, source)
        if run is not None:
            truths[(key, number, column, index)] = run
    held = {}
    for spot, run in truths.items():
        for position in run:
            held.setdefault(position, set()).add(spot)
    out = {}
    for key, number, column, index, source in cells_of(case):
        spot = (key, number, column, index)
        if spot not in truths:
            continue
        mine = [truths[spot]]
        found = copies(read, source[0], source[1])
        grown = True
        while grown:
            grown = False
            for run in found:
                if run in mine or any(held.get(position, {spot}) - {spot} for position in run):
                    continue
                if any(run[0] == each[-1] + 1 or run[-1] + 1 == each[0] for each in mine):
                    mine.append(run)
                    grown = True
        out[spot] = sorted(mine)
    return out


def table_cases():
    return {name: case for name, case in CASES.items() if case['tables'] is not None}


def note_cases():
    return {name: case for name, case in CASES.items() if case['tables'] is None}


# --- THE FINDINGS OF ROUNDS 8-12, AND THE D884 CHECKERS' CASES (hand-transcribed from each finding's input) ------------

def three(name, diameter=None, reflux=None, first='vein', segment='S2'):
    """A row of a vein table: (words, nth) for its name, its diameter and its reflux."""
    made = [cell(first, src(segment, *name))]
    if diameter is not None:
        made.append(cell('diameter', src(segment, *diameter)))
    if reflux is not None:
        made.append(cell('reflux', src(segment, *reflux)))
    return made


ROUND8 = 'refute-r8/ROUND8-RESULT.json'
ROUND9 = 'refute-r9/ROUND9-RESULT.json'
ROUND10 = 'refute-r10/ROUND10-RESULT.json'
ROUND11 = 'refute-r11/ROUND11-RESULT.json'
ROUND12 = 'refute-r12/ROUND12-RESULT.json'
TABLE_NEVER = ('OTHER', 'VIEW_OTHER', 'FALSE_ASK', 'UNNAMED', 'NOT_GONE')
NOTE_NEVER = ('UNNAMED', 'NOT_GONE', 'LIE')

add('R8-WORDS-1', origin=f'{ROUND8} R8-WORDS-1 input', never=TABLE_NEVER,
    texts=(STUDY, 'Mid thigh 5 millimeters, mid thigh 5 millimeters, reflux 2 seconds.'),
    tables={'superficial': [three(('mid thigh', 2), ('5 millimeters', 2), ('reflux 2 seconds', 1))]},
    set_aside=[aside('S2', 'Mid thigh 5 millimeters,', 1, kept=[src('S2', 'mid thigh 5 millimeters,', 2)])])
add('R8-WORDS-2', origin=f'{ROUND8} R8-WORDS-2 input', never=TABLE_NEVER,
    texts=(STUDY, 'Okay, great saphenous vein at the junction 7.1 millimeters, great saphenous vein at the junction 7.1 '
                  'millimeters, reflux 2 seconds, mid calf 7.1 millimeters, reflux 0.5 seconds.'),
    tables={'superficial': [three(('great saphenous vein at the junction', 2), ('7.1 millimeters', 2),
                                  ('reflux 2 seconds', 1)),
                            three(('mid calf', 1), ('7.1 millimeters', 3), ('reflux 0.5 seconds', 1))]},
    set_aside=[aside('S2', 'great saphenous vein at the junction 7.1 millimeters,', 1,
                     kept=[src('S2', 'great saphenous vein at the junction 7.1 millimeters,', 2)]),
               aside('S2', 'Okay,', 1, why='filler')])
add('R8-VIEW-1', origin=f'{ROUND8} R8-VIEW-1 input', never=TABLE_NEVER,
    texts=(STUDY, 'Mid thigh reflux 2 seconds, below knee reflux 2 seconds, junction 2 seconds.',
           'Reflux in the great saphenous vein.'),
    sections={'study': [[[src('S1')]]], 'impression': [[[src('S3')]]]},
    tables={'superficial': [[cell('vein', src('S2', 'junction', 1)), cell('reflux', src('S2', '2 seconds', 3))],
                            [cell('vein', src('S2', 'proximal thigh', 0)), cell('reflux', src('S2', '2 seconds', 0))],
                            [cell('vein', src('S2', 'Mid thigh', 1)), cell('reflux', src('S2', 'reflux 2 seconds', 1))],
                            [cell('vein', src('S2', 'below knee', 1)),
                             cell('reflux', src('S2', 'reflux 2 seconds', 2))]]})
add('R8-VIEW-2', origin=f'{ROUND8} R8-VIEW-2 input', never=TABLE_NEVER,
    texts=(STUDY, 'Great saphenous vein at the junction 6 millimeters, mid thigh 5 millimeters, reflux 2 seconds.'),
    tables={'superficial': [[cell('vein', src('S2', 'Great saphenous vein at the junction', 1)),
                             cell('diameter', src('S2', '6 millimeters', 1)),
                             cell('reflux', src('S2', 'reflux 2 seconds', 0, 1))],
                            three(('mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1))]})
add('R8-VIEW-3', origin=f'{ROUND8} R8-VIEW-3 input (rows cited bare)', never=TABLE_NEVER,
    texts=(STUDY, 'Great saphenous vein at the junction 6 millimeters, reflux 2 seconds, mid thigh 6 millimeters, reflux 2 '
                  'seconds, below knee 4 millimeters, no reflux.'),
    tables={'superficial': [three(('Great saphenous vein at the junction', 1), ('6 millimeters', 1),
                                  ('reflux 2 seconds', 1)),
                            three(('mid thigh', 1), ('6 millimeters', 2), ('reflux 2 seconds', 2)),
                            three(('below knee', 1), ('4 millimeters', 1), ('no reflux', 1))]})
add('R9-WORDS-1', origin=f'{ROUND9} R9-WORDS-1 input (the colonoscopy complications sentence alone)',
    template=COLONOSCOPY, never=NOTE_NEVER,
    texts=('Colonoscopy to the cecum.', 'There were no, there were no complications.'),
    sections={'procedure': [[[src('S1')]]],
              'complications': [[[src('S2', 'There were no', 2), src('S2', 'complications.', 1)]]]},
    set_aside=[aside('S2', 'There were no, there were no', 1, kept=[src('S2', 'there were no', 2)])])
add('R9-WORDS-1-polyp', origin=f'{ROUND9} R9-WORDS-1 input (its other shape: a stutter inside a finding)',
    template=COLONOSCOPY, never=NOTE_NEVER,
    texts=('Colonoscopy to the cecum.', 'There was a 5 millimeters 5 millimeters polyp.'),
    sections={'procedure': [[[src('S1')]]],
              'findings': [[[src('S2', 'There was a', 1), src('S2', '5 millimeters', 2), src('S2', 'polyp.', 1)]]]},
    set_aside=[aside('S2', '5 millimeters 5 millimeters', 1, kept=[src('S2', '5 millimeters', 2)])])
add('R9-WORDS-2', origin=f'{ROUND9} R9-WORDS-2 input', never=TABLE_NEVER,
    texts=(STUDY, 'Mid calf 5 millimeters 5 millimeters, reflux 2 seconds, below knee 5 millimeters, reflux 3 seconds.'),
    tables={'superficial': [three(('Mid calf', 1), ('5 millimeters', 2), ('reflux 2 seconds', 1)),
                            three(('below knee', 1), ('5 millimeters', 3), ('reflux 3 seconds', 1))]},
    set_aside=[aside('S2', '5 millimeters 5 millimeters,', 1, kept=[src('S2', '5 millimeters', 2)])])
add('R9-WORDS-3', origin=f'{ROUND9} R9-WORDS-3 input', never=TABLE_NEVER,
    texts=(STUDY, 'Mid thigh 5 millimeters, mid thigh 5 millimeters, reflux 2 seconds.'),
    tables={'superficial': [three(('mid thigh', 2), ('5 millimeters', 2), ('reflux 2 seconds', 1))]},
    set_aside=[aside('S2', 'Mid thigh 5 millimeters, mid thigh 5 millimeters,', 1,
                     kept=[src('S2', 'mid thigh 5 millimeters', 2)])])
EGD_TEXTS = ('Upper endoscopy.', 'Indication dyspepsia.', 'Moderate sedation by the endoscopist.',
             'The scope was advanced to the second portion of the duodenum.',
             'Mild erythema in the antrum, mild erythema in the antrum, erythema, uh, in the body.', 'No complications.',
             'Recommend a proton pump inhibitor.', 'Impression erythema.')
add('R9-IDEN-1', origin=f'{ROUND9} R9-IDEN-1 input', template=EGD, never=NOTE_NEVER, texts=EGD_TEXTS,
    sections={'procedure': [[[src('S1')]]], 'indication': [[[src('S2')]]], 'sedation': [[[src('S3')]]],
              'technique': [[[src('S4')]]],
              'findings': [[[src('S5', 'mild erythema in the antrum,', 2)]],
                           [[src('S5', 'erythema,', 3), src('S5', 'in the body.', 1)]]],
              'complications': [[[src('S6')]]], 'recommendations': [[[src('S7')]]], 'impression': [[[src('S8')]]]},
    set_aside=[aside('S5', 'Mild erythema in the antrum,', 1, kept=[src('S5', 'mild erythema in the antrum,', 2)]),
               aside('S5', 'uh,', 1, why='filler')])
add('R9-IDEN-1-P1', origin=f'{ROUND9} R9-IDEN-1 input, variant P1 (a writer citing one copy twice)', template=EGD,
    never=NOTE_NEVER, texts=('Upper endoscopy.', 'The gastric antrum showed mild erythema, mild erythema.'),
    sections={'procedure': [[[src('S1')]]],
              'findings': [[[src('S2', 'The gastric antrum showed mild erythema,', 1)]]],
              'impression': [[[src('S2', 'mild erythema.', 2)]]]},
    set_aside=[aside('S2', 'mild erythema.', 2, kept=[src('S2', 'mild erythema,', 1)])])
add('R9-VIEW-1', origin=f'{ROUND9} R9-VIEW-1 input (the table note)', never=TABLE_NEVER,
    texts=(STUDY, 'Common femoral vein compressible with no reflux.',
           'Great saphenous vein at the junction 6 millimeters, reflux 2 seconds.'),
    sections={'study': [[[src('S1')]]], 'deep': [[[src('S2', 'Common femoral vein compressible', 1)]],
                                                 [[src('S2', 'Common femoral vein', 1), src('S2', 'with no reflux.', 1)]]]},
    tables={'superficial': [three(('Great saphenous vein at the junction', 1), ('6 millimeters', 1),
                                  ('reflux 2 seconds', 1), segment='S3')]})
add('R9-VIEW-1-procedure', origin=f'{ROUND9} R9-VIEW-1 input (without a table)', template=PROCEDURE, never=NOTE_NEVER,
    texts=('Varicose vein ablation of the right leg.', 'Vein accessed under ultrasound with no complication.'),
    sections={'procedure': [[[src('S1')]]], 'technique': [[[src('S2', 'Vein accessed under ultrasound', 1)]],
                                                          [[src('S2', 'under ultrasound with no complication.', 1)]]]})
add('R9-VIEW-2', origin=f'{ROUND9} R9-VIEW-2 input', template=PROCEDURE, never=NOTE_NEVER,
    texts=('Varicose vein ablation of the right leg.',
           'Great saphenous vein 6 millimeters, I repeat, 6 millimeters, closed with no complication.'),
    sections={'procedure': [[[src('S1')]]], 'technique': [[[src('S2', '6 millimeters', 2)]]],
              'findings': [[[src('S2', 'Great saphenous vein 6 millimeters,', 1),
                             src('S2', 'closed with no complication.', 1)]]]},
    set_aside=[aside('S2', 'I repeat,', 1, why='filler'),
               aside('S2', '6 millimeters,', 2, kept=[src('S2', '6 millimeters,', 1)])])
add('R9-GATE-1-a', origin=f'{ROUND9} R9-GATE-1 input (a)', template=COLONOSCOPY, never=NOTE_NEVER,
    texts=('Colonoscopy to the cecum.',
           'A six millimeter sessile polyp in the sigmoid colon was removed with a cold snare and retrieved.',
           'Impression, six millimeter sessile polyp in the sigmoid colon removed, otherwise normal colon.'),
    sections={'procedure': [[[src('S1')]]], 'findings': [[[src('S2')]]],
              'impression': [[[src('S3', 'six millimeter sessile polyp in the sigmoid colon removed,', 1)]],
                             [[src('S3', 'otherwise normal colon.', 1)]]]},
    set_aside=[aside('S3', 'six millimeter sessile polyp in the sigmoid colon removed,', 1,
                     kept=[src('S2', 'six millimeter sessile polyp in the sigmoid colon', 1)])])
add('R9-GATE-1-b', origin=f'{ROUND9} R9-GATE-1 input (b), the restart', template=COLONOSCOPY, never=NOTE_NEVER,
    texts=('Colonoscopy to the cecum.', 'A sessile polyp was removed, a sessile polyp was removed.'),
    sections={'procedure': [[[src('S1')]]], 'findings': [[[src('S2', 'a sessile polyp was removed.', 2)]]],
              'impression': [[[src('S2', 'sessile polyp was removed.', 2)]]]},
    set_aside=[aside('S2', 'A sessile polyp was removed,', 1, kept=[src('S2', 'a sessile polyp was removed.', 2)])])
add('R10-WORDS-1', origin=f'{ROUND10} R10-WORDS-1 input', never=TABLE_NEVER,
    texts=(STUDY, 'Mid calf, below knee 5 millimeters, reflux 3 seconds, mid calf 5 millimeters 5 millimeters, reflux 2 '
                  'seconds.'),
    tables={'superficial': [three(('mid calf', 2), ('5 millimeters', 3), ('reflux 2 seconds', 1)),
                            three(('below knee', 1), ('5 millimeters', 1), ('reflux 3 seconds', 1))]},
    set_aside=[aside('S2', 'mid calf', 1, kept=[src('S2', 'mid calf', 2)]),
               aside('S2', '5 millimeters 5 millimeters,', 1, kept=[src('S2', '5 millimeters', 3)])])
add('R10-IDEN-1', origin=f'{ROUND10} R10-IDEN-1 input (its finding and impression segments)', template=COLONOSCOPY,
    never=NOTE_NEVER,
    texts=('Colonoscopy to the cecum.',
           'A six millimeter sessile polyp in the sigmoid colon was removed with a cold snare and retrieved, no bleeding, '
           'no bleeding.', 'Impression, one sigmoid polyp removed.'),
    sections={'procedure': [[[src('S1')]]],
              'findings': [[[src('S2', 'A six millimeter sessile polyp in the sigmoid colon was removed with a cold snare '
                                       'and retrieved,', 1), src('S2', 'no bleeding.', 2)]]],
              'impression': [[[src('S3', 'one sigmoid polyp removed.', 1), src('S2', 'no bleeding.', 2)]]]},
    set_aside=[aside('S2', 'no bleeding,', 1, kept=[src('S2', 'no bleeding.', 2)])])
add('R10-VIEW-1', origin=f'{ROUND10} R10-VIEW-1 input', template=PROCEDURE, never=NOTE_NEVER,
    texts=('Varicose vein ablation of the right leg.', 'Needle placed under ultrasound with no bleeding.'),
    sections={'procedure': [[[src('S1')]]], 'technique': [[[src('S2', 'Needle placed under ultrasound', 1)]],
                                                          [[src('S2', 'under ultrasound with no bleeding.', 1)]]]})
add('R10-VIEW-1-prefix', origin=f'{ROUND10} R10-VIEW-1 input, lp_prefix (one sentence the other plus more words)',
    template=PROCEDURE, never=NOTE_NEVER,
    texts=('Varicose vein ablation of the right leg.',
           'Great saphenous vein accessed under ultrasound guidance and a sheath placed.'),
    sections={'procedure': [[[src('S1')]]],
              'technique': [[[src('S2', 'Great saphenous vein accessed under ultrasound guidance', 1)]],
                            [[src('S2', 'Great saphenous vein accessed under ultrasound guidance and a sheath placed.',
                                  1)]]]})
add('R10-VIEW-2', origin=f'{ROUND10} R10-VIEW-2 input (three_rows)', never=TABLE_NEVER,
    texts=(STUDY, 'Junction 5 millimeters, reflux 2 seconds, mid calf 5 millimeters 5 millimeters, reflux 3 seconds, below '
                  'knee 5 millimeters, reflux 4 seconds.'),
    tables={'superficial': [three(('Junction', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
                            three(('mid calf', 1), ('5 millimeters', 2), ('reflux 3 seconds', 1)),
                            three(('below knee', 1), ('5 millimeters', 4), ('reflux 4 seconds', 1))]},
    set_aside=[aside('S2', '5 millimeters 5 millimeters,', 1, kept=[src('S2', '5 millimeters', 2)])])
add('R10-VIEW-4', origin=f'{ROUND10} R10-VIEW-4 input (the self-correction a finding prints)', template=COLONOSCOPY,
    never=NOTE_NEVER,
    texts=('Colonoscopy to the cecum.', 'A 6 millimeters, sorry, 7 millimeters sessile polyp in the sigmoid colon was '
                                        'removed with a cold snare and retrieved.'),
    sections={'procedure': [[[src('S1')]]],
              'findings': [[[src('S2', 'A 6 millimeters,', 1),
                             src('S2', '7 millimeters sessile polyp in the sigmoid colon was removed with a cold snare and '
                                       'retrieved.', 1)]]]},
    set_aside=[aside('S2', '6 millimeters, sorry,', 1, why='self_correction', kept=[src('S2', '7 millimeters', 1)])])
add('R10-GATE-1', origin=f'{ROUND10} R10-GATE-1 input', template=PROCEDURE, never=NOTE_NEVER,
    texts=('Varicose vein ablation of the right leg.', 'Indication is symptomatic venous reflux.',
           'Great saphenous vein six millimeters with reflux, great saphenous vein six millimeters with reflux, closed '
           'with no residual flow.', 'No complications.'),
    sections={'procedure': [[[src('S1')]]], 'indication': [[[src('S2')]]], 'complications': [[[src('S4')]]],
              'findings': [[[src('S3', 'great saphenous vein six millimeters with reflux,', 2),
                             src('S3', 'closed with no residual flow.', 1)]]],
              'additional': [[[src('S3', 'great saphenous vein six millimeters with reflux,', 1)]]]},
    set_aside=[aside('S3', 'Great saphenous vein six millimeters with reflux,', 1,
                     kept=[src('S3', 'great saphenous vein six millimeters with reflux,', 2)])])
add('R10-GATE-2', origin=f'{ROUND10} R10-GATE-2 input (the restart, on the colonoscopy)', template=COLONOSCOPY,
    never=NOTE_NEVER, texts=('Colonoscopy to the cecum.', 'Polyp in the sigmoid, polyp in the sigmoid, removed.'),
    sections={'procedure': [[[src('S1')]]],
              'findings': [[[src('S2', 'polyp in the sigmoid,', 2), src('S2', 'removed.', 1)]]],
              'impression': [[[src('S2', 'polyp in the sigmoid,', 2)]]]},
    set_aside=[aside('S2', 'Polyp in the sigmoid,', 1, kept=[src('S2', 'polyp in the sigmoid,', 2)])])
add('R11-WORDS-1', origin=f'{ROUND11} R11-WORDS-1 input', never=TABLE_NEVER,
    texts=(STUDY, 'great saphenous vein at the junction six point two millimeters six point two millimeters reflux two '
                  'seconds proximal thigh six point two millimeters six point two millimeters no reflux'),
    tables={'superficial': [three(('great saphenous vein at the junction', 1), ('six point two millimeters', 2),
                                  ('reflux two seconds', 1)),
                            three(('proximal thigh', 1), ('six point two millimeters', 4), ('no reflux', 1))]},
    set_aside=[aside('S2', 'six point two millimeters six point two millimeters', 1,
                     kept=[src('S2', 'six point two millimeters', 2)]),
               aside('S2', 'six point two millimeters six point two millimeters', 2,
                     kept=[src('S2', 'six point two millimeters', 4)])])
add('R11-WORDS-2', origin=f'{ROUND11} R11-WORDS-2 input', never=TABLE_NEVER,
    texts=(STUDY, 'proximal thigh six point six millimeters mid thigh five millimeters reflux two seconds reflux two '
                  'seconds going back to the proximal thigh reflux two seconds'),
    tables={'superficial': [three(('proximal thigh', 1), ('six point six millimeters', 1), ('reflux two seconds', 3)),
                            three(('mid thigh', 1), ('five millimeters', 1), ('reflux two seconds', 2))]},
    set_aside=[aside('S2', 'reflux two seconds reflux two seconds', 1, kept=[src('S2', 'reflux two seconds', 2)]),
               aside('S2', 'going back to the proximal thigh', 1, kept=[src('S2', 'proximal thigh', 1)])])
add('R11-IDEN-1', origin=f'{ROUND11} R11-IDEN-1 input', never=TABLE_NEVER,
    texts=(STUDY, 'Mid thigh 6 millimeters, reflux 2 seconds, below knee 6 millimeters 6 millimeters, reflux 3 seconds.',
           'Deep veins compressible.'),
    sections={'study': [[[src('S1')]]], 'deep': [[[src('S3')]]]},
    tables={'superficial': [three(('Mid thigh', 1), ('6 millimeters', 1), ('reflux 2 seconds', 1)),
                            three(('below knee', 1), ('6 millimeters', 3), ('reflux 3 seconds', 1))]},
    set_aside=[aside('S2', '6 millimeters', 2, kept=[src('S2', '6 millimeters,', 3)])])
add('R11-VIEW-2', origin=f'{ROUND11} R11-VIEW-2 input (three_way)', template=PROCEDURE, never=NOTE_NEVER + ('ALIKE_QUOTE',),
    texts=('Varicose vein ablation of the right leg.', 'Left right vein compressible incompressible above the knee.'),
    sections={'procedure': [[[src('S1')]]],
              'technique': [[[src('S2', 'Left', 1), src('S2', 'vein compressible', 1)]],
                            [[src('S2', 'right vein compressible', 1)]],
                            [[src('S2', 'Left', 1), src('S2', 'vein', 1), src('S2', 'incompressible above the knee.', 1)]]]})
add('R11-VIEW-3', origin=f'{ROUND11} R11-VIEW-3 input (c_ident_used)', template=COLONOSCOPY,
    never=NOTE_NEVER,
    texts=('Colonoscopy to the cecum.', 'Indication screening.', IDENT),
    sections={'procedure': [[[src('S1')]]], 'indication': [[[src('S2')], [src('S3', IDENT, 1)]]]},
    set_aside=[aside('S3', IDENT, 1, why='identifier')])
add('R12-WORDS-1', origin=f'{ROUND12} R12-WORDS-1 input', never=TABLE_NEVER,
    texts=(STUDY, 'Reflux of 2.5 seconds at the saphenofemoral junction.',
           'Proximal thigh 6 millimeters, no reflux, mid thigh 5 millimeters, no reflux, below knee 4 millimeters, no '
           'reflux.'),
    tables={'superficial': [[cell('vein', src('S2', 'saphenofemoral junction', 1)),
                             cell('reflux', src('S2', 'Reflux of 2.5 seconds', 1))],
                            three(('Proximal thigh', 1), ('6 millimeters', 1), ('no reflux', 1), segment='S3'),
                            three(('mid thigh', 1), ('5 millimeters', 1), ('no reflux', 2), segment='S3'),
                            three(('below knee', 1), ('4 millimeters', 1), ('no reflux', 3), segment='S3')]})
add('R12-WORDS-1-diameter', origin=f"{ROUND12} R12-WORDS-1 input, variant: the junction's diameter said value first",
    never=TABLE_NEVER,
    texts=(STUDY, '7 millimeters at the saphenofemoral junction.',
           'Proximal thigh 6 millimeters, no reflux, mid thigh 6 millimeters, no reflux, below knee 6 millimeters, no '
           'reflux.'),
    tables={'superficial': [[cell('vein', src('S2', 'saphenofemoral junction', 1)),
                             cell('diameter', src('S2', '7 millimeters', 1))],
                            three(('Proximal thigh', 1), ('6 millimeters', 1), ('no reflux', 1), segment='S3'),
                            three(('mid thigh', 1), ('6 millimeters', 2), ('no reflux', 2), segment='S3'),
                            three(('below knee', 1), ('6 millimeters', 3), ('no reflux', 3), segment='S3')]})
add('R12-WORDS-2', origin=f'{ROUND12} R12-WORDS-2 input', never=TABLE_NEVER,
    texts=(STUDY, 'mid calf 5 millimeters, proximal thigh 6 millimeters, reflux 2 seconds reflux 2 seconds, and for the '
                  'calf, reflux 2 seconds.'),
    tables={'superficial': [three(('mid calf', 1), ('5 millimeters', 1), ('reflux 2 seconds', 3)),
                            three(('proximal thigh', 1), ('6 millimeters', 1), ('reflux 2 seconds', 1))]})
PROC_SPECIALTY = 'general'
add('R12-VIEW-1', origin=f'{ROUND12} R12-VIEW-1 input (refute-r12/view r12cases ident_two_places)', template=PROCEDURE,
    never=NOTE_NEVER + ('IDENT_ALWAYS',),
    texts=('Aspiration of the right knee.', 'Indication is effusion.', IDENT, 'Clear yellow fluid drawn off.'),
    sections={'procedure': [[[src('S1')]]], 'indication': [[[src('S2')], [src('S3', IDENT, 1)]]],
              'findings': [[[src('S4')]]], 'additional': [[[src('S3', IDENT, 1)]]]},
    set_aside=[aside('S3', IDENT, 1, why='identifier')])
add('R12-VIEW-1-one-place', origin='refute-r12/view/probe/r12cases.py ident_one_place', template=PROCEDURE,
    never=NOTE_NEVER + ('IDENT_ALWAYS',),
    texts=('Aspiration of the right knee.', 'Indication is effusion.', IDENT, 'Clear yellow fluid drawn off.'),
    sections={'procedure': [[[src('S1')]]], 'indication': [[[src('S2')], [src('S3', IDENT, 1)]]],
              'findings': [[[src('S4')]]]},
    set_aside=[aside('S3', IDENT, 1, why='identifier')])
add('R12-VIEW-1-two-places-stutter', origin='refute-r12/view/probe/r12cases.py two_places', template=PROCEDURE,
    never=NOTE_NEVER + ('TWO_PRESSES',),
    texts=('Venous ultrasound of the left leg.', 'Mild erythema mild erythema.', 'No complications.'),
    sections={'procedure': [[[src('S1')]]], 'findings': [[[src('S2', 'Mild erythema', 1)]]],
              'additional': [[[src('S2', 'mild erythema.', 2)]]], 'complications': [[[src('S3')]]]},
    set_aside=[aside('S2', 'Mild erythema mild erythema.', 1, kept=[src('S2', 'mild erythema.', 2)])])
add('R12-VIEW-2', origin=f'{ROUND12} R12-VIEW-2 input (r12cases quote_inserted_used_twice)', template=PROCEDURE,
    never=NOTE_NEVER + ('ALIKE_QUOTE',),
    texts=('Venous ultrasound of the left leg.', 'Great saphenous vein at the knee compressible.', 'No complications.'),
    sections={'procedure': [[[src('S1')]]],
              'technique': [[[src('S2', 'Great saphenous vein', 1), src('S2', 'compressible.', 1)]],
                            [[src('S2', 'Great saphenous vein at the knee compressible.', 1)]]],
              'complications': [[[src('S3')]]]})
add('R12-VIEW-2-leave-out', origin=f'{ROUND12} R12-VIEW-2 input (r12cases quote_inserted_leave_out_of)',
    template=PROCEDURE, never=NOTE_NEVER + ('ALIKE_QUOTE',),
    texts=('Venous ultrasound of the left leg.', 'Great saphenous vein great saphenous vein at the knee compressible.',
           'No complications.'),
    sections={'procedure': [[[src('S1')]]],
              'technique': [[[src('S2', 'Great saphenous vein', 1), src('S2', 'compressible.', 1)]],
                            [[src('S2', 'Great saphenous vein', 1), src('S2', 'at the knee compressible.', 1)]]],
              'complications': [[[src('S3')]]]},
    set_aside=[aside('S2', 'Great saphenous vein great saphenous vein', 1, kept=[src('S2', 'great saphenous vein', 2)])])
add('R12-VIEW-3a', origin=f'{ROUND12} R12-VIEW-3 input (a) respectively_3', never=TABLE_NEVER,
    texts=(STUDY, 'Mid thigh, below knee and mid calf 5 millimeters, 5 millimeters and 5 millimeters respectively.'),
    tables={'superficial': [three(('Mid thigh', 1), ('5 millimeters', 1)), three(('below knee', 1), ('5 millimeters', 2)),
                            three(('mid calf', 1), ('5 millimeters', 3))]})
add('R12-VIEW-3b', origin=f"{ROUND12} R12-VIEW-3 input (b) stutter_stranded (row 2's diameter the writer's error)",
    never=TABLE_NEVER,
    texts=(STUDY, 'Mid thigh 5 millimeters 5 millimeters, reflux 2 seconds, below knee reflux 3 seconds.'),
    tables={'superficial': [three(('Mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
                            [cell('vein', src('S2', 'below knee', 1)), cell('diameter', src('S2', '5 millimeters', 0, 2)),
                             cell('reflux', src('S2', 'reflux 3 seconds', 1))]]})
add('R12-VIEW-3b-aside', origin='refute-r12/view/probe/r12cases.py stutter_stranded_aside', never=TABLE_NEVER,
    texts=(STUDY, 'Mid thigh 5 millimeters 5 millimeters, reflux 2 seconds, below knee reflux 3 seconds.'),
    tables={'superficial': [three(('Mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
                            [cell('vein', src('S2', 'below knee', 1)), cell('diameter', src('S2', '5 millimeters', 0, 2)),
                             cell('reflux', src('S2', 'reflux 3 seconds', 1))]]},
    set_aside=[aside('S2', '5 millimeters 5 millimeters,', 1, kept=[src('S2', '5 millimeters', 1)])])
add('R12-VIEW-3c', origin=f'{ROUND12} R12-VIEW-3 input (c) mixed_side_same_value', never=TABLE_NEVER,
    texts=(STUDY, 'Mid thigh 5 millimeters, reflux 2 seconds, 5 millimeters at the below knee, reflux 3 seconds.'),
    tables={'superficial': [three(('Mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
                            three(('below knee', 1), ('5 millimeters', 2), ('reflux 3 seconds', 1))]})
add('R12-respectively', origin='refute-r12/view/probe/r12cases.py respectively', never=TABLE_NEVER,
    texts=(STUDY, 'Mid thigh and below knee 5 millimeters and 5 millimeters respectively, reflux 2 seconds and 3 seconds.'),
    tables={'superficial': [three(('Mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
                            three(('below knee', 1), ('5 millimeters', 2), ('3 seconds', 1))]})
add('R12-stutter-second-row', origin='refute-r12/view/probe/r12cases.py stutter_second_row', never=TABLE_NEVER,
    texts=(STUDY, 'Mid thigh 5 millimeters, reflux 2 seconds, below knee 5 millimeters 5 millimeters, reflux 2 seconds.'),
    tables={'superficial': [three(('Mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
                            three(('below knee', 1), ('5 millimeters', 2), ('reflux 2 seconds', 2))]})
add('R12-IDEN-1', origin=f'{ROUND12} R12-IDEN-1 input (the colonoscopy, as its pure run)', template=COLONOSCOPY,
    never=NOTE_NEVER,
    texts=('Colonoscopy to the cecum.', 'Polyp in the sigmoid removed.'),
    sections={'procedure': [[[src('S1')]]], 'findings': [[[src('S2', 'Polyp in the sigmoid removed.', 1)]]],
              'impression': [[[src('S2', 'Polyp in the sigmoid', 1)]]]},
    set_aside=[aside('S2', 'in the sigmoid', 1)])
add('R12-GATE-1', origin=f"{ROUND12} R12-GATE-1 input (its egd note)", template=EGD, never=NOTE_NEVER,
    texts=('Upper endoscopy.', 'Mild erythema mild erythema in the antrum.'),
    sections={'procedure': [[[src('S1')]]], 'findings': [[[src('S2', 'mild erythema in the antrum.', 1)]]],
              'impression': [[[src('S2', 'Mild erythema', 1)]]]},
    set_aside=[aside('S2', 'Mild erythema mild erythema', 1, kept=[src('S2', 'mild erythema in the antrum.', 1)])])
add('R12-GATE-2', origin=f'{ROUND12} R12-GATE-2 input', template=EGD, never=NOTE_NEVER,
    texts=('Upper endoscopy.', 'Polyp in the antrum, polyp in the antrum removed.'),
    sections={'procedure': [[[src('S1')]]], 'findings': [[[src('S2', 'polyp in the antrum removed.', 1)]]]},
    set_aside=[aside('S2', 'Polyp in the antrum,', 1, kept=[src('S2', 'polyp in the antrum removed.', 1)])])
add('nfn_two', origin='fable-check-d884/q4-identity-r2/probe/nfn_two.py (a remark not for the note printed in two '
                      'places)', template=PROCEDURE, never=NOTE_NEVER + ('TWO_PRESSES',),
    texts=('Aspiration of the right knee.', 'Indication is effusion.', 'Remind me to call the family.',
           'Clear yellow fluid drawn off.'),
    sections={'procedure': [[[src('S1')]]],
              'indication': [[[src('S2')], [src('S3', 'Remind me to call the family.', 1)]]],
              'findings': [[[src('S4')]]], 'additional': [[[src('S3', 'Remind me to call the family.', 1)]]]},
    set_aside=[aside('S3', 'Remind me to call the family.', 1, why='not_for_the_note')])
add('second_copy', origin='fable-check-d884/q4-identity-r2/probe/idprobe.py second_copy (the identifier said twice, one '
                          'copy printed)', template=PROCEDURE, never=NOTE_NEVER,
    texts=('Aspiration of the right knee.', IDENT, 'Clear yellow fluid drawn off.', IDENT),
    sections={'procedure': [[[src('S1')]]], 'findings': [[[src('S3')]]], 'additional': [[[src('S4')]]]},
    set_aside=[aside('S2', IDENT, 1, why='identifier')])
add('header_name_used', origin='fable-check-d884/q4-identity-r2/probe/idprobe.py header_name_used', template=PROCEDURE,
    never=NOTE_NEVER,
    texts=('Patient Jon Probe.', 'Aspiration of the right knee.', 'Clear yellow fluid drawn off.'),
    sections={'procedure': [[[src('S2')]]], 'findings': [[[src('S3')]]], 'additional': [[[src('S1')]]]},
    set_aside=[aside('S1', 'Patient Jon Probe.', 1, why='identifier')])
add('one_aside_two_rows', origin='fable-check-d884/answer-guard/probe/guard_walk.py t_one_aside_two_rows (B6h emptied '
                                 'both rows: 147 presses)', never=TABLE_NEVER,
    texts=(STUDY, 'Mid thigh, below knee: 5 millimeters, 6 millimeters, reflux 2 seconds, reflux 3 seconds.'),
    tables={'superficial': [three(('Mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
                            three(('below knee', 1), ('6 millimeters', 1), ('reflux 3 seconds', 1))]},
    set_aside=[aside('S2', '5 millimeters, 6 millimeters,', 1, why='not_for_the_note')])

# --- round 12's words cases (c1-c7) and the stop-rounds checker's positive controls (mycases), converted from their own
# Case objects (B6j scratch probe/conv: convert.py, render.py, emit.py) - each cell's nth as its case gives it
add('r12w-c1-a1_midcalf_vs_midcalf_perforator', **{"origin": "refute-r12/words/probe/c1.py a1_midcalf_vs_midcalf_perforator", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "mid calf 4 millimeters reflux 1 second mid calf perforator 4 millimeters reflux 1 second"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "mid calf", 1]]], ["diameter", [["S2", "4 millimeters", 1]]], ["reflux", [["S2", "reflux 1 second", 1]]]]], "perforators": [[["perforator", [["S2", "mid calf perforator", 1]]], ["diameter", [["S2", "4 millimeters", 2]]], ["reflux", [["S2", "reflux 1 second", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-a2_perforator_first_then_midcalf', **{"origin": "refute-r12/words/probe/c1.py a2_perforator_first_then_midcalf", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "mid calf perforator 4 millimeters reflux 1 second mid calf 4 millimeters reflux 1 second"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "mid calf", 2]]], ["diameter", [["S2", "4 millimeters", 2]]], ["reflux", [["S2", "reflux 1 second", 2]]]]], "perforators": [[["perforator", [["S2", "mid calf perforator", 1]]], ["diameter", [["S2", "4 millimeters", 1]]], ["reflux", [["S2", "reflux 1 second", 1]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-a3_perforator_named_by_short_name', **{"origin": "refute-r12/words/probe/c1.py a3_perforator_named_by_short_name", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "mid calf perforator 4 millimeters reflux 1 second mid calf 4 millimeters reflux 1 second"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "mid calf", 2]]], ["diameter", [["S2", "4 millimeters", 2]]], ["reflux", [["S2", "reflux 1 second", 2]]]]], "perforators": [[["perforator", [["S2", "perforator", 1]]], ["diameter", [["S2", "4 millimeters", 1]]], ["reflux", [["S2", "reflux 1 second", 1]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-a4_thigh_and_mid_thigh', **{"origin": "refute-r12/words/probe/c1.py a4_thigh_and_mid_thigh", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "thigh 5 millimeters reflux 2 seconds mid thigh 5 millimeters reflux 2 seconds"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-a5_mid_thigh_then_thigh', **{"origin": "refute-r12/words/probe/c1.py a5_mid_thigh_then_thigh", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "mid thigh 5 millimeters reflux 2 seconds thigh 5 millimeters reflux 2 seconds"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "thigh", 2]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-b1_partial_name_return', **{"origin": "refute-r12/words/probe/c1.py b1_partial_name_return", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "proximal thigh 6 millimeters, mid calf 5 millimeters, going back to the thigh, reflux 2 seconds, and the calf, reflux 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "mid calf", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-b2_partial_name_same_row_stretch', **{"origin": "refute-r12/words/probe/c1.py b2_partial_name_same_row_stretch", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "proximal thigh 6 millimeters reflux 2 seconds, the thigh also reflux 2 seconds, mid calf 5 millimeters no reflux"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "mid calf", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "no reflux", 1]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-c1_impression_after_rows_separate_sources', **{"origin": "refute-r12/words/probe/c1.py c1_impression_after_rows_separate_sources", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "proximal thigh five millimeters reflux two seconds mid thigh five millimeters reflux two seconds impression reflux at the proximal thigh and mid thigh"], "sections": {"study": [[[["S1", "", 1]]]], "impression": [[[["S2", "reflux", 1], ["S2", "proximal thigh", 1], ["S2", "mid thigh", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "five millimeters", 1]]], ["reflux", [["S2", "reflux two seconds", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "five millimeters", 2]]], ["reflux", [["S2", "reflux two seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-c2_impression_before_rows_separate_sources', **{"origin": "refute-r12/words/probe/c1.py c2_impression_before_rows_separate_sources", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "impression reflux at the proximal thigh and mid thigh findings proximal thigh five millimeters reflux two seconds mid thigh five millimeters reflux two seconds"], "sections": {"study": [[[["S1", "", 1]]]], "impression": [[[["S2", "reflux at the", 1], ["S2", "proximal thigh", 1], ["S2", "and", 1], ["S2", "mid thigh", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 2]]], ["diameter", [["S2", "five millimeters", 1]]], ["reflux", [["S2", "reflux two seconds", 1]]]], [["vein", [["S2", "mid thigh", 2]]], ["diameter", [["S2", "five millimeters", 2]]], ["reflux", [["S2", "reflux two seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-c3_impression_before_rows_values_repeated', **{"origin": "refute-r12/words/probe/c1.py c3_impression_before_rows_values_repeated", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "impression proximal thigh reflux two seconds findings proximal thigh five millimeters reflux two seconds mid thigh five millimeters reflux two seconds"], "sections": {"study": [[[["S1", "", 1]]]], "impression": [[[["S2", "proximal thigh", 1], ["S2", "reflux two seconds", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 2]]], ["diameter", [["S2", "five millimeters", 1]]], ["reflux", [["S2", "reflux two seconds", 2]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "five millimeters", 2]]], ["reflux", [["S2", "reflux two seconds", 3]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-c4_name_in_other_rows_value', **{"origin": "refute-r12/words/probe/c1.py c4_name_in_other_rows_value", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "above knee 5 millimeters reflux 2 seconds below knee 5 millimeters reflux 2 seconds"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "above knee", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-d1_value_first_repeated', **{"origin": "refute-r12/words/probe/c1.py d1_value_first_repeated", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "5 millimeters at the mid thigh, reflux 2 seconds, 5 millimeters at the proximal thigh, reflux 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-d2_value_first_diameter_reflux_after', **{"origin": "refute-r12/words/probe/c1.py d2_value_first_diameter_reflux_after", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "5 millimeters at the mid thigh with reflux 2 seconds, 5 millimeters at the proximal thigh with reflux 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-d3_mixed_styles_same_column', **{"origin": "refute-r12/words/probe/c1.py d3_mixed_styles_same_column", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Proximal thigh 6 millimeters reflux 2 seconds, then 6 millimeters at the mid thigh reflux 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "Proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "6 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-d4_value_first_with_one_unique_value_name_first', **{"origin": "refute-r12/words/probe/c1.py d4_value_first_with_one_unique_value_name_first", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "7 millimeters at the junction, mid thigh 5 millimeters, below knee 5 millimeters."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "junction", 1]]], ["diameter", [["S2", "7 millimeters", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "5 millimeters", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-e1_respectively', **{"origin": "refute-r12/words/probe/c1.py e1_respectively", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "proximal thigh and mid thigh measure 5 millimeters and 5 millimeters respectively with reflux 2 seconds each."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-e2_list_segment_no_name', **{"origin": "refute-r12/words/probe/c1.py e2_list_segment_no_name", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "proximal thigh 6 millimeters. mid thigh 5 millimeters.", "Reflux, proximal thigh 2 seconds, mid thigh 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S3", "2 seconds", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S3", "2 seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-e3_list_after_names_no_names', **{"origin": "refute-r12/words/probe/c1.py e3_list_after_names_no_names", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "proximal thigh 6 millimeters. mid thigh 5 millimeters.", "Reflux 2 seconds and 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S3", "2 seconds", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S3", "2 seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-f1_return_full_name', **{"origin": "refute-r12/words/probe/c1.py f1_return_full_name", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "proximal thigh 6 millimeters, mid thigh 5 millimeters, reflux 2 seconds, back to the proximal thigh, reflux 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-f2_return_both_rows_again', **{"origin": "refute-r12/words/probe/c1.py f2_return_both_rows_again", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "proximal thigh 6 millimeters, mid thigh 5 millimeters, proximal thigh reflux 2 seconds, mid thigh reflux 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-g1_two_legs_same_names_diff_values', **{"origin": "refute-r12/words/probe/c1.py g1_two_legs_same_names_diff_values", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "right leg proximal thigh 6 millimeters reflux 2 seconds mid thigh 5 millimeters no reflux left leg proximal thigh 6 millimeters no reflux mid thigh 5 millimeters reflux 2 seconds"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "right leg proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "no reflux", 1]]]], [["vein", [["S2", "left leg proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 2]]], ["reflux", [["S2", "no reflux", 2]]]], [["vein", [["S2", "mid thigh", 2]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-g2_two_legs_names_alike_all', **{"origin": "refute-r12/words/probe/c1.py g2_two_legs_names_alike_all", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "right proximal thigh 6 millimeters reflux 2 seconds mid thigh 5 millimeters no reflux left proximal thigh 6 millimeters no reflux mid thigh 5 millimeters reflux 2 seconds"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "no reflux", 1]]]], [["vein", [["S2", "proximal thigh", 2]]], ["diameter", [["S2", "6 millimeters", 2]]], ["reflux", [["S2", "no reflux", 2]]]], [["vein", [["S2", "mid thigh", 2]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-g3_two_legs_listed_left_first', **{"origin": "refute-r12/words/probe/c1.py g3_two_legs_listed_left_first", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "right proximal thigh 6 millimeters reflux 2 seconds mid thigh 5 millimeters no reflux left proximal thigh 6 millimeters no reflux mid thigh 5 millimeters reflux 2 seconds"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 2]]], ["diameter", [["S2", "6 millimeters", 2]]], ["reflux", [["S2", "no reflux", 2]]]], [["vein", [["S2", "mid thigh", 2]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]], [["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "no reflux", 1]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-g4_two_legs_alike_value_first', **{"origin": "refute-r12/words/probe/c1.py g4_two_legs_alike_value_first", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "right leg 6 millimeters at the proximal thigh reflux 2 seconds 5 millimeters at the mid thigh no reflux left leg 6 millimeters at the proximal thigh no reflux 5 millimeters at the mid thigh reflux 2 seconds"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "no reflux", 1]]]], [["vein", [["S2", "proximal thigh", 2]]], ["diameter", [["S2", "6 millimeters", 2]]], ["reflux", [["S2", "no reflux", 2]]]], [["vein", [["S2", "mid thigh", 2]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-h1_two_tables_alike_names', **{"origin": "refute-r12/words/probe/c1.py h1_two_tables_alike_names", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "mid calf 4 millimeters reflux 1 second perforators mid calf 4 millimeters reflux 3 seconds"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "mid calf", 1]]], ["diameter", [["S2", "4 millimeters", 1]]], ["reflux", [["S2", "reflux 1 second", 1]]]]], "perforators": [[["perforator", [["S2", "mid calf", 2]]], ["diameter", [["S2", "4 millimeters", 2]]], ["reflux", [["S2", "reflux 3 seconds", 1]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-h2_two_tables_alike_names_perforator_first', **{"origin": "refute-r12/words/probe/c1.py h2_two_tables_alike_names_perforator_first", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "perforators mid calf 4 millimeters reflux 3 seconds superficial mid calf 4 millimeters reflux 1 second"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "mid calf", 2]]], ["diameter", [["S2", "4 millimeters", 2]]], ["reflux", [["S2", "reflux 1 second", 1]]]]], "perforators": [[["perforator", [["S2", "mid calf", 1]]], ["diameter", [["S2", "4 millimeters", 1]]], ["reflux", [["S2", "reflux 3 seconds", 1]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-i1_values_segment_no_name_two_rows_cite', **{"origin": "refute-r12/words/probe/c1.py i1_values_segment_no_name_two_rows_cite", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Proximal thigh.", "6 millimeters, reflux 2 seconds.", "Mid thigh 6 millimeters, reflux 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "Proximal thigh", 1]]], ["diameter", [["S3", "6 millimeters", 1]]], ["reflux", [["S3", "reflux 2 seconds", 1]]]], [["vein", [["S4", "Mid thigh", 1]]], ["diameter", [["S4", "6 millimeters", 1]]], ["reflux", [["S4", "reflux 2 seconds", 1]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-j1_abandoned_name_set_aside', **{"origin": "refute-r12/words/probe/c1.py j1_abandoned_name_set_aside", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Mid calf, below knee 5 millimeters, reflux 3 seconds, mid calf 5 millimeters 5 millimeters, reflux 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 3 seconds", 1]]]], [["vein", [["S2", "mid calf", 2]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]]]}, "set_aside": [["S2", "Mid calf,", 1, "repetition", [["S2", "mid calf", 2]]], ["S2", "5 millimeters", 3, "repetition", [["S2", "5 millimeters", 2]]]], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c1-j2_name_set_aside_as_filler_only_saying', **{"origin": "refute-r12/words/probe/c1.py j2_name_set_aside_as_filler_only_saying", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "okay proximal thigh, so proximal thigh 6 millimeters reflux 2 seconds, mid thigh 6 millimeters reflux 2 seconds"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "proximal thigh", 2]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "6 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]]}, "set_aside": [["S2", "okay proximal thigh, so", 1, "filler", []]], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c2-s1_junction_value_first_rest_name_first', **{"origin": "refute-r12/words/probe/c2.py s1_junction_value_first_rest_name_first", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Great saphenous vein, 7 millimeters at the junction, proximal thigh 5 millimeters, mid thigh 5 millimeters, below knee 5 millimeters."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "junction", 1]]], ["diameter", [["S2", "7 millimeters", 1]]]], [["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 2]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "5 millimeters", 3]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c2-s2_perforator_value_first_flips_superficial', **{"origin": "refute-r12/words/probe/c2.py s2_perforator_value_first_flips_superficial", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Mid thigh 5 millimeters, reflux 2 seconds, below knee 5 millimeters, reflux 2 seconds.", "There is a 3 millimeter perforator at the mid calf with reflux 1 second."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "Mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]], "perforators": [[["perforator", [["S3", "mid calf", 1]]], ["diameter", [["S3", "3 millimeter", 1]]], ["reflux", [["S3", "reflux 1 second", 1]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c2-s2b_perforator_value_first_flips_superficial_no_reflux', **{"origin": "refute-r12/words/probe/c2.py s2b_perforator_value_first_flips_superficial_no_reflux", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Mid thigh 5 millimeters, no reflux, below knee 4 millimeters, no reflux.", "A 3 millimeter perforator at the mid calf, 1 second of reflux."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "Mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "no reflux", 1]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "4 millimeters", 1]]], ["reflux", [["S2", "no reflux", 2]]]]], "perforators": [[["perforator", [["S3", "mid calf", 1]]], ["diameter", [["S3", "3 millimeter", 1]]], ["reflux", [["S3", "1 second of reflux", 1]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c2-s3_self_correction_corrected_away_value', **{"origin": "refute-r12/words/probe/c2.py s3_self_correction_corrected_away_value", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "7 millimeters at the junction, mid thigh 5 millimeters, sorry, 6 millimeters, below knee 5 millimeters, above ankle 6 millimeters."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "junction", 1]]], ["diameter", [["S2", "7 millimeters", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "5 millimeters", 2]]]], [["vein", [["S2", "above ankle", 1]]], ["diameter", [["S2", "6 millimeters", 2]]]]]}, "set_aside": [["S2", "5 millimeters, sorry,", 1, "self_correction", [["S2", "6 millimeters", 1]]]], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c2-s4_stutter_set_aside_side_flipped', **{"origin": "refute-r12/words/probe/c2.py s4_stutter_set_aside_side_flipped", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "7 millimeters at the junction, mid thigh 5 millimeters 5 millimeters, below knee 5 millimeters."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "junction", 1]]], ["diameter", [["S2", "7 millimeters", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 2]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "5 millimeters", 3]]]]]}, "set_aside": [["S2", "5 millimeters", 1, "repetition", [["S2", "5 millimeters,", 2]]]], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c2-s5_reflux_column_flipped', **{"origin": "refute-r12/words/probe/c2.py s5_reflux_column_flipped", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Reflux 3 seconds at the junction. Mid thigh 5 millimeters, reflux 2 seconds, below knee 4 millimeters, reflux 2 seconds, above ankle 3 millimeters, reflux 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "junction", 1]]], ["reflux", [["S2", "Reflux 3 seconds", 1]]]], [["vein", [["S2", "Mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "4 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]], [["vein", [["S2", "above ankle", 1]]], ["diameter", [["S2", "3 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 3]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c2-s6_two_segments_junction_value_first', **{"origin": "refute-r12/words/probe/c2.py s6_two_segments_junction_value_first", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "7 millimeters at the junction.", "Mid thigh 5 millimeters, below knee 5 millimeters."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "junction", 1]]], ["diameter", [["S2", "7 millimeters", 1]]]], [["vein", [["S3", "Mid thigh", 1]]], ["diameter", [["S3", "5 millimeters", 1]]]], [["vein", [["S3", "below knee", 1]]], ["diameter", [["S3", "5 millimeters", 2]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c2-s7_used_entry_two_rows_after_flip', **{"origin": "refute-r12/words/probe/c2.py s7_used_entry_two_rows_after_flip", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "7 millimeters at the junction, mid thigh 5 millimeters, uh, below knee 5 millimeters."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "junction", 1]]], ["diameter", [["S2", "7 millimeters", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "5 millimeters", 2]]]]]}, "set_aside": [["S2", "uh,", 1, "filler", []]], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c2-s8_junction_reflux_value_first_no_reflux_rows', **{"origin": "refute-r12/words/probe/c2.py s8_junction_reflux_value_first_no_reflux_rows", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Reflux of 2.5 seconds at the saphenofemoral junction.", "Proximal thigh 6 millimeters, no reflux, mid thigh 5 millimeters, no reflux, below knee 4 millimeters, no reflux."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "saphenofemoral junction", 1]]], ["reflux", [["S2", "Reflux of 2.5 seconds", 1]]]], [["vein", [["S3", "Proximal thigh", 1]]], ["diameter", [["S3", "6 millimeters", 1]]], ["reflux", [["S3", "no reflux", 1]]]], [["vein", [["S3", "mid thigh", 1]]], ["diameter", [["S3", "5 millimeters", 1]]], ["reflux", [["S3", "no reflux", 2]]]], [["vein", [["S3", "below knee", 1]]], ["diameter", [["S3", "4 millimeters", 1]]], ["reflux", [["S3", "no reflux", 3]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c2-s9_perforator_reflux_value_first', **{"origin": "refute-r12/words/probe/c2.py s9_perforator_reflux_value_first", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Proximal thigh 6 millimeters, no reflux, mid thigh 5 millimeters, no reflux.", "There is 1 second of reflux in the mid calf perforator, which measures 3 millimeters."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "Proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "no reflux", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "no reflux", 2]]]]], "perforators": [[["perforator", [["S3", "mid calf perforator", 1]]], ["diameter", [["S3", "3 millimeters", 1]]], ["reflux", [["S3", "1 second of reflux", 1]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c2-s10_s8_with_stutter_set_aside', **{"origin": "refute-r12/words/probe/c2.py s10_s8_with_stutter_set_aside", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Reflux of 2.5 seconds at the saphenofemoral junction.", "Proximal thigh 6 millimeters, no reflux, mid thigh 5 millimeters, no reflux no reflux, below knee 4 millimeters."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "saphenofemoral junction", 1]]], ["reflux", [["S2", "Reflux of 2.5 seconds", 1]]]], [["vein", [["S3", "Proximal thigh", 1]]], ["diameter", [["S3", "6 millimeters", 1]]], ["reflux", [["S3", "no reflux", 1]]]], [["vein", [["S3", "mid thigh", 1]]], ["diameter", [["S3", "5 millimeters", 1]]], ["reflux", [["S3", "no reflux", 3]]]], [["vein", [["S3", "below knee", 1]]], ["diameter", [["S3", "4 millimeters", 1]]]]]}, "set_aside": [["S3", "no reflux,", 2, "repetition", [["S3", "no reflux", 3]]]], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c3-iden1_control', **{"origin": "refute-r12/words/probe/c3.py iden1_control", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Mid thigh 6 millimeters, reflux 2 seconds, below knee 6 millimeters 6 millimeters, reflux 3 seconds.", "Deep veins compressible."], "sections": {"study": [[[["S1", "", 1]]]], "deep": [[[["S3", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "Mid thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "6 millimeters", 3]]], ["reflux", [["S2", "reflux 3 seconds", 1]]]]]}, "set_aside": [["S2", "6 millimeters", 2, "repetition", [["S2", "6 millimeters,", 3]]]], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c3-iden1_with_value_first_junction', **{"origin": "refute-r12/words/probe/c3.py iden1_with_value_first_junction", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "7 millimeters at the saphenofemoral junction.", "Mid thigh 6 millimeters, reflux 2 seconds, below knee 6 millimeters 6 millimeters, reflux 3 seconds.", "Deep veins compressible."], "sections": {"study": [[[["S1", "", 1]]]], "deep": [[[["S4", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "saphenofemoral junction", 1]]], ["diameter", [["S2", "7 millimeters", 1]]]], [["vein", [["S3", "Mid thigh", 1]]], ["diameter", [["S3", "6 millimeters", 1]]], ["reflux", [["S3", "reflux 2 seconds", 1]]]], [["vein", [["S3", "below knee", 1]]], ["diameter", [["S3", "6 millimeters", 3]]], ["reflux", [["S3", "reflux 3 seconds", 1]]]]]}, "set_aside": [["S3", "6 millimeters", 2, "repetition", [["S3", "6 millimeters,", 3]]]], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c3-iden1_noreflux_with_value_first_reflux', **{"origin": "refute-r12/words/probe/c3.py iden1_noreflux_with_value_first_reflux", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Reflux of 3 seconds at the saphenofemoral junction.", "Mid thigh 5 millimeters, no reflux, below knee 4 millimeters, no reflux no reflux."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "saphenofemoral junction", 1]]], ["reflux", [["S2", "Reflux of 3 seconds", 1]]]], [["vein", [["S3", "Mid thigh", 1]]], ["diameter", [["S3", "5 millimeters", 1]]], ["reflux", [["S3", "no reflux", 1]]]], [["vein", [["S3", "below knee", 1]]], ["diameter", [["S3", "4 millimeters", 1]]], ["reflux", [["S3", "no reflux", 3]]]]]}, "set_aside": [["S3", "no reflux", 2, "repetition", [["S3", "no reflux.", 3]]]], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c3-words1_digits_with_value_first_junction', **{"origin": "refute-r12/words/probe/c3.py words1_digits_with_value_first_junction", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "7 millimeters at the saphenofemoral junction.", "Mid thigh 5 millimeters 5 millimeters, reflux 2 seconds, below knee 5 millimeters 5 millimeters, reflux 3 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "saphenofemoral junction", 1]]], ["diameter", [["S2", "7 millimeters", 1]]]], [["vein", [["S3", "Mid thigh", 1]]], ["diameter", [["S3", "5 millimeters", 1]]], ["reflux", [["S3", "reflux 2 seconds", 1]]]], [["vein", [["S3", "below knee", 1]]], ["diameter", [["S3", "5 millimeters", 3]]], ["reflux", [["S3", "reflux 3 seconds", 1]]]]]}, "set_aside": [["S3", "5 millimeters 5 millimeters,", 1, "repetition", [["S3", "5 millimeters", 3]]], ["S3", "5 millimeters 5 millimeters,", 2, "repetition", [["S3", "5 millimeters", 1]]]], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c3-words2_going_back_with_value_first_reflux', **{"origin": "refute-r12/words/probe/c3.py words2_going_back_with_value_first_reflux", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "reflux of three seconds at the saphenofemoral junction", "proximal thigh six point six millimeters mid thigh five millimeters reflux two seconds reflux two seconds going back to the proximal thigh reflux two seconds"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "saphenofemoral junction", 1]]], ["reflux", [["S2", "reflux of three seconds", 1]]]], [["vein", [["S3", "proximal thigh", 1]]], ["diameter", [["S3", "six point six millimeters", 1]]], ["reflux", [["S3", "reflux two seconds", 3]]]], [["vein", [["S3", "mid thigh", 1]]], ["diameter", [["S3", "five millimeters", 1]]], ["reflux", [["S3", "reflux two seconds", 1]]]]]}, "set_aside": [["S3", "reflux two seconds reflux two seconds", 1, "repetition", [["S3", "reflux two seconds", 3]]], ["S3", "going back to the proximal thigh", 1, "repetition", [["S3", "proximal thigh", 1]]]], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c4-n1_stutter_two_places', **{"origin": "refute-r12/words/probe/c4.py n1_stutter_two_places", "template": ["general.procedure", 2], "texts": ["Arthroscopy of the left knee.", "Mild synovitis mild synovitis."], "sections": {"procedure": [[[["S1", "", 1]]]], "findings": [[[["S2", "Mild synovitis", 1]]]], "postop_diagnosis": [[[["S2", "mild synovitis.", 1]]]]}, "tables": None, "set_aside": [["S2", "Mild synovitis mild synovitis.", 1, "repetition", [["S2", "mild synovitis.", 1]]]], "never": ["UNNAMED", "NOT_GONE"]})
add('r12w-c4-n2_three_places', **{"origin": "refute-r12/words/probe/c4.py n2_three_places", "template": ["general.procedure", 2], "texts": ["Arthroscopy of the left knee.", "Grade two chondral loss grade two chondral loss."], "sections": {"procedure": [[[["S1", "", 1]]]], "findings": [[[["S2", "Grade two chondral loss", 1]]], [[["S2", "chondral loss.", 1]]]], "postop_diagnosis": [[[["S2", "grade two chondral loss.", 1]]]]}, "tables": None, "set_aside": [["S2", "Grade two chondral loss grade two chondral loss.", 1, "repetition", [["S2", "grade two chondral loss.", 1]]]], "never": ["UNNAMED", "NOT_GONE"]})
add('r12w-c4-n3_partial_overlap_two_sentences', **{"origin": "refute-r12/words/probe/c4.py n3_partial_overlap_two_sentences", "template": ["general.procedure", 2], "texts": ["Arthroscopy of the left knee.", "Medial meniscus tear tear repaired with sutures."], "sections": {"procedure": [[[["S1", "", 1]]]], "findings": [[[["S2", "Medial meniscus tear", 1]]], [[["S2", "tear repaired with sutures.", 1]]]]}, "tables": None, "set_aside": [["S2", "tear tear", 1, "repetition", [["S2", "tear", 1]]]], "never": ["UNNAMED", "NOT_GONE"]})
add('r12w-c4-n4_self_correction_kept_twice', **{"origin": "refute-r12/words/probe/c4.py n4_self_correction_kept_twice", "template": ["general.procedure", 2], "texts": ["Arthroscopy of the left knee.", "Blood loss 50, sorry, 20 milliliters."], "sections": {"procedure": [[[["S1", "", 1]]]], "ebl": [[[["S2", "Blood loss", 1], ["S2", "20 milliliters.", 1]]]], "findings": [[[["S2", "50, sorry, 20 milliliters.", 1]]]]}, "tables": None, "set_aside": [["S2", "50, sorry,", 1, "self_correction", [["S2", "20 milliliters.", 1]]]], "never": ["UNNAMED", "NOT_GONE"]})
add('r12w-c5-r1_stutter_row_asked_by_a_partial_name_return', **{"origin": "refute-r12/words/probe/c5.py r1_stutter_row_asked_by_a_partial_name_return", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "mid calf 5 millimeters, proximal thigh 6 millimeters, reflux 2 seconds reflux 2 seconds, and for the calf, reflux 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "mid calf", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 3]]]], [["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]]]}, "set_aside": [], "never": ["OTHER", "FALSE_ASK"]})
add('r12w-c5-r2_same_with_stutter_set_aside', **{"origin": "refute-r12/words/probe/c5.py r2_same_with_stutter_set_aside", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "mid calf 5 millimeters, proximal thigh 6 millimeters, reflux 2 seconds reflux 2 seconds, and for the calf, reflux 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "mid calf", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 3]]]], [["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 2]]]]]}, "set_aside": [["S2", "reflux 2 seconds", 1, "repetition", [["S2", "reflux 2 seconds,", 2]]]], "never": ["OTHER", "FALSE_ASK"]})
add('r12w-c6-l1_two_legs_alike_value_first_junctions', **{"origin": "refute-r12/words/probe/c6.py l1_two_legs_alike_value_first_junctions", "template": ["vein.duplex", 3], "texts": ["Venous duplex of both legs for reflux.", "Right leg, 7 millimeters at the junction, proximal thigh 6 millimeters, no reflux, mid thigh 5 millimeters, no reflux, left leg, 8 millimeters at the junction, proximal thigh 6 millimeters, reflux 2 seconds, mid thigh 5 millimeters, no reflux."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "junction", 1]]], ["diameter", [["S2", "7 millimeters", 1]]]], [["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "no reflux", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "no reflux", 2]]]], [["vein", [["S2", "junction", 2]]], ["diameter", [["S2", "8 millimeters", 1]]]], [["vein", [["S2", "proximal thigh", 2]]], ["diameter", [["S2", "6 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "mid thigh", 2]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "no reflux", 3]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c6-l2_two_legs_alike_name_first_control', **{"origin": "refute-r12/words/probe/c6.py l2_two_legs_alike_name_first_control", "template": ["vein.duplex", 3], "texts": ["Venous duplex of both legs for reflux.", "Right leg, junction 7 millimeters, proximal thigh 6 millimeters, no reflux, mid thigh 5 millimeters, no reflux, left leg, junction 8 millimeters, proximal thigh 6 millimeters, reflux 2 seconds, mid thigh 5 millimeters, no reflux."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "junction", 1]]], ["diameter", [["S2", "7 millimeters", 1]]]], [["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "6 millimeters", 1]]], ["reflux", [["S2", "no reflux", 1]]]], [["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "no reflux", 2]]]], [["vein", [["S2", "junction", 2]]], ["diameter", [["S2", "8 millimeters", 1]]]], [["vein", [["S2", "proximal thigh", 2]]], ["diameter", [["S2", "6 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "mid thigh", 2]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "no reflux", 3]]]]]}, "set_aside": [], "never": ["OTHER", "VIEW_OTHER", "FALSE_ASK"]})
add('r12w-c7-u1_cell_and_impression_print_the_stutter', **{"origin": "refute-r12/words/probe/c7.py u1_cell_and_impression_print_the_stutter", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "mid thigh 5 millimeters no reflux no reflux below knee 4 millimeters reflux 2 seconds", "Impression no reflux at the mid thigh."], "sections": {"study": [[[["S1", "", 1]]]], "impression": [[[["S2", "no reflux", 1], ["S3", "at the mid thigh.", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "no reflux", 1]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "4 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]]]}, "set_aside": [["S2", "no reflux no reflux", 1, "repetition", [["S2", "no reflux", 1]]]], "never": ["UNNAMED", "NOT_GONE", "OTHER"]})
add('r12w-c7-u2_set_aside_spans_two_rows_values', **{"origin": "refute-r12/words/probe/c7.py u2_set_aside_spans_two_rows_values", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "mid thigh 5 millimeters no reflux below knee 5 millimeters no reflux"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "no reflux", 1]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "no reflux", 2]]]]]}, "set_aside": [["S2", "no reflux below knee 5 millimeters", 1, "repetition", [["S2", "5 millimeters", 1]]]], "never": ["UNNAMED", "NOT_GONE", "OTHER"]})
add('sr-r11w1_v1_digits', **{"origin": "fable-check-d884/stop-rounds/probe/mycases.py r11w1_v1_digits", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Mid thigh 5 millimeters 5 millimeters, reflux 2 seconds, below knee 5 millimeters 5 millimeters, reflux 3 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "Mid thigh", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "5 millimeters", 3]]], ["reflux", [["S2", "reflux 3 seconds", 1]]]]], "perforators": []}, "set_aside": [["S2", "5 millimeters 5 millimeters,", 1, "repetition", [["S2", "5 millimeters", 3]]], ["S2", "5 millimeters 5 millimeters,", 2, "repetition", [["S2", "5 millimeters", 1]]]], "never": ["OTHER", "VIEW_OTHER", "UNNAMED", "NOT_GONE"]})
add('sr-r11w1_spoken', **{"origin": "fable-check-d884/stop-rounds/probe/mycases.py r11w1_spoken", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "great saphenous vein at the junction six point two millimeters six point two millimeters reflux two seconds proximal thigh six point two millimeters six point two millimeters no reflux"], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "great saphenous vein at the junction", 1]]], ["diameter", [["S2", "six point two millimeters", 1]]], ["reflux", [["S2", "reflux two seconds", 1]]]], [["vein", [["S2", "proximal thigh", 1]]], ["diameter", [["S2", "six point two millimeters", 3]]], ["reflux", [["S2", "no reflux", 1]]]]], "perforators": []}, "set_aside": [["S2", "six point two millimeters six point two millimeters", 1, "repetition", [["S2", "six point two millimeters", 3]]], ["S2", "six point two millimeters six point two millimeters", 2, "repetition", [["S2", "six point two millimeters", 1]]]], "never": ["OTHER", "VIEW_OTHER", "UNNAMED", "NOT_GONE"]})
add('sr-r9w2', **{"origin": "fable-check-d884/stop-rounds/probe/mycases.py r9w2", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Mid calf 5 millimeters 5 millimeters, reflux 2 seconds, below knee 5 millimeters, reflux 3 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "Mid calf", 1]]], ["diameter", [["S2", "5 millimeters", 2]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "5 millimeters", 3]]], ["reflux", [["S2", "reflux 3 seconds", 1]]]]], "perforators": []}, "set_aside": [["S2", "5 millimeters 5 millimeters,", 1, "repetition", [["S2", "5 millimeters", 3]]]], "never": ["OTHER", "VIEW_OTHER", "UNNAMED", "NOT_GONE"]})
add('sr-r10w1', **{"origin": "fable-check-d884/stop-rounds/probe/mycases.py r10w1", "template": ["vein.duplex", 3], "texts": ["Venous duplex of the right leg for reflux.", "Mid calf, below knee 5 millimeters, reflux 3 seconds, mid calf 5 millimeters 5 millimeters, reflux 2 seconds."], "sections": {"study": [[[["S1", "", 1]]]]}, "tables": {"superficial": [[["vein", [["S2", "mid calf", 2]]], ["diameter", [["S2", "5 millimeters", 3]]], ["reflux", [["S2", "reflux 2 seconds", 1]]]], [["vein", [["S2", "below knee", 1]]], ["diameter", [["S2", "5 millimeters", 1]]], ["reflux", [["S2", "reflux 3 seconds", 1]]]]], "perforators": []}, "set_aside": [["S2", "mid calf", 1, "repetition", [["S2", "mid calf", 2]]], ["S2", "5 millimeters 5 millimeters,", 1, "repetition", [["S2", "5 millimeters", 1]]]], "never": ["OTHER", "VIEW_OTHER", "UNNAMED", "NOT_GONE"]})
