
import tkinter as tk
from tkinter import messagebox
from pathlib import Path
import cv2
import pygame
import imageio_ffmpeg
import subprocess
import tempfile
import os
import sys
import time

# ============================================================
# BAD APPLE - ASCII TEXT ANIMATION WITH AUDIO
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

audio_path = None
audio_ready = False

# ============================================================
# CREATE OUTPUT FILE
# ============================================================

if not TEXT_PATH.exists():
    TEXT_PATH.write_text("", encoding="utf-8")

# ============================================================
# GUI
# ============================================================

root = tk.Tk()

root.title("Bad Apple ASCII")
root.geometry("440x280")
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
# AUDIO EXTRACTION
# ============================================================

def extract_audio():

    global audio_path
    global audio_ready

    status_label.config(
        text="Extracting audio..."
    )

    root.update_idletasks()

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    temporary_file = tempfile.NamedTemporaryFile(
        suffix=".wav",
        delete=False
    )

    audio_path = temporary_file.name
    temporary_file.close()

    command = [
        ffmpeg,
        "-y",
        "-i", str(VIDEO_PATH),
        "-vn",
        "-ac", "2",
        "-ar", "44100",
        "-f", "wav",
        audio_path
    ]

    subprocess.run(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True
    )

    pygame.mixer.init()

    pygame.mixer.music.load(
        audio_path
    )

    audio_ready = True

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
                brightness
                / 255
                * (ramp_length - 1)
            )

            index = max(
                0,
                min(
                    index,
                    ramp_length - 1
                )
            )

            line.append(
                CHARACTERS[index]
            )

        result.append(
            "".join(line)
        )

    return "\n".join(result)

# ============================================================
# WRITE FRAME TO BADAPPLE.TXT
# ============================================================

def write_text_frame(text):

    # "w" erases the previous frame.
    # The new ASCII frame is written directly into BadApple.txt.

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

    if stopped:
        return

    stopped = True
    running = False
    paused = False

    # Stop audio
    if audio_ready:

        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass

    # Release video
    if video is not None:

        video.release()
        video = None

    # Remove temporary audio file
    if audio_path and os.path.exists(audio_path):

        try:
            os.remove(audio_path)
        except OSError:
            pass

    status_label.config(
        text="Stopped"
    )

    root.after(
        300,
        root.destroy
    )

# ============================================================
# PAUSE / RESUME
# ============================================================

def toggle_pause():

    global paused

    if not running:
        return

    paused = not paused

    if paused:

        pause_button.config(
            text="Resume"
        )

        status_label.config(
            text="Paused"
        )

        if audio_ready:
            pygame.mixer.music.pause()

    else:

        pause_button.config(
            text="Pause"
        )

        status_label.config(
            text="Playing"
        )

        if audio_ready:
            pygame.mixer.music.unpause()

# ============================================================
# COUNTDOWN
# ============================================================

def countdown_tick():

    global countdown_remaining

    if stopped:
        return

    if paused:

        root.after(
            100,
            countdown_tick
        )

        return

    if countdown_remaining > 0:

        status_label.config(
            text=f"Starting in {countdown_remaining}..."
        )

        countdown_remaining -= 1

        root.after(
            1000,
            countdown_tick
        )

    else:

        status_label.config(
            text="Playing audio and ASCII"
        )

        # Start audio at the beginning
        if audio_ready:
            pygame.mixer.music.play()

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
    global audio_ready

    if running:
        return

    if not VIDEO_PATH.exists():

        messagebox.showerror(
            "Missing video",
            "BadApple.mp4 was not found beside the app."
        )

        return

    # Open video
    video = cv2.VideoCapture(
        str(VIDEO_PATH)
    )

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

    run_button.config(
        state="disabled"
    )

    pause_button.config(
        state="normal",
        text="Pause"
    )

    stop_button.config(
        state="normal"
    )

    # Open the actual text document
    try:

        os.startfile(
            str(TEXT_PATH)
        )

    except Exception as error:

        messagebox.showwarning(
            "Text file",
            f"Could not open BadApple.txt:\n{error}"
        )

    # Extract and load audio
    try:

        extract_audio()

    except Exception as error:

        audio_ready = False

        messagebox.showwarning(
            "Audio error",
            "Could not extract audio from the video.\n\n"
            f"{error}\n\n"
            "The ASCII animation will still run."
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

        root.after(
            50,
            play_frame
        )

        return

    if video is None:
        return

    frame_start = time.perf_counter()

    success, frame = video.read()

    # Loop video at the end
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

        ascii_frame = frame_to_ascii(
            gray
        )

        try:

            # Erase and write the current frame
            write_text_frame(
                ascii_frame
            )

        except OSError as error:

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

    # Target 30 FPS
    elapsed = (
        time.perf_counter()
        - frame_start
    )

    remaining = (
        FRAME_INTERVAL
        - elapsed
    )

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

button_frame.pack(
    pady=15
)

run_button = tk.Button(
    button_frame,
    text="Run",
    command=start_animation,
    width=10,
    bg="#007acc",
    fg="white",
    font=("Segoe UI", 10, "bold")
)

run_button.pack(
    side="left",
    padx=5
)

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

pause_button.pack(
    side="left",
    padx=5
)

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

stop_button.pack(
    side="left",
    padx=5
)

# ============================================================
# CLOSE APPLICATION
# ============================================================

root.protocol(
    "WM_DELETE_WINDOW",
    stop_animation
)

# ============================================================
# RUN APPLICATION
# ============================================================

root.mainloop()
