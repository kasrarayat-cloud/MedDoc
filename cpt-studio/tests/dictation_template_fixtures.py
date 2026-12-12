"""Replayed synthetic dictations for D562's templates (templates/TEMPLATES.md): one per template, each a confirmed
transcript and a hand-written note writer's answer in the answer schema's shape, for free replay (no AI call ever).
Named so the suite tool, which runs tests/test_*.py, never runs it as a module.

Each fixture is written as segments - one sentence of the doctor's each, placed in one section - and the facts it
answers: `dictated` or `not_applicable` with the segment whose words show it (always a segment of the fact's own section,
or of the item a finding fact names, as N8 asks), and every other fact `not_dictated`, an open flag the doctor answers at
review. A leading "Um," or "Uh," is set aside as a filler, and a segment placed in no section is set aside as the
patient's identity, so every walk meets the "Not in the note" list. The answer's sentences cite whole segments (less a
filler), so each sentence is one run of the dictation (N15) and every word is claimed once (N6).

A fixture names the practice category it is dictated in: a specialty's template in its own category, each general one in
a different category (the general set is offered to every category). Synthetic only: no patient, no real name, no real
record number.

A template with table sections (format @4: vein.duplex@3, lane B's B1) is answered as the writer answers one
(BUILD-PLAN 3.3, the lead's D777): a segment placed in a table section with its cells - (column, words) pairs that
partition its words in order, every word in one cell (BP-5) - is one row of that table, each cell citing its own words;
a segment placed there without cells is a sentence of the section that is no row's values (BP-6); and the answer holds
`tables`, one entry for every table of the template, a table nobody dictated holding no row.

RETIRED holds the fixture of each template version a later version replaced, exactly as it stood while it was offered
(vein.duplex@2, release 4.2's, which vein.duplex@3's tables replaced): a draft written in it before the change is still
read, composed, checked and signed in it, and the identity pins measure it there (without_tables).
"""
from __future__ import annotations

from dictation import library
from dictation.note.replay_answers import FixedDictation

FILLERS = ('Um,', 'Uh,')
IDENTITY = None  # the section of a segment set aside as the patient's identity
NOT_SAID = 'Not said in this dictation.'
TABLE = 'table'


def _source(segment, words):
    return {'segment': segment, 'words': words}


def _row(template_id, label, words, cells):
    """A table row of the segment labelled ``label``: one cell a (column, words) pair, each citing its own words; the
    cells' words, joined by one space in order, are exactly the segment's ``words`` (every word in one cell, BP-5)."""
    if not cells or ' '.join(part for _, part in cells) != words:
        raise ValueError(f'{template_id}: the cells of {label} are not its words, each once, in order')
    return {'cells': [{'column': column, 'text': part, 'sources': [_source(label, part)]} for column, part in cells]}


