"""
Headless Merge Tactics bot.

Run it on the game lobby: it presses "Batalla" to search for a match, plays every
round (buys and merges toward the season target comp) and rematches on the
results screen, forever. No GUI.

    python bot.py                 # search for a match and play non-stop
    python bot.py --no-search     # already in a match: just play it
    python bot.py --duration 1800 # stop after 30 minutes
"""

import argparse
import os
import time

import cv2

from core.adb_controller import ADBController
from core.image_processing import ImageProcessor
from core.game_logic import GameLogic
from config.paths import ADB_PATH
from config.board_layout import (
    END_BUTTONS,
    END_BUTTON_THRESHOLD,
    SEARCH_BUTTON,
    SEARCH_THRESHOLD,
    BENCH_CELLS,
    ORB_TAP_COOLDOWN,
    PANEL_CLOSE_TAP,
    REWARD_ICON_RECTS,
    REWARD_OPTION_CENTERS,
    SELL_BUTTON,
    SELL_THRESHOLD,
    UNKNOWN_REWARD_DIR,
)
from config.constants import ERROR_DELAY, BATTLE_WAIT
from config.quest_rewards import choose_ids
from config.target_comp import PLAN, SEASON
from config.logging_config import setup_logging
import json

logger = setup_logging()

# Re-press "Batalla" at most this often while no match is running
SEARCH_RETRY_SECONDS = 8.0


