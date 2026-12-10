"""
Screen regions of the live Merge Tactics match, measured on a 900x1600 capture.

Everything here is in screenshot pixels (the bot always captures 900x1600).
The rectangles were measured on a Season 11 match; if the UI is restyled, the
quickest way to re-measure is to take a screenshot, open it and read the boxes.
"""

# Three shop cards of the deploy phase: (y0, y1, x0, x1). Measured on Season 12
# frames: the card art sits a little lower and wider than in Season 11, and this
# crop gives the card identifier about 25% more matching points.
SHOP_TILES = [
    (1390, 1555, 210, 350),
    (1390, 1555, 350, 490),
    (1390, 1555, 505, 645),
]

# Tap target of each shop card (its centre)
SHOP_CENTERS = [(255, 1460), (405, 1460), (555, 1460)]

# Golden elixir cost badge in the top-left corner of every shop card. The crop
# stops above the bottom of the badge so the card art underneath (which is just
# as bright as the digit) does not leak extra glyphs into the reading.
COST_BADGES = [
    (1378, 1420, 192, 238),
    (1378, 1420, 342, 388),
    (1378, 1420, 492, 538),
]

# Elixir drop badge (bottom right)
ELIXIR_RECT = (660, 1455, 820, 1580)

# Hex arena where troops are deployed, and the bench strip underneath it
ARENA_RECT = (230, 575, 745, 1240)
BENCH_RECT = (200, 1245, 700, 1310)

# Elixir orbs: translucent spheres that lie on the arena until a tap collects
# them. They come in a few colours (green, cyan, magenta), so each is matched
# with its own hue band. An orb is pale and bright (it sits above the grass),
# while the grass hexes are darker and more saturated (a live frame reads
# V~188 S~168): the brightness floor and the saturation ceiling below keep the
# hexes, the coins of a defeated troop and the orange hit effects out.
ORB_RANGES = [
    {"low": (40, 60, 205), "high": (62, 180, 255)},    # green
    {"low": (75, 60, 195), "high": (112, 190, 255)},   # cyan
    {"low": (120, 60, 190), "high": (176, 200, 255)},  # magenta
    {"low": (18, 90, 205), "high": (34, 190, 255)},    # gold
]
# A live orb is a pale disk about 80px across and almost square (81x71 on a
# recorded frame). The pale part of a translucent troop is narrower and taller,
# so the aspect and the size floor below point at the orbs.
ORB_MIN_DIAMETER = 55
ORB_MAX_DIAMETER = 130
ORB_MIN_FILL = 0.55
ORB_MIN_ASPECT = 0.85
ORB_MAX_ASPECT = 1.2
# Do not tap the same spot again for this long: a blob that stays put while the
# frames go by is not an orb (arena decoration), so it would only be tap spam.
ORB_TAP_COOLDOWN = 2.5

# "Fase de despliegue" / "Fase de batalla" label (top left)
PHASE_LABEL_RECT = (0, 190, 300, 260)
PHASE_LABELS = {
    "deploy": "templates/phases/deploy_label.png",
    "battle": "templates/phases/battle_label.png",
}
PHASE_THRESHOLD = 0.9

# End-of-match buttons (templates/buttons), matched anywhere on screen to walk
# out of results and start the next match. None of them appear during play.
# "abandon" comes before "view": the elimination banner shows both, and leaving
# the match is faster than spectating the survivors first.
END_BUTTONS = {
    "rematch": "templates/buttons/rematch.png",  # "Jugar de Nuevo" on the results board
    "abandon": "templates/buttons/abandon.png",  # "Abandonar" on the elimination banner
    "view": "templates/buttons/view.png",        # "Ver" on the elimination banner
    "leave": "templates/buttons/leave.png",      # "Salir" while spectating survivors
}
END_BUTTON_THRESHOLD = 0.9

# Lobby "Batalla" (search match) button word, matched to start a match
SEARCH_BUTTON = "templates/buttons/search.png"
SEARCH_THRESHOLD = 0.9

# Bottom bench slots (our reserve), centre points on a 900x1600 capture. A full
# bench blocks purchases, so the planner sells a reserve unit to keep buying.
BENCH_CELLS = [(210, 1280), (315, 1280), (410, 1280), (500, 1280), (585, 1280)]

# Card portrait inside the unit panel that opens when tapping a troop. The panel
# only appears for an occupied slot, so it doubles as the occupancy test.
UNIT_PANEL_RECT = (425, 200, 575, 330)
UNIT_PANEL_MIN_INLIERS = 15
UNIT_PANEL_MIN_CORR = 0.5
# Tapping outside the unit panel closes it (the panel has no close button).
PANEL_CLOSE_TAP = (60, 760)

# Sell button that appears after selecting a unit. This is the localised button
# ("Vender" in Spanish); re-capture it if the game language changes.
SELL_BUTTON = "templates/sell.png"
SELL_THRESHOLD = 0.85

# Ruler Quest reward (Season 12 replaced the quest orbs). The milestone icon
# sits above the Ruler, right of the arena. The template was cut from the icon
# while a reward was ready, so a match means a reward is waiting to be claimed.
REWARD_TEMPLATE_DIR = "templates/rewards"
# Icons of rewards the bot cannot name yet are kept here, so they can be named
# later by copying the file into templates/rewards/ under its reward id.
UNKNOWN_REWARD_DIR = "debug_images/rewards"
QUEST_ICON_RECT = (715, 970, 835, 1090)
QUEST_ICON_THRESHOLD = 0.9

# Panel that opens on the icon: two reward rows on a blue plate, red X in the
# top-right corner. The rows are stacked, so option 0 is the top one.
REWARD_PANEL_CLOSE_RECT = (700, 480, 810, 600)
REWARD_PANEL_THRESHOLD = 0.9
REWARD_OPTION_CENTERS = [(450, 660), (450, 865)]
# Icon box of each row, a little bigger than the reward templates so the match
# can slide by a few pixels.
REWARD_ICON_RECTS = [(185, 560, 365, 770), (190, 760, 370, 970)]
REWARD_ICON_THRESHOLD = 0.75
