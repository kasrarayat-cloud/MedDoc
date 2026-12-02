"""Dictation's template library (lane T owns this module; BUILD-PLAN 2.2; SPEC 3.7, DS-27 as revision 5 and D-DB-18
restrict it).

- enabled_templates(): the v1 templates a doctor may choose (gi.colonoscopy@1, gi.egd@1), each validated when first used;
- load(template_id, version): one released template, validated, or a refusal inside Dictation with a sentence.
No Django system check and nothing loaded at import (D-DB-18, V1-D-11); the data files live in dictation/library/.

Contract stubs from lane F's first commit: each raises NotImplementedError until lane T replaces its body.
"""


def enabled_templates():
    """The enabled templates, in picker order (lane T's records)."""
    raise NotImplementedError('lane T')


def load(template_id, version):
    """The released template ``template_id`` at ``version``, validated (lane T's record)."""
    raise NotImplementedError('lane T')
