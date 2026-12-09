EMPTY, WHITE, BLACK = ".", "W", "B"
DIRECTIONS = [(0, 1), (1, 0), (1, 1), (1, -1)]
ALL_DIRECTIONS = DIRECTIONS + [(-dr, -dc) for dr, dc in DIRECTIONS]
NEAR = 2


def other(player):
    if player == WHITE:
        return BLACK
    return WHITE


def board_size(board):
    return int(round(len(board) ** 0.5))


def new_game(n):
    return (EMPTY * (n * n), WHITE, 0, 0, 0, None)


def inside(n, r, c):
    return 0 <= r < n and 0 <= c < n


def cell(board, n, r, c):
    return board[r * n + c]


def captured_by(board, n, r, c, player):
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
    for dr, dc in DIRECTIONS:
        count = 1
        for sign in (1, -1):
            rr, cc = r + sign * dr, c + sign * dc
            while inside(n, rr, cc) and cell(board, n, rr, cc) == player:
                count += 1
                rr, cc = rr + sign * dr, cc + sign * dc
        if count >= 5:
            return True
    return False


def legal_moves(state):
    board, player, white_caps, black_caps, moves, winner = state
    n = board_size(board)
    if winner is not None:
        return []
    if moves == 0:
        return [(n // 2, n // 2)]
    near = set()
    for i in range(n * n):
        if board[i] != EMPTY:
            r, c = i // n, i % n
            for dr in range(-NEAR, NEAR + 1):
                for dc in range(-NEAR, NEAR + 1):
                    if inside(n, r + dr, c + dc) and cell(board, n, r + dr, c + dc) == EMPTY:
                        near.add((r + dr, c + dc))
    if not near:
        for i in range(n * n):
            if board[i] == EMPTY:
                near.add((i // n, i % n))
    return sorted(near)


def is_legal(state, move):
    board, player, white_caps, black_caps, moves, winner = state
    n = board_size(board)
    r, c = move
    if winner is not None or not inside(n, r, c) or cell(board, n, r, c) != EMPTY:
        return False
    if moves == 0:
        return move == (n // 2, n // 2)
    return True


def apply_move(state, move):
    board, player, white_caps, black_caps, moves, winner = state
    n = board_size(board)
    r, c = move
    cells = list(board)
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
    if caps >= 5 or makes_five(new_board, n, r, c, player):
        winner = player
    elif EMPTY not in new_board:
        winner = "draw"
    return (new_board, other(player), white_caps, black_caps, moves + 1, winner)


def utility(state):
    if state[5] == WHITE:
        return 1
    if state[5] == BLACK:
        return -1
    return 0


def is_terminal(state):
    return state[5] is not None


def place_stones(n, white, black, player=WHITE, white_caps=0, black_caps=0):
    cells = [EMPTY] * (n * n)
    for r, c in white:
        cells[r * n + c] = WHITE
    for r, c in black:
        cells[r * n + c] = BLACK
    return ("".join(cells), player, white_caps, black_caps, len(white) + len(black), None)


def move_name(move):
    return f"({move[0] + 1}, {move[1] + 1})"
