"""Pente: the rules of the game and the heuristic.

This file is to Pente what winner, ttt_next and ttt_utility are to tic-tac-toe in Lab 6:
everything the searches need to know about the game. All the algorithms and the GUI
use these functions, so they all play exactly the same game.

A state is a tuple, like the Nim state (stacks, player) in Lab 6:
    (board, player, white_caps, black_caps, moves, winner)
    board       a string of n*n characters, row by row: "." empty, "W" white, "B" black
                (like the 9-character tic-tac-toe board of Lab 6)
    player      "W" or "B": the player to move. White moves first and is MAX.
    white_caps  pairs captured by White;  black_caps: pairs captured by Black
    moves       how many moves have been played (for the opening rule)
    winner      None while the game is live, then "W", "B" or "draw"
A move is a tuple (row, col), counted from 0. The cell (r, c) is board[r * n + c].
"""


EMPTY, WHITE, BLACK = ".", "W", "B"
DIRECTIONS = [(0, 1), (1, 0), (1, 1), (1, -1)]                     # a row, a column, 2 diagonals
ALL_DIRECTIONS = DIRECTIONS + [(-dr, -dc) for dr, dc in DIRECTIONS]  # the 8 directions, for captures
NEAR = 2                                                            # see legal_moves


# ---------------------------------------------------------------------------
# Part 1: the rules
# ---------------------------------------------------------------------------

def other(player):
    """The opponent of player."""
    if player == WHITE:
        return BLACK
    return WHITE


def board_size(board):
    """n, for an n x n board stored as a string of n*n characters."""
    return int(round(len(board) ** 0.5))


def new_game(n):
    """The start of a game on an n x n board: empty, White to move, no captures."""
    return (EMPTY * (n * n), WHITE, 0, 0, 0, None)


def inside(n, r, c):
    """True if (r, c) is on the board."""
    return 0 <= r < n and 0 <= c < n


def cell(board, n, r, c):
    """The character at row r, column c: ".", "W" or "B"."""
    return board[r * n + c]


def captured_by(board, n, r, c, player):
    """The opponent stones that player captures by playing at (r, c).

    A capture is X O O X in a line: the new stone and another stone of player
    on both sides of exactly two opponent stones. We look in all 8 directions.
    """
    opponent = other(player)
    removed = []
    for dr, dc in ALL_DIRECTIONS:
        r3, c3 = r + 3 * dr, c + 3 * dc
        if (inside(n, r3, c3) and cell(board, n, r + dr, c + dc) == opponent
                and cell(board, n, r + 2 * dr, c + 2 * dc) == opponent
                and cell(board, n, r3, c3) == player):
            removed.append((r + dr, c + dc))
            removed.append((r + 2 * dr, c + 2 * dc))
    return removed


def makes_five(board, n, r, c, player):
    """True if a stone of player at (r, c) is part of five (or more) in a row."""
    for dr, dc in DIRECTIONS:
        count = 1                                  # the stone at (r, c)
        for sign in (1, -1):                       # walk forwards, then backwards
            rr, cc = r + sign * dr, c + sign * dc
            while inside(n, rr, cc) and cell(board, n, rr, cc) == player:
                count += 1
                rr, cc = rr + sign * dr, cc + sign * dc
        if count >= 5:
            return True
    return False


def legal_moves(state):
    """The moves the searches consider, sorted by (row, col).

    - No moves when the game is over.
    - Opening rule: the first stone goes on the centre.
    - Then: every empty cell at most NEAR steps from a stone. Every empty cell is
      legal in Pente, but cells far from all stones are never useful, and leaving
      them out keeps the number of moves (the branching factor) small.
    """
    board, player, white_caps, black_caps, moves, winner = state
    n = board_size(board)
    if winner is not None:
        return []
    if moves == 0:
        return [(n // 2, n // 2)]
    near = set()                                   # a set: each cell only once
    for i in range(n * n):
        if board[i] != EMPTY:
            r, c = i // n, i % n                   # index -> row and column
            for dr in range(-NEAR, NEAR + 1):
                for dc in range(-NEAR, NEAR + 1):
                    if inside(n, r + dr, c + dc) and cell(board, n, r + dr, c + dc) == EMPTY:
                        near.add((r + dr, c + dc))
    if not near:                                   # every stone was captured: any empty cell
        for i in range(n * n):
            if board[i] == EMPTY:
                near.add((i // n, i % n))
    return sorted(near)


def is_legal(state, move):
    """True if move is legal in this state (used to check the human's clicks)."""
    board, player, white_caps, black_caps, moves, winner = state
    n = board_size(board)
    r, c = move
    if winner is not None or not inside(n, r, c) or cell(board, n, r, c) != EMPTY:
        return False
    if moves == 0:
        return move == (n // 2, n // 2)
    return True


def apply_move(state, move):
    """The new state after the player to move plays move. The old state is not changed.

    Phase 1 order: place the stone, remove the captured pairs, add them to the
    counter, check for a win or a draw, then give the turn to the other player.
    """
    board, player, white_caps, black_caps, moves, winner = state
    n = board_size(board)
    r, c = move
    cells = list(board)                            # a string cannot change: use a list
    cells[r * n + c] = player
    removed = captured_by(board, n, r, c, player)
    for rr, cc in removed:
        cells[rr * n + cc] = EMPTY
    if player == WHITE:
        white_caps += len(removed) // 2
        caps = white_caps
    else:
        black_caps += len(removed) // 2
        caps = black_caps
    new_board = "".join(cells)
    # a new five must pass through the new stone, so only lines through (r, c) are checked
    if caps >= 5 or makes_five(new_board, n, r, c, player):
        winner = player
    elif EMPTY not in new_board:
        winner = "draw"
    return (new_board, other(player), white_caps, black_caps, moves + 1, winner)


def utility(state):
    """The value of a finished game for White (MAX): win +1, loss -1, draw 0."""
    if state[5] == WHITE:
        return 1
    if state[5] == BLACK:
        return -1
    return 0


def is_terminal(state):
    """True when the game is over."""
    return state[5] is not None


def place_stones(n, white, black, player=WHITE, white_caps=0, black_caps=0):
    """A state made from two lists of stones (for the test positions)."""
    cells = [EMPTY] * (n * n)
    for r, c in white:
        cells[r * n + c] = WHITE
    for r, c in black:
        cells[r * n + c] = BLACK
    return ("".join(cells), player, white_caps, black_caps, len(white) + len(black), None)


def move_name(move):
    """A move as people read it, counted from 1: (9, 12) -> "(10, 13)"."""
    return f"({move[0] + 1}, {move[1] + 1})"
