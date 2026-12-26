"""All colours, sizes and styles in one place. Change the look of the app here."""

from dataclasses import dataclass

# ---------- Colours of the window ----------
BACKGROUND = "#17191d"
SIDEBAR = "#131519"
CARD = "#1f2228"
CONTROL = "#292d35"
CONTROL_HOVER = "#323741"
BORDER = "#343943"
TEXT = "#e7e9ec"
MUTED = "#a0a6af"
ACCENT = "#6aa5ff"
BUTTON = "#2f6fdb"
BUTTON_HOVER = "#3a79e4"
GOOD = "#4cc38a"
BAD = "#ff7b83"
WARNING = "#f0b456"
WIRE = "#7f8896"          # in the circuits
SYMBOL = "#d3d8df"

# ---------- Spacing in pixels ----------
PAGE_MARGIN = 24
CARD_MARGIN = 16
GAP = 16
SMALL_GAP = 8


@dataclass(frozen=True)
class PlotColors:
    background: str
    text: str
    muted: str
    grid: str
    voltage: str
    current: str
    held: str
    phases: tuple       # one colour for each of the three phases


DARK_PLOT = PlotColors(CARD, TEXT, MUTED, "#30353e", ACCENT, "#ff9255", "#8b929c", ("#ff9255", "#6aa5ff", "#4cc38a"))
# Saved figures are light, so that they fit in a report
LIGHT_PLOT = PlotColors("#ffffff", "#222222", "#555555", "#e6e6e6", "#257de0", "#f47230", "#8a8a8a", ("#f47230", "#257de0", "#00a383"))

STYLE_SHEET = f"""
QWidget {{ color: {TEXT}; font-family: "Segoe UI", "Inter", sans-serif; font-size: 13px; }}
QMainWindow, QStackedWidget, QDialog, QMessageBox {{ background: {BACKGROUND}; }}
QLabel {{ background: transparent; }}
QLabel[role="title"] {{ font-size: 22px; font-weight: 600; }}
QLabel[role="muted"] {{ color: {MUTED}; }}
QLabel[role="section"] {{ font-size: 14px; font-weight: 600; }}
QLabel[role="metric"] {{ font-size: 24px; font-weight: 600; }}
QLabel[state="good"] {{ color: {GOOD}; }}
QLabel[state="bad"] {{ color: {BAD}; }}
QLabel[state="warning"] {{ color: {WARNING}; }}

QFrame#sidebar {{ background: {SIDEBAR}; border-right: 1px solid {BORDER}; }}
QFrame#card {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 10px; }}

QPushButton {{ background: {CONTROL}; border: 1px solid {BORDER}; border-radius: 6px;
               padding: 7px 14px; min-height: 18px; }}
QPushButton:hover {{ background: {CONTROL_HOVER}; }}
QPushButton:pressed {{ background: {BORDER}; }}
QPushButton:focus {{ border-color: {ACCENT}; }}
QPushButton:checked {{ border-color: {ACCENT}; color: {ACCENT}; }}
QPushButton:disabled {{ color: #6b717b; }}
QPushButton[variant="primary"] {{ background: {BUTTON}; border-color: {BUTTON}; color: #ffffff; font-weight: 600; }}
QPushButton[variant="primary"]:hover {{ background: {BUTTON_HOVER}; }}
QPushButton[variant="primary"]:focus {{ border-color: #ffffff; }}
QPushButton[variant="navigation"] {{ background: transparent; border: 1px solid transparent; color: {MUTED};
                                     padding: 9px 12px; text-align: left; }}
QPushButton[variant="navigation"]:hover {{ background: {CARD}; color: {TEXT}; }}
QPushButton[variant="navigation"]:checked {{ background: {CONTROL}; color: {TEXT}; font-weight: 600; }}
QPushButton[variant="navigation"]:focus {{ border-color: {ACCENT}; }}

QComboBox {{ background: {CONTROL}; border: 1px solid {BORDER}; border-radius: 6px;
             padding: 7px 30px 7px 10px; min-height: 18px; }}
QComboBox:hover {{ background: {CONTROL_HOVER}; }}
QComboBox:focus {{ border-color: {ACCENT}; }}
QComboBox:disabled {{ background: {CARD}; color: {MUTED}; }}
QComboBox::drop-down {{ border: none; width: 28px; }}
QComboBox::down-arrow {{ image: none; }}
QComboBox QAbstractItemView {{ background: {CONTROL}; border: 1px solid {BORDER}; outline: none; padding: 4px;
                               selection-background-color: {BUTTON}; selection-color: #ffffff; }}

QProgressBar {{ background: {CONTROL}; border: none; border-radius: 3px; min-height: 6px; max-height: 6px; }}
QProgressBar::chunk {{ background: {GOOD}; border-radius: 3px; }}
QProgressBar[state="bad"]::chunk {{ background: {BAD}; }}

QTabWidget::pane {{ border: none; }}
QTabBar::tab {{ background: transparent; color: {MUTED}; padding: 8px 16px; margin-bottom: 10px;
                border-bottom: 2px solid transparent; }}
QTabBar::tab:hover {{ color: {TEXT}; }}
QTabBar::tab:selected {{ color: {TEXT}; border-bottom: 2px solid {ACCENT}; }}

QTableWidget {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 10px; gridline-color: transparent;
                outline: none; selection-background-color: {CONTROL_HOVER}; selection-color: {TEXT}; }}
QHeaderView {{ background: transparent; }}
QHeaderView::section {{ background: {CARD}; color: {MUTED}; border: none; border-bottom: 1px solid {BORDER};
                        padding: 10px 12px; font-weight: 600; }}
QTableWidget::item {{ padding: 0 12px; border-bottom: 1px solid #2a2e36; }}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 3px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QToolTip {{ background: {CONTROL}; color: {TEXT}; border: 1px solid {BORDER}; padding: 5px; }}
"""
