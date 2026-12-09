import platform
import sys


from pente import new_game, apply_move, legal_moves, move_name
from helpers import (BOARD_SIZES, load_positions, position_state, expected_moves, choose_move,
                     describe, summary, rounded, save_csv, load_csv)

SEEDS = list(range(10))


TACTICS_CONFIGS = [("Minimax", 1, 0), ("Minimax", 2, 0),
                   ("Alpha-beta", 1, 0), ("Alpha-beta", 2, 0), ("Alpha-beta", 3, 0),
                   ("Rollout", 0, 200)]


def experiment_tactics():
    runs = []
    for n in BOARD_SIZES:
        for position in load_positions():
            state = position_state(position, n)
            for algorithm, depth, simulations in TACTICS_CONFIGS:
                seeds = SEEDS if algorithm == "Rollout" else [0]
                for seed in seeds:
                    r = choose_move(state, algorithm, depth, simulations, seed, measure_memory=(seed == 0))
                    runs.append({"size": n, "position": position["name"],
                                 "algorithm": describe(algorithm, depth, simulations), "seed": seed,
                                 "move": move_name(r["move"]), "correct": int(r["move"] in expected_moves(position, n)),
                                 "value": rounded(r["value"], 4), "nodes": r["nodes"],
                                 "time_ms": rounded(r["time_ms"]), "memory_kb": rounded(r["memory_kb"])})
            print(f"  {n}x{n} {position['name']} done")
    save_csv(runs, "tactics_runs.csv")

    rows = []
    for n in BOARD_SIZES:
        for algorithm, depth, simulations in TACTICS_CONFIGS:
            label = describe(algorithm, depth, simulations)
            mine = [r for r in runs if r["size"] == n and r["algorithm"] == label]
            times = summary([r["time_ms"] for r in mine])
            rows.append({"size": n, "algorithm": label, "runs": len(mine),
                         "success_rate_pct": rounded(100 * sum(r["correct"] for r in mine) / len(mine), 1),
                         "mean_time_ms": rounded(times["mean"]), "std_time_ms": rounded(times["std"]),
                         "median_time_ms": rounded(times["median"]),
                         "min_time_ms": rounded(times["worst"]), "max_time_ms": rounded(times["best"]),
                         "mean_nodes": rounded(summary([r["nodes"] for r in mine])["mean"], 1),
                         "mean_memory_kb": rounded(summary([r["memory_kb"] for r in mine])["mean"], 1)})
    save_csv(rows, "tactics_summary.csv")


EXPERIMENTS = {
    "tactics": experiment_tactics,
}

if __name__ == "__main__":
    print("Python", sys.version.split()[0], "|", platform.platform(), "|", platform.processor() or platform.machine())
    names = sys.argv[1:] or list(EXPERIMENTS)
    for name in names:
        print("Experiment:", name)
        EXPERIMENTS[name]()
