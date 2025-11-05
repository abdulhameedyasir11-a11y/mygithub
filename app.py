from flask import Flask, render_template, request, jsonify
from flask_mysqldb import MySQL
from dotenv import load_dotenv
import requests
import os

# Load .env explicitly (Windows-safe)
dotenv_path = r"C:\Users\ADMIN\gemini-chatbot-flask\.env"
load_dotenv(dotenv_path)

# Debug print to confirm variables load
print("DB_HOST:", os.getenv("DB_HOST"))
print("DB_USER:", os.getenv("DB_USER"))
print("DB_PASSWORD:", os.getenv("DB_PASSWORD"))
print("DB_NAME:", os.getenv("DB_NAME"))
print("GEMINI_API_KEY:", "AIzaSyAegmDcTxAUUVqqdWdp_YxGaiBCJhAcmb8")

app = Flask(__name__)

# --- MySQL Configuration ---
app.config['MYSQL_HOST'] = os.getenv("DB_HOST")
app.config['MYSQL_USER'] = os.getenv("DB_USER")
app.config['MYSQL_PASSWORD'] = os.getenv("DB_PASSWORD")
app.config['MYSQL_DB'] = os.getenv("DB_NAME")

mysql = MySQL(app)

# --- Gemini API Key ---
GEMINI_API_KEY = "AIzaSyAegmDcTxAUUVqqdWdp_YxGaiBCJhAcmb8"

# --- Homepage ---
@app.route('/')
def index():
    return render_template('index.html')

# --- Load messages ---
@app.route('/load', methods=['GET'])
def load_messages():
    try:
        cursor = mysql.connection.cursor()
        # Create table if not exists
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_message TEXT NOT NULL,
                bot_reply TEXT NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("SELECT user_message, bot_reply, timestamp FROM messages ORDER BY id ASC")
        chats = cursor.fetchall()
        cursor.close()

        messages = [
            {'user': row[0], 'bot': row[1], 'time': row[2].strftime('%Y-%m-%d %H:%M:%S')}
            for row in chats
        ]
        return jsonify(messages)
    except Exception as e:
        return jsonify({'error': f"Database error: {str(e)}"}), 500

# --- Send message ---
@app.route('/send', methods=['POST'])
def send_message():
    user_message = request.json.get('message', '').strip()
    if not user_message:
        return jsonify({'error': 'Message cannot be empty.'}), 400

    gemini_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
    headers = {"Content-Type": "application/json"}
    payload = {"contents": [{"parts": [{"text": user_message}]}]}

    try:
        response = requests.post(gemini_url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        bot_reply = data['candidates'][0]['content']['parts'][0]['text']
    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP error occurred: {http_err}")
        return jsonify({'error': f"Gemini API HTTP error: {http_err}"}), 500
    except requests.exceptions.ConnectionError as conn_err:
        print(f"Connection error occurred: {conn_err}")
        return jsonify({'error': f"Gemini API connection error: {conn_err}"}), 500
    except requests.exceptions.Timeout:
        print(f"Request timed out")
        return jsonify({'error': "Gemini API request timed out"}), 500
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        return jsonify({'error': f"Unexpected error with Gemini API: {str(e)}"}), 500

    try:
        cursor = mysql.connection.cursor()
        cursor.execute(
            "INSERT INTO messages (user_message, bot_reply) VALUES (%s, %s)",
            (user_message, bot_reply)
        )
        mysql.connection.commit()
        cursor.close()
    except Exception as e:
        print(f"Database error: {str(e)}")
        return jsonify({'error': f"Database error: {str(e)}"}), 500

    return jsonify({'reply': bot_reply})

# --- Run Flask ---
if __name__ == '__main__':
    app.run(debug=True)