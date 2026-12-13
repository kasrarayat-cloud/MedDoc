"""B6e's COPY BY SURFACE ON ROUND 6's INPUTS - ITS TESTS RETIRED, ITS INPUTS PINNED AS FIXED CASES (lane B's B6j:
the lead's D885 (2) - the coded copy rules deleted, not repaired).

This module held round 6's cases (R6-WORDS-1, R6-WORDS-2, R6-VIEW-2 and its own) under B6e's copy by surface and B6i's
own stretch, and the 20 paid answers' cells as they printed at 383fa6557. Those rules are gone
(tests/test_dictation_tables_cited.py: a source said once prints its copy, one said more than once is NOT PINNED, a
labelled answer's valid tags pin their run). What it holds now: the specs as their authors wrote them (CASES, below) and
the helpers the table modules build answers with (X, src, sentence, raw_of, segments); TheRetiredTestsCasesTests -
every spec its retired tests built an answer from, a fixed case of tests/dictation_coded_rule_cases.py ('copies/<n>',
its truth stated per cell). The 20 paid answers' pin is tests/test_dictation_tables_paid_replay.py's (B-6, and the
critic's occ20 figures for them).
Each retired test and its replacement: B6j's step 5 commit message and BUILD-LOG. Made-up words only; nothing is sent
anywhere."""
from __future__ import annotations

import hashlib
import json
import unicodedata

from collections import defaultdict
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from dictation import library
from dictation import models as dm
from dictation.note import checks, schema, stage
from dictation.note import request as note_request
from tests import dictation_table_support as tables
from tests import dictation_support as ds
from tests.test_dictation_sign_path import NOW, TableSignPathTests
from tests.test_dictation_tables_paid_replay import DOCUMENTS, SPECIALTY, TEMPLATE, segments_of, stored_answer
from tests import dictation_coded_rule_cases as coded

FACT_KEYS = ('legs', 'extent', 'reflux_position', 'reflux_times', 'diameters', 'clot_notified')
# what the cells of the paid writer test's 20 real answers printed at 383fa6557 (B6c) - every row in spoken order, so
# each cell already printed its own copy (round 6's verifier: the 20 ambiguous sources all sit in one table in spoken
# order); B6d changed none of them, nor does B6e (D843). Each value is sha256 of the JSON of [[cell id, its positions]]
# in the note's order
CELLS_AS_383FA6557 = {
    'p01-realistic': '5b71547a320bb4ffa7858e08235bf81d2aff7375a002a00093001a96965d3ffd',
    'p01-short': '9ccd405823c1496dca4ac20ed91ef2da9bdf487c4c2b66ad2aaca586e0bac1e1',
    'p02-realistic': 'b855ef11cabc616c12a5b6ccece8d55074ccbba458711f15fe00eded5653ed1e',
    'p02-short': 'ada0b98ae7a873738e1672b82a3bf27b02c0896046a4dd643d684843c5d98826',
    'p03-realistic': '9d5252f25f6d8f96e0a267da7ab67f94248ca29622fc9524169109f426c93dc2',
    'p03-short': '6417f0e243d3aa2aba86ae07a9d483513911b9a5d30401a20e44ab3a6124a962',
    'p04-realistic': '9942db984a7c1ddc139ac523801917ecf2b280d5130edbe241d1937e852e3b8b',
    'p04-short': '0fcc2ceb8f571c46221974a43f37ccfd3bae965bb041eb7a3631085ba03e3bc2',
    'p05-realistic': '33779056caa8186bae1b7a7cf9129cac5859b4f1ae10402b2e4c3a3d13ff3944',
    'p05-short': 'cc07779e3b616dd5e246c6bb58480f5ec67d1a808598104496c546fecd169093',
    'p06-realistic': 'c6f3a08b37a22636833da178affb888136303a0ed2361983eef7c7a2368d8992',
    'p06-short': '94c8f4416cac95d111963b90b10906f4a78c63caf0253439bc7c9e757b6f161f',
    'p07-realistic': 'ced2b00eb80b078cbfa67c8639c5769206e8829f6fd06fec3dc945334f97eb64',
    'p07-short': '829165e7bc9a110f6a1fc509d9c826e555f0885633c02a918aa6f1919ef664d1',
    'p08-realistic': 'e150ec44686dd0e749b0b45da86ab02df4ed275aa8202b1dce6fa1052451e9f0',
    'p08-short': 'a9eee0baf3c3a9de46b8b13fb0a37375ea3a0250676c2ab4e37d2b84f0bb8b9d',
    'p09-realistic': '7495ce0f998c31afa2f69049e5dd8624ddf7c73eb920331b23f767b91a64815e',
    'p09-short': '14e7520138b5c00c5e47e57972c34a6321ce75a6b9c781e6d956d35625e44673',
    'p10-realistic': 'e7225bfb5081c6c1ead5ddf5a06f5e6d8ec289af2b7a63055ab79d38ec769dec',
    'p10-short': 'c271e859b3022eb8f5f930765f5aedbf8984d2d0a9a55699d41189a730b44110',
}


