"""Interactive README Chess bot triggered by GitHub Issues.

Adapted from marcizhu/readme-chess (MIT License).
Fixes str.format() collisions with braces elsewhere in README.md (e.g. Mermaid diagrams)
and resolves all internal paths relative to the chess/ directory.
"""

import ast
from datetime import datetime
from enum import Enum
import os
import re
import sys

import chess
import chess.pgn
from github import Github
import yaml

CHESS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(CHESS_DIR)
DATA_DIR = os.path.join(CHESS_DIR, "data")
GAMES_DIR = os.path.join(CHESS_DIR, "games")
README_PATH = os.path.join(REPO_ROOT, "README.md")

sys.path.insert(0, CHESS_DIR)
import src.markdown as markdown  # noqa: E402


class Action(Enum):
    UNKNOWN = 0
    MOVE = 1
    NEW_GAME = 2


def update_top_moves(user):
    """Increment the given user's move count in top_moves.txt."""
    top_moves_path = os.path.join(DATA_DIR, "top_moves.txt")
    if os.path.exists(top_moves_path):
        with open(top_moves_path, "r", encoding="utf-8") as file:
            raw = file.read().strip()
            dictionary = ast.literal_eval(raw) if raw else {}
    else:
        dictionary = {}

    dictionary[user] = dictionary.get(user, 0) + 1

    with open(top_moves_path, "w", encoding="utf-8") as file:
        file.write(str(dictionary))


def update_last_moves(line):
    """Prepend the given line to last_moves.txt."""
    last_moves_path = os.path.join(DATA_DIR, "last_moves.txt")
    content = ""
    if os.path.exists(last_moves_path):
        with open(last_moves_path, "r", encoding="utf-8") as last_moves:
            content = last_moves.read()

    with open(last_moves_path, "w", encoding="utf-8") as last_moves:
        last_moves.write(line.rstrip("\r\n") + "\n" + content)


def replace_text_between(original_text, marker, replacement_text):
    """Replace text between marker['begin'] and marker['end'] with replacement_text."""
    delimiter_a = marker["begin"]
    delimiter_b = marker["end"]

    if delimiter_a not in original_text or delimiter_b not in original_text:
        return original_text

    leading_text = original_text.split(delimiter_a, 1)[0]
    trailing_text = original_text.split(delimiter_b, 1)[1]

    return leading_text + delimiter_a + replacement_text + delimiter_b + trailing_text


def parse_issue(title):
    """Parse an issue title into (Action, uci_move_or_none)."""
    if title.strip().lower() == "chess: start new game":
        return (Action.NEW_GAME, None)

    if "chess: move" in title.lower():
        match_obj = re.match(r"Chess: Move ([A-H][1-8]) to ([A-H][1-8])", title.strip(), re.I)
        if not match_obj:
            return (Action.UNKNOWN, None)

        source = match_obj.group(1)
        dest = match_obj.group(2)
        return (Action.MOVE, (source + dest).lower())

    return (Action.UNKNOWN, None)


def update_readme(gameboard, settings):
    """Rewrite only the chess marker blocks inside README.md without touching other sections."""
    last_moves = markdown.generate_last_moves()
    chess_board = markdown.board_to_markdown(gameboard)
    moves_list = markdown.generate_moves_list(gameboard)
    turn = "white" if gameboard.turn == chess.WHITE else "black"
    top_moves = markdown.generate_top_moves()

    with open(README_PATH, "r", encoding="utf-8") as file:
        readme = file.read()

    readme = replace_text_between(readme, settings["markers"]["board"], chess_board)
    readme = replace_text_between(readme, settings["markers"]["moves"], moves_list)
    readme = replace_text_between(readme, settings["markers"]["turn"], turn)
    readme = replace_text_between(readme, settings["markers"]["last_moves"], last_moves)
    readme = replace_text_between(readme, settings["markers"]["top_moves"], top_moves)

    with open(README_PATH, "w", encoding="utf-8") as file:
        file.write(readme)


