import os
import cv2
import numpy as np

from flask import (
    Flask, render_template, request,
    Response, jsonify
)
from io import BytesIO

app = Flask(__name__)

# Load OpenCV face detection model
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_frontalface_default.xml"
)

if face_cascade.empty():
    raise RuntimeError("Face detection model could not be loaded")


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/process_frame", methods=["POST"])
def process_frame():

    try:
        if "frame" not in request.files:
            return jsonify({"error": "No frame received"}), 400

        file = request.files["frame"]

        # Read uploaded image
        image_bytes = file.read()

        image_array = np.frombuffer(
            image_bytes, dtype=np.uint8
        )

        frame = cv2.imdecode(
            image_array, cv2.IMREAD_COLOR
        )

        if frame is None:
            return jsonify({"error": "Invalid image"}), 400

        # Convert image to grayscale
        gray = cv2.cvtColor(
            frame, cv2.COLOR_BGR2GRAY
        )

        # Detect faces
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )

        # Draw rectangles around faces
        for (x, y, w, h) in faces:

            cv2.rectangle(
                frame,
                (x, y),
                (x + w, y + h),
                (0, 255, 0),
                2
            )

            cv2.putText(
                frame,
                "Face Detected",
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

        # Add face count
        cv2.putText(
            frame,
            f"Faces: {len(faces)}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 255),
            2
        )

        # Encode processed image
        success, encoded_image = cv2.imencode(
            ".jpg", frame
        )

        if not success:
            return jsonify({"error": "Image encoding failed"}), 500

        return Response(
            encoded_image.tobytes(),
            mimetype="image/jpeg"
        )

    except Exception as error:
        app.logger.exception("Frame processing failed")
        return jsonify({"error": str(error)}), 500


@app.route("/health")
def health():
    return jsonify({
        "status": "online",
        "message": "Live Camera App is running"
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )
    
