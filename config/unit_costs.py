"""
Elixir cost of every troop in the current season pool (Season 12, December 2026).

The roster and the costs change with the seasonal rotation: Season 12 brings
P.E.K.K.A back at 3 elixir, moves Mini P.E.K.K.A to 4 and Dark Prince to 3, and
drops Baby Dragon, Hog Rider, Goblin Cage and the Super Troops. Only troops of
the live pool are listed, so an old card cannot leak into the planner.

This table is the fallback for the cost badge of a shop card: when the digit is
readable the badge wins, because a modifier can change what a card costs.
"""

unit_costs = {
    # 2 elixir
    "archer": 2,
    "barbarian": 2,
    "bomber": 2,
    "firecracker": 2,
    "goblin": 2,
    "knight": 2,
    "spear_goblin": 2,
    # 3 elixir
    "dart_goblin": 3,
    "dark_prince": 3,
    "executioner": 3,
    "giant_skeleton": 3,
    "goblin_demolisher": 3,
    "magic_archer": 3,
    "musketeer": 3,
    "pekka": 3,
    "royal_ghost": 3,
    "valkyrie": 3,
    # 4 elixir
    "bandit": 4,
    "giant": 4,
    "goblin_machine": 4,
    "mega_knight": 4,
    "mini_pekka": 4,
    "princess": 4,
    "royal_giant": 4,
    "witch": 4,
    # 5 elixir
    "archer_queen": 5,
    "boss_bandit": 5,
    "golden_knight": 5,
    "skeleton_king": 5,
}
