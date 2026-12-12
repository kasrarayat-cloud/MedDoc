"""ROUND 6'S CASES UNDER THE COPY BY SURFACE (lane B's B6d built them for its D838 (A), "the copy said with its row";
lane B's B6e holds them to the lead's D843 (A), which replaced B6d's nearness after round 7). While a table note's rows
are checked by eye (D833 (B)), each table cell prints the words its sources cite; when a source's words are said more
than once in the segment it names, it prints the copy by surface (tests/test_dictation_tables_surface.py: among the free
copies the one reading exactly as cited, then one reading as cited case-folded with only trailing sentence marks off -
a cited '.5' never takes a '5' - several such copies the same words, the first taken in the one claim order and each
tagged in the view with every row printing one of them; no free copy, release 4.2's first occurrence of those reading as
cited, N6; free copies none reading as cited, nothing printed, N2, its words asked). So over every case here: a cell
prints a copy reading as its citation; the cells citing the same words in a segment print exactly their own copies
between them - the same words, so only the marks can move - each tagged on every one of them; and no two cells citing
different words ever exchange copies. A note without a table is byte for byte release 4.2 (COMPOSITION_PINS, the
differential).

Every input here is a careful writer's answer - each row right - built the way the paid writer answered (D832); a value
the writer misplaces is the doctor's to see (D833) and is not built here. Made-up words only; nothing is sent anywhere.
"""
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


class TheCopyBySurfaceHoldsOverRoundSixsCasesTests(Fresh):
    """D843 (A) over every case: each cell prints a copy reading as its citation; cells citing the same words in a
    segment print exactly their own copies between them, each tagged on every one of them; no two cells citing different
    words exchange copies; no must-act item opens on these correct answers."""

    def test_each_cell_prints_its_words_and_no_two_cells_citing_different_words_exchange_copies(self):
        for name, spec in CASES.items():
            if name in UNCITED_COPY or name.startswith('_'):
                continue
            with self.subTest(case=name):
                evaluation = self.evaluation(name)
                self.assertTrue(evaluation.readable, evaluation.reason)
                self.assertTrue(evaluation.by_eye)
                shown = {sentence_['id']: sentence_ for section in evaluation.review()['sections']
                         for item in section['items'] for sentence_ in item['sentences']}
                groups = defaultdict(list)  # (segment, the words as read) -> [(cell, its own copy, the copy it prints)]
                for key in spec['tables']:
                    for number, item in enumerate(self.rows(evaluation, key), 1):
                        for cell in item.sentences:
                            specs = [each for column, sources in spec['tables'][key][number - 1] if column == cell.column
                                     for each in sources]
                            self.assertEqual(len(specs), len(cell.sources))
                            for (segment, words, nth), got in zip(specs, cell.sources):
                                own = checks.occurrences(evaluation.transcript, src(segment, words))[nth - 1]
                                surface = tuple(read_as(word) for word in words.split())
                                if (key, number, cell.column) in NO_GUESS.get(name, ()):
                                    self.assertIsNone(got, f'{key} row {number} {cell.column}: a guess')
                                    self.assertIn(cell.id, evaluation.unplaced)
                                    continue
                                self.assertIsNotNone(got, f'{key} row {number} {cell.column}: {words!r} printed nothing')
                                self.assertEqual(tuple(read_as(evaluation.transcript.words[p].text) for p in got),
                                                 surface, f'{key} row {number} {cell.column} prints another surface')
                                groups[(segment, surface)].append((cell, own, tuple(got)))
                for (segment, surface), members in groups.items():
                    # since lane B's B6i (the lead's D879 (I1)): each cell its OWN copy - said in its row's own stretch -
                    # never another row's copy of the same words, and tagged on no other row's copy
                    for cell, own, got in members:
                        self.assertEqual(got, own, f'the cell citing {surface} prints another copy than its own')
                        self.assertLessEqual(set(shown[cell.id]['same_words']), set(own), f'{surface}: tagged elsewhere')
                # (N15's 'joined' is the writer's layout - a cell he gave two places, side by side values - not the claim's)
                self.assertEqual([item['kind'] for item in evaluation.open if item['kind'] in ('used_twice', 'not_found')],
                                 ['not_found'] * len(NO_GUESS.get(name, ())))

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



