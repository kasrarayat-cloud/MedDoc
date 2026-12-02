"""Release 3 (FEATURES-SPEC R3-1; D-F-55, D-X-45, D-X-92): which of release 3's two features act in a workspace.

for_workspace(workspace) is the one reader of the two switches, settings.ICD10 and settings.AUTO_ANSWER, and of their
scope, settings.FEATURE_SPECIALTIES. Every reader of a feature asks it, never the settings: the coder's systems and the
round's ICD-10-CM mode (lane C), the answer step, the automatic round and the answers endpoint's corrected date of
service (lane A), the page, the reports and the records (lane U). Release 3.2 (D503): cms_facts_for(workspace) is the
one reader of a third switch, settings.CMS_FACTS, within the same scope - its own reader, so for_workspace's pair is
unchanged. tests/test_features.py holds, by reading the source of studio/ and cptstudio/, that no other module reads
those four settings.

The scope is one of two kinds. FEATURE_SPECIALTIES = ('all',) (settings.FEATURE_SCOPE_ALL alone; the owner's D459,
the lead's D-X-92) puts every workspace that has a category inside it - the three specialties and any category added
later, whatever its slug - which is what release 3 installs (ops/install.py). A tuple of slugs puts inside it a
workspace whose category's slug is listed, and gives any other workspace 'off' and 'off', whatever the settings say, so
its documents are coded and shown exactly as release 2 codes and shows them (F1); the settings' default is such a
list, gastroenterology alone, so the flags-off pins hold. A workspace with no category (an unsaved one) is outside
either. The scope reads the workspace's category and nothing else - never the document, the member, the round, the
date or the workspace's name. It changes no code and no instruction, and every workspace in scope is sent the same
requests, so it is no coding rule in D358's sense, nor a specialty's own engine or routing in D390 (b)'s (D-F-55).

It issues no database statement of its own: callers load the category with the workspace (select_related('category'),
or 'workspace__category' from an encounter or a round), so release 2's statement budgets hold (FEATURES-SPEC 2.2). A
workspace whose category was not loaded makes Django fetch that one row under a scope of slugs, a statement those
budgets count, and none under ('all',), which needs no more than the workspace's category_id; nothing else is read.
Nothing happens at import: the web's master imports every module it serves before it forks (tests/test_web_process.py),
and django.conf.settings is read only when for_workspace is called.
"""
from __future__ import annotations

from typing import NamedTuple

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

# The value both features take outside their scope, and the default of both switches (cptstudio/settings.py).
FEATURE_OFF = 'off'


class FeaturesInForce(NamedTuple):
    """The two features' values in force in one workspace: ``icd10`` ('off', 'on' or 'checker') and ``auto_answer``
    ('off', 'show' or 'auto'). A tuple, so ``icd10, auto_answer = for_workspace(workspace)`` reads it too, and it equals
    ``('off', 'off')`` outside the scope."""
    icd10: str
    auto_answer: str


def for_workspace(workspace) -> FeaturesInForce:
    """The (icd10, auto_answer) pair in force in ``workspace``: settings.ICD10 and settings.AUTO_ANSWER for a workspace
    with a category when settings.FEATURE_SPECIALTIES is ('all',) - every category, present and future, its slug never
    read (D-X-92) - or when its category's slug is in a scope of slugs; 'off' and 'off' otherwise - and for a workspace
    with no category (an unsaved one; a stored workspace always has one), under either scope. Load the category with
    the workspace: under a scope of slugs this reads ``workspace.category``, and a category not loaded costs a
    statement (the module's docstring).

    ImproperlyConfigured, before anything is read, for what cptstudio/settings.py never gives and only an override in a
    test could: a switch outside its set (ICD10_MODES, AUTO_ANSWER_MODES), or a scope that is neither ('all',) - the
    one copy settings.FEATURE_SCOPE_ALL, alone - nor a non-empty tuple of SPECIALTY_SLUGS, each named once:
    settings.py's own refusal, from the same one copy of each ('all' beside a slug, in another case, with a space, or
    beside an empty member is refused, as settings.py refuses it; a string would be searched as text, any part of it
    matching, rather than as a list of slugs; a mistyped slug would leave its specialty out, so a test of a feature
    turned on would run release 2's path and pass for the wrong reason). So what this answers is always one of the
    documented values, for a scope production can hold."""
    icd10, auto_answer, scope = settings.ICD10, settings.AUTO_ANSWER, settings.FEATURE_SPECIALTIES
    if (icd10 not in settings.ICD10_MODES or auto_answer not in settings.AUTO_ANSWER_MODES
            or _scope_refused(scope)):
        raise ImproperlyConfigured('settings.ICD10, AUTO_ANSWER and FEATURE_SPECIALTIES must be values '
                                   'cptstudio/settings.py gives: off/on/checker, off/show/auto, and (\'all\',) or a '
                                   'non-empty tuple of SPECIALTY_SLUGS, each once.')
    if not _in_scope(workspace, scope):
        return FeaturesInForce(FEATURE_OFF, FEATURE_OFF)
    return FeaturesInForce(icd10, auto_answer)


def cms_facts_for(workspace) -> str:
    """Release 3.2 (D503; the owner's D499): the CMS reference facts' mode in force in ``workspace`` - 'off' or
    'checker' -: settings.CMS_FACTS inside the features' scope (FEATURE_SPECIALTIES, read as for_workspace reads it),
    'off' outside it and for a workspace with no category. Its own reader, so the callers of for_workspace's pair are
    unchanged. 'checker' gives the second check, in a round coded with ICD-10 on and only there (studio.jobs.
    context_snapshot), the facts studio.reference.cms_facts renders; nothing else reads it. With the switch off it
    reads nothing; on, what for_workspace reads (the workspace's category under a scope of slugs).

    ImproperlyConfigured, before anything is read, for what cptstudio/settings.py never gives and only an override in a
    test could: a value outside CMS_FACTS_MODES, or a scope for_workspace refuses."""
    mode, scope = settings.CMS_FACTS, settings.FEATURE_SPECIALTIES
    if not isinstance(mode, str) or mode not in settings.CMS_FACTS_MODES or _scope_refused(scope):
        raise ImproperlyConfigured('settings.CMS_FACTS and FEATURE_SPECIALTIES must be values cptstudio/settings.py '
                                   'gives: off/checker, and (\'all\',) or a non-empty tuple of SPECIALTY_SLUGS, each '
                                   'once.')
    if mode == FEATURE_OFF or not _in_scope(workspace, scope):
        return FEATURE_OFF
    return mode


def _scope_refused(scope) -> bool:
    """Whether ``scope`` is a value cptstudio/settings.py never gives (for_workspace's docstring): neither ('all',) -
    settings.FEATURE_SCOPE_ALL, alone - nor a non-empty tuple of SPECIALTY_SLUGS, each named once."""
    every = (settings.FEATURE_SCOPE_ALL,)
    # in this order: the str check stops before set() reads a member that is no slug
    return (not isinstance(scope, tuple) or not all(isinstance(slug, str) for slug in scope)
            or not scope or len(set(scope)) != len(scope)
            or not (scope == every or set(scope) <= settings.SPECIALTY_SLUGS))


def _in_scope(workspace, scope) -> bool:
    """Whether ``workspace`` is inside ``scope`` (a scope _scope_refused accepts): it has a category, and the scope is
    ('all',) or names its category's slug."""
    if workspace.category_id is None:
        return False
    return scope == (settings.FEATURE_SCOPE_ALL,) or workspace.category.slug in scope
