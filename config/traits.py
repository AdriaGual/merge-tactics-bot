"""
Traits of the current season (Season 12): every troop has two, and a trait pays
off at 2, 4 and 6 troops of that trait on the board.

Buying the troop that completes a threshold is worth more than a tier step,
because the bonus applies from that round to the end of the match. The deploy
planner uses `reaches_threshold` to see that option among the shop cards.

Roster data: https://mergetactics.gg/traits (Season 12, checked 2026-12-09).
"""

# Troop counts at which every trait steps up
THRESHOLDS = (2, 4, 6)

# troop name -> its two traits (left and right column of the season table)
TROOP_TRAITS = {
    "archer": ("clan", "ranger"),
    "archer_queen": ("clan", "superstar"),
    "bandit": ("forest", "assassin"),
    "barbarian": ("clan", "assassin"),
    "bomber": ("undead", "blaster"),
    "boss_bandit": ("forest", "tank"),
    "dart_goblin": ("goblin", "ranger"),
    "dark_prince": ("ace", "warrior"),
    "executioner": ("ace", "blaster"),
    "firecracker": ("forest", "blaster"),
    "giant": ("clan", "tank"),
    "giant_skeleton": ("undead", "tank"),
    "goblin": ("goblin", "assassin"),
    "goblin_demolisher": ("goblin", "warrior"),
    "goblin_machine": ("goblin", "superstar"),
    "golden_knight": ("noble", "warrior"),
    "knight": ("noble", "tank"),
    "magic_archer": ("forest", "ranger"),
    "mega_knight": ("ace", "tank"),
    "mini_pekka": ("ace", "assassin"),
    "musketeer": ("noble", "ranger"),
    "pekka": ("ace", "superstar"),
    "princess": ("noble", "blaster"),
    "royal_ghost": ("undead", "assassin"),
    "royal_giant": ("noble", "superstar"),
    "skeleton_king": ("undead", "warrior"),
    "spear_goblin": ("goblin", "blaster"),
    "valkyrie": ("clan", "warrior"),
    "witch": ("undead", "superstar"),
}

# One-line effect of every trait, for the log and for reading the code
TRAIT_EFFECTS = {
    "ace": "combat start: damage and lifesteal, strongest ally is Captain",
    "assassin": "combat start: leap to the enemy backline, kills give hit speed",
    "blaster": "+1 range and more damage the farther the target is",
    "clan": "below 50% HP: heal and gain hit speed for 3s (once a round)",
    "forest": "hit speed, and the lowest HP troop turns invisible for 2s",
    "goblin": "after a few hits, gain elixir",
    "noble": "bonus damage and less damage taken",
    "ranger": "hit speed per attack, stacking up to 10 times",
    "superstar": "combat start: ability bar partly filled, may recast",
    "tank": "a shield, and no control effects until it breaks",
    "undead": "every defeated troop adds HP and damage for the match",
    "warrior": "hit speed and move speed 5s after combat start",
}


def trait_counts(troops):
    """How many troops of each trait a list of troop names holds"""
    counts = {}
    for name in troops:
        for trait in TROOP_TRAITS.get(name, ()):
            counts[trait] = counts.get(trait, 0) + 1
    return counts


def next_threshold(count):
    """The next troop count where the trait steps up, or None at the cap"""
    for step in THRESHOLDS:
        if count < step:
            return step
    return None


def reaches_threshold(troops, name):
    """True if adding `name` takes one of its traits to 2, 4 or 6 troops.

    `troops` is what stands on the board; merged duplicates count as one troop,
    so callers pass the distinct troop names.
    """
    counts = trait_counts(troops)
    for trait in TROOP_TRAITS.get(name, ()):
        count = counts.get(trait, 0)
        step = next_threshold(count)
        if step is not None and count + 1 == step:
            return True
    return False
