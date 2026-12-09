import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import streamlit.components.v1 as components

from pente import WHITE, BLACK, EMPTY, new_game, apply_move, is_legal, board_size, move_name
from helpers import ALGORITHMS, choose_move, describe

NAME = {WHITE: "White", BLACK: "Black"}


BOARD = components.declare_component("pente_board",
                                     path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "board"))
CODE = {EMPTY: 0, WHITE: 1, BLACK: -1}


def draw_board(state, key, last_move=None, locked=False, marks=None, revision=0, width=560):
    board = state[0]
    n = board_size(board)
    cells = [CODE[ch] for ch in board]
    last = -1
    if last_move is not None:
        last = last_move[0] * n + last_move[1]
    rings = {}
    for (r, c), colour in (marks or {}).items():
        rings[r * n + c] = colour
    click = BOARD(size=n, cells=cells, last=last, marks=rings, locked=locked or state[5] is not None,
                  revision=revision, width=width, key=key, default=None)
    if click is not None and click["revision"] == revision:
        return (click["r"], click["c"])
    return None


def status_line(state):
    caps = f"Captured pairs: ⚪ {state[2]}/5 · ⚫ {state[3]}/5"
    if state[5] == "draw":
        return "The board is full: draw. · " + caps
    if state[5] is not None:
        return f"🏆 {NAME[state[5]]} wins! · " + caps
    return f"{NAME[state[1]]} to move (move {state[4] + 1}) · " + caps


def start_game(n):
    st.session_state.game = new_game(n)
    st.session_state.history = []
    st.session_state.moves = []
    st.session_state.report = None
    st.session_state.log = []
    st.session_state.message = ""
    st.session_state.revision = st.session_state.get("revision", 0) + 1


def play(move):
    st.session_state.history.append(st.session_state.game)
    st.session_state.game = apply_move(st.session_state.game, move)
    st.session_state.moves.append(move)
    st.session_state.revision += 1


def human_click(move):
    st.session_state.revision += 1
    state = st.session_state.game
    if state[1] != st.session_state.human:
        st.session_state.message = "Wait: it is the AI's turn."
    elif not is_legal(state, move):
        st.session_state.message = "Opening rule: the first stone goes on the centre." if state[4] == 0 \
            else "That move is not legal."
    else:
        st.session_state.message = ""
        play(move)


def ai_move(settings):
    state = st.session_state.game
    report = choose_move(state, settings["algorithm"], settings["depth"], settings["simulations"],
                         settings["seed"] + state[4])
    report["player"] = state[1]
    st.session_state.report = report
    st.session_state.log.append({"move": state[4] + 1, "player": NAME[state[1]],
                                 "algorithm": describe(settings["algorithm"], settings["depth"], settings["simulations"]),
                                 "played": move_name(report["move"]), "value": report["value"],
                                 "nodes": report["nodes"], "time_ms": round(report["time_ms"], 1)})
    play(report["move"])


def undo():
    while st.session_state.history:
        st.session_state.game = st.session_state.history.pop()
        st.session_state.moves.pop()
        if st.session_state.game[1] == st.session_state.human:
            break
    st.session_state.report = None
    st.session_state.revision += 1


def ai_settings(label):
    algorithm = st.selectbox(f"{label}: algorithm", ALGORITHMS, index=1, key=label + "_alg")
    depth, simulations = 2, 200
    if algorithm in ("Minimax", "Alpha-beta"):
        default = 3 if algorithm == "Alpha-beta" else 2
        depth = st.slider(f"{label}: depth (moves ahead)", 1, 4, default, key=f"{label}_depth_{algorithm}")
        if depth == 4 or (algorithm == "Minimax" and depth == 3):
            st.warning("This depth can take from several seconds to minutes per move.")
    elif algorithm == "Rollout":
        simulations = st.slider(f"{label}: simulations", 20, 1000, 200, step=20, key=label + "_sims")
    seed = st.number_input(f"{label}: seed", 0, 10000, 0, key=label + "_seed",
                           help="Fixes the random choices of Rollout and Random, so a game can be repeated.")
    return {"algorithm": algorithm, "depth": depth, "simulations": simulations, "seed": int(seed)}


