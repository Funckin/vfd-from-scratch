"""Saves the two pictures of the app for the README. Run with: python save_screenshot.py"""

import sys
from pathlib import Path

from vfd_app import create_window

from PyQt6.QtCore import QTimer

IMAGES = Path(__file__).resolve().parent.parent / "images"
WAIT = 2500             # ms, so that the simulation is done and everything is drawn
MOTOR_MOMENT = 2.6      # s in the motor simulation, when the load is on


def save(window, name):
    IMAGES.mkdir(exist_ok=True)
    picture = IMAGES / name
    saved = window.grab().save(str(picture))
    print(f"Saved {picture}" if saved else f"Could not save {picture}")


def main():
    app, window = create_window()
    window.show()

    def first_page():
        save(window, "app.png")
        window.navigation.button(window.pages.indexOf(window.motor_page)).click()
        QTimer.singleShot(WAIT, motor_page)

    def motor_page():
        window.motor_page.show_moment(MOTOR_MOMENT)
        save(window, "app_motor.png")
        window.close()      # also ends the program

    QTimer.singleShot(WAIT, first_page)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