def build(template_id, category, segments, facts, *, version=1, fits=True):
    """A FixedDictation of ``template_id`` dictated in ``category``. ``segments``: (tag, section key or IDENTITY,
    text), in dictation order - or (tag, table section key, text, cells) for a row of a table (see the module).
    ``facts``: {fact key: (status, tag)} for a note fact, {fact key: {item number: (status, tag)}} for a finding fact; a
    fact not named is answered not_dictated."""
    template = library.load(template_id, version)
    texts, labels, words_of, section_of = [], {}, {}, {}
    sections, set_aside, rows = {}, [], {}
    for index, (tag, section, text, *cells) in enumerate(segments, 1):
        label = f'S{index}'
        texts.append(text)
        labels[tag] = label
        if section is IDENTITY:
            set_aside.append({'segment': label, 'words': text, 'why': 'identifier', 'kept_as': []})
            continue
        shape = template.section(section).shape  # KeyError: a fixture placing words in a section the template lacks
        if cells and shape != TABLE:
            raise ValueError(f'{template_id}: {tag} gives cells in {section}, which is no table')
        first, _, rest = text.partition(' ')
        if first in FILLERS:
            set_aside.append({'segment': label, 'words': first, 'why': 'filler', 'kept_as': []})
            words, source = rest, _source(label, rest)
        else:
            words, source = text, _source(label, '')
        words_of[tag] = source['words']
        if cells:  # a row of its table: its cells partition its words
            rows.setdefault(section, []).append(_row(template_id, label, words, cells[0]))
            section_of[tag] = (section, 0)
            continue
        sentence = {'text': words, 'sources': [source]}
        if shape == 'numbered':
            sections.setdefault(section, []).append({'sentences': [sentence]})
            section_of[tag] = (section, len(sections[section]))
        else:
            sections.setdefault(section, [{'sentences': []}])[0]['sentences'].append(sentence)
            section_of[tag] = (section, 0)
    answers = []
    for fact in template.facts:
        given = facts.get(fact.key)
        items = [0] if fact.scope == 'note' else list(range(1, len(sections.get(fact.section, ())) + 1))
        for item in items:
            spec = given.get(item) if isinstance(given, dict) else given
            if spec is None:
                answers.append({'fact': fact.key, 'item': item, 'status': 'not_dictated', 'sources': [],
                                'missing': NOT_SAID})
                continue
            status, tag = spec
            if status == 'not_applicable' and not fact.applies:
                raise ValueError(f'{template_id}: {fact.key} has no applies text, so it is never not_applicable')
            where = section_of[tag] if fact.scope == 'finding' else (section_of[tag][0], 0)
            if status == 'dictated' and where != (fact.section, item):
                raise ValueError(f'{template_id}: {fact.key} cites {tag}, outside its own section or item')
            answers.append({'fact': fact.key, 'item': item, 'status': status,
                            'sources': [_source(labels[tag], words_of[tag])], 'missing': ''})
    unknown = set(facts) - {fact.key for fact in template.facts}
    if unknown:
        raise ValueError(f'{template_id}: facts the template does not have: {sorted(unknown)}')
    answer = {'template_fit': {'fits': fits, 'better_template': '', 'why': ''},
              'sections': [{'section': section.key, 'items': sections[section.key]}
                           for section in template.sections if section.key in sections],
              'facts': answers, 'set_aside': set_aside}
    tables = [section.key for section in template.sections if section.shape == TABLE]
    if tables:  # a table template's answer holds every one of its tables, in print order (dictation.note.schema)
        answer['tables'] = {key: {'rows': rows.get(key, [])} for key in tables}
        # lane B's B6j (the lead's D885 (1)): a table template's writer answers LABELLED - each source and set-aside entry
        # the labels of the words it cites (tests/dictation_table_support.tag)
        from tests.dictation_table_support import tag
        answer = tag(answer, texts)
    return FixedDictation(template=(template_id, version), segments=tuple(texts), answer=answer, category=category)


def D(tag):
    return ('dictated', tag)


def NA(tag):
    return ('not_applicable', tag)


def has_table(fixed) -> bool:
    """Whether the fixture's template has a table section (its answer is stored as note-answer@3: labelled, B6j)."""
    return any(section.shape == TABLE for section in library.load(*fixed.template).sections)


FIXTURES = {}
RETIRED = {}  # template id: the fixture of the version a table version replaced, as it stood while offered


VERSION = 2  # every template is offered at its version 2 (format @3: the offline review's questions; repair 2) ...
VERSIONS = {'vein.duplex': 3}  # ... but vein.duplex at 3, its tables (format @4; lane B's B1, BUILD-PLAN 3.2, T9)


def fixture(template_id, category, segments, facts):
    FIXTURES[template_id] = build(template_id, category, segments, facts,
                                  version=VERSIONS.get(template_id, VERSION))


def retired(template_id, category, segments, facts, version):
    RETIRED[template_id] = build(template_id, category, segments, facts, version=version)


def without_tables():
    """(name, FixedDictation) of every hand-written answer the identity pins measure as at release 4.2: the walk's
    three (replay_answers.FIXED), each D562 fixture of a template without a table, and in place of a table template's
    fixture (whose request, answer and note are new) the retired version's it replaced, as 4.2 offered it (RETIRED)."""
    from dictation.note import replay_answers
    yield from replay_answers.FIXED.items()
    for name, fixed in FIXTURES.items():
        if not has_table(fixed):
            yield name, fixed
        elif name in RETIRED:
            yield name, RETIRED[name]


# --- the general set, each in another category -----------------------------------------------------------------------
fixture('general.consultation', 'neurosurgery', [
    ('reason', 'reason', 'The primary care doctor asked me to see the patient for headaches and asked whether imaging '
                         'is needed.'),
    ('hpi', 'hpi', 'Um, the headaches began three months ago, are worse in the morning, and there is no vomiting.'),
    ('exam', 'exam', 'Blood pressure one thirty over eighty and the neurological examination is normal.'),
    ('data', 'data', 'I reviewed the outside head CT from last month, which shows no mass.'),
    ('assessment', 'assessment', 'Tension type headache, new to me.'),
    ('plan', 'plan', 'Start amitriptyline ten milligrams at night.'),
    ('copy', 'copy_to', 'A copy of my opinion goes back to the primary care doctor.'),
], {'visit_type': D('reason'), 'requester': D('reason'), 'report_back': D('copy'), 'problems': D('assessment'),
    'data_reviewed': D('data'), 'risk': D('plan')})