def src(segment, words=''):
    return {'segment': segment, 'words': words}


def sentence(*sources):
    return {'text': 'writer text', 'sources': list(sources)}


def X(column, *specs):
    """A cell of ``column``: each (segment, words[, nth]) one source, nth the 1-based copy - among
    checks.occurrences() of those words in that segment - said for this cell: its own copy."""
    return (column, [tuple(spec) if len(spec) == 3 else (spec[0], spec[1], 1) for spec in specs])


STUDY = {'study': [[sentence(src('S1'))]]}
CASES = {}


def case(name, texts, sections, tables, set_aside=()):
    CASES[name] = {'texts': tuple(texts), 'sections': sections, 'tables': tables, 'set_aside': list(set_aside)}


# R6-WORDS-1: a perforator said before the small saphenous vein in one segment - '.5' against '5'
case('r6w1_perforator_first_decimal',
     ('Venous duplex of the left leg for reflux.',
      'Great saphenous vein at the junction 6 millimeters, reflux 2 seconds.',
      'Mid calf perforator 3 millimeters, reflux .5 seconds, small saphenous vein 4 millimeters, reflux 5 seconds.',
      'Deep veins normal.'),
     {'study': [[sentence(src('S1'))]], 'deep': [[sentence(src('S4'))]]},
     {'superficial': [
         [X('vein', ('S2', 'Great saphenous vein at the junction')), X('diameter', ('S2', '6 millimeters,')),
          X('reflux', ('S2', 'reflux 2 seconds.'))],
         [X('vein', ('S3', 'small saphenous vein')), X('diameter', ('S3', '4 millimeters,')),
          X('reflux', ('S3', 'reflux 5 seconds.', 2))]],
      'perforators': [
         [X('perforator', ('S3', 'Mid calf perforator')), X('diameter', ('S3', '3 millimeters,')),
          X('reflux', ('S3', 'reflux .5 seconds,', 1))]]})
# the same, identical values, each cited with its own punctuation (its surface decides)
case('perforator_first_same_value_punctuated',
     ('Venous duplex of the left leg for reflux.',
      'Mid calf perforator 3 millimeters, reflux 5 seconds, small saphenous vein 4 millimeters, reflux 5 seconds.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'small saphenous vein')), X('diameter', ('S2', '4 millimeters,')),
                       X('reflux', ('S2', 'reflux 5 seconds.', 2))]],
      'perforators': [[X('perforator', ('S2', 'Mid calf perforator')), X('diameter', ('S2', '3 millimeters,')),
                       X('reflux', ('S2', 'reflux 5 seconds,', 1))]]})
