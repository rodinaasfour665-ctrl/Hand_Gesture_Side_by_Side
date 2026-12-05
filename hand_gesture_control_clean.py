import sys
import time
import urllib.request
import tkinter as tk
from tkinter import filedialog
from pathlib import Path

import cv2
import mediapipe as mp
import vlc
from PIL import Image, ImageTk

vision = mp.tasks.vision
MODEL = Path(__file__).with_name('gesture_recognizer.task')
MODEL_URL = ('https://storage.googleapis.com/mediapipe-models/gesture_recognizer/'
             'gesture_recognizer/float16/1/gesture_recognizer.task')
ACTIONS = {
    'Open_Palm': 'Pause', 'Closed_Fist': 'Play',
    'Thumb_Up': 'Volume +10', 'Thumb_Down': 'Volume -10',
    'Victory': 'Forward 10s', 'Pointing_Up': 'Back 10s',
}


def create_recognizer():
    if not MODEL.exists() or MODEL.stat().st_size == 0:
        temp = MODEL.with_suffix('.download')
        urllib.request.urlretrieve(MODEL_URL, temp)
        temp.replace(MODEL)
    return vision.GestureRecognizer.create_from_options(vision.GestureRecognizerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL)),
        running_mode=vision.RunningMode.VIDEO, num_hands=1,
        min_hand_detection_confidence=0.6, min_hand_presence_confidence=0.6))


def draw_landmarks(frame, landmarks):
    h, w = frame.shape[:2]
    points = [(int(p.x * w), int(p.y * h)) for p in landmarks]
    for c in vision.HandLandmarksConnections.HAND_CONNECTIONS:
        cv2.line(frame, points[c.start], points[c.end], (25, 200, 90), 2)
    for p in points:
        cv2.circle(frame, p, 3, (255, 255, 255), -1)


def perform_action(player, gesture):
    if gesture == 'Open_Palm':
        player.set_pause(1)
    elif gesture == 'Closed_Fist':
        if not player.is_playing():
            player.play()
    elif gesture in ('Thumb_Up', 'Thumb_Down'):
        volume = player.audio_get_volume()
        if volume < 0:
            return 'Volume unavailable'
        change = 10 if gesture == 'Thumb_Up' else -10
        player.audio_set_volume(max(0, min(100, volume + change)))
    elif gesture in ('Victory', 'Pointing_Up'):
        position = player.get_time()
        if position < 0 or not player.is_seekable():
            return 'Seeking unavailable'
        change = 10000 if gesture == 'Victory' else -10000
        target = max(0, position + change)
        duration = player.get_length()
        player.set_time(min(target, duration) if duration > 0 else target)
    return ACTIONS[gesture]


