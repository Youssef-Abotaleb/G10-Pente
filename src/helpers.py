import csv
import json
import os
import random
import statistics
import time
import tracemalloc

from pente import place_stones
from pente import legal_moves
from minimax import minimax_decision
from alphabeta import alphabeta_decision
from rollout import rollout_decision

FOLDER = os.path.dirname(os.path.abspath(__file__))
POSITIONS_FILE = os.path.join(FOLDER, "..", "data", "positions.json")
RESULTS_DIR = os.path.join(FOLDER, "..", "results")
BOARD_SIZES = [9, 13, 19]
ALGORITHMS = ["Minimax", "Alpha-beta", "Rollout", "Random"]


def load_positions():
    with open(POSITIONS_FILE) as f:
        return json.load(f)["positions"]


def find_position(name):
    for position in load_positions():
        if position["name"] == name:
            return position
    raise ValueError("no position called " + name)


def at_size(offsets, n):
    centre = n // 2
    return [(centre + dr, centre + dc) for dr, dc in offsets]


def position_state(position, n):
    return place_stones(n, at_size(position["white"], n), at_size(position["black"], n),
                        position["to_move"], position["white_caps"], position["black_caps"])


def expected_moves(position, n):
    return at_size(position["expected"], n)


def run_algorithm(state, algorithm, depth, simulations, seed, c):
    if algorithm == "Minimax":
        return minimax_decision(state, depth)
    if algorithm == "Alpha-beta":
        return alphabeta_decision(state, depth)
    if algorithm == "Rollout":
        return rollout_decision(state, simulations, c, seed)
    if algorithm == "Random":
        return random.Random(seed).choice(legal_moves(state)), None, 1, []
    raise ValueError("unknown algorithm: " + algorithm)


def choose_move(state, algorithm, depth=2, simulations=200, seed=0, c=0.7, measure_memory=False):
    start = time.perf_counter()
    move, value, nodes, root_values = run_algorithm(state, algorithm, depth, simulations, seed, c)
    time_ms = (time.perf_counter() - start) * 1000
    memory_kb = None
    if measure_memory:
        tracemalloc.start()
        run_algorithm(state, algorithm, depth, simulations, seed, c)
        memory_kb = tracemalloc.get_traced_memory()[1] / 1024
        tracemalloc.stop()
    return {"algorithm": algorithm, "move": move, "value": value, "nodes": nodes,
            "time_ms": time_ms, "memory_kb": memory_kb, "root_values": root_values}


def describe(algorithm, depth, simulations):
    if algorithm in ("Minimax", "Alpha-beta"):
        return f"{algorithm} d={depth}"
    if algorithm == "Rollout":
        return f"Rollout S={simulations}"
    return algorithm


def summary(values):
    values = [v for v in values if v is not None and v != ""]
    if not values:
        return {"mean": None, "median": None, "std": None, "best": None, "worst": None}
    std = 0.0
    if len(values) > 1:
        std = statistics.stdev(values)
    return {"mean": statistics.mean(values), "median": statistics.median(values),
            "std": std, "best": max(values), "worst": min(values)}


def rounded(x, digits=3):
    if x is None:
        return ""
    return round(x, digits)


def save_csv(rows, filename):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    path = os.path.join(RESULTS_DIR, filename)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print("saved", path)


def load_csv(filename):
    with open(os.path.join(RESULTS_DIR, filename)) as f:
        return list(csv.DictReader(f))