# the same, cited bare: no copy reads exactly as cited, both read so loosely - the same words, the claim order decides
case('perforator_first_same_value_bare',
     ('Venous duplex of the left leg for reflux.',
      'Mid calf perforator 3 millimeters, reflux 5 seconds, small saphenous vein 4 millimeters, reflux 5 seconds.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'small saphenous vein')), X('diameter', ('S2', '4 millimeters,')),
                       X('reflux', ('S2', 'reflux 5 seconds', 2))]],
      'perforators': [[X('perforator', ('S2', 'Mid calf perforator')), X('diameter', ('S2', '3 millimeters,')),
                       X('reflux', ('S2', 'reflux 5 seconds', 1))]]})
# decimals written '.5', '0.5' and '5' in one segment ('0.5' has its own key; '.5' and '5' share one)
case('decimals_three_ways',
     ('Venous duplex of the left leg for reflux.',
      'Mid calf perforator reflux .5 seconds, distal calf perforator reflux 0.5 seconds, small saphenous vein reflux 5 '
      'seconds.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'small saphenous vein')), X('reflux', ('S2', 'reflux 5 seconds.', 2))]],
      'perforators': [[X('perforator', ('S2', 'Mid calf perforator')), X('reflux', ('S2', 'reflux .5 seconds,', 1))],
                      [X('perforator', ('S2', 'distal calf perforator')), X('reflux', ('S2', 'reflux 0.5 seconds,'))]]})
# '5%' and '5' share a key too
case('percent_and_bare',
     ('Venous duplex of the left leg for reflux.', 'Mid calf perforator narrowing 5%, small saphenous vein narrowing 5.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'small saphenous vein')), X('diameter', ('S2', 'narrowing 5.', 2))]],
      'perforators': [[X('perforator', ('S2', 'Mid calf perforator')), X('diameter', ('S2', 'narrowing 5%,', 1))]]})
# R6-WORDS-2 (a): a bilateral rough dictation, the right perforator said between the legs
case('r6w2a_bilateral_rough_perforator_between_legs',
     ('bilateral reflux study right leg great saphenous junction six millimeters reflux one second right mid calf '
      'perforator three millimeters reflux one second left leg great saphenous junction five millimeters reflux one '
      'second small saphenous three millimeters no reflux',),
     {'study': [[sentence(src('S1', 'bilateral reflux study'))]]},
     {'superficial': [[X('vein', ('S1', 'right leg great saphenous junction')), X('diameter', ('S1', 'six millimeters')),
                       X('reflux', ('S1', 'reflux one second', 1))],
                      [X('vein', ('S1', 'left leg great saphenous junction')), X('diameter', ('S1', 'five millimeters')),
                       X('reflux', ('S1', 'reflux one second', 3))],
                      [X('vein', ('S1', 'small saphenous')), X('diameter', ('S1', 'three millimeters', 2)),
                       X('reflux', ('S1', 'no reflux'))]],
      'perforators': [[X('perforator', ('S1', 'right mid calf perforator')),
                       X('diameter', ('S1', 'three millimeters', 1)), X('reflux', ('S1', 'reflux one second', 2))]]})
# R6-WORDS-2 (b): the writer left the junction's 'no reflux' out (his to see) - each later row keeps its own copy, and
# the junction's own copy is the one asked
case('r6w2b_rough_omitted_early_value',
     ('right leg great saphenous junction six millimeters no reflux mid thigh five millimeters no reflux knee four '
      'millimeters no reflux',),
     {},
     {'superficial': [[X('vein', ('S1', 'right leg great saphenous junction')), X('diameter', ('S1', 'six millimeters'))],
                      [X('vein', ('S1', 'mid thigh')), X('diameter', ('S1', 'five millimeters')),
                       X('reflux', ('S1', 'no reflux', 2))],
                      [X('vein', ('S1', 'knee')), X('diameter', ('S1', 'four millimeters')),
                       X('reflux', ('S1', 'no reflux', 3))]]})
