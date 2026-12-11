"""THE COPY SAID WITH ITS ROW (lane B's B6d: the lead's D838 (A), after round 6's R6-WORDS-1, R6-WORDS-2 and R6-VIEW-2).
While a table note's rows are checked by eye (D833 (B)), each table cell prints the words its sources cite; when a
source's words are said more than once in the segment it names, the copy it prints is THE COPY SAID WITH ITS ROW: a copy
whose surface text equals the cited words first (a cited '.5' never takes a '5'), then a free copy, then the one nearest
its row's other words - a value after its row's name and before another row's or sentence's words, a name before its
row's values - with every row's single-copy cells placed first and the nearest pairs bound first; then release 4.2's
first free copy. So no cell takes another row's, leg's or table's copy while its own is free. Sentences keep release
4.2's claim (a note without a table is byte for byte release 4.2: COMPOSITION_PINS, the differential).

Every input here is a careful writer's answer - each row right - built the way the paid writer answered (D832); a value
the writer misplaces is the doctor's to see (D833) and is not built here. Made-up words only; nothing is sent anywhere.
"""
from __future__ import annotations

import hashlib
import json

from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from dictation import library
from dictation import models as dm
from dictation.note import checks, schema, stage
from dictation.note import request as note_request
from tests import dictation_support as ds
from tests.test_dictation_sign_path import NOW, TableSignPathTests
from tests.test_dictation_tables_paid_replay import DOCUMENTS, SPECIALTY, TEMPLATE, segments_of, stored_answer

