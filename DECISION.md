# Decision Note (≤ 200 words)

## Most Important Decision: Rules First, LLM Second

The single most consequential architectural choice was making the rule engine
the exclusive source of numeric truth and restricting the LLM to language only.

The LLM never sees raw events. It receives a compact JSON of pre-computed,
verified statistics — completion rate, peak hour, streak length, late-night
ratio — and is prompted to synthesise a narrative from those facts alone.

**Why this matters:** LLMs are prone to confabulation when asked to analyse raw
data directly. In early prototyping, a prompt that included raw event logs
produced plausible-sounding but subtly wrong numbers ("you read for about
40 minutes a day" when the actual average was 4 minutes). Routing all
computation through deterministic code eliminated that failure mode entirely
and made the system auditable: every number in the narrative can be traced
back to a specific line in `analytics.py`.

**The trade-off:** Two separate layers mean two things to maintain and two
potential points of divergence if the stats schema changes. A single LLM call
with tool use could do both in one round-trip and would be cheaper at scale.
I chose correctness over simplicity — the right call for a data-trust product.