# R6-VIEW-2 s16: a rough run, the return merged into the junction's row citing its value alone, said twice
case('r6v2_rough_return_merged_same_value',
     ('venous duplex of the right leg for reflux the common femoral and femoral veins are compressible with no reflux '
      'great saphenous vein at the junction seven millimeters proximal thigh six millimeters reflux two seconds '
      'back to the junction reflux two seconds small saphenous vein not dilated perforator at the mid calf three '
      'millimeters with reflux reflux in the great saphenous vein',),
     {'study': [[sentence(src('S1', 'venous duplex of the right leg for reflux'))]],
      'deep': [[sentence(src('S1', 'the common femoral and femoral veins are compressible with no reflux'))]],
      'superficial': [[sentence(src('S1', 'small saphenous vein not dilated'))]],
      'impression': [[sentence(src('S1', 'reflux in the great saphenous vein'))]]},
     {'superficial': [[X('vein', ('S1', 'great saphenous vein at the junction')),
                       X('diameter', ('S1', 'seven millimeters')), X('reflux', ('S1', 'reflux two seconds', 2))],
                      [X('vein', ('S1', 'proximal thigh')), X('diameter', ('S1', 'six millimeters')),
                       X('reflux', ('S1', 'reflux two seconds', 1))]],
      'perforators': [[X('perforator', ('S1', 'perforator at the mid calf')), X('diameter', ('S1', 'three millimeters')),
                       X('reflux', ('S1', 'with reflux'))]]})
# R6-VIEW-2 s04: the writer lists the mid thigh first; identical values in neighbouring rows of one segment
case('r6v2_rows_in_other_order',
     ('Venous duplex of the right leg for reflux.',
      'Great saphenous vein at the junction six millimeters reflux two seconds mid thigh six millimeters reflux two '
      'seconds.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', 'six millimeters', 2)),
                       X('reflux', ('S2', 'reflux two seconds.', 2))],
                      [X('vein', ('S2', 'Great saphenous vein at the junction')),
                       X('diameter', ('S2', 'six millimeters', 1)), X('reflux', ('S2', 'reflux two seconds', 1))]]})
# the same, every value cited bare: the same words, the claim order's copies (marks only, each copy tagged)
case('rows_in_other_order_bare',
     ('Venous duplex of the right leg for reflux.',
      'Great saphenous vein at the junction six millimeters reflux two seconds, mid thigh six millimeters reflux two '
      'seconds.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', 'six millimeters', 2)),
                       X('reflux', ('S2', 'reflux two seconds', 2))],
                      [X('vein', ('S2', 'Great saphenous vein at the junction')),
                       X('diameter', ('S2', 'six millimeters', 1)), X('reflux', ('S2', 'reflux two seconds', 1))]]})
# identical values in neighbouring rows in spoken order (pair 03's and pair 09's class)
case('neighbouring_rows_same_values',
     ('Venous duplex of the right leg for reflux.', 'Proximal thigh 6.5, reflux 2.4, mid 6.5, reflux 2.4, distal 5.0, '
                                                    'reflux 2.4.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'Proximal thigh')), X('diameter', ('S2', '6.5,', 1)),
                       X('reflux', ('S2', 'reflux 2.4,', 1))],
                      [X('vein', ('S2', 'mid')), X('diameter', ('S2', '6.5,', 2)), X('reflux', ('S2', 'reflux 2.4,', 2))],
                      [X('vein', ('S2', 'distal')), X('diameter', ('S2', '5.0,')), X('reflux', ('S2', 'reflux 2.4.', 3))]]})
# two legs with identical values in one segment, each leg named in its first row
TWO_LEGS = ('Bilateral venous duplex.',
            'Right great saphenous vein at the junction 6 millimeters reflux 2 seconds, mid thigh 5 millimeters reflux 2 '
            'seconds, left great saphenous vein at the junction 6 millimeters reflux 2 seconds, mid thigh 5 millimeters '
            'reflux 2 seconds.')
