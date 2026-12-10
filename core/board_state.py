"""
Read the live Merge Tactics board from a screenshot.

The deploy phase is the only moment where decisions matter: it shows the three
shop cards and the elixir balance. This module turns a screenshot into that
state so the strategy can decide, and keeps the vision details (SIFT card
recognition, colour masks) in one place.
"""

import glob
import logging
import os
from dataclasses import dataclass, field

import cv2
import numpy as np

from config.board_layout import (
    ARENA_RECT,
    COST_BADGES,
    ELIXIR_RECT,
    ORB_MAX_ASPECT,
    ORB_MAX_DIAMETER,
    ORB_MIN_ASPECT,
    ORB_MIN_DIAMETER,
    ORB_MIN_FILL,
    ORB_RANGES,
    PHASE_LABELS,
    PHASE_LABEL_RECT,
    PHASE_THRESHOLD,
    QUEST_ICON_RECT,
    QUEST_ICON_THRESHOLD,
    REWARD_ICON_RECTS,
    REWARD_ICON_THRESHOLD,
    REWARD_PANEL_CLOSE_RECT,
    REWARD_PANEL_THRESHOLD,
    REWARD_TEMPLATE_DIR,
    SHOP_CENTERS,
    SHOP_TILES,
    UNIT_PANEL_MIN_CORR,
    UNIT_PANEL_MIN_INLIERS,
    UNIT_PANEL_RECT,
)
from config.unit_costs import unit_costs
from core.card_identifier import CardIdentifier, load_art_library

logger = logging.getLogger(__name__)

# Files of the reward template folder that mark the UI instead of a reward
REWARD_MARKERS = ("quest_icon", "panel_close")


@dataclass(frozen=True)
class ShopCard:
    name: str
    cost: int
    center: tuple


@dataclass
class BoardState:
    phase: str = None
    elixir: int = None
    cards: list = field(default_factory=list)
    own_units: int = 0


