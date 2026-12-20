"""Ruling R1 (the owner's D960; the anesthesia build's S2, its plan's sections 4 and 5): the reader's and the checker's
anesthesia texts, READER_SYSTEM_ANES and CHECKER_SYSTEM_ANES (studio/fable/prompts.py).

- Each is the matching DX text rebuilt by checked replacement, rebuilt here again from the DX text with the plan's own
  words - A1-A8 and the base-units sentence, written below as literals taken from the plan, character for character, but
  A1 and A5 as S2's clinical refutation amended them - and the checker's checks, pinned here as words: equal, so every
  DX sentence the plan does not name is kept in its place, and nothing else was added.
- The shared sentences the plan names are replaced, never added to: the reader's document sentence by A1; _ASK's
  release sentence by A5 (so there are never two opposite orders), principle 7.4.11 staying _ASK's first sentence; _CLAIM
  by A7; and the reader's "List each code once." by one sentence carrying the exception for two anesthesia providers
  who each bill the anesthetic, which A5 no longer says (the lead's decision on S2's own deviation: no rule said twice).
- S2's clinical refutation, each by checked replacement (RefutationRepairTests, one test a repair): the reader's
  needs_answer meaning carries A5's exception for the direction facts, the reader's A5 ending at its question - one
  order, said once (S2-CLIN-2); a block's provider is the role of the clinician the line is for, as the record names
  them, the checker disputing a pricing modifier that rests on direction facts the office has not answered and never a
  role the record names, the assistant's value written out (S2-CLIN-3, the lead's D1055); minutes a number in both
  shapes (S2-CLIN-4); A1 scoped to the anesthesia code and its details, the diagnosis rules as they were (S2-CLIN-5);
  the reader's document_kind with no example (the DX reader's keeps it). The texts stay 'anesthesia@1': no paid read
  had been sent.
- The DX texts, release 2's and every shared constant are byte for byte what they were (their sha256 as measured on the
  tree before this step, 4bb5a39a), so every other round's requests are as before (tests/test_request_identity.py pins
  the requests themselves); the two new texts are pinned by their sha256.
- Every anchor is found exactly once, checked at import: prompts.py's own source with an anchor taken out, or doubled,
  fails its import loudly - executed afresh here, never this process's module.
- The output contract is written into each text's own JSON shape, which is JSON: each reader code and each missed code
  carries "anesthesia", each review "correct_anesthesia", with exactly the section's fields and values.
- House style: no sentence this step wrote names a modifier, a code or an example; the plan's A3 holds its own "such
  as", the plan's word.
- S2's second clinical refutation (the lead's Clarification 2; SecondRefutationRepairTests, one test a repair), each
  change S2's words with exactly one checked replacement, every anchor asserted once at import: A5's facts the office
  answers add any trainee's part, in both texts and there alone, and no provider value is a trainee's (R2-CLIN-3); A1 and
  the checker's agree sentence say the anesthesia code is chosen from the procedure done and where, which the note of the
  procedure sent with the record may show, the anesthetic, its times and the role of the clinician coming only from the
  anesthesia record (R2-CLIN-4); and A8, in both texts, says minutes are a whole number on a line paid by anesthesia
  time and null on any other line, the shapes keeping their number. The texts stay 'anesthesia@1' - no paid read had
  been sent - and are re-pinned on purpose; S2's tests that pinned the sentences these replace are amended on purpose.
- S2's third clinical re-attack (the lead's D1057; ThirdRefutationRepairTests), R3-CLIN-1: the facts the office answers
  are one named set, the direction facts, named in full once in each text, in A5, and every other sentence that refers
  to them - the reader's needs_answer meaning, the checker's pricing-modifier check - refers to that whole set by its
  name, so no sentence lists a subset and each of the four gets the same order; each change the second repair's words
  with exactly one checked replacement, every anchor asserted once at import. The texts stay 'anesthesia@1' by the
  lead's decision (pair A is paid on b3625ffa's texts; he records which revision each paid read used) and are
  re-pinned on purpose; the tests that pinned the sentences these replace are amended on purpose, each place saying so.
- S2's fourth repair (FourthRepairTests), each change the third repair's words with exactly one checked replacement,
  every anchor asserted once at import: A8's last sentence, in both texts, names the section markers' words exactly as
  the texts' marker formats write them - every word the shared section reader reads as a marker's - and says that no
  analysis line, bullet, label or heading may begin with one in any letter case, even after a dash, a number, a bullet
  or emphasis, unless the line is that marker itself (D1060: pair A's c1t answered round, whose checker began a bullet
  with "Line"; the section reader is unchanged); and A3's example of another event leaves the reader's text
  (R4-CLIN-4), so no sentence the anesthesia texts add to the DX texts gives an example. They stay 'anesthesia@1' by the
  lead's decision (the version is fixed at the first install; no anesthesia@1 round persists anywhere) and are re-pinned
  on purpose; the tests that pinned the sentences these replace are amended on purpose, each place saying so.
- S2's fifth repair (the lead's D1072, the rulings' Clarification 4; FifthRepairTests), R5-CLIN-2, the fourth repair's
  words with exactly one checked replacement, its anchor asserted once at import: A8's last sentence, in both texts,
  also names the shared section reader's other marker-like leads - a longer word that begins with a section marker's
  word and is followed by a line label, "Diagnosis" followed by a line label or a number, and a section marker's word
  after a list letter or any other mark - and gives no example; the reader is unchanged. Still 'anesthesia@1' until the
  first install; re-pinned on purpose, and the tests that pinned the fourth repair's sentence amended on purpose.
- S2's sixth repair (the lead's D1088, the rulings' Clarification 5; SixthRepairTests), R6-CLIN-1 and R6-CLIN-2, the
  fifth repair's words with exactly one checked replacement in each text, its anchor asserted once at import: A8's
  last sentence, in both texts, states a principle in place of the list of lead forms - every analysis line a full
  sentence that begins with an ordinary word, never a heading or a label (a word or an abbreviation followed by a
  colon, a period or a bracket), and no line begun with a section marker's word, named as before, or with
  "Diagnosis", in any letter case and after any mark, unless the line is that marker itself - listing no lead form
  and giving no example; the reader is unchanged. Still 'anesthesia@1' until the first install; re-pinned on purpose,
  and the tests that pinned the fifth repair's sentence in the texts amended on purpose.
- S2's seventh repair (the lead's D1093, the rulings' Clarification 6; SeventhRepairTests), R7-CLIN-1, the sixth
  repair's words with exactly one checked replacement, its anchor asserted once at import: A8's last sentence, in
  both texts, gains back the fifth repair's longer-word clause, which the sixth repair's sentence dropped - no line
  begun with a section marker's word, with a longer word that begins with one, or with "Diagnosis", in any letter
  case and after any mark, unless the line is that marker itself - listing no lead form and giving no example. The
  seventh re-attack's lines, full sentences each begun with a longer word that begins with a section marker's word,
  are read here as the words forbid them, and the shared reader takes each for a marker; the reader is unchanged.
  Still 'anesthesia@1' until the first install; re-pinned on purpose, and the tests that pinned the sixth repair's
  sentence in the texts amended on purpose.
- S2's eighth repair (the lead's D1096, the rulings' Clarification 7; EighthRepairTests), the seventh repair's words
  with exactly one checked replacement, its anchor asserted once at import: A8's last sentence, in both texts,
  speaks of analysis lines only - "no analysis line begins" where the seventh said "no line begins" -, so read
  literally it no longer covers the final JSON's own keys ("missed_codes", "missed_diagnoses", the diagnosis keys),
  which a model renaming a key to obey it would silently drop. Nothing else in the sentence or in either text moves,
  and the JSON's form is unchanged. Still 'anesthesia@1' until the first install; re-pinned on purpose, and the tests
  that pinned the seventh repair's sentence in the texts amended on purpose.
- S8's repair (the lead's D1176 (6), the rulings' Clarification 11; LaborTimeTests): S7's paid pair G summed a labor
  epidural's face-to-face visits where the record documents the labor analgesia care from its start to its end. Each
  text now says once - the reader after A3's rule, the checker after its time check's, one constant both read - that
  for neuraxial labor analgesia the anesthesia time is the continuous labor analgesia care the record documents, from
  its start to its end, never only the face-to-face visits within it, whose minutes the line's reason gives too, and
  that no payer's cap is applied to it; A3's rule for every other anesthetic stands. The eighth repair's words with
  exactly one checked replacement in each text, its anchor asserted once at import. Still 'anesthesia@1' until the
  first install; re-pinned on purpose, and the tests that pinned A3 and the checks as the texts sent them amended on
  purpose (the earlier repairs' whole-text checks take S8's clause out first: before_labor).

Synthetic: nothing is sent. The texts are read as the coder is sent them.
"""
import difflib
import hashlib
import importlib.util
import json
import re
import types
from pathlib import Path

from django.test import SimpleTestCase

from studio.fable import prompts
from studio.fable import result

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'studio' / 'fable' / 'prompts.py'

# The plan's words (BUILD-PLAN-v1.md, section 4), character for character - but A1 and A5 as S2's clinical refutation
# amended them by the lead's decisions: A1's second sentence scoped to the anesthesia code and its details (S2-CLIN-5),
# its provider the role of the clinician the line is for, as the record names them (S2-CLIN-3, D1055); A5 without its
# last sentence (no rule said twice), and the reader's without its needs-answer clause (S2-CLIN-2)
A1 = ('You will receive one document as the original file: an anesthesia record, sometimes with the note of the '
      'procedure it was for. Take the anesthesia code and its details only from the anesthesia record: the '
      'anesthetic, its times and the role of the clinician each line is for, as the record names them. A procedure '
      'note alone, or a record of sedation given by the doctor doing the procedure, is not one: list no anesthesia '
      'code from it, and say in documentation_problems what is missing.')
A2 = ('Choose the anesthesia code from the procedure done and where, by the code descriptors: the specific code '
      "first, a body region's not-otherwise-specified code before the general unlisted one. One anesthetic gets "
      'one anesthesia code, and an add-on only with its primary. When several procedures shared one anesthetic, '
      'list every code you considered: the one the rules choose as the line, each other as not_supported, naming '
      'its procedure.')
A3 = ('Read each anesthesia time exactly as written; never construct or round one, or take it from another event '
      'such as the end of surgery or arrival in recovery. Anesthesia time is the sum of the continuous segments '
      'the record documents, each with its own start and stop; a gap is not counted. A missing, unclear or '
      'inconsistent time, or an unexplained gap, is a question.')
A4 = ('Report physical status and emergency status only as the anesthesia provider wrote them; never derive them '
      'from diagnoses, the hour or the kind of procedure. Report a qualifying circumstance only when the record '
      "documents what it needs, on a line of its own. Say in the reason whether this claim's payer pays it, or "
      'that it depends on the payer.')
A5 = ("Once the office has nothing to add, decide it yourself and don't ask it again, except who personally "
      'performed, directed or supervised the anesthesia, the most cases directed at once across all patients and '
      'payers, and whether every condition of medical direction was met: never read these from the record, even '
      'when it seems to say; ask them in one question, and a line that depends on them needs an answer until the '
      'office answers.')
A5_READER = ("Once the office has nothing to add, decide it yourself and don't ask it again, except who personally "
             'performed, directed or supervised the anesthesia, the most cases directed at once across all patients '
             'and payers, and whether every condition of medical direction was met: never read these from the record, '
             'even when it seems to say; ask them in one question.')
A6 = ('Report a block, catheter, line or echocardiogram apart from the anesthesia only for the purpose the record '
      'documents and as the anesthetic mode allows; one that is part of the anesthetic or its monitoring is not '
      'reported. When its purpose, who placed it, whether the surgeon asked for it or whether the anesthetic '
      'depended on it is not written, ask.')
A7 = ("Bill what each anesthesia provider did, on that provider's own line, as the coding rules say, never by "
      'what a code pays. When the insurance is not given, ask the payer before final modifiers. Name in each '
      "reason the rule you rely on and its year, and say when it is one payer's or contractor's.")
A8 = ('On a line paid by anesthesia time, give its minutes in its anesthesia details and leave units null. Write '
      'modifiers in claim order: the pricing modifier first, then informational ones, physical status last. Begin '
      "no analysis line with a section marker's word unless it is the marker.")
BASE_UNITS = ("For a Medicare claim the facts may give CMS's base units for codes on the lines: check that one "
              'anesthetic carries the listed code with the highest, and say which you compared; base units are '
              "never a line's units.")

# the checker's checks - A1-A6 rewritten as checks, then the plan's base-units sentence - and its A8, pinned as words;
# the agree sentence and the direction facts' sentence as S2-CLIN-3 (D1055) amended them
CHECKS = (
    "Agree with an anesthesia code only when the anesthesia record supports it and its details: the anesthetic, its "
    "times and the role of the clinician the line is for, as the record names them; a procedure note alone, or a record "
    "of sedation given by the doctor doing the procedure, supports none. "
    "Disagree with an anesthesia code not chosen from the procedure done and where, by the code descriptors: the "
    "specific code first, a body region's not-otherwise-specified code before the general unlisted one. Disagree when "
    "one anesthetic carries more than one anesthesia code, or an add-on is listed without its primary; when several "
    "procedures shared one anesthetic, the line is the code the rules choose, and each other code considered is "
    "not_supported. Disagree with a time not read exactly as written - one constructed, rounded or taken from another "
    "event - and with minutes that are not the sum of the continuous segments the record documents, each with its own "
    "start and stop, a gap not counted; a missing, unclear or inconsistent time, or an unexplained gap, is a question. "
    "Disagree with a physical status or an emergency status other than as the anesthesia provider wrote it, or derived "
    "from diagnoses, the hour or the kind of procedure, and with a qualifying circumstance reported without the record "
    "documenting what it needs, or not on a line of its own; such a line's reason says whether this claim's payer pays "
    "it, or that it depends on the payer. Disagree with a pricing modifier that rests on facts the office has not "
    "answered - who personally performed, directed or supervised the anesthesia, the most cases directed at once across "
    "all patients and payers, or whether every condition of medical direction was met - and with a line that depends on "
    "them and is ready before the office answers, never with the role of the clinician a line is for, as the record "
    "names them; when two anesthesia providers each bill the anesthetic, the code is listed once for each, on lines of "
    "their own. Disagree with a block, catheter, line or echocardiogram reported apart from the anesthesia for a "
    "purpose the record does not document or that the anesthetic mode does not allow, and with one that is part of the "
    "anesthetic or its monitoring; when its purpose, who placed it, whether the surgeon asked for it or whether the "
    f"anesthetic depended on it is not written, it is a question. {BASE_UNITS}")
A8_CHECKS = ("On a line paid by anesthesia time, its minutes belong in its anesthesia details and its units are null: "
             "disagree with a line that gives them otherwise, and write your reviews and missed codes the same way. "
             "Disagree with modifiers not in claim order: the pricing modifier first, then informational ones, physical "
             "status last. Begin no analysis line with a section marker's word unless it is the marker.")
# S2's second clinical refutation (the lead's Clarification 2): the words above as the texts now send them, written out
# here - each S2's words with exactly one change (SecondRefutationRepairTests checks the change is that one).
# R2-CLIN-4, where the anesthesia code comes from: A1's second sentence, and the checker's agree sentence
A1_SOURCE = ('Take the anesthesia code and its details only from the anesthesia record: the anesthetic, its times and the '
             'role of the clinician each line is for, as the record names them.')
A1_SOURCE_SENT = ('The anesthesia code is chosen from the procedure done and where, which the note of the procedure '
                  'sent with the record may show; the anesthetic, its times and the role of the clinician each line is '
                  'for, as the record names them, come only from the anesthesia record.')
A1_SENT = ('You will receive one document as the original file: an anesthesia record, sometimes with the note of the '
           'procedure it was for. The anesthesia code is chosen from the procedure done and where, which the note of '
           'the procedure sent with the record may show; the anesthetic, its times and the role of the clinician each '
           'line is for, as the record names them, come only from the anesthesia record. A procedure note alone, or a '
           'record of sedation given by the doctor doing the procedure, is not one: list no anesthesia code from it, and '
           'say in documentation_problems what is missing.')
AGREE = ('Agree with an anesthesia code only when the anesthesia record supports it and its details: the anesthetic, '
         'its times and the role of the clinician the line is for, as the record names them;')
AGREE_SENT = ('Agree with an anesthesia code only when it is chosen from the procedure done and where, which the note of '
              'the procedure sent with the record may show, and its details - the anesthetic, its times and the role of '
              'the clinician the line is for, as the record names them - come only from the anesthesia record;')
