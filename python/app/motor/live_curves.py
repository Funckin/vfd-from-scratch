"""Draws the curves while the motor turns. Only the lines are drawn again, so that it runs smoothly."""


class LiveCurves:
    def __init__(self, canvas, plot):
        self.canvas = canvas
        self.plot = plot
        self.empty_plot = None      # a picture of the axes without the moving lines
        canvas.mpl_connect("draw_event", self._everything_was_drawn)

    def _everything_was_drawn(self, _event):
        """Happens at the start, and after a resize or a zoom."""
        self.empty_plot = self.canvas.copy_from_bbox(self.canvas.figure.bbox)
        self._draw_lines()

    def show_until(self, moment):
        self.plot.show_until(moment)
        if self.empty_plot is None:
            return                  # the first drawing has not been made yet
        self.canvas.restore_region(self.empty_plot)
        self._draw_lines()
        self.canvas.blit(self.canvas.figure.bbox)

    def _draw_lines(self):
        for ax, line, *_ in self.plot.moving:
            ax.draw_artist(line)