FACT_KEYS = ('legs', 'extent', 'reflux_position', 'reflux_times', 'diameters', 'clot_notified')
# what the cells of the paid writer test's 20 real answers printed at 383fa6557 (B6c) - every row in spoken order, so
# each cell already printed the copy said with its row (round 6's verifier: the 20 ambiguous sources all sit in one
# table in spoken order); B6d changes none of them. Each value is sha256 of the JSON of [[cell id, its positions]] in
# the note's order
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
    checks.occurrences() of those words in that segment - the cell must print (the copy said with its row)."""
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
# the same, cited bare: no copy's surface equals the cited words, so nearness decides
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
# the same, every value cited bare and no copy's surface equal to it: nearness alone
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
        stored = schema.read_answer(json.dumps(raw_of(spec, self.template)), template=self.template,
                                    other_template_ids=[other.id for other in self.others])
        return checks.evaluate(self.template, stored, segments(spec['texts']), acts=list(acts), typed={},
                               name_to_print='', username='', other_templates=self.titles, practice_name='')

    def rows(self, evaluation, key):
        return [item for item in evaluation.sections[key] if item.row]

    def said_with_its_row(self, evaluation, spec, key, number, column):
        want = set()
        for row_spec in [spec['tables'][key][number - 1]]:
            for each_column, sources in row_spec:
                if each_column != column:
                    continue
                for segment, words, nth in sources:
                    want.update(checks.occurrences(evaluation.transcript, src(segment, words))[nth - 1])
        return want


class TheCopySaidWithItsRowTests(Fresh):
    """D838 (A): every cell of every case prints the copy said with its row - never another row's, leg's or table's
    while its own is free."""

    def test_each_cell_prints_the_copy_said_with_its_row(self):
        for name, spec in CASES.items():
            with self.subTest(case=name):
                evaluation = self.evaluation(name)
                self.assertTrue(evaluation.readable, evaluation.reason)
                self.assertTrue(evaluation.by_eye)
                for key in spec['tables']:
                    for number, item in enumerate(self.rows(evaluation, key), 1):
                        for cell in item.sentences:
                            self.assertEqual(set(cell.positions),
                                             self.said_with_its_row(evaluation, spec, key, number, cell.column),
                                             f'{key} row {number} {cell.column}: '
                                             f'{evaluation.sentence_text(cell)!r}')

    def test_r6_words_1_the_values_print_in_their_own_tables_and_the_shown_text_says_so(self):
        evaluation = self.evaluation('r6w1_perforator_first_decimal')
        superficial = {cell.column: evaluation.sentence_text(cell)
                       for cell in self.rows(evaluation, 'superficial')[1].sentences}
        perforator = {cell.column: evaluation.sentence_text(cell)
                      for cell in self.rows(evaluation, 'perforators')[0].sentences}
        self.assertEqual((superficial['reflux'], perforator['reflux']), ('reflux 5 seconds.', 'reflux .5 seconds,'))
        self.assertIn('Reflux: reflux 5 seconds.', evaluation.text)
        self.assertIn('Reflux: reflux .5 seconds,', evaluation.text)
        self.assertNotIn('Reflux: reflux .5 seconds,; ', evaluation.text.split('Perforator')[0])

    def test_r6_words_2_b_the_junctions_own_copy_is_the_one_asked(self):
        evaluation = self.evaluation('r6w2b_rough_omitted_early_value')
        [entry] = evaluation.review()['not_in_note']
        self.assertEqual((entry['start'], entry['end'], entry['words']), (7, 9, 'no reflux'))
        self.assertEqual([choice['choice'] for choice in entry['choices']], [checks.LEAVE_OUT])


class TheSurfaceComesFirstTests(Fresh):
    """D838 (A): copies whose surface text equals the cited words come first, so a cited '.5' never takes a '5' - not
    even when its own copy is taken: then it is used twice (N6, a must-act item), never another value printed. Two of
    these hold that guarantee under a writer's slip (the doctor's to see beside the table, D833): each cell still prints
    the value it cites, never one nearness chose for it."""

    def test_a_cited_point_five_whose_exact_copies_are_all_taken_takes_the_first_of_them_never_a_five(self):
        case('_point_five_after_a_five',
             ('Venous duplex of the right leg for reflux.',
              'Junction reflux 5 seconds, mid thigh reflux .5 seconds, knee reflux .5 seconds,'),
             STUDY,
             {'superficial': [[X('vein', ('S2', 'Junction')), X('reflux', ('S2', 'reflux .5 seconds,', 2))],
                              [X('vein', ('S2', 'mid thigh')), X('reflux', ('S2', 'reflux .5 seconds,', 2))],
                              [X('vein', ('S2', 'knee')), X('reflux', ('S2', 'reflux .5 seconds,', 3))]]})
        self.addCleanup(CASES.pop, '_point_five_after_a_five')
        evaluation = self.evaluation('_point_five_after_a_five')
        reflux = [next(cell for cell in item.sentences if cell.column == 'reflux')
                  for item in self.rows(evaluation, 'superficial')]
        self.assertEqual([sorted(cell.positions) for cell in reflux], [[14, 15, 16], [14, 15, 16], [18, 19, 20]])
        self.assertEqual([evaluation.sentence_text(cell) for cell in reflux], ['reflux .5 seconds,'] * 3)
        self.assertIn('used_twice', [item['kind'] for item in evaluation.open])
        self.assertEqual([(entry['start'], entry['end'], entry['words']) for entry in evaluation.review()['not_in_note']],
                         [(9, 12, 'reflux 5 seconds,')])

    def test_a_cell_whose_citation_one_copy_reads_exactly_is_placed_before_any_nearness(self):
        case('_exact_before_nearness',
             ('Left leg study.', 'Mid calf perforator reflux .5 seconds, small saphenous vein reflux 5 seconds.'),
             STUDY,
             {'superficial': [[X('vein', ('S2', 'small saphenous vein')), X('reflux', ('S2', 'reflux .5 seconds,', 1))]],
              'perforators': [[X('perforator', ('S2', 'Mid calf perforator')), X('reflux', ('S2', 'reflux 5 seconds', 2))]]})
        self.addCleanup(CASES.pop, '_exact_before_nearness')
        evaluation = self.evaluation('_exact_before_nearness')
        superficial = next(cell for cell in self.rows(evaluation, 'superficial')[0].sentences if cell.column == 'reflux')
        perforator = next(cell for cell in self.rows(evaluation, 'perforators')[0].sentences if cell.column == 'reflux')
        self.assertEqual((evaluation.sentence_text(superficial), evaluation.sentence_text(perforator)),
                         ('reflux .5 seconds,', 'reflux 5 seconds.'), 'each prints the value it cites')
        self.assertNotIn('used_twice', [item['kind'] for item in evaluation.open])

    def test_a_cited_point_five_whose_copy_another_cell_prints_is_used_twice_never_a_five(self):
        spec = CASES['r6w1_perforator_first_decimal']
        both = json.loads(json.dumps(spec))
        both['tables']['superficial'][1][2] = ('reflux', [('S3', 'reflux .5 seconds,', 1)])
        CASES['_both_cite_point_five'] = both
        self.addCleanup(CASES.pop, '_both_cite_point_five')
        evaluation = self.evaluation('_both_cite_point_five')
        reflux = [cell for item in (self.rows(evaluation, 'superficial')[1], self.rows(evaluation, 'perforators')[0])
                  for cell in item.sentences if cell.column == 'reflux']
        self.assertEqual([evaluation.sentence_text(cell) for cell in reflux], ['reflux .5 seconds,'] * 2)
        self.assertEqual([sorted(cell.positions) for cell in reflux], [[24, 25, 26]] * 2)
        self.assertIn('used_twice', [item['kind'] for item in evaluation.open])
        five = evaluation.review()['not_in_note']
        self.assertEqual([(entry['start'], entry['end'], entry['words']) for entry in five],
                         [(32, 35, 'reflux 5 seconds.')], "the unprinted '5' is asked, never printed for '.5'")


    def test_two_bare_citations_whose_surface_one_copy_has_both_take_it_and_the_other_copy_is_asked(self):
        """The surface tier is the cited text's: when the writer cites 'reflux two seconds' for both rows and only the
        first copy reads so ('seconds.' ends the second), both cells print the first copy - used twice, a must-act
        item naming both rows - and the second copy is on the list, asked: nothing printed that was not cited, and
        nothing hidden."""
        case('_bare_equals_one_copy',
             ('Venous duplex of the right leg for reflux.',
              'Great saphenous vein at the junction six millimeters reflux two seconds mid thigh six millimeters reflux '
              'two seconds.'),
             STUDY,
             {'superficial': [[X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', 'six millimeters', 2)),
                               X('reflux', ('S2', 'reflux two seconds', 1))],
                              [X('vein', ('S2', 'Great saphenous vein at the junction')),
                               X('diameter', ('S2', 'six millimeters', 1)), X('reflux', ('S2', 'reflux two seconds', 1))]]})
        self.addCleanup(CASES.pop, '_bare_equals_one_copy')
        evaluation = self.evaluation('_bare_equals_one_copy')
        reflux = [next(cell for cell in item.sentences if cell.column == 'reflux')
                  for item in self.rows(evaluation, 'superficial')]
        self.assertEqual([sorted(cell.positions) for cell in reflux], [[16, 17, 18]] * 2)
        self.assertEqual([item['kind'] for item in evaluation.open if item['kind'] == 'used_twice'], ['used_twice'])
        self.assertEqual([(entry['start'], entry['end'], entry['words']) for entry in evaluation.review()['not_in_note']],
                         [(23, 26, 'reflux two seconds.')])


class TheSentencesKeepTheirClaimTests(Fresh):
    """D838 (A): sentences keep release 4.2's claim - a sentence's source with several copies takes its first free copy
    in the one claim order, before any cell chooses among its copies; a cell never takes a sentence's word."""

    def test_a_sentence_takes_its_first_free_copy_and_the_cell_the_one_left(self):
        # both copies read exactly as cited, so no surface decides: only the order does - and the cell's nearness alone
        # would take the first copy, right after its row's diameter
        case('_sentence_and_cell',
             ('Venous duplex of the right leg for reflux.', 'Junction 6 millimeters reflux 2 seconds, reflux 2 seconds, noted.'),
             {'study': [[sentence(src('S1'))]], 'superficial': [[sentence(src('S2', 'reflux 2 seconds,'))]]},
             {'superficial': [[X('vein', ('S2', 'Junction')), X('diameter', ('S2', '6 millimeters')),
                               X('reflux', ('S2', 'reflux 2 seconds,', 2))]]})
        self.addCleanup(CASES.pop, '_sentence_and_cell')
        evaluation = self.evaluation('_sentence_and_cell')
        [own] = [item.sentences[0] for item in evaluation.sections['superficial'] if not item.row]
        self.assertEqual(sorted(own.positions), [11, 12, 13], "release 4.2's first free copy")
        [row] = self.rows(evaluation, 'superficial')
        reflux = next(cell for cell in row.sentences if cell.column == 'reflux')
        self.assertEqual(sorted(reflux.positions), [14, 15, 16])


