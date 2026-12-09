import math
import random

from pente import apply_move, legal_moves, is_terminal


def random_playout(state, rng, max_plies, stats):
    plies = 0
    while not is_terminal(state) and plies < max_plies:
        state = apply_move(state, rng.choice(legal_moves(state)))
        stats["nodes"] += 1
        plies += 1
    return state


def reward(final_state, player):
    winner = final_state[5]
    if winner == player:
        return 1.0
    if winner is None or winner == "draw":
        return 0.5
    return 0.0


def ucb(total, visits, parent_visits, c):
    return total / visits + c * math.sqrt(math.log(parent_visits) / visits)


def rollout_decision(state, simulations=200, c=0.7, seed=0, max_plies=30):
    rng = random.Random(seed)
    player = state[1]
    moves = legal_moves(state)
    stats = {"nodes": 1}
    children, visits, total = {}, {}, {}
    for move in moves:
        children[move] = apply_move(state, move)
        visits[move] = 0
        total[move] = 0.0
        stats["nodes"] += 1
    for done in range(simulations):
        chosen = None
        for move in moves:
            if visits[move] == 0:
                chosen = move
                break
        if chosen is None:
            chosen = max(moves, key=lambda m: ucb(total[m], visits[m], done, c))
        child = children[chosen]
        if is_terminal(child):
            final = child
        else:
            final = random_playout(child, rng, max_plies, stats)
        visits[chosen] += 1
        total[chosen] += reward(final, player)
    best_move = max(moves, key=lambda m: (visits[m], -m[0], -m[1]))
    root_values = []
    best_value = 0.0
    for move in moves:
        average = 0.0
        if visits[move] > 0:
            average = total[move] / visits[move]
        root_values.append((move, average, visits[move]))
        if move == best_move:
            best_value = average
    return best_move, best_value, stats["nodes"], root_values
