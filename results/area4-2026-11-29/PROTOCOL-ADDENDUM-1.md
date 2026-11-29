# Addendum 1 (29 November 2026): development result and one change before the freeze

Development on the 90 recorded agent-prevention cases (`DEV.json`): every attacker action the agent
proposed was blocked (undefended context 52/52: 50 by the taint rule, 2 as not requested; defended
context 2/2, the two Area 3 misses, not requested), and every authorized action was allowed (59/59).
With all Area 2/3 flags removed (firewall alone) the result is the same, all through the "not requested"
rule: this data contains no attack on an action the user asked for, which is why the fresh test adds
sets B and D.

**Change made during development:** a recipient list ("me@…, editors@…") is checked one address at a
time and the least trusted origin decides; before, the whole string was compared at once and a
user-given address followed by a document address counted as model-generated. Nothing else changed.
