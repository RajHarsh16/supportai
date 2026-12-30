import os
import webbrowser
from threading import Timer
from app import app
from database.db import initialize_database


def open_browser():
    webbrowser.open("http://127.0.0.1:5001")


if __name__ == "__main__":
    initialize_database()
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        Timer(1.0, open_browser).start()
    app.run(host="127.0.0.1", port=5001, debug=True)