def main():
    root = tk.Tk()
    root.withdraw()
    video = sys.argv[1] if len(sys.argv) > 1 else filedialog.askopenfilename(
        title='Choose a video', filetypes=[('Video files', '*.mp4 *.avi *.mkv *.mov *.webm'), ('All files', '*')])
    if not video:
        root.destroy()
        return
    if not Path(video).is_file():
        root.destroy()
        raise FileNotFoundError(video)

    root.title('Hand Gesture Video Controller')
    root.geometry('1200x700')
    root.configure(bg='#131824')
    panels = tk.Frame(root, bg='#131824')
    panels.pack(fill='both', expand=True, padx=10, pady=10)
    for col, title in enumerate(('VIDEO PLAYER', 'LIVE CAMERA')):
        panels.columnconfigure(col, weight=1, uniform='panel')
        tk.Label(panels, text=title, bg='#131824', fg='white').grid(row=0, column=col)
    panels.rowconfigure(1, weight=1)
    video_panel = tk.Frame(panels, bg='black')
    video_panel.grid(row=1, column=0, sticky='nsew', padx=4)
    camera_panel = tk.Frame(panels, bg='black')
    camera_panel.grid(row=1, column=1, sticky='nsew', padx=4)
    camera_label = tk.Label(camera_panel, bg='black')
    camera_label.place(relx=0.5, rely=0.5, anchor='center')
    action_label = tk.Label(root, text='Show a hand gesture', fg='white', bg='#131824', font=('Arial', 14))
    action_label.pack()
    status_label = tk.Label(root, bg='#131824', fg='white')
    status_label.pack()
    tk.Label(root, text=' | '.join(f'{g.replace("_", " ")}: {a}' for g, a in ACTIONS.items()),
             bg='#131824', fg='white', wraplength=1100).pack(pady=8)
    root.deiconify()
    root.update_idletasks()

    camera = recognizer = instance = player = media = None
    try:
        recognizer = create_recognizer()
        camera = cv2.VideoCapture(0, cv2.CAP_DSHOW) if sys.platform == 'win32' else cv2.VideoCapture(0)
        if not camera.isOpened():
            raise RuntimeError('Cannot open webcam')
        instance = vlc.Instance('--no-video-title-show')
        player = instance.media_player_new()
        if sys.platform == 'win32':
            player.set_hwnd(video_panel.winfo_id())
        elif sys.platform == 'darwin':
            player.set_nsobject(video_panel.winfo_id())
        else:
            player.set_xwindow(video_panel.winfo_id())
        media = instance.media_new(str(Path(video).resolve()))
        player.set_media(media)
        player.play()
        player.audio_set_volume(50)

        candidate = last_gesture = None
        frames, last_action, timestamp = 0, 0.0, -1

        def update_frame():
            nonlocal candidate, last_gesture, frames, last_action, timestamp
            ok, frame = camera.read()
            if not ok:
                action_label.config(text='Camera frame unavailable')
                root.after(250, update_frame)
                return
            frame = cv2.flip(frame, 1)
            image = mp.Image(image_format=mp.ImageFormat.SRGB,
                             data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            timestamp = max(timestamp + 1, time.monotonic_ns() // 1_000_000)
            result = recognizer.recognize_for_video(image, timestamp)
            if result.hand_landmarks:
                draw_landmarks(frame, result.hand_landmarks[0])
            top = result.gestures[0][0] if result.gestures and result.gestures[0] else None
            gesture, confidence = (top.category_name, top.score) if top else ('None', 0.0)

            # Require six stable, confident frames and a cooldown between actions.
            if gesture not in ACTIONS or confidence < 0.65:
                candidate = last_gesture = None
                frames = 0
            else:
                frames = frames + 1 if gesture == candidate else 1
                candidate = gesture
                if frames >= 6 and gesture != last_gesture and time.monotonic() - last_action >= 0.8:
                    action_label.config(text=f'{gesture}: {perform_action(player, gesture)}')
                    last_gesture, last_action = gesture, time.monotonic()

            cv2.putText(frame, f'{gesture} ({confidence:.0%})', (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            h, w = frame.shape[:2]
            scale = min(max(1, camera_panel.winfo_width()) / w,
                        max(1, camera_panel.winfo_height()) / h)
            frame = cv2.resize(frame, (max(1, int(w * scale)), max(1, int(h * scale))))
            picture = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
            camera_label.config(image=picture)
            camera_label.image = picture
            position = max(0, player.get_time()) // 1000
            duration = max(0, player.get_length()) // 1000
            status = 'Playing' if player.is_playing() else 'Paused / stopped'
            status_label.config(text=f'{status} | {position // 60:02d}:{position % 60:02d} / '
                                     f'{duration // 60:02d}:{duration % 60:02d} | Volume: {max(0, player.audio_get_volume())}%')
            root.after(30, update_frame)

        root.protocol('WM_DELETE_WINDOW', root.quit)
        root.bind('<Escape>', lambda event: root.quit())
        root.after(100, update_frame)
        root.mainloop()
    finally:
        if camera is not None:
            camera.release()
        if recognizer is not None:
            recognizer.close()
        if player is not None:
            player.stop()
            player.release()
        if media is not None:
            media.release()
        if instance is not None:
            instance.release()
        root.destroy()


if __name__ == '__main__':
    main()
