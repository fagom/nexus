## 1
A figure is the canvas and an axes is one plot inside it. `plt.subplots(1, 2)` gives two side by side. Calling methods on `ax` is clearer than the global `plt` functions once there is more than one chart, and each function can accept an `ax` to draw on.

## 2
Choose the form by the question: a line for change over time, bars to compare categories, a histogram for a distribution and a scatter for a relationship. Bar charts should start at zero. With hundreds of thousands of points, use transparency or bin them first.

## 3
`ax.set_title`, `set_xlabel`, `set_ylabel` and `ax.legend()` say what the reader is looking at, with units. Call `fig.savefig("sales.png", dpi=150, bbox_inches="tight")` to keep it. Do not rely on colour alone, since some readers cannot tell red from green.
