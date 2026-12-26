"""The main window: a sidebar for navigation, and one page for each part of the project."""

from PyQt6.QtCore import QSize
from PyQt6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QMainWindow,
                             QStackedWidget, QVBoxLayout, QWidget)

from app.inverter.page import InverterPage
from app.motor.page import MotorPage
from app.rectifier.page import RectifierPage
from app.results.page import ResultsPage
from app.shared import theme
from app.shared.widgets import button, text_label
from models.inverter import InverterSettings
from models.motor import MotorSettings
from models.rectifier import RectifierSettings


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VFD Explorer")
        self.setMinimumSize(1040, 640)
        screen = self.screen().availableGeometry()
        self.resize(min(1280, int(screen.width() * 0.95)), min(860, int(screen.height() * 0.9)))
        self.setStyleSheet(theme.STYLE_SHEET)

        self.pages = QStackedWidget()
        self.navigation = QButtonGroup(self)
        self.navigation.setExclusive(True)
        self._create_layout()

        # To add a phase: create its page and add one line here
        self.rectifier_page = self._add_page("Rectifier", "rectifier", RectifierPage())
        self.inverter_page = self._add_page("Inverter", "inverter", InverterPage())
        self.motor_page = self._add_page("Motor", "motor", MotorPage())
        self.results_page = self._add_page("Results", "results", ResultsPage())

        self.navigation.idClicked.connect(self.pages.setCurrentIndex)
        self.results_page.open_requested.connect(self._open_result)
        self._go_to(self.rectifier_page)

    def _create_layout(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(200)
        self.menu = QVBoxLayout()
        self.menu.setSpacing(4)
        content = QVBoxLayout(sidebar)
        content.setContentsMargins(12, theme.PAGE_MARGIN, 12, theme.PAGE_MARGIN)
        content.setSpacing(theme.PAGE_MARGIN)
        name = text_label("VFD Explorer", "section")
        name.setContentsMargins(12, 0, 0, 0)
        content.addWidget(name)
        content.addLayout(self.menu)
        content.addStretch()

        center = QWidget()
        layout = QHBoxLayout(center)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(sidebar)
        layout.addWidget(self.pages, stretch=1)
        self.setCentralWidget(center)

    def _add_page(self, title, icon_name, page):
        menu_button = button(title, icon_name, variant="navigation", checkable=True)
        menu_button.setIconSize(QSize(18, 18))
        self.navigation.addButton(menu_button, self.pages.count())
        self.menu.addWidget(menu_button)
        self.pages.addWidget(page)
        return page

    def _go_to(self, page):
        index = self.pages.indexOf(page)
        self.pages.setCurrentIndex(index)
        self.navigation.button(index).setChecked(True)

    def _open_result(self, settings):
        """Show a row from the results page on the page it belongs to."""
        page = {RectifierSettings: self.rectifier_page, InverterSettings: self.inverter_page,
                MotorSettings: self.motor_page}[type(settings)]
        page.show_settings(settings)
        self._go_to(page)

    def closeEvent(self, event):
        for index in range(self.pages.count()):
            self.pages.widget(index).close_page()
        super().closeEvent(event)
