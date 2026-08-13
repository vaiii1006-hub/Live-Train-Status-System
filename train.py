'''
The Train class: holds a schedule(list of stop), tracks live status etc
'''

from __future__ import annotations

import datetime
import functools
import random
import threading
from typing import Any, Callable, Generator, Optional, TypeVar, cast

# Fixed imports to match standard project filenames
from logging_config import logger
from trackable import Trackable
from rail_enum import TrainStatus
from exception import TrainNotFoundError, StationNotFoundError, InvalidRouteError

# TypeVar helper for decorator typing compatibility
F = TypeVar("F", bound=Callable[..., Any])


def timed_update(func: F) -> F:
    """Decorator — records a last-update timestamp on the object after
    the wrapped method runs. Demonstrates decorator usage on refresh()."""

    @functools.wraps(func)
    def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
        result: Any = func(self, *args, **kwargs)
        self._last_updated = datetime.datetime.now()
        return result

    return cast(F, wrapper)


class Train(Trackable):

    _registry: dict[str, "Train"] = {}  # class-level: number -> Train

    def __init__(self, number: str, name: str, train_type: str,
                 zone: str, coach_classes: list[Any]) -> None:
        if not number or not name:
            raise ValueError("Train number and name are required")

        self.number: str = number
        self.name: str = name
        self.train_type: str = train_type
        self.zone: str = zone
        self.coach_classes: list[Any] = coach_classes
        self._stops: list[Any] = []  # List[Stop], avoiding circular import typing
        self._cur_idx = 0
        self._delay_min = 0
        self._status: Any = TrainStatus.NOT_STARTED
        self._last_updated: Optional[datetime.datetime] = None
        self._cancelled = False
        self.journey_start_date: datetime.date = datetime.date.today()
        self._it_idx = 0

        # Guards _cur_idx / _delay_min / _status / _cancelled / _last_updated,
        # since LiveTracker's background thread and the main thread (e.g.
        # "Live board" menu option) can both call refresh() concurrently.
        self._lock: threading.Lock = threading.Lock()

        Train._registry[number] = self

    # — stop management
    def add_stop(self, stop: Any) -> None:
        self._stops.append(stop)

    # — properties
    @property
    def origin(self) -> Any | None:
        return self._stops[0] if self._stops else None

    @property
    def destination(self) -> Any | None:
        return self._stops[-1] if self._stops else None

    @property
    def total_distance(self) -> float:
        return float(self._stops[-1].km) if self._stops else 0.0

    @property
    def total_stops(self) -> int:
        return len(self._stops)

    @property
    def current_stop(self) -> Any | None:
        with self._lock:
            idx: int = self._cur_idx
            return self._stops[idx] if self._stops else None

    @property
    def next_stop(self) -> Any | None:
        with self._lock:
            idx: int = self._cur_idx
            nxt: int = idx + 1
            return self._stops[nxt] if nxt < len(self._stops) else None

    @property
    def is_cancelled(self) -> bool:
        return self._cancelled

    @property
    def last_updated(self) -> datetime.datetime | None:
        return self._last_updated

    # — Trackable interface (Task 3) —
    def get_current_location(self) -> str:
        cur: Any | None = self.current_stop
        return str(cur.station.name) if cur else "Unknown"

    def get_delay_minutes(self) -> int:
        with self._lock:
            return self._delay_min

    def get_status(self) -> str:
        with self._lock:
            if hasattr(self._status, "value"):
                return str(self._status.value)
            return str(self._status)

    @timed_update
    def refresh(self) -> None:
        """Simulate a real-time GPS/API update (Task 4).

        Steps:
            1. If cancelled, short-circuit to CANCELLED status.
            2. Walk forward from the current stop to find the furthest stop
               whose scheduled departure (adjusted for accumulated delay)
               is now in the past — that's where the train currently is.
               This never walks backward, so a train can't "un-arrive".
            3. Mark all stops up to (but not including) the current one as
               passed.
            4. Apply a small random delay drift, then recompute status.
        """
        with self._lock:
            if self._cancelled:
                self._status = TrainStatus.CANCELLED
                return

            if not self._stops:
                return

            now: datetime.datetime = datetime.datetime.now()

            idx: int = self._cur_idx
            for i in range(idx, len(self._stops)):
                stop: Any = self._stops[i]
                scheduled: Any = stop.scheduled_datetime(
                    self.journey_start_date, use_departure=True
                )
                effective: Any = scheduled + datetime.timedelta(minutes=self._delay_min)
                if effective <= now:
                    idx = i
                else:
                    break

            self._cur_idx = idx

            # mark passed flags up to (not including) current stop
            for i, stop in enumerate(self._stops):
                stop.passed = i < self._cur_idx

            # simulate delay drift - small jitter most of the time,
            # occasional bigger swing, can go negative (early) too
            drift: int = random.choice([-3, -2, -1, 0, 1, 1, 2, 3, 5, -5])
            self._delay_min = max(-15, self._delay_min + drift)

            # recompute status
            if self._cur_idx == len(self._stops) - 1:
                term_time: Any = self._stops[-1].scheduled_datetime(
                    self.journey_start_date, use_departure=True
                )
                if datetime.datetime.now() >= term_time + datetime.timedelta(minutes=self._delay_min):
                    self._status = TrainStatus.ARRIVED
                else:
                    self._status = self._status_from_delay(self._delay_min)
            elif self._cur_idx == 0 and datetime.datetime.now() < self._stops[0].scheduled_datetime(self.journey_start_date):
                self._status = TrainStatus.NOT_STARTED
            else:
                self._status = self._status_from_delay(self._delay_min)

            logger.debug(
                "train %s refreshed: idx=%d delay=%dmin status=%s",
                self.number, self._cur_idx, self._delay_min, self._status
            )

    @staticmethod
    def _status_from_delay(delay: int) -> Any:
        if delay > 5:
            return TrainStatus.LATE
        elif delay < -2:
            return TrainStatus.EARLY
        else:
            return TrainStatus.ON_TIME

    def cancel(self) -> str:
        with self._lock:
            self._cancelled = True
            self._status = TrainStatus.CANCELLED
            logger.info("Train %s has been cancelled.", self.number)
            return f"Train {self.number} has been cancelled."

    def upcoming_stops(self) -> Generator[Any, Any, None]:
        """Generator: yields stops from current position onward."""
        with self._lock:
            idx: int = self._cur_idx
            stops_to_yield = list(self._stops[idx:])
        for stop in stops_to_yield:
            yield stop

    def passed_stops(self) -> Generator[Any, Any, None]:
        """Generator: yields already-passed stops."""
        with self._lock:
            idx: int = self._cur_idx
            stops_to_yield = list(self._stops[:idx])
        for stop in stops_to_yield:
            yield stop

    def stops_between(self, from_code: str, to_code: str) -> Generator[Any, Any, None]:
        """Generator: yields stops within a sub-route (inclusive)."""
        codes: list[str] = [str(s.station.code) for s in self._stops]
        f_code = from_code.upper()
        t_code = to_code.upper()

        if f_code not in codes:
            raise StationNotFoundError(f"{from_code} is not on train {self.number}'s route")
        if t_code not in codes:
            raise StationNotFoundError(f"{to_code} is not on train {self.number}'s route")

        i: int = codes.index(f_code)
        j: int = codes.index(t_code)

        if i >= j:
            raise InvalidRouteError(
                f"{to_code} does not come after {from_code} on train {self.number}'s route"
            )

        yield from self._stops[i: j + 1]

    # — iterator protocol
    def __iter__(self) -> "Train":
        self._it_idx = 0
        return self

    def __next__(self) -> Any:
        if self._it_idx >= len(self._stops):
            raise StopIteration
        stop: Any = self._stops[self._it_idx]
        self._it_idx += 1
        return stop

    # — dunder
    def __len__(self) -> int:
        return len(self._stops)

    def __getitem__(self, idx: Any) -> Any:
        """train[0] -> first stop, train[-1] -> last stop, train[1:3] -> slice."""
        return self._stops[idx]

    def __contains__(self, station_code: str) -> bool:
        """'NDLS' in train -> True if that station is on the route."""
        return any(str(s.station.code) == station_code.upper() for s in self._stops)

    def __repr__(self) -> str:
        return (f"Train({self.number!r}, {self.name!r}, "
                f"stops={len(self._stops)})")

    def __str__(self) -> str:
        return (f"[{self.number}] {self.name} | "
                f"{self.train_type} | {self.zone}")

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Train) and self.number == other.number

    def __hash__(self) -> int:
        return hash(self.number)

    def live_summary(self) -> str:
        return (f"{self.number:<8} {self.name:<34} "
                f"{self.get_status():<22} "
                f"{self.format_delay(self.get_delay_minutes()):<16} "
                f"{self.get_current_location()}")

    @classmethod
    def find(cls, number: str) -> "Train":
        """Lookup train by number."""
        t: Train | None = cls._registry.get(number)
        if not t:
            raise TrainNotFoundError(f"Train {number!r} not found")
        return t

    @classmethod
    def search(cls, fragment: str) -> list[Train]:
        """Filter trains whose name or number contains fragment (case-insensitive)."""
        frag_lower: str = fragment.lower()
        frag_upper: str = fragment.upper()
        return [
            t for t in cls._registry.values()
            if frag_lower in t.name.lower() or frag_upper in t.number
        ]

    @classmethod
    def all_trains(cls) -> list[Train]:
        return list(cls._registry.values())

    @classmethod
    def trains_via(cls, station_code: str) -> list[Train]:
        """List trains passing through a given station (uses __contains__)."""
        code: str = station_code.upper()
        return [t for t in cls._registry.values() if code in t]

    @classmethod
    def reset_registry(cls) -> None:
        """Mostly useful for tests — clears all registered trains."""
        cls._registry.clear()

    @staticmethod
    def format_delay(minutes: int) -> str:
        if minutes == 0:
            return "On Time"
        h, m = divmod(abs(minutes), 60)
        tag: str = "Late" if minutes > 0 else "Early"
        if h:
            return f"{h}h {m}m {tag}"
        return f"{m}m {tag}"

    @staticmethod
    def minutes_to_hhmm(total_minutes: int) -> str:
        h, m = divmod(abs(total_minutes), 60)
        return f"{h:02d}:{m:02d}"