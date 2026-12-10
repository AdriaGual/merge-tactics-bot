# 🦓 Merge Tactics Bot

<div align="center">

<a><img src="https://github.com/user-attachments/assets/490d6d3e-6ddf-4a59-8744-06d36a083e4b" alt="Markdownify" width="200"></a>

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![OpenCV](https://img.shields.io/badge/OpenCV-4.x-green.svg)
![ADB](https://img.shields.io/badge/ADB-Compatible-orange.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

**🤖 An intelligent automation bot for Merge Tactics mobile game**

*Automate your gameplay with advanced computer vision and strategic decision-making*

</div>

---

## 🚀 Overview

Merge Tactics Bot is a sophisticated automation tool that plays Merge Tactics (Clash Royale Merge mode) autonomously using advanced computer vision and strategic gameplay algorithms. The bot analyzes the game screen in real-time, makes intelligent decisions about unit purchases and deployments, and optimizes your gameplay for maximum efficiency.

## ✨ Features

### 🎯 **Core Automation**
- **🔄 Fully Automated Gameplay** - Plays the game from start to finish without human intervention
- **👁️ Advanced Computer Vision** - Uses OpenCV for precise game state recognition
- **🎮 ADB Integration** - Seamless Android device control via Android Debug Bridge
- **⚡ Real-time Decision Making** - Instant responses to game events and opportunities

### 🧠 **Strategic Intelligence**
- **📊 One Plan per Match** - Picks a six-troop composition from the season tier list and traits, and builds only that
- **💎 Smart Elixir Management** - Spends on duplicates and plan troops, and saves the rest
- **🔄 Merge-First Purchasing** - Buys duplicates to upgrade troops to higher stars
- **🔮 Orb Collection** - Taps the elixir orbs that lie on the arena (green, cyan, magenta and gold)
- **🎁 Ruler Quest Rewards** - Claims the milestone reward and picks the better of the two offers
- **🎪 Multi-Phase Handling** - Adapts to different game phases (deploy, battle, rewards)

### 🛠️ **Technical Excellence**
- **🖥️ Headless CLI** - Runs with `python bot.py`, no GUI to babysit
- **📝 Comprehensive Logging** - Detailed logs for debugging and performance tracking
- **⚡ Performance Optimization** - Caching system for improved speed
- **🔧 Modular Architecture** - Clean, maintainable codebase

## 🎮 Supported Units

The bot recognizes and strategically manages all major units:

| **Melee Units** | **Ranged Units** | **Special Units** |
|----------------|------------------|-------------------|
| 🗡️ Knight | 🏹 Archer | 👑 Archer Queen |
| ⚔️ Barbarian | 🎯 Dart Goblin | 🏴‍☠️ Bandit |
| 🛡️ Valkyrie | 💣 Bomber | 👻 Royal Ghost |
| 🤖 PEKKA | 🪓 Executioner | 💀 Skeleton King |
| 👑 Mega Knight | 🏹 Princess | ⭐ Golden Knight |

## 📦 Installation

### Prerequisites
- Python 3.10 or higher
- Android device or emulator with USB debugging enabled
- ADB (Android Debug Bridge) installed
- Merge Tactics game installed on your device
- The game in Spanish: the buttons the bot matches are "Batalla", "Vender" and "Jugar de Nuevo"
- A capture of 900x1600: the screen boxes in `config/board_layout.py` are measured at that size

### Quick Setup

# Clone the repository
```
git clone git@github.com:AdriaGual/merge-tactics-bot.git
```
```
cd merge-tactics-bot
```
# Install dependencies (OpenCV and NumPy)
```
pip install -r requirements.txt
```
# Connect your Android device via USB
```
adb devices
```
(If you can't use the adb command remember to set the environment variables PATH with the route to your adb platform-tools)

# Run the bot
```
python bot.py
```


## 🎯 Usage

### Basic Operation

1. **Connect Device**: Ensure your Android device is connected via USB with debugging enabled
2. **Launch Game**: Open Clash Royale and go to the Merge Tactics lobby
3. **Start Bot**: Run `python bot.py` — it presses "Batalla" to search a match and plays non-stop
4. **No setup**: The bot builds the season's strong composition on its own

```bash
python bot.py                 # search for a match and play forever
python bot.py --no-search     # already in a match: just play it
python bot.py --duration 1800 # stop after 30 minutes
```

### What a round looks like

- **Deploy phase**: it taps the elixir orbs on the arena, reads the three shop cards and the elixir badge, then buys duplicates and plan troops.
- **Battle phase**: it keeps tapping the orbs that appear and reads the board.
- **Ruler Quest**: when the reward icon is ready, it opens the panel and takes the better offer.
- **End of match**: it presses "Jugar de Nuevo" and starts again.

## ⚙️ Configuration

### Device (adb)

The bot uses the only online adb device. If adb finds none, it tries the usual
BlueStacks endpoints (`127.0.0.1:5555`, `:5556`, `:5565`). You can change this
with environment variables:

| Variable | What it does |
|----------|--------------|
| `ADB_SERIAL` | Serial of the device to control, for example `127.0.0.1:5555` |
| `ADB_ENDPOINTS` | Comma-separated `host:port` list to try when no device is found |
| `ADB_AUTO_CONNECT` | Set it to `0` to skip the auto-connect |

```bash
ADB_SERIAL=127.0.0.1:5555 python bot.py
```

### Target Composition (per season)

There is no manual composition to set. The bot reads the current season's troop
tier list (S/A/B/C/D) in `config/season_tier.json` and builds its target comp
from the S/A/B troops: it merges duplicates first, then buys a troop of its
six-troop plan, and never spends elixir on C/D troops, so it commits to one good
comp instead of diluting the roster. `config/target_comp.py` builds that plan
from the tier list and the two traits of every troop (a trait pays at 2, 4 and 6
troops of the same trait).

Season 12 rosters come from Merge Tactics GG (`https://mergetactics.gg/troops`),
because the CrownStats board still ranks Season 11. `config/unit_costs.py` and
`config/traits.py` hold the same season: the 29-troop pool, its elixir costs,
and the two traits of every troop. Troops that only arrive from a quest reward
(Barbarian, Executioner, Giant Skeleton, Goblin Demolisher, Royal Giant) are out
of the target comp.

Refresh the season data whenever the roster changes:

```bash
python utils/fetch_tier_list.py
```

The refresh tool keeps the current file when the source still ranks an older
season. Use `--force` to overwrite it anyway.

If the JSON is missing it falls back to the last known list in
`config/target_comp.py`.

### Debug tools

```bash
python utils/diagnose.py frame.png   # print what the bot sees in a screenshot
python utils/card_sync.py --live 10  # save the current shop tiles as templates
```

The bot saves reward icons it cannot name in `debug_images/rewards/` (this
folder is not committed). Copy one into `templates/rewards/` under its reward id
to teach it that reward.

## 📸 Screenshots

<div align="center">

### 🎮 Bot in Action
![Animation](https://github.com/user-attachments/assets/d871cc43-376e-48a8-8f94-c62a927c5303)

</div>

## 🏗️ Architecture

```
merge-tactics-bot/
├── 🤖 bot.py                 # Main bot entry point (match loop, orbs, rewards)
├── 🎮 core/
│   ├── strategy.py           # Deploy planner (plan, merges, rerolls)
│   ├── board_state.py        # Screenshot -> board state (shop, elixir, orbs)
│   ├── card_identifier.py    # Shop card recognition (SIFT)
│   ├── image_processing.py   # Computer vision engine (digits, elixir)
│   ├── game_logic.py         # Per-match state and phase calls
│   └── adb_controller.py     # Android device control
├── ⚙️ config/
│   ├── target_comp.py        # Six-troop plan from the tier list and traits
│   ├── season_tier.json      # Current season S/A/B/C/D troop tiers
│   ├── traits.py             # Two traits of every troop, 2/4/6 thresholds
│   ├── unit_costs.py         # Elixir cost of every troop
│   ├── quest_rewards.py      # Which Ruler Quest reward to take
│   ├── board_layout.py       # Screen boxes of the match (900x1600)
│   ├── constants.py          # Game constants and settings
│   └── logging_config.py     # Logging configuration
├── 🛠️ utils/
│   ├── fetch_tier_list.py    # Refresh season_tier.json from the stats site
│   ├── diagnose.py           # Print what the vision reads from a frame
│   ├── card_sync.py          # Grow the shop-card template library
│   └── cache_manager.py      # Performance optimization
└── 📁 templates/             # Unit, button, phase and reward templates
```

## 🤝 Contributing

We welcome contributions! Here's how you can help:

1. **🍴 Fork** the repository
2. **🌿 Create** a feature branch (`git checkout -b feature/amazing-feature`)
3. **💾 Commit** your changes (`git commit -m 'Add amazing feature'`)
4. **📤 Push** to the branch (`git push origin feature/amazing-feature`)
5. **🔄 Open** a Pull Request

## 📋 Roadmap

- [ ] 🎯 Advanced AI strategy optimization
- [ ] 📱 Multi-device support
- [ ] 🌐 Web-based remote control interface
- [ ] 📊 Advanced analytics and statistics
- [ ] 🔄 Auto-update mechanism
- [ ] 🎮 Support for additional game modes

## ⚠️ Disclaimer

This bot is created for educational purposes and personal use. Please ensure you comply with the game's Terms of Service and use responsibly. The developers are not responsible for any consequences resulting from the use of this software.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

<div align="center">

**⭐ If you found this project helpful, please give it a star! ⭐**

Made with ❤️
</div>
