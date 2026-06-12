# Kong's Legacy — A Data-Driven Vertical Platformer

A retro arcade-style vertical climbing game inspired by Donkey Kong, built with Python and Pygame. The game collects player performance data and visualizes it in a built-in analytics dashboard.

## Quick Start
Download and open localy on visual studio code does not run on GitHub 

1. **Install Python 3.9+** (if not already installed)
2. **Install dependencies:**
   ```bash
   pip3 install -r requirements.txt
   ```
3. **Run the game:**
   ```bash
   python3 main.py
   ```

## Controls

| Key              | Action         |
|------------------|----------------|
| Arrow Keys / A,D | Move left/right|
| Space / W / Up   | Jump           |
| Tab              | View analytics |
| Enter            | Start / Restart|
| Esc              | Back / Quit    |

## How to Play

- Climb the tower by jumping across zigzag platforms from left to right
- Dodge the rolling barrels thrown across the girders
- Reach the golden RESCUE platform at the top to save your friend from Kong
- Your best successful run is recorded as a **ghost** — a translucent blue figure you race against on future attempts
- Barrels spawn faster with each attempt (adaptive difficulty)

## Data Features

The game tracks and visualizes:

- **Death heatmap** — shows which height zones are most dangerous
- **Completion times** — shows your improvement curve over successful runs
- **Player stats** — attempts, completion rate, best/average time, heights reached
- **Ghost replay** — your best run replayed in real-time as a benchmark
- **Session log** — each run is timestamped and saved to `data/player_data.json`

Press **Tab** on the title, game over, or win screen to view the analytics dashboard.

## Project Structure

```
kongs-legacy/
├── main.py              # Game source code
├── requirements.txt     # Python dependencies
├── README.md            # This file
└── data/
    └── player_data.json # Player data (auto-generated after first run)
```

## Built With

- **Python 3** — core language
- **Pygame** — game rendering and input handling
- **JSON** — persistent data storage

## Assignment Context

This project was developed for the Minor Data-Driven Decision Making. It demonstrates how game development can serve as a context for data collection, visualization, and iterative design based on player feedback.