fixture('general.follow_up', 'vascular-surgery-vein', [
    ('reason', 'reason', 'Established patient seen for follow up of leg swelling.'),
    ('interval', 'interval', 'Uh, since the last visit the swelling is better with stockings.'),
    ('exam', 'exam', 'There is trace edema at both ankles.'),
    ('id', IDENTITY, 'His chart number is four four two.'),
    ('assessment', 'assessment', 'Chronic venous insufficiency, improving.'),
    ('plan', 'plan', 'Continue compression stockings.'),
], {'patient_status': D('reason'), 'problems': D('assessment'), 'risk': D('plan')})

fixture('general.procedure', 'bariatrics-weight-loss', [
    ('procedure', 'procedure', 'Procedure was an excision of a two centimeter lipoma of the left upper back.'),
    ('indication', 'indication', 'Indication is a growing painful lump.'),
    ('consent', 'consent', 'Informed consent was obtained.'),
    ('time_out', 'consent', 'A time out was done before the incision.'),
    ('anesthesia', 'anesthesia', 'Um, local anesthesia with one percent lidocaine five milliliters, given by me, '
                                 'with no sedation.'),
    ('technique', 'technique', 'An elliptical incision was made, the lipoma was removed whole, and the skin was '
                               'closed with nylon sutures.'),
    ('findings', 'findings', 'A two centimeter encapsulated fatty mass.'),
    ('specimens', 'specimens', 'The mass was sent to pathology.'),
    ('complications', 'complications', 'There were no complications.'),
    # the post-procedure diagnosis and the blood loss not dictated: two required sections the doctor answers at review
], {'side': D('procedure'), 'sedation_by': D('anesthesia'), 'sedation_time': NA('anesthesia'),
    'consent': D('consent'), 'time_out': D('time_out')})

fixture('general.postoperative', 'orthopedic-surgery', [
    ('operation', 'operation', 'Seen after a right carpal tunnel release on November second, done by me.'),
    ('interval', 'interval', 'Um, the numbness at night has gone and the pain is mild.'),
    ('exam', 'exam', 'The incision is healing with no redness.'),
    ('assessment', 'assessment', 'Recovering as expected.'),
    # no plan dictated: its required section is a gap the doctor answers at review
], {'wound': D('exam'), 'pathology': NA('operation')})

fixture('general.letter', 'gastroenterology', [
    ('purpose', 'purpose', 'This letter is to the referring cardiologist with the results of the stress test he asked '
                           'about.'),
    ('summary', 'summary', 'Um, the stress test on November twentieth was done on the treadmill.'),
    ('results', 'results', 'It showed no sign of reduced blood flow to the heart.'),
    ('recommendations', 'recommendations', 'Continue the current medicines and see me in one year.'),
], {'subject': D('purpose')})  # the next step left open: the doctor answers it at review

# --- neurosurgery ----------------------------------------------------------------------------------------------------
fixture('neuro.lumbar_spine', 'neurosurgery', [
    ('preop', 'preop_diagnosis', 'Preoperative diagnosis is lumbar stenosis with spondylolisthesis at L4-L5.'),
    ('postop', 'postop_diagnosis', 'Postoperative diagnosis is the same.'),
    ('procedure', 'procedure', 'Procedure was a first time L4-L5 laminectomy on both sides and a posterior '
                               'transforaminal interbody fusion with pedicle screws from L4 to L5, one interbody cage '
                               'and local autograft.'),
    ('anesthesia', 'anesthesia', 'General anesthesia was given by the anesthesia team.'),
    ('indications', 'indications', 'Leg pain and claudication for one year despite therapy and injections.'),
    ('technique', 'technique', 'Uh, the patient was prone, the level was confirmed with fluoroscopy and no navigation '
                               'was used.'),
    ('findings', 'findings', 'There was severe stenosis at L4-L5.'),
    ('implants', 'implants', 'Pedicle screws and rods at L4 and L5 and one interbody cage at L4-L5.'),
    ('specimens', 'specimens', 'There were no specimens.'),
    ('ebl', 'ebl', 'Estimated blood loss two hundred milliliters.'),
    ('complications', 'complications', 'No complications and no dural tear.'),
], {'levels': D('procedure'), 'side': D('procedure'), 'approach': D('procedure'), 'decompression': D('procedure'),
    'fusion': D('procedure'), 'revision': D('procedure'), 'instrumentation': D('procedure'),
    'instrumentation_span': D('procedure'), 'interbody_device': D('procedure'),
    'interbody_interspaces': D('procedure'), 'graft': D('procedure'), 'level_confirmation': D('technique'),
    'navigation': D('technique')})