case('two_legs_same_values_one_segment', TWO_LEGS, STUDY,
     {'superficial': [[X('vein', ('S2', 'Right great saphenous vein at the junction')),
                       X('diameter', ('S2', '6 millimeters', 1)), X('reflux', ('S2', 'reflux 2 seconds,', 1))],
                      [X('vein', ('S2', 'mid thigh', 1)), X('diameter', ('S2', '5 millimeters', 1)),
                       X('reflux', ('S2', 'reflux 2 seconds,', 2))],
                      [X('vein', ('S2', 'left great saphenous vein at the junction')),
                       X('diameter', ('S2', '6 millimeters', 2)), X('reflux', ('S2', 'reflux 2 seconds,', 3))],
                      [X('vein', ('S2', 'mid thigh', 2)), X('diameter', ('S2', '5 millimeters', 2)),
                       X('reflux', ('S2', 'reflux 2 seconds.', 4))]]})
# the same two legs, the writer grouping the rows by vein, every value cited bare
case('two_legs_same_values_rows_by_vein', TWO_LEGS, STUDY,
     {'superficial': [[X('vein', ('S2', 'Right great saphenous vein at the junction')),
                       X('diameter', ('S2', '6 millimeters', 1)), X('reflux', ('S2', 'reflux 2 seconds', 1))],
                      [X('vein', ('S2', 'left great saphenous vein at the junction')),
                       X('diameter', ('S2', '6 millimeters', 2)), X('reflux', ('S2', 'reflux 2 seconds', 3))],
                      [X('vein', ('S2', 'mid thigh', 1)), X('diameter', ('S2', '5 millimeters', 1)),
                       X('reflux', ('S2', 'reflux 2 seconds', 2))],
                      [X('vein', ('S2', 'mid thigh', 2)), X('diameter', ('S2', '5 millimeters', 2)),
                       X('reflux', ('S2', 'reflux 2 seconds', 4))]]})
# a name said twice, its row's values unique: the name's copy is the one right before its values
case('name_said_twice_values_unique',
     ('Bilateral venous duplex.',
      'Right leg great saphenous vein 6 millimeters reflux 2 seconds, left leg great saphenous vein 5 millimeters reflux 3 '
      'seconds.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'great saphenous vein', 1)), X('diameter', ('S2', '6 millimeters')),
                       X('reflux', ('S2', 'reflux 2 seconds,'))],
                      [X('vein', ('S2', 'great saphenous vein', 2)), X('diameter', ('S2', '5 millimeters')),
                       X('reflux', ('S2', 'reflux 3 seconds.'))]]})
# two legs in two segments: copies in different segments never compete
case('two_legs_same_values_two_segments',
     ('Bilateral venous duplex.', 'Right leg. Great saphenous vein at the junction 6 millimeters reflux 2 seconds.',
      'Left leg. Great saphenous vein at the junction 6 millimeters reflux 2 seconds.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'Right leg.'), ('S2', 'Great saphenous vein at the junction')),
                       X('diameter', ('S2', '6 millimeters')), X('reflux', ('S2', 'reflux 2 seconds.'))],
                      [X('vein', ('S3', 'Left leg.'), ('S3', 'Great saphenous vein at the junction')),
                       X('diameter', ('S3', '6 millimeters')), X('reflux', ('S3', 'reflux 2 seconds.'))]]})
# a return written as its own row (pair 10's layout), its value equal to the first row's
case('return_own_row_same_value',
     ('Venous duplex of the right leg for reflux.',
      'Great saphenous vein at the junction 6 millimeters reflux 2 seconds, mid thigh 5 millimeters reflux 2 seconds, '
      'back to the junction reflux 2 seconds.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'Great saphenous vein at the junction')), X('diameter', ('S2', '6 millimeters')),
                       X('reflux', ('S2', 'reflux 2 seconds', 1))],
                      [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '5 millimeters')),
                       X('reflux', ('S2', 'reflux 2 seconds', 2))],
                      [X('vein', ('S2', 'back to the junction')), X('reflux', ('S2', 'reflux 2 seconds', 3))]]})
