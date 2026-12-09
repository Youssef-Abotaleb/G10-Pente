import csv
import json
import os
import statistics

from pente import place_stones

FOLDER = os.path.dirname(os.path.abspath(__file__))
POSITIONS_FILE = os.path.join(FOLDER, "..", "data", "positions.json")
RESULTS_DIR = os.path.join(FOLDER, "..", "results")
BOARD_SIZES = [9, 13, 19]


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