# the checks begin with the agree sentence (SecondRefutationRepairTests holds it): the checks sent are the rest of S2's
# after AGREE_SENT
CHECKS_SENT = AGREE_SENT + CHECKS[len(AGREE):]
# R2-CLIN-3: A5's facts the office answers add any trainee's part - the checker's A5 and the reader's
A5_SENT = ("Once the office has nothing to add, decide it yourself and don't ask it again, except who personally "
           'performed, directed or supervised the anesthesia, the most cases directed at once across all patients and '
           "payers, whether every condition of medical direction was met, and any trainee's part: never read these from "
           'the record, even when it seems to say; ask them in one question, and a line that depends on them needs an '
           'answer until the office answers.')
A5_READER_SENT = ("Once the office has nothing to add, decide it yourself and don't ask it again, except who personally "
                  'performed, directed or supervised the anesthesia, the most cases directed at once across all '
                  "patients and payers, whether every condition of medical direction was met, and any trainee's part: "
                  'never read these from the record, even when it seems to say; ask them in one question.')
# minutes' null: A8's first sentence and the checker's - a whole number on a line paid by anesthesia time, null on any
# other line
A8_SENT = ('On a line paid by anesthesia time, give its minutes in its anesthesia details, a whole number, and leave '
           'units null; on any other line, minutes are null. Write modifiers in claim order: the pricing modifier '
           "first, then informational ones, physical status last. Begin no analysis line with a section marker's word "
           'unless it is the marker.')
A8_CHECKS_SENT = ('On a line paid by anesthesia time, its minutes belong in its anesthesia details, a whole number, and '
                  'its units are null; on any other line, minutes are null: disagree with a line that gives them '
                  'otherwise, and write your reviews and missed codes the same way. Disagree with modifiers not in '
                  'claim order: the pricing modifier first, then informational ones, physical status last. Begin no '
                  "analysis line with a section marker's word unless it is the marker.")
# the DX sentences the plan names (its section 4), as the DX texts hold them
DOCUMENT_SENTENCE = 'You will receive one document (a procedure report or visit note) as the original file.'
RELEASE_SENTENCE = "Once the office has nothing to add, decide it yourself; don't ask it again."
CLAIM_START = 'Bill what this clinician did'
ONCE_SENTENCE = 'List each code once.'
# S2's clinical refutation, the reader's sentences in place of the DX reader's: its needs_answer meaning carrying A5's
# exception (S2-CLIN-2; the DX meaning from its release on, and the anesthesia reader's), the one sentence that lists
# each code once with the two-provider exception (the lead's decision on S2's own deviation), and its document_kind
# with no example (the DX shape's, and the anesthesia reader's)
NEEDS_ANSWER_DX = ('"needs_answer": the code depends on a fact the document does not settle, until the office has '
                   'nothing to add; the questions its "question_ids" name say what.')
NEEDS_ANSWER_ANES = ('"needs_answer": the code depends on a fact the document does not settle, until the office has '
                     'nothing to add - or, for who personally performed, directed or supervised the anesthesia, the '
                     'most cases directed at once and whether every condition of medical direction was met, until the '
                     'office answers them; the questions its "question_ids" name say what.')
ONCE_ANES = ('List each code once, except that when two anesthesia providers each bill the anesthetic, its anesthesia '
             'code is listed once for each, on lines of their own.')
DOCUMENT_KIND_DX = "short description, for example 'EGD and colonoscopy procedure report'"
DOCUMENT_KIND_ANES = 'short description of the document'
# the direction facts' order A5's clause gave, which the reader's status meanings now carry
A5_ORDER = ', and a line that depends on them needs an answer until the office answers.'
# S2's third clinical re-attack (the lead's D1057), R3-CLIN-1: the facts the office answers are one named set, the
# direction facts, named in full once in each text (in A5) and referred to whole, by that name, by the reader's
# needs_answer meaning and the checker's pricing-modifier check - the words above as the texts now send them, written
# out here, each the second repair's with exactly one change (ThirdRefutationRepairTests checks the change is that one)
DIRECTION_FACTS_NAME = 'the direction facts'
DIRECTION_FACTS = ("who personally performed, directed or supervised the anesthesia, the most cases directed at once "
                   "across all patients and payers, whether every condition of medical direction was met, and any "
                   "trainee's part")
A5_NAMED = ("Once the office has nothing to add, decide it yourself and don't ask it again, except the direction facts "
            '(who personally performed, directed or supervised the anesthesia, the most cases directed at once across '
            "all patients and payers, whether every condition of medical direction was met, and any trainee's part): "
            'never read these from the record, even when it seems to say; ask them in one question, and a line that '
            'depends on them needs an answer until the office answers.')
A5_READER_NAMED = ("Once the office has nothing to add, decide it yourself and don't ask it again, except the direction "
                   'facts (who personally performed, directed or supervised the anesthesia, the most cases directed at '
                   'once across all patients and payers, whether every condition of medical direction was met, and any '
                   "trainee's part): never read these from the record, even when it seems to say; ask them in one "
                   'question.')
# the needs_answer meaning's three facts, and the pricing-modifier check's, as the second repair left them
NEEDS_ANSWER_FACTS = ('who personally performed, directed or supervised the anesthesia, the most cases directed at once '
                      'and whether every condition of medical direction was met')
NEEDS_ANSWER_NAMED = ('"needs_answer": the code depends on a fact the document does not settle, until the office has '
                      'nothing to add - or, for the direction facts, until the office answers them; the questions its '
                      '"question_ids" name say what.')
PRICING = ('Disagree with a pricing modifier that rests on facts the office has not answered - who personally '
           'performed, directed or supervised the anesthesia, the most cases directed at once across all patients and '
           'payers, or whether every condition of medical direction was met - and with a line that depends on them and '
           'is ready before the office answers,')
PRICING_NAMED = ('Disagree with a pricing modifier that rests on the direction facts before the office answers them, '
                 'and with a line that depends on them and is ready before the office answers,')
# the checks the checker's text sends: the second repair's with the pricing-modifier check's change alone (its anchor
# found once: ThirdRefutationRepairTests)
CHECKS_NAMED = (CHECKS_SENT[:CHECKS_SENT.find(PRICING)] + PRICING_NAMED
                + CHECKS_SENT[CHECKS_SENT.find(PRICING) + len(PRICING):])
# S2's fourth repair: the words above as the texts now send them, written out here, each the third repair's with exactly
# one change (FourthRepairTests checks the change is that one). The section-word sentence (D1060) names each section
# marker's word as the texts' marker formats write them; A3 without its example (R4-CLIN-4)
SECTION_WORD = "Begin no analysis line with a section marker's word unless it is the marker."
SECTION_WORDS_NAMED = ("No analysis line, bullet, label or heading may begin with a section marker's word - LINE, DX, "
                       'REVIEW, MISSED, DXREVIEW, DXMISSED or END - in any letter case, even after a dash, a number, a '
                       'bullet or emphasis, unless the line is that marker itself.')
A8_WORDS = A8_SENT.replace(SECTION_WORD, SECTION_WORDS_NAMED)
A8_CHECKS_WORDS = A8_CHECKS_SENT.replace(SECTION_WORD, SECTION_WORDS_NAMED)
# S2's fifth repair (the lead's D1072, the rulings' Clarification 4), R5-CLIN-2: the section-word sentence as the texts
# now send it, written out here - the fourth repair's with exactly one change (FifthRepairTests checks the change is that
# one): it also names the shared section reader's other marker-like leads, and gives no example
SECTION_LEADS = ' - in any letter case, even after a dash, a number, a bullet or emphasis,'
SECTION_LEADS_NAMED = (' -, with a longer word that begins with one of them and is followed by a line label, or with '
                       '"Diagnosis" followed by a line label or a number, in any letter case, even after a dash, a '
                       'number, a list letter, a bullet, emphasis or any other mark,')
SECTION_WORDS_LED = ("No analysis line, bullet, label or heading may begin with a section marker's word - LINE, DX, "
                     'REVIEW, MISSED, DXREVIEW, DXMISSED or END -, with a longer word that begins with one of them and '
                     'is followed by a line label, or with "Diagnosis" followed by a line label or a number, in any '
                     'letter case, even after a dash, a number, a list letter, a bullet, emphasis or any other mark, '
                     'unless the line is that marker itself.')
A8_WORDS_LED = A8_WORDS.replace(SECTION_WORDS_NAMED, SECTION_WORDS_LED)
A8_CHECKS_WORDS_LED = A8_CHECKS_WORDS.replace(SECTION_WORDS_NAMED, SECTION_WORDS_LED)
# S2's sixth repair (the lead's D1088, the rulings' Clarification 5), R6-CLIN-1 and R6-CLIN-2: the section-word
# sentence as the texts now send it, written out here - the fifth repair's replaced whole by one checked replacement
# in each text (SixthRepairTests checks the change is that one): a principle, not a list of lead forms, and no example
SECTION_PRINCIPLE = ('Every analysis line is a full sentence that begins with an ordinary word, never a heading or a '
                     'label (a word or an abbreviation followed by a colon, a period or a bracket); and no line begins '
                     "with a section marker's word - LINE, DX, REVIEW, MISSED, DXREVIEW, DXMISSED or END - or with "
                     '"Diagnosis", in any letter case and after any mark, unless the line is that marker itself.')
A8_WORDS_PRINCIPLE = A8_WORDS_LED.replace(SECTION_WORDS_LED, SECTION_PRINCIPLE)
A8_CHECKS_WORDS_PRINCIPLE = A8_CHECKS_WORDS_LED.replace(SECTION_WORDS_LED, SECTION_PRINCIPLE)
# S2's seventh repair (the lead's D1093, the rulings' Clarification 6), R7-CLIN-1: the section-word sentence as the
# texts now send it, written out here - the sixth repair's with exactly one change (SeventhRepairTests checks the
# change is that one): the fifth repair's longer-word clause back, with no lead form and no example
SECTION_OR_DIAGNOSIS = ' - or with "Diagnosis",'
SECTION_LONGER_OR_DIAGNOSIS = ' -, with a longer word that begins with one, or with "Diagnosis",'
SECTION_PRINCIPLE_LONGER = ('Every analysis line is a full sentence that begins with an ordinary word, never a '
                            'heading or a label (a word or an abbreviation followed by a colon, a period or a '
                            "bracket); and no line begins with a section marker's word - LINE, DX, REVIEW, "
                            'MISSED, DXREVIEW, DXMISSED or END -, with a longer word that begins with one, or '
                            'with "Diagnosis", in any letter case and after any mark, unless the line is that '
                            'marker itself.')
A8_WORDS_LONGER = A8_WORDS_PRINCIPLE.replace(SECTION_PRINCIPLE, SECTION_PRINCIPLE_LONGER)
A8_CHECKS_WORDS_LONGER = A8_CHECKS_WORDS_PRINCIPLE.replace(SECTION_PRINCIPLE, SECTION_PRINCIPLE_LONGER)
# S2's eighth repair (the lead's D1096, the rulings' Clarification 7): the section-word sentence as the texts now send
# it, written out here - the seventh repair's with exactly one change (EighthRepairTests checks the change is that one):
# it speaks of analysis lines only, so read literally it never covers the final JSON's own keys
NO_LINE_BEGINS = 'no line begins'
NO_ANALYSIS_LINE_BEGINS = 'no analysis line begins'
SECTION_PRINCIPLE_ANALYSIS = ('Every analysis line is a full sentence that begins with an ordinary word, never a '
                              'heading or a label (a word or an abbreviation followed by a colon, a period or a '
                              "bracket); and no analysis line begins with a section marker's word - LINE, DX, "
                              'REVIEW, MISSED, DXREVIEW, DXMISSED or END -, with a longer word that begins with one, '
                              'or with "Diagnosis", in any letter case and after any mark, unless the line is that '
                              'marker itself.')
A8_WORDS_ANALYSIS = A8_WORDS_LONGER.replace(SECTION_PRINCIPLE_LONGER, SECTION_PRINCIPLE_ANALYSIS)
A8_CHECKS_WORDS_ANALYSIS = A8_CHECKS_WORDS_LONGER.replace(SECTION_PRINCIPLE_LONGER, SECTION_PRINCIPLE_ANALYSIS)
A3_EXAMPLE = ' such as the end of surgery or arrival in recovery.'
A3_SENT = ('Read each anesthesia time exactly as written; never construct or round one, or take it from another event. '
           'Anesthesia time is the sum of the continuous segments the record documents, each with its own start and '
           'stop; a gap is not counted. A missing, unclear or inconsistent time, or an unexplained gap, is a question.')
# S8's repair (the lead's D1176 (6), the rulings' Clarification 11; S7's paid pair G, c13h): neuraxial labor
# analgesia's time, one rule said once in each text - after A3's rule in the reader, after the time check's in the
# checker -, the words as the texts now send them written out here (LaborTimeTests checks each change is that one)
LABOR_TIME = ("for neuraxial labor analgesia, the anesthesia time is the continuous labor analgesia care the record "
              "documents, from its start to its end, never only the face-to-face visits within it - the line's reason "
              "gives their minutes too - and no payer's cap is applied to it")
A3_GAP = 'each with its own start and stop; a gap is not counted.'
A3_GAP_LABOR = f'each with its own start and stop; a gap is not counted - but {LABOR_TIME}.'
A3_LABOR = A3_SENT.replace(A3_GAP, A3_GAP_LABOR)
CHECK_GAP = 'each with its own start and stop, a gap not counted;'
CHECK_GAP_LABOR = f'each with its own start and stop, a gap not counted - but {LABOR_TIME};'
CHECKS_LABOR = CHECKS_NAMED.replace(CHECK_GAP, CHECK_GAP_LABOR)


def before_labor(text: str) -> str:
    """An anesthesia text as S2's eighth repair sent it: S8's labor rule taken out of A3 and of the time check."""
    return text.replace(A3_GAP_LABOR, A3_GAP).replace(CHECK_GAP_LABOR, CHECK_GAP)
# the block's provider: the role of the clinician the line is for, as the record names them (S2-CLIN-3, D1055) - no
# trainee's among its values (R2-CLIN-3, the lead's Clarification 2: no line is ever for a trainee)
PROVIDER_ROLE = 'the role of the clinician this line is for, as the record names them'
PROVIDER_VALUES = 'anesthesiologist | crna | anesthesiologist_assistant | not_documented'
# principle 7.4.11, "output a question, not a default": _ASK's first sentence, kept
ASK_FIRST = ("If a code, its units or modifiers, a diagnosis, or whether to bill a service depends on a fact the note "
             "leaves missing, unclear or contradictory, on the doctor's own judgment, or on a payer or practice rule "
             "you don't know, ask the doctor's office in plain words; don't decide it yourself.")
# the block's fields and values (the plan's section 5), written out here so the module's tuples are checked against them
FIELDS = ['kind', 'provider', 'add_on_to', 'date', 'segments', 'minutes', 'physical_status', 'mode', 'procedure']
SHAPE = {'kind': 'time | no_time | qualifying | separate',
         'provider': f'{PROVIDER_ROLE}: {PROVIDER_VALUES}',
         'add_on_to': 'L<n> or null', 'date': 'YYYY-MM-DD or null', 'segments': [{'start': 'HH:MM', 'stop': 'HH:MM'}],
         'minutes': 1, 'physical_status': 'as written, or null',
         'mode': 'general | spinal | epidural | peripheral_block | mac | other | not_documented',
         'procedure': {'quote': 'exact words from the document', 'page': 1}}
