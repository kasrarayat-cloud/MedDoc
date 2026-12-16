"""The note writer's system text, and the template as the plain text the writer is given (lane T, T2; SPEC 3.6 as
revision 5's DS-22 row rewrites it; V1-D-8, V1-D-21, V1-D-26).

NOTE_SYSTEM is D3 section 5.2's draft (design/readers/D3-note.md) as revision 5 rewrites it: "has already listened to
the dictation" reads "has already checked the dictation"; the settings sentence, the tidy and wording bullets and the
turned-off clause are gone (v1 has no settings, no tidy section and no wording: V1-D-2, V1-D-3); there is no organ-heading
addition (V1-D-8). SPEC 3.6's own additions stay: identifiers set aside as `identifier` (a), and a finding fact answered
once per numbered item (c). Revision 5's three sentences are added, their words kept: the fit sentence (V1-D-21), the
sedation-pointer instruction (V1-D-26 point 2) and the organ instruction (V1-D-8). Lane T adds two things, each said in
the module that pins them (tests/test_dictation_note_request.py): every sentence one run of the dictation in the order
spoken (N15, V1-D-20's "each sentence one run of his words in his order"), and every fact answered, not only the coding
ones (a v1 template lists quality facts too, and N8 flags an unanswered one as "Not checked").

Every absolute rule is scoped with its reason, because Fable 5.2 treats "never" as absolute (D3 5.2); no field asks for
reasoning. Field names and enum values are written in backticks, a physician's spoken words in double quotes.

A change to any word here is a new request (its sha256 changes) and a new NOTE_SYSTEM_VERSION; the clinical generation
path's refutation pass runs on it before merge (AGENTS.md).

**Table sections: the lead's D777 (BUILD-PLAN BP-5 to BP-8, accepted).** NOTE_SYSTEM does not change: a table
template's own template text carries its columns and the table rules, so every other template's request stays
byte-identical. The rules carry D777's partition rule: every word of a row's stretch of the dictation goes into one of
the row's cells, the physician's own naming words (such as "diameter") and joining words included, and a row sets aside
only what a sentence would - each word set aside is one the physician must decide on before he signs (V1-D-27). A cell
is one run of the dictation, as a sentence is (N15); words that name what the next rows share (a leg), said on their
own, open the first cell of the row after them, as the organ instruction says of a finding (BP-7, V1-D-8); and what was
said in a table section that is no row's values is written as that section's sentences, printed after its table (BP-6).

**Labels: the lead's D885 (1), lane B's B6j, after the owner's Fable answer D884.** Which spoken copy of words said more
than once a table value came from is part of what the writer decided when it wrote the row; code re-guessing it from the
order of words failed five refutation rounds in a row. So a table template's transcript document labels every word
(dictation.note.request.labelled_document), and its own text carries LABEL_RULES after TABLE_RULES: the writer copies the
label of each word it quotes into the source's `tags`, and the checks only check them (dictation.note.checks). NOTE_SYSTEM
and TABLE_RULES do not change, and no other template is told of labels: every other template's request stays
byte-identical.

**Bold value marks: the lead's D958 (release 4.5), after the owner's Fable answer to FOLLOWUP-1.** Cells stay whole
runs; the writer also points, for each value cell, to the run that states its finding, and for a row a leg said on its own
opens, to that leg - dictation.note.schema's `value` and `opener`, each the labels of a first and a last word - which the
checks print bold only where code finds the mark one run inside its own cell (dictation.note.checks.cell_strong). A
table template's own text carries MARK_RULES after LABEL_RULES: Fable's suggested wording, its own sentences kept word
for word, adapted only to fit the schema - where the mark is written (`value`, `first` and `last`, its labels from the
cell's own `tags`), that "point to nothing" leaves both empty, as in the first column (which names its row and so states
no finding), and the row's `opener` the same way. NOTE_SYSTEM, TABLE_RULES and LABEL_RULES do not change, and no other
template is told of marks: every other template's request stays byte-identical.

**A finding said across two cells: the lead's direction after the Dictation refutation (refute:clinical-text, MEDIUM).**
A "no" or a limiter said once for the values of TWO cells ("no dilation or reflux beyond 0.5 seconds") sits in one of
them: the other cell's part, pointed to alone, prints bold as a finding the physician did not state, and both readings
can agree on it. Code cannot see a denial in a neighbouring cell without a word list (D568), so MARK_RULES carries ONE
sentence of ours after Fable's, which keep every word: a principle, not a list - if the "no" or any other word that
changes or limits a cell's finding is in another cell, the writer points to nothing in that cell, its reason given.
"""
from __future__ import annotations

