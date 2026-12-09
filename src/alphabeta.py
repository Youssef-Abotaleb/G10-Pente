import math

from pente import WHITE, apply_move, utility, is_terminal, evaluate, ordered_moves


def alphabeta(state, depth, alpha, beta, stats):
    stats["nodes"] += 1
    if is_terminal(state):
        return utility(state)
    if depth == 0:
        return evaluate(state)
    if state[1] == WHITE:
        best = -math.inf
        for move in ordered_moves(state):
            best = max(best, alphabeta(apply_move(state, move), depth - 1, alpha, beta, stats))
            alpha = max(alpha, best)
            if alpha >= beta:
                break
    else:
        best = math.inf
        for move in ordered_moves(state):
            best = min(best, alphabeta(apply_move(state, move), depth - 1, alpha, beta, stats))
            beta = min(beta, best)
            if alpha >= beta:
                break
    return best


def alphabeta_decision(state, depth):
    stats = {"nodes": 1}
    is_max = state[1] == WHITE
    alpha, beta = -math.inf, math.inf
    best_move, best_value = None, None
    root_values = []
    for move in ordered_moves(state):
        value = alphabeta(apply_move(state, move), depth - 1, alpha, beta, stats)
        root_values.append((move, value))
        if best_value is None or (is_max and value > best_value) or (not is_max and value < best_value):
            best_move, best_value = move, value
        if is_max:
            alpha = max(alpha, best_value)
        else:
            beta = min(beta, best_value)
    return best_move, best_value, stats["nodes"], root_values
