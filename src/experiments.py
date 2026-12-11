import os
import platform
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter, NullFormatter

from pente import new_game, apply_move, legal_moves, move_name
from helpers import (BOARD_SIZES, load_positions, position_state, expected_moves, choose_move,
                     describe, summary, rounded, save_csv, load_csv)
from helpers import RESULTS_DIR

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


PLAYERS = {"Alpha-beta d=3": ("Alpha-beta", 3, 0), "Alpha-beta d=2": ("Alpha-beta", 2, 0),
           "Rollout S=200": ("Rollout", 0, 200), "Random": ("Random", 0, 0)}
PAIRS = [("Alpha-beta d=3", "Rollout S=200"), ("Alpha-beta d=2", "Rollout S=200"),
         ("Alpha-beta d=3", "Alpha-beta d=2"), ("Alpha-beta d=2", "Random"), ("Rollout S=200", "Random")]
MAX_MOVES = 80


def play_game(n, white_name, black_name, seed):
    state = new_game(n)
    time_ms = {"W": 0.0, "B": 0.0}
    while state[5] is None and state[4] < MAX_MOVES:
        player = state[1]
        algorithm, depth, simulations = PLAYERS[white_name if player == "W" else black_name]
        r = choose_move(state, algorithm, depth, simulations, seed * 1000 + state[4])
        time_ms[player] += r["time_ms"]
        state = apply_move(state, r["move"])
    return state, time_ms


