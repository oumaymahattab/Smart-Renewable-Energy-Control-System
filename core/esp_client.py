import socket
from threading import Thread


class ESPClient:
    """
    ESP32 Client to receive data from the simulator and send it to the GUI.
    """

    def __init__(self, callback):
        """
        Initialize the client.

        Args:
            callback (function): Function to call with received data (solar, battery, load).
        """
        self.callback = callback
        self.running = True

    def connect(self):
        """
        Start the receiving thread to get data from the ESP32 simulator.
        """
        thread = Thread(target=self.receive_data, daemon=True)
        thread.start()

    def receive_data(self):
        """
        Connect to the simulator and continuously receive data.
        Expected data format: "solar,battery,load"
        """
        HOST = "127.0.0.1"
        PORT = 5000

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
            client.connect((HOST, PORT))

            while self.running:
                try:
                    data = client.recv(1024).decode()
                    if data:
                        solar, battery, load = map(int, data.split(","))
                        self.callback(solar, battery, load)
                except Exception:
                    # Ignoring errors for now; could add logging for production
                    pass
