"""
What all the simulation pages share: settings, key numbers, a drawing and curves.
The usual layout has the settings at the top, the numbers below, and the circuit next to the curves.

A new page only has to say what is special about it. See RectifierPage.
"""

from pathlib import Path

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from PyQt6.QtCore import QThread, QTimer, pyqtSignal
from PyQt6.QtWidgets import QFileDialog, QHBoxLayout, QMessageBox

from app.shared import theme
from app.shared.widgets import Card, MetricCard, Page, Worker, button, text_label


class SimulationPage(Page):
    drawing_title = "Circuit from LTspice"
    smallest_canvas = (360, 220)        # pixels
    fit_tooltip = "Show the whole circuit"
    run_simulation = pyqtSignal(object)

    def __init__(self, title, subtitle, simulate, my_design, plot, circuit_view):
        super().__init__(title, subtitle)
        self.my_design = my_design
        self.plot = plot
        self.circuit_view = circuit_view
        self.result = None
        self.held = None
        self.busy = False           # a simulation is running
        self.waiting = False        # something changed while it was running

        self._create_actions()
        self.settings_row = QHBoxLayout()
        self.settings_row.setSpacing(theme.GAP)
        self.create_layout()

        # Wait a moment after each change, so that several changes give one simulation
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(40)
        self.timer.timeout.connect(self._simulate)

        self.create_settings()
        self._connect_signals()
        self._start_worker(simulate)
        self._simulate()

    # ---------- What each page must provide ----------

    def create_settings(self):
        """Create the drop-down lists and add them to self.settings_row."""
        raise NotImplementedError

    def settings(self):
        """The settings that are chosen now."""
        raise NotImplementedError

    def show_settings(self, settings):
        """Choose these settings. Also used by the results page."""
        raise NotImplementedError

    def show_numbers(self, result):
        """Fill the four cards in self.cards."""
        raise NotImplementedError

    def held_note(self, held):
        """One or two lines about the held result."""
        raise NotImplementedError

    def plot_options(self):
        """Extra choices for the plot, if the page has any."""
        return {}

    # ---------- Building the page ----------

    def _create_actions(self):
        self.hold_button = button("Hold curve", "hold", checkable=True,
                                  tooltip="Keep this curve in gray while you change the settings")
        self.save_button = button("Save figure", "save", tooltip="Save the curves in light colours for a report")
        self.design_button = button("Load my design", variant="primary", tooltip="The values chosen in the report")
        for widget in (self.hold_button, self.save_button, self.design_button):
            self.action_row.addWidget(widget)

    def create_layout(self):
        """Where everything is placed. A page can replace this with its own layout."""
        self.body.addWidget(self.settings_card())
        self.body.addLayout(self.metrics_row())
        row = QHBoxLayout()
        row.setSpacing(theme.GAP)
        row.addWidget(self.drawing_card(), stretch=2)
        row.addWidget(self.curves(), stretch=3)
        self.body.addLayout(row, stretch=1)

    def settings_card(self):
        card = Card()
        card.content.addLayout(self.settings_row)
        return card

    def metrics_row(self):
        self.cards = [MetricCard(with_bar=True), MetricCard(), MetricCard(), MetricCard()]
        row = QHBoxLayout()
        row.setSpacing(theme.GAP)
        for card in self.cards:
            row.addWidget(card, stretch=1)
        return row

    def drawing_card(self):
        self.enlarge_button = button("Enlarge", "zoom", checkable=True, tooltip="Use the whole width for the circuit")
        self.fit_button = button("Reset view", tooltip=self.fit_tooltip)
        self.held_text = text_label("", "muted")
        self.held_text.setWordWrap(True)
        card = Card(self.drawing_title)
        card.header.addWidget(self.enlarge_button)
        card.header.addWidget(self.fit_button)
        card.content.addWidget(self.circuit_view, stretch=1)
        card.content.addWidget(self.held_text)
        return card

    def curves(self):
        self.canvas = FigureCanvasQTAgg(self.plot.figure)
        self.canvas.setMinimumSize(*self.smallest_canvas)
        # matplotlib's own toolbar does the work, but our buttons are shown instead
        self.toolbar = NavigationToolbar2QT(self.canvas, self, coordinates=False)
        self.toolbar.hide()
        self.zoom_button = button("Zoom", "zoom", checkable=True, tooltip="Drag a box to zoom in")
        self.pan_button = button("Pan", "pan", checkable=True, tooltip="Drag to move the curves")
        self.reset_button = button("Reset view")

        self.curves_card = Card("Curves")
        for widget in (self.zoom_button, self.pan_button, self.reset_button):
            self.curves_card.header.addWidget(widget)
        self.curves_card.content.addWidget(self.canvas, stretch=1)
        return self.curves_card

    def _connect_signals(self):
        self.hold_button.toggled.connect(self._hold)
        self.save_button.clicked.connect(self._save)
        self.design_button.clicked.connect(self._load_my_design)
        self.enlarge_button.toggled.connect(self._enlarge_circuit)
        self.fit_button.clicked.connect(self.circuit_view.fit)
        self.zoom_button.clicked.connect(self._toggle_zoom)
        self.pan_button.clicked.connect(self._toggle_pan)
        self.reset_button.clicked.connect(self.redraw)

    def _start_worker(self, simulate):
        self.worker_thread = QThread(self)
        self.worker = Worker(simulate)
        self.worker.moveToThread(self.worker_thread)
        self.run_simulation.connect(self.worker.run)
        self.worker.finished.connect(self._show)
        self.worker.failed.connect(self._show_error)
        self.worker_thread.start()

    def close_page(self):
        self.timer.stop()
        self.worker_thread.quit()
        self.worker_thread.wait()

    # ---------- Simulating ----------

    def schedule(self):
        """Call this when a setting has changed."""
        self.timer.start()

    def _load_my_design(self):
        self.show_settings(self.my_design)

    def _simulate(self):
        if self.busy:
            self.waiting = True
            return
        self.busy = True
        self.run_simulation.emit(self.settings())

    def _run_waiting(self):
        self.busy = False
        if self.waiting:
            self.waiting = False
            self._simulate()

    # ---------- Showing the result ----------

    def _show(self, result):
        self.result = result
        self.show_numbers(result)
        self.redraw()
        self._run_waiting()

    def _show_error(self, message):
        self.cards[1].show_value("Error", message, "bad")
        self._run_waiting()

    def redraw(self):
        if not self.result:
            return
        self.circuit_view.show_circuit(self.result.settings)
        self.plot.draw(self.result, self.held, **self.plot_options())
        self.toolbar.update()       # forget the old zoom steps
        self.canvas.draw_idle()

    def _hold(self, checked):
        self.held = self.result if checked else None
        self.hold_button.setText("Release curve" if checked else "Hold curve")
        self.held_text.setText(self.held_note(self.held) if self.held else "")
        self.redraw()

    # ---------- Buttons for the circuit and the curves ----------

    def _enlarge_circuit(self, enlarged):
        self.curves_card.setVisible(not enlarged)
        self.enlarge_button.setText("Show curves" if enlarged else "Enlarge")

    def _toggle_zoom(self):
        self.toolbar.zoom()
        self._update_mode_buttons()

    def _toggle_pan(self):
        self.toolbar.pan()
        self._update_mode_buttons()

    def _update_mode_buttons(self):
        mode = str(self.toolbar.mode)       # only one of them can be active
        self.zoom_button.setChecked(mode == "zoom rect")
        self.pan_button.setChecked(mode == "pan/zoom")

    def _save(self):
        if not self.result:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save figure", str(Path.home() / f"{self.result.settings.circuit}.png"),
                                              "PNG image (*.png);;PDF (*.pdf)")
        if not path:
            return
        light_plot = type(self.plot)(theme.LIGHT_PLOT)      # the same plot, for white paper
        light_plot.draw(self.result, self.held, **self.plot_options())
        try:
            light_plot.figure.savefig(path, dpi=160)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Save figure", f"The figure could not be saved:\n{error}")