from .schema import table_sections

NOTE_SYSTEM_VERSION = 'note-system@1'

# Revision 5's sentences, kept word for word (V1-D-21; V1-D-26 point 2; V1-D-8 without its "(N15)" reference).
FIT_SENTENCE = (
    '`fits` is false when the dictation reports a procedure this template does not cover: in place of this template\'s '
    'procedure, or beside it as a second full report (that procedure\'s own extent, findings and specimens). Any lesser '
    'words about the session\'s other procedure leave `fits` true: naming it, pointing to its note (its sedation '
    'included), or its findings, actions or plan said in passing, as in an impression or a recommendation. Name in '
    '`better_template` the other template only if it covers exactly what was dictated.')
SEDATION_POINTER = (
    'A sentence saying the sedation is documented in, or is as for, the other procedure\'s note of this session gives '
    '`sedation_time` no times: it is answered `not_dictated`, never `dictated` or `not_applicable`')
ORGAN_INSTRUCTION = (
    'an organ said on its own opens the sentence of the finding after it, as one run, and is not set aside as a spoken '
    'heading')

NOTE_SYSTEM = '\n\n'.join((
    'You turn a physician\'s dictation into a draft procedure note in a template. The physician has already checked the '
    'dictation and confirmed every word of it. After you, the physician reads the draft, corrects it and signs it. The '
    'signed note is a medical record and the basis of the practice\'s bill.',

    'Use only the dictation. The template says which sections the note has and what belongs in each. Nothing else is a '
    'source.',

    'Write only what the physician said. A statement the physician did not make is a false entry in a medical record, '
    'and a bill built on it can be a false claim. So add no finding, no normal or negative statement (for example "no '
    'complications"), no number, size, unit, drug, dose, route, side, site, technique, time, count, diagnosis, '
    'impression, plan or recommendation that is not in the dictation. Do not infer one fact from another: if the '
    'physician named landmarks, the note names the landmarks.',

    'Leave a section empty when nothing in the dictation belongs in it. The physician sees an empty section as a gap '
    'and decides what to do. Do not write "not documented", "none" or a similar phrase in its place.',

    'Keep the physician\'s words. A section marked `exact` holds only pieces of the dictation, word for word. Each '
    'sentence is one run of the dictation: its pieces follow one another in the order spoken, with nothing between '
    'them but words you set aside.',

    'The note has no organ headings: ' + ORGAN_INSTRUCTION + '.',

    'Give every sentence its sources: for each piece of the dictation the sentence uses, the segment label and the '
    'exact words, copied character for character from that segment, in the order the pieces appear in your sentence. '
    'Leave `words` empty only when the sentence uses the whole segment.',

    'Account for every word of the dictation. Each word is either used by a sentence or listed in `set_aside` with its '
    'reason. The physician sees every word you set aside. Set aside only: filler words (`filler`); spoken commands '
    'such as "period", "new paragraph" or "next section" (`spoken_command`); the words of a self-correction '
    '(`self_correction`), giving in `kept_as` the words that replaced them; a repetition (`repetition`), giving in '
    '`kept_as` the copy you kept; remarks not meant for the note (`not_for_the_note`); and words that identify the '
    'patient, such as a name, a date of birth or a record number (`identifier`), because the header holds the '
    'patient\'s identity. Use `other` when none of these fits.',

    'For each fact the template lists, say whether the dictation states it. Answer `dictated` or `not_applicable` with '
    'the words that show it, or `partly` or `not_dictated` with a few plain words in `missing` saying what is missing. '
    'Answer `not_applicable` only for a fact the template gives an applies text, and only when the dictation shows that '
    'text does not hold. Answer a finding fact once for each numbered item of its section. Do not answer for the '
    'physician.',

    SEDATION_POINTER + '. The physician answers that question himself, and his sentence goes into the note as he said '
    'it.',

    'Say whether the dictation fits the chosen template. ' + FIT_SENTENCE,

    'Write for the physician\'s office. Do not mention artificial intelligence, models, software or vendors.',
))

