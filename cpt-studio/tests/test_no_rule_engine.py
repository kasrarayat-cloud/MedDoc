"""No code-family rule set (FIX-SPEC-2 section 8; the owner's condition: the earlier engine is not built again). The
dormant endoscopy rule set of studio/reference/passages.py - its retrieval, the rules that grouped codes into endoscopic
families and picked NCCI rules by code ranges and code lists, and the constants only they used - is gone; the passage
data files and their import stay. No product module carries a CPT code range or a per-code rule table. Read-only:
nothing is imported but the passages module.

Release 3.2 (D503; the owner's D499, D351 and D358: never the old engine again): the second check's CMS reference facts
(studio/reference/cms_facts.py) hold no code, no modifier and no bound of a range, and read their rows only by the keys
the first coder wrote - never by a range, a prefix or a pattern of codes. Beside them studio/reference/hcpcs_codes.py
(rulings HE-1 and HE-2, 2026-12-27) reads CMS's entries by the codes the first coder wrote and by the day an entry
began, and compares one thing of an entry, its two days with the date of service, to choose what the check is shown."""
import ast
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from studio.reference import passages

STUDIO = Path(settings.BASE_DIR) / 'studio'
REMOVED = ('retrieve', '_endoscopy_rules', '_pfs_queries', '_facts', '_index', '_unapplied',
           'ENDOSCOPY', 'MULTIPLE_SURGERY', 'RULE_4_RANGES', 'RULE_7_CODES', 'RULE_16_CODES', 'NO_DATE_NOTE',
           'NOT_CONNECTED', 'FACT_LABELS', 'TOPIC_ORDER')


def code_number(node) -> bool:
    """A literal that reads as a CPT code: a five-digit string, or a five-digit integer from 10000 to 99999."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return len(node.value) == 5 and node.value.isascii() and node.value.isdigit()
    return isinstance(node, ast.Constant) and type(node.value) is int and 10000 <= node.value <= 99999


class NoRuleSetTests(SimpleTestCase):
    def test_the_dormant_endoscopy_rule_set_is_gone_and_the_import_stays(self):
        for name in REMOVED:
            with self.subTest(name=name):
                self.assertFalse(hasattr(passages, name), name)
        for name in ('import_data_file', 'read_data_file', 'parse_data', 'load_passages', 'bundled_files', 'TOPICS'):
            with self.subTest(kept=name):
                self.assertTrue(hasattr(passages, name), name)
        self.assertTrue((STUDIO / 'reference' / 'data').is_dir())
        self.assertTrue((STUDIO / 'management' / 'commands' / 'import_passages.py').is_file())

    def test_no_product_module_holds_a_table_or_range_of_cpt_codes(self):
        found = []
        for path in sorted(STUDIO.rglob('*.py')):
            if 'migrations' in path.parts:
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                if isinstance(node, (ast.Tuple, ast.List, ast.Set)) and any(code_number(item) for item in node.elts):
                    found.append(f'{path.relative_to(STUDIO)}:{node.lineno}')
        self.assertEqual(found, [])

    def test_the_reference_facts_hold_no_code_and_read_no_range_of_codes(self):
        code = re.compile(r'(?<![0-9A-Za-z])(?:[0-9]{4}[0-9FTU]|[A-Z][0-9]{4})(?![0-9A-Za-z])')
        modifier = re.compile(r'[0-9A-Z]{2}')
        for name in ('cms_facts.py', 'hcpcs_codes.py'):
            source = (STUDIO / 'reference' / name).read_text(encoding='utf-8')
            literals = [node.value for node in ast.walk(ast.parse(source))
                        if isinstance(node, ast.Constant) and isinstance(node.value, str)]
            with self.subTest(module=name):
                self.assertEqual([value for value in literals if code.search(value) or modifier.fullmatch(value)], [])
            for lookup in ('__range', '__gt', '__lt', '__startswith', '__istartswith', '__regex', '__iregex',
                           '__contains', '__icontains', '__endswith'):
                with self.subTest(module=name, lookup=lookup):
                    self.assertNotIn(lookup, source)

    def test_an_entry_is_found_by_the_code_written_or_its_first_day_and_nothing_else(self):
        """Ruling HE-2 (2026-12-27) in Python's own terms: the module that looks up CMS's entries calls nothing that
        reads a code or a word by its letters, looks a row up by the code written or by the day it began, cuts no text,
        and of an entry compares its days alone, with the date of service."""
        nodes = list(ast.walk(ast.parse((STUDIO / 'reference' / 'hcpcs_codes.py').read_text(encoding='utf-8'))))
        calls = [node for node in nodes if isinstance(node, ast.Call)]
        self.assertEqual({call.func.attr for call in calls if isinstance(call.func, ast.Attribute)},
                         {'getLogger', 'warning', 'atomic', 'filter', 'first', 'order_by', 'values_list', 'get',
                          'setdefault', 'append', 'items', 'isoformat', 'fromisoformat', 'format', 'join', 'split'})
        self.assertEqual({word.arg for call in calls if ast.unparse(call.func).endswith('.filter')
                          for word in call.keywords},
                         {'kind', 'key', 'sha256', 'source', 'modifier', 'code__in', 'facts__added'})
        self.assertEqual([node.lineno for node in nodes if isinstance(node, ast.Slice)], [])
        self.assertEqual({ast.unparse(node) for node in nodes if isinstance(node, ast.Compare)}, {
            'day is None', 'source.effective_start <= day', 'day <= source.effective_end', 'kept is None',
            'source is None', 'code in listed', "set(facts) == {'descriptor', 'added', 'terminated'}",
            "facts['terminated'] is None", 'last is not None', 'len(whole(part)) > MAX_BLOCK_CHARS',
            'len(whole(part + more)) > MAX_BLOCK_CHARS',
            # an entry's days with the day of the service: whether it is in force on it, and whether it ended before it
            "facts['added'] <= day.isoformat() <= (facts['terminated'] or day.isoformat())", 'last < day.isoformat()'})