def play_tab():
    left, right = st.columns([3, 2])
    with right:
        n = st.selectbox("Board size", [9, 13, 19], index=1, key="play_size")
        if "game" not in st.session_state or board_size(st.session_state.game[0]) != n:
            start_game(n)
        mode = st.radio("Mode", ["Human v AI", "AI v AI (watch)"], horizontal=True)
        if mode == "Human v AI":
            colour = st.radio("You play", ["White (moves first)", "Black"], horizontal=True)
            st.session_state.human = WHITE if colour.startswith("White") else BLACK
            white_ai = black_ai = ai_settings("AI")
        else:
            st.session_state.human = None
            white_ai = ai_settings("White")
            black_ai = ai_settings("Black")
        b1, b2 = st.columns(2)
        b1.button("New game", on_click=start_game, args=(n,), width="stretch")
        b2.button("Undo", on_click=undo, disabled=mode != "Human v AI", width="stretch")

    state = st.session_state.game
    ai_for = {WHITE: white_ai, BLACK: black_ai}
    if mode == "Human v AI" and state[5] is None and state[1] != st.session_state.human:
        with st.spinner("The AI is thinking..."):
            ai_move(ai_for[state[1]])
        state = st.session_state.game

    with left:
        st.markdown(f"**{status_line(state)}**")
        if st.session_state.message:
            st.warning(st.session_state.message)
        last = st.session_state.moves[-1] if st.session_state.moves else None
        if mode == "Human v AI":
            move = draw_board(state, "play_board", last, revision=st.session_state.revision)
            if move is not None:
                human_click(move)
                st.rerun()
        else:
            draw_board(state, "watch_board", last, locked=True)
            c1, c2 = st.columns(2)
            if c1.button("Next move", disabled=state[5] is not None, width="stretch"):
                ai_move(ai_for[state[1]])
                st.rerun()
            if c2.button("Play 10 moves", disabled=state[5] is not None, width="stretch"):
                for k in range(10):
                    if st.session_state.game[5] is None:
                        ai_move(ai_for[st.session_state.game[1]])
                st.rerun()

    with right:
        show_last_decision()
        record = {"board_size": n, "moves": [move_name(m) for m in st.session_state.moves],
                  "result": state[5], "white_captures": state[2], "black_captures": state[3],
                  "ai_decisions": st.session_state.log}
        st.download_button("Export the game (JSON)", json.dumps(record, indent=2), "pente_game.json",
                           width="stretch")


def show_last_decision():
    report = st.session_state.report
    st.subheader("The AI's last decision")
    if report is None:
        st.caption("No AI move yet.")
        return
    m1, m2, m3 = st.columns(3)
    m1.metric("Move", move_name(report["move"]))
    m2.metric("Nodes", f"{report['nodes']:,}")
    m3.metric("Time", f"{report['time_ms']:.0f} ms")
    rows = []
    for item in report["root_values"]:
        if report["algorithm"] == "Rollout":
            rows.append({"move": move_name(item[0]), "win rate": round(item[1], 3), "visits": item[2]})
        else:
            rows.append({"move": move_name(item[0]), "value (White's view)": round(item[1], 4)})
    if report["algorithm"] == "Rollout":
        rows.sort(key=lambda row: -row["visits"])
    elif rows:
        sign = -1 if report["player"] == WHITE else 1
        rows.sort(key=lambda row: sign * row["value (White's view)"])
    if rows:
        st.caption("The candidate moves it compared, best first. +1 = White wins, -1 = Black wins; "
                   "values in between are the heuristic's estimates."
                   + (" For alpha-beta only the best value is exact; the others are bounds."
                      if report["algorithm"] == "Alpha-beta" else ""))
        st.dataframe(rows[:10], hide_index=True, width="stretch")


st.set_page_config(page_title="Group 10 Pente", page_icon="⚪", layout="wide")
st.title("Pente: Minimax, Alpha-Beta and Rollout players")
st.caption("26CSCI05I Logic and Artificial Intelligence · Group 10 · Project 4")

TABS = [
    ("Play", play_tab),
]
for tab, (title, draw) in zip(st.tabs([title for title, draw in TABS]), TABS):
    with tab:
        draw()