# sha256 of the texts and constants that must not move, as measured on the tree before this step (4bb5a39a)
UNCHANGED = {
    'READER_SYSTEM': '0ad356332c71c5dfabe3f0abe66cf852e258c2a3fa3c52e858aa43748e6a90d2',
    'CHECKER_SYSTEM': 'cdad57a0e6b460ae30fb83a83da8fc87ddd994a135ceb0ec0f62e23a5349185a',
    # the DX texts as main 09dee0ef ships them (release 4.7's section-word sentence in each, the lead's D1129 and
    # D1153), since the merge of main into the anesthesia build (the lead's D1180): they were 24468e84 and 835cc714,
    # main 2a9ff087's; the anesthesia build changes neither
    'READER_SYSTEM_DX': '4ff84f7176758a59e61d949d6a69c2cbf117e101000d9a134a7a02ffd625eb5e',
    'CHECKER_SYSTEM_DX': 'b4ca806ea95dc30b85bf95ed09d30ac3aeefadc97735576e895875444985ca89',
    '_ASK': '4fb37189e48c29056b8dd679853f6ded5b471fb3e901b640e28b6649e1afbac8',
    '_CLAIM': '75f724ee45485bf27c524397c3a4eb0ec785f6dff55b9a0d3c5dc86e4e699b9e',
    '_OFFICE': '7806a166e4ebf15cbf921880172fb3a85a69266e3075afb3597626ec7b8869c2',
    '_DIAGNOSIS': 'e38e14cf1e1300dc9fe391dbba805069649775e3264e2ea8843abced313b0fea',
    '_LINK': '8243f5df361d0a3badbda2f22b0b3fe951b4e5277b9a62e7d7f71a2b03607bf0',
    '_INTERPRETATION': '5b82913f336a28581cb9661bdfc6d35197aef7ab294da17c6ee3907eae4ed0c1',
}
# the two texts anesthesia@1 sends, pinned: a change to either once a paid read has been sent is a change of mode
# (anesthesia@2, ruling R1). Re-pinned on purpose by S2's clinical refutation, before any paid read (they were b32549be
# and 8cfdf123), so they stay anesthesia@1; and again by S2's second clinical refutation, still before any paid read (the
# lead's Clarification 2; they were 66a867eb and 0277f559); and again by S2's third clinical re-attack (R3-CLIN-1), still
# anesthesia@1 by the lead's decision (D1057: pair A is paid on b3625ffa's texts, and he records which revision each
# paid read used; they were e729883e and 5a269dcc); and again by S2's fourth repair (the section-word sentence, D1060,
# and A3's example out, R4-CLIN-4), still anesthesia@1 by the lead's decision - the version is fixed at the first
# install, and no anesthesia@1 round persists anywhere (they were 0c057dd8 and e86d52f2); and again by S2's fifth repair
# (R5-CLIN-2, the lead's D1072: the section-word sentence names the shared reader's other marker-like leads), still
# anesthesia@1 until the first install (they were c74f4a8b and f78e25b1); and again by S2's sixth repair (R6-CLIN-1
# and R6-CLIN-2, the lead's D1088 - the rulings' Clarification 5: the section-word sentence states a principle, not a
# list of lead forms), still anesthesia@1 until the first install (they were ce75b7b4 and f7e2318a); and again by S2's
# seventh repair (R7-CLIN-1, the lead's D1093 - the rulings' Clarification 6: the principle gains back the fifth
# repair's longer-word clause), still anesthesia@1 until the first install (they were cfbcdf97 and f49da223); and again
# by S2's eighth repair (the lead's D1096 - the rulings' Clarification 7: the principle speaks of analysis lines only),
# still anesthesia@1 until the first install (they were 925549be and 056b5c76); and again by S8's repair (the lead's
# D1176 (6) - the rulings' Clarification 11: neuraxial labor analgesia's time, said once in each text), still
# anesthesia@1 until the first install (they were c8734f23 and 976d42c7)
ANESTHESIA_TEXTS = {
    'READER_SYSTEM_ANES': 'a9ed31a6439e04b9dacd1fd5fd13771ddb258fda248f0b0f78aee08b1c8fbf88',
    'CHECKER_SYSTEM_ANES': '2c4c70d30395517be176321e35f665e9aec4fb8d994b4f6fff0bb988c9d4d17c',
}
# a modifier as a claim writes it (two capitals or a capital and a digit), a CPT code's shape, and an example's words
MODIFIER_WORD = re.compile(r'(?<![A-Za-z0-9])(?:[A-Z]{2}|[A-Z][0-9]|[0-9][A-Z])(?![A-Za-z0-9])')
CODE_WORD = re.compile(r'(?<![A-Za-z0-9])(?:[0-9]{4}[0-9FTU]|[A-Z][0-9]{4})(?![A-Za-z0-9])')
EXAMPLE_WORDS = ('for example', 'such as', 'e.g.', 'for instance', 'like ')


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def rebuilt(text: str, swaps) -> str:
    """``text`` with each (anchor, replacement) applied, each anchor asserted to be there exactly once."""
    for anchor, replacement in swaps:
        assert text.count(anchor) == 1, (anchor[:60], text.count(anchor))
        text = text.replace(anchor, replacement, 1)
    return text


def ask_anes(a5=A5) -> str:
    return rebuilt(prompts._ASK, [(RELEASE_SENTENCE, a5)])


def shape_line(key: str) -> str:
    return f'"{key}": {json.dumps(SHAPE)}'


# The merge of main's release 4.7 into the anesthesia build (the lead's D1180, on D1153's CLIN-2): each DX text carries
# release 4.7's section-word sentence, and each anesthesia text is built without it - its own principle (A8's) kept,
# the rule never said twice - so each rebuild takes it out first, as prompts.py does (_GENERAL_SECTION_WORDS)
GENERAL_SECTION_WORDS = (f' {prompts._MARKER_WORDS_SENTENCE}', '')


def reader_rebuilt() -> str:
    return rebuilt(prompts.READER_SYSTEM_DX, [
        GENERAL_SECTION_WORDS,
        (DOCUMENT_SENTENCE, A1_SENT),
        (prompts._ASK, ask_anes(A5_READER_NAMED)),
        (prompts._CLAIM, A7),
        (f'\n\n{prompts._INTERPRETATION}\n\n',
         f'\n\n{prompts._INTERPRETATION}\n\n{A2} {A3_LABOR} {A4} {A6}\n\n'),  # S8's labor rule (amended on purpose)
        (f'"document_kind": "{DOCUMENT_KIND_DX}"', f'"document_kind": "{DOCUMENT_KIND_ANES}"'),
        ('"diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"]\n    }',
         '"diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"],\n'
         f'      {shape_line("anesthesia")}\n    }}'),
        ('\n}\n\nQuestions.', f'\n}}\n\n{A8_WORDS_ANALYSIS}\n\nQuestions.'),  # R7-CLIN-1, then S2's eighth
        # repair (amended on purpose)
        (NEEDS_ANSWER_DX, NEEDS_ANSWER_NAMED),
        (ONCE_SENTENCE, ONCE_ANES),
    ])


def checker_rebuilt() -> str:
    return rebuilt(prompts.CHECKER_SYSTEM_DX, [
        GENERAL_SECTION_WORDS,
        (prompts._ASK, ask_anes(A5_NAMED)),
        (prompts._CLAIM, A7),
        (f'\n\n{prompts._INTERPRETATION}\n\n',
         f'\n\n{prompts._INTERPRETATION}\n\n{CHECKS_LABOR}\n\n'),  # S8's labor rule (amended on purpose)
        ('"correct_diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"]\n    }',
         '"correct_diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"],\n'
         f'      {shape_line("correct_anesthesia")}\n    }}'),
        ('"diagnosis_pointers": []}', f'"diagnosis_pointers": [], {shape_line("anesthesia")}}}'),
        ('\n}\n\nQuestions.', f'\n}}\n\n{A8_CHECKS_WORDS_ANALYSIS}\n\nQuestions.'),  # R7-CLIN-1, then S2's
        # eighth repair (amended on purpose)
    ])


def shape_of(text: str) -> dict:
    """The JSON shape a text gives, read as JSON: from 'Use this shape:' to the paragraph after it."""
    start = text.index('Use this shape:\n\n') + len('Use this shape:\n\n')
    return json.loads(text[start:text.index('\n}\n\n', start) + 2])


def built_from(source: str):
    """prompts.py's ``source`` executed afresh as a module of its own (never this process's studio.fable.prompts)."""
    module = types.ModuleType('prompts_afresh')
    exec(compile(source, str(SOURCE), 'exec'), module.__dict__)  # noqa: S102 - the module's own source, edited
    return module


