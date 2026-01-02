# app.py
from flask import Flask
from flask_cors import CORS
from api import api

app = Flask(__name__)
# Enable CORS for all routes and origins
CORS(app)

app.register_blueprint(api)

@app.route("/")
def health():
    return {"status": "API is running"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
