"""Release 3 (FEATURES-SPEC 2.7 and section 6; ruling D-X-51 (a) and (b); the free table's F19): every migration after
release 2's last locks at most one table a running release-2 pair reads or writes - its foreign keys' targets counted.

Release 2's rule (ops/test_install.py r2_one_table_problems; RELEASE-2-SPEC 2.3, after its deadlock reproduction: a
migration locking two tables a worker transaction writes can deadlock against it, and migrate_bounded retries only a lock
timeout) counts the indexes a migration adds, by the model each operation names. It does not see a foreign key's
target, and creating a foreign key - a CreateModel field, or an AddField - takes a SHARE ROW EXCLUSIVE lock on the table
it references as well. This module reads every migration after RELEASE_2_LAST with ast, as the installer's gate reads
them (nothing imported or run), and counts, per migration, every table it locks other than those it creates: the table of
each model an operation alters (TABLE_OPERATIONS: AddField, AlterField, AddIndex, AddConstraint and the rest) and the
target of every ForeignKey and OneToOneField it creates, in a CreateModel's fields or an AddField. "A table a running
release-2 pair reads or writes" is read as any table a migration up to RELEASE_2_LAST created - the stricter reading:
release 2 may touch any table it has - and a migration may lock at most one of them. A table a release-3 migration created
is idle while the switch runs (release 2 never names it), so locking it cannot deadlock against a release-2 transaction:
studio_foundanswer, created by 0025, is the second, idle table that 0026 and 0027 lock (ruling D-X-51 (a)).

What this reader cannot read - an operation it does not know (RunSQL, RunPython, DeleteModel...), arguments that are not
keywords, a foreign key whose target is not a literal 'studio.<model>' or settings.AUTH_USER_MODEL, a many-to-many field
(its table locks both of its models) - is a problem, never a pass. Lane A's migrations 0024 to 0028 are pinned table by
table, and each of them names the newest migration before it as its dependency, with no two migrations after release 2's
last naming the same one: a merge that leaves two leaf nodes fails here by name.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_install_fk_targets.py' -v
"""
import ast
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import guard_host, r2_one_table_problems, release_host  # noqa: E402

MIGRATIONS = Path(__file__).resolve().parents[1] / 'studio' / 'migrations'
RELEASE_2_LAST = 21  # 0021_r2_round_sweep: release 2's last migration at its frozen revision (a680d837)
USER_MODEL = 'user'  # cptstudio/settings.py: AUTH_USER_MODEL = 'studio.User'
RELATIONS = ('ForeignKey', 'OneToOneField')
TABLE_OPERATIONS = ('AddField', 'AlterField', 'RemoveField', 'RenameField', 'AddIndex', 'RemoveIndex', 'RenameIndex',
                    'AddConstraint', 'RemoveConstraint', 'AlterUniqueTogether', 'AlterIndexTogether',
                    'AlterModelTable', 'AlterOrderWithRespectTo')
STATE_ONLY = ('AlterModelOptions', 'AlterModelManagers')  # the migration state only: no SQL, so no lock
# lane A's migrations, table by table: (the models it creates, the release-2 table it locks, the idle release-3 tables it
# locks)
LANE_A = {
    '0024_r3_round_answers': (set(), {'codinground'}, set()),
    '0025_r3_found_answer': ({'foundanswer'}, {'codinground'}, set()),
    '0026_r3_found_actions': ({'answerhold', 'answerholdrelease', 'foundansweraction'}, {'user'}, {'foundanswer'}),
    '0027_r3_answer_replaces': (set(), {'codinganswer'}, {'foundanswer'}),
    '0028_r3_run_lookups': (set(), {'providerrun'}, set()),
}
# D572 (its build specification 8.9): each of its migrations adds one nullable column to one release-2 table, and locks
# nothing else
D572 = {
    '0030_workspace_added_specialties': (set(), {'workspace'}, set()),
    '0031_codinground_specialty_check': (set(), {'codinground'}, set()),
}
# Release 4.5 (the page check): one nullable column on studio_codinground, and nothing else locked
R45 = {
    '0032_codinground_page_facts': (set(), {'codinground'}, set()),
}
# The legal hold: one new table of plain ids, and nothing locked
LEGAL_HOLD = {'0033_legal_hold': ({'legalhold'}, set(), set()),
              # a practice's time zone: one nullable column, and nothing else locked
              '0034_workspace_time_zone': (set(), {'workspace'}, set())}


