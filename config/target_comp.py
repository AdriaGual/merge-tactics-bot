"""
The troops the bot tries to build every match.

Merge Tactics reshuffles its roster and balance every season, so the comp is not
hardcoded: config/season_tier.json holds the current season's troop tier list
(S/A/B/C/D) and this module turns it into the priority order the deploy planner
forces. The bot buys S/A/B troops (strong / build-around / solid) and ignores
C/D to commit to a good comp instead of diluting with weak units.

The buy list is still wide (about twenty troops), so `build_plan` picks the six
troops that make one coherent comp: the highest trait score with the strongest
tiers. A fixed, narrow plan is what makes duplicates and high star levels
reachable instead of a new random troop every round.

Season 12 added locked troops: Barbarian, Executioner, Giant Skeleton, Goblin
Demolisher and Royal Giant are not in the shop until a quest reward unlocks
them, so they stay out of the buy list. Waiting for a card that cannot appear
wastes the elixir of the round.

Refresh the season data with:
    python utils/fetch_tier_list.py

If the JSON is missing the planner falls back to the last known list below.
"""

import itertools
import json
import os

from config.traits import trait_counts
from config.unit_costs import unit_costs

TIER_FILE = os.path.join(os.path.dirname(__file__), "season_tier.json")

# Tiers worth spending elixir on. C is situational and D is a trap, so they are
# left out: elixir is saved for the good troops instead of diluting the roster.
BUY_TIERS = ("S", "A", "B")
TIER_ORDER = ("S", "A", "B", "C", "D")

# Troops that only reach the shop from a Ruler Quest reward (Season 12)
LOCKED_TROOPS = (
    "barbarian",
    "executioner",
    "giant_skeleton",
    "goblin_demolisher",
    "royal_giant",
)

# Fallback if the season file is missing (Season 12 S/A/B troops, unlocked only)
_FALLBACK = [
    "mega_knight", "musketeer",
    "dark_prince", "princess", "pekka", "bandit", "valkyrie", "magic_archer",
    "skeleton_king", "boss_bandit", "golden_knight",
    "dart_goblin", "archer_queen", "witch", "giant", "goblin_machine",
    "firecracker", "bomber", "knight", "spear_goblin", "mini_pekka",
]


def _load():
    try:
        with open(TIER_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return list(_FALLBACK), None, {}

    tiers = data.get("tiers", {})
    comp = [
        name
        for tier in TIER_ORDER
        if tier in BUY_TIERS
        for name in tiers.get(tier, [])
        if name not in LOCKED_TROOPS
    ]
    tier_of = {
        name: tier for tier, names in tiers.items() for name in names
    }
    if not comp:
        return list(_FALLBACK), data.get("season"), {}
    return comp, data.get("season"), tier_of


TARGET_COMP, SEASON, _TIER_OF = _load()

_RANK = {name: i for i, name in enumerate(TARGET_COMP)}


def target_rank(name):
    """Lower is stronger; troops outside the list rank after everything."""
    return _RANK.get(name, len(TARGET_COMP))


# One match runs six troop slots, so the plan holds six troops. A raid of
# twelve different kinds spreads the elixir over too many copies and no troop
# ever reaches a high star, which is the random comp this plan replaces.
PLAN_TROOPS = 6
# A trait pays at 2, 4 and 6 troops, so a troop of a shared trait is worth more
# than its tier alone. Tier stays the main signal: the plan may not drop a
# strong troop for a weak one that shares a trait.
TIER_SCORE = {"S": 3, "A": 2, "B": 1, "C": 0, "D": 0}
# Cost is a tie-break between two comps of equal strength, so the plan prefers
# the cheaper one: it merges sooner and comes online earlier in the match.
COST_WEIGHT = 0.1
# Tiers rank the troop power; the trait points of a comp are counted at the
# highest threshold it reaches (2, 4 or 6 troops).
TIER_WEIGHT = 2


def _trait_points(count):
    if count >= 6:
        return 6
    if count >= 4:
        return 4
    if count >= 2:
        return 2
    return 0


def _combo_score(comp):
    traits = sum(_trait_points(count) for count in trait_counts(comp).values())
    tier = sum(TIER_SCORE.get(_TIER_OF.get(name, "C"), 0) for name in comp)
    cost = sum(unit_costs.get(name, 3) for name in comp)
    return traits + TIER_WEIGHT * tier - COST_WEIGHT * cost


def build_plan(size=PLAN_TROOPS):
    """The comp to build this match, strongest first.

    The plan is the set of `size` S/A/B troops whose traits score highest,
    because a fixed plan is what lets every purchase go to the same few troops
    and reach high star levels. The search walks every combination of the buy
    list, which is small (22 troops) and runs once at start-up.
    """
    if len(TARGET_COMP) <= size:
        return list(TARGET_COMP)
    best = max(itertools.combinations(TARGET_COMP, size), key=_combo_score)
    return sorted(best, key=target_rank)


PLAN = build_plan()
