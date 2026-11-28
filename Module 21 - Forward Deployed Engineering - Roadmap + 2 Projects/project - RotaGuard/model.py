"""Domain-agnostic types. A customer = rules.yaml + people.csv + requests.jsonl.

Nothing here knows about nurses or pickers. A hospital and a dark store differ
only in their data files. That is the point of the engine (CASE_STUDY.md).
"""
import csv
import json
import pathlib
from datetime import date, timedelta
from typing import Annotated, Literal, Union

import yaml
from pydantic import BaseModel, Field

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
Weekday = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


class Shift(BaseModel):
    start: int  # hour of day, 0-23
    hours: int


class Coverage(BaseModel):
    min: int
    max: int | None = None


class Weights(BaseModel):
    request: int = 10      # one broken soft request ~ 10 hours off contract
    prefer: int = 2        # per shift against a stated shift preference
    hours_dev: int = 1     # per hour away from contract over the period
    fairness: int = 5      # per extra shift on the busiest person (per fair_shifts entry)
    overstaff: int = 1     # per person above the minimum
    change: int = 50       # repair only: per changed assignment


class Rules(BaseModel):
    name: str
    start_date: date
    days: int
    shifts: dict[str, Shift]
    coverage: dict[str, Coverage]
    coverage_overrides: dict[Weekday, dict[str, Coverage]] = {}
    skill_min: dict[str, dict[str, int]] = {}   # shift -> {skill: min people}
    min_rest_hours: int
    max_hours_per_week: int
    max_consecutive_days: int
    max_consecutive: dict[str, int] = {}        # shift -> max in a row
    fair_shifts: list[str] = []                 # shifts whose load should be spread ("weekend" = any Sat/Sun shift)
    weights: Weights = Weights()

    def date(self, d: int) -> date:
        return self.start_date + timedelta(days=d)

    def weekday(self, d: int) -> str:
        return WEEKDAYS[self.date(d).weekday()]

    def day_index(self, x: date) -> int | None:
        i = (x - self.start_date).days
        return i if 0 <= i < self.days else None

    def cover(self, d: int, s: str) -> Coverage:
        return self.coverage_overrides.get(self.weekday(d), {}).get(s, self.coverage[s])


class Person(BaseModel):
    id: str
    name: str
    skills: list[str]
    contract_hours: int          # per week
    max_hours: int | None = None  # per week; falls back to Rules.max_hours_per_week
    shifts: list[str]            # shifts this person may work


# --- requests -> constraints -------------------------------------------------

class DayOff(BaseModel):
    """Not working on some dates/weekdays, optionally only some shifts. hard=True = approved leave."""
    type: Literal["day_off"] = "day_off"
    person: str
    dates: list[date] = []
    weekdays: list[Weekday] = []
    shifts: list[str] = []      # empty = the whole day
    hard: bool = False


class PreferShift(BaseModel):
    type: Literal["prefer_shift"] = "prefer_shift"
    person: str
    shift: str
    avoid: bool = False         # True = "no nights please"


class AvoidPairing(BaseModel):
    type: Literal["avoid_pairing"] = "avoid_pairing"
    person: str
    other: str
    shifts: list[str] = []      # empty = any shift


class Assign(BaseModel):
    type: Literal["assign"] = "assign"
    person: str
    date: date
    shift: str


Constraint = Annotated[Union[DayOff, PreferShift, AvoidPairing, Assign], Field(discriminator="type")]


class Request(BaseModel):
    id: str
    person: str | None          # None = sender not on this roster
    message: str
    status: Literal["ok", "ambiguous", "unknown_person", "unsupported"] = "ok"
    constraints: list[Constraint] = []


def day_off_days(c: DayOff, rules: Rules) -> list[int]:
    days = {rules.day_index(x) for x in c.dates} - {None}
    days |= {d for d in range(rules.days) if rules.weekday(d) in c.weekdays}
    return sorted(days)


def load_customer(folder: str | pathlib.Path):
    folder = pathlib.Path(folder)
    rules = Rules(**yaml.safe_load((folder / "rules.yaml").read_text()))
    with open(folder / "people.csv") as f:
        people = [Person(id=r["id"], name=r["name"], skills=[s for s in r["skills"].split(";") if s],
                         contract_hours=int(r["contract_hours"]),
                         max_hours=int(r["max_hours"]) if r["max_hours"] else None,
                         shifts=r["shifts"].split(";"))
                  for r in csv.DictReader(f)]
    requests = load_requests(folder / "requests.jsonl")
    return rules, people, requests


def load_requests(path: str | pathlib.Path) -> list[Request]:
    path = pathlib.Path(path)
    if not path.exists():
        return []
    return [Request(**json.loads(line)) for line in path.read_text().splitlines() if line.strip()]