class MergeTacticsBot:
    def __init__(self):
        self.adb = ADBController(ADB_PATH)
        self.image_processor = ImageProcessor()
        self.game_logic = GameLogic(self.adb, self.image_processor)
        self.last_elixir_value = 0
        self._deploy_played = False
        self._last_deploy_ts = 0.0
        self._last_scan = 0.0
        self._last_quest_ts = 0.0
        self._orb_taps = []
        self.board_roster = {}
        with open("grid_positions.json") as f:
            grid = json.load(f)
        self.board_cells = [c for c in grid if c["name"].startswith("camp")]
        logger.info(f"[BOT] season {SEASON} | plan: {', '.join(PLAN)}")

    def scan_board(self, budget=8.0):
        """Tap board and bench cells and record the troop sitting in each.

        The unit panel that opens on tap shows the card portrait, so SIFT gives
        the troop name (no panel = empty cell). Reads what is actually deployed,
        not just what the bot bought. Time-boxed so it does not eat the round.
        """
        start = time.time()
        roster = {}
        cells = [(c["name"], self._cell_center(c)) for c in self.board_cells]
        cells += [(f"banquillo[{i}]", (cx, cy)) for i, (cx, cy) in enumerate(BENCH_CELLS)]
        for name, (cx, cy) in cells:
            if time.time() - start > budget:
                break
            roster[name] = self._identify_at(cx, cy)
        self.board_roster = roster
        field = [v for k, v in roster.items() if v and k.startswith("camp")]
        bench = [v for k, v in roster.items() if v and k.startswith("banquillo")]
        logger.info(f"[BOARD] field({len(field)}): {field} | bench({len(bench)}): {bench}")
        self._last_scan = time.time()
        return roster

    @staticmethod
    def _cell_center(cell):
        x0, y0, x1, y1 = cell["rect"]
        return (x0 + x1) // 2, (y0 + y1) // 2

    def _identify_at(self, x, y):
        self.adb.tap(x, y)
        time.sleep(0.35)
        name = self.game_logic.reader.identify_unit(self.adb.screenshot())
        # Close the panel if one opened (tap outside it)
        self.adb.tap(*PANEL_CLOSE_TAP)
        time.sleep(0.25)
        return name

    def sell_off_comp(self):
        """Sell board troops that are not in the season target comp.

        Reads each occupied cell, taps it, and if the troop is off-comp sells it
        with the panel's sell button. Frees board space so the comp can grow.
        """
        sold = []
        for cell in self.board_cells:
            cx, cy = self._cell_center(cell)
            self.adb.tap(cx, cy)
            time.sleep(0.4)
            screen = self.adb.screenshot()
            name = self.game_logic.reader.identify_unit(screen)
            if name is None:
                continue
            if name in TARGET_COMP:
                self.adb.tap(*PANEL_CLOSE_TAP)
                time.sleep(0.2)
                continue
            pos = self.image_processor.find_template(
                screen, SELL_BUTTON, SELL_THRESHOLD
            )
            if pos:
                logger.info(f"[SELL] off-comp {name} at {cell['name']}")
                self.adb.tap(*pos)
                sold.append(name)
                time.sleep(0.5)
            else:
                self.adb.tap(*PANEL_CLOSE_TAP)
                time.sleep(0.2)
        return sold

    def collect_orbs(self, screen):
        """Tap the elixir orbs lying on the arena; a tap collects one"""
        now = time.time()
        self._orb_taps = [
            (x, y, ts) for x, y, ts in self._orb_taps if now - ts < ORB_TAP_COOLDOWN
        ]
        for x, y in self.game_logic.reader.orbs(screen):
            if any(abs(x - tx) < 40 and abs(y - ty) < 40
                   for tx, ty, _ in self._orb_taps):
                continue
            logger.info(f"[ORB] collecting at ({x}, {y})")
            self.adb.tap(x, y)
            self._orb_taps.append((x, y, now))
            time.sleep(0.12)

    def search_match(self, screen):
        """Press the lobby 'Batalla' button to start a match"""
        pos = self.image_processor.find_template(screen, SEARCH_BUTTON, SEARCH_THRESHOLD)
        if not pos:
            return False
        logger.info(f"[SEARCH] pressing Batalla at {pos}")
        self.adb.tap(*pos)
        self._deploy_played = False
        self._last_deploy_ts = 0.0
        self.game_logic.start_run()
        time.sleep(2.5)
        return True

    def save_unknown_rewards(self, screen, options):
        """Keep the icon of a reward the bot cannot name, to label it later"""
        if screen is None:
            return
        os.makedirs(UNKNOWN_REWARD_DIR, exist_ok=True)
        for index, name in enumerate(options):
            if name is not None:
                continue
            x0, y0, x1, y1 = REWARD_ICON_RECTS[index]
            crop = screen[y0:y1, x0:x1]
            if crop.size == 0:
                continue
            path = os.path.join(
                UNKNOWN_REWARD_DIR, f"unknown_{int(time.time())}_{index}.png"
            )
            cv2.imwrite(path, crop)
            logger.info(f"[QUEST] unknown reward icon saved to {path}")

    def take_reward(self, screen):
        """Pick a row of the open quest reward panel.

        The best reward the bot can name wins; when neither icon is known it
        takes the top row, which is still one of the two rewards on offer.
        """
        options = self.game_logic.reader.reward_options(screen)
        self.save_unknown_rewards(screen, options)
        best = choose_ids([name for name in options if name])
        index = options.index(best) if best in options else 0
        logger.info(f"[QUEST] rewards {options} -> row {index} ({best or 'unknown'})")
        self.adb.tap(*REWARD_OPTION_CENTERS[index])
        time.sleep(1.2)
        if self.game_logic.reader.reward_panel_open(self.adb.screenshot()):
            # The first tap did not register (live matches are busy), so tap the
            # same row again instead of choosing a second reward.
            self.adb.tap(*REWARD_OPTION_CENTERS[index])
            time.sleep(0.8)
        return best

    def claim_quest_reward(self):
        """Claim a ready Ruler Quest reward, and return what was taken, if any"""
        screen = self.adb.screenshot()
        icon = self.game_logic.reader.quest_icon(screen)
        if not icon:
            return None
        logger.info(f"[QUEST] reward ready, tapping the icon at {icon}")
        self.adb.tap(*icon)
        time.sleep(0.9)
        screen = self.adb.screenshot()
        if not self.game_logic.reader.reward_panel_open(screen):
            # The icon opened the quest page instead of a reward: close it.
            self.adb.tap(*PANEL_CLOSE_TAP)
            time.sleep(0.3)
            return None
        return self.take_reward(screen)

    def handle_end_screen(self, screen):
        """Leave the results/elimination screens and start the next match"""
        for name, template in END_BUTTONS.items():
            pos = self.image_processor.find_template(screen, template, END_BUTTON_THRESHOLD)
            if not pos:
                continue
            logger.info(f"[END] tapping {name} at {pos}")
            self.adb.tap(*pos)
            if name == "rematch":
                self._deploy_played = False
                self.game_logic.start_run()
            time.sleep(1.0)
            return True
        return False

    def handle_deploy_phase(self, screen):
        """Buy and merge with the round's elixir; returns the planner summary"""
        now = time.time()
        # Rounds are ~25s apart; a much longer gap means a new match started.
        if now - self._last_deploy_ts > 90:
            self.game_logic.start_run()
        self._last_deploy_ts = now

        summary = self.game_logic.deploy_phase(screen)
        if summary["elixir"] is not None:
            self.last_elixir_value = summary["elixir"]
        return summary

    def run(self, auto_search=True, duration=None):
        deadline = time.time() + duration if duration else None
        last_search = 0.0
        logger.info("[BOT] running" + (" (auto search)" if auto_search else ""))

        while True:
            if deadline and time.time() >= deadline:
                logger.info("[BOT] duration reached, stopping")
                break

            try:
                screen = self.adb.screenshot()
            except Exception as e:
                logger.error(f"[BOT] screenshot failed: {e}")
                time.sleep(ERROR_DELAY)
                continue

            if self.game_logic.reader.reward_panel_open(screen):
                # The panel covers the shop and the elixir badge: take the reward
                # before anything reads the board.
                self.take_reward(screen)
                continue

            if self.handle_end_screen(screen):
                last_search = time.time()
                continue

            phase = self.game_logic.phase(screen)
            # Orbs hand out elixir when tapped and lie on the arena until a tap
            # collects them, so check every frame of both phases.
            if phase in ("deploy", "battle"):
                self.collect_orbs(screen)
            if phase == "deploy":
                # A reward gives elixir or a troop that this round can build on,
                # so it is worth more now than after the shop has been spent.
                if time.time() - self._last_quest_ts > 10:
                    self._last_quest_ts = time.time()
                    if self.claim_quest_reward():
                        continue
                if not self._deploy_played:
                    summary = self.handle_deploy_phase(screen)
                    # Only commit the round when the shop was actually read.
                    # "no_cards" means recognition failed (e.g. purchase
                    # animation), so retry on a later frame instead of skipping.
                    if (summary and summary.get("elixir") is not None
                            and summary.get("reason") != "no_cards"):
                        self._deploy_played = True
                time.sleep(0.8)
            elif phase == "battle":
                self._deploy_played = False
                # During battle nothing is bought, so use the time to read the
                # board. Once per battle, time-boxed.
                # sell_off_comp() is off for now: a live run read a troop wrong
                # and sold it, so it needs a reliable identification first.
                if time.time() - self._last_scan > 20:
                    self.scan_board()
                time.sleep(BATTLE_WAIT)
            else:
                # Lobby or unknown screen: search for a match (throttled).
                if auto_search and time.time() - last_search >= SEARCH_RETRY_SECONDS:
                    if self.search_match(screen):
                        last_search = time.time()
                time.sleep(2.0)


def main():
    parser = argparse.ArgumentParser(description="Headless Merge Tactics bot")
    parser.add_argument("--no-search", action="store_true",
                        help="do not press Batalla; only play a match already started")
    parser.add_argument("--duration", type=float, default=None,
                        help="stop after this many seconds")
    args = parser.parse_args()

    try:
        MergeTacticsBot().run(auto_search=not args.no_search, duration=args.duration)
    except KeyboardInterrupt:
        logger.info("[BOT] interrupted by user")


if __name__ == "__main__":
    main()