class TheCopySaidWithItsRowIsSignedTests(TableSignPathTests):
    """R6-WORDS-1's own input through every lane (round 6's words lens signed the swap so): the writer's answer
    replayed by lane T's stage, the page's own code for every click, the real Sign, both files and the hand-off - each
    reflux value printed, signed, coded and filed in its own table."""
    test_a_replayed_table_note_is_signed_shown_coded_and_printed_byte_for_byte = None
    test_t8_a_value_drawn_under_another_column_is_never_signed = None

    def replayed(self, name):
        self.assertEqual(name, 'table')
        spec = CASES['r6w1_perforator_first_decimal']
        template = library.load(*self.TEMPLATE)
        dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING, template_id=template.id,
                                 template_version=template.version, now=NOW)
        dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256=template.sha256)
        dictation.refresh_from_db()
        text = ' '.join(spec['texts'])
        transcript = dm.TranscriptVersion.objects.create(
            dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text, sha256=ds.sha(text), created_by=self.user,
            segments=segments(spec['texts']))
        request = note_request.for_draft(dictation, transcript, template)
        message = {'id': 'msg_synthetic_replay_copies', 'type': 'message', 'role': 'assistant',
                   'model': note_request.NOTE_MODEL,
                   'content': [{'type': 'text', 'text': json.dumps(raw_of(spec, template), ensure_ascii=False,
                                                                   separators=(',', ':'))}],
                   'stop_reason': 'end_turn', 'stop_sequence': None, 'usage': {'input_tokens': 0, 'output_tokens': 0}}
        (Path(settings.NOTE_REPLAY_DIR) / f'{request.sha256}.json').write_text(json.dumps(message), encoding='utf-8')
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                             state=dm.DictationJob.RUNNING, params={}, requested_by=self.user)
        outcome = stage.write_note(job, now=NOW)
        self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED, outcome)
        dictation.refresh_from_db()
        return dictation, template

    def test_each_reflux_value_is_signed_coded_and_filed_in_its_own_table(self):
        dictation, template, detail, page, body, answer = self.walk('table')
        self.assertShownSignedCodedPrinted(dictation, template, detail, page, body, answer)
        rows = [line['text'] for line in detail['review']['lines'] if line['kind'] == 'row']
        superficial = 'Vein and segment: small saphenous vein; Diameter: 4 millimeters,; Reflux: reflux 5 seconds.'
        perforator = 'Perforator and site: Mid calf perforator; Diameter: 3 millimeters,; Reflux: reflux .5 seconds,'
        self.assertIn(superficial, rows)
        self.assertIn(perforator, rows)
        signed = dm.NoteSignature.objects.get(dictation=dictation).text
        self.assertIn(superficial, signed)
        self.assertIn(perforator, signed)
        self.assertEqual(dm.DictationLink.objects.get(dictation=dictation).revision.pasted_text, signed)
        tables = [part for part in self.word_paragraphs(self.downloaded(dictation, 'docx')) if isinstance(part, list)]
        by_first = {row[0]: row for table in tables for row in table}
        self.assertEqual(by_first['small saphenous vein'], ['small saphenous vein', '4 millimeters,', 'reflux 5 seconds.'])
        self.assertEqual(by_first['Mid calf perforator'], ['Mid calf perforator', '3 millimeters,', 'reflux .5 seconds,'])
        pdf = self.pdf_text(self.downloaded(dictation, 'pdf'))
        self.assertIn('small saphenous vein\n4 millimeters,\nreflux 5 seconds.\n', pdf)
        self.assertIn('Mid calf perforator\n3 millimeters,\nreflux .5 seconds,\n', pdf)


class ThePaidAnswersDoNotChangeTests(Fresh):
    """D838 (A) on the paid writer test's 20 real answers: no change - every cell prints what it printed at 383fa6557
    (each row there in spoken order, so each cell already printed the copy said with its row)."""

    def test_every_cell_of_the_20_paid_answers_prints_as_at_383fa6557(self):
        for document in DOCUMENTS:
            with self.subTest(doc=document['doc']):
                evaluation = checks.evaluate(self.template, stored_answer(document, self.template, self.others),
                                             segments_of(document['text']), acts=(), typed={}, name_to_print='',
                                             username='', other_templates=self.titles, practice_name='')
                cells = [[cell.id, sorted(cell.positions)] for key in evaluation.template.section_keys
                         for item in evaluation.sections[key] if item.row for cell in item.sentences]
                self.assertEqual(hashlib.sha256(json.dumps(cells).encode()).hexdigest(),
                                 CELLS_AS_383FA6557[document['doc']])
