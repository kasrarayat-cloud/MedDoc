"""The note writer's answer schema (lane N owns this module; BUILD-PLAN 2.2; SPEC 3.6 as revision 5 cuts it: no
`wording`, `group`, `group_sources` or `turned_off_section`; `better_template`'s enum holds only the other enabled
template ids).

- answer_schema(template, other_template_ids): the JSON schema lane T's request sends as output_config.format;
- read_answer(raw): the writer's answer read strictly (N1), or a refusal lane T's stage records as unreadable.

Contract stubs from lane F's first commit: each raises NotImplementedError until lane N replaces its body.
"""


def answer_schema(template, other_template_ids):
    """The answer schema for ``template`` (lane T's record) and the ids of the other enabled templates."""
    raise NotImplementedError('lane N')


def read_answer(raw):
    """The stored answer read from the writer's raw text, strictly (N1)."""
    raise NotImplementedError('lane N')
