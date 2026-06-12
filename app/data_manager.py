"""
data_manager.py — CSV-based CRUD for vacation entries.

CSV schema: id, title, start_date, end_date, color, notes
"""

import csv
import uuid
from datetime import date, datetime
from pathlib import Path

CSV_PATH = Path(__file__).parent.parent / "vacations.csv"
FIELDNAMES = ["id", "title", "destination", "start_date", "end_date", "color", "notes"]
DATE_FMT = "%Y-%m-%d"


def _ensure_csv() -> None:
    """Create the CSV with headers if it doesn't exist yet."""
    if not CSV_PATH.exists():
        with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()


def _parse_date(s: str) -> date:
    return datetime.strptime(s, DATE_FMT).date()


def _fmt_date(d: date) -> str:
    return d.strftime(DATE_FMT)


def load_vacations() -> list[dict]:
    """Return all vacation entries as a list of dicts."""
    _ensure_csv()
    with CSV_PATH.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = []
        for row in reader:
            rows.append({
                "id": row["id"],
                "title": row["title"],
                "destination": row.get("destination", ""),
                "start_date": _parse_date(row["start_date"]),
                "end_date": _parse_date(row["end_date"]),
                "color": row["color"],
                "notes": row.get("notes", ""),
            })
    return rows


def save_vacations(vacations: list[dict]) -> None:
    """Overwrite the CSV with the given list of vacation dicts."""
    _ensure_csv()
    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for v in vacations:
            writer.writerow({
                "id": v["id"],
                "title": v["title"],
                "destination": v.get("destination", ""),
                "start_date": _fmt_date(v["start_date"]),
                "end_date": _fmt_date(v["end_date"]),
                "color": v["color"],
                "notes": v.get("notes", ""),
            })


def add_vacation(entry: dict) -> dict:
    """Add a new vacation entry (auto-assigns UUID). Returns the saved entry."""
    vacations = load_vacations()
    new_entry = dict(entry)
    new_entry["id"] = str(uuid.uuid4())
    vacations.append(new_entry)
    save_vacations(vacations)
    return new_entry


def update_vacation(entry_id: str, updated: dict) -> None:
    """Replace the vacation with the matching id."""
    vacations = load_vacations()
    for i, v in enumerate(vacations):
        if v["id"] == entry_id:
            vacations[i] = dict(updated)
            vacations[i]["id"] = entry_id
            break
    save_vacations(vacations)


def delete_vacation(entry_id: str) -> None:
    """Remove the vacation with the matching id."""
    vacations = load_vacations()
    vacations = [v for v in vacations if v["id"] != entry_id]
    save_vacations(vacations)


def get_date_vacation_map() -> dict[date, dict]:
    """
    Return a mapping of {date: vacation_entry} for every day covered by
    any vacation block. Used by calendar widgets for fast per-cell lookup.
    """
    vacations = load_vacations()
    mapping: dict[date, dict] = {}
    for v in vacations:
        current = v["start_date"]
        while current <= v["end_date"]:
            mapping[current] = v
            from datetime import timedelta
            current += timedelta(days=1)
    return mapping