class TheTextsAreTheDxTextsRebuiltTests(SimpleTestCase):
    def test_the_reader_s_text_is_the_dx_reader_s_with_exactly_the_plan_s_parts(self):
        self.assertEqual(prompts.READER_SYSTEM_ANES, reader_rebuilt())

    def test_the_checker_s_text_is_the_dx_checker_s_with_exactly_its_checks(self):
        self.assertEqual(prompts.CHECKER_SYSTEM_ANES, checker_rebuilt())

    def test_the_plan_s_words_are_in_each_text_once(self):
        # A1, A5 and A8 as S2's second clinical refutation amended them (the module's _A1, _A5 and _A8 stay S2's words,
        # each amended by one checked replacement: SecondRefutationRepairTests) - A5 as its third clinical re-attack
        # named the direction facts in it (ThirdRefutationRepairTests; amended on purpose) - and A3 and A8 as its fourth
        # repair sends them (FourthRepairTests; amended on purpose), A8 as its fifth repair did (FifthRepairTests;
        # amended on purpose), its sixth repair did (SixthRepairTests; amended on purpose), its seventh repair did
        # (SeventhRepairTests; amended on purpose) and its eighth repair now does (EighthRepairTests; amended on
        # purpose)
        for name, text in (('A1', A1_SENT), ('A2', A2), ('A3', A3_LABOR), ('A4', A4), ('A5', A5_READER_NAMED),
                           ('A6', A6), ('A7', A7), ('A8', A8_WORDS_ANALYSIS)):  # A3 as S8's repair sends it (amended on
                           # purpose: LaborTimeTests)
            with self.subTest(part=name):
                self.assertEqual(prompts.READER_SYSTEM_ANES.count(text), 1)
        for name, text in (('A1', A1), ('A2', A2), ('A3', A3), ('A4', A4), ('A5', A5), ('A6', A6), ('A7', A7),
                           ('A8', A8)):
            with self.subTest(constant=name):
                self.assertEqual(getattr(prompts, f'_{name}'), text)
        # the checker reads A5 and A7 as the reader does (the shared constants) - A5 with the clause the reader's status
        # meanings carry instead (S2-CLIN-2) - and the base-units sentence alone
        for text, count in ((A5_NAMED, 1), (A7, 1), (BASE_UNITS, 1), (A1_SENT, 0), (A2, 0), (A3_SENT, 0), (A4, 0),
                            (A6, 0), (A8_WORDS_ANALYSIS, 0), (A5_READER_NAMED, 0)):
            with self.subTest(checker=text[:40]):
                self.assertEqual(prompts.CHECKER_SYSTEM_ANES.count(text), count)
        self.assertEqual(prompts.READER_SYSTEM_ANES.count(A5_NAMED), 0)
        self.assertNotIn(BASE_UNITS, prompts.READER_SYSTEM_ANES)  # the reader is never told base units (settlement c)
        # S2's own A1, A5 and A8 are sent by neither text: each was replaced, never added to - nor the second repair's A5,
        # checks and needs_answer meaning, which named three of the four direction facts (R3-CLIN-1)
        for text in (A1, A5, A5_READER, A8, CHECKS, A8_CHECKS, A5_SENT, A5_READER_SENT, CHECKS_SENT, NEEDS_ANSWER_ANES,
                     A3, A8_SENT, A8_CHECKS_SENT, SECTION_WORD,  # the fourth repair's too (amended on purpose)
                     A8_WORDS, A8_CHECKS_WORDS, SECTION_WORDS_NAMED,  # and the fifth's (amended on purpose)
                     A8_WORDS_LED, A8_CHECKS_WORDS_LED, SECTION_WORDS_LED,  # and the sixth's (amended on purpose)
                     A8_WORDS_PRINCIPLE, A8_CHECKS_WORDS_PRINCIPLE, SECTION_PRINCIPLE,  # and the seventh's (amended
                     # on purpose)
                     A8_WORDS_LONGER, A8_CHECKS_WORDS_LONGER, SECTION_PRINCIPLE_LONGER,  # and the eighth's (amended
                     # on purpose)
                     A3_SENT, CHECKS_NAMED):  # and S8's (amended on purpose: LaborTimeTests)
            with self.subTest(replaced=text[:40]):
                self.assertNotIn(text, prompts.READER_SYSTEM_ANES)
                self.assertNotIn(text, prompts.CHECKER_SYSTEM_ANES)

    def test_the_named_sentences_are_replaced_never_added_to(self):
        for text in (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES):
            with self.subTest(text=text[:40]):
                self.assertNotIn(RELEASE_SENTENCE, text)
                self.assertNotIn(CLAIM_START, text)
                self.assertNotIn('Leave out a service the clinician performed', text)  # all of _CLAIM, A7's place
                self.assertNotIn(ONCE_SENTENCE, text)  # the reader's carries the two-provider exception (ONCE_ANES)
        self.assertNotIn('(a procedure report or visit note)', prompts.READER_SYSTEM_ANES)
        self.assertIn('List each diagnosis once.', prompts.READER_SYSTEM_ANES)  # the diagnoses' order stays
        # A5 stands where the release sentence stood: between the ask and what not to ask - the reader's ending at its
        # question (A5 naming the direction facts: R3-CLIN-1, amended on purpose)
        for text, a5 in ((prompts.READER_SYSTEM_ANES, A5_READER_NAMED), (prompts.CHECKER_SYSTEM_ANES, A5_NAMED)):
            self.assertIn(f"don't decide it yourself. {a5} Don't ask about what the code set", text)

    def test_principle_7_4_11_stays_the_ask_sentence_s_first(self):
        self.assertTrue(prompts._ASK.startswith(ASK_FIRST))
        self.assertTrue(prompts._ASK_ANES.startswith(ASK_FIRST))
        for text, a5 in ((prompts.READER_SYSTEM_ANES, A5_READER_NAMED), (prompts.CHECKER_SYSTEM_ANES, A5_NAMED)):
            self.assertTrue(ask_anes(a5).startswith(ASK_FIRST))
            self.assertEqual(text.count(ask_anes(a5)), 1)
            self.assertEqual(text.count(ASK_FIRST), 1)
        self.assertEqual(prompts._ASK_ANES, ask_anes(A5_NAMED))  # R3-CLIN-1 (amended on purpose)

    def test_the_new_paragraphs_stand_in_their_places(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        for text, paragraph in ((reader, f'{A2} {A3_LABOR} {A4} {A6}'), (checker, CHECKS_LABOR)):  # S8's labor rule
            # (amended on purpose)
            parts = text.split('\n\n')
            at = parts.index(paragraph)
            self.assertEqual(parts[at - 1], prompts._INTERPRETATION)
            self.assertTrue(parts[at + 1].startswith('Also '))  # the ICD-10-CM paragraph
            self.assertEqual(parts[at - 2], A7)
        for text, paragraph, after in ((reader, A8_WORDS_ANALYSIS, 'Questions. Write every question once'),  # S2's
                                       # eighth repair (amended on purpose)
                                       (checker, A8_CHECKS_WORDS_ANALYSIS,
                                        "Questions. The first coder's questions are given")):
            parts = text.split('\n\n')
            at = parts.index(paragraph)
            self.assertTrue(parts[at - 1].endswith('\n}'))  # right after the JSON shape
            self.assertTrue(parts[at + 1].startswith(after))


class GeneralSectionWordsLeftOutTests(SimpleTestCase):
    """The merge of main's release 4.7 into the anesthesia build (the lead's D1180, on D1153's CLIN-2): both DX texts
    carry release 4.7's section-word sentence once, and the anesthesia texts - built on them - leave it out by one
    checked replacement each, applied first: built afresh without that replacement, each would carry it once, beside
    its own principle."""

    def test_the_dx_texts_carry_it_and_the_anesthesia_texts_leave_it_out(self):
        for name in ('READER_SYSTEM_DX', 'CHECKER_SYSTEM_DX'):
            with self.subTest(name=name):
                self.assertEqual(getattr(prompts, name).count(prompts._MARKER_WORDS_SENTENCE), 1)
        for name in ('READER_SYSTEM_ANES', 'CHECKER_SYSTEM_ANES'):
            with self.subTest(name=name):
                self.assertNotIn(prompts._MARKER_WORDS_SENTENCE, getattr(prompts, name))
                self.assertEqual(getattr(prompts, name).count(prompts._SECTION_PRINCIPLE_ANALYSIS), 1)
        self.assertEqual(prompts._GENERAL_SECTION_WORDS, f' {prompts._MARKER_WORDS_SENTENCE}')

    def test_without_the_one_replacement_each_anesthesia_text_would_carry_it(self):
        source = SOURCE.read_text(encoding='utf-8')
        swap = "    (_GENERAL_SECTION_WORDS, ''),\n"
        self.assertEqual(source.count(swap), 2)  # one in each text's list, first
        without = built_from(source.replace(swap, ''))
        for name in ('READER_SYSTEM_ANES', 'CHECKER_SYSTEM_ANES'):
            with self.subTest(name=name):
                carried = getattr(without, name)
                self.assertEqual(carried.count(without._MARKER_WORDS_SENTENCE), 1)
                self.assertEqual(carried.count(without._SECTION_PRINCIPLE_ANALYSIS), 1)
                self.assertEqual(carried.replace(f' {without._MARKER_WORDS_SENTENCE}', '', 1), getattr(prompts, name))


class UnchangedTests(SimpleTestCase):
    def test_the_dx_texts_release_2_s_and_the_shared_constants_are_as_they_were(self):
        for name, digest in UNCHANGED.items():
            with self.subTest(name=name):
                self.assertEqual(sha256(getattr(prompts, name)), digest)

    def test_the_two_texts_are_pinned(self):
        for name, digest in ANESTHESIA_TEXTS.items():
            with self.subTest(name=name):
                self.assertEqual(sha256(getattr(prompts, name)), digest)

    def test_no_other_text_holds_any_of_it(self):
        # D-X-41: release 2's and the DX texts carry no anesthesia word
        for name in ('READER_SYSTEM', 'CHECKER_SYSTEM', 'READER_SYSTEM_DX', 'CHECKER_SYSTEM_DX'):
            with self.subTest(name=name):
                self.assertNotIn('anesthe', getattr(prompts, name).casefold())

    def test_the_listing_keys(self):
        self.assertEqual(prompts.LISTING_KEYS_ANES, prompts.LISTING_KEYS_DX + ('anesthesia',))
        self.assertEqual(prompts.LISTING_KEYS_DX, prompts.LISTING_KEYS + ('diagnosis_pointers',))


class AnchorsAreCheckedAtImportTests(SimpleTestCase):
    def test_anchored_refuses_an_anchor_found_other_than_once(self):
        self.assertEqual(prompts.anchored('a b c', [('b', 'B'), ('c', 'C')]), 'a B C')
        for text, anchor, found in (('a c', 'b', 0), ('a b b', 'b', 2)):
            with self.subTest(text=text), self.assertRaises(AssertionError) as caught:
                prompts.anchored(text, [(anchor, 'B')])
            self.assertIn(f'found {found} times, not once', str(caught.exception))
        # a later anchor is read in the text as the earlier swaps left it
        with self.assertRaises(AssertionError):
            prompts.anchored('a b', [('b', 'c c'), ('c', 'd')])

    def test_the_module_imports_as_it_is(self):
        module = built_from(SOURCE.read_text(encoding='utf-8'))
        self.assertEqual((module.READER_SYSTEM_ANES, module.CHECKER_SYSTEM_ANES),
                         (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES))

    def test_a_dx_text_that_loses_or_repeats_an_anchor_fails_the_import(self):
        source = SOURCE.read_text(encoding='utf-8')

        def edited(literal, old, new):  # ``old`` replaced once in the source of the DX text ``literal``, which runs to
            # the next assignment at the start of a line
            start = source.index(f'\n{literal} = """')
            end = re.compile(r'^[A-Z_]+ = ', re.M).search(source, start + 2).start()
            at = source.index(old, start)
            self.assertLess(at, end)
            return source[:at] + new + source[at + len(old):]
        cases = {
            # the reader's document sentence, rewritten: its anchor lost
            'the document sentence lost': ('READER_SYSTEM_DX', '(a procedure report or visit note)',
                                           '(a procedure report)'),
            # "List each code once." doubled in the reader's status meanings
            'the once sentence doubled': ('READER_SYSTEM_DX', 'List each code once.',
                                          'List each code once. List each code once.'),
            # the checker's missed code without its pointers' anchor
            'the missed code anchor lost': ('CHECKER_SYSTEM_DX', '"diagnosis_pointers": []}', '"diagnosis_pointers": [ ]}'),
            # the claim paragraph written twice in the checker
            'the checker\'s claim doubled': ('CHECKER_SYSTEM_DX', '""" + _CLAIM + """',
                                              '""" + _CLAIM + """\n\n""" + _CLAIM + """'),
            # S2's clinical refutation's anchors in the reader: the needs_answer meaning's end, rewritten (S2-CLIN-2),
            # and the document_kind example, written twice
            'the needs_answer meaning\'s end lost': ('READER_SYSTEM_DX', 'nothing to add; the questions',
                                                     'nothing to add: the questions'),
            'the document_kind example doubled': (
                'READER_SYSTEM_DX', '"document_kind": "short description, for example \'EGD and colonoscopy procedure '
                                    'report\'",',
                '"document_kind": "short description, for example \'EGD and colonoscopy procedure report\'", "kind": '
                '"short description, for example \'EGD and colonoscopy procedure report\'",'),
        }
        for name, (literal, old, new) in cases.items():
            with self.subTest(case=name):
                changed = edited(literal, old, new)
                self.assertNotEqual(changed, source)
                with self.assertRaises(AssertionError) as caught:
                    built_from(changed)
                self.assertIn('the anesthesia texts are built on', str(caught.exception))


class OutputContractTests(SimpleTestCase):
    def test_the_contract_s_values_are_the_plan_s(self):
        self.assertEqual(list(prompts.ANESTHESIA_FIELDS), FIELDS)
        self.assertEqual(' | '.join(prompts.ANESTHESIA_KINDS), SHAPE['kind'])
        self.assertEqual(f'{PROVIDER_ROLE}: ' + ' | '.join(prompts.ANESTHESIA_PROVIDERS), SHAPE['provider'])
        self.assertEqual(' | '.join(prompts.ANESTHETIC_MODES), SHAPE['mode'])
        self.assertEqual((prompts.ANESTHESIA_BLOCK, prompts.CORRECT_ANESTHESIA), ('anesthesia', 'correct_anesthesia'))

    def test_each_reader_code_carries_the_block_in_its_shape(self):
        shape = shape_of(prompts.READER_SYSTEM_ANES)
        (code,) = shape['codes']
        self.assertEqual(list(code['anesthesia']), FIELDS)
        self.assertEqual(code['anesthesia'], SHAPE)
        # and the DX reader's shape is its own, with no block
        self.assertNotIn('anesthesia', shape_of(prompts.READER_SYSTEM_DX)['codes'][0])
        self.assertEqual({key: value for key, value in code.items() if key != 'anesthesia'},
                         shape_of(prompts.READER_SYSTEM_DX)['codes'][0])

    def test_each_review_carries_correct_anesthesia_and_each_missed_code_the_block(self):
        shape = shape_of(prompts.CHECKER_SYSTEM_ANES)
        (review,), (missed,) = shape['reviews'], shape['missed_codes']
        self.assertEqual(review['correct_anesthesia'], SHAPE)
        self.assertEqual(missed['anesthesia'], SHAPE)
        self.assertNotIn('anesthesia', review)
        self.assertNotIn('correct_anesthesia', missed)
        dx = shape_of(prompts.CHECKER_SYSTEM_DX)
        self.assertEqual({key: value for key, value in review.items() if key != 'correct_anesthesia'}, dx['reviews'][0])
        self.assertEqual({key: value for key, value in missed.items() if key != 'anesthesia'}, dx['missed_codes'][0])
        for key in ('diagnosis_reviews', 'missed_diagnoses', 'questions'):
            self.assertEqual(shape[key], dx[key])


class HouseStyleTests(SimpleTestCase):
    def new_words(self) -> dict:
        """What this step wrote in its own words: the checker's checks (but the plan's base-units sentence), its A8,
        and the shape's values; the sentences S2's clinical refutation wrote in the reader; those its second wrote in
        both texts; and those its third clinical re-attack wrote (R3-CLIN-1), each as the texts send it."""
        return {'checks': CHECKS_LABOR.replace(BASE_UNITS, ''), 'A8 checks': A8_CHECKS_SENT, 'shape': json.dumps(SHAPE),
                'needs_answer': NEEDS_ANSWER_NAMED, 'once': ONCE_ANES, 'document_kind': DOCUMENT_KIND_ANES,
                'A1 source': A1_SOURCE_SENT, 'agree': AGREE_SENT, 'A5 trainee': A5_SENT, 'A8 minutes': A8_SENT,
                'A5 named': A5_NAMED, 'pricing named': PRICING_NAMED, 'section words': SECTION_WORDS_NAMED,
                'section words led': SECTION_WORDS_LED,  # S2's fifth repair, R5-CLIN-2
                'section principle': SECTION_PRINCIPLE,  # S2's sixth repair, R6-CLIN-1 and R6-CLIN-2
                'section principle longer': SECTION_PRINCIPLE_LONGER,  # S2's seventh repair, R7-CLIN-1
                'section principle analysis': SECTION_PRINCIPLE_ANALYSIS,  # S2's eighth repair (D1096)
                'labor time': LABOR_TIME}  # S8's repair (D1176 (6))

    def test_no_sentence_this_step_wrote_names_a_modifier_a_code_or_an_example(self):
        for name, text in self.new_words().items():
            with self.subTest(part=name):
                # the shape's two-capital words are its formats' (HH:MM, YYYY-MM-DD), never a modifier; and the
                # section-word sentence's (S2's fourth repair) is a section marker's word, the texts' own (DX D<n>)
                exempt = {'shape': {'HH', 'MM', 'DD'}, 'section words': {prompts.DX_MARK},
                          'section words led': {prompts.DX_MARK},
                          'section principle': {prompts.DX_MARK},
                          'section principle longer': {prompts.DX_MARK},
                          'section principle analysis': {prompts.DX_MARK}}.get(name, set())
                self.assertEqual(set(MODIFIER_WORD.findall(text)) - exempt, set())
                self.assertEqual(CODE_WORD.findall(text), [])
                for words in EXAMPLE_WORDS:
                    self.assertNotIn(words, text)

    def test_the_plan_s_words_name_no_modifier_or_code_and_a3_alone_gives_an_example(self):
        for name, text in (('A1', A1), ('A2', A2), ('A3', A3), ('A4', A4), ('A5', A5), ('A5 reader', A5_READER),
                           ('A6', A6), ('A7', A7), ('A8', A8), ('base units', BASE_UNITS), ('A1 sent', A1_SENT),
                           ('A5 sent', A5_SENT), ('A5 reader sent', A5_READER_SENT), ('A8 sent', A8_SENT),
                           ('A5 named', A5_NAMED), ('A5 reader named', A5_READER_NAMED), ('A3 sent', A3_SENT)):
            with self.subTest(part=name):
                self.assertEqual(MODIFIER_WORD.findall(text), [])
                self.assertEqual(CODE_WORD.findall(text), [])
                examples = [words for words in EXAMPLE_WORDS if words in text]
                self.assertEqual(examples, ['such as'] if name == 'A3' else [])


def block_shapes(text: str) -> list:
    """Each anesthesia block a text's JSON shape gives: the reader's code's, or the checker's review's correct_anesthesia
    and its missed code's anesthesia."""
    shape = shape_of(text)
    if 'codes' in shape:
        return [shape['codes'][0]['anesthesia']]
    return [shape['reviews'][0]['correct_anesthesia'], shape['missed_codes'][0]['anesthesia']]


class RefutationRepairTests(SimpleTestCase):
    """S2's clinical refutation, one test a repair, each on the texts as sent: each fails on S2's texts (the fails-before
    run) and on the mutation that puts its defect back."""

    def test_s2_clin_2_the_reader_gives_the_direction_facts_order_once_in_its_status_meanings(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        # the needs_answer meaning carries A5's exception, in the status meanings' paragraph, after ready's - the
        # direction facts referred to by their name, the whole set (S2's third clinical re-attack, R3-CLIN-1; amended on
        # purpose: it named three of the four)
        self.assertEqual(reader.count(NEEDS_ANSWER_NAMED), 1)
        self.assertNotIn(NEEDS_ANSWER_DX, reader)
        (paragraph,) = [part for part in reader.split('\n\n') if part.startswith('Status meanings. ')]
        self.assertIn(f'and a human coder can approve it. {NEEDS_ANSWER_NAMED} "not_supported": ', paragraph)
        # said once: the reader's A5 ends at its question, so no other sentence orders a line's status for them
        self.assertEqual(reader.count('until the office answers'), 1)
        self.assertNotIn(A5_ORDER, reader)
        self.assertIn("ask them in one question. Don't ask about what the code set", reader)
        # in the reader alone: the DX reader's meaning as it was, and the checker - no status meanings - keeps A5's clause
        self.assertEqual(prompts.READER_SYSTEM_DX.count(NEEDS_ANSWER_DX), 1)
        self.assertNotIn('Status meanings.', checker)
        self.assertEqual(checker.count(A5_ORDER), 1)

    def test_s2_clin_3_the_provider_is_the_role_the_record_names_and_no_sentence_forbids_it(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        # A1 and the checker's agree sentence: the role of the clinician the line is for, as the record names them - as
        # R2-CLIN-4 rewrote both sentences around it (amended on purpose: the second clinical refutation)
        self.assertIn('the anesthetic, its times and the role of the clinician each line is for, as the record names '
                      'them, come only from the anesthesia record.', reader)
        self.assertIn('and its details - the anesthetic, its times and the role of the clinician the line is for, as the '
                      'record names them - come only from the anesthesia record;', checker)
        # the checker disputes a pricing modifier resting on the direction facts the office has not answered, never a
        # role the record names; no sentence calls reading a provider from the record a fault - the direction facts
        # referred to by their name, the whole set (S2's third clinical re-attack, R3-CLIN-1; amended on purpose: the
        # sentence named three of the four)
        self.assertIn('Disagree with a pricing modifier that rests on the direction facts before the office answers '
                      'them, and with a line that depends on them and is ready before the office answers, never with '
                      'the role of the clinician a line is for, as the record names them;', checker)
        for text in (reader, checker):
            with self.subTest(text=text[:40]):
                self.assertNotIn('reads from the record who personally performed', text)
                self.assertNotIn('its provider', text)
                # the direction facts stay the office's answers, never read from the record (ruling R3 (e))
                self.assertEqual(text.count('never read these from the record, even when it seems to say'), 1)
                # each shape's provider: that role, its values the contract's, the assistant's written out
                for block in block_shapes(text):
                    self.assertEqual(block['provider'], f'{PROVIDER_ROLE}: {PROVIDER_VALUES}')
                self.assertEqual(re.findall(r'(?<![A-Za-z_])aa(?![A-Za-z_])', text), [])
        self.assertEqual(prompts.ANESTHESIA_PROVIDERS, tuple(PROVIDER_VALUES.split(' | ')))

    def test_s2_clin_4_both_shapes_give_minutes_as_a_number(self):
        for text in (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES):
            with self.subTest(text=text[:40]):
                for block in block_shapes(text):
                    self.assertIs(type(block['minutes']), int)  # unquoted, as the DX shape writes "units": 1
                    self.assertEqual(block['minutes'], shape_of(prompts.READER_SYSTEM_DX)['codes'][0]['units'])
                self.assertNotIn('"minutes": "', text)

    def test_s2_clin_5_a1_is_scoped_to_the_anesthesia_code_and_its_details(self):
        # amended on purpose by S2's second clinical refutation (R2-CLIN-4): A1's scoped sentence now says where the
        # anesthesia code and its details each come from (SecondRefutationRepairTests); A1 still never scopes all coding
        reader = prompts.READER_SYSTEM_ANES
        self.assertIn(f' {A1_SOURCE_SENT} ', reader)
        self.assertNotIn('Code only from the anesthesia record', reader)
        # the diagnosis rules stay as they are: each text's ICD-10-CM paragraph is its DX text's, the first-listed rule
        # among them
        for text, dx in ((reader, prompts.READER_SYSTEM_DX), (prompts.CHECKER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_DX)):
            with self.subTest(text=text[:40]):
                (paragraph,) = [part for part in text.split('\n\n') if part.startswith('Also ')]
                self.assertEqual([part for part in dx.split('\n\n') if part.startswith('Also ')], [paragraph])
                self.assertEqual(paragraph.count('for a procedure, its reason, or the confirmed postoperative diagnosis '
                                                 'when it differs'), 1)

    def test_one_sentence_lists_each_code_once_with_the_two_provider_exception(self):
        # the lead's decision on S2's own deviation: one sentence carries both, where the DX reader's "List each code
        # once." stands, and A5 no longer says it - no rule said twice, in either text
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        self.assertEqual(reader.count(ONCE_ANES), 1)
        self.assertIn(f'list only close calls, with the reason. {ONCE_ANES} The same meanings hold for each diagnosis.',
                      reader)
        self.assertEqual(reader.count('once for each'), 1)
        self.assertEqual(checker.count('once for each'), 1)  # its checks' own
        for text in (reader, checker):
            self.assertNotIn('When two anesthesia providers each bill the anesthetic', text)

    def test_the_reader_s_document_kind_gives_no_example(self):
        reader = prompts.READER_SYSTEM_ANES
        self.assertEqual(shape_of(reader)['document_kind'], DOCUMENT_KIND_ANES)
        self.assertNotIn('EGD', reader)
        self.assertNotIn('for example', reader)
        self.assertEqual(shape_of(prompts.READER_SYSTEM_DX)['document_kind'], DOCUMENT_KIND_DX)  # the DX reader's stays


def sentences(text: str) -> list:
    """``text``'s sentences: cut at a full stop or a semicolon before a capital, a quote or a bracket, line breaks read as
    spaces."""
    return [part for part in re.split(r'(?<=[.;])\s+(?=[A-Z"(])', text.replace('\n', ' ')) if part.strip()]


class SecondRefutationRepairTests(SimpleTestCase):
    """S2's second clinical refutation (the lead's Clarification 2, D1055 and D1056), one test a repair, each on the texts
    as sent: each fails on the texts S2's first repair left (the fails-before run) and on the mutation that puts its
    defect back. Every change is S2's words with exactly one checked replacement, made at import."""

    def test_r2_clin_3_a5_adds_any_trainee_s_part_in_both_texts_said_once_and_no_value_is_a_trainee_s(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        for text, a5 in ((reader, A5_READER_NAMED), (checker, A5_NAMED)):
            with self.subTest(text=text[:40]):
                # A5's facts the office answers, never read from the record: the trainee's part last among them - the
                # set named the direction facts (S2's third clinical re-attack, R3-CLIN-1; amended on purpose)
                self.assertEqual(text.count(a5), 1)
                self.assertIn("whether every condition of medical direction was met, and any trainee's part): never read "
                              'these from the record, even when it seems to say; ask them in one question', text)
                # said once: A5 alone names it - the needs_answer meaning and the pricing-modifier sentence refer to
                # the whole set by its name (R3-CLIN-1; amended on purpose: they named three of the four)
                self.assertEqual(text.count('trainee'), 1)
                (said,) = [sentence for sentence in sentences(text) if 'trainee' in sentence]
                self.assertTrue(said.startswith('Once the office has nothing to add, decide it yourself'))
                # no provider value is a trainee's, in any block of either shape
                for block in block_shapes(text):
                    self.assertEqual(block['provider'], f'{PROVIDER_ROLE}: {PROVIDER_VALUES}')
                for value in ('resident', 'student'):
                    self.assertNotIn(value, text)
        self.assertIn(NEEDS_ANSWER_NAMED, reader)
        self.assertEqual(prompts.ANESTHESIA_PROVIDERS,
                         ('anesthesiologist', 'crna', 'anesthesiologist_assistant', 'not_documented'))

    def test_r2_clin_4_the_code_is_chosen_from_the_procedure_done_its_details_come_from_the_record(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        self.assertEqual(reader.count(f' {A1_SOURCE_SENT} '), 1)
        self.assertEqual(reader.count(A1_SENT), 1)
        self.assertEqual(checker.count(f'\n\n{AGREE_SENT} a procedure note alone, or a record of sedation given by the '
                                       'doctor doing the procedure, supports none. Disagree with an anesthesia code not '
                                       'chosen from the procedure done and where, by the code descriptors'), 1)
        # no sentence is left that a code chosen from the procedure note's procedure must break: none takes the
        # anesthesia code, or says it is supported, only from the anesthesia record
        for text in (reader, checker):
            with self.subTest(text=text[:40]):
                for gone in ('Take the anesthesia code', 'anesthesia code and its details only from',
                             'the anesthesia record supports it', 'Code only from the anesthesia record'):
                    self.assertNotIn(gone, text)
                for sentence in sentences(text):
                    if 'anesthesia code' in sentence and 'record' in sentence:
                        self.assertTrue('procedure done and where' in sentence or 'is not one' in sentence
                                        or sentence.startswith('Choose the anesthesia code'), sentence)
                self.assertEqual(text.count('the note of the procedure sent with the record may show'), 1)
                self.assertEqual(text.count('come only from the anesthesia record'), 1)

    def test_minutes_are_a_whole_number_on_a_time_line_and_null_on_any_other(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        # A8 as S2's fourth repair sends it, its section-word sentence named (amended on purpose) - and as its fifth
        # repair did, the sentence naming the shared reader's other leads too (R5-CLIN-2; amended on purpose), as its
        # sixth repair did, the sentence a principle (R6-CLIN-1 and R6-CLIN-2; amended on purpose), as its seventh
        # repair did, the principle with the longer-word clause back (R7-CLIN-1; amended on purpose), and as its eighth
        # repair does, the principle speaking of analysis lines only (the lead's D1096; amended on purpose)
        self.assertEqual(reader.count(A8_WORDS_ANALYSIS), 1)
        self.assertEqual(checker.count(A8_CHECKS_WORDS_ANALYSIS), 1)
        for text in (reader, checker):
            with self.subTest(text=text[:40]):
                self.assertEqual(text.count('a whole number'), 1)
                self.assertEqual(text.count('on any other line, minutes are null'), 1)
                for block in block_shapes(text):  # the shape keeps its number form
                    self.assertIs(type(block['minutes']), int)

    def test_each_change_is_s2_s_words_with_exactly_one_checked_replacement(self):
        self.assertTrue(CHECKS.startswith(AGREE))
        for name, before, anchor, replacement, after in (
                ('_A1_SENT', A1, A1_SOURCE, A1_SOURCE_SENT, A1_SENT),
                ('_A5_SENT', A5, ', and whether every condition of medical direction was met: never read these',
                 ", whether every condition of medical direction was met, and any trainee's part: never read these",
                 A5_SENT),
                ('_A8_SENT', A8, 'give its minutes in its anesthesia details and leave units null.',
                 'give its minutes in its anesthesia details, a whole number, and leave units null; on any other line, '
                 'minutes are null.', A8_SENT),
                ('_ANESTHESIA_CHECKS_SENT', CHECKS, AGREE, AGREE_SENT, CHECKS_SENT),
                ('_A8_CHECKS_SENT', A8_CHECKS, 'its minutes belong in its anesthesia details and its units are null:',
                 'its minutes belong in its anesthesia details, a whole number, and its units are null; on any other '
                 'line, minutes are null:', A8_CHECKS_SENT)):
            with self.subTest(part=name):
                self.assertEqual(before.count(anchor), 1)
                self.assertEqual(before.replace(anchor, replacement), after)
                self.assertEqual(getattr(prompts, name), after)
        # the reader's A5 as the third clinical re-attack sends it, named (R3-CLIN-1; amended on purpose)
        self.assertEqual(prompts._A5_READER, A5_READER_NAMED)

    def test_an_s2_sentence_that_loses_or_repeats_its_anchor_fails_the_import(self):
        source = SOURCE.read_text(encoding='utf-8')

        def edited(name, old, new):  # ``old`` replaced once inside the assignment of ``name``, which runs to the next
            # line that starts at the margin
            start = source.index(f'\n{name} = (')
            end = re.compile(r'^\S', re.M).search(source, start + 2).start()
            at = source.index(old, start)
            self.assertLess(at, end)
            return source[:at] + new + source[at + len(old):]
        cases = {
            "A1's source sentence lost": ('_A1', 'Take the anesthesia code and its details', 'Take every code and its '
                                          'details'),
            "A5's facts' end lost": ('_A5', '"directed or supervised the anesthesia, the most cases directed at once '
                                     'across all patients and payers, and "',
                                     '"directed or supervised the anesthesia, the most cases directed at once '
                                     'across all patients and payers, or "'),
            "A8's minutes sentence lost": ('_A8', 'give its minutes in its anesthesia details and leave units null.',
                                           'give its minutes in its anesthesia details; leave units null.'),
            "the agree sentence's anchor lost": ('_ANESTHESIA_CHECKS', 'only when the anesthesia record supports it and '
                                                 'its details', 'only when the anesthesia record supports it and all '
                                                 'its details'),
            "the checker's A8 anchor doubled": ('_A8_CHECKS', '"disagree with a line that gives them otherwise, and ',
                                                '"disagree with a line that says its minutes belong in its anesthesia '
                                                'details and its units are null: and with a line that gives them '
                                                'otherwise, and '),
        }
        for case, (name, old, new) in cases.items():
            with self.subTest(case=case):
                changed = edited(name, old, new)
                self.assertNotEqual(changed, source)
                with self.assertRaises(AssertionError) as caught:
                    built_from(changed)
                self.assertIn('the anesthesia texts are built on', str(caught.exception))


class ThirdRefutationRepairTests(SimpleTestCase):
    """S2's third clinical re-attack (the lead's D1057), R3-CLIN-1, on the texts as sent: the facts the office answers -
    who personally performed, directed or supervised the anesthesia, the most cases directed at once across all patients
    and payers, whether every condition of medical direction was met, and any trainee's part - are one set, the
    direction facts, named in full once in each text, in A5, and every other sentence that refers to them refers to that
    whole set by its name, so each of the four gets the same order. Each test fails on the texts the second repair left
    (the fails-before run: the needs_answer meaning and the pricing-modifier check named three of the four, so a line
    resting on a trainee's part was given two orders) and on the mutation that puts three back. Every change is the
    second repair's words with exactly one checked replacement, made at import."""

    MEMBERS = ('who personally performed, directed or supervised the anesthesia',
               'the most cases directed at once across all patients and payers',
               'whether every condition of medical direction was met', "any trainee's part")
    # the words any sentence naming one of the four, apart from the set, would hold
    MEMBER_WORDS = ('personally performed', 'supervised', 'cases directed', 'medical direction', 'trainee')

    def test_r3_clin_1_the_set_is_named_in_full_once_in_each_text_in_a5(self):
        for text, a5 in ((prompts.READER_SYSTEM_ANES, A5_READER_NAMED), (prompts.CHECKER_SYSTEM_ANES, A5_NAMED)):
            with self.subTest(text=text[:40]):
                self.assertEqual(text.count(a5), 1)
                self.assertEqual(text.count(f'{DIRECTION_FACTS_NAME} ({DIRECTION_FACTS}): never read these from the '
                                            'record, even when it seems to say; ask them in one question'), 1)
                for member in self.MEMBERS:  # each of the four once in the text, in the set's one naming
                    self.assertIn(member, DIRECTION_FACTS)
                    self.assertEqual(text.count(member), 1, member)
                for words in self.MEMBER_WORDS:  # and no sentence names one apart from the set
                    self.assertEqual(text.count(words), 1, words)
                (naming,) = [sentence for sentence in sentences(text)
                             if any(words in sentence for words in self.MEMBER_WORDS)]
                self.assertTrue(naming.startswith('Once the office has nothing to add, decide it yourself'), naming)

    def test_r3_clin_1_every_other_sentence_refers_to_the_whole_set_by_its_name(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        # the reader's needs_answer meaning and the checker's pricing-modifier check: the set by its name, no member
        for text, sentence in ((reader, NEEDS_ANSWER_NAMED), (checker, PRICING_NAMED)):
            with self.subTest(sentence=sentence[:40]):
                self.assertEqual(text.count(sentence), 1)
                self.assertIn(DIRECTION_FACTS_NAME, sentence)
                self.assertEqual([words for words in self.MEMBER_WORDS if words in sentence], [])
                self.assertEqual(text.count(DIRECTION_FACTS_NAME), 2)  # A5's naming, and this sentence
        # every sentence that orders a line until, or before, the office answers refers to the set by its name - A5's
        # own among them, which names it in full
        for text in (reader, checker):
            for sentence in sentences(text):
                if 'office answers' in sentence or 'office has not answered' in sentence:
                    with self.subTest(sentence=sentence[:60]):
                        self.assertIn(DIRECTION_FACTS_NAME, sentence)
        # the second repair's sentences that named three of the four are sent by neither text
        for gone in (NEEDS_ANSWER_ANES, PRICING, NEEDS_ANSWER_FACTS, 'facts the office has not answered'):
            with self.subTest(gone=gone[:40]):
                self.assertNotIn(gone, reader)
                self.assertNotIn(gone, checker)

    def test_each_change_is_the_second_repair_s_words_with_exactly_one_checked_replacement(self):
        for name, before, anchor, replacement, after in (
                ('_A5_NAMED', A5_SENT, DIRECTION_FACTS, f'{DIRECTION_FACTS_NAME} ({DIRECTION_FACTS})', A5_NAMED),
                ('_ANESTHESIA_CHECKS_NAMED', CHECKS_SENT, PRICING, PRICING_NAMED, CHECKS_NAMED)):
            with self.subTest(part=name):
                self.assertEqual(before.count(anchor), 1)
                self.assertEqual(before.replace(anchor, replacement), after)
                self.assertEqual(getattr(prompts, name), after)
        self.assertEqual(NEEDS_ANSWER_ANES.count(NEEDS_ANSWER_FACTS), 1)
        self.assertEqual(NEEDS_ANSWER_ANES.replace(NEEDS_ANSWER_FACTS, DIRECTION_FACTS_NAME), NEEDS_ANSWER_NAMED)
        self.assertEqual(prompts._NEEDS_ANSWER_END_NAMED,
                         'nothing to add - or, for the direction facts, until the office answers them; the questions')
        # the module's own anchors, each found once in the words it amends, and the second repair's words kept
        for words, anchor in ((prompts._A5_SENT, prompts._DIRECTION_FACTS),
                              (prompts._NEEDS_ANSWER_END_ANES, prompts._NEEDS_ANSWER_FACTS),
                              (prompts._ANESTHESIA_CHECKS_SENT, prompts._PRICING_FACTS)):
            with self.subTest(anchor=anchor[:40]):
                self.assertEqual(words.count(anchor), 1)
        self.assertEqual((prompts._DIRECTION_FACTS_NAME, prompts._DIRECTION_FACTS),
                         (DIRECTION_FACTS_NAME, DIRECTION_FACTS))
        self.assertEqual((prompts._A5_SENT, prompts._ANESTHESIA_CHECKS_SENT), (A5_SENT, CHECKS_SENT))
        self.assertEqual((prompts._A5_READER, prompts._ASK_ANES), (A5_READER_NAMED, ask_anes(A5_NAMED)))

    def test_an_anchor_the_set_is_named_on_that_is_lost_or_repeated_fails_the_import(self):
        source = SOURCE.read_text(encoding='utf-8')

        def edited(name, old, new):  # ``old`` replaced once inside the assignment of ``name``, which runs to the next
            # line that starts at the margin
            start = source.index(f'\n{name} = (')
            end = re.compile(r'^\S', re.M).search(source, start + 2).start()
            at = source.index(old, start)
            self.assertLess(at, end)
            return source[:at] + new + source[at + len(old):]
        cases = {
            "A5's facts lost": ('_DIRECTION_FACTS', 'the most cases directed at once ', 'the most cases directed '),
            "the needs_answer meaning's facts lost": ('_NEEDS_ANSWER_FACTS', 'the most cases directed at ',
                                                      'the most cases directed, at '),
            # the anchor cut to 'the office', which the checks hold twice
            "the pricing-modifier check's facts found twice": (
                '_PRICING_FACTS', "'condition of medical direction was met - and')",
                "'condition of medical direction was met - and')[6:16]"),
        }
        for case, (name, old, new) in cases.items():
            with self.subTest(case=case):
                changed = edited(name, old, new)
                self.assertNotEqual(changed, source)
                with self.assertRaises(AssertionError) as caught:
                    built_from(changed)
                self.assertIn('the anesthesia texts are built on', str(caught.exception))


class FourthRepairTests(SimpleTestCase):
    """S2's fourth repair (the lead's decisions after the third repair's re-attack), on the texts as sent, each change the
    third repair's words with exactly one checked replacement made at import: the section-word sentence (D1060) and A3's
    example out (R4-CLIN-4). Each test fails on the texts the third repair left (the fails-before run) and on the
    mutation that puts its words back."""

    @staticmethod
    def format_words(text):
        """The words the marker formats of ``text`` write: each line the text says holds exactly a `WORD ...`."""
        return re.findall(r'holds exactly `([A-Z]+)', text)

    def test_the_section_word_sentence_names_every_marker_s_word_as_the_marker_formats_write_them(self):
        # D1060: pair A's c1t answered round - its checker began an analysis bullet "- **Line role and form:**", which
        # the section reader reads as a marker-like line that is no marker, and every diagnosis went to a person. The
        # sentence names the words, in both texts, in place of the class the third repair named
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        written = self.format_words(prompts.READER_SYSTEM_DX) + self.format_words(prompts.CHECKER_SYSTEM_DX)
        self.assertEqual(sorted(set(written)), sorted(['LINE', 'DX', 'END', 'REVIEW', 'MISSED', 'DXREVIEW', 'DXMISSED']))
        named = re.search(r"section marker's word - (.*) - in any letter case", SECTION_WORDS_NAMED).group(1)
        words = named.replace(' or ', ', ').split(', ')
        # each word as the texts' marker formats write it, once: every word the shared section reader reads as a
        # marker's (studio.fable.result, D-X-83), which reads them in either answer - so both texts name all seven
        self.assertEqual(sorted(words), sorted(set(written)))
        self.assertEqual(len(words), len(set(words)))
        self.assertEqual(set(words), set(result._SECTION_WORDS))
        self.assertEqual(words, [prompts.READER_MARK, prompts.DX_MARK, prompts.CHECKER_MARK, prompts.MISSED_MARK,
                                 prompts.DX_REVIEW_MARK, prompts.DX_MISSED_MARK, prompts.END_MARK])
        # S2's fifth repair (R5-CLIN-2; amended on purpose), then its sixth (R6-CLIN-1 and R6-CLIN-2; amended on
        # purpose), its seventh (R7-CLIN-1; amended on purpose) and its eighth (the lead's D1096; amended on purpose):
        # the texts send the sentence as the eighth repair left it - these words named as here, in a principle that
        # lists no lead form and speaks of analysis lines only (EighthRepairTests)
        for text, a8 in ((reader, A8_WORDS_ANALYSIS), (checker, A8_CHECKS_WORDS_ANALYSIS)):
            with self.subTest(text=text[:40]):
                self.assertEqual(text.count(SECTION_PRINCIPLE_ANALYSIS), 1)
                self.assertTrue(a8.endswith(SECTION_PRINCIPLE_ANALYSIS))  # A8's last sentence, in its place
                self.assertNotIn(SECTION_WORD, text)
                self.assertNotIn(SECTION_WORDS_NAMED, text)
                for part in ('in any letter case', 'even after a dash, a number, a bullet or emphasis',
                             'unless the line is that marker itself', 'No analysis line, bullet, label or heading'):
                    self.assertIn(part, SECTION_WORDS_NAMED)
        # the words are read from the marker constants, never written a second time in the module
        self.assertEqual(prompts._SECTION_WORDS_NAMED, SECTION_WORDS_NAMED)
        self.assertEqual(prompts._SECTION_WORDS, tuple(words))

    def test_r4_clin_4_a3_gives_no_example_and_no_sentence_the_texts_add_gives_one(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        self.assertEqual(reader.count(A3_LABOR), 1)  # A3 as S8's repair sends it (amended on purpose)
        for text in (reader, checker):
            with self.subTest(text=text[:40]):
                self.assertNotIn('end of surgery', text)
                self.assertNotIn('arrival in recovery', text)
        # the example words the anesthesia texts hold are the DX texts' own sentences', kept: none added
        for anes, dx in ((reader, prompts.READER_SYSTEM_DX), (checker, prompts.CHECKER_SYSTEM_DX)):
            for words in EXAMPLE_WORDS:
                with self.subTest(words=words, text=anes[:40]):
                    self.assertLessEqual(anes.count(words), dx.count(words))
        # the checker's matching check names none, as before
        self.assertIn('Disagree with a time not read exactly as written - one constructed, rounded or taken from another '
                      'event - and with minutes', checker)
        self.assertEqual(prompts._A3, A3)  # the plan's words kept; the text sends them less the example

    def test_each_change_is_the_third_repair_s_words_with_exactly_one_checked_replacement(self):
        for name, before, anchor, replacement, after in (
                ('_A8_WORDS', A8_SENT, SECTION_WORD, SECTION_WORDS_NAMED, A8_WORDS),
                ('_A8_CHECKS_WORDS', A8_CHECKS_SENT, SECTION_WORD, SECTION_WORDS_NAMED, A8_CHECKS_WORDS),
                ('_ANESTHESIA_READER_TIMES', f'{A2} {A3} {A4} {A6}', A3_EXAMPLE, '.', f'{A2} {A3_SENT} {A4} {A6}')):
            with self.subTest(part=name):
                self.assertEqual(before.count(anchor), 1)
                self.assertEqual(before.replace(anchor, replacement), after)
                self.assertEqual(getattr(prompts, name), after)
        self.assertEqual((prompts._SECTION_WORD, prompts._A3_EXAMPLE), (SECTION_WORD, A3_EXAMPLE))
        self.assertEqual((prompts._A8_SENT, prompts._A8_CHECKS_SENT, prompts._ANESTHESIA_READER),
                         (A8_SENT, A8_CHECKS_SENT, f'{A2} {A3} {A4} {A6}'))

    def test_an_anchor_the_fourth_repair_rests_on_that_is_lost_or_repeated_fails_the_import(self):
        source = SOURCE.read_text(encoding='utf-8')

        def edited(name, old, new):  # ``old`` replaced once inside the assignment of ``name``, which runs to the next
            # line that starts at the margin
            start = source.index(f'\n{name} = ')
            end = re.compile(r'^\S', re.M).search(source, start + 2).start()
            at = source.index(old, start)
            self.assertLess(at, end)
            return source[:at] + new + source[at + len(old):]
        cases = {
            # A8's last sentence rewritten, in the words both texts' A8 are built on: the anchor lost
            "A8's section-word sentence lost": ('_A8', "with a section marker's word unless it is the marker.",
                                                "with a marker's word unless it is the marker."),
            # A3's example written twice
            "A3's example doubled": ('_A3', '"as the end of surgery or arrival in recovery. Anesthesia time',
                                     '"as the end of surgery or arrival in recovery. such as the end of surgery or '
                                     'arrival in recovery. Anesthesia time'),
            # the anchor the module reads cut to a word both A8s hold three times
            "the section-word anchor found three times": ('_SECTION_WORD', '"Begin no analysis line with a section '
                                                          'marker\'s word unless it is the marker."', '"line"'),
        }
        for case, (name, old, new) in cases.items():
            with self.subTest(case=case):
                changed = edited(name, old, new)
                self.assertNotEqual(changed, source)
                with self.assertRaises(AssertionError) as caught:
                    built_from(changed)
                self.assertIn('the anesthesia texts are built on', str(caught.exception))


class FifthRepairTests(SimpleTestCase):
    """S2's fifth repair (the lead's D1072; the rulings' Clarification 4), R5-CLIN-2, on the texts as sent: the
    section-word sentence, in both texts - the fourth repair's words with exactly one checked replacement made at import -
    also names the shared section reader's other marker-like leads (studio.fable.result, unchanged): a longer word that
    begins with a section marker's word and is followed by a line label (_SECTION_LIKE's longer-word branch),
    "Diagnosis" followed by a line label or a number (its last branch, R3-7's end rule) and a section marker's word after
    a list letter or any other mark (_SECTION_LEAD) - each of which, inserted as one analysis line into pair A's c1t
    round 1, left its diagnosis sections unread (the fifth re-attack; the reader's price is pinned in
    tests/test_anesthesia_result.py, SectionWordCostTests). No example is given. Each test fails on the texts the fourth
    repair left (the fails-before run) and on the mutation that puts its words back."""

    def test_r5_clin_2_the_sentence_names_the_shared_reader_s_other_marker_like_leads(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        # S2's sixth repair (R6-CLIN-1 and R6-CLIN-2; amended on purpose): the texts send the sixth repair's sentence in
        # place of this one, replaced whole and never added to (SixthRepairTests); the fifth repair's words below are
        # the module's constant, the anchor the sixth repair's replacement is made on
        for text, a8 in ((reader, A8_WORDS_LED), (checker, A8_CHECKS_WORDS_LED)):
            with self.subTest(text=text[:40]):
                self.assertEqual(text.count(SECTION_WORDS_LED), 0)
                self.assertEqual(text.count(a8), 0)
                self.assertTrue(a8.endswith(SECTION_WORDS_LED))  # A8's last sentence, where the sixth's now stands
                self.assertNotIn(SECTION_WORDS_NAMED, text)  # the fourth repair's sentence replaced, never added to
                self.assertEqual(text.count('"Diagnosis"'), 1)
        for part in ('a longer word that begins with one of them and is followed by a line label',
                     '"Diagnosis" followed by a line label or a number', 'even after a dash, a number, a list letter, a '
                     'bullet, emphasis or any other mark', 'in any letter case', 'unless the line is that marker itself'):
            with self.subTest(part=part):
                self.assertIn(part, SECTION_WORDS_LED)
        # the seven words still named once each, in the marker constants' order, as the marker formats write them
        named = re.search(r"section marker's word - (.*) -, with a longer word", SECTION_WORDS_LED).group(1)
        self.assertEqual(named.replace(' or ', ', ').split(', '), list(prompts._SECTION_WORDS))
        self.assertEqual(set(prompts._SECTION_WORDS), set(result._SECTION_WORDS))
        # the leads it names are the shared reader's own: its last branch's word, and a list letter read as a lead
        self.assertIn('(?i:diagnosis)', result._SECTION_LIKE.pattern)
        for line, like in (('Diagnosis D2 (I10) is coexisting.', True), ('Lines L1 and L2 share one anesthetic.', True),
                           ('| Line | Code | Provider | Minutes |', True), ("a) Line L2 is the second provider's.", True),
                           ('- **Role and form of the line:** control', False)):
            with self.subTest(line=line):
                self.assertEqual(result._section_like_at(line) is not None, like)
        self.assertEqual(prompts._SECTION_WORDS_LED, SECTION_WORDS_LED)

    def test_each_change_is_the_fourth_repair_s_words_with_exactly_one_checked_replacement(self):
        for name, before, anchor, replacement, after in (
                ('_SECTION_WORDS_LED', SECTION_WORDS_NAMED, SECTION_LEADS, SECTION_LEADS_NAMED, SECTION_WORDS_LED),
                ('_A8_WORDS_LED', A8_WORDS, SECTION_WORDS_NAMED, SECTION_WORDS_LED, A8_WORDS_LED),
                ('_A8_CHECKS_WORDS_LED', A8_CHECKS_WORDS, SECTION_WORDS_NAMED, SECTION_WORDS_LED, A8_CHECKS_WORDS_LED)):
            with self.subTest(part=name):
                self.assertEqual(before.count(anchor), 1)
                self.assertEqual(before.replace(anchor, replacement), after)
                self.assertEqual(getattr(prompts, name), after)
        self.assertEqual((prompts._SECTION_LEADS, prompts._SECTION_LEADS_NAMED), (SECTION_LEADS, SECTION_LEADS_NAMED))
        # the fourth repair's words stay as they were, the module's constants unchanged
        self.assertEqual((prompts._SECTION_WORDS_NAMED, prompts._A8_WORDS, prompts._A8_CHECKS_WORDS),
                         (SECTION_WORDS_NAMED, A8_WORDS, A8_CHECKS_WORDS))

    def test_the_added_words_give_no_example_and_name_no_modifier_or_code(self):
        self.assertEqual(MODIFIER_WORD.findall(SECTION_LEADS_NAMED), [])
        self.assertEqual(CODE_WORD.findall(SECTION_LEADS_NAMED), [])
        for words in EXAMPLE_WORDS:
            with self.subTest(words=words):
                self.assertNotIn(words, SECTION_LEADS_NAMED)
                for anes, dx in ((prompts.READER_SYSTEM_ANES, prompts.READER_SYSTEM_DX),
                                 (prompts.CHECKER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_DX)):
                    self.assertLessEqual(anes.count(words), dx.count(words))

    def test_an_anchor_the_fifth_repair_rests_on_that_is_lost_or_repeated_fails_the_import(self):
        source = SOURCE.read_text(encoding='utf-8')

        def edited(name, old, new):  # ``old`` replaced once inside the assignment of ``name``, which runs to the next
            # line that starts at the margin
            start = source.index(f'\n{name} = ')
            end = re.compile(r'^\S', re.M).search(source, start + 2).start()
            at = source.index(old, start)
            self.assertLess(at, end)
            return source[:at] + new + source[at + len(old):]
        cases = {
            # the fourth repair's sentence rewritten where the anchor lies: the anchor lost
            'the leads anchor lost': ('_SECTION_WORDS_NAMED', "'a dash, a number, a bullet or emphasis, unless",
                                      "'a dash, a number or emphasis, unless"),
            # the anchor the module reads cut to a part the sentence holds more than once
            'the leads anchor found more than once': (
                '_SECTION_LEADS', "' - in any letter case, even after a dash, a number, a bullet or emphasis,'", "', '"),
            # the sentence written twice in the reader's A8: the whole-sentence anchor found twice
            "the sentence doubled in A8": ('_A8_WORDS', '[(_SECTION_WORD, _SECTION_WORDS_NAMED)]',
                                           '[(_SECTION_WORD, _SECTION_WORDS_NAMED + " " + _SECTION_WORDS_NAMED)]'),
        }
        for case, (name, old, new) in cases.items():
            with self.subTest(case=case):
                changed = edited(name, old, new)
                self.assertNotEqual(changed, source)
                with self.assertRaises(AssertionError) as caught:
                    built_from(changed)
                self.assertIn('the anesthesia texts are built on', str(caught.exception))


class SixthRepairTests(SimpleTestCase):
    """S2's sixth repair (the lead's D1088; the rulings' Clarification 5), R6-CLIN-1 and R6-CLIN-2, on the texts as sent:
    the section-word sentence, in both texts - the fifth repair's words replaced whole by exactly one checked replacement
    made at import in each - states a principle, not a list of lead forms (the owner's rule-by-principle, D324): every
    analysis line is a full sentence that begins with an ordinary word, never a heading or a label (a word or an
    abbreviation followed by a colon, a period or a bracket), and no line begins with a section marker's word - the
    seven named as before, read from the marker constants - or with "Diagnosis", in any letter case and after any mark,
    unless the line is that marker itself. Each re-attack had found another lead the shared section reader
    (studio.fable.result, unchanged) takes for a marker, and each named form left the next one open (the sixth
    re-attack's lines, inserted into pair A's c1t round 1, each left its diagnosis sections unread: the reader's price is
    pinned in tests/test_anesthesia_result.py, SectionWordCostTests). No lead form is listed and no example given. Each
    test fails on the texts the fifth repair left (the fails-before run) and on the mutation that puts a lead form
    back."""

    def test_r6_the_sentence_states_the_principle_in_both_texts(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        # S2's seventh repair (R7-CLIN-1; amended on purpose): the texts send the seventh repair's sentence in place of
        # this one, replaced whole and never added to (SeventhRepairTests); the sixth repair's words below are the
        # module's constant, the anchor the seventh repair's replacement is made on
        for text, a8 in ((reader, A8_WORDS_PRINCIPLE), (checker, A8_CHECKS_WORDS_PRINCIPLE)):
            with self.subTest(text=text[:40]):
                self.assertEqual(text.count(SECTION_PRINCIPLE), 0)
                self.assertEqual(text.count(a8), 0)
                self.assertTrue(a8.endswith(SECTION_PRINCIPLE))  # A8's last sentence, where the seventh's now stands
                for replaced in (SECTION_WORDS_LED, SECTION_WORDS_NAMED, SECTION_WORD):  # replaced, never added to
                    self.assertNotIn(replaced, text)
                self.assertEqual(text.count('"Diagnosis"'), 1)
                self.assertEqual(text.count('Every analysis line'), 1)
        for part in ('Every analysis line is a full sentence that begins with an ordinary word',
                     'never a heading or a label (a word or an abbreviation followed by a colon, a period or a bracket)',
                     "no line begins with a section marker's word", 'or with "Diagnosis"',
                     'in any letter case and after any mark', 'unless the line is that marker itself.'):
            with self.subTest(part=part):
                self.assertEqual(SECTION_PRINCIPLE.count(part), 1)
        # the seven words still named once each, in the marker constants' order, as the marker formats write them -
        # every word the shared section reader reads as a marker's
        named = re.search(r"section marker's word - (.*) - or with", SECTION_PRINCIPLE).group(1)
        self.assertEqual(named.replace(' or ', ', ').split(', '), list(prompts._SECTION_WORDS))
        self.assertEqual(set(prompts._SECTION_WORDS), set(result._SECTION_WORDS))
        self.assertEqual(prompts._SECTION_PRINCIPLE, SECTION_PRINCIPLE)

    def test_r6_it_lists_no_lead_form_and_gives_no_example(self):
        # the fifth repair's lead forms are gone from the sentence and from both texts: no longer word with a line label,
        # no "Diagnosis" with a label or a number, no list of marks before the word - "any mark" alone
        for form in ('a longer word that begins with one of them', 'followed by a line label', 'a line label or a number',
                     'even after', 'a dash', 'a list letter', 'a bullet', 'emphasis', 'any other mark'):
            with self.subTest(form=form):
                self.assertNotIn(form, SECTION_PRINCIPLE)
                self.assertNotIn(form, prompts.READER_SYSTEM_ANES)
                self.assertNotIn(form, prompts.CHECKER_SYSTEM_ANES)
        self.assertEqual(set(MODIFIER_WORD.findall(SECTION_PRINCIPLE)), {prompts.DX_MARK})  # a marker's word, the
        # texts' own (DX D<n>), never a modifier
        self.assertEqual(CODE_WORD.findall(SECTION_PRINCIPLE), [])
        for words in EXAMPLE_WORDS:
            with self.subTest(words=words):
                self.assertNotIn(words, SECTION_PRINCIPLE)
                for anes, dx in ((prompts.READER_SYSTEM_ANES, prompts.READER_SYSTEM_DX),
                                 (prompts.CHECKER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_DX)):
                    self.assertLessEqual(anes.count(words), dx.count(words))

    def test_each_change_is_the_fifth_repair_s_words_with_exactly_one_checked_replacement(self):
        for name, before, after in (('_A8_WORDS_PRINCIPLE', A8_WORDS_LED, A8_WORDS_PRINCIPLE),
                                    ('_A8_CHECKS_WORDS_PRINCIPLE', A8_CHECKS_WORDS_LED, A8_CHECKS_WORDS_PRINCIPLE)):
            with self.subTest(part=name):
                self.assertEqual(before.count(SECTION_WORDS_LED), 1)
                self.assertEqual(before.replace(SECTION_WORDS_LED, SECTION_PRINCIPLE), after)
                self.assertEqual(getattr(prompts, name), after)
        # the fifth repair's words stay as they were, the module's constants unchanged
        self.assertEqual((prompts._SECTION_WORDS_LED, prompts._A8_WORDS_LED, prompts._A8_CHECKS_WORDS_LED),
                         (SECTION_WORDS_LED, A8_WORDS_LED, A8_CHECKS_WORDS_LED))
        # each text is the fifth repair's with that one sentence replaced, and nothing else: put back, it is the text
        # the fifth repair sent, by the sha256 it pinned (ANESTHESIA_TEXTS before this repair) - the seventh repair's
        # sentence put back to this one first (S2's seventh repair, R7-CLIN-1; amended on purpose: SeventhRepairTests),
        # the eighth repair's put back to the seventh's before it (the lead's D1096; amended on purpose:
        # EighthRepairTests)
        fifth = {'READER_SYSTEM_ANES': 'ce75b7b4111ccedfe46691d40ab7167ef88ddfd3905185b97e1c069da5978e25',
                 'CHECKER_SYSTEM_ANES': 'f7e2318a2a604f218e10398ada7ba042f690304d1efbd25f753b173df7465c54'}
        for name, digest in fifth.items():
            with self.subTest(name=name):
                text = before_labor(getattr(prompts, name))  # S8's clause out first (amended on purpose)
                text = text.replace(SECTION_PRINCIPLE_ANALYSIS, SECTION_PRINCIPLE_LONGER)
                text = text.replace(SECTION_PRINCIPLE_LONGER, SECTION_PRINCIPLE)
                self.assertEqual(text.count(SECTION_PRINCIPLE), 1)
                self.assertEqual(sha256(text.replace(SECTION_PRINCIPLE, SECTION_WORDS_LED)), digest)

    def test_an_anchor_the_sixth_repair_rests_on_that_is_lost_or_repeated_fails_the_import(self):
        source = SOURCE.read_text(encoding='utf-8')

        def edited(name, old, new):  # ``old`` replaced once inside the assignment of ``name``, which runs to the next
            # line that starts at the margin
            start = source.index(f'\n{name} = ')
            end = re.compile(r'^\S', re.M).search(source, start + 2).start()
            at = source.index(old, start)
            self.assertLess(at, end)
            return source[:at] + new + source[at + len(old):]
        cases = {
            # the reader's A8 built without the fifth repair's sentence: the sixth repair's anchor lost
            "the fifth repair's sentence lost from the reader's A8": (
                '_A8_WORDS_LED', '[(_SECTION_WORDS_NAMED, _SECTION_WORDS_LED)]',
                '[(_SECTION_WORDS_NAMED, _SECTION_WORDS_NAMED)]'),
            # the fifth repair's sentence written twice in the reader's A8: the anchor found twice
            "the fifth repair's sentence doubled in the reader's A8": (
                '_A8_WORDS_LED', '[(_SECTION_WORDS_NAMED, _SECTION_WORDS_LED)]',
                '[(_SECTION_WORDS_NAMED, _SECTION_WORDS_LED + " " + _SECTION_WORDS_LED)]'),
            # the checker's replacement made on words its A8 does not hold: the anchor lost
            "the checker's anchor lost": ('_A8_CHECKS_WORDS_PRINCIPLE', '[(_SECTION_WORDS_LED, _SECTION_PRINCIPLE)]',
                                          '[(_SECTION_WORDS_LED + " ", _SECTION_PRINCIPLE)]'),
        }
        for case, (name, old, new) in cases.items():
            with self.subTest(case=case):
                changed = edited(name, old, new)
                self.assertNotEqual(changed, source)
                with self.assertRaises(AssertionError) as caught:
                    built_from(changed)
                self.assertIn('the anesthesia texts are built on', str(caught.exception))


class SeventhRepairTests(SimpleTestCase):
    """S2's seventh repair (the lead's D1093; the rulings' Clarification 6), R7-CLIN-1, on the texts as sent: the
    section-word sentence, in both texts - the sixth repair's words with exactly one checked replacement made at import
    in each - gains back the fifth repair's longer-word clause, which the sixth repair's sentence dropped: no line
    begins with a section marker's word, with a longer word that begins with one, or with "Diagnosis", in any letter
    case and after any mark, unless the line is that marker itself. A full sentence whose first word is a longer word
    that begins with a section marker's word - the seventh re-attack's lines - obeyed the sixth repair's words read
    literally, and the shared section reader (studio.fable.result, unchanged) takes it for a marker: each, inserted into
    pair A's c1t round 1, left its diagnosis sections unread (the reader's price is pinned in
    tests/test_anesthesia_result.py, SectionWordCostTests). No lead form is listed and no example given; the text
    chase ends here (Clarification 6): a line the reader still takes for a marker that the texts do not plainly forbid
    keeps failing closed, a known limit. Each test fails on the texts the sixth repair left (the fails-before run) and
    on the mutation that takes the clause out again."""

    # the seventh re-attack's lines (verify-r7-clinical: its insertion probe's six and two more of its candidates), each
    # a full sentence that obeyed the sixth repair's words read literally, and the lens's two controls
    LINES = ('Lines L1 and L2 carry the same anesthesia code, one for each provider, as the once-rule allows.',
             "Lines L1 and L2 both wait on the coding review's question about medical direction.",
             'Reviewed L1 against both pages; the code and its time are supported.',
             'Reviewing L2, the CRNA is named as present throughout the anesthetic.',
             "Ending L1's segment at 08:29 matches the record as written.",
             'Lines D1 and D2 are the screening and the hypertension, in that order.',
             'Reviews L1 and L2 agree with the listed status.',
             'Ended L1 at the handoff to the PACU nurse, as the record says.')
    CONTROLS = ('Both lines, L1 and L2, carry the same anesthesia code, one for each provider.',
                'The record supports L1 and L2 as listed.')

    @staticmethod
    def named_words(sentence):
        """The section markers' words a sentence names, read from its own words."""
        return re.search(r"section marker's word - (.*?) -", sentence).group(1).replace(' or ', ', ').split(', ')

    @staticmethod
    def first_word(line):
        """A line's first word, read after any mark: its first run of letters."""
        return re.match(r'[^A-Za-z]*([A-Za-z]+)', line).group(1)

    def test_r7_clin_1_the_sentence_keeps_the_longer_word_clause_in_both_texts(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        # S2's eighth repair (the lead's D1096; amended on purpose): the texts send the eighth repair's sentence in
        # place of this one, replaced whole and never added to (EighthRepairTests) - the longer-word clause kept in it;
        # the seventh repair's words below are the module's constant, the anchor the eighth repair's replacement is
        # made on
        for text, a8 in ((reader, A8_WORDS_LONGER), (checker, A8_CHECKS_WORDS_LONGER)):
            with self.subTest(text=text[:40]):
                self.assertEqual(text.count(SECTION_PRINCIPLE_LONGER), 0)
                self.assertEqual(text.count(a8), 0)
                self.assertTrue(a8.endswith(SECTION_PRINCIPLE_LONGER))  # A8's last sentence, where the eighth's stands
                self.assertEqual(text.count(SECTION_PRINCIPLE_ANALYSIS), 1)
                for replaced in (SECTION_PRINCIPLE, SECTION_WORDS_LED, SECTION_WORDS_NAMED, SECTION_WORD):
                    self.assertNotIn(replaced, text)  # replaced, never added to
                self.assertEqual(text.count('"Diagnosis"'), 1)
                self.assertEqual(text.count('Every analysis line'), 1)
                self.assertEqual(text.count('a longer word'), 1)
        for part in ('Every analysis line is a full sentence that begins with an ordinary word',
                     'never a heading or a label (a word or an abbreviation followed by a colon, a period or a '
                     'bracket)', "no line begins with a section marker's word - ",
                     ' -, with a longer word that begins with one, ',
                     'or with "Diagnosis", in any letter case and after any mark',
                     'unless the line is that marker itself.'):
            with self.subTest(part=part):
                self.assertEqual(SECTION_PRINCIPLE_LONGER.count(part), 1)
        # the seven words still named once each, in the marker constants' order, as the marker formats write them -
        # every word the shared section reader reads as a marker's
        named = re.search(r"section marker's word - (.*) -, with a longer word", SECTION_PRINCIPLE_LONGER).group(1)
        self.assertEqual(named.replace(' or ', ', ').split(', '), list(prompts._SECTION_WORDS))
        self.assertEqual(set(prompts._SECTION_WORDS), set(result._SECTION_WORDS))
        self.assertEqual(prompts._SECTION_PRINCIPLE_LONGER, SECTION_PRINCIPLE_LONGER)

    def test_r7_clin_1_the_seventh_re_attack_s_lines_are_forbidden_by_the_words(self):
        # read literally: each line's first word, after any mark, is a longer word that begins - in another letter case
        # - with one of the seven words the sentence names, so the clause put back forbids it; it is none of the seven
        # nor "Diagnosis" itself, so the sixth repair's words did not; and the shared reader takes it for a marker. The
        # lens's controls begin with an ordinary word that begins with none of the seven, and are read as no marker
        named = self.named_words(SECTION_PRINCIPLE_LONGER)
        self.assertEqual(named, list(prompts._SECTION_WORDS))
        self.assertEqual(self.named_words(SECTION_PRINCIPLE), named)  # the sixth repair named the same seven
        self.assertIn(', with a longer word that begins with one, ', SECTION_PRINCIPLE_LONGER)
        self.assertNotIn('longer word', SECTION_PRINCIPLE)  # the clause the sixth repair's sentence dropped
        for text in (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES):  # the eighth repair's sentence, the
            # clause kept in it (the lead's D1096; amended on purpose)
            self.assertEqual(text.count(SECTION_PRINCIPLE_ANALYSIS), 1)
        self.assertIn(', with a longer word that begins with one, ', SECTION_PRINCIPLE_ANALYSIS)
        folded = {word.casefold() for word in named}
        for line in self.LINES:
            with self.subTest(line=line):
                word = self.first_word(line)
                begins = [marker for marker in named if word.casefold().startswith(marker.casefold())]
                self.assertTrue(begins)  # a word that begins with one of the seven ...
                self.assertTrue(all(len(word) > len(marker) for marker in begins))  # ... and is longer
                self.assertNotIn(word.casefold(), folded | {'diagnosis'})  # none of them, nor "Diagnosis" itself
                self.assertIsNotNone(result._section_like_at(line))  # the shared reader takes it for a marker
        for line in self.CONTROLS:
            with self.subTest(control=line):
                word = self.first_word(line)
                self.assertEqual([marker for marker in named if word.casefold().startswith(marker.casefold())], [])
                self.assertNotEqual(word.casefold(), 'diagnosis')
                self.assertIsNone(result._section_like_at(line))

    def test_r7_it_lists_no_lead_form_and_gives_no_example(self):
        # the clause put back is the fifth repair's without its lead forms: no line label after the longer word, no
        # list of marks before it - "any mark" alone, as the sixth repair said it
        for form in ('of them', 'followed by a line label', 'a line label or a number', 'even after', 'a dash',
                     'a list letter', 'a bullet', 'emphasis', 'any other mark'):
            with self.subTest(form=form):
                self.assertNotIn(form, SECTION_PRINCIPLE_LONGER)
        for form in ('a longer word that begins with one of them', 'followed by a line label',
                     'a line label or a number', 'even after', 'a list letter', 'any other mark'):
            with self.subTest(form=form):
                self.assertNotIn(form, prompts.READER_SYSTEM_ANES)
                self.assertNotIn(form, prompts.CHECKER_SYSTEM_ANES)
        self.assertEqual(set(MODIFIER_WORD.findall(SECTION_PRINCIPLE_LONGER)), {prompts.DX_MARK})  # a marker's word,
        # the texts' own (DX D<n>), never a modifier
        self.assertEqual(CODE_WORD.findall(SECTION_PRINCIPLE_LONGER), [])
        for words in EXAMPLE_WORDS:
            with self.subTest(words=words):
                self.assertNotIn(words, SECTION_PRINCIPLE_LONGER)
                for anes, dx in ((prompts.READER_SYSTEM_ANES, prompts.READER_SYSTEM_DX),
                                 (prompts.CHECKER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_DX)):
                    self.assertLessEqual(anes.count(words), dx.count(words))

    def test_each_change_is_the_sixth_repair_s_words_with_exactly_one_checked_replacement(self):
        for name, before, anchor, replacement, after in (
                ('_SECTION_PRINCIPLE_LONGER', SECTION_PRINCIPLE, SECTION_OR_DIAGNOSIS, SECTION_LONGER_OR_DIAGNOSIS,
                 SECTION_PRINCIPLE_LONGER),
                ('_A8_WORDS_LONGER', A8_WORDS_PRINCIPLE, SECTION_PRINCIPLE, SECTION_PRINCIPLE_LONGER, A8_WORDS_LONGER),
                ('_A8_CHECKS_WORDS_LONGER', A8_CHECKS_WORDS_PRINCIPLE, SECTION_PRINCIPLE, SECTION_PRINCIPLE_LONGER,
                 A8_CHECKS_WORDS_LONGER)):
            with self.subTest(part=name):
                self.assertEqual(before.count(anchor), 1)
                self.assertEqual(before.replace(anchor, replacement), after)
                self.assertEqual(getattr(prompts, name), after)
        self.assertEqual((prompts._SECTION_OR_DIAGNOSIS, prompts._SECTION_LONGER_OR_DIAGNOSIS),
                         (SECTION_OR_DIAGNOSIS, SECTION_LONGER_OR_DIAGNOSIS))
        # the sixth repair's words stay as they were, the module's constants unchanged
        self.assertEqual((prompts._SECTION_PRINCIPLE, prompts._A8_WORDS_PRINCIPLE, prompts._A8_CHECKS_WORDS_PRINCIPLE),
                         (SECTION_PRINCIPLE, A8_WORDS_PRINCIPLE, A8_CHECKS_WORDS_PRINCIPLE))
        # each text is the sixth repair's with that one sentence replaced, and nothing else: put back, it is the text
        # the sixth repair sent, by the sha256 it pinned (ANESTHESIA_TEXTS before this repair) - the eighth repair's
        # sentence put back to this one first (the lead's D1096; amended on purpose: EighthRepairTests)
        sixth = {'READER_SYSTEM_ANES': 'cfbcdf97c0b1b2b2ec1149e9f3385d23a42a34465966c7d8e26dabca0f68df37',
                 'CHECKER_SYSTEM_ANES': 'f49da22389f03add76ffc4e0a5c6e3980582b4adb7e17b36f5aa6f4a8209e214'}
        for name, digest in sixth.items():
            with self.subTest(name=name):
                text = before_labor(getattr(prompts, name))  # S8's clause out first (amended on purpose)
                text = text.replace(SECTION_PRINCIPLE_ANALYSIS, SECTION_PRINCIPLE_LONGER)
                self.assertEqual(text.count(SECTION_PRINCIPLE_LONGER), 1)
                self.assertEqual(sha256(text.replace(SECTION_PRINCIPLE_LONGER, SECTION_PRINCIPLE)), digest)

    def test_an_anchor_the_seventh_repair_rests_on_that_is_lost_or_repeated_fails_the_import(self):
        source = SOURCE.read_text(encoding='utf-8')

        def edited(name, old, new):  # ``old`` replaced once inside the assignment of ``name``, which runs to the next
            # line that starts at the margin
            start = source.index(f'\n{name} = ')
            end = re.compile(r'^\S', re.M).search(source, start + 2).start()
            at = source.index(old, start)
            self.assertLess(at, end)
            return source[:at] + new + source[at + len(old):]
        cases = {
            # the sixth repair's sentence rewritten where the clause goes in: the anchor lost
            'the clause anchor lost': ('_SECTION_PRINCIPLE', '- or with "Diagnosis",', '- and with "Diagnosis",'),
            # the anchor the module reads cut to a part the sentence holds more than once
            'the clause anchor found more than once': ('_SECTION_OR_DIAGNOSIS', "' - or with \"Diagnosis\",'", "' - '"),
            # the sixth repair's sentence written twice in the reader's A8: the anchor found twice
            "the sixth repair's sentence doubled in the reader's A8": (
                '_A8_WORDS_PRINCIPLE', '[(_SECTION_WORDS_LED, _SECTION_PRINCIPLE)]',
                '[(_SECTION_WORDS_LED, _SECTION_PRINCIPLE + " " + _SECTION_PRINCIPLE)]'),
            # the checker's replacement made on words its A8 does not hold: the anchor lost
            "the checker's anchor lost": ('_A8_CHECKS_WORDS_LONGER',
                                          '[(_SECTION_PRINCIPLE, _SECTION_PRINCIPLE_LONGER)]',
                                          '[(_SECTION_PRINCIPLE + " ", _SECTION_PRINCIPLE_LONGER)]'),
        }
        for case, (name, old, new) in cases.items():
            with self.subTest(case=case):
                changed = edited(name, old, new)
                self.assertNotEqual(changed, source)
                with self.assertRaises(AssertionError) as caught:
                    built_from(changed)
                self.assertIn('the anesthesia texts are built on', str(caught.exception))


class EighthRepairTests(SimpleTestCase):
    """S2's eighth repair (the lead's D1096; the rulings' Clarification 7), on the texts as sent: the section-word
    sentence, in both texts - the seventh repair's words with exactly one checked replacement made at import in each -
    speaks of analysis lines only: "no analysis line begins" where the seventh said "no line begins". Read literally,
    the seventh repair's words also covered the final JSON's own keys - "missed_codes", "missed_diagnoses", the
    diagnosis keys -, whose lines, as the final answer writes them, begin after a quote mark with a section marker's
    word, a longer word that begins with one, or "Diagnosis"; a model renaming such a key to obey the words would
    silently drop what that key carries (the eighth re-attack). Nothing else in the sentence or in either text moves,
    and the JSON's form is unchanged. Each test fails on the texts the seventh repair left (the fails-before run) and on
    the mutation that takes the word out again."""

    @staticmethod
    def keys(text):
        """Every key the JSON form of ``text`` gives, at every level (its shape read as JSON)."""
        found, stack = [], [shape_of(text)]
        while stack:
            value = stack.pop()
            if isinstance(value, dict):
                found += list(value)
                stack += list(value.values())
            elif isinstance(value, list):
                stack += value
        return found

    def test_r8_the_principle_speaks_of_analysis_lines_only_in_both_texts(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        for text, a8, dx in ((reader, A8_WORDS_ANALYSIS, prompts.READER_SYSTEM_DX),
                             (checker, A8_CHECKS_WORDS_ANALYSIS, prompts.CHECKER_SYSTEM_DX)):
            with self.subTest(text=text[:40]):
                self.assertEqual(text.count(SECTION_PRINCIPLE_ANALYSIS), 1)
                self.assertEqual(text.count(a8), 1)
                self.assertTrue(a8.endswith(SECTION_PRINCIPLE_ANALYSIS))  # A8's last sentence, in its place
                for replaced in (SECTION_PRINCIPLE_LONGER, SECTION_PRINCIPLE, SECTION_WORDS_LED, SECTION_WORDS_NAMED,
                                 SECTION_WORD):
                    self.assertNotIn(replaced, text)  # replaced, never added to
                self.assertEqual(text.count(NO_ANALYSIS_LINE_BEGINS), 1)
                self.assertEqual(text.count(NO_LINE_BEGINS), 0)
                self.assertEqual(dx.count(NO_LINE_BEGINS), 0)  # no DX sentence says it either
                self.assertEqual(text.count('Every analysis line'), 1)
                self.assertEqual(text.count('a longer word'), 1)
                self.assertEqual(text.count('"Diagnosis"'), 1)
        for part in ('Every analysis line is a full sentence that begins with an ordinary word',
                     'never a heading or a label (a word or an abbreviation followed by a colon, a period or a '
                     'bracket)', "; and no analysis line begins with a section marker's word - ",
                     ' -, with a longer word that begins with one, ',
                     'or with "Diagnosis", in any letter case and after any mark',
                     'unless the line is that marker itself.'):
            with self.subTest(part=part):
                self.assertEqual(SECTION_PRINCIPLE_ANALYSIS.count(part), 1)
        # every line the sentence speaks of is an analysis line: its two clauses each name one, and its last words
        # refer back to it
        self.assertEqual(re.findall(r'(\w+) line\b', SECTION_PRINCIPLE_ANALYSIS), ['analysis', 'analysis', 'the'])
        # the seven words still named once each, in the marker constants' order, as the marker formats write them
        named = re.search(r"section marker's word - (.*) -, with a longer word", SECTION_PRINCIPLE_ANALYSIS).group(1)
        self.assertEqual(named.replace(' or ', ', ').split(', '), list(prompts._SECTION_WORDS))
        self.assertEqual(set(prompts._SECTION_WORDS), set(result._SECTION_WORDS))
        self.assertEqual(prompts._SECTION_PRINCIPLE_ANALYSIS, SECTION_PRINCIPLE_ANALYSIS)

    def test_r8_the_final_json_s_own_lines_are_no_analysis_line(self):
        # each text asks for the analysis first and ends the reply with the final JSON: the sentence speaks of the
        # analysis's lines, so it no longer reaches the JSON's own lines - among them the keys that begin with a section
        # marker's word, with a longer word that begins with one, or with "Diagnosis", which the seventh repair's "no
        # line begins ... after any mark" reached (each such line begins after its indentation and a quote mark)
        words = [word.casefold() for word in prompts._SECTION_WORDS] + ['diagnosis']
        reached = set()
        for text in (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES):
            with self.subTest(text=text[:40]):
                self.assertEqual(text.count('Write your analysis first'), 1)
                self.assertEqual(text.count('Then end your reply with the final result as one JSON object'), 1)
                self.assertLess(text.index('Write your analysis first'), text.index('Use this shape:'))
                reached |= {key for key in self.keys(text) if any(key.casefold().startswith(word) for word in words)}
                # the form is the seventh repair's, unchanged
                seventh = text.replace(SECTION_PRINCIPLE_ANALYSIS, SECTION_PRINCIPLE_LONGER)
                self.assertEqual(shape_of(text), shape_of(seventh))
                self.assertEqual(text.split('Use this shape:')[1].split(SECTION_PRINCIPLE_ANALYSIS)[0],
                                 seventh.split('Use this shape:')[1].split(SECTION_PRINCIPLE_LONGER)[0])
        self.assertEqual(sorted(reached), ['diagnosis_pointers', 'diagnosis_reviews', 'line', 'missed_codes',
                                           'missed_diagnoses', 'reviews'])
        for key in reached:  # each is a line of the final JSON as the form writes it, never of the analysis
            with self.subTest(key=key):
                self.assertTrue(any(re.search(rf'^\s*"{key}":', shape, re.M) or f'"{key}":' in shape
                                    for shape in (prompts.READER_SYSTEM_ANES.split('Use this shape:')[1],
                                                  prompts.CHECKER_SYSTEM_ANES.split('Use this shape:')[1])))

    def test_each_change_is_the_seventh_repair_s_words_with_exactly_one_checked_replacement(self):
        for name, before, anchor, replacement, after in (
                ('_SECTION_PRINCIPLE_ANALYSIS', SECTION_PRINCIPLE_LONGER, NO_LINE_BEGINS, NO_ANALYSIS_LINE_BEGINS,
                 SECTION_PRINCIPLE_ANALYSIS),
                ('_A8_WORDS_ANALYSIS', A8_WORDS_LONGER, SECTION_PRINCIPLE_LONGER, SECTION_PRINCIPLE_ANALYSIS,
                 A8_WORDS_ANALYSIS),
                ('_A8_CHECKS_WORDS_ANALYSIS', A8_CHECKS_WORDS_LONGER, SECTION_PRINCIPLE_LONGER,
                 SECTION_PRINCIPLE_ANALYSIS, A8_CHECKS_WORDS_ANALYSIS)):
            with self.subTest(part=name):
                self.assertEqual(before.count(anchor), 1)
                self.assertEqual(before.replace(anchor, replacement), after)
                self.assertEqual(getattr(prompts, name), after)
        self.assertEqual((prompts._NO_LINE_BEGINS, prompts._NO_ANALYSIS_LINE_BEGINS),
                         (NO_LINE_BEGINS, NO_ANALYSIS_LINE_BEGINS))
        # the seventh repair's words stay as they were, the module's constants unchanged
        self.assertEqual((prompts._SECTION_PRINCIPLE_LONGER, prompts._A8_WORDS_LONGER, prompts._A8_CHECKS_WORDS_LONGER),
                         (SECTION_PRINCIPLE_LONGER, A8_WORDS_LONGER, A8_CHECKS_WORDS_LONGER))
        # each text is the seventh repair's with that one word put in, and nothing else: put back, it is the text the
        # seventh repair sent, by the sha256 it pinned (ANESTHESIA_TEXTS before this repair), and the one difference is
        # "analysis" and its space, once
        seventh = {'READER_SYSTEM_ANES': '925549bec20b1a9737c6e66f131ca608c44524f0c2410c9d0fffd3b91e56cbb9',
                   'CHECKER_SYSTEM_ANES': '056b5c763f13c6034a5c458365a6a17bee234a8f16c078b2fa9c290288cfc64f'}
        for name, digest in seventh.items():
            with self.subTest(name=name):
                text = before_labor(getattr(prompts, name))  # S8's clause out first (amended on purpose)
                self.assertEqual(text.count(SECTION_PRINCIPLE_ANALYSIS), 1)
                back = text.replace(SECTION_PRINCIPLE_ANALYSIS, SECTION_PRINCIPLE_LONGER)
                self.assertEqual(sha256(back), digest)
                changes = [(op, back[i1:i2], text[j1:j2]) for op, i1, i2, j1, j2
                           in difflib.SequenceMatcher(None, back, text, autojunk=False).get_opcodes() if op != 'equal']
                self.assertEqual(changes, [('insert', '', 'analysis ')])

    def test_an_anchor_the_eighth_repair_rests_on_that_is_lost_or_repeated_fails_the_import(self):
        source = SOURCE.read_text(encoding='utf-8')

        def edited(name, old, new):  # ``old`` replaced once inside the assignment of ``name``, which runs to the next
            # line that starts at the margin
            start = source.index(f'\n{name} = ')
            end = re.compile(r'^\S', re.M).search(source, start + 2).start()
            at = source.index(old, start)
            self.assertLess(at, end)
            return source[:at] + new + source[at + len(old):]
        cases = {
            # the words the seventh repair's sentence is built on rewritten where the word goes in: the anchor lost
            'the word anchor lost': ('_SECTION_PRINCIPLE', "and no line begins '", "and none begins '"),
            # the anchor the module reads cut to a word the sentence holds three times
            'the word anchor found more than once': ('_NO_LINE_BEGINS', "'no line begins'", "'line'"),
            # the seventh repair's sentence written twice in the reader's A8: the anchor found twice
            "the seventh repair's sentence doubled in the reader's A8": (
                '_A8_WORDS_LONGER', '[(_SECTION_PRINCIPLE, _SECTION_PRINCIPLE_LONGER)]',
                '[(_SECTION_PRINCIPLE, _SECTION_PRINCIPLE_LONGER + " " + _SECTION_PRINCIPLE_LONGER)]'),
            # the checker's replacement made on words its A8 does not hold: the anchor lost
            "the checker's anchor lost": ('_A8_CHECKS_WORDS_ANALYSIS',
                                          '[(_SECTION_PRINCIPLE_LONGER, _SECTION_PRINCIPLE_ANALYSIS)]',
                                          '[(_SECTION_PRINCIPLE_LONGER + " ", _SECTION_PRINCIPLE_ANALYSIS)]'),
        }
        for case, (name, old, new) in cases.items():
            with self.subTest(case=case):
                changed = edited(name, old, new)
                self.assertNotEqual(changed, source)
                with self.assertRaises(AssertionError) as caught:
                    built_from(changed)
                self.assertIn('the anesthesia texts are built on', str(caught.exception))


class LaborTimeTests(SimpleTestCase):
    """S8's repair (the lead's D1176 (6); the rulings' Clarification 11). S7's paid pair G failed on c13h: for a labor
    epidural the coder summed the anesthesiologist's four face-to-face visits (70 minutes) where the record documents
    labor analgesia care from 03:10 to 10:55 (465 minutes), A3's rule for every other anesthetic - the sum of the
    continuous segments, a gap not counted - read on a labor record; the dossier's case 13 key and the blind coder both
    give 465. Both texts now say once that for neuraxial labor analgesia the anesthesia time is the continuous labor
    analgesia care the record documents, from its start to its end, never only the face-to-face visits within it, whose
    minutes the line's reason gives too, and that no payer's cap is applied - in the reader after A3's rule, which
    stands, and in the checker after its time check's, the same words, one constant both texts read. It names no
    payer, cap, number, modifier, code or example. Each change is the eighth repair's words with exactly one checked
    replacement, its anchor asserted once at import. Still anesthesia@1 until the first install (Clarification 4);
    re-pinned on purpose."""

    def test_the_rule_is_said_once_in_each_text_and_a3_s_rule_for_every_other_anesthetic_stands(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        for name, text in (('reader', reader), ('checker', checker)):
            with self.subTest(text=name):
                self.assertEqual(text.count(LABOR_TIME), 1)
                self.assertEqual(len(re.findall(r'\blabor\b', text)), 2)  # the rule's own two, and nowhere else
                self.assertEqual((text.count('face-to-face'), text.count("payer's cap")), (1, 1))
        self.assertEqual(reader.count(A3_LABOR), 1)
        self.assertIn('Anesthesia time is the sum of the continuous segments the record documents, each with its own '
                      'start and stop; a gap is not counted - but for neuraxial labor analgesia, ', reader)
        self.assertEqual(checker.count(CHECKS_LABOR), 1)
        self.assertIn('and with minutes that are not the sum of the continuous segments the record documents, each '
                      'with its own start and stop, a gap not counted - but for neuraxial labor analgesia, ', checker)
        self.assertEqual(prompts._LABOR_TIME, LABOR_TIME)  # one constant both texts read
        for name in ('READER_SYSTEM', 'CHECKER_SYSTEM', 'READER_SYSTEM_DX', 'CHECKER_SYSTEM_DX'):
            with self.subTest(unchanged=name):
                self.assertNotIn('labor', getattr(prompts, name).casefold())

    def test_it_names_no_payer_cap_number_modifier_code_or_example(self):
        self.assertEqual(re.findall('[0-9]', LABOR_TIME), [])
        self.assertEqual(MODIFIER_WORD.findall(LABOR_TIME), [])
        self.assertEqual(CODE_WORD.findall(LABOR_TIME), [])
        self.assertEqual([words for words in EXAMPLE_WORDS if words in LABOR_TIME], [])

    def test_each_change_is_the_eighth_repair_s_words_with_exactly_one_checked_replacement(self):
        for name, before, anchor, replacement, after in (
                ('_ANESTHESIA_READER_LABOR', f'{A2} {A3_SENT} {A4} {A6}', A3_GAP, A3_GAP_LABOR,
                 f'{A2} {A3_LABOR} {A4} {A6}'),
                ('_ANESTHESIA_CHECKS_LABOR', CHECKS_NAMED, CHECK_GAP, CHECK_GAP_LABOR, CHECKS_LABOR)):
            with self.subTest(part=name):
                self.assertEqual(before.count(anchor), 1)
                self.assertEqual(before.replace(anchor, replacement), after)
                self.assertEqual(getattr(prompts, name), after)
        # the eighth repair's words stay as they were, the module's constants unchanged
        self.assertEqual((prompts._ANESTHESIA_READER_TIMES, prompts._ANESTHESIA_CHECKS_NAMED),
                         (f'{A2} {A3_SENT} {A4} {A6}', CHECKS_NAMED))
        # each text is the eighth repair's with that one clause put in, and nothing else: taken out, it is the text the
        # eighth repair sent, by the sha256 it pinned (ANESTHESIA_TEXTS before this repair), and the one difference is
        # the clause, once
        eighth = {'READER_SYSTEM_ANES': 'c8734f23c478fdc0c495afaee4862f7df140f681d2c42a7ff0b7c29bdde47933',
                  'CHECKER_SYSTEM_ANES': '976d42c71bdf5965ba0af05a4bc27b10e9cb2460440c1591a3dda252ec21c0c0'}
        for name, digest in eighth.items():
            with self.subTest(name=name):
                text = getattr(prompts, name)
                back = before_labor(text)
                self.assertEqual(sha256(back), digest)
                changes = [(op, back[i1:i2], text[j1:j2]) for op, i1, i2, j1, j2
                           in difflib.SequenceMatcher(None, back, text, autojunk=False).get_opcodes() if op != 'equal']
                self.assertEqual(len(changes), 1)
                self.assertIn(LABOR_TIME, changes[0][2])

    def test_an_anchor_the_labor_rule_rests_on_that_is_lost_or_repeated_fails_the_import(self):
        source = SOURCE.read_text(encoding='utf-8')

        def edited(name, old, new):  # ``old`` replaced once inside the assignment of ``name``, which runs to the next
            # line that starts at the margin
            start = source.index(f'\n{name} = ')
            end = re.compile(r'^\S', re.M).search(source, start + 2).start()
            at = source.index(old, start)
            self.assertLess(at, end)
            return source[:at] + new + source[at + len(old):]
        cases = {
            # A3's gap sentence rewritten: the reader's anchor lost
            "A3's anchor lost": ('_A3', 'a gap is not counted.', 'no gap is counted.'),
            # the time check's gap clause written twice: the checker's anchor found twice
            "the time check's anchor doubled": (
                '_ANESTHESIA_CHECKS', 'start and stop, a gap not counted; a missing',
                'start and stop, a gap not counted; each with its own start and stop, a gap not counted; a missing'),
        }
        for case, (name, old, new) in cases.items():
            with self.subTest(case=case):
                changed = edited(name, old, new)
                self.assertNotEqual(changed, source)
                with self.assertRaises(AssertionError) as caught:
                    built_from(changed)
                self.assertIn('the anesthesia texts are built on', str(caught.exception))