fixture('neuro.acdf', 'neurosurgery', [
    ('preop', 'preop_diagnosis', 'Preoperative diagnosis is cervical radiculopathy at C5-C6.'),
    ('postop', 'postop_diagnosis', 'Postoperative diagnosis is the same.'),
    ('procedure', 'procedure', 'Procedure was an anterior cervical discectomy and fusion at C5-C6 with an allograft '
                               'spacer and an anterior plate from C5 to C6.'),
    ('anesthesia', 'anesthesia', 'General anesthesia by the anesthesia team.'),
    ('indications', 'indications', 'Right arm pain for six months despite therapy.'),
    ('technique', 'technique', 'Um, a right sided approach was used and the level was confirmed with fluoroscopy.'),
    ('findings', 'findings', 'A large disc osteophyte complex compressing the right C6 root.'),
    ('implants', 'implants', 'One allograft spacer at C5-C6 and an anterior plate from C5 to C6.'),
    ('specimens', 'specimens', 'No specimens.'),
    ('ebl', 'ebl', 'Estimated blood loss twenty milliliters.'),
    ('complications', 'complications', 'There were no complications.'),
], {'levels': D('procedure'), 'approach_side': D('technique'), 'interbody_device': D('procedure'),
    'interbody_interspaces': D('procedure'), 'plate': D('procedure'), 'graft': D('procedure'),
    'level_confirmation': D('technique')})

fixture('neuro.cranial', 'neurosurgery', [
    ('preop', 'preop_diagnosis', 'Preoperative diagnosis is a left frontal mass.'),
    ('postop', 'postop_diagnosis', 'Postoperative diagnosis is a left frontal meningioma.'),
    ('procedure', 'procedure', 'Procedure was a left frontal craniotomy for resection of the mass.'),
    ('anesthesia', 'anesthesia', 'General anesthesia by the anesthesia team.'),
    ('indications', 'indications', 'Uh, a growing mass with seizures.'),
    ('technique', 'technique', 'Pins were placed, computer navigation was used, and the bone flap was replaced with '
                               'plates.'),
    ('findings', 'findings', 'A firm extra axial tumor, removed entirely.'),
    ('specimens', 'specimens', 'The tumor was sent to pathology and the frozen section showed meningioma.'),
    ('ebl', 'ebl', 'Estimated blood loss three hundred milliliters.'),
    ('complications', 'complications', 'There were no complications.'),
], {'region': D('procedure'), 'side': D('procedure'), 'approach': D('procedure'), 'navigation': D('technique'),
    'bone_flap': D('technique'), 'resection_extent': D('findings'), 'frozen_section': D('specimens')})

fixture('neuro.office_visit', 'neurosurgery', [
    ('reason', 'reason', 'New patient seen for low back and left leg pain.'),
    ('hpi', 'hpi', 'Um, the pain goes down the left leg to the foot for two months, with no bladder or bowel change, '
                   'no saddle numbness and no worsening weakness.'),
    ('exam', 'exam', 'Strength is five out of five in both legs, sensation is decreased over the left foot, and the '
                     'reflexes are symmetric.'),
    ('imaging', 'imaging', 'I reviewed the MRI images myself, which show an L5-S1 disc herniation on the left.'),
    ('assessment', 'assessment', 'Left S1 radiculopathy from a disc herniation.'),
    ('plan', 'plan', 'Physical therapy and an epidural injection referral.'),
], {'visit_type': D('reason'), 'requester': NA('reason'), 'warning_symptoms': D('hpi'), 'warning_saddle': D('hpi'),
    'warning_weakness': D('hpi'),
    'imaging_reviewed': D('imaging'), 'report_back': NA('reason'), 'problems': D('assessment'), 'risk': D('plan')})

