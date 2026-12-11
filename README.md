# Intelligent Pente Player

**26CSCI05I Logic and Artificial Intelligence · Fall 2026 · Phase 2**
Group 10 · Project 4 · TA: Reem

A Pente game where you can play against an AI, or watch two AIs play each other.
All the AI players are written by the team in plain Python, with no search libraries.

| Player | What it does |
|---|---|
| **Minimax** | Looks a set number of moves ahead and assumes the opponent always plays its best reply. |
| **Alpha-beta** | Picks the same move as minimax, but skips branches that cannot change the decision, so it is much faster. |
| **Rollout (UCB1)** | Plays many random games from each possible move and picks the move that wins most often. |
| **Random** | Plays any legal move. Used as a baseline. |

## How to run

You need **Python 3.10 or newer**.

**Easiest way:**
- Windows: double-click `run_windows.bat`
- macOS / Linux: run `./run_mac_linux.sh`

**Or by hand:**

```bash
pip install -r requirements.txt
streamlit run src/main.py
```

The app opens in your browser at http://localhost:8501.

## What's in the app

- **Play:** play against the AI on a 9×9, 13×13 or 19×19 board, or watch AI vs AI. You can undo moves and export the game as JSON.
- **Compare algorithms:** run several AIs on the same position and compare their moves, time, nodes and memory. Results can be exported as CSV.
- **Experiment results:** the tables and graphs from our experiments.
- **Rules:** a short summary of the rules of Pente.

## Tests and experiments

```bash
python tests/test_pente.py      # checks the rules and the searches (about 10 seconds)
python src/experiments.py       # reruns all experiments and graphs (1–2 hours)
```

Results are saved in the `results/` folder.

## Project files

```
src/main.py          start here: the app (Streamlit GUI)
src/pente.py         game rules, heuristic and move ordering
src/minimax.py       minimax search
src/alphabeta.py     alpha-beta search
src/rollout.py       rollout player (UCB1)
src/helpers.py       test positions, timing and statistics
src/experiments.py   the experiments and graphs
data/positions.json  the 7 test positions
tests/test_pente.py  automated tests
results/             experiment results (CSV and PNG)
UserManual.pdf       how to use every part of the app
```

## Team

- Youssef Mohammed Ahmed Hussein (leader)
- Omar Mosaad Mahmoud Elsharkawy
- Alaa Anas Bedawi Babiker
- Omar Wael
- Abdelrahman Ahmed Ali Abdelrahman Mohamed
