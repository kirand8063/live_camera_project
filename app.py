from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit
import os

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-secret")

socketio = SocketIO(app, async_mode="threading")

ACCESS_CODE = os.environ.get("CAMERA_ACCESS_CODE")

camera_sid = None
viewer_sid = None
roles = {}


@app.route("/index")
def home():
    return render_template("index.html")


@app.route("/viewer")
def viewer():
    return render_template("viewer.html")


@socketio.on("connect")
def connect(auth=None):
    global camera_sid, viewer_sid

    auth = auth or {}

    if not ACCESS_CODE or auth.get("code") != ACCESS_CODE:
        return False

    role = auth.get("role")

    if role == "camera":
        if camera_sid:
            return False
        camera_sid = request.sid

    elif role == "viewer":
        if viewer_sid:
            return False
        viewer_sid = request.sid

    else:
        return False

    roles[request.sid] = role
    print(role, "connected")

    if role == "camera" and viewer_sid:
        emit("viewer_ready", to=camera_sid)

    if role == "viewer" and camera_sid:
        emit("viewer_ready", to=camera_sid)


@socketio.on("offer")
def offer(data):
    if roles.get(request.sid) == "camera" and viewer_sid:
        emit("offer", data, to=viewer_sid)


@socketio.on("answer")
def answer(data):
    if roles.get(request.sid) == "viewer" and camera_sid:
        emit("answer", data, to=camera_sid)


@socketio.on("ice")
def ice(data):
    role = roles.get(request.sid)

    if role == "camera" and viewer_sid:
        emit("ice", data, to=viewer_sid)

    elif role == "viewer" and camera_sid:
        emit("ice", data, to=camera_sid)


@socketio.on("stop_camera")
def stop_camera():
    if roles.get(request.sid) == "camera" and viewer_sid:
        emit("camera_stopped", to=viewer_sid)


@socketio.on("disconnect")
def disconnect():
    global camera_sid, viewer_sid

    sid = request.sid
    role = roles.pop(sid, None)

    if role == "camera":
        camera_sid = None
        if viewer_sid:
            emit("camera_stopped", to=viewer_sid)

    elif role == "viewer":
        viewer_sid = None

    print(role, "disconnected")


if __name__ == "__main__":
    if not ACCESS_CODE:
        raise RuntimeError("Set CAMERA_ACCESS_CODE first")
    import os
    port = int(os.environ.get("PORT" , 5000))

    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=False
    )
