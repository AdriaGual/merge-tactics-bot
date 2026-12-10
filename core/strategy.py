"""
Purchase planning for a Merge Tactics deploy phase.

What actually wins this mode is merging: buying a duplicate of a troop already
deployed merges it into the next star and refunds one elixir, so a duplicate is
almost always the best thing on the shelf. The bot commits to a fixed six-troop
plan (see config/target_comp.build_plan) and fills its roster with that plan; an
off-plan troop must be S/A/B and it stops at six kinds, so the elixir goes to a
comp instead of a random new kind every round.

The shop keeps its three cards until one is bought, so a shelf with nothing
from the plan is cycled with one cheap purchase; that purchase is limited to one
per phase, because a junk card only takes elixir and a bench slot. When the
bench is full a purchase has no effect, so the planner sells one reserve unit
and carries on.

Season 12 gives every troop two traits, and a trait pays off at 2, 4 and 6
troops of that trait, so a card that completes a threshold outranks a tier step.
"""

import logging
import time
from dataclasses import dataclass, field

from config.board_layout import (
    BENCH_CELLS,
    ELIXIR_RECT,
    SELL_BUTTON,
    SELL_THRESHOLD,
)
from config.target_comp import PLAN, TARGET_COMP, target_rank
from config.traits import reaches_threshold

logger = logging.getLogger(__name__)

# Keeping the roster narrow is what makes merges reachable: every extra kind of
# troop spreads the same elixir over more copies.
MAX_DISTINCT_TROOPS = len(PLAN)
# The shop keeps its three cards until one is bought, so a full roster that never
# buys would stall the rest of the match. After this many deploy phases with no
# purchase, one card is bought anyway to cycle the shop.
STALL_REROLLS = 2
# Star level thresholds: copies needed for 2, 3 and 4 stars
STAR_STEPS = (2, 4, 8)


@dataclass
class RunState:
    """Troops bought during the current match, and therefore their star level"""

    copies: dict = field(default_factory=dict)
    purchases: list = field(default_factory=list)
    # Deploy phases in a row with nothing bought (the shop did not change)
    stall: int = 0
    # The comp this match is built around, strongest first
    plan: list = field(default_factory=lambda: list(PLAN))

    def buy(self, name):
        self.copies[name] = self.copies.get(name, 0) + 1
        self.purchases.append(name)
        self.stall = 0
        return self.copies[name]

    def plan_owned(self):
        """How many kinds of the plan the roster already holds"""
        return sum(1 for name in self.copies if name in self.plan)

    def star(self, name):
        copies = self.copies.get(name, 0)
        star = 1
        for step in STAR_STEPS:
            if copies >= step:
                star += 1
        return star

    def copies_to_next_star(self, name):
        copies = self.copies.get(name, 0)
        for step in STAR_STEPS:
            if copies < step:
                return step - copies
        return 0

    def report(self):
        if not self.copies:
            return "nothing bought yet"
        return ", ".join(
            f"{name} x{copies} ({self.star(name)}*)" for name, copies in sorted(self.copies.items())
        )