# side-by-side values written as two rows (pair 07's layout), the values equal
case('side_by_side_same_value',
     ('Bilateral venous duplex.',
      'Great saphenous vein at the junction measures 6 millimeters on the right and 6 millimeters on the left.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'Great saphenous vein at the junction')), X('diameter', ('S2', '6 millimeters', 1)),
                       X('vein', ('S2', 'on the right'))],
                      [X('vein', ('S2', 'and')), X('diameter', ('S2', '6 millimeters', 2)), X('vein', ('S2', 'on the left.'))]]})
# three rows sharing a segment, each value said three times
case('three_rows_one_segment',
     ('Venous duplex of the right leg for reflux.',
      'Junction 6 millimeters reflux 2 seconds, mid thigh 6 millimeters reflux 2 seconds, knee 6 millimeters reflux 2 '
      'seconds.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'Junction')), X('diameter', ('S2', '6 millimeters', 1)),
                       X('reflux', ('S2', 'reflux 2 seconds,', 1))],
                      [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '6 millimeters', 2)),
                       X('reflux', ('S2', 'reflux 2 seconds,', 2))],
                      [X('vein', ('S2', 'knee')), X('diameter', ('S2', '6 millimeters', 3)),
                       X('reflux', ('S2', 'reflux 2 seconds.', 3))]]})
# two tables in one segment, the perforator said first (round 6's words lens, case 7)
case('two_tables_one_segment',
     ('Left leg study.', 'Mid calf perforator 3 millimeters reflux 1 second small saphenous 4 millimeters reflux 1 second.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'small saphenous')), X('diameter', ('S2', '4 millimeters')),
                       X('reflux', ('S2', 'reflux 1 second.', 2))]],
      'perforators': [[X('perforator', ('S2', 'Mid calf perforator')), X('diameter', ('S2', '3 millimeters')),
                       X('reflux', ('S2', 'reflux 1 second', 1))]]})
# two tables interleaved, every reflux value equal and bare
case('two_tables_interleaved_bare',
     ('Left leg study.',
      'Mid calf perforator reflux 1 second small saphenous junction reflux 1 second distal calf perforator reflux 1 '
      'second small saphenous mid calf reflux 1 second'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'small saphenous junction')), X('reflux', ('S2', 'reflux 1 second', 2))],
                      [X('vein', ('S2', 'small saphenous mid calf')), X('reflux', ('S2', 'reflux 1 second', 4))]],
      'perforators': [[X('perforator', ('S2', 'Mid calf perforator')), X('reflux', ('S2', 'reflux 1 second', 1))],
                      [X('perforator', ('S2', 'distal calf perforator')), X('reflux', ('S2', 'reflux 1 second', 3))]]})
# repeated values, rows in spoken order (round 6's words lens, case 3)
case('repeated_values_in_order',
     ('Right leg study.', 'Junction 6 millimeters reflux 2 seconds, mid thigh 6 millimeters reflux 2 seconds.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'Junction')), X('diameter', ('S2', '6 millimeters', 1)),
                       X('reflux', ('S2', 'reflux 2 seconds,', 1))],
                      [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '6 millimeters', 2)),
                       X('reflux', ('S2', 'reflux 2 seconds.', 2))]]})