def setUpModule():
    guard_host()  # no test here reaches Docker, sudo, nginx or a live port (test_install)


def tearDownModule():
    release_host()


def sources(folder=MIGRATIONS) -> dict:
    """{migration name: its source} of every migration file in ``folder``."""
    return {path.stem: path.read_text(encoding='utf-8') for path in sorted(folder.glob('[0-9][0-9][0-9][0-9]_*.py'))}


def assigned(source: str, name: str):
    """The ast node a migration's Migration class assigns to ``name`` (its operations or dependencies), or None."""
    for node in ast.parse(source).body:
        if isinstance(node, ast.ClassDef) and node.name == 'Migration':
            for item in node.body:
                if (isinstance(item, ast.Assign) and len(item.targets) == 1 and isinstance(item.targets[0], ast.Name)
                        and item.targets[0].id == name):
                    return item.value
    return None


def dependencies(source: str) -> list:
    """A migration's dependencies as written, when they are literals ([] otherwise)."""
    node = assigned(source, 'dependencies')
    value = install._literal(node) if node is not None else None
    return [tuple(item) for item in value] if isinstance(value, (list, tuple)) and all(
        isinstance(item, (list, tuple)) for item in value) else []


def target(node):
    """The model a foreign key's to= names ('codinground'), or None when this reader cannot tell."""
    if (isinstance(node, ast.Attribute) and node.attr == 'AUTH_USER_MODEL' and isinstance(node.value, ast.Name)
            and node.value.id == 'settings'):
        return USER_MODEL
    value = install._literal(node)
    if isinstance(value, str) and re.fullmatch(r'studio\.[A-Za-z_]\w*', value):
        return value.split('.', 1)[1].lower()
    return None


def _field_locks(node, created: set, locked: set, unread: list):
    """Add the table a field's foreign key locks (none when it names a model this migration creates)."""
    kind, field = install._call(node)
    if kind in RELATIONS:
        model = target(field.get('to')) if field is not None else None
        if model is None:
            unread.append(f'a {kind} whose target this test cannot read')
        elif model not in created:
            locked.add(model)
    elif kind == 'ManyToManyField':
        unread.append('a ManyToManyField, whose table locks both of its models')
    elif kind is None or field is None:
        unread.append('a field this test cannot read')


def locks(source: str) -> tuple:
    """(the models a migration creates, the models whose tables it locks besides those, what this test cannot read)."""
    value = assigned(source, 'operations')
    if not isinstance(value, (ast.List, ast.Tuple)):
        return set(), set(), ['no operations list was read']
    created = set()
    for node in value.elts:
        kind, keywords = install._call(node)
        name = install._literal(keywords.get('name')) if kind == 'CreateModel' and keywords is not None else None
        if isinstance(name, str):
            created.add(name.lower())
    locked, unread = set(), []
    for node in value.elts:
        kind, keywords = install._call(node)
        if keywords is None:
            unread.append(f'{kind or "an operation"} whose arguments are not keywords this test reads')
        elif kind == 'CreateModel':
            fields = keywords.get('fields')
            if not isinstance(fields, (ast.List, ast.Tuple)):
                unread.append('a CreateModel whose fields this test cannot read')
                continue
            for pair in fields.elts:
                if isinstance(pair, ast.Tuple) and len(pair.elts) == 2:
                    _field_locks(pair.elts[1], created, locked, unread)
                else:
                    unread.append('a CreateModel field this test cannot read')
        elif kind in TABLE_OPERATIONS:
            model = install._literal(keywords.get('model_name'))
            if not isinstance(model, str):
                unread.append(f'{kind} naming no model this test reads')
                continue
            if model.lower() not in created:
                locked.add(model.lower())
            if kind in ('AddField', 'AlterField'):
                _field_locks(keywords.get('field'), created, locked, unread)
        elif kind not in STATE_ONLY:
            unread.append(f'{kind or "an operation"}: an operation this test does not read')
    return created, locked, unread


