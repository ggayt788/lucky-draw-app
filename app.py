from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
import uuid
import random


app = Flask(__name__)
CORS(app)

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="pass123",
    database="internship_project"
)

cursor = db.cursor()

sessions = {}




# temporary storage (we will replace later with database)
users = []
scores = {}

@app.route('/')
def home():
    return "Backend is running!"

# signup
@app.route('/signup', methods=['POST'])
def signup():
    data = request.json
    username = data.get('username')
    password = data.get('password')

    try:
        cursor.execute(
            "INSERT INTO users (username, password) VALUES (%s, %s)",
            (username, password)
        )
        db.commit()
        return jsonify({"message": "User created"})
    except:
        return jsonify({"error": "User already exists"})
    
# login


@app.route('/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')

    cursor.execute(
        "SELECT * FROM users WHERE username=%s AND password=%s",
        (username, password)
    )
    user = cursor.fetchone()

    if user:
        token = str(uuid.uuid4())
        sessions[token] = username

        return jsonify({
            "message": "Login successful",
            "token": token
        })
    else:
        return jsonify({"error": "Invalid username or password"}), 401
    
# add score
@app.route('/add-score', methods=['POST'])
def add_score():
    token = request.headers.get('Authorization')

    # check if token is valid
    if token not in sessions:
        return jsonify({"error": "Unauthorized"}), 401

    username = sessions[token]

    data = request.json
    score = data.get('score')

    # count scores
    cursor.execute("SELECT COUNT(*) FROM scores WHERE username=%s", (username,))
    count = cursor.fetchone()[0]

    if count >= 5:
        cursor.execute("""
            DELETE FROM scores
            WHERE id = (
                SELECT id FROM (
                    SELECT id FROM scores WHERE username=%s ORDER BY id LIMIT 1
                ) as temp
            )
        """, (username,))

    cursor.execute(
        "INSERT INTO scores (username, score) VALUES (%s, %s)",
        (username, score)
    )
    db.commit()

    return jsonify({"message": "Score added"})

    # count scores
    cursor.execute("SELECT COUNT(*) FROM scores WHERE username=%s", (username,))
    count = cursor.fetchone()[0]

    if count >= 5:
        # delete oldest
        cursor.execute("""
            DELETE FROM scores
            WHERE id = (
                SELECT id FROM (
                    SELECT id FROM scores WHERE username=%s ORDER BY id LIMIT 1
                ) as temp
            )
        """, (username,))

    cursor.execute("INSERT INTO scores (username, score) VALUES (%s, %s)", (username, score))
    db.commit()

    return jsonify({"message": "Score added"})

# get scores
@app.route('/get-scores/<username>', methods=['GET'])
def get_scores(username):
    cursor.execute("SELECT score FROM scores WHERE username=%s", (username,))
    result = cursor.fetchall()

    scores = [row[0] for row in result]

    return jsonify({"scores": scores})

@app.route('/draw/<username>', methods=['GET'])
def draw(username):

    # get user scores
    cursor.execute("SELECT score FROM scores WHERE username=%s", (username,))
    result = cursor.fetchall()

    user_scores = [row[0] for row in result]

    if len(user_scores) < 5:
        return jsonify({"error": "Need 5 scores to participate"}), 400

    # generate 5 random numbers (1–45)
    draw_numbers = random.sample(range(1, 46), 5)

    # count matches
    matches = len(set(user_scores) & set(draw_numbers))

    # decide result
    if matches == 5:
        message = "Jackpot! 🎉"
    elif matches == 4:
        message = "Great! You win big prize!"
    elif matches == 3:
        message = "Nice! You win small prize!"
    else:
        message = "No win this time"

    return jsonify({
        "your_scores": user_scores,
        "draw_numbers": draw_numbers,
        "matches": matches,
        "result": message
    })

if __name__ == '__main__':
    app.run(debug=True)
