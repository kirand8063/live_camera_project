import os
import numpy as np
import time
import threading
from datetime import datetime
import cv2
from flask import Flask, Response, render_template, jsonify

app = Flask(__name__)

# Initialize webcam (0 is usually the built-in/default camera)
camera = cv2.VideoCapture(0)

# Load OpenCV's built-in Haar Cascade for face detection
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)
if face_cascade.empty():
    raise RuntimeError("Face cascade file could not be loaded")
# Shared state protected by a thread lock
lock = threading.Lock()
latest_frame = None
face_detection_enabled = False


def capture_frames():
    """Continuously captures frames from the webcam in a background thread."""
    global latest_frame
    while True:
        success, frame = camera.read()
        if not success:
            time.sleep(0.1)
            continue

        # Flip horizontally for a natural mirror view
        frame = cv2.flip(frame, 1)

        # Apply face detection if toggled on
        if face_detection_enabled:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=5, minSize=(40, 40)
            )
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(
                    frame,
                    "Face",
                    (x, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2,
                )

        # Add live timestamp overlay
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(
            frame,
            timestamp,
            (10, frame.shape[0] - 15),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2,
        )

        with lock:
            latest_frame = frame.copy()

        time.sleep(0.01)


def generate_stream():
    """Encodes the latest frame as JPEG and yields it as an MJPEG stream."""
    while True:
        with lock:
            if latest_frame is None:
                continue
            ret, buffer = cv2.imencode(".jpg", latest_frame)
            if not ret:
                continue
            frame_bytes = buffer.tobytes()

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
        )
        time.sleep(0.03)  # ~30 FPS cap


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/video_feed")
def video_feed():
    return Response(
        generate_stream(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


@app.route("/toggle_face", methods=["POST"])
def toggle_face():
    global face_detection_enabled
    face_detection_enabled = not face_detection_enabled
    return jsonify({"face_detection": face_detection_enabled})


@app.route("/snapshot", methods=["POST"])
def snapshot():
    with lock:
        if latest_frame is None:
            return jsonify({"status": "error", "message": "Camera not ready"}), 500
        frame_to_save = latest_frame.copy()

    os.makedirs("snapshots", exist_ok=True)
    filename = f"snapshots/snap_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    cv2.imwrite(filename, frame_to_save)
    return jsonify({"status": "success", "file": filename})


if __name__ == "__main__":
    # Start the background camera thread
    t = threading.Thread(target=capture_frames, daemon=True)
    t.start()

    try:
        # use_reloader=False prevents Flask from opening the camera twice
        app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
    finally:
        camera.release()
    
