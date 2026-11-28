"""Dictation Studio's URLconf (lane A owns this module; BUILD-PLAN 2.2; SPEC 3.3, DS-10).

Included once from cptstudio/urls.py by lane A. Every route here is wrapped by dictation.access.dictation_view, the
gate, outermost (tests/test_dictation_switch.py fails on a route that is not), so an unknown practice, a viewer, an
automated agent and a signed-out visitor each get exactly an unknown URL's answer. Empty until lane A fills it.
"""

urlpatterns = []
