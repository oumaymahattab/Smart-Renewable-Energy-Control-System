# gui/main_window.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTabWidget,
    QTableWidget, QTableWidgetItem, QFileDialog, QGridLayout, QGroupBox,
    QComboBox, QSpinBox, QCheckBox
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont
import pyqtgraph as pg
import csv
import time

from gui.widgets import InfoCard
from core.esp_client import ESPClient


class MainWindow(QWidget):
    """
    Main application window for the Smart Renewable Energy Dashboard.
    Displays real-time data from the ESP32 simulator and allows control commands.
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Renewable Energy Dashboard")
        self.resize(1100, 700)

        self.setup_dark_mode()
        self.init_data_buffers()
        self.setup_esp_client()
        self.build_ui()
        self.start_ui_timer()

    # ---------- Setup Methods ----------
    def setup_dark_mode(self):
        """Apply dark mode styling to the entire GUI."""
        dark_style = """
        QWidget { background-color: #1e1e1e; color: #f0f0f0; font-family: Arial; }
        QLabel { color: #f0f0f0; }
        QPushButton { background-color: #444444; color: #f0f0f0; border: 1px solid #555555; border-radius: 5px; padding: 4px 8px; }
        QPushButton:hover { background-color: #555555; }
        QPushButton:pressed { background-color: #666666; }
        QTabWidget::pane { border: 1px solid #555555; background-color: #2d2d2d; }
        QTabBar::tab { background: #2d2d2d; color: #f0f0f0; padding: 6px 12px; border-top-left-radius: 4px; border-top-right-radius: 4px; margin-right: 2px; }
        QTabBar::tab:selected { background: #444444; font-weight: bold; }
        QTableWidget { background-color: #2d2d2d; gridline-color: #555555; color: #f0f0f0; }
        QHeaderView::section { background-color: #444444; color: #f0f0f0; padding: 4px; border: 1px solid #555555; }
        QCheckBox { color: #f0f0f0; }
        QSpinBox, QComboBox { background-color: #2d2d2d; color: #f0f0f0; border: 1px solid #555555; border-radius: 4px; padding: 2px 4px; }
        QGroupBox { border: 1px solid #555555; border-radius: 5px; margin-top: 10px; padding: 6px; }
        """
        self.setStyleSheet(dark_style)

    def init_data_buffers(self):
        """Initialize data buffers and logs."""
        self.time_counter = 0
        self.solar_v_buf = []
        self.solar_i_buf = []
        self.solar_w_buf = []
        self.batt_v_buf = []
        self.batt_i_buf = []
        self.batt_soc_buf = []
        self.load_w_buf = []
        self.timestamps = []
        self.logs = []

    def setup_esp_client(self):
        """Initialize ESP32 client and connect to simulator."""
        self.esp = ESPClient(self.update_from_esp)
        self.esp.connect()

    def build_ui(self):
        """Build all GUI elements and layout."""
        main_layout = QVBoxLayout()
        main_layout.addLayout(self.build_header())

        # Tabs
        self.tabs = QTabWidget()
        self.tab_dashboard = QWidget()
        self.tab_logs = QWidget()
        self.tab_settings = QWidget()

        self.build_dashboard_tab()
        self.build_logs_tab()
        self.build_settings_tab()

        self.tabs.addTab(self.tab_dashboard, "Dashboard")
        self.tabs.addTab(self.tab_logs, "Logs")
        self.tabs.addTab(self.tab_settings, "Settings")

        main_layout.addWidget(self.tabs)

        # Status footer
        self.status_label = QLabel("Status: Connecting...")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        main_layout.addWidget(self.status_label)

        self.setLayout(main_layout)

    def start_ui_timer(self):
        """Start a QTimer for UI updates."""
        self.ui_timer = QTimer()
        self.ui_timer.timeout.connect(self.ui_heartbeat)
        self.ui_timer.start(1000)

    # ---------- Header ----------
    def build_header(self):
        """Build the header layout with title and last update label."""
        layout = QHBoxLayout()
        title = QLabel("Smart Solar & Battery Dashboard")
        title.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.last_update_label = QLabel("Last update: -")
        self.last_update_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(title, stretch=3)
        layout.addWidget(self.last_update_label, stretch=1)
        return layout

    # ---------- Dashboard Tab ----------
    def build_dashboard_tab(self):
        """Build dashboard tab with cards, graphs, and controls."""
        layout = QVBoxLayout()
        top_cards_layout = QHBoxLayout()

        # Cards
        self.card_solar_power = InfoCard("Solar Power (W)", "—")
        self.card_solar_voltage = InfoCard("Solar Voltage (V)", "—")
        self.card_solar_current = InfoCard("Solar Current (A)", "—")
        self.card_temp = InfoCard("Temperature (°C)", "—")
        top_cards_layout.addWidget(self.card_solar_power)
        top_cards_layout.addWidget(self.card_solar_voltage)
        top_cards_layout.addWidget(self.card_solar_current)
        top_cards_layout.addWidget(self.card_temp)
        layout.addLayout(top_cards_layout)

        # Graphs
        plots_group = QGroupBox()
        plots_layout = QGridLayout()
        pg.setConfigOptions(antialias=True)

        self.plot_solar = pg.PlotWidget(title="Solar: Power (W)")
        self.plot_solar.showGrid(x=True, y=True)
        self.plot_solar.setBackground('#2d2d2d')
        self.curve_solar_w = self.plot_solar.plot([], [], pen=pg.mkPen("#00ff66", width=2))

        self.plot_batt = pg.PlotWidget(title="Battery: Voltage / SOC")
        self.plot_batt.showGrid(x=True, y=True)
        self.plot_batt.setBackground('#2d2d2d')
        self.curve_batt_v = self.plot_batt.plot([], [], pen=pg.mkPen("#66ccff", width=2))
        self.curve_batt_soc = self.plot_batt.plot([], [], pen=pg.mkPen("#ffcc66", width=2))

        self.plot_load = pg.PlotWidget(title="Load: Power (W)")
        self.plot_load.showGrid(x=True, y=True)
        self.plot_load.setBackground('#2d2d2d')
        self.curve_load_w = self.plot_load.plot([], [], pen=pg.mkPen("#ff6666", width=2))

        plots_layout.addWidget(self.plot_solar, 0, 0)
        plots_layout.addWidget(self.plot_batt, 0, 1)
        plots_layout.addWidget(self.plot_load, 1, 0, 1, 2)
        plots_group.setLayout(plots_layout)
        layout.addWidget(plots_group)

        # Controls
        ctrl_layout = QHBoxLayout()
        self.batt_gauge = InfoCard("Battery SOC (%)", "—")
        ctrl_layout.addWidget(self.batt_gauge)

        btn_layout = QVBoxLayout()
        self.btn_load_on = QPushButton("ON")
        self.btn_load_off = QPushButton("OFF")
        self.btn_load_on.setFixedSize(80, 30)
        self.btn_load_off.setFixedSize(80, 30)
        self.btn_load_on.clicked.connect(lambda: self.send_control_cmd("LOAD_ON"))
        self.btn_load_off.clicked.connect(lambda: self.send_control_cmd("LOAD_OFF"))
        btn_layout.addWidget(self.btn_load_on)
        btn_layout.addWidget(self.btn_load_off)

        self.alert_label = QLabel("Status: OK")
        self.alert_label.setStyleSheet("color: #00aa00; font-weight: bold;")
        btn_layout.addWidget(self.alert_label)
        ctrl_layout.addLayout(btn_layout)
        layout.addLayout(ctrl_layout)

        self.tab_dashboard.setLayout(layout)

    # ---------- Logs Tab ----------
    def build_logs_tab(self):
        """Build logs tab with table and export/clear buttons."""
        layout = QVBoxLayout()
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(
            ["Time", "Solar V (V)", "Solar I (A)", "Solar W (W)", "Batt V (V)", "Batt I (A)", "SOC (%)"]
        )
        layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        self.btn_export_csv = QPushButton("Export CSV")
        self.btn_clear_logs = QPushButton("Clear Logs")
        self.btn_export_csv.setFixedSize(100, 30)
        self.btn_clear_logs.setFixedSize(100, 30)
        self.btn_export_csv.clicked.connect(self.export_csv)
        self.btn_clear_logs.clicked.connect(self.clear_logs)
        btn_layout.addWidget(self.btn_export_csv)
        btn_layout.addWidget(self.btn_clear_logs)
        layout.addLayout(btn_layout)

        self.tab_logs.setLayout(layout)

    # ---------- Settings Tab ----------
    def build_settings_tab(self):
        """Build settings tab with sampling rate, battery threshold, and checkboxes."""
        layout = QVBoxLayout()

        sampling_box = QHBoxLayout()
        sampling_box.addWidget(QLabel("Sampling Rate (sec):"))
        self.sampling_combo = QComboBox()
        self.sampling_combo.addItems(["1", "2", "5", "10"])
        sampling_box.addWidget(self.sampling_combo)
        layout.addLayout(sampling_box)

        thr_box = QHBoxLayout()
        thr_box.addWidget(QLabel("Battery low threshold (%):"))
        self.batt_threshold = QSpinBox()
        self.batt_threshold.setRange(5, 50)
        self.batt_threshold.setValue(20)
        thr_box.addWidget(self.batt_threshold)
        layout.addLayout(thr_box)

        self.chk_saver = QCheckBox("Battery Saver Mode")
        self.chk_night = QCheckBox("Auto Night Mode")
        layout.addWidget(self.chk_saver)
        layout.addWidget(self.chk_night)

        self.tab_settings.setLayout(layout)

    # ---------- Callbacks & Helpers ----------
    def send_control_cmd(self, cmd):
        """Send a control command to the ESP client."""
        print("Send control command:", cmd)
        if hasattr(self.esp, "send_command"):
            try:
                self.esp.send_command(cmd)
            except Exception:
                pass

    def update_from_esp(self, solar_power, batt_soc, load_power):
        """
        Callback to update GUI with data from ESP.
        Updates cards, plots, and logs.
        """
        ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        self.last_update_label.setText(f"Last update: {ts}")
        self.status_label.setText("Status: Connected")

        # Calculate derived values
        solar_w = solar_power
        solar_v = round(17.0 + (solar_w / 200.0) * 2.0, 2)
        solar_i = round(solar_w / solar_v if solar_v != 0 else 0, 3)
        batt_v = round(12.0 + (batt_soc / 100.0) * 1.6, 2)
        batt_i = round(load_power * 0.1 * (-1), 3)

        self.time_counter += 1
        self.timestamps.append(self.time_counter)
        self.solar_w_buf.append(solar_w)
        self.solar_v_buf.append(solar_v)
        self.solar_i_buf.append(solar_i)
        self.batt_v_buf.append(batt_v)
        self.batt_i_buf.append(batt_i)
        self.batt_soc_buf.append(batt_soc)
        self.load_w_buf.append(load_power)

        # Keep buffers within max points
        max_points = 120
        if len(self.timestamps) > max_points:
            for buf in [self.timestamps, self.solar_w_buf, self.solar_v_buf, self.solar_i_buf,
                        self.batt_v_buf, self.batt_i_buf, self.batt_soc_buf, self.load_w_buf]:
                buf.pop(0)

        # Update InfoCards
        self.card_solar_power.update_value(f"{solar_w} W")
        self.card_solar_voltage.update_value(f"{solar_v} V")
        self.card_solar_current.update_value(f"{solar_i} A")
        self.card_temp.update_value(f"{round(25 + (solar_w / 300.0) * 15, 1)} °C")
        self.batt_gauge.update_value(f"{batt_soc} %")

        # Update plots
        self.curve_solar_w.setData(self.timestamps, self.solar_w_buf)
        self.curve_batt_v.setData(self.timestamps, self.batt_v_buf)
        self.curve_batt_soc.setData(self.timestamps, self.batt_soc_buf)
        self.curve_load_w.setData(self.timestamps, self.load_w_buf)

        # Alerts
        alert_msgs = []
        if batt_soc < self.batt_threshold.value():
            alert_msgs.append("⚠️ Low Battery")
        if solar_w < 20:
            alert_msgs.append("☀️ Low Solar Input")
        if load_power > 1000:
            alert_msgs.append("🔥 High Load")

        if alert_msgs:
            self.alert_label.setText(" | ".join(alert_msgs))
            self.alert_label.setStyleSheet("color: orange; font-weight: bold;")
        else:
            self.alert_label.setText("All systems stable ✔️")
            self.alert_label.setStyleSheet("color: #00aa00; font-weight: bold;")

        # Log entry
        log_entry = {
            "time": ts, "solar_v": solar_v, "solar_i": solar_i,
            "solar_w": solar_w, "batt_v": batt_v, "batt_i": batt_i, "soc": batt_soc
        }
        self.logs.append(log_entry)
        self.append_log_row(log_entry)

    def append_log_row(self, entry):
        """Add a new row to the logs table."""
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(entry["time"]))
        self.table.setItem(row, 1, QTableWidgetItem(str(entry["solar_v"])))
        self.table.setItem(row, 2, QTableWidgetItem(str(entry["solar_i"])))
        self.table.setItem(row, 3, QTableWidgetItem(str(entry["solar_w"])))
        self.table.setItem(row, 4, QTableWidgetItem(str(entry["batt_v"])))
        self.table.setItem(row, 5, QTableWidgetItem(str(entry["batt_i"])))
        self.table.setItem(row, 6, QTableWidgetItem(str(entry["soc"])))
        self.table.scrollToBottom()

    def export_csv(self):
        """Export logs to a CSV file."""
        if not self.logs:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save CSV", "", "CSV Files (*.csv)")
        if not path:
            return
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["time", "solar_v", "solar_i", "solar_w", "batt_v", "batt_i", "soc"])
            for e in self.logs:
                writer.writerow([e["time"], e["solar_v"], e["solar_i"], e["solar_w"],
                                 e["batt_v"], e["batt_i"], e["soc"]])

    def clear_logs(self):
        """Clear all log entries from table and memory."""
        self.logs = []
        self.table.setRowCount(0)

    def ui_heartbeat(self):
        """Update status label based on ESP connection status."""
        conn_status = getattr(self.esp, "connected", None)
        if conn_status is True:
            self.status_label.setText("Status: Connected")
        elif conn_status is False:
            self.status_label.setText("Status: Disconnected")

    def closeEvent(self, event):
        """Handle window close event and cleanup."""
        if hasattr(self.esp, "close"):
            try:
                self.esp.close()
            except Exception:
                pass
        super().closeEvent(event)
