"""The look of the axes, the same in every plot."""


def style_axes(ax, ylabel, colors):
    ax.set_facecolor(colors.background)
    ax.set_ylabel(ylabel, color=colors.muted)
    ax.tick_params(colors=colors.muted, length=0)
    ax.grid(color=colors.grid)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(colors.muted)


def show_legend(figure, axes, colors, columns=3):
    """The names from all the plots, together above them. Replaces the old legend."""
    for old in list(figure.legends):
        old.remove()
    handles, labels = [], []
    for ax in axes:
        new_handles, new_labels = ax.get_legend_handles_labels()
        handles += new_handles
        labels += new_labels
    if handles:
        figure.legend(handles, labels, loc="outside upper left", ncol=columns, frameon=False,
                      labelcolor=colors.text, fontsize=9)