# --- orthopedic surgery ----------------------------------------------------------------------------------------------
fixture('ortho.arthroscopy', 'orthopedic-surgery', [
    ('preop', 'preop_diagnosis', 'Preoperative diagnosis is a right knee medial meniscus tear.'),
    ('postop', 'postop_diagnosis', 'Postoperative diagnosis is the same.'),
    ('procedure', 'procedure', 'Procedure was a right knee arthroscopy with partial medial meniscectomy, medial '
                               'compartment only.'),
    ('anesthesia', 'anesthesia', 'General anesthesia by the anesthesia team.'),
    ('indications', 'indications', 'Medial knee pain and locking for four months.'),
    ('technique', 'technique', 'Um, standard portals were used without a tourniquet.'),
    ('finding_one', 'findings', 'Medial meniscus, a posterior horn tear, trimmed with a shaver.'),
    ('finding_two', 'findings', 'Medial femoral condyle, a grade two cartilage lesion of one centimeter, left alone.'),
    ('specimens', 'specimens', 'No specimens.'),
    ('ebl', 'ebl', 'Minimal blood loss.'),
    ('complications', 'complications', 'No complications.'),
], {'joint': D('procedure'), 'side': D('procedure'), 'compartments': D('procedure'), 'repair': NA('procedure'),
    'tourniquet': NA('technique'), 'finding_treatment': {1: D('finding_one'), 2: NA('finding_two')},
    'cartilage_grade': {1: NA('finding_one'), 2: D('finding_two')}})

fixture('ortho.arthroplasty', 'orthopedic-surgery', [
    ('preop', 'preop_diagnosis', 'Preoperative diagnosis is osteoarthritis of the left knee.'),
    ('postop', 'postop_diagnosis', 'Postoperative diagnosis is the same.'),
    ('procedure', 'procedure', 'Procedure was a first time left total knee replacement.'),
    ('anesthesia', 'anesthesia', 'Spinal anesthesia with an adductor canal block by the anesthesia team.'),
    ('indications', 'indications', 'Uh, knee pain limiting walking despite injections.'),
    ('technique', 'technique', 'A medial parapatellar approach was used with a tourniquet at two fifty for '
                               'seventy minutes.'),
    ('findings', 'findings', 'Bone on bone wear of the medial compartment.'),
    ('implants', 'implants', 'Cemented femoral, tibial and patellar components, size five, from the synthetic maker.'),
    ('specimens', 'specimens', 'No specimens.'),
    ('ebl', 'ebl', 'Estimated blood loss one hundred milliliters.'),
    ('complications', 'complications', 'No complications.'),
    ('disposition', 'disposition', 'To recovery in stable condition with aspirin twice a day to prevent clots.'),
], {'joint': D('procedure'), 'side': D('procedure'), 'conversion_revision': NA('procedure'),
    'revised_components': NA('procedure'),
    'approach': D('technique'), 'fixation': D('implants'), 'tourniquet': D('technique'),
    'clot_prevention': D('disposition')})

fixture('ortho.fracture_fixation', 'orthopedic-surgery', [
    ('preop', 'preop_diagnosis', 'Preoperative diagnosis is a closed displaced fracture of the right distal radius.'),
    ('postop', 'postop_diagnosis', 'Postoperative diagnosis is the same.'),
    ('procedure', 'procedure', 'Procedure was open reduction and internal fixation of the right distal radius.'),
    ('anesthesia', 'anesthesia', 'General anesthesia by the anesthesia team.'),
    ('indications', 'indications', 'Um, a displaced fracture after a fall.'),
    ('technique', 'technique', 'A volar approach was used and the fracture was reduced open under fluoroscopy.'),
    ('findings', 'findings', 'An intra articular fracture with dorsal comminution.'),
    ('implants', 'implants', 'A volar locking plate and screws were placed.'),
    ('specimens', 'specimens', 'No specimens.'),
    ('ebl', 'ebl', 'Estimated blood loss twenty milliliters.'),
    ('complications', 'complications', 'No complications.'),
    ('disposition', 'disposition', 'The hand was warm and pink with intact sensation after the operation.'),
], {'open_grade': NA('preop'), 'treatment': D('procedure'), 'fixation': D('implants'), 'debridement': NA('preop'),
    'neurovascular': D('disposition')})

fixture('ortho.joint_injection', 'orthopedic-surgery', [
    ('procedure', 'procedure', 'Procedure was an injection of the left knee.'),
    ('indication', 'indication', 'Indication is knee osteoarthritis.'),
    ('consent', 'consent', 'Consent was obtained.'),
    ('time_out', 'consent', 'A time out was done.'),
    ('technique', 'technique', 'Um, a lateral approach was used with ultrasound guidance and the image was saved.'),
    ('medication', 'technique', 'Forty milligrams of triamcinolone with four milliliters of lidocaine were injected.'),
    ('complications', 'complications', 'No complications.'),
], {'joint': D('procedure'), 'side': D('procedure'), 'guidance': D('technique'), 'drugs': D('medication'),
    'aspirate': NA('procedure'), 'aspirate_look': NA('procedure'),
    'aspirate_tests': NA('procedure'), 'consent': D('consent'), 'time_out': D('time_out')})