class DeployPlanner:
    def __init__(self, reader, adb, tap_delay=0.6):
        self.reader = reader
        self.adb = adb
        self.tap_delay = tap_delay

    def choose(self, cards, elixir, state):
        """Pick the card to buy, or None to save the elixir"""
        affordable = [card for card in cards if card.cost <= elixir]
        if not affordable:
            return None

        plan = state.plan
        owned = set(state.copies)

        # 1. A duplicate merges a deployed troop and hands one elixir back, so it
        #    is almost always the best card on the shelf. A plan duplicate wins
        #    over an off-plan one, but merging either is a real upgrade.
        duplicates = [card for card in affordable if card.name in owned]
        if duplicates:
            duplicates.sort(
                key=lambda card: (
                    card.name not in plan,
                    state.copies_to_next_star(card.name),
                    card.cost,
                )
            )
            return duplicates[0]

        # 2. The plan troops come first, and as many of them as the elixir can
        #    buy: a troop that stays on the board is worth more than elixir in
        #    the bank. A card that takes a trait to 2, 4 or 6 troops beats a step
        #    down the plan.
        plan_new = [
            card for card in affordable
            if card.name in plan and card.name not in owned
        ]
        if plan_new:
            board = sorted(owned)
            plan_new.sort(
                key=lambda card: (
                    not reaches_threshold(board, card.name),
                    plan.index(card.name),
                    card.cost,
                )
            )
            return plan_new[0]

        # 3. A shelf with no plan troop must still use the elixir on a strong
        #    troop: any other S/A/B troop of the buy list is worth a slot, C/D
        #    never is. This stops once the roster holds MAX_DISTINCT_TROOPS
        #    kinds, because a wider roster only spreads the same elixir.
        if len(owned) < MAX_DISTINCT_TROOPS:
            other = [
                card for card in affordable
                if card.name in TARGET_COMP and card.name not in owned
            ]
            if other:
                board = sorted(owned)
                other.sort(
                    key=lambda card: (
                        not reaches_threshold(board, card.name),
                        target_rank(card.name),
                        card.cost,
                    )
                )
                return other[0]

        # 4. The shelf holds nothing we want, and the shop keeps its three cards
        #    until one is bought. After STALL_REROLLS phases with no buy, take the
        #    cheapest card to cycle the shop. One purchase per phase: a junk card
        #    only takes elixir and a bench slot.
        if state.stall >= STALL_REROLLS:
            return min(affordable, key=lambda card: card.cost)

        return None

    def play(self, screen, state, max_buys=6, dry_run=False):
        """Play one deploy phase: read the shop, then spend the elixir"""
        elixir = self._read_elixir(screen)
        if elixir is None and not dry_run:
            # A round opens with a modal notification that covers the elixir
            # badge and the shop for a few seconds, so poll until it clears.
            for _ in range(10):
                time.sleep(0.7)
                fresh = self.adb.screenshot()
                if fresh is not None:
                    screen = fresh
                    elixir = self._read_elixir(screen)
                if elixir is not None:
                    break
        units_before = self.reader.own_units(screen)

        bought = []
        reason = "done"
        for _ in range(max_buys):
            if screen is None or elixir is None:
                reason = "no_elixir"
                break
            cards = self.reader.shop_cards(screen)
            if len(cards) < 3 and not dry_run:
                # The shop always shows three cards, so a partial read means a
                # purchase animation or a busy frame hid one. Retry before
                # deciding with half the shop, or leftover elixir is wasted.
                for _ in range(3):
                    time.sleep(0.5)
                    fresh = self.adb.screenshot()
                    more = self.reader.shop_cards(fresh)
                    if len(more) > len(cards):
                        screen, cards = fresh, more
                    if len(cards) == 3:
                        break
            if not cards:
                # Could not see the shop at all. Do not treat this as a decision:
                # the caller retries on a later frame of the same deploy phase.
                reason = "no_cards"
                logger.info("[SHOP] no shop cards recognised, will retry")
                break
            choice = self.choose(cards, elixir, state)
            if choice is None:
                state.stall += 1
                reason = self._save_reason(cards, elixir, state)
                logger.info(
                    f"[SHOP] saving {elixir} elixir ({reason}) | "
                    f"shop {[(c.name, c.cost) for c in cards]}"
                )
                break

            logger.info(f"[BUY] {choice.name} ({choice.cost}) -> {state.star(choice.name)}*")
            if dry_run:
                state.buy(choice.name)
                bought.append(choice.name)
                elixir -= choice.cost
                continue

            elixir_before = elixir
            self.adb.tap(*choice.center)
            time.sleep(self.tap_delay)
            screen = self.adb.screenshot()
            read = self._read_elixir(screen)
            # A successful buy spends elixir and takes the card off the shelf, so
            # only treat it as "bench full" when the balance did not drop AND the
            # same card is still on offer.
            if read is not None and read >= elixir_before:
                still_offered = any(
                    c.name == choice.name and c.cost == choice.cost
                    for c in self.reader.shop_cards(screen)
                )
                if still_offered:
                    logger.info("[SHOP] buy had no effect (bench full?), selling a bench unit")
                    if self._sell_one(screen):
                        screen = self.adb.screenshot()
                        reason = "bench full"
                        continue
                    reason = "bench full, could not sell"
                    break

            state.buy(choice.name)
            bought.append(choice.name)
            elixir = read if read is not None else elixir_before - choice.cost

        units_after = self.reader.own_units(screen) if screen is not None else 0
        summary = {
            "elixir": elixir,
            "bought": bought,
            "units": units_after,
            "units_before": units_before,
            "roster": state.report(),
            "reason": reason,
        }
        logger.info(
            f"[DEPLOY] bought {bought or 'nothing'} | elixir left {elixir} ({reason}) | "
            f"units {units_before}->{units_after} | roster: {state.report()}"
        )
        return summary

    def _sell_one(self, screen):
        """Sell one reserve (bench) unit to free space; True if one was sold.

        Only bench cells are tapped, never the board, so a merged or deployed
        troop is never sold.
        """
        ip = self.reader.image_processor
        for cx, cy in BENCH_CELLS:
            self.adb.tap(cx, cy)
            time.sleep(0.4)
            shot = self.adb.screenshot()
            pos = ip.find_template(shot, SELL_BUTTON, SELL_THRESHOLD)
            if pos:
                logger.info(f"[SELL] selling a bench unit at ({cx}, {cy})")
                self.adb.tap(*pos)
                time.sleep(0.6)
                return True
        return False

    def _save_reason(self, cards, elixir, state):
        """Human-readable reason the planner chose to save elixir"""
        affordable = [card for card in cards if card.cost <= elixir]
        if not affordable:
            return "nothing affordable"
        if len(state.copies) >= MAX_DISTINCT_TROOPS:
            return f"roster full ({MAX_DISTINCT_TROOPS} kinds), waiting for duplicates"
        return "no plan troop on offer"

    def _read_elixir(self, screen):
        if screen is None:
            return None
        return self.reader.image_processor.read_elixir(screen, list(ELIXIR_RECT), force=True)