def release_2_models(found: dict) -> set:
    """Every model a migration up to RELEASE_2_LAST creates: the tables a running release-2 pair may read or write."""
    models = set()
    for name, source in found.items():
        if re.fullmatch(r'\d{4}_\w+', name) and int(name[:4]) <= RELEASE_2_LAST:
            models |= locks(source)[0]
    return models


def problems(found: dict) -> dict:
    """{migration: why} for every migration after RELEASE_2_LAST that locks more than one release-2 table, or holds
    something this test cannot read."""
    older = release_2_models(found)
    out = {}
    for name, source in sorted(found.items()):
        if not re.fullmatch(r'\d{4}_\w+', name) or int(name[:4]) <= RELEASE_2_LAST:
            continue
        _, locked, unread = locks(source)
        tables = sorted(locked & older)
        why = list(unread) + ([f'locks {len(tables)} release-2 tables: {", ".join(tables)}'] if len(tables) > 1 else [])
        if why:
            out[name] = '; '.join(why)
    return out


PROBE = ("import django.db.models.deletion\nfrom django.conf import settings\nfrom django.db import migrations, models\n"
         "\n\nclass Migration(migrations.Migration):\n    dependencies = [('studio', '0028_r3_run_lookups')]\n"
         "    operations = [\n{operations}    ]\n")
KEY = "models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, to={to})"
ID = "('id', models.BigAutoField(primary_key=True, serialize=False))"


def probe(*operations) -> dict:
    """The tree's migrations with one more, 0029_probe, holding ``operations`` (an in-memory plant, never a file)."""
    return {**sources(), '0029_probe': PROBE.format(operations=''.join(f'        {item},\n' for item in operations))}