fixture('ortho.office_visit', 'orthopedic-surgery', [
    ('reason', 'reason', 'New patient with right shoulder pain.'),
    ('hpi', 'hpi', 'Uh, the pain began after lifting a box at home a month ago.'),
    ('exam', 'exam', 'Right shoulder forward flexion to one hundred sixty degrees, stable, strength four out of five '
                     'in external rotation, and the hand is warm with normal sensation.'),
    ('imaging', 'imaging', 'I reviewed the shoulder X-rays myself and they show no fracture.'),
    ('assessment', 'assessment', 'Right rotator cuff strain.'),
    ('plan', 'plan', 'Physical therapy and naproxen.'),
], {'visit_type': D('reason'), 'requester': NA('reason'), 'injury': D('hpi'), 'injury_date': D('hpi'),
    'imaging_reviewed': D('imaging'), 'report_back': NA('reason'), 'problems': D('assessment'), 'risk': D('plan')})

# --- vascular surgery (vein) -----------------------------------------------------------------------------------------
fixture('vein.consultation', 'vascular-surgery-vein', [
    ('reason', 'reason', 'New patient seen at the request of the primary care doctor for right leg varicose veins.'),
    ('hpi', 'hpi', 'Um, aching and heaviness of the right leg for two years, worse at the end of the day.'),
    ('history', 'venous_history', 'No history of blood clots.'),
    ('conservative', 'conservative', 'Twenty to thirty compression stockings for three months without relief.'),
    ('exam', 'exam', 'Varicose veins of the right medial calf with ankle swelling.'),
    ('class', 'classification', 'CEAP class three on the right.'),
    ('duplex', 'duplex', 'I reviewed the duplex, which shows great saphenous reflux on the right.'),
    ('assessment', 'assessment', 'Symptomatic right great saphenous reflux.'),
    ('plan', 'plan', 'Plan radiofrequency ablation of the right great saphenous vein.'),
], {'visit_type': D('reason'), 'requester': D('reason'), 'symptoms_by_leg': D('hpi'), 'ceap': D('class'),
    'compression_trial': D('conservative'), 'duplex_reviewed': D('duplex'), 'problems': D('assessment'),
    'risk': D('plan')})

# vein.duplex at 3 (format @4): Superficial veins and Perforator veins are tables, each row said in the order its cue
# asks - the vein and segment, its diameter, its reflux - and every word of a row in one of its cells (BP-5); Deep
# veins stays paragraphs (BP-12)
fixture('vein.duplex', 'vascular-surgery-vein', [
    ('study', 'study', 'Complete venous duplex of both legs for reflux.'),
    ('indication', 'indication', 'Indication is leg aching and varicose veins.'),
    ('technique', 'technique', 'Um, the patient was standing and reflux was tested with manual compression.'),
    ('deep', 'deep', 'The deep veins are patent and compressible with no clot and no reflux.'),
    ('junction', 'superficial', 'Right great saphenous vein at the junction six millimeters with reflux of two '
                                'seconds.',
     [('vein', 'Right great saphenous vein at the junction'), ('diameter', 'six millimeters'),
      ('reflux', 'with reflux of two seconds.')]),
    ('thigh', 'superficial', 'Mid thigh five millimeters with no reflux.',
     [('vein', 'Mid thigh'), ('diameter', 'five millimeters'), ('reflux', 'with no reflux.')]),
    ('perforator', 'perforators', 'Perforator at the right mid calf three millimeters with reflux of one second.',
     [('perforator', 'Perforator at the right mid calf'), ('diameter', 'three millimeters'),
      ('reflux', 'with reflux of one second.')]),
    ('impression', 'impression', 'Right great saphenous vein reflux.'),
], {'legs': D('study'), 'extent': D('study'), 'reflux_position': D('technique'), 'reflux_times': D('junction'),
    'diameters': D('junction')})  # who was told of a clot left open: the doctor answers it at review

# vein.duplex@2, release 4.2's fixture byte for byte: the version its tables replaced (RETIRED; see the module)
retired('vein.duplex', 'vascular-surgery-vein', [
    ('study', 'study', 'Complete venous duplex of both legs for reflux.'),
    ('indication', 'indication', 'Indication is leg aching and varicose veins.'),
    ('technique', 'technique', 'Um, the patient was standing and reflux was tested with manual compression.'),
    ('deep', 'deep', 'The deep veins are patent and compressible with no clot and no reflux.'),
    ('superficial', 'superficial', 'The right great saphenous vein is six millimeters at the thigh with reflux of two '
                                   'seconds.'),
    ('impression', 'impression', 'Right great saphenous vein reflux.'),
], {'legs': D('study'), 'extent': D('study'), 'reflux_position': D('technique'), 'reflux_times': D('superficial'),
    'diameters': D('superficial')}, version=2)  # who was told of a clot left open: the doctor answers it at review

