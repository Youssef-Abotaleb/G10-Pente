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


PRUNING_DEPTHS = {"Minimax": [1, 2, 3], "Alpha-beta": [1, 2, 3, 4]}


def experiment_pruning():
    runs = []
    for n in BOARD_SIZES:
        for position in load_positions():
            state = position_state(position, n)
            minimax_answer = {}
            for algorithm in ("Minimax", "Alpha-beta"):
                for depth in PRUNING_DEPTHS[algorithm]:
                    slow = algorithm == "Minimax" and depth == 3
                    r = choose_move(state, algorithm, depth, measure_memory=not slow)
                    same = ""
                    if algorithm == "Minimax":
                        minimax_answer[depth] = (r["move"], r["value"])
                    elif depth in minimax_answer:
                        same = int(minimax_answer[depth] == (r["move"], r["value"]))
                    runs.append({"size": n, "position": position["name"], "branching": len(legal_moves(state)),
                                 "algorithm": algorithm, "depth": depth, "move": move_name(r["move"]),
                                 "value": rounded(r["value"], 4), "nodes": r["nodes"],
                                 "time_ms": rounded(r["time_ms"]), "memory_kb": rounded(r["memory_kb"]),
                                 "same_as_minimax": same})
            print(f"  {n}x{n} {position['name']} done")
    save_csv(runs, "pruning_runs.csv")

    rows = []
    for n in BOARD_SIZES:
        for algorithm in ("Minimax", "Alpha-beta"):
            for depth in PRUNING_DEPTHS[algorithm]:
                mine = [r for r in runs if r["size"] == n and r["algorithm"] == algorithm and r["depth"] == depth]
                nodes = summary([r["nodes"] for r in mine])
                times = summary([r["time_ms"] for r in mine])
                same = [r["same_as_minimax"] for r in mine if r["same_as_minimax"] != ""]
                rows.append({"size": n, "algorithm": algorithm, "depth": depth,
                             "mean_branching": rounded(summary([r["branching"] for r in mine])["mean"], 1),
                             "mean_nodes": rounded(nodes["mean"], 1), "std_nodes": rounded(nodes["std"], 1),
                             "effective_branching": rounded(nodes["mean"] ** (1 / depth), 2),
                             "mean_time_ms": rounded(times["mean"]), "std_time_ms": rounded(times["std"]),
                             "mean_memory_kb": rounded(summary([r["memory_kb"] for r in mine])["mean"], 1),
                             "same_value_and_move_pct": rounded(100 * sum(same) / len(same), 1) if same else ""})
    save_csv(rows, "pruning_summary.csv")


def rollout_setting(n, simulations, c, experiment, runs):
    rates, times = [], []
    for seed in SEEDS:
        correct = 0
        for position in load_positions():
            r = choose_move(position_state(position, n), "Rollout", simulations=simulations, seed=seed, c=c)
            ok = int(r["move"] in expected_moves(position, n))
            correct += ok
            times.append(r["time_ms"])
            runs.append({"experiment": experiment, "size": n, "simulations": simulations, "c": c, "seed": seed,
                         "position": position["name"], "correct": ok, "nodes": r["nodes"],
                         "time_ms": rounded(r["time_ms"])})
        rates.append(100 * correct / len(load_positions()))
    s, t = summary(rates), summary(times)
    print(f"  {experiment}: {n}x{n} S={simulations} c={c} -> mean success {s['mean']:.1f}%")
    return {"experiment": experiment, "size": n, "simulations": simulations, "c": c,
            "mean_success_pct": rounded(s["mean"], 1), "median_success_pct": rounded(s["median"], 1),
            "std_success_pct": rounded(s["std"], 1), "best_success_pct": rounded(s["best"], 1),
            "worst_success_pct": rounded(s["worst"], 1),
            "mean_time_ms": rounded(t["mean"]), "std_time_ms": rounded(t["std"])}


def experiment_rollout():
    runs, rows = [], []
    for n in BOARD_SIZES:
        for simulations in [50, 100, 200, 500]:
            rows.append(rollout_setting(n, simulations, 0.7, "budget", runs))
    for c in [0.3, 0.7, 1.4]:
        rows.append(rollout_setting(13, 200, c, "tuning_c", runs))
    save_csv(runs, "rollout_runs.csv")
    save_csv(rows, "rollout_summary.csv")


EXPERIMENTS = {
    "tactics": experiment_tactics,
    "pruning": experiment_pruning,
    "rollout": experiment_rollout,
}

if __name__ == "__main__":
    print("Python", sys.version.split()[0], "|", platform.platform(), "|", platform.processor() or platform.machine())
    names = sys.argv[1:] or list(EXPERIMENTS)
    for name in names:
        print("Experiment:", name)
        EXPERIMENTS[name]()
