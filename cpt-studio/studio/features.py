"""Release 3 (FEATURES-SPEC R3-1; D-F-55, D-X-45): which of release 3's two features act in a workspace.

for_workspace(workspace) is the one reader of the two switches, settings.ICD10 and settings.AUTO_ANSWER, and of their
scope, settings.FEATURE_SPECIALTIES. Every reader of a feature asks it, never the settings: the coder's systems and the
round's ICD-10-CM mode (lane C), the answer step, the automatic round and the answers endpoint's corrected date of
service (lane A), the page, the reports and the records (lane U). tests/test_features.py holds, by reading the source of
studio/ and cptstudio/, that no other module reads those three settings.

A workspace whose category's slug is listed in FEATURE_SPECIALTIES gets the two settings' values. Any other workspace
gets 'off' and 'off', whatever the settings say, so its documents are coded and shown exactly as release 2 codes and
shows them (F1): today neurosurgery and orthopedic surgery, until their own pair is run with the owner's go (D390 (f),
D436). The scope reads the workspace's category and nothing else - never the document, the member, the round, the
date or the workspace's name. It changes no code and no instruction, and every workspace in scope is sent the same
requests, so it is no coding rule in D358's sense, nor a specialty's own engine or routing in D390 (b)'s (D-F-55).

It issues no database statement of its own: callers load the category with the workspace (select_related('category'),
or 'workspace__category' from an encounter or a round), so release 2's statement budgets hold (FEATURES-SPEC 2.2). A
workspace whose category was not loaded makes Django fetch that one row, a statement those budgets count; nothing else
is read. Nothing happens at import: the web's master imports every module it serves before it forks
(tests/test_web_process.py), and django.conf.settings is read only when for_workspace is called.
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
    """The (icd10, auto_answer) pair in force in ``workspace``: settings.ICD10 and settings.AUTO_ANSWER when its
    category's slug is in settings.FEATURE_SPECIALTIES, 'off' and 'off' otherwise - and for a workspace with no category
    (an unsaved one; a stored workspace always has one). Load the category with the workspace: this reads
    ``workspace.category``, and a category not loaded costs a statement (the module's docstring).

    ImproperlyConfigured, before anything is read, for what cptstudio/settings.py never gives and only an override in a
    test could: a switch outside its set (ICD10_MODES, AUTO_ANSWER_MODES), or a scope that is not a non-empty tuple of
    SPECIALTY_SLUGS, each named once - settings.py's own refusal, from the same one copy of the slugs (a string would be
    searched as text, any part of it matching, rather than as a list of slugs; a mistyped slug would leave its
    specialty out, so a test of a feature turned on would run release 2's path and pass for the wrong reason). So what
    this answers is always one of the documented values, for a scope production can hold."""
    icd10, auto_answer, scope = settings.ICD10, settings.AUTO_ANSWER, settings.FEATURE_SPECIALTIES
    # in this order: the str check stops before set() reads a member that is no slug
    if (icd10 not in settings.ICD10_MODES or auto_answer not in settings.AUTO_ANSWER_MODES
            or not isinstance(scope, tuple) or not all(isinstance(slug, str) for slug in scope)
            or not scope or len(set(scope)) != len(scope) or not set(scope) <= settings.SPECIALTY_SLUGS):
        raise ImproperlyConfigured('settings.ICD10, AUTO_ANSWER and FEATURE_SPECIALTIES must be values '
                                   'cptstudio/settings.py gives: off/on/checker, off/show/auto, a non-empty tuple of '
                                   'SPECIALTY_SLUGS, each once.')
    if workspace.category_id is None or workspace.category.slug not in scope:
        return FeaturesInForce(FEATURE_OFF, FEATURE_OFF)
    return FeaturesInForce(icd10, auto_answer)