fixture('vein.thermal_ablation', 'vascular-surgery-vein', [
    ('procedure', 'procedure', 'Procedure was radiofrequency ablation of the right great saphenous vein, the only '
                               'vein treated in that leg today.'),
    ('indication', 'indication', 'Indication is symptomatic reflux after a failed trial of stockings.'),
    ('anesthesia', 'anesthesia', 'Tumescent anesthesia was given by me with no sedation.'),
    ('technique', 'technique', 'Uh, the vein was entered at the knee under ultrasound, the tip was placed two '
                               'centimeters from the junction, and forty centimeters were treated in seven cycles.'),
    ('findings', 'findings', 'The deep vein junction was checked with ultrasound after the ablation and was clear.'),
    ('complications', 'complications', 'No complications.'),
], {'vein': D('procedure'), 'leg': D('procedure'), 'other_vein': D('procedure'), 'device': D('procedure'),
    'tip_position': D('technique'), 'length': D('technique'), 'sedation_by': D('anesthesia'),
    'sedation_time': NA('anesthesia'), 'deep_vein_check': D('findings')})

fixture('vein.nonthermal_ablation', 'vascular-surgery-vein', [
    ('procedure', 'procedure', 'Procedure was cyanoacrylate adhesive closure of the left small saphenous vein, the '
                               'only vein treated in that leg today.'),
    ('indication', 'indication', 'Indication is symptomatic small saphenous reflux.'),
    ('anesthesia', 'anesthesia', 'Local anesthesia given by me, no sedation.'),
    ('technique', 'technique', 'Um, the catheter tip was placed five centimeters from the junction under ultrasound '
                               'and one point two milliliters of adhesive were delivered.'),
    ('complications', 'complications', 'No complications.'),
], {'vein': D('procedure'), 'leg': D('procedure'), 'other_vein': D('procedure'), 'method': D('procedure'),
    'agent_amount': D('technique'), 'tip_position': D('technique'), 'sedation_by': D('anesthesia'),
    'sedation_time': NA('anesthesia')})

fixture('vein.sclerotherapy', 'vascular-surgery-vein', [
    ('procedure', 'procedure', 'Procedure was sclerotherapy of several reticular veins of the right leg only.'),
    ('indication', 'indication', 'Indication is aching over the veins, not cosmetic.'),
    ('technique', 'technique', 'Uh, polidocanol half a percent liquid, four milliliters in total, in twelve '
                               'injections.'),
    ('complications', 'complications', 'No complications.'),
], {'legs': D('procedure'), 'veins_per_leg': D('procedure'), 'sclerosant_form': D('technique'),
    'sclerosant_state': D('technique')})

fixture('vein.phlebectomy', 'vascular-surgery-vein', [
    ('procedure', 'procedure', 'Procedure was ambulatory phlebectomy of the right leg.'),
    ('indication', 'indication', 'Indication is painful varicose tributaries after ablation.'),
    ('anesthesia', 'anesthesia', 'Tumescent anesthesia by me with no sedation.'),
    ('technique', 'technique', 'Um, the veins were marked standing and removed through fourteen stab incisions in '
                               'the right leg.'),
    ('complications', 'complications', 'No complications.'),
], {'leg': D('procedure'), 'incisions': D('technique'), 'sedation_by': D('anesthesia'),
    'sedation_time': NA('anesthesia')})

# --- bariatrics (weight loss) ----------------------------------------------------------------------------------------
fixture('bariatric.weight_management', 'bariatrics-weight-loss', [
    ('reason', 'reason', 'Established patient seen for weight management.'),
    ('history', 'weight_history', 'Um, weight has risen for ten years, and diets and phentermine helped only for a '
                                  'while.'),
    ('conditions', 'comorbidities', 'Type two diabetes on metformin and sleep apnea on CPAP.'),
    ('exam', 'exam', 'Height five feet six inches, weight two hundred forty pounds, BMI thirty eight point seven.'),
    ('assessment', 'assessment', 'Class two obesity with diabetes and sleep apnea.'),
    ('plan', 'plan', 'Start semaglutide and refer to the bariatric surgery program.'),
    ('counseling', 'counseling', 'Behavioral counseling on diet and activity for twenty minutes.'),
], {'visit_type': D('reason'), 'requester': NA('reason'), 'bmi': D('exam'), 'conditions': D('conditions'),
    'weight_medicine': D('plan'), 'counseling_time': D('counseling'), 'problems': D('assessment')})

