import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from pente import (WHITE, BLACK, new_game, legal_moves, is_legal, apply_move, place_stones,
                   captured_by, board_size, evaluate)
from minimax import minimax_decision
from alphabeta import alphabeta_decision
from rollout import rollout_decision
from helpers import load_positions, position_state, BOARD_SIZES

failures = 0


def check(what, got, expected):
    global failures
    if got == expected:
        print("PASS ", what)
    else:
        failures += 1
        print("FAIL ", what, "-> got", got, "but expected", expected)


start = new_game(9)
check("first move: only the centre", legal_moves(start), [(4, 4)])
check("a corner is not legal for the first move", is_legal(start, (0, 0)), False)

s = place_stones(9, white=[(4, 1)], black=[(4, 2), (4, 3)], player=WHITE)
after = apply_move(s, (4, 4))
check("capture: the pair is removed", (after[0][4 * 9 + 2], after[0][4 * 9 + 3]), (".", "."))
check("capture: White's counter is 1", after[2], 1)

s = place_stones(9, white=[(4, 1), (4, 4)], black=[(4, 2)], player=BLACK)
after = apply_move(s, (4, 3))
check("moving into a sandwich is not a capture", after[0][4 * 9 + 3], "B")
check("... and no pair is counted", after[2], 0)

s = place_stones(9, white=[(4, 1)], black=[(4, 2), (4, 3), (4, 4)], player=WHITE)
check("three stones cannot be captured", captured_by(s[0], 9, 4, 5, WHITE), [])

s = place_stones(9, white=[(4, 1), (4, 7)], black=[(4, 2), (4, 3), (4, 5), (4, 6)], player=WHITE)
after = apply_move(s, (4, 4))
check("double capture counts 2 pairs", after[2], 2)

s = place_stones(9, white=[(4, 1), (4, 2), (4, 3), (4, 4)], black=[(5, 1), (5, 2), (5, 3)], player=WHITE)
check("five in a row wins", apply_move(s, (4, 5))[5], WHITE)
s = place_stones(9, white=[(4, 1)], black=[(4, 2), (4, 3)], player=WHITE, white_caps=4)
check("the fifth pair wins", apply_move(s, (4, 4))[5], WHITE)
check("no moves after the game is over", legal_moves(apply_move(s, (4, 4))), [])

s = place_stones(9, white=[(4, 3), (4, 4), (4, 5)], black=[(2, 2)], player=WHITE)
mirror = place_stones(9, white=[(2, 2)], black=[(4, 3), (4, 4), (4, 5)], player=BLACK)
check("evaluate(mirror) = -evaluate(position)", round(evaluate(mirror), 9), round(-evaluate(s), 9))
check("an estimate stays inside (-1, 1)", -1 < evaluate(s) < 1, True)

same, fewer = True, True
for position in load_positions():
    for n in BOARD_SIZES:
        state = position_state(position, n)
        for depth in (1, 2):
            m_move, m_value, m_nodes, _ = minimax_decision(state, depth)
            a_move, a_value, a_nodes, _ = alphabeta_decision(state, depth)
            if (m_move, m_value) != (a_move, a_value):
                same = False
            if a_nodes > m_nodes:
                fewer = False
check("alpha-beta = minimax on every test position (depths 1, 2)", same, True)
check("alpha-beta never visits more nodes", fewer, True)

rng = random.Random(10)
ok = True
for game in range(20):
    state = new_game(9)
    while state[5] is None:
        state = apply_move(state, rng.choice(legal_moves(state)))
        n = board_size(state[0])
        if state[2] > 5 or state[3] > 5 or len(state[0]) != n * n:
            ok = False
check("20 random games finish with sensible counters", ok, True)

s = position_state(load_positions()[0], 9)
check("same seed, same rollout move", rollout_decision(s, 60, seed=3)[0], rollout_decision(s, 60, seed=3)[0])

print()
print("all tests passed" if failures == 0 else f"{failures} test(s) failed")