class TheSameWordsLeftUncitedTests(Fresh):
    """D843 (A) (3) where the writer left one copy of a row's words uncited (R6-WORDS-2 (b): the junction's 'no reflux'):
    since lane B's B6i (the lead's D879 (I1)) each row citing them prints the copy said in its OWN stretch - B6e's claim
    order gave each the first free copy, the omitted row's among them, and asked the last row's own - the copy left over
    is the omitted row's, asked (a must-act entry), and no row is tagged on another's copy."""

    def left_over(self, name, words, rows):
        evaluation = self.evaluation(name)
        copies = checks.occurrences(evaluation.transcript, src(rows[0][2], words))
        cells = [next(cell for cell in self.rows(evaluation, key)[number - 1].sentences if cell.column == 'reflux')
                 for key, number, _, _ in rows]
        self.assertEqual([sorted(cell.positions) for cell in cells], [list(copies[nth - 1]) for _, _, _, nth in rows],
                         'each its own copy')
        self.assertEqual([evaluation.sentence_text(cell).rstrip('.,') for cell in cells], [words] * len(cells))
        left = [run for at, run in enumerate(copies, 1) if at not in [nth for _, _, _, nth in rows]]
        [entry] = [each for each in evaluation.review()['not_in_note'] if each['words'].rstrip('.,') == words]
        self.assertEqual((entry['start'], entry['end'], entry['decided']), (left[0][0], left[0][-1] + 1, False))
        shown = {sentence_['id']: sentence_ for section in evaluation.review()['sections']
                 for item in section['items'] for sentence_ in item['sentences']}
        self.assertEqual([shown[cell.id]['same_words'] for cell in cells], [[]] * len(cells))
        self.assertEqual([item['kind'] for item in evaluation.open if item['kind'] in ('used_twice', 'not_found')], [])

    def test_r6_words_2_b_the_rows_print_no_reflux_and_one_no_reflux_is_asked(self):
        self.left_over('r6w2b_rough_omitted_early_value', 'no reflux',
                       [('superficial', 2, 'S1', 2), ('superficial', 3, 'S1', 3)])

    def test_a_perforators_value_left_uncited_one_copy_of_the_same_words_is_asked(self):
        self.left_over('aside_inside_a_row_is_no_border', 'reflux 2 seconds', [('superficial', 1, 'S2', 2)])


class TheSurfaceComesFirstTests(Fresh):
    """D843 (A): a copy reading as the cited words, among the free copies, first - so a cited '.5' never takes a '5', not
    even when its own copy is taken: then it prints nothing (N2, a must-act item) and the '5' is asked. Two of these
    hold that guarantee under a writer's slip (the doctor's to see beside the table, D833): each cell prints the value it
    cites or nothing, never another value."""

    def test_a_cited_point_five_whose_free_copies_read_as_five_prints_nothing_and_the_five_is_asked(self):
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
        # since lane B's B6i (the lead's D879 (I1)): the mid thigh and the knee print the '.5' said with each; the
        # junction said '5' - none of the two '.5' copies is said in its stretch, so it prints nothing (NO GUESS) and its
        # '5' is asked (B6e's claim order gave the junction the mid thigh's copy and the mid thigh the knee's)
        self.assertEqual([sorted(cell.positions) for cell in reflux], [[], [14, 15, 16], [18, 19, 20]])
        self.assertEqual([evaluation.sentence_text(cell) for cell in reflux], [''] + ['reflux .5 seconds,'] * 2)
        self.assertEqual([(item['kind'], item.get('sentence')) for item in evaluation.open
                          if item['kind'] in ('used_twice', 'not_found')], [('not_found', reflux[0].id)])
        self.assertIn(reflux[0].id, evaluation.unplaced)
        self.assertEqual([(entry['start'], entry['end'], entry['words']) for entry in evaluation.review()['not_in_note']],
                         [(9, 12, 'reflux 5 seconds,')])
        shown = {sentence_['id']: sentence_ for section in evaluation.review()['sections']
                 for item in section['items'] for sentence_ in item['sentences']}
        self.assertEqual([shown[cell.id]['same_words'] for cell in reflux], [[], [], []])

    def test_a_cell_whose_citation_one_copy_reads_exactly_takes_it_by_the_surface_alone(self):
        case('_exact_by_surface',
             ('Left leg study.', 'Mid calf perforator reflux .5 seconds, small saphenous vein reflux 5 seconds.'),
             STUDY,
             {'superficial': [[X('vein', ('S2', 'small saphenous vein')), X('reflux', ('S2', 'reflux .5 seconds,', 1))]],
              'perforators': [[X('perforator', ('S2', 'Mid calf perforator')), X('reflux', ('S2', 'reflux 5 seconds', 2))]]})
        self.addCleanup(CASES.pop, '_exact_by_surface')
        evaluation = self.evaluation('_exact_by_surface')
        superficial = next(cell for cell in self.rows(evaluation, 'superficial')[0].sentences if cell.column == 'reflux')
        perforator = next(cell for cell in self.rows(evaluation, 'perforators')[0].sentences if cell.column == 'reflux')
        self.assertEqual((evaluation.sentence_text(superficial), evaluation.sentence_text(perforator)),
                         ('reflux .5 seconds,', 'reflux 5 seconds.'), 'each prints the value it cites')
        self.assertNotIn('used_twice', [item['kind'] for item in evaluation.open])

    def test_a_cited_point_five_whose_copy_another_cell_prints_is_never_a_five(self):
        spec = CASES['r6w1_perforator_first_decimal']
        both = json.loads(json.dumps(spec))
        both['tables']['superficial'][1][2] = ('reflux', [('S3', 'reflux .5 seconds,', 1)])
        CASES['_both_cite_point_five'] = both
        self.addCleanup(CASES.pop, '_both_cite_point_five')
        evaluation = self.evaluation('_both_cite_point_five')
        vein, perforator = (cell for item in (self.rows(evaluation, 'superficial')[1], self.rows(evaluation, 'perforators')[0])
                            for cell in item.sentences if cell.column == 'reflux')
        # since lane B's B6i (the lead's D879 (I1)): the perforator prints the '.5' said in its own stretch; the vein's
        # stretch holds none, and the '.5' is the one copy reading as cited - the writer's cited copy - so both print it
        # and the used-twice item asks where it is kept (B6e gave it to the vein alone and asked the perforator)
        self.assertEqual((evaluation.sentence_text(vein), sorted(vein.positions)), ('reflux .5 seconds,', [24, 25, 26]))
        self.assertEqual((evaluation.sentence_text(perforator), sorted(perforator.positions)),
                         ('reflux .5 seconds,', [24, 25, 26]))
        [twice] = [item for item in evaluation.open if item['kind'] == 'used_twice']
        self.assertEqual(set(twice['sentences']), {vein.id, perforator.id})
        self.assertEqual([item['kind'] for item in evaluation.open if item['kind'] == 'not_found'], [])
        five = evaluation.review()['not_in_note']
        self.assertEqual([(entry['start'], entry['end'], entry['words']) for entry in five],
                         [(32, 35, 'reflux 5 seconds.')], "the unprinted '5' is asked, never printed for '.5'")

    def test_two_bare_citations_whose_one_copy_reads_exactly_are_the_same_words_each_takes_a_copy(self):
        """R7-WORDS-2's class: the writer cites 'reflux two seconds' for both rows and only the first copy reads so
        exactly ('seconds.' ends the second) - no exact tier decides: since lane B's B6i (the lead's D879 (I1)) each row
        prints the copy said in its own stretch, listed against the spoken order or not; no 'used twice', nothing asked,
        each row tagged on its own copy alone."""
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
        self.assertEqual([sorted(cell.positions) for cell in reflux], [[23, 24, 25], [16, 17, 18]])
        self.assertEqual([item['kind'] for item in evaluation.open if item['kind'] in ('used_twice', 'not_found')], [])
        self.assertEqual(evaluation.review()['not_in_note'], [])
        shown = {sentence_['id']: sentence_ for section in evaluation.review()['sections']
                 for item in section['items'] for sentence_ in item['sentences']}
        self.assertEqual([shown[cell.id]['same_words'] for cell in reflux], [[], []])