fixture('bariatric.endoscopic_sleeve', 'bariatrics-weight-loss', [
    ('procedure', 'procedure', 'Procedure was an endoscopic sleeve gastroplasty.'),
    ('indication', 'indication', 'BMI thirty six with fatty liver, after failed diets.'),
    ('anesthesia', 'anesthesia', 'General anesthesia with intubation by the anesthesia team.'),
    ('technique', 'technique', 'Uh, the suturing device placed six sutures in a U pattern from the incisura to the '
                               'upper body, sparing the fundus.'),
    ('finding', 'findings', 'A normal stomach before the sleeve.'),
    ('complications', 'complications', 'No complications.'),
    ('recommendations', 'recommendations', 'Clear liquids for one week and acid suppression.'),
], {'bmi': D('indication'), 'sutures': D('technique'), 'extent': D('technique')})

fixture('bariatric.sleeve_gastrectomy', 'bariatrics-weight-loss', [
    ('preop', 'preop_diagnosis', 'Preoperative diagnosis is morbid obesity with BMI forty two and diabetes.'),
    ('postop', 'postop_diagnosis', 'Postoperative diagnosis is the same.'),
    ('procedure', 'procedure', 'Procedure was a laparoscopic sleeve gastrectomy, not converted to open.'),
    ('anesthesia', 'anesthesia', 'General anesthesia by the anesthesia team.'),
    ('indications', 'indications', 'Um, BMI forty two with diabetes after a supervised program.'),
    ('technique', 'technique', 'A thirty six French bougie was used, stapling began five centimeters from the pylorus, '
                               'the staple line was reinforced, and the air leak test was negative.'),
    ('findings', 'findings', 'A large fatty liver and no hiatal hernia.'),
    ('specimens', 'specimens', 'The gastric specimen was sent to pathology.'),
    ('ebl', 'ebl', 'Estimated blood loss twenty milliliters.'),
    ('complications', 'complications', 'No complications.'),
], {'approach': D('procedure'), 'conversion': D('procedure'), 'bougie': D('technique'),
    'pylorus_distance': D('technique'), 'staple_line': D('technique'), 'leak_test': D('technique'),
    'leak_result': D('technique'), 'hiatal_hernia': NA('findings')})

fixture('bariatric.gastric_bypass', 'bariatrics-weight-loss', [
    ('preop', 'preop_diagnosis', 'Preoperative diagnosis is morbid obesity with BMI forty five and reflux.'),
    ('postop', 'postop_diagnosis', 'Postoperative diagnosis is the same.'),
    ('procedure', 'procedure', 'Procedure was a laparoscopic Roux en Y gastric bypass.'),
    ('anesthesia', 'anesthesia', 'General anesthesia by the anesthesia team.'),
    ('indications', 'indications', 'BMI forty five with reflux after a supervised program.'),
    ('technique', 'technique', 'Uh, a thirty milliliter pouch, a one hundred fifty centimeter Roux limb and a fifty '
                               'centimeter biliopancreatic limb, a linear stapled gastrojejunostomy and '
                               'jejunojejunostomy, both mesenteric defects closed, and a negative leak test.'),
    ('findings', 'findings', 'No hiatal hernia was seen.'),
    ('specimens', 'specimens', 'No specimens.'),
    ('ebl', 'ebl', 'Estimated blood loss thirty milliliters.'),
    ('complications', 'complications', 'No complications.'),
], {'approach': D('procedure'), 'roux_limb': D('technique'), 'bp_limb': D('technique'), 'pouch': D('technique'),
    'mesenteric_defects': D('technique'), 'leak_test': D('technique'), 'leak_result': D('technique')})

fixture('bariatric.follow_up', 'bariatrics-weight-loss', [
    ('reason', 'reason', 'Seen one year after a sleeve gastrectomy on December first last year, done by me.'),
    ('interval', 'interval', 'Um, eating well with no vomiting or reflux.'),
    ('supplements', 'supplements', 'Takes a multivitamin twice a day, calcium citrate and vitamin B twelve.'),
    ('exam', 'exam', 'Weight one hundred eighty pounds, down sixty pounds since the operation.'),
    ('data', 'data', 'I reviewed the vitamin D and iron levels, which are normal.'),
    ('assessment', 'assessment', 'Good weight loss after sleeve gastrectomy.'),
    ('plan', 'plan', 'Continue supplements and see me in six months.'),
], {'operation': D('reason'), 'weight_change': D('exam'), 'supplements_taken': D('supplements'),
    'nutrition_labs': D('data'), 'problems': D('assessment'), 'risk': D('plan')})