def init_new_game(repo_owner):
    """Initialize a fresh game on disk and render the starting board into README.md."""
    os.makedirs(GAMES_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    with open(os.path.join(DATA_DIR, "settings.yaml"), "r", encoding="utf-8") as settings_file:
        settings = yaml.safe_load(settings_file)

    with open(os.path.join(DATA_DIR, "last_moves.txt"), "w", encoding="utf-8") as last_moves:
        last_moves.write(f"Start game: {repo_owner}\n")

    top_moves_path = os.path.join(DATA_DIR, "top_moves.txt")
    if not os.path.exists(top_moves_path):
        with open(top_moves_path, "w", encoding="utf-8") as top_moves:
            top_moves.write("{}")

    game = chess.pgn.Game()
    game.headers["Event"] = f"{repo_owner}'s Online Open Chess Tournament"
    game.headers["Site"] = "https://github.com/" + os.environ.get("GITHUB_REPOSITORY", "Bhumgara/Bhumgara")
    game.headers["Date"] = datetime.now().strftime("%Y.%m.%d")
    game.headers["Round"] = "1"

    with open(os.path.join(GAMES_DIR, "current.pgn"), "w", encoding="utf-8") as pgn_out:
        print(game, file=pgn_out, end="\n\n")

    update_readme(chess.Board(), settings)


def main(issue, issue_author, repo_owner):
    action = parse_issue(issue.title)
    gameboard = chess.Board()
    current_pgn = os.path.join(GAMES_DIR, "current.pgn")
    last_moves_path = os.path.join(DATA_DIR, "last_moves.txt")

    with open(os.path.join(DATA_DIR, "settings.yaml"), "r", encoding="utf-8") as settings_file:
        settings = yaml.safe_load(settings_file)

    if action[0] == Action.NEW_GAME:
        if os.path.exists(current_pgn) and issue_author != repo_owner:
            issue.create_comment(settings["comments"]["invalid_new_game"].format(author=issue_author))
            issue.edit(state="closed")
            return False, "ERROR: A current game is in progress. Only the repo owner can start a new game"

        issue.create_comment(settings["comments"]["successful_new_game"].format(author=issue_author))
        issue.edit(state="closed")

        with open(last_moves_path, "w", encoding="utf-8") as last_moves:
            last_moves.write("Start game: " + issue_author + "\n")

        game = chess.pgn.Game()
        game.headers["Event"] = repo_owner + "'s Online Open Chess Tournament"
        game.headers["Site"] = "https://github.com/" + os.environ["GITHUB_REPOSITORY"]
        game.headers["Date"] = datetime.now().strftime("%Y.%m.%d")
        game.headers["Round"] = "1"

    elif action[0] == Action.MOVE:
        if not os.path.exists(current_pgn):
            return False, "ERROR: There is no game in progress! Start a new game first"

        with open(current_pgn, "r", encoding="utf-8") as pgn_file:
            game = chess.pgn.read_game(pgn_file)
            gameboard = game.board()

        with open(last_moves_path, "r", encoding="utf-8") as moves:
            line = moves.readline()
            last_player = line.split(":")[1].strip()
            last_move = line.split(":")[0].strip()

        for move in game.mainline_moves():
            gameboard.push(move)

        if action[1][:2] == action[1][2:]:
            issue.create_comment(settings["comments"]["invalid_move"].format(author=issue_author, move=action[1]))
            issue.edit(state="closed", labels=["Invalid"])
            return False, "ERROR: Move is invalid!"

        # Automatically promote pawns to queen when applicable
        if chess.Move.from_uci(action[1] + "q") in gameboard.legal_moves:
            action = (action[0], action[1] + "q")

        move = chess.Move.from_uci(action[1])

        if last_player == issue_author and "Start game" not in last_move:
            issue.create_comment(settings["comments"]["consecutive_moves"].format(author=issue_author))
            issue.edit(state="closed", labels=["Invalid"])
            return False, "ERROR: Two moves in a row!"

        if move not in gameboard.legal_moves:
            issue.create_comment(settings["comments"]["invalid_move"].format(author=issue_author, move=action[1]))
            issue.edit(state="closed", labels=["Invalid"])
            return False, "ERROR: Move is invalid!"

        if not gameboard.is_valid():
            issue.create_comment(settings["comments"]["invalid_board"].format(author=issue_author))
            issue.edit(state="closed", labels=["Invalid"])
            return False, "ERROR: Board is invalid!"

        issue_labels = ["⚔️ Capture!"] if gameboard.is_capture(move) else []
        issue_labels += ["White" if gameboard.turn == chess.WHITE else "Black"]

        issue.create_comment(settings["comments"]["successful_move"].format(author=issue_author, move=action[1]))
        issue.edit(state="closed", labels=issue_labels)

        update_last_moves(action[1] + ": " + issue_author)
        update_top_moves(issue_author)

        gameboard.push(move)
        game.end().add_main_variation(move, comment=issue_author)
        game.headers["Result"] = gameboard.result()

    elif action[0] == Action.UNKNOWN:
        issue.create_comment(settings["comments"]["unknown_command"].format(author=issue_author))
        issue.edit(state="closed", labels=["Invalid"])
        return False, "ERROR: Unknown action"

    os.makedirs(GAMES_DIR, exist_ok=True)
    with open(current_pgn, "w", encoding="utf-8") as pgn_out:
        print(game, file=pgn_out, end="\n\n")

    if gameboard.is_game_over():
        win_msg = {
            "1/2-1/2": "It's a draw",
            "1-0": "White wins",
            "0-1": "Black wins",
        }

        with open(last_moves_path, "r", encoding="utf-8") as last_moves_file:
            lines = last_moves_file.readlines()
            pattern = re.compile(r".*: (@[a-z\d](?:[a-z\d]|-(?=[a-z\d])){0,38})", flags=re.I)
            player_list = {m.group(1) for line in lines if (m := pattern.match(line))}

        if gameboard.result() == "1/2-1/2":
            issue.add_to_labels("👑 Draw!")
        else:
            issue.add_to_labels("👑 Winner!")

        issue.create_comment(
            settings["comments"]["game_over"].format(
                outcome=win_msg.get(gameboard.result(), "UNKNOWN"),
                players=", ".join(sorted(player_list)),
                num_moves=max(len(lines) - 1, 0),
                num_players=len(player_list),
            )
        )

        os.rename(current_pgn, os.path.join(GAMES_DIR, datetime.now().strftime("game-%Y%m%d-%H%M%S.pgn")))
        os.remove(last_moves_path)

    update_readme(gameboard, settings)
    return True, ""


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--init":
        owner = os.environ.get("REPOSITORY_OWNER", "Bhumgara")
        init_new_game("@" + owner.lstrip("@"))
        sys.exit(0)

    repo = Github(os.environ["GITHUB_TOKEN"]).get_repo(os.environ["GITHUB_REPOSITORY"])
    issue = repo.get_issue(number=int(os.environ["ISSUE_NUMBER"]))
    issue_author = "@" + issue.user.login
    repo_owner = "@" + os.environ["REPOSITORY_OWNER"]

    ret, reason = main(issue, issue_author, repo_owner)

    if not ret:
        sys.exit(reason)