class ForeignKeyTargetTests(unittest.TestCase):
    def test_every_release_3_migration_locks_at_most_one_release_2_table(self):
        found = sources()
        self.assertEqual(problems(found), {})
        # the control: the rule read lane A's migrations, and each locks what it is pinned to
        older = release_2_models(found)
        for name, (made, release_2, idle) in {**LANE_A, **D572, **R45, **LEGAL_HOLD}.items():
            with self.subTest(migration=name):
                created, locked, unread = locks(found[name])
                self.assertEqual((created, locked & older, locked - older, unread), (made, release_2, idle, []))

    def test_release_2_tables_are_those_created_up_to_0021(self):
        older = release_2_models(sources())
        self.assertTrue({'user', 'encounter', 'codinground', 'codinganswer', 'providerrun'} <= older, older)
        self.assertTrue(older.isdisjoint({'foundanswer', 'foundansweraction', 'answerhold', 'answerholdrelease'}))

    def test_the_rule_counts_the_targets_release_2s_rule_cannot_see(self):
        # a new table whose keys name two release-2 tables: the installer's gate and release 2's rule both pass it
        two_keys = probe(f"migrations.CreateModel(name='Probe', fields=[{ID}, ('round', {KEY.format(to=repr('studio.codinground'))}), "
                         f"('encounter', {KEY.format(to=repr('studio.encounter'))})])")
        self.assertTrue(install.migration_verdict(two_keys['0029_probe'])['safe'])
        self.assertNotIn('0029_probe', r2_one_table_problems(two_keys))
        self.assertEqual(problems(two_keys), {'0029_probe': 'locks 2 release-2 tables: codinground, encounter'})
        # an AddField on one release-2 table whose key names another
        crossed = probe("migrations.AddField(model_name='codinganswer', name='probe', "
                        f"field={KEY.format(to=repr('studio.codinground'))})")
        self.assertEqual(problems(crossed), {'0029_probe': 'locks 2 release-2 tables: codinganswer, codinground'})
        # 0025 and 0027 written as one migration: the new table's key to its round, and the answer's key to the new table
        merged = probe(f"migrations.CreateModel(name='Probe', fields=[{ID}, ('round', {KEY.format(to=repr('studio.codinground'))})])",
                       f"migrations.AddField(model_name='codinganswer', name='probe', field={KEY.format(to=repr('studio.probe'))})")
        self.assertEqual(problems(merged), {'0029_probe': 'locks 2 release-2 tables: codinganswer, codinground'})
        # a key to the user model counts as studio_user
        users = probe("migrations.AddField(model_name='codinground', name='probe', "
                      f"field={KEY.format(to='settings.AUTH_USER_MODEL')})")
        self.assertEqual(problems(users), {'0029_probe': 'locks 2 release-2 tables: codinground, user'})

    def test_a_key_to_a_table_the_migration_creates_or_to_an_idle_release_3_table_is_allowed(self):
        parent_and_child = probe(
            f"migrations.CreateModel(name='Probe', fields=[{ID}, ('round', {KEY.format(to=repr('studio.codinground'))})])",
            f"migrations.CreateModel(name='ProbeChild', fields=[{ID}, ('probe', {KEY.format(to=repr('studio.probe'))})])")
        idle = probe("migrations.AddField(model_name='codinganswer', name='probe', "
                     f"field={KEY.format(to=repr('studio.foundanswer'))})")
        for name, found in (('a key to a table it creates', parent_and_child), ('a key to an idle table', idle)):
            with self.subTest(case=name):
                self.assertEqual(problems(found), {})
        self.assertEqual(locks(idle['0029_probe'])[1], {'codinganswer', 'foundanswer'})

    def test_what_the_rule_cannot_read_is_a_problem_never_a_pass(self):
        for name, operation in (
                ('SQL', "migrations.RunSQL(sql='ALTER TABLE studio_encounter ADD COLUMN probe text')"),
                ('Python', 'migrations.RunPython(code=print)'),
                ('a model deleted', "migrations.DeleteModel(name='FoundAnswer')"),
                ('a target that is no literal', "migrations.AddField(model_name='codinganswer', name='probe', "
                                                f"field={KEY.format(to='TARGET')})"),
                ('a many-to-many field', "migrations.AddField(model_name='codinganswer', name='probe', "
                                         "field=models.ManyToManyField(to='studio.foundanswer'))"),
                ('positional arguments', "migrations.AddIndex('providerrun', models.Index(fields=['created_at'], "
                                         "name='studio_probe'))"),
                ('a key with positional arguments', "migrations.AddField(model_name='codinganswer', name='probe', "
                                                    "field=models.ForeignKey('studio.foundanswer', null=True, "
                                                    "on_delete=django.db.models.deletion.PROTECT))")):
            with self.subTest(operation=name):
                self.assertEqual(list(problems(probe(operation))), ['0029_probe'])

    def test_each_migration_follows_the_newest_before_it(self):
        found = sources()
        names = sorted(found)
        for name in (*LANE_A, *D572, *R45, *LEGAL_HOLD):
            with self.subTest(migration=name):
                self.assertEqual(dependencies(found[name]), [('studio', names[names.index(name) - 1])])
        # one leaf: no two migrations after release 2's last name the same parent
        parents = [tuple(dependencies(found[name])) for name in names
                   if int(name[:4]) > RELEASE_2_LAST and dependencies(found[name])]
        self.assertEqual(len(parents), len(set(parents)), parents)


if __name__ == '__main__':
    unittest.main()