# a self-correction and a repetition inside rows: the writer's set-aside words never pull a cell off its row
case('selfcorrection_and_repetition_inside_rows',
     ('Venous duplex of the right leg for reflux.',
      'Junction 6.2, I mean 6.5 millimeters reflux 2 seconds reflux 2 seconds, mid thigh 6.5 millimeters reflux 2 '
      'seconds.'),
     STUDY,
     {'superficial': [[X('vein', ('S2', 'Junction')), X('diameter', ('S2', '6.5 millimeters', 1)),
                       X('reflux', ('S2', 'reflux 2 seconds', 1))],
                      [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '6.5 millimeters', 2)),
                       X('reflux', ('S2', 'reflux 2 seconds.', 3))]]},
     set_aside=[{'segment': 'S2', 'words': '6.2, I mean', 'why': 'self_correction', 'kept_as': [src('S2', '6.5')]},
                {'segment': 'S2', 'words': 'reflux 2 seconds,', 'why': 'repetition',
                 'kept_as': [src('S2', 'reflux 2 seconds')]}])


# a filler set aside between a row's words and its value is no border: the value's copy after it is the row's own,
# and the copy said right before the row - the perforator's, which the writer left out - is the one asked
case('aside_inside_a_row_is_no_border',
     ('Left leg study.',
      'Mid calf perforator reflux 2 seconds small saphenous vein 4 millimeters um reflux 2 seconds deep veins normal'),
     {'study': [[sentence(src('S1'))]], 'deep': [[sentence(src('S2', 'deep veins normal'))]]},
     {'superficial': [[X('vein', ('S2', 'small saphenous vein')), X('diameter', ('S2', '4 millimeters')),
                       X('reflux', ('S2', 'reflux 2 seconds', 2))]],
      'perforators': [[X('perforator', ('S2', 'Mid calf perforator'))]]},
     set_aside=[{'segment': 'S2', 'words': 'um', 'why': 'filler', 'kept_as': []}])


# a rough bilateral run, names said in both legs, the writer's rows listed by name (rows of one name together): each
# row's cells take the copies said with it as its other cells are bound (B6d's own attack, seed 0 case 124)
BOTH_LEGS_ROUGH = ('right leg proximal thigh 4 millimeters no reflux distal thigh 4 millimeters reflux 2 seconds knee 5 '
                   'millimeters reflux 2.4 seconds mid calf perforator six millimeters reflux 2 seconds anterior accessory '
                   'vein 5.0 millimeters no reflux left leg mid thigh six millimeters reflux 1 seconds proximal thigh 6 '
                   'millimeters reflux 1 seconds anterior accessory vein 5.0 millimeters reflux 2.4 seconds distal thigh '
                   'six millimeters reflux 2 seconds',)
case('names_said_in_both_legs_rows_listed_by_name', BOTH_LEGS_ROUGH, {},
     {'superficial': [[X('vein', ('S1', 'anterior accessory vein', 1)), X('diameter', ('S1', '5.0 millimeters', 1)),
                       X('reflux', ('S1', 'no reflux', 2))],
                      [X('vein', ('S1', 'anterior accessory vein', 2)), X('diameter', ('S1', '5.0 millimeters', 2)),
                       X('reflux', ('S1', 'reflux 2.4 seconds', 2))],
                      [X('vein', ('S1', 'distal thigh', 1)), X('diameter', ('S1', '4 millimeters', 2)),
                       X('reflux', ('S1', 'reflux 2 seconds', 1))],
                      [X('vein', ('S1', 'distal thigh', 2)), X('diameter', ('S1', 'six millimeters', 3)),
                       X('reflux', ('S1', 'reflux 2 seconds', 3))],
                      [X('vein', ('S1', 'knee')), X('diameter', ('S1', '5 millimeters')),
                       X('reflux', ('S1', 'reflux 2.4 seconds', 1))],
                      [X('vein', ('S1', 'mid thigh')), X('diameter', ('S1', 'six millimeters', 2)),
                       X('reflux', ('S1', 'reflux 1 seconds', 1))],
                      [X('vein', ('S1', 'proximal thigh', 1)), X('diameter', ('S1', '4 millimeters', 1)),
                       X('reflux', ('S1', 'no reflux', 1))],
                      [X('vein', ('S1', 'proximal thigh', 2)), X('diameter', ('S1', '6 millimeters')),
                       X('reflux', ('S1', 'reflux 1 seconds', 2))]],
      'perforators': [[X('perforator', ('S1', 'mid calf perforator')), X('diameter', ('S1', 'six millimeters', 1)),
                       X('reflux', ('S1', 'reflux 2 seconds', 2))]]})