SECTIONS_HEADER = ('Its sections, in print order. Each line: key | title | mode | required or optional | shape | what '
                   'belongs there.')
FACTS_HEADER = ('Its facts. Each line: key | scope | section | the question | applies. A `note` fact is answered once, '
                'with `item` 0; a `finding` fact once for each numbered item of its section, with `item` that item\'s '
                'number from 1. Only a fact with an applies text (not "-") may be answered `not_applicable`.')
NO_APPLIES = '-'
# A table template's own text only (D777; BUILD-PLAN 3.3): its columns, then the table rules, after its sections. Its
# rules are BUILD-PLAN 3.3's six, in this order: a table section's rows; a cell one run, in its column; D777's partition
# rule; a cell only from its own row and column; the words naming what the next rows share (BP-7); what is no row's
# values (BP-6). Each absolute is scoped with its reason, as NOTE_SYSTEM's are. A changed word is a new request of every
# table template, and the clinical generation path's refutation pass runs on it (see the module).
COLUMNS_HEADER = 'Its table columns. Each line: section key | column key | column title.'
TABLE_RULES = (
    'A section whose shape is `table` is written in `tables`, under its key: one row for each thing the physician gave '
    'values for, in the order he said them. A cell is one run of the dictation, word for word, in the order spoken, '
    'with its sources, as a sentence is; its `column` is the key of the column whose title names what its words are. '
    'Every word of a row goes into one of its cells, the words that name a value (such as "diameter") and the words '
    'that join two values included: set aside from a row only what you would set aside from a sentence, because the '
    'physician must decide on each word you set aside before he signs. Give a cell only for what the physician said '
    'for that column in that row, never from another row, a column title or what is usual: a column he said nothing '
    'for has no cell in that row. Words said once for several rows belong to the first row they open and to no other '
    'row, because a word he said once prints once. Words that name what the next rows share, such as a leg, said on '
    'their own, open the first cell of the row after them, as one run, and are not set aside as a spoken heading. '
    'What the physician said in a table section that is no row\'s values is written as that section\'s sentences in '
    '`sections` and prints after its table; so is a stretch that gives several rows\' values together, so that no '
    'row\'s values are one run of their own, because splitting it would print a word twice or out of order.')
# A table template's own text only, after TABLE_RULES (lane B's B6j, the lead's D885 (1)): the labels its transcript
# carries and how a source cites them - the lead's suggested text, its field names written in backticks as every field name
# here is, and the person named as NOTE_SYSTEM names him. Each absolute is scoped with its reason, as NOTE_SYSTEM's are. A
# changed word is a new request of every table template (pinned by its sha256, tests/test_dictation_note_request.py).
LABEL_RULES = (
    'Each word of the dictation carries a label in square brackets just before it - letters only, numbering the whole '
    'dictation in order (for example [ai]Reflux [aj]of). A label is not part of a word: never write a label in `words` '
    'or `text`, because the note prints the physician\'s words and nothing else. For every source - of a sentence, a '
    'cell, a fact or a kept copy - and every set-aside entry, `tags` lists the label of each word of `words`, in order, '
    'copied from the dictation as you copy the words. `tags` is empty only when `words` is empty for a whole segment. '
    'When the same words were said more than once, the tags are how you say which time you mean: cite the copy that '
    'belongs to this row or sentence.')


