import json
import random
from flask import Flask, request, jsonify

app = Flask(__name__)

def is_safe(board, row, col, n):
    for i in range(col):
        if board[row][i] == "1":
            return False
    for i, j in zip(range(row, -1, -1), range(col, -1, -1)):
        if board[i][j] == "1":
            return False
    for i, j in zip(range(row, n, 1), range(col, -1, -1)):
        if board[i][j] == "1":
            return False
    return True

def solve_n_queen_util(board, col, n):
    if col >= n:
        return True
    for i in range(n):
        if is_safe(board, i, col, n):
            board[i][col] = "1"
            if solve_n_queen_util(board, col + 1, n):
                return True
            board[i][col] = "0"
    return False

def generate_unsolved(board, difficulty):
    n = len(board)
    total_queens = sum(row.count("1") for row in board)
    
    if difficulty == "easy":
        hint_count = total_queens // 2
    elif difficulty == "medium":
        hint_count = total_queens // 4
    elif difficulty == "hard":
        hint_count = 0
    else:
        hint_count = 0

    queen_positions = [(i, j) for i in range(n) for j in range(n) if board[i][j] == "1"]
    hint_positions = random.sample(queen_positions, hint_count) if hint_count > 0 else []

    unsolved = [["0" for _ in range(n)] for _ in range(n)]
    for i, j in hint_positions:
        unsolved[i][j] = "1"
    return unsolved

@app.route("/nqueen", methods=["POST"])
def n_queen_game_api():
    data = request.get_json()
    grid_size = data.get("grid_size")
    difficulty = data.get("difficulty", "").lower()

    if not isinstance(grid_size, int) or difficulty not in ["easy", "medium", "hard"]:
        return jsonify({"error": "Invalid input parameters"}), 400

    board = [["0" for _ in range(grid_size)] for _ in range(grid_size)]

    if not solve_n_queen_util(board, 0, grid_size):
        return jsonify({"error": "No solution exists for this board size"}), 400

    unsolved = generate_unsolved(board, difficulty)

    output = {
        "solved": board,
        "unsolved": unsolved,
        "number_of_queens": grid_size
    }

    return jsonify(output), 200

if __name__ == "__main__":
    app.run(debug=True)
