
import tkinter as tk
from tkinter import messagebox
from pathlib import Path
import cv2
import os
import sys
import time

# ============================================================
# BAD APPLE - ASCII TEXT ANIMATION
# ============================================================

FPS = 30
FRAME_INTERVAL = 1.0 / FPS

COUNTDOWN = 5
ASCII_WIDTH = 110
CHAR_ASPECT = 0.55

# Dark -> bright
CHARACTERS = " .,:;irsXA253hMHGS#9B&@"

# ============================================================
# APPLICATION PATHS
# ============================================================

if getattr(sys, "frozen", False):
    APP_FOLDER = Path(sys.executable).parent
else:
    APP_FOLDER = Path(__file__).resolve().parent

VIDEO_PATH = APP_FOLDER / "BadApple.mp4"
TEXT_PATH = APP_FOLDER / "BadApple.txt"

# ============================================================
# STATE
# ============================================================

video = None

running = False
paused = False
stopped = False

frame_number = 0
countdown_remaining = COUNTDOWN

# ============================================================
# CREATE TEXT FILE
# ============================================================

if not TEXT_PATH.exists():
    TEXT_PATH.write_text("", encoding="utf-8")

# ============================================================
# GUI
# ============================================================

root = tk.Tk()
root.title("Bad Apple ASCII")
root.geometry("420x260")
root.resizable(False, False)
root.configure(bg="#171717")

title = tk.Label(
    root,
    text="BAD APPLE",
    font=("Segoe UI", 20, "bold"),
    fg="white",
    bg="#171717"
)
title.pack(pady=15)

status_label = tk.Label(
    root,
    text="Ready",
    font=("Segoe UI", 10),
    fg="#00ff99",
    bg="#171717"
)
status_label.pack(pady=5)

frame_label = tk.Label(
    root,
    text="Frame: 0",
    font=("Consolas", 10),
    fg="white",
    bg="#171717"
)
frame_label.pack(pady=5)

# ============================================================
# ASCII CONVERSION
# ============================================================

def frame_to_ascii(frame):

    height, width = frame.shape

    rows = int(
        ASCII_WIDTH
        * height
        / width
        * CHAR_ASPECT
    )

    rows = max(1, rows)

    resized = cv2.resize(
        frame,
        (ASCII_WIDTH, rows),
        interpolation=cv2.INTER_AREA
    )

    result = []
    ramp_length = len(CHARACTERS)

    for row in resized:

        line = []

        for pixel in row:

            brightness = int(pixel)

            index = int(
                brightness / 255 * (ramp_length - 1)
            )

            line.append(CHARACTERS[index])

        result.append("".join(line))

    return "\n".join(result)

# ============================================================
# WRITE FRAME TO BADAPPLE.TXT
# ============================================================

def write_text_frame(text):

    # Open with "w" to erase the previous frame.
    # Then write the new frame directly into the file.

    with open(
        TEXT_PATH,
        "w",
        encoding="utf-8",
        newline=""
    ) as file:

        file.write(text)
        file.flush()

# ============================================================
# STOP
# ============================================================

def stop_animation():

    global stopped
    global running
    global paused
    global video

    stopped = True
    running = False
    paused = False

    if video is not None:
        video.release()
        video = None

    status_label.config(text="Stopped")

    root.after(300, root.destroy)

# ============================================================
# PAUSE / RESUME
# ============================================================

def toggle_pause():

    global paused

    if not running:
        return

    paused = not paused

    if paused:
        pause_button.config(text="Resume")
        status_label.config(text="Paused")
    else:
        pause_button.config(text="Pause")
        status_label.config(text="Playing")

# ============================================================
# COUNTDOWN
# ============================================================

def countdown_tick():

    global countdown_remaining

    if stopped:
        return

    if paused:
        root.after(100, countdown_tick)
        return

    if countdown_remaining > 0:

        status_label.config(
            text=f"Starting in {countdown_remaining}..."
        )

        countdown_remaining -= 1

        root.after(1000, countdown_tick)

    else:

        status_label.config(
            text="Writing frames to BadApple.txt"
        )

        play_frame()

# ============================================================
# RUN
# ============================================================

def start_animation():

    global video
    global running
    global paused
    global stopped
    global frame_number
    global countdown_remaining

    if running:
        return

    if not VIDEO_PATH.exists():

        messagebox.showerror(
            "Missing video",
            "BadApple.mp4 was not found in the app folder."
        )

        return

    video = cv2.VideoCapture(str(VIDEO_PATH))

    if not video.isOpened():

        messagebox.showerror(
            "Video error",
            "Could not open BadApple.mp4."
        )

        video.release()
        video = None

        return

    running = True
    paused = False
    stopped = False

    frame_number = 0
    countdown_remaining = COUNTDOWN

    run_button.config(state="disabled")
    pause_button.config(state="normal")
    stop_button.config(state="normal")

    pause_button.config(text="Pause")

    # Open the real output text file
    try:
        os.startfile(str(TEXT_PATH))
    except Exception as error:
        messagebox.showwarning(
            "Open text file",
            f"Could not open BadApple.txt:\n{error}"
        )

    countdown_tick()

# ============================================================
# PLAY VIDEO FRAME
# ============================================================

def play_frame():

    global frame_number

    if stopped:
        return

    if paused:
        root.after(50, play_frame)
        return

    if video is None:
        return

    frame_start = time.perf_counter()

    success, frame = video.read()

    # Loop video
    if not success:

        video.set(
            cv2.CAP_PROP_POS_FRAMES,
            0
        )

        success, frame = video.read()

    if success:

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        ascii_frame = frame_to_ascii(gray)

        try:

            # Erase previous frame and write current frame
            write_text_frame(ascii_frame)

        except OSError as error:

            status_label.config(
                text="Could not write BadApple.txt"
            )

            messagebox.showerror(
                "Text file error",
                str(error)
            )

            stop_animation()
            return

        frame_number += 1

        frame_label.config(
            text=f"Frame: {frame_number}"
        )

    # Maintain 30 FPS target
    elapsed = time.perf_counter() - frame_start

    remaining = FRAME_INTERVAL - elapsed

    delay_ms = max(
        1,
        int(remaining * 1000)
    )

    root.after(
        delay_ms,
        play_frame
    )

# ============================================================
# BUTTONS
# ============================================================

button_frame = tk.Frame(
    root,
    bg="#171717"
)
button_frame.pack(pady=15)

run_button = tk.Button(
    button_frame,
    text="Run",
    command=start_animation,
    width=10,
    bg="#007acc",
    fg="white",
    font=("Segoe UI", 10, "bold")
)
run_button.pack(side="left", padx=5)

pause_button = tk.Button(
    button_frame,
    text="Pause",
    command=toggle_pause,
    width=10,
    bg="#555555",
    fg="white",
    font=("Segoe UI", 10, "bold"),
    state="disabled"
)
pause_button.pack(side="left", padx=5)

stop_button = tk.Button(
    button_frame,
    text="Stop",
    command=stop_animation,
    width=10,
    bg="#a00000",
    fg="white",
    font=("Segoe UI", 10, "bold"),
    state="disabled"
)
stop_button.pack(side="left", padx=5)

# ============================================================
# CLOSE APP
# ============================================================

root.protocol(
    "WM_DELETE_WINDOW",
    stop_animation
)

root.mainloop()
