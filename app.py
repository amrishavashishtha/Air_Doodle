import os
import time
import cv2
import base64
import numpy as np
from flask import Flask, render_template, Response, request, jsonify, redirect, url_for
from werkzeug.utils import secure_filename
import air_doodle_processor

# Initialize Flask app
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/drawings'

# Create the upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/draw')
def draw():
    return render_template('draw.html')

@app.route('/gallery')
def gallery():
    drawings = []
    drawings_dir = app.config['UPLOAD_FOLDER']
    
    # Check if directory exists
    if not os.path.exists(drawings_dir):
        os.makedirs(drawings_dir, exist_ok=True)
        
    # Get all PNG files from the drawings directory
    for filename in os.listdir(drawings_dir):
        if filename.endswith('.png'):
            # Store both the display name and the full path for correct URL generation
            drawings.append({
                'filename': filename,
                'path': f"drawings/{filename}"  # Make sure this path is relative to static folder
            })
    
    # Sort drawings by filename (which includes timestamp) in reverse order to show newest first
    drawings.sort(key=lambda x: x['filename'], reverse=True)
    
    return render_template('gallery.html', drawings=drawings)

@app.route('/process_frame', methods=['POST'])
def process_frame():
    # Get frame data from the request
    if 'frame' not in request.json:
        return jsonify({'error': 'No frame data provided'}), 400
    
    frame_data = request.json['frame'].split(',')[1]
    imgdata = base64.b64decode(frame_data)
    
    # Convert to OpenCV format
    nparr = np.frombuffer(imgdata, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    # Process the frame with our AirDoodle logic
    result_img, canvas_img = air_doodle_processor.process_frame(img)
    
    # Convert back to base64 for sending to client
    _, buffer = cv2.imencode('.jpg', result_img)
    result_b64 = base64.b64encode(buffer).decode('utf-8')
    
    # Also encode canvas if needed
    _, canvas_buffer = cv2.imencode('.png', canvas_img)
    canvas_b64 = base64.b64encode(canvas_buffer).decode('utf-8')
    
    return jsonify({
        'processed_frame': f'data:image/jpeg;base64,{result_b64}',
        'canvas': f'data:image/png;base64,{canvas_b64}'
    })

@app.route('/save_drawing', methods=['POST'])
def save_drawing():
    if 'drawing' not in request.json:
        return jsonify({'error': 'No drawing data provided'}), 400
    
    drawing_data = request.json['drawing'].split(',')[1]
    imgdata = base64.b64decode(drawing_data)
    
    # Create filename with timestamp
    filename = f'AirDoodle_Drawing_{int(time.time())}.png'
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    
    # Save the drawing
    with open(filepath, 'wb') as f:
        f.write(imgdata)
    
    return jsonify({'success': True, 'filename': filename})

@app.route('/undo', methods=['POST'])
def undo():
    air_doodle_processor.undo()
    return jsonify({'status': 'success'})

@app.route('/redo', methods=['POST'])
def redo():
    air_doodle_processor.redo()
    return jsonify({'status': 'success'})

@app.route('/clear', methods=['POST'])
def clear():
    air_doodle_processor.clear_canvas()
    return jsonify({'status': 'success'})

if __name__ == '__main__':
    app.run(debug=True)
