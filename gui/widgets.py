# gui/widgets.py
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import Qt


class InfoCard(QWidget):
    """
    A simple information card widget to display a title and a dynamic value.
    """

    def __init__(self, title="Title", value="0"):
        """
        Initialize the InfoCard widget.

        Args:
            title (str): The title of the card.
            value (str/int/float): The initial value displayed.
        """
        super().__init__()

        self.setFixedSize(200, 100)
        self.setStyleSheet("""
            background-color: #f0f0f0;
            border: 2px solid #cccccc;
            border-radius: 10px;
        """)

        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.title_label = QLabel(title)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.value_label = QLabel(str(value))
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.value_label.setStyleSheet("font-size: 20px; font-weight: bold;")

        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        self.setLayout(layout)

    def update_value(self, value):
        """
        Update the displayed value.

        Args:
            value (str/int/float): New value to display.
        """
        self.value_label.setText(str(value))
