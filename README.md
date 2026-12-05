# Hand Gesture Video Control — Side-by-Side Interface

This project allows users to control video playback using hand gestures in real time.

The application displays **the selected video on the left** and **the live webcam feed on the right** in a single desktop window. Hand landmarks, recognized gestures, and confidence scores are displayed on the camera feed, while VLC handles video playback and audio.

## Windows Setup

1. Install [VLC Media Player](https://www.videolan.org/vlc/) (64-bit VLC for 64-bit Python).
2. Open Command Prompt or Terminal in the project folder.
3. Install the required libraries:

   `python -m pip install -r requirements.txt`

4. Run the application:

   `python hand_gesture_video_control_clean.py`

5. Select any video from your computer using the file selection dialog.
6. The application will automatically play the selected video and open the webcam in a side-by-side interface.
7. Use hand gestures to control the video. Press `Esc` to exit.

**No specific video file or file name is required.**

## Hand Gestures and Actions

| Hand Gesture | Action |
| --- | --- |
| Open Palm | Pause video |
| Closed Fist | Play / Resume video |
| Thumbs Up | Increase volume by 10 percentage points |
| Thumbs Down | Decrease volume by 10 percentage points |
| Victory / Two Fingers | Forward 10 seconds |
| Pointing Up | Backward 10 seconds |

Hold a gesture steady for approximately six consecutive camera frames. To repeat the same gesture, lower your hand and perform it again.

## Technologies Used

- **MediaPipe:** Real-time hand landmark detection and gesture recognition.
- **OpenCV:** Webcam capture and image processing.
- **VLC:** Video playback and audio control.
- **Tkinter:** Graphical user interface and video file selection.
- **Pillow:** Displaying camera frames inside the interface.
