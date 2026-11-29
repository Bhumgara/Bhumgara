"""Markdown generators for the interactive README chess board.

Adapted from marcizhu/readme-chess (MIT License).
"""

import ast
from collections import defaultdict
import os
import re
from urllib.parse import urlencode

import chess
import yaml

CHESS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(CHESS_DIR, "data")

with open(os.path.join(DATA_DIR, "settings.yaml"), "r", encoding="utf-8") as settings_file:
    settings = yaml.safe_load(settings_file)


def create_link(text, link):
    return f"[{text}]({link})"


def create_issue_link(source, dest_list):
    repo = os.environ.get("GITHUB_REPOSITORY", "Bhumgara/Bhumgara")
    issue_link = settings["issues"]["link"].format(
        repo=repo,
        params=urlencode(settings["issues"]["move"], safe="{}"),
    )

    ret = [create_link(dest, issue_link.format(source=source, dest=dest)) for dest in sorted(dest_list)]
    return ", ".join(ret)


def generate_top_moves():
    top_moves_path = os.path.join(DATA_DIR, "top_moves.txt")
    if not os.path.exists(top_moves_path):
        dictionary = {}
    else:
        with open(top_moves_path, "r", encoding="utf-8") as file:
            raw = file.read().strip()
            dictionary = ast.literal_eval(raw) if raw else {}

    markdown = "\n"
    markdown += "| Total moves |  User  |\n"
    markdown += "| :---------: | :----- |\n"

    max_entries = settings["misc"]["max_top_moves"]
    if not dictionary:
        markdown += "| — | *Be the first to make a move!* |\n"
    else:
        for key, val in sorted(dictionary.items(), key=lambda x: x[1], reverse=True)[:max_entries]:
            markdown += f"| {val} | {create_link(key, 'https://github.com/' + key.lstrip('@'))} |\n"

    return markdown + "\n"


def generate_last_moves():
    last_moves_path = os.path.join(DATA_DIR, "last_moves.txt")
    markdown = "\n"
    markdown += "| Move | Author |\n"
    markdown += "| :--: | :----- |\n"

    counter = 0

    if os.path.exists(last_moves_path):
        with open(last_moves_path, "r", encoding="utf-8") as file:
            for line in file.readlines():
                parts = line.rstrip().split(":")

                if ":" not in line:
                    continue

                if counter >= settings["misc"]["max_last_moves"]:
                    break

                counter += 1

                match_obj = re.search(r"([A-H][1-8])([A-H][1-8])", line, re.I)
                author = parts[1].strip()
                author_link = create_link(author, "https://github.com/" + author.lstrip("@"))
                if match_obj is not None:
                    source = match_obj.group(1).upper()
                    dest = match_obj.group(2).upper()
                    markdown += f"| `{source}` to `{dest}` | {author_link} |\n"
                else:
                    markdown += f"| `{parts[0]}` | {author_link} |\n"

    if counter == 0:
        markdown += "| `New game` | Waiting for opening move! |\n"

    return markdown + "\n"


def generate_moves_list(board):
    moves_dict = defaultdict(set)

    for move in board.legal_moves:
        source = chess.SQUARE_NAMES[move.from_square].upper()
        dest = chess.SQUARE_NAMES[move.to_square].upper()
        moves_dict[source].add(dest)

    markdown = ""

    if board.is_game_over():
        repo = os.environ.get("GITHUB_REPOSITORY", "Bhumgara/Bhumgara")
        issue_link = settings["issues"]["link"].format(
            repo=repo,
            params=urlencode(settings["issues"]["new_game"]),
        )
        return "**GAME IS OVER!** " + create_link("Click here", issue_link) + " to start a new game!\n"

    if board.is_check():
        markdown += "**CHECK!** Choose your move wisely!\n\n"

    markdown += "|  FROM  | TO (Click a square to play!) |\n"
    markdown += "| :----: | :--------------------------- |\n"

    for source, dest in sorted(moves_dict.items()):
        markdown += f"| **{source}** | {create_issue_link(source, dest)} |\n"

    return markdown


def board_to_markdown(board):
    board_list = [line.split(" ") for line in str(board).split("\n")]
    markdown = ""

    images = {
        "r": "chess/img/black/rook.svg",
        "n": "chess/img/black/knight.svg",
        "b": "chess/img/black/bishop.svg",
        "q": "chess/img/black/queen.svg",
        "k": "chess/img/black/king.svg",
        "p": "chess/img/black/pawn.svg",
        "R": "chess/img/white/rook.svg",
        "N": "chess/img/white/knight.svg",
        "B": "chess/img/white/bishop.svg",
        "Q": "chess/img/white/queen.svg",
        "K": "chess/img/white/king.svg",
        "P": "chess/img/white/pawn.svg",
        ".": "chess/img/blank.png",
    }

    if board.turn == chess.BLACK:
        markdown += "|   | H | G | F | E | D | C | B | A |   |\n"
    else:
        markdown += "|   | A | B | C | D | E | F | G | H |   |\n"
    markdown += "|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|\n"

    rows = range(1, 9)
    if board.turn == chess.BLACK:
        rows = reversed(rows)

    for row in rows:
        markdown += f"| **{9 - row}** | "
        columns = board_list[row - 1]
        if board.turn == chess.BLACK:
            columns = reversed(columns)

        for elem in columns:
            markdown += f'<img src="{images.get(elem, "chess/img/blank.png")}" width="44px" alt="{elem}"> | '

        markdown += f"**{9 - row}** |\n"

    if board.turn == chess.BLACK:
        markdown += "|   | **H** | **G** | **F** | **E** | **D** | **C** | **B** | **A** |   |\n"
    else:
        markdown += "|   | **A** | **B** | **C** | **D** | **E** | **F** | **G** | **H** |   |\n"

    return markdown
