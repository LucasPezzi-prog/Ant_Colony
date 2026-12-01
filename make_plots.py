"""Create ant-colony experiment plots from ant_data.csv."""

import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

FOLDER = Path(__file__).parent

# Read the CSV and group measurements from the same run.
runs = defaultdict(list)
with (FOLDER / "data" / "ant_data.csv").open(newline="") as file:
    for row in csv.DictReader(file):
        runs[row["run"]].append(row)

# Keep completed experiments only. Use each run's FIRST pheromone
# setting because the reset button may relabel the final saved row.
completed = defaultdict(dict)
seed_order = []
for rows in runs.values():
    seed = rows[0]["map_seed"]
    if seed not in seed_order:
        seed_order.append(seed)

    final = rows[-1]
    if int(final["delivered"]) != 600 or int(final["food_remaining"]) != 0:
        continue

    mode = rows[0]["pheromones"]  # "True" or "False"
    speeds = {float(row["speed"]) for row in rows}
    completed[seed][mode] = {
        "time": float(final["seconds"]),
        "rows": rows,
        "speeds": speeds,
    }

# Save a straightforward summary, including the excluded first map.
summary = []
valid = []
for i, seed in enumerate(seed_order, 1):
    pair = completed[seed]
    on = pair.get("True")
    off = pair.get("False")
    comparable = (on is not None and off is not None
                  and len(on["speeds"]) == 1
                  and len(off["speeds"]) == 1
                  and on["speeds"] == off["speeds"])
    summary.append({
        "map": f"Map {i}", "map_seed": seed,
        "on_completion_seconds": on["time"] if on else "",
        "off_completion_seconds": off["time"] if off else "",
        "controlled_pair": "Yes" if comparable else "No",
        "note": "" if comparable else "Mixed speed or missing completed run",
    })
    if comparable:
        valid.append((f"Map {i}", on, off))

with (FOLDER / "data" / "results_summary.csv").open("w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=summary[0].keys())
    writer.writeheader()
    writer.writerows(summary)

if not valid:
    raise SystemExit("No completed, comparable ON/OFF map pairs were found.")

# Figure 1: How long did each map take to finish collecting all 600 units?
labels = [label for label, on, off in valid]
x = np.arange(len(labels))
plt.figure(figsize=(8, 4.8))
bars_on = plt.bar(x - 0.18, [on["time"] for _, on, off in valid],
                  width=0.36, label="Pheromones ON")
bars_off = plt.bar(x + 0.18, [off["time"] for _, on, off in valid],
                   width=0.36, label="Pheromones OFF")
plt.bar_label(bars_on, fmt="%.1f s", padding=3, fontsize=10)
plt.bar_label(bars_off, fmt="%.1f s", padding=3, fontsize=10)
plt.xticks(x, labels)
plt.ylabel("Completion time (seconds)")
plt.title("Time to deliver all 600 food units")
plt.legend(frameon=False)
plt.ylim(0, max(off["time"] for _, on, off in valid) * 1.20)
plt.grid(axis="y", alpha=0.2)
plt.gca().set_axisbelow(True)
plt.savefig(FOLDER / "figures" / "figure1_completion_times.png", dpi=200, bbox_inches="tight")
plt.close()

# Figure 2: Average cumulative delivered food as the simulations progressed.
# np.interp estimates delivery totals at the same 5-second checkpoints.
def food_curve(rows, times):
    recorded = {}
    for row in rows:
        t = float(row["seconds"])
        recorded[t] = int(row["delivered"])
    xs = sorted(recorded)
    ys = [recorded[t] for t in xs]
    return np.interp(times, xs, ys)

end_time = int(np.ceil(max(off["time"] for _, on, off in valid) / 5) * 5)
times = np.arange(0, end_time + 1, 5)
for mode, index in [("Pheromones ON", 1), ("Pheromones OFF", 2)]:
    curves = [food_curve(pair[index]["rows"], times) for pair in valid]
    avg = np.mean(curves, axis=0)
    plt.plot(times, avg, linewidth=2.5, label=mode)
plt.xlabel("Simulation time (seconds)")
plt.ylabel("Average food units delivered")
plt.title("Average cumulative food delivery across comparable maps")
plt.ylim(0, 630)
plt.xlim(0, end_time)
plt.legend(frameon=False)
plt.grid(alpha=0.22)
plt.savefig(FOLDER / "figures" / "figure2_food_over_time.png", dpi=200, bbox_inches="tight")
plt.close()

on_average = np.mean([on["time"] for _, on, off in valid])
off_average = np.mean([off["time"] for _, on, off in valid])
print(f"Comparable paired maps: {len(valid)}")
print(f"Average completion time ON: {on_average:.2f} seconds")
print(f"Average completion time OFF: {off_average:.2f} seconds")
print(f"Time reduction: {(off_average - on_average) / off_average * 100:.1f}%")
print("Generated figure1_completion_times.png, figure2_food_over_time.png, results_summary.csv")
