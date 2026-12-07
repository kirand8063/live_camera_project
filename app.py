from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static")
)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "change-this-secret"
)

socketio = SocketIO(app, async_mode="threading")
    
