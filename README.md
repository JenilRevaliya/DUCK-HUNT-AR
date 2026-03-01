# 🦆 DUCK HUNT AR

An Augmented Reality (AR) implementation of the classic Duck Hunt game using MediaPipe for hand tracking and hand-gesture based triggers.

This project integrates hand tracking to control a crosshair and uses a "closed fist" gesture to fire shots at ducks. It features a center-lock activation system to synchronize tracking with your palm.

---

## 🛠️ Features

*   **AR Control**: Move the crosshair by dragging your palm across the webcam view.
*   **Fist Trigger**: Fully isolated gesture-based firing. Closing your palm into a fist fires exactly one bullet.
*   **Activation Lock**: Prevent accidental movement. The game locks the crosshair until you center your palm in the red box.
*   **Enhanced Gameplay**: Ducks move slower and are 1.5x larger for better AR playability.
*   **Delta Movement**: High-precision movement tracking from your initial baseline palm position.

---

## 🎮 How to Run

1.  **Requirement**: Ensure you have Python 3.10+ installed.
2.  **Environment**: Clone the project and navigate to the root directory.
3.  **Setup**:
    ```bash
    # Create virtual environment (if not exists)
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    ```
4.  **Launch**:
    ```bash
    # Run the master script (Mac/Linux)
    ./run_ar_duckhunt.sh
    ```
5.  **Activation**:
    -   When the game loads, put your palm in front of the camera.
    -   Center your palm inside the **red box** in the bottom-left thumbnail.
    -   Once it turns **green** for 1 second, control is activated!

---

## 📜 Credits

The core JS game is built upon the wonderful work of **Matt Surabian**'s [DuckHunt-JS](https://github.com/MattSurabian/DuckHunt-JS).

---

## ⚖️ License

The original JS game code is under the **MIT License**. The AR bridge and vision engine are provided as-is for development purposes.
