import sys
import threading
from core.simulator import start_simulator
from PyQt6.QtWidgets import QApplication
from gui.main_window import MainWindow


def start_simulator_thread():
    """
    Launch the ESP32 simulator in a background thread.
    This allows the GUI to run concurrently without blocking.
    """
    sim_thread = threading.Thread(target=start_simulator, daemon=True)
    sim_thread.start()


def main():
    """
    Main entry point of the application.
    Starts the simulator and launches the PyQt GUI.
    """
    start_simulator_thread()

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
