"""Each model's prices, the priced cost of a stored answer and the worst case of a send (BUILD-SPEC 3.2; the bench
patch, 2026-12-20: priced by the run's model, the lead's D1194).

Rates are US dollars per million tokens, as Anthropic's documentation gives them, read with the documentation tools on
2026-12-20 (about-claude/pricing, "Model pricing"; each model's own page, models/<model>/overview, "Pricing", repeats
its row): input, a 5-minute cache write, a 1-hour cache write, a cache read (a hit or a refresh) and output (thinking is
counted in the output):
- claude-fable-5-2 (models/fable-5-2/overview): $8.00, $10.00, $16.00, $0.20, $40.00 - release 4.7's four rates (the
  claude-api reference, cached 2026-11-03), unchanged, and its 1-hour write;
- claude-opus-5-5 (models/opus-5-5/overview): $4.00, $5.00, $8.00, $0.20, $20.00;
- claude-opus-5-6 (models/opus-5-6/overview, read 2026-12-21): $4.00, $5.00, $8.00, $0.20, $20.00;
- claude-sonnet-5-5 (models/sonnet-5-5/overview): $2.00, $2.50, $4.00, $0.10, $10.00;
- claude-haiku-5-5 (models/haiku-5-5/overview), priced by prompt length: "for prompts up to 100,000 tokens" $0.10,
  $0.125, $0.20, $0.01, $0.50; "for prompts over 100,000 tokens" $0.50, $0.625, $1.00, $0.05, $2.50 - "A request's
  prompt length counts all of its input tokens, including cache reads and cache writes. Each request is priced on its
  own" (about-claude/pricing, "Long context pricing");
- the models a fallback attempt may run on (studio.fable.catalog's fallback targets; about-claude/pricing):
  claude-fable-5-1 $10.00, $12.50, $20.00, $0.25, $50.00; claude-opus-5 and claude-opus-4-8 $5.00, $6.25, $10.00,
  $0.50, $25.00; claude-sonnet-5 $2.00, $2.50, $4.00, $0.20, $10.00.
A cost is priced at read time from the usage the API reported, in Decimal, and is an estimate, never an invoice.

With server-side fallbacks the response's usage.iterations lists every attempt, each naming its model, and "each attempt
follows the rules in How refusals are billed, at the rates of the model that ran it" (build-with-claude/refusals-and-
fallback, "Billing and rate limits"); the top-level counts cover only the attempt that produced the message, so the
iterations are summed, each at its own model's rates - an attempt that names no model at the run's model's (cost_usd's
``model``: the run's requested model). An attempt naming a model with no rates here cannot be priced, and neither can a
usage whose cache_creation split does not add up to its cache_creation_input_tokens ("The cache_creation_input_tokens
field equals the sum of the values in the cache_creation object", build-with-claude/prompt-caching, "1-hour cache
duration"): such a run counts at the worst case it was reserved at (studio.jobs._held_cost). A cache write is priced at
the 5-minute rate unless that split names 1-hour tokens, which are priced at the 1-hour rate.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Optional

from . import catalog

MODEL = 'claude-fable-5-2'  # the coder's model until the bench patch, and still every default (Dictation's too)
KINDS = ('input', 'cache_write', 'cache_write_1h', 'cache_read', 'output')


def _rates(given: str, write: str, write_1h: str, read: str, output: str) -> dict:
    return dict(zip(KINDS, (Decimal(given), Decimal(write), Decimal(write_1h), Decimal(read), Decimal(output))))


MODEL_RATES = {
    'claude-fable-5-2': _rates('8.00', '10.00', '16.00', '0.20', '40.00'),
    'claude-opus-5-5': _rates('4.00', '5.00', '8.00', '0.20', '20.00'),
    'claude-sonnet-5-5': _rates('2.00', '2.50', '4.00', '0.10', '10.00'),
    'claude-haiku-5-5': _rates('0.10', '0.125', '0.20', '0.01', '0.50'),  # prompts up to 100,000 tokens
    'claude-opus-5-6': _rates('4.00', '5.00', '8.00', '0.20', '20.00'),
    'claude-fable-5-1': _rates('10.00', '12.50', '20.00', '0.25', '50.00'),
    'claude-opus-5': _rates('5.00', '6.25', '10.00', '0.50', '25.00'),
    'claude-opus-4-8': _rates('5.00', '6.25', '10.00', '0.50', '25.00'),
    'claude-sonnet-5': _rates('2.00', '2.50', '4.00', '0.20', '10.00'),
}
# a model priced by prompt length: (the longest prompt its first rates cover, its rates for a longer one)
LONG_PROMPT = {'claude-haiku-5-5': (100_000, _rates('0.50', '0.625', '1.00', '0.05', '2.50'))}
RATES = MODEL_RATES[MODEL]  # claude-fable-5-2's, under release 4.7's name
COUNTS = {'input': 'input_tokens', 'cache_write': 'cache_creation_input_tokens',
          'cache_read': 'cache_read_input_tokens', 'output': 'output_tokens'}
REQUIRED = ('input', 'output')
SPLIT = 'cache_creation'  # the usage's split of its cache writes by lifetime
SPLIT_KEYS = ('ephemeral_5m_input_tokens', 'ephemeral_1h_input_tokens')
USAGE_BASIS = 'as reported in the final message usage'  # ProviderRun.usage_basis (60 characters at most)
BASIS = ('estimated from published per-model rates as of 2026-12-20 (each attempt of a fallback at its own model\'s '
         'rates); not reconciled to an invoice')
# The worst case of one send (3.2, FIX-SPEC 4): every attempt it may make - the requested model's own and, with
# server-side fallbacks, each fallback's (studio.fable.client.Request.attempts). Each attempt reads the request's input
# tokens as the API's free token count counted them, plus a 2,000-token margin, and - after the first - the partial
# answer of every attempt before it, which a streamed fallback continues from (at most max_tokens each); each attempt
# writes at most max_tokens. The first attempt is priced at the requested model's rates; a later one at the most
# expensive, rate by rate, of the requested model and the models its fallback may run on (studio.fable.catalog's
# fallback targets: the default form's routing "is applied server-side and is not published for each model",
# refusals-and-fallback) - for claude-fable-5-2 that is claude-fable-5-1's, which cost more than its own. A request
# carrying a cache marker has its input priced at the 5-minute cache write rate, the most a prompt token can cost it.
# There is no estimate without the count: a PDF is billed by its pages, which its bytes do not bound.
MARGIN_TOKENS = 2_000
_MILLION = Decimal(1_000_000)
_PRECISION = Decimal('0.000001')
_MAX_TOKENS = 10 ** 15  # beyond any real answer; keeps every product inside Decimal's precision


def rates(model: object, prompt_tokens: int = 0) -> Optional[dict]:
    """The rates of ``model`` for a request whose prompt is ``prompt_tokens`` long (its input, cache reads and cache
    writes: claude-haiku-5-5's rates depend on it), or None for a model with no rates here."""
    found = MODEL_RATES.get(model) if isinstance(model, str) else None
    if found is None:
        return None
    longer = LONG_PROMPT.get(model)
    return longer[1] if longer is not None and prompt_tokens > longer[0] else found


def _count(value, required: bool) -> Optional[int]:
    """A usage count as a whole number of tokens (an optional count that is absent is 0), or None when it is not one."""
    if value is None and not required:
        return 0
    return value if type(value) is int and 0 <= value < _MAX_TOKENS else None


def _part_cost(part: object, model: str) -> Optional[Decimal]:
    """The cost of one attempt's usage, in dollars times a million, or None when it cannot be priced."""
    if not isinstance(part, dict):
        return None
    named = part.get('model')
    named = model if named is None else named
    counts = {}
    for kind, key in COUNTS.items():
        counts[kind] = _count(part.get(key), kind in REQUIRED)
        if counts[kind] is None:
            return None
    table = rates(named, counts['input'] + counts['cache_write'] + counts['cache_read'])
    if table is None:
        return None
    split = part.get(SPLIT)
    if split is None:
        five, hour = counts['cache_write'], 0
    else:
        if not isinstance(split, dict):
            return None
        five, hour = (_count(split.get(key), False) for key in SPLIT_KEYS)
        if five is None or hour is None or five + hour != counts['cache_write']:
            return None
    return (counts['input'] * table['input'] + five * table['cache_write'] + hour * table['cache_write_1h']
            + counts['cache_read'] * table['cache_read'] + counts['output'] * table['output'])


def cost_usd(usage: object, model: str = MODEL) -> Optional[Decimal]:
    """The priced cost of an answer whose ``usage`` is as the API reported it, sent to ``model`` (the run's requested
    model: each attempt that names its own model is priced at that model's rates); None when it cannot be priced (not
    an object, a missing input or output count, a count that is not a whole number of tokens, a model with no rates
    here, a cache split that does not add up)."""
    if not isinstance(usage, dict):
        return None
    parts = usage.get('iterations')
    if parts is None:
        parts = [usage]
    elif not isinstance(parts, list) or not parts:
        return None
    total = Decimal(0)
    for part in parts:
        priced = _part_cost(part, model)
        if priced is None:
            return None
        total += priced
    return total / _MILLION


def _bound(models, prompt_tokens: int) -> dict:
    """The most expensive of ``models``' rates for a prompt of ``prompt_tokens``, rate by rate; ValueError when one of
    them has no rates here (there is then no worst case, and the send is not made)."""
    tables = [rates(model, prompt_tokens) for model in models]
    if not tables or any(table is None for table in tables):
        raise ValueError(f'the worst case of a send needs the rates of {", ".join(map(repr, models))}')
    return {kind: max(table[kind] for table in tables) for kind in KINDS}


def worst_case_usd(input_tokens: int, max_tokens: int, *, attempts: int = 1, model: str = MODEL,
                   cache_write: bool = False) -> Decimal:
    """The most one send can cost (see above): ``attempts`` attempts of a request to ``model`` whose input the API
    counted at ``input_tokens`` tokens, each writing at most ``max_tokens`` - the first at ``model``'s rates, each later
    one at the most expensive of ``model``'s and its fallback targets' - with the input priced at the 5-minute cache
    write rate when the request carries a cache marker (``cache_write``). ValueError when a figure is not a whole
    positive number or a model has no rates here - with no count there is no worst case, and the send is not made."""
    for name, value in (('input_tokens', input_tokens), ('max_tokens', max_tokens), ('attempts', attempts)):
        if type(value) is not int or value < 1:
            raise ValueError(f'the worst case of a send needs {name} as a whole positive number')
    later = (model, *catalog.facts(model).fallback_targets)
    total = Decimal(0)
    for attempt in range(attempts):
        read = input_tokens + MARGIN_TOKENS + attempt * max_tokens
        table = _bound((model,) if attempt == 0 else later, read)
        total += read * table['cache_write' if cache_write else 'input'] + max_tokens * table['output']
    return total / _MILLION


def cache_marked(value: object) -> bool:
    """Whether a request's parameters (or any part of them) carry a cache marker - a cache_control key anywhere."""
    if isinstance(value, dict):
        return 'cache_control' in value or any(cache_marked(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return any(cache_marked(item) for item in value)
    return False


def send_worst_case_usd(input_tokens: int, request) -> Decimal:
    """worst_case_usd of one send of ``request`` (studio.fable.client.Request): its model, its max_tokens, the attempts
    it may make and whether it carries a cache marker."""
    params = request.params
    return worst_case_usd(input_tokens, params['max_tokens'], attempts=request.attempts, model=params['model'],
                          cache_write=cache_marked(params))


def usd(amount: Optional[Decimal]) -> Optional[str]:
    """An amount as a string to a millionth of a dollar (None stays None)."""
    return None if amount is None else f'{amount.quantize(_PRECISION, rounding=ROUND_HALF_UP):f}'


def estimate(usage: Any, model: str = MODEL) -> Optional[dict[str, Any]]:
    """{'estimated_usd', 'basis'} of an answer for the operator, or None when its usage cannot be priced."""
    amount = cost_usd(usage, model)
    return None if amount is None else {'estimated_usd': usd(amount), 'basis': BASIS}