# A table template's own text only, after LABEL_RULES (the lead's D958, release 4.5): the bold value marks and the side
# emphasis - the owner's Fable answer's suggested wording for the writer (FOLLOWUP-1, option (d)), its own sentences kept
# word for word, adapted only to fit the schema (dictation.note.schema's `value` {first, last} on every cell and `opener`
# on every row: where the mark is written, what "nothing" is, and the row's opener) - and, after "If unsure, point to
# nothing", ONE sentence of ours (the Dictation refutation's refute:clinical-text, MEDIUM: a "no" or limiter said once for
# two cells' values; see the module), a principle with its reason. Its field names in backticks and the physician's
# spoken "no" in double quotes, as every one here is. A changed word is a new request of every table template (pinned by
# its sha256, tests/test_dictation_note_request.py), and the clinical generation path's refutation runs on it.
MARK_RULES = (
    'Keep every cell as now. For each value cell, also point to the part that states the finding: the number with its '
    'unit, or the "no" with what it denies, together with any word that changes or limits it. It must be one unbroken '
    'run inside the cell. Point to it in the cell\'s `value`: `first` and `last` are the labels of its first and last '
    'words, copied from that cell\'s own `tags`. If unsure, point to nothing: leave both empty, as in each cell of a '
    'table\'s first column, which names its row. If the "no" or any other word that changes or limits a cell\'s finding '
    'is in another cell, point to nothing in that cell too, because its part without that word would state a finding the '
    'physician did not make. A row\'s `opener` points the same way to the words that name what the '
    'next rows share, such as a leg, said on their own, that open its first cell, and is empty in a row that opens with '
    'none.')


def template_text(template, others) -> str:
    """The template as the plain text the note writer is given (SPEC 3.6 input 2; D3 5.3), generated from the
    template's record: its title, id, version and printed title; each section; for a template with a table section
    only, its columns (COLUMNS_HEADER, one line per column: section key | column key | column title, the tables in
    print order), TABLE_RULES, LABEL_RULES (lane B's B6j) and MARK_RULES (the lead's D958); each fact; then the other enabled templates (id, title, printed title). The record's
    text cannot hold the field separator, a line break or a control character (dictation.library's validator), so no
    field can forge another. Nothing typed, no speaking cue, no label, no reason line and no Dictate-screen line is
    sent: the writer needs none of them. A template without a table is given exactly the text it always was."""
    lines = [f'The chosen template: {template.title} (id {template.id}, version {template.version}), printed as '
             f'"{template.print_title}".', '', SECTIONS_HEADER]
    for section in template.sections:
        lines.append(' | '.join((section.key, section.title, section.mode,
                                 'required' if section.required else 'optional', section.shape, section.instruct)))
    tables = table_sections(template)
    if tables:
        lines += ['', COLUMNS_HEADER]
        lines += [' | '.join((section.key, column.key, column.title)) for section in tables
                  for column in section.table_columns]
        lines += ['', TABLE_RULES, '', LABEL_RULES, '', MARK_RULES]
    lines += ['', FACTS_HEADER]
    for fact in template.facts:
        lines.append(' | '.join((fact.key, fact.scope, fact.section, fact.ask, fact.applies or NO_APPLIES)))
    lines.append('')
    if others:
        lines.append('The other template: ' if len(others) == 1 else 'The other templates:')
        entries = [f'{other.id} | {other.title} | printed as "{other.print_title}"' for other in others]
        if len(others) == 1:
            lines[-1] += entries[0]
        else:
            lines += entries
    else:
        lines.append('The other templates: none.')
    return '\n'.join(lines)