class BoardReader:
    def __init__(self, image_processor, identifier=None):
        self.image_processor = image_processor
        self.identifier = identifier or CardIdentifier(load_art_library())
        self._label_templates = {}
        for phase, path in PHASE_LABELS.items():
            template = cv2.imread(path)
            if template is not None:
                self._label_templates[phase] = template
            else:
                logger.warning(f"[BOARD] phase label missing: {path}")
        self._reward_icons = {}
        self._reward_markers = {}
        for path in sorted(glob.glob(os.path.join(REWARD_TEMPLATE_DIR, "*.png"))):
            name = os.path.splitext(os.path.basename(path))[0]
            template = cv2.imread(path)
            if template is None:
                logger.warning(f"[BOARD] reward template missing: {path}")
                continue
            if name in REWARD_MARKERS:
                self._reward_markers[name] = template
            else:
                self._reward_icons[name] = template

    def phase(self, screen):
        """Return 'deploy', 'battle' or None"""
        if screen is None:
            return None
        x0, y0, x1, y1 = PHASE_LABEL_RECT
        roi = screen[y0:y1, x0:x1]
        best_phase, best_score = None, 0.0
        for phase, template in self._label_templates.items():
            if roi.shape[0] < template.shape[0] or roi.shape[1] < template.shape[1]:
                continue
            res = cv2.matchTemplate(roi, template, cv2.TM_CCOEFF_NORMED)
            _, score, _, _ = cv2.minMaxLoc(res)
            if score > best_score:
                best_phase, best_score = phase, score
        return best_phase if best_score >= PHASE_THRESHOLD else None

    @staticmethod
    def _brighten(tile):
        """Lift a dimmed shop tile back to full contrast (CLAHE on lightness)

        The game dims the shop while a round is running, and the dimming costs
        the card identifier most of its matching points.
        """
        lab = cv2.cvtColor(tile, cv2.COLOR_BGR2LAB)
        lightness, a, b = cv2.split(lab)
        lightness = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(4, 4)).apply(lightness)
        return cv2.cvtColor(cv2.merge([lightness, a, b]), cv2.COLOR_LAB2BGR)

    def shop_cards(self, screen):
        """Identify the three shop cards and pair them with their elixir cost"""
        cards = []
        if screen is None:
            return cards
        for index, (y0, y1, x0, x1) in enumerate(SHOP_TILES):
            tile = screen[y0:y1, x0:x1]
            name, inliers = self.identifier.identify(tile)
            if name is None:
                name, inliers = self.identifier.identify(self._brighten(tile))
            if name is None:
                continue
            cost = self._read_cost(screen, index) or unit_costs.get(name)
            if cost is None:
                continue
            cards.append(ShopCard(name=name, cost=cost, center=SHOP_CENTERS[index]))
        return cards

    def _read_cost(self, screen, index):
        """Read the elixir cost badge of a shop card (digits are 1-5, so one glyph)"""
        y0, y1, x0, x1 = COST_BADGES[index]
        badge = screen[y0:y1, x0:x1]
        if badge.size == 0:
            return None
        # Cost digits are ~21px tall, much smaller than the elixir ones (~40px);
        # the badge corner also overlaps card art, so keep the digit-sized masks.
        glyphs = [
            glyph
            for glyph in self.image_processor.extract_glyphs(badge)
            if 15 <= glyph.shape[0] <= 28 and glyph.shape[1] <= 22
        ]
        if not glyphs:
            return None
        # The badge crop can still catch a sliver of bright card art; the digit
        # is the largest remaining blob, so it wins the tie.
        glyph = max(glyphs, key=lambda g: g.shape[0] * g.shape[1])
        value = self.image_processor.recognise_glyphs([glyph])
        return value if value in (1, 2, 3, 4, 5) else None

    def orbs(self, screen):
        """Centres of the elixir orbs lying on the arena

        A tap on an orb collects it, so the bot calls this on every frame of a
        deploy and a battle phase.
        """
        if screen is None:
            return []
        x0, y0, x1, y1 = ARENA_RECT
        hsv = cv2.cvtColor(screen[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
        found = []
        for band in ORB_RANGES:
            mask = cv2.inRange(hsv, band["low"], band["high"])
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            count, _, stats, centroids = cv2.connectedComponentsWithStats(mask, 8)
            for i in range(1, count):
                x, y, w, h, area = stats[i]
                if not (ORB_MIN_DIAMETER <= w <= ORB_MAX_DIAMETER
                        and ORB_MIN_DIAMETER <= h <= ORB_MAX_DIAMETER):
                    continue
                if area < ORB_MIN_FILL * w * h:
                    continue
                if not ORB_MIN_ASPECT <= w / h <= ORB_MAX_ASPECT:
                    continue
                found.append((int(centroids[i][0]) + x0, int(centroids[i][1]) + y0))
        return found

    def own_units(self, screen):
        """Count the troops standing on our half of the arena via their health bars"""
        if screen is None:
            return 0
        x0, y0, x1, y1 = ARENA_RECT
        hsv = cv2.cvtColor(screen[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, (95, 140, 160), (110, 255, 255))
        count, _, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
        units = 0
        for i in range(1, count):
            _, _, w, h, area = stats[i]
            # The bar is ~66x17 including the star badge and the level box.
            if 30 <= w <= 90 and 8 <= h <= 22 and area >= 200:
                units += 1
        return units

    def read(self, screen):
        """Full board state of the current screenshot"""
        return BoardState(
            phase=self.phase(screen),
            elixir=self.image_processor.read_elixir(screen, list(ELIXIR_RECT), force=True),
            cards=self.shop_cards(screen),
            own_units=self.own_units(screen),
        )

    @staticmethod
    def _match(screen, template, rect=None):
        """Best (score, centre) of a template in a screen region"""
        if screen is None or template is None:
            return 0.0, None
        x0 = y0 = 0
        region = screen
        if rect is not None:
            x0, y0, x1, y1 = rect
            region = screen[y0:y1, x0:x1]
        if region.shape[0] < template.shape[0] or region.shape[1] < template.shape[1]:
            return 0.0, None
        res = cv2.matchTemplate(region, template, cv2.TM_CCOEFF_NORMED)
        _, score, _, loc = cv2.minMaxLoc(res)
        centre = (loc[0] + x0 + template.shape[1] // 2, loc[1] + y0 + template.shape[0] // 2)
        return float(score), centre

    def quest_icon(self, screen):
        """Centre of the quest icon when a reward is ready to claim, or None"""
        score, centre = self._match(
            screen, self._reward_markers.get("quest_icon"), QUEST_ICON_RECT
        )
        return centre if score >= QUEST_ICON_THRESHOLD else None

    def reward_panel_open(self, screen):
        """True while the two-reward quest panel covers the board"""
        score, _ = self._match(
            screen, self._reward_markers.get("panel_close"), REWARD_PANEL_CLOSE_RECT
        )
        return score >= REWARD_PANEL_THRESHOLD

    def reward_options(self, screen):
        """Reward id of each row of the open panel, None for an unknown icon"""
        if screen is None or not self._reward_icons:
            return []
        options = []
        for rect in REWARD_ICON_RECTS:
            best, best_score = None, REWARD_ICON_THRESHOLD
            for name, template in self._reward_icons.items():
                score, _ = self._match(screen, template, rect)
                if score >= best_score:
                    best, best_score = name, score
            options.append(best)
        return options

    def identify_unit(self, screen):
        """Name of the troop in the open unit panel, or None.

        Tapping a cell opens a panel with the card portrait; SIFT identifies it
        against the art library (the same art the shop uses). No panel means the
        cell was empty.
        """
        if screen is None:
            return None
        x0, y0, x1, y1 = UNIT_PANEL_RECT
        portrait = screen[y0:y1, x0:x1]
        if portrait.size == 0:
            return None
        name, inliers = self.identifier.identify(
            portrait, min_inliers=UNIT_PANEL_MIN_INLIERS, min_corr=UNIT_PANEL_MIN_CORR
        )
        return name
