#!/usr/bin/env python3
"""Fetch student score data from an API, compute averages, and plot a bar chart.

Source (public API):
    https://dummyjson.com/users?limit=6&select=firstName,age,height,weight

The script treats firstName as the student name and averages numeric fields
as a simple score calculation for the chart.
"""

import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  
import requests 

API_URL = "https://dummyjson.com/users?limit=6&select=firstName,age,height,weight"
OUTPUT_PATH = Path(__file__).parent / "outputs" / "test_scores.png"
TIMEOUT_SECONDS = 10


def load_data(url: str) -> dict[str, Any]:
    try:
        response = requests.get(url, timeout=TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        raise RuntimeError(f"HTTP request failed: {exc}") from exc
    if response.status_code != 200:
        raise RuntimeError(f"Unexpected status code: {response.status_code}")
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError("Response was not valid JSON.") from exc
    if not isinstance(payload, dict):
        raise RuntimeError("Malformed response: expected a JSON object.")
    return payload


def compute_averages(payload: dict[str, Any]) -> list[tuple[str, float]]:
    # Supports {"students": [{"name":..., "scores": {...}}]} or dummyjson {"users": [...]}.
    records = payload.get("students")
    name_key = "name"
    scores_key = "scores"
    if not isinstance(records, list):
        records = payload.get("users")
        name_key = "firstName"
        scores_key = None
    if not isinstance(records, list) or not records:
        raise RuntimeError("Malformed response: no student/user records found.")

    results: list[tuple[str, float]] = []
    for item in records:
        if not isinstance(item, dict):
            continue
        name = item.get(name_key)
        if not isinstance(name, str) or not name.strip():
            continue
        if scores_key:
            scores = item.get(scores_key)
            values_raw = scores.values() if isinstance(scores, dict) else []
        else:
            values_raw = [v for k, v in item.items() if k not in {"id", name_key}]
        numeric = [float(v) for v in values_raw if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if not numeric:
            continue
        results.append((name.strip(), round(sum(numeric) / len(numeric), 2)))
    if not results:
        raise RuntimeError("No valid numeric score records found.")
    return results


def plot_averages(averages: list[tuple[str, float]], output_path: Path) -> float:
    names = [name for name, _ in averages]
    values = [avg for _, avg in averages]
    overall = sum(values) / len(values)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(names, values, color="#4C78A8", edgecolor="#2F4B66")
    ax.axhline(overall, color="#D95F02", linestyle="--", linewidth=1.5, label=f"Overall avg: {overall:.2f}")
    ax.set_title("Average Scores by Student")
    ax.set_xlabel("Student")
    ax.set_ylabel("Average Score")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 1, f"{value:.1f}", ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)
    return overall


def main() -> int:
    try:
        payload = load_data(API_URL)
        averages = compute_averages(payload)
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    overall = plot_averages(averages, OUTPUT_PATH)
    print(f"Fetched data from: {API_URL}")
    print("Student averages:")
    for name, avg in averages:
        print(f"  - {name}: {avg:.2f}")
    print(f"Overall average: {overall:.2f}")
    print(f"Chart saved to: {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
