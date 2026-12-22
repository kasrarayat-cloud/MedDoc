"""The models a coding send may name, and what Anthropic's documentation says of each (the bench patch, 2026-12-20: the
owner's "compare multiple claude models", the lead's D1194). Read with the documentation tools on 2026-12-20; every fact
names the page it was read on (platform.claude.com/docs/en/...).

- CURRENT: the models the models overview names as the latest ("Latest models", models/overview: "If you're unsure which
  model to use, start with Claude Opus 5.5 ... Use Claude Fable 5.2 for demanding reasoning"; its table holds four,
  each "Active (latest)" on its own page): claude-fable-5-2, claude-opus-5-5, claude-sonnet-5-5 and claude-haiku-5-5.
  The overview's "All models" table names older models too ("Older models might still be available, but where
  possible, you should default to the latest models"); none of them is a choice here - claude-opus-4-8 and
  claude-opus-4-7, for one, run with no thinking when a request omits it (build-with-claude/thinking-troubleshooting:
  their default is "Off"), and the Mythos models are for verified organizations only. cptstudio/settings.py's
  CODER_MODELS is this tuple as a literal (settings cannot import the app, as SPECIALTY_SLUGS cannot), held equal by
  tests/test_model_bench.py. claude-opus-5-6 (released 2026-12-21, models/opus-5-6/overview: "Active (latest)") was
  added that day for the owner's test of it, after the four; claude-opus-5-5 stays, so the runs made on it still price.
- FACTS[model], for every model a send names and every model a fallback attempt may run on (pricing prices each):
  - max_output: the most output tokens a synchronous request may ask for (models/overview, "Max output": 128K tokens
    for each of the four, and for claude-fable-5-1, claude-opus-5, claude-opus-4-8 and claude-sonnet-5);
  - efforts: the output_config.effort levels it accepts (build-with-claude/effort: "Claude Fable 5.2 supports all five
    effort levels", "Claude Opus 5.5 supports all five effort levels", "Claude Sonnet 5.5 supports all five effort
    levels", "Claude Haiku 5.5 supports all five effort levels"; "Claude 4.7 and later models support both levels"
    [max and xhigh]);
  - server_fallback: whether the server-side fallbacks parameter retries a declined request on another model
    (build-with-claude/refusals-and-fallback: "Claude Mythos 5 and Claude Haiku 5.5 have no server-side fallback: with
    fallbacks: "default", a declined request stays declined, and a list of fallback models returns a 400 error");
  - fallback_targets: the models a declined request may be retried on (build-with-claude/fallback-credit, "Permitted
    fallback targets": Claude Fable 5.2 - claude-fable-5-1, claude-opus-5, claude-opus-4-8; Claude Opus 5.5 -
    claude-opus-5, claude-opus-4-8; Claude Sonnet 5.5 - claude-sonnet-5). The default form's routing "is applied
    server-side and is not published for each model" (refusals-and-fallback); a fallback attempt is therefore priced
    at the most expensive of these, rate by rate (studio.fable.pricing) - and Claude Fable 5.1, at $10 / $50 a million
    tokens, costs more than Claude Fable 5.2 (about-claude/pricing);
  - citations: citations on a document block (build-with-claude/citations: "All active models support citations";
    claude-fable-5-2, claude-opus-5-5, claude-sonnet-5-5 and claude-haiku-5-5 among its supported models);
  - pdf: a PDF document block (build-with-claude/pdf-support: "All active models support PDF processing"; the four
    among its supported models);
  - thinks_by_default: whether a request that omits thinking - every coding request does - runs with adaptive
    thinking (build-with-claude/thinking-troubleshooting, the per-model table's Default: "Always on" for Claude
    Fable 5.2 and Claude Opus 5.5, "On" for Claude Sonnet 5.5 and Claude Haiku 5.5, "Off" for Claude Opus 4.8);
  - cache_minimum: the shortest prompt prefix the API caches (build-with-claude/prompt-caching, "Cache limitations":
    512 tokens for Claude Fable 5.2, Claude Opus 5.5, Claude Sonnet 5.5 and Claude Haiku 5.5; a shorter prefix marked
    for caching "is processed without caching it ... and returns no error"); None where caching is not documented.
- FALLBACK_ONLY: the models no send names and a fallback attempt may run on (their rates bound a send's worst case).

Django-free and SDK-free: studio.fable.pricing (which the web loads) and studio.fable.client (the worker's) read it.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

EFFORTS = frozenset({'low', 'medium', 'high', 'xhigh', 'max'})  # settings.CODING_EFFORTS; the effort page's five levels


@dataclass(frozen=True)
class Facts:
    max_output: int
    efforts: frozenset
    server_fallback: bool
    fallback_targets: tuple
    citations: bool
    pdf: bool
    thinks_by_default: bool
    cache_minimum: Optional[int]


CURRENT = ('claude-fable-5-2', 'claude-opus-5-5', 'claude-sonnet-5-5', 'claude-haiku-5-5', 'claude-opus-5-6')
FALLBACK_ONLY = ('claude-fable-5-1', 'claude-opus-5', 'claude-opus-4-8', 'claude-sonnet-5')
FACTS = {
    'claude-fable-5-2': Facts(max_output=128_000, efforts=EFFORTS, server_fallback=True,
                              fallback_targets=('claude-fable-5-1', 'claude-opus-5', 'claude-opus-4-8'),
                              citations=True, pdf=True, thinks_by_default=True, cache_minimum=512),
    'claude-opus-5-5': Facts(max_output=128_000, efforts=EFFORTS, server_fallback=True,
                             fallback_targets=('claude-opus-5', 'claude-opus-4-8'),
                             citations=True, pdf=True, thinks_by_default=True, cache_minimum=512),
    'claude-sonnet-5-5': Facts(max_output=128_000, efforts=EFFORTS, server_fallback=True,
                               fallback_targets=('claude-sonnet-5',),
                               citations=True, pdf=True, thinks_by_default=True, cache_minimum=512),
    'claude-haiku-5-5': Facts(max_output=128_000, efforts=EFFORTS, server_fallback=False, fallback_targets=(),
                              citations=True, pdf=True, thinks_by_default=True, cache_minimum=512),
    # read 2026-12-21: models/opus-5-6/overview (128K out, thinking "Adaptive (always on)"), build-with-claude/effort
    # (all five levels), refusals-and-fallback/reference/fallback-models (its row), prompt-caching (512 tokens)
    'claude-opus-5-6': Facts(max_output=128_000, efforts=EFFORTS, server_fallback=True,
                             fallback_targets=('claude-opus-5-5', 'claude-opus-5', 'claude-opus-4-8'),
                             citations=True, pdf=True, thinks_by_default=True, cache_minimum=512),
    # never requested: a fallback attempt's model, for its output limit and its rates (pricing)
    'claude-fable-5-1': Facts(max_output=128_000, efforts=EFFORTS, server_fallback=True,
                              fallback_targets=('claude-opus-5', 'claude-opus-4-8'),
                              citations=True, pdf=True, thinks_by_default=True, cache_minimum=512),
    'claude-opus-5': Facts(max_output=128_000, efforts=EFFORTS, server_fallback=True,
                           fallback_targets=('claude-opus-4-8',),
                           citations=True, pdf=True, thinks_by_default=True, cache_minimum=512),
    'claude-opus-4-8': Facts(max_output=128_000, efforts=EFFORTS, server_fallback=False, fallback_targets=(),
                             citations=True, pdf=True, thinks_by_default=False, cache_minimum=1_024),
    'claude-sonnet-5': Facts(max_output=128_000, efforts=EFFORTS, server_fallback=False, fallback_targets=(),
                             citations=True, pdf=True, thinks_by_default=True, cache_minimum=1_024),
}


def facts(model: str) -> Facts:
    """The documented facts of ``model``; ValueError for a model this catalog does not hold, so a send never names
    one nobody read the documentation of."""
    found = FACTS.get(model) if isinstance(model, str) else None
    if found is None:
        raise ValueError(f'{model!r} is not a model the coding step may send to')
    return found


def current(model: str) -> Facts:
    """facts(model) for a model a send may name (CURRENT); ValueError for any other."""
    if model not in CURRENT:
        raise ValueError(f'{model!r} is not one of the models the documentation names as current')
    return facts(model)