class TheSentencesClaimInTheOneOrderTests(Fresh):
    """D843 (A): a table note's sentences claim by surface too: where a row and a sentence cite the same words, the row
    takes the copy of its own stretch first and the sentence the next - the same words - and, since lane B's B6i (the
    lead's D879 (I1)), the row is tagged on its own copy alone: the copy the sentence prints is the sentence's."""

    def test_the_row_takes_the_first_free_copy_and_the_sentence_the_next(self):
        case('_sentence_and_cell',
             ('Venous duplex of the right leg for reflux.', 'Junction 6 millimeters reflux 2 seconds, reflux 2 seconds, noted.'),
             {'study': [[sentence(src('S1'))]], 'superficial': [[sentence(src('S2', 'reflux 2 seconds,'))]]},
             {'superficial': [[X('vein', ('S2', 'Junction')), X('diameter', ('S2', '6 millimeters')),
                               X('reflux', ('S2', 'reflux 2 seconds,', 1))]]})
        self.addCleanup(CASES.pop, '_sentence_and_cell')
        evaluation = self.evaluation('_sentence_and_cell')
        [own] = [item.sentences[0] for item in evaluation.sections['superficial'] if not item.row]
        self.assertEqual(sorted(own.positions), [14, 15, 16])
        [row] = self.rows(evaluation, 'superficial')
        reflux = next(cell for cell in row.sentences if cell.column == 'reflux')
        self.assertEqual(sorted(reflux.positions), [11, 12, 13])
        shown = {sentence_['id']: sentence_ for section in evaluation.review()['sections']
                 for item in section['items'] for sentence_ in item['sentences']}
        self.assertEqual(shown[reflux.id]['same_words'], [])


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
                   'content': [{'type': 'text', 'text': json.dumps(tables.tag(raw_of(spec, template), spec['texts']), ensure_ascii=False,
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
    """D838 (A), then D843 (A), on the paid writer test's 20 real answers: no change - every cell prints what it printed
    at 383fa6557 and at c2cc564f3 (each row there in spoken order and each value cited as said or bare, so the first free
    copy reading as cited is each cell's own)."""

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
