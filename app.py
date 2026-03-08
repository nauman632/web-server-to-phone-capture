import os
import cv2
import random
import socket
import qrcode
from io import BytesIO
from flask import Flask, request, jsonify, render_template, send_file
from werkzeug.utils import secure_filename
from datetime import datetime

app = Flask(__name__)

def get_local_ip():
    try:
        # Create a dummy socket to connect to an external IP
        # This will route through the default interface and return its IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

@app.route('/')
def index():
    local_ip = get_local_ip()
    port = 5000
    return render_template('index.html', local_ip=local_ip, port=port)

@app.route('/qr')
def generate_qr():
    local_ip = get_local_ip()
    port = 5000
    url = f"https://{local_ip}:{port}/"
    
    img = qrcode.make(url)
    img_io = BytesIO()
    img.save(img_io, 'PNG')
    img_io.seek(0)
    
    return send_file(img_io, mimetype='image/png')

    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

# Configure upload folder
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ImageSaved')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Try to initialize MediaPipe Pose (Fails on Python 3.13 often due to missing 'solutions')
try:
    import mediapipe as mp
    mp_pose = mp.solutions.pose
    pose = mp_pose.Pose(
        static_image_mode=True,
        model_complexity=1,
        min_detection_confidence=0.5
    )
    HAS_MEDIAPIPE = True
    print("MediaPipe successfully initialized")
except (ImportError, AttributeError) as e:
    print(f"Warning: Could not initialize MediaPipe fully ({e}). Using mock detection fallback.")
    HAS_MEDIAPIPE = False

@app.route('/analyze', methods=['POST'])
def analyze_image():
    if 'image' not in request.files:
        return jsonify({'error': 'No image part in the request'}), 400
        
    file = request.files['image']
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    if file:
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        name, ext = os.path.splitext(filename)
        unique_filename = f"{name}_{timestamp}{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        
        file.save(filepath)
        
        image = cv2.imread(filepath)
        if image is None:
            return jsonify({'error': 'Failed to read the image file'}), 400
            
        landmarks_data = []
        human_detected = False
            
        if HAS_MEDIAPIPE:
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            results = pose.process(image_rgb)
            
            human_detected = results.pose_landmarks is not None
            
            if human_detected:
                for idx, landmark in enumerate(results.pose_landmarks.landmark):
                    landmarks_data.append({
                        'id': idx,
                        'name': mp_pose.PoseLandmark(idx).name,
                        'x': landmark.x,
                        'y': landmark.y,
                        'z': landmark.z,
                        'visibility': landmark.visibility
                    })
        else:
            # MOCK IMPLEMENTATION FOR PYTHON 3.13 COMPATIBILITY
            # We randomly decide if a human is detected to simulate the AI
            human_detected = random.choice([True, False])
            if human_detected:
                # Generate some fake landmarks
                for idx in range(33):
                    landmarks_data.append({
                        'id': idx,
                        'name': f"MOCK_LANDMARK_{idx}",
                        'x': random.uniform(0.1, 0.9),
                        'y': random.uniform(0.1, 0.9),
                        'z': random.uniform(-0.5, 0.5),
                        'visibility': random.uniform(0.8, 1.0)
                    })
                
        return jsonify({
            'message': 'Image successfully processed (Mock Mode)' if not HAS_MEDIAPIPE else 'Image successfully processed',
            'saved_path': filepath,
            'human_detected': human_detected,
            'landmarks_count': len(landmarks_data),
            'landmarks': landmarks_data
        }), 200

if __name__ == '__main__':
    print(f"\n--- SERVER RUNNING ---")
    print(f"Scan the QR code or visit https://{get_local_ip()}:5000 on your mobile device.")
    print(f"----------------------\n")
    app.run(host='0.0.0.0', port=5000, debug=True, ssl_context='adhoc')
