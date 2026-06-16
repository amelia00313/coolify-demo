from flask import Flask, render_template, request, jsonify
import psycopg2
import os
import random
import string
from datetime import datetime

app = Flask(__name__)

def get_db():
    return psycopg2.connect(os.environ.get("DATABASE_URL"))

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS passwords (
            id SERIAL PRIMARY KEY,
            password TEXT NOT NULL,
            length INTEGER,
            created_at TIMESTAMP DEFAULT NOW()
        )
    """)
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate():
    data = request.json
    length = int(data.get('length', 16))
    use_upper = data.get('uppercase', True)
    use_digits = data.get('numbers', True)
    use_symbols = data.get('symbols', True)

    chars = string.ascii_lowercase
    if use_upper:
        chars += string.ascii_uppercase
    if use_digits:
        chars += string.digits
    if use_symbols:
        chars += "!@#$%^&*"

    password = ''.join(random.choice(chars) for _ in range(length))

    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO passwords (password, length) VALUES (%s, %s)",
            (password, length)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print("DB error:", e)

    return jsonify({"password": password})

@app.route('/history')
def history():
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT password, length, created_at FROM passwords ORDER BY created_at DESC LIMIT 10"
        )
        rows = cur.fetchall()
        conn.close()
        result = [{"password": r[0], "length": r[1], "created_at": str(r[2])} for r in rows]
        return jsonify(result)
    except Exception as e:
        return jsonify([])

@app.route('/health')
def health():
    return jsonify({"status": "ok"}), 200

if __name__ == '__main__':
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)