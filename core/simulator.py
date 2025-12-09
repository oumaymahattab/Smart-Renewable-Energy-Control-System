import socket
import time
import random

HOST = "127.0.0.1"
PORT = 5000


def start_simulator():
    """
    Start the ESP32 simulator server.
    Sends random solar, battery, and load data to the connected client every second.
    """
    print("🚀 ESP32 Simulator Running...")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind((HOST, PORT))
        server.listen(1)

        print(f"Waiting for GUI connection on {HOST}:{PORT}...")
        conn, addr = server.accept()
        with conn:
            print(f"📡 Connected to GUI at: {addr}")

            while True:
                # Generate random telemetry data
                solar = random.randint(50, 350)      # Solar Power in Watts
                battery = random.randint(20, 100)    # Battery SOC in %
                load = random.randint(50, 250)       # Load Power in Watts

                message = f"{solar},{battery},{load}"
                conn.sendall(message.encode())

                time.sleep(1)  # Send data every second


if __name__ == "__main__":
    start_simulator()