def fact(key):
    return {'fact': key, 'item': 0, 'status': 'not_dictated', 'sources': [], 'missing': 'Not said.'}


def raw_of(spec, template):
    sections = [{'section': key, 'items': [{'sentences': list(item)} for item in items]}
                for key, items in spec['sections'].items()]
    named = {section['section'] for section in sections}
    sections += [{'section': section['key'], 'items': []} for section in template.as_data()['sections']
                 if section['key'] not in named]
    tables = {key: {'rows': [{'cells': [{'column': column, 'text': ' '.join(words for _, words, _ in sources),
                                         'sources': [src(segment, words) for segment, words, _ in sources]}
                                        for column, sources in row]} for row in spec['tables'].get(key, [])]}
              for key in ('superficial', 'perforators')}
    return {'template_fit': {'fits': True, 'better_template': '', 'why': ''}, 'sections': sections,
            'facts': [fact(key) for key in FACT_KEYS], 'set_aside': spec['set_aside'], 'tables': tables}


def segments(texts):
    return [{'label': f'S{number}', 'text': text} for number, text in enumerate(texts, start=1)]


class Fresh(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)
        self.template = library.load(*TEMPLATE)
        self.others = library.other_templates(self.template, [SPECIALTY])
        self.titles = {other.id: other.print_title or other.title for other in self.others}

    def evaluation(self, name, acts=()):
        spec = CASES[name]
        stored = tables.frozen(raw_of(spec, self.template), self.template,  # B6j: B6i's untagged answer, frozen
                               [other.id for other in self.others])
        return checks.evaluate(self.template, stored, segments(spec['texts']), acts=list(acts), typed={},
                               name_to_print='', username='', other_templates=self.titles, practice_name='')

    def rows(self, evaluation, key):
        return [item for item in evaluation.sections[key] if item.row]



def read_as(word):
    """D843 (A) (2), stated by the tests (as tests/test_dictation_tables_surface.read_as): NFC, case-folded, NFC, the
    trailing sentence marks - full stop, comma, semicolon, colon, question and exclamation marks, ellipsis - off."""
    return unicodedata.normalize('NFC', unicodedata.normalize('NFC', word).casefold()).rstrip('.,;:?!\u2026')


# the cases whose writer left one copy of words a row cites uncited - the junction's 'no reflux' (R6-WORDS-2 (b)), the
# perforator's 'reflux 2 seconds': the same words said once more than they are cited, so the claim order, not where the
# copy stands, says which copy stays on the list (TheSameWordsLeftUncitedTests)
UNCITED_COPY = ('r6w2b_rough_omitted_early_value', 'aside_inside_a_row_is_no_border')
# the lead's D879 (I1) (lane B's B6i): R6-VIEW-2 s16's return, said with part of its row's name ('back to the
# junction'), stands in the proximal thigh's stretch beside the thigh's own copy of the same words - neither row's copy
# can be told from the other's, so neither is guessed: each prints nothing and its item says why (B6e's claim order gave
# the junction the thigh's copy and the thigh the return's)
NO_GUESS = {'r6v2_rough_return_merged_same_value': {('superficial', 1, 'reflux'), ('superficial', 2, 'reflux')}}


class TheRetiredTestsCasesTests(coded.FixedCasePins, SimpleTestCase):
    """The specs this module's retired tests built their answers from, each a fixed case of
    tests/dictation_coded_rule_cases.py named 'copies/<n>' (its origin the retired tests, its truth stated per cell),
    pinned as tests/test_dictation_tables_cited.py pins the rounds' cases (lane B's B6j: the lead's D885 (2))."""
    MODULE = 'copies'