def experiment_games():
    games = []
    for n in BOARD_SIZES:
        for a, b in PAIRS:
            for g in range(4):
                white, black = (a, b) if g % 2 == 0 else (b, a)
                state, time_ms = play_game(n, white, black, seed=g)
                winner = {"W": white, "B": black, "draw": "draw", None: "unfinished"}[state[5]]
                games.append({"size": n, "white": white, "black": black, "seed": g, "winner": winner,
                              "moves": state[4], "white_caps": state[2], "black_caps": state[3],
                              "white_ms_per_move": rounded(time_ms["W"] / max(1, (state[4] + 1) // 2)),
                              "black_ms_per_move": rounded(time_ms["B"] / max(1, state[4] // 2))})
                print(f"  {n}x{n} {white} (W) v {black} (B): {winner} after {state[4]} moves")
    save_csv(games, "games.csv")

    rows = []
    for n in BOARD_SIZES:
        for a, b in PAIRS:
            mine = [g for g in games if g["size"] == n and {g["white"], g["black"]} == {a, b}]
            rows.append({"size": n, "player_a": a, "player_b": b, "games": len(mine),
                         "a_wins": sum(g["winner"] == a for g in mine), "b_wins": sum(g["winner"] == b for g in mine),
                         "draws_or_unfinished": sum(g["winner"] in ("draw", "unfinished") for g in mine),
                         "mean_moves": rounded(sum(g["moves"] for g in mine) / len(mine), 1)})
    save_csv(rows, "games_summary.csv")


STYLE = {"Minimax": ("#257de0", "o"), "Alpha-beta": ("#f47230", "s"), "Rollout": ("#00b894", "^")}
MAIN = ["Minimax d=2", "Alpha-beta d=2", "Alpha-beta d=3", "Rollout S=200"]


def save_graph(ax, title, xlabel, ylabel, filename, legend_below=False):
    ax.set_title(title, fontsize=12, loc="left")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(True, color="#e6e6e6")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if legend_below:
        ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.18))
    else:
        ax.legend(frameon=False, fontsize=9)
    plt.tight_layout()
    plt.savefig(os.path.join(RESULTS_DIR, filename), dpi=300)
    plt.close()


def line(ax, label, xs, ys):
    colour, marker = STYLE[label.split(" ")[0]]
    ax.plot(xs, ys, color=colour, marker=marker, linestyle="--" if "d=3" in label else "-",
            linewidth=2, markersize=8, label=label)


def draw_graphs():
    sizes = [str(n) for n in BOARD_SIZES]
    names = [f"{n}x{n}" for n in BOARD_SIZES]

    rows = [r for r in load_csv("pruning_summary.csv") if r["size"] == "13"]
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    for algorithm in ("Minimax", "Alpha-beta"):
        mine = [r for r in rows if r["algorithm"] == algorithm]
        line(ax, algorithm + " (measured)", [int(r["depth"]) for r in mine], [float(r["mean_nodes"]) for r in mine])
    b = float(rows[0]["mean_branching"])
    ax.plot([1, 2, 3, 4], [b ** d for d in [1, 2, 3, 4]], color="#666", linestyle="--", linewidth=1, label=f"b^d (b = {b:.0f})")
    ax.plot([1, 2, 3, 4], [b ** (d / 2) for d in [1, 2, 3, 4]], color="#666", linestyle=":", linewidth=1,
            label="b^(d/2), alpha-beta best case")
    ax.set_yscale("log")
    ax.set_xticks([1, 2, 3, 4])
    save_graph(ax, "Nodes visited per decision (13x13, mean of 7 positions)", "Search depth (plies)",
               "Nodes (log scale)", "fig_nodes_vs_depth.png")

    rows = load_csv("tactics_summary.csv")
    for column, title, ylabel, filename in [
            ("median_time_ms", "Median decision time against board size", "Time per move (ms, log scale)", "fig_time_vs_size.png"),
            ("mean_memory_kb", "Peak memory per decision (tracemalloc)", "Memory (KB)", "fig_memory_vs_size.png")]:
        fig, ax = plt.subplots(figsize=(6.5, 4.2))
        for label in MAIN:
            mine = [r for r in rows if r["algorithm"] == label]
            line(ax, label, BOARD_SIZES, [float(r[column]) for r in mine])
        if column == "median_time_ms":
            ax.set_yscale("log")
            ax.yaxis.set_major_formatter(ScalarFormatter())
            ax.yaxis.set_minor_formatter(NullFormatter())
        ax.set_xticks(BOARD_SIZES)
        ax.set_xticklabels(names)
        save_graph(ax, title, "Board size", ylabel, filename)

    labels = list(dict.fromkeys(r["algorithm"] for r in rows))
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    width = 0.8 / len(labels)
    for k, label in enumerate(labels):
        colour = STYLE[label.split(" ")[0]][0]
        shade = {"d=1": 0.45, "d=2": 0.75}.get(label.split(" ")[-1], 1.0)
        xs = [i + (k - (len(labels) - 1) / 2) * width for i in range(len(sizes))]
        ys = [float(r["success_rate_pct"]) for r in rows if r["algorithm"] == label]
        ax.bar(xs, ys, width=width * 0.9, color=colour, alpha=shade, label=label, edgecolor="white")
    ax.set_xticks(range(len(sizes)))
    ax.set_xticklabels(names)
    ax.set_ylim(0, 105)
    save_graph(ax, "Tactical positions solved (7 positions; Rollout: 10 seeds)", "Board size",
               "Success rate (%)", "fig_success_rate.png", legend_below=True)

    rows = [r for r in load_csv("rollout_summary.csv") if r["experiment"] == "budget"]
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    for n, shade, marker in [("9", "#7fdcc9", "o"), ("13", "#00b894", "s"), ("19", "#006b56", "^")]:
        mine = [r for r in rows if r["size"] == n]
        ax.errorbar([int(r["simulations"]) for r in mine], [float(r["mean_success_pct"]) for r in mine],
                    yerr=[float(r["std_success_pct"]) for r in mine], color=shade, marker=marker,
                    linewidth=2, markersize=8, capsize=4, label=f"{n}x{n}")
    ax.set_xscale("log")
    ax.minorticks_off()
    ax.set_xticks([50, 100, 200, 500])
    ax.set_xticklabels(["50", "100", "200", "500"])
    ax.set_ylim(0, 100)
    save_graph(ax, "Rollout player: success against budget (c = 0.7, 10 seeds)", "Simulations per move",
               "Success rate (%)", "fig_rollout_budget.png")
    print("graphs saved in results/")


EXPERIMENTS = {
    "tactics": experiment_tactics,
    "pruning": experiment_pruning,
    "rollout": experiment_rollout,
    "games": experiment_games,
    "graphs": draw_graphs,
}

if __name__ == "__main__":
    print("Python", sys.version.split()[0], "|", platform.platform(), "|", platform.processor() or platform.machine())
    names = sys.argv[1:] or list(EXPERIMENTS)
    for name in names:
        print("Experiment:", name)
        EXPERIMENTS[name]()
