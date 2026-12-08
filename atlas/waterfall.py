"""Measured-observation plots for the native dashboard."""

import numpy as np

BG = "#070B14"
GRID = "#122238"
BORDER = "#34536A"
MUTED = "#91B2C7"
CYAN = "#78D0EB"
GOLD = "#F5C542"
CORAL = "#FF9A83"
MONO = ("DejaVu Sans Mono", 8)
COLORS = np.array([
    (15, 30, 65), (27, 55, 121), (34, 128, 174), (56, 179, 132),
    (204, 207, 84), (255, 154, 64), (255, 81, 60),
])


def grid(canvas, w, h, spacing=29):
    for x in range(0, w, spacing):
        canvas.create_line(x, 0, x, h, fill=GRID)
    for y in range(0, h, spacing):
        canvas.create_line(0, y, w, y, fill=GRID)
    canvas.create_rectangle(1, 1, w - 2, h - 2, outline=BORDER)


def waterfall(canvas, result, key, candidate):
    canvas.delete("all")
    w, h = canvas.winfo_width(), canvas.winfo_height()
    if min(w, h) < 100:
        return
    grid(canvas, w, h)
    if result is None:
        canvas.create_text(w / 2, h / 2, text="Awaiting a completed work unit", fill=MUTED, font=MONO)
        return
    preview = result[key]
    values = np.asarray(preview["values"], dtype=np.uint8)
    if values.ndim != 2 or not values.size:
        return

    # Preserve narrow peaks when combining stored overview bins for the mesh.
    bins = max(1, int(np.ceil(values.shape[1] / 84)))
    steps = max(1, int(np.ceil(values.shape[0] / 40)))
    grouped = np.maximum.reduceat(np.maximum.reduceat(values, np.arange(0, len(values), steps), axis=0),
                                 np.arange(0, values.shape[1], bins), axis=1)
    amplitude = (grouped.astype(float) / 255) ** 0.65
    rows, columns = amplitude.shape
    f = np.linspace(0, 1, columns)[None, :]
    z = np.linspace(0, 1, rows)[:, None]

    def project(frequency, depth, power=0):
        x = w * (0.32 - 0.25 * depth + frequency * (0.62 - 0.025 * depth))
        y = h * (0.36 + 0.33 * depth + frequency * (0.11 + 0.13 * depth) - power * 0.35)
        return x, y

    for level in np.linspace(0, 1, 6):
        points = [project(0, 1, level), project(0, 0, level), project(1, 0, level)]
        canvas.create_line(*(coord for point in points for coord in point), fill="#274455")
    for pos in np.linspace(0, 1, 11):
        for frequency, depth in ((pos, 0), (0, pos)):
            canvas.create_line(*project(frequency, depth), *project(frequency, depth, 1), fill="#274455")

    x, y = project(f, z, amplitude)
    vertices = np.stack((x, y), axis=-1).round().astype(int).tolist()
    tones = np.clip(amplitude * (len(COLORS) - 1), 0, len(COLORS) - 1)
    colors = np.stack([np.interp(tones, np.arange(len(COLORS)), channel) for channel in COLORS.T], axis=-1)
    if rows < 2 or columns < 2:
        for i, row in enumerate(vertices):
            for j, (px, py) in enumerate(row):
                color = "#%02x%02x%02x" % tuple(colors[i, j].astype(int))
                canvas.create_oval(px - 2, py - 2, px + 2, py + 2, fill=color, outline="")
    else:
        tones = (colors[:-1, :-1] + colors[1:, :-1] + colors[:-1, 1:] + colors[1:, 1:]) / 4
        fills = (tones * 0.45).astype(int).tolist()
        wires = (tones * 0.68 + (10, 20, 25)).astype(int).tolist()
        for row, (back, front) in enumerate(zip(vertices, vertices[1:])):
            for col in range(columns - 1):
                canvas.create_polygon(*back[col], *back[col + 1], *front[col + 1], *front[col],
                                      fill="#%02x%02x%02x" % tuple(fills[row][col]),
                                      outline="#%02x%02x%02x" % tuple(wires[row][col]))

    start, stop = preview["offset"], preview["stop"]
    for fraction in (0, 0.5, 1):
        x, y = project(fraction, 1)
        frequency = result["first_mhz"] + (start + fraction * (stop - start - 1)) * result["step_mhz"]
        canvas.create_line(x, y, x + 5, y + 9, fill=MUTED)
        canvas.create_text(x + 5, y + 12, text=f"{frequency:.3f}", anchor="n", fill=MUTED, font=MONO)
    seconds = (preview["sample_count"] - 1) * result["sample_s"]
    canvas.create_text(13, h - 16, text=f"TIME  0–{seconds:.0f} s", anchor="w", fill=MUTED, font=MONO)
    canvas.create_text(w - 13, h - 16, text="FREQUENCY  MHz", anchor="e", fill=MUTED, font=MONO)
    for index, rgb in enumerate(COLORS):
        x = 14 + 9 * index
        canvas.create_rectangle(x, 15, x + 9, 20, fill="#%02x%02x%02x" % tuple(rgb), outline="")
    canvas.create_text(85, 17, text="RELATIVE POWER", anchor="w", fill=MUTED, font=MONO)

    if candidate is None:
        return
    relative = candidate["channel"] - result["start_channel"]
    if not start <= relative < stop or (key == "off_preview" and not candidate["also_in_reference"]):
        return
    raw_col = (relative - start) // max(1, int(np.ceil((stop - start) / 128)))
    col = min(columns - 1, raw_col // bins)
    row = int(np.argmax(amplitude[:, col]))
    px, py = vertices[row][col]
    marker_color = CORAL if candidate["also_in_reference"] else GOLD
    radius = 19
    for dx in (-1, 1):
        for dy in (-1, 1):
            xx, yy = px + dx * radius, py + dy * radius
            canvas.create_line(xx - dx * 8, yy, xx, yy, xx, yy - dy * 8, fill=marker_color, width=2)
    canvas.create_line(px - 8, py, px + 8, py, fill=marker_color)
    canvas.create_line(px, py - 8, px, py + 8, fill=marker_color)
    label_x = min(max(px, 125), w - 125)
    label_y = max(py - 38, 42)
    canvas.create_line(px, py - radius, label_x, label_y + 9, fill=marker_color)
    text = ("OFF-TARGET MATCH" if candidate["also_in_reference"]
            else "PYTORCH FLAG" if candidate.get("ml_only") else "FLAGGED CHANNEL")
    caption = canvas.create_text(label_x, label_y, text=f"{text}  {candidate['frequency_mhz']:.3f} MHz",
                                 fill=marker_color, font=MONO)
    left, top, right, bottom = canvas.bbox(caption)
    box = canvas.create_rectangle(left - 5, top - 3, right + 5, bottom + 3, outline=marker_color, fill=BG)
    canvas.tag_lower(box, caption)


def diagnostic(canvas, result, key, by_frequency):
    canvas.delete("all")
    w, h = canvas.winfo_width(), canvas.winfo_height()
    if min(w, h) < 20:
        return
    grid(canvas, w, h, 22)
    if result is None:
        canvas.create_text(w / 2, h / 2, text="No data", fill=MUTED, font=MONO)
        return
    values = np.asarray(result[key]["values"], dtype=float)
    if values.ndim != 2 or not values.size:
        return
    if by_frequency:
        series = values.mean(axis=0)
        color = CYAN if key == "on_preview" else GOLD
    else:
        # A robust time profile is readable even when a narrowband carrier saturates.
        series = np.quantile(values, 0.90, axis=1)
        color = CYAN if key == "on_preview" else GOLD
    if not by_frequency and len(series):
        low, high = float(series.min()), float(series.max())
        scaled = (series - low) / (high - low) if high > low else np.full(len(series), .5)
    else:
        scaled = (series / 255) ** 0.65
    y = h - 8 - (h - 16) * scaled
    x = np.linspace(7, w - 7, len(series))
    if len(series) > 1:
        points = np.column_stack((x, y)).ravel().tolist()
        canvas.create_polygon(7, h - 7, *points, w - 7, h - 7, fill="#112735", outline="")
        canvas.create_line(*points, fill=color)
    else:
        canvas.create_oval(x[0] - 2, y[0] - 2, x[0] + 2, y[0] + 2, fill=color, outline="")
