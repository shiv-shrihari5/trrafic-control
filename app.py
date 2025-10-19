import os, sys, time, json, threading
import cv2
from flask import Flask, Response, jsonify, send_from_directory

app = Flask(__name__)

# ---------------- CONFIG ----------------
CAM_SOURCES = {
    "cam1": "cctv1.mp4",
    "cam2": "cctv2.mp4",
    "cam3": "cctv1.mp4",
    "cam4": "cctv2.mp4",
    "cam5": "cctv1.mp4"
}

cascade_path = os.path.join(os.path.dirname(__file__), "cars.xml")
if not os.path.exists(cascade_path):
    print("❌ cars.xml not found")
    sys.exit(1)

car_cascade = cv2.CascadeClassifier(cascade_path)
if car_cascade.empty():
    print("❌ Failed to load cars.xml")
    sys.exit(1)

# Store current data + hourly averages
traffic_data = {cam: {"car_count": 0, "traffic": "light"} for cam in CAM_SOURCES}
daily_stats = {cam: {"total": 0, "samples": 0, "avg": 0} for cam in CAM_SOURCES}

# ---------------- HELPERS ----------------
def traffic_level(count):
    if count < 10: return "light"
    elif count < 25: return "moderate"
    return "heavy"

# ---------------- CAMERA FEEDS ----------------
def generate_frames(cam_id, source):
    cap = cv2.VideoCapture(source)
    while True:
        ret, frame = cap.read()
        if not ret:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            continue

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        cars = car_cascade.detectMultiScale(gray, 1.1, 3)

        for (x, y, w, h) in cars:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        count = len(cars)
        traffic_data[cam_id] = {"car_count": count, "traffic": traffic_level(count)}

        # Update average
        daily_stats[cam_id]["total"] += count
        daily_stats[cam_id]["samples"] += 1
        daily_stats[cam_id]["avg"] = round(
            daily_stats[cam_id]["total"] / daily_stats[cam_id]["samples"], 2
        )

        _, buffer = cv2.imencode(".jpg", frame)
        frame_bytes = buffer.tobytes()
        yield (
            b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
        )
        time.sleep(0.1)

@app.route("/video/<cam_id>")
def video_feed(cam_id):
    return Response(
        generate_frames(cam_id, CAM_SOURCES[cam_id]),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )

@app.route("/traffic_data")
def get_data():
    return jsonify(traffic_data)

@app.route("/avg_data")
def get_avg():
    return jsonify(daily_stats)

# ---------------- WEB ROUTES ----------------
@app.route("/admin")
def admin_page():
    return send_from_directory("static", "admin.html")

@app.route("/public")
def public_page():
    return send_from_directory("static", "public.html")

# ---------------- MAIN ----------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
