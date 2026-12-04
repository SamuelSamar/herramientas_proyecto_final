import os
from flask import Flask
from config.settings import SECRET_KEY
from database.database import create_tables
from routes.chat_routes import chat_bp

def create_app():
    app = Flask(__name__)
    app.secret_key = SECRET_KEY

    os.makedirs("database", exist_ok=True)
    os.makedirs("static/audio", exist_ok=True)

    create_tables()
    app.register_blueprint(chat_bp)

    return app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True, port=5000)