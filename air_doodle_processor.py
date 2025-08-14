import cv2
import mediapipe as mp
import numpy as np
import os
import math

mp_drawing = mp.solutions.drawing_utils
mp_hands = mp.solutions.hands

# Global variables
width = 1280
height = 720
imgCanvas = np.zeros((height, width, 3), np.uint8)
drawColor = (0, 0, 255)
thickness = 20
tipIds = [4, 8, 12, 16, 20]
xp, yp = 0, 0
undoStack = []
redoStack = []

# Load header images
folderPath = 'Header'
if not os.path.exists(folderPath):
    raise FileNotFoundError(f"Header folder not found at {folderPath}")

overlayList = []
myList = os.listdir(folderPath)
for imPath in myList:
    image = cv2.imread(f'{folderPath}/{imPath}')
    if image is None:
        print(f"Warning: Unable to load image {imPath}")
        continue
    overlayList.append(image)

if not overlayList:
    raise ValueError("No valid header images loaded")

header = overlayList[0]

# Initialize hands detector
hands = mp_hands.Hands(min_detection_confidence=0.85, min_tracking_confidence=0.5, max_num_hands=1)

def process_frame(image):
    global imgCanvas, drawColor, thickness, xp, yp, header, undoStack, redoStack
    
    # Flip the image horizontally and convert BGR to RGB
    image = cv2.cvtColor(cv2.flip(image, 1), cv2.COLOR_BGR2RGB)
    image.flags.writeable = False
    results = hands.process(image)
    
    # Convert back to BGR for display
    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            # Draw skeleton points on the hand
            mp_drawing.draw_landmarks(image, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            
            # Getting all hand points coordinates
            points = []
            for lm in hand_landmarks.landmark:
                points.append([int(lm.x * width), int(lm.y * height)])
            
            # Process hand gestures
            if len(points) != 0:
                x1, y1 = points[8]  # Index finger
                x2, y2 = points[12]  # Middle finger
                x3, y3 = points[4]  # Thumb
                x4, y4 = points[20]  # Pinky
                
                # Check which fingers are up
                fingers = []
                # Checking the thumb
                if points[tipIds[0]][0] < points[tipIds[0] - 1][0]:
                    fingers.append(1)
                else:
                    fingers.append(0)
                
                # The rest of the fingers
                for id in range(1, 5):
                    if points[tipIds[id]][1] < points[tipIds[id] - 2][1]:
                        fingers.append(1)
                    else:
                        fingers.append(0)
                
                # Selection Mode - Two fingers are up
                nonSel = [0, 3, 4]
                if (fingers[1] and fingers[2]) and all(fingers[i] == 0 for i in nonSel):
                    xp, yp = x1, y1
                    
                    # Selecting colors
                    if y1 < 125:
                        if 170 < x1 < 295:
                            header = overlayList[0]
                            drawColor = (0, 0, 255)
                        elif 436 < x1 < 561:
                            header = overlayList[1]
                            drawColor = (255, 0, 0)
                        elif 700 < x1 < 825:
                            header = overlayList[2]
                            drawColor = (0, 255, 0)
                        elif 980 < x1 < 1105:
                            header = overlayList[3]
                            drawColor = (0, 0, 0)
                    
                    cv2.rectangle(image, (x1 - 10, y1 - 15), (x2 + 10, y2 + 23), drawColor, cv2.FILLED)
                
                # Stand by Mode
                nonStand = [0, 2, 3]
                if (fingers[1] and fingers[4]) and all(fingers[i] == 0 for i in nonStand):
                    cv2.line(image, (xp, yp), (x4, y4), drawColor, 5)
                    xp, yp = x1, y1
                
                # Draw Mode
                nonDraw = [0, 2, 3, 4]
                if fingers[1] and all(fingers[i] == 0 for i in nonDraw):
                    # Save for undo
                    undoStack.append(imgCanvas.copy())
                    redoStack.clear()
                    
                    cv2.circle(image, (x1, y1), int(thickness / 2), drawColor, cv2.FILLED)
                    if xp == 0 and yp == 0:
                        xp, yp = x1, y1
                    cv2.line(imgCanvas, (xp, yp), (x1, y1), drawColor, thickness)
                    xp, yp = x1, y1
                
                # Clear canvas
                if all(fingers[i] == 0 for i in range(0, 5)):
                    imgCanvas = np.zeros((height, width, 3), np.uint8)
                    xp, yp = x1, y1
                
                # Adjust thickness
                selecting = [1, 1, 0, 0, 0]
                setting = [1, 1, 0, 0, 1]
                if all(fingers[i] == j for i, j in zip(range(0, 5), selecting)) or all(
                    fingers[i] == j for i, j in zip(range(0, 5), setting)
                ):
                    r = int(math.sqrt((x1 - x3) ** 2 + (y1 - y3) ** 2) / 3)
                    x0, y0 = (x1 + x3) / 2, (y1 + y3) / 2
                    v1, v2 = x1 - x3, y1 - y3
                    v1, v2 = -v2, v1
                    
                    mod_v = math.sqrt(v1**2 + v2**2)
                    v1, v2 = v1 / mod_v, v2 / mod_v
                    
                    c = 3 + r
                    x0, y0 = int(x0 - v1 * c), int(y0 - v2 * c)
                    cv2.circle(image, (x0, y0), int(r / 2), drawColor, -1)
                    
                    if fingers[4]:
                        thickness = r
                        cv2.putText(image, 'Size Set!', (x4 - 25, y4 - 8), cv2.FONT_HERSHEY_TRIPLEX, 0.8, (0, 0, 0), 1)
                    
                    xp, yp = x1, y1
    
    # Setting the header in the video
    image[0:125, 0:width] = header
    
    # Combining canvas with camera feed
    imgGray = cv2.cvtColor(imgCanvas, cv2.COLOR_BGR2GRAY)
    _, imgInv = cv2.threshold(imgGray, 5, 255, cv2.THRESH_BINARY_INV)
    imgInv = cv2.cvtColor(imgInv, cv2.COLOR_GRAY2BGR)
    img = cv2.bitwise_and(image, imgInv)
    img = cv2.bitwise_or(img, imgCanvas)
    
    return img, imgCanvas

def undo():
    global imgCanvas, undoStack, redoStack
    if undoStack:
        redoStack.append(imgCanvas.copy())
        imgCanvas = undoStack.pop()

def redo():
    global imgCanvas, undoStack, redoStack
    if redoStack:
        undoStack.append(imgCanvas.copy())
        imgCanvas = redoStack.pop()

def clear_canvas():
    global imgCanvas, undoStack, redoStack
    undoStack.append(imgCanvas.copy())
    redoStack.clear()
    imgCanvas = np.zeros((height, width, 3), np.uint8)
