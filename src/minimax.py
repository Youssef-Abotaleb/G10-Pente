import math

from pente import WHITE, apply_move, utility, is_terminal, evaluate, ordered_moves


def minimax(state, depth, stats):
    stats["nodes"] += 1
    if is_terminal(state):
        return utility(state)
    if depth == 0:
        return evaluate(state)
    if state[1] == WHITE:
        best = -math.inf
        for move in ordered_moves(state):
            best = max(best, minimax(apply_move(state, move), depth - 1, stats))
    else:
        best = math.inf
        for move in ordered_moves(state):
            best = min(best, minimax(apply_move(state, move), depth - 1, stats))
    return best


def minimax_decision(state, depth):
    stats = {"nodes": 1}
    is_max = state[1] == WHITE
    best_move, best_value = None, None
    root_values = []
    for move in ordered_moves(state):
        value = minimax(apply_move(state, move), depth - 1, stats)
        root_values.append((move, value))
        if best_value is None or (is_max and value > best_value) or (not is_max and value < best_value):
            best_move, best_value = move, value
    return best_move, best_value, stats["nodes"], root_values
