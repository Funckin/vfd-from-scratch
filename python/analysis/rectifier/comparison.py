"""
Comparison of the three rectifiers

Runs the simulations in halfwave.py, bridge.py and sixpulse.py, and compares
the voltage ripple and the diode peak current for each capacitor.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

import bridge
import halfwave
import sixpulse

HERE = Path(__file__).resolve().parent
RIPPLE_TARGET = 5.0   # percent
CIRCUITS = [
    (halfwave, "halfwave", "Half-wave rectifier", "#6a4ce2", "o"),
    (bridge, "bridge", "Single-phase bridge", "#ee7fac", "s"),
    (sixpulse, "sixpulse", "Six-pulse rectifier", "#008a17", "D"),
]


def main():
    rows = []
    for module, key, *_ in CIRCUITS:
        for c_uf in module.CAPACITORS:
            _, v_out, i_d1 = module.simulate(c_uf)
            ripple = 100 * (v_out.max() - v_out.min()) / v_out.mean()
            rows.append([key, c_uf, ripple, i_d1.max()])
    table = pd.DataFrame(rows, columns=["circuit", "C_uF", "Ripple_pct", "Ipeak_A"])

    panels = [("Ripple_pct", "Voltage ripple (% of average, log scale)", "ripple"),
              ("Ipeak_A", "Peak current in one diode (A)", "peak_current")]
    for column, label, name in panels:
        fig, ax = plt.subplots(figsize=(10, 5.4))
        for _, key, title, color, marker in CIRCUITS:
            part = table[table["circuit"] == key].reset_index(drop=True)
            ax.plot(part.index, part[column], color=color, marker=marker, ms=8, lw=2, label=title)
            # Smallest tested capacitor that meets the ripple target
            passed = part[part["Ripple_pct"] <= RIPPLE_TARGET]
            if len(passed):
                ax.plot(passed.index[0], passed[column].iloc[0], "o", ms=19,
                        mfc="none", mec="#444", mew=1.4)
        ax.set_xticks(range(len(halfwave.CAPACITORS)), halfwave.CAPACITORS)
        ax.set(xlabel="Smoothing capacitor (µF)", ylabel=label)
        if column == "Ripple_pct":
            ax.set_yscale("log")
            ax.set_yticks([0.5, 1, 5, 10, 50, 100], ["0.5", "1", "5", "10", "50", "100"])
            ax.minorticks_off()
            ax.axhline(RIPPLE_TARGET, color="#666", ls="--", lw=1.2)
        else:
            ax.set_ylim(0, 46)
        ax.set_title("The circles mark the chosen capacitor for each circuit", loc="left", fontsize=11)
        ax.grid(color="#e6e6e6")
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        fig.legend(loc="lower center", ncol=3, frameon=False)
        fig.tight_layout(rect=(0, 0.07, 1, 1))
        fig.savefig(HERE / "figures" / f"comparison_{name}.png", dpi=160)

    ltspice_file = HERE.parents[2] / "1-rectifier" / "data" / "results.csv"
    if ltspice_file.exists():
        lt = pd.read_csv(ltspice_file)[["circuit", "C_uF", "Ripple_pct", "Ipeak_A"]]
        table = table.merge(lt, on=["circuit", "C_uF"], how="left", suffixes=("", "_LTspice"))
    print("Comparison of the three rectifiers")
    print(table.round(2).to_string(index=False))
    plt.show()


if __name__ == "__main__":
    main()
