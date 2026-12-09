import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import streamlit.components.v1 as components

from pente import WHITE, BLACK, EMPTY, new_game, apply_move, is_legal, board_size, move_name
from helpers import ALGORITHMS, choose_move, describe
from helpers import load_positions, find_position, position_state, expected_moves
from helpers import RESULTS_DIR, load_csv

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


CHOICES = {"Minimax d=1": ("Minimax", 1, 0), "Minimax d=2": ("Minimax", 2, 0),
           "Minimax d=3": ("Minimax", 3, 0), "Alpha-beta d=1": ("Alpha-beta", 1, 0),
           "Alpha-beta d=2": ("Alpha-beta", 2, 0), "Alpha-beta d=3": ("Alpha-beta", 3, 0),
           "Rollout S=100": ("Rollout", 0, 100), "Rollout S=200": ("Rollout", 0, 200),
           "Rollout S=500": ("Rollout", 0, 500), "Random": ("Random", 0, 0)}


def compare_tab():
    c1, c2, c3 = st.columns(3)
    name = c1.selectbox("Test position", [p["name"] for p in load_positions()])
    n = c2.selectbox("Board size ", [9, 13, 19])
    seed = int(c3.number_input("Seed (Rollout, Random)", 0, 10000, 0))
    chosen = st.multiselect("Algorithms", list(CHOICES),
                            default=["Minimax d=2", "Alpha-beta d=2", "Alpha-beta d=3", "Rollout S=200"])
    position = find_position(name)
    state = position_state(position, n)
    good = expected_moves(position, n)

    st.markdown(f"**{position['description']}** {position['reason']}")
    draw_board(state, "compare_board", marks={m: "#1a9850" for m in good}, locked=True, width=340)
    st.caption("Green rings: the expected moves.")

    if st.button("Run on this position", type="primary", disabled=not chosen):
        results = []
        for label in chosen:
            algorithm, depth, simulations = CHOICES[label]
            results.append((label, choose_move(state, algorithm, depth, simulations, seed, measure_memory=True)))
        st.session_state.compare = (name, n, results)
    saved = st.session_state.get("compare")
    if saved and saved[0] == name and saved[1] == n:
        columns = st.columns(len(saved[2]))
        for col, (label, r) in zip(columns, saved[2]):
            with col:
                ok = r["move"] in good
                st.markdown(f"**{label}**  \n{'✅' if ok else '❌'} {move_name(r['move'])}  \n"
                            f"{r['nodes']:,} nodes · {r['time_ms']:.0f} ms · {r['memory_kb']:.0f} KB")
                draw_board(state, "result_" + label, marks={r["move"]: "#1a9850" if ok else "#d62828"},
                           locked=True, width=240)

    st.divider()
    st.subheader("The whole test suite on this board size")
    seeds = st.slider("Seeds for Rollout and Random", 1, 10, 3)
    if st.button("Run the whole suite", disabled=not chosen):
        rows = []
        with st.spinner("Running..."):
            for label in chosen:
                algorithm, depth, simulations = CHOICES[label]
                for s in range(seeds if algorithm in ("Rollout", "Random") else 1):
                    for p in load_positions():
                        r = choose_move(position_state(p, n), algorithm, depth, simulations, s)
                        rows.append({"algorithm": label, "position": p["name"], "seed": s,
                                     "move": move_name(r["move"]), "correct": int(r["move"] in expected_moves(p, n)),
                                     "nodes": r["nodes"], "time_ms": round(r["time_ms"], 2)})
        st.session_state.suite = (n, rows)
    if st.session_state.get("suite"):
        n, rows = st.session_state.suite
        table = []
        for label in dict.fromkeys(r["algorithm"] for r in rows):
            mine = [r for r in rows if r["algorithm"] == label]
            table.append({"algorithm": label, "runs": len(mine),
                          "success rate (%)": round(100 * sum(r["correct"] for r in mine) / len(mine), 1),
                          "mean time (ms)": round(sum(r["time_ms"] for r in mine) / len(mine), 1),
                          "mean nodes": round(sum(r["nodes"] for r in mine) / len(mine))})
        st.markdown(f"**{n}x{n}**")
        st.dataframe(table, hide_index=True, width="stretch")
        g1, g2 = st.columns(2)
        g1.caption("Success rate (%)")
        g2.caption("Mean time per move (ms)")
        g1.bar_chart({row["algorithm"]: row["success rate (%)"] for row in table}, horizontal=True, height=220)
        g2.bar_chart({row["algorithm"]: row["mean time (ms)"] for row in table}, horizontal=True, height=220)
        csv_text = "\n".join([",".join(rows[0])] + [",".join(str(v) for v in r.values()) for r in rows])
        st.download_button("Export every run (CSV)", csv_text, f"pente_suite_{n}x{n}.csv")


def results_tab():
    if not os.path.exists(os.path.join(RESULTS_DIR, "tactics_summary.csv")):
        st.info("No results yet. Run  python src/experiments.py  from the project folder (1-2 hours).")
        return
    for filename in ["tactics_summary.csv", "pruning_summary.csv", "rollout_summary.csv", "games_summary.csv"]:
        if os.path.exists(os.path.join(RESULTS_DIR, filename)):
            st.subheader(filename)
            st.dataframe(load_csv(filename), hide_index=True, width="stretch")
            with open(os.path.join(RESULTS_DIR, filename)) as f:
                st.download_button("Download " + filename, f.read(), filename, key="dl_" + filename)
    columns = st.columns(2)
    pictures = sorted(f for f in os.listdir(RESULTS_DIR) if f.endswith(".png"))
    for k, picture in enumerate(pictures):
        columns[k % 2].image(os.path.join(RESULTS_DIR, picture), caption=picture, width="stretch")


def rules_tab():
    st.markdown("""
- White moves first, and its first stone goes on the centre. Players take turns placing one stone.
- **Capture:** two opponent stones between two of yours in a line (X O O X) are removed: one pair.
  Moving into such a sandwich yourself is safe, and three stones in a row cannot be captured.
- **Win:** five in a row, or five captured pairs. A full board is a draw.

**The players.** *Minimax* looks a fixed number of moves ahead and assumes the opponent plays its best
reply. *Alpha-beta* gives the same move as minimax but skips branches that cannot change the decision.
*Rollout* plays many random games from each move and prefers the moves that win most often.
*Random* plays any legal move.
""")


st.set_page_config(page_title="Group 10 Pente", page_icon="⚪", layout="wide")
st.title("Pente: Minimax, Alpha-Beta and Rollout players")
st.caption("26CSCI05I Logic and Artificial Intelligence · Group 10 · Project 4")

TABS = [
    ("Play", play_tab),
    ("Compare algorithms", compare_tab),
    ("Experiment results", results_tab),
    ("Rules", rules_tab),
]
for tab, (title, draw) in zip(st.tabs([title for title, draw in TABS]), TABS):
    with tab:
        draw()
