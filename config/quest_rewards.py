"""
Ruler Quest rewards of the current season (Season 12).

Season 12 removed the quest orbs: at each quest milestone the game offers two
rewards and you pick one. The bot plays a narrow comp and merges a lot, so the
ranking below favours elixir income and copies of the troops it already runs.

Scores are the bot's own preference, not the game's value. Data:
https://mergetactics.gg/updates/season-12-launch (checked 2026-12-09).
"""

# milestone tier -> reward id -> (label, preference score)
# A higher score wins when the two offers of the panel are compared.
REWARD_TIERS = {
    1: {
        "steady_income": ("+1 elixir at round start for 5 rounds", 50),
        "extra_elixir": ("+3 elixir", 45),
        "troop_copy_1": ("1-Star copy of a troop on your board", 40),
        "unlock_1": ("random new 1-Star troop, unlocked in the shop", 30),
        "equipment": ("random equipment", 20),
    },
    2: {
        "merge_elixir": ("+1 elixir for the next 10 merges", 50),
        "troop_copy_2": ("2-Star copy of a troop on your board", 45),
        "unlock_2": ("random new 2-Star troop, unlocked in the shop", 35),
        "trait_emblem": ("random trait emblem", 25),
        "trait_dummy": ("trait dummy with 2 random traits", 20),
    },
    3: {
        "team_size": ("+1 team size", 50),
        "troop_copy_3": ("3-Star copy of a troop on your board", 45),
        "legendary_equipment": ("random legendary equipment", 30),
        "unlock_3": ("random new 3-Star troop, unlocked in the shop", 25),
    },
}


def score(tier, reward_id):
    """Preference score of one reward, or -1 for a reward the bot does not know"""
    return REWARD_TIERS.get(tier, {}).get(reward_id, ("", -1))[1]


def score_any(reward_id):
    """Best score of a reward id in any tier.

    The reward panel does not say its tier, so the icon is all the bot has; the
    same reward id scores the same in a tier, so the best tier is close enough.
    """
    scores = [
        options[reward_id][1]
        for options in REWARD_TIERS.values()
        if reward_id in options
    ]
    return max(scores) if scores else -1


def choose_ids(reward_ids):
    """Preferred of the reward ids found on a panel, or None if none is known"""
    known = [reward_id for reward_id in reward_ids if score_any(reward_id) >= 0]
    if not known:
        return None
    return max(known, key=score_any)


def choose(tier, options):
    """Best of the two offered rewards, or None for an empty offer.

    `options` are reward ids of the open panel; unknown ids score -1, so a
    reward the season added after this file was written never wins by default.
    """
    known = [option for option in options if score(tier, option) >= 0]
    if not known:
        return None
    return max(known, key=lambda option: score(tier, option))
