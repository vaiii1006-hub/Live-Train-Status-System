"""
models.py
---------
Core domain models for Stations, Stops along a route, and PNR Records.
Designed to be "dumb" data containers without input/output side effects.
"""

from __future__ import annotations

import datetime
import random
from typing import Optional, Any, Literal

from exception import BookingError  # Fixed: exception -> exceptions


# ==============================================================================
# Station Model
# ==============================================================================

class Station:
    """
    Represents a railway station.
    __slots__ restricts attribute creation -> saves memory across many instances.
    """

    __slots__ = (
        "code",
        "name",
        "city",
        "state",
        "zone",
        "platforms",
        "elevation_m",
    )

    def __init__(  # Fixed: ___init___ -> __init__
        self,
        code: str,
        name: str,
        city: str,
        state: str,
        zone: Any,
        platforms: int = 1,
        elevation_m: int = 0,
    ) -> None:
        if not code:
            raise ValueError("Station code cannot be empty")
        if platforms <= 0:
            raise ValueError(f"Station {code}: platforms must be positive")

        self.code = code.upper()
        self.name = name
        self.city = city
        self.state = state
        self.zone = zone
        self.platforms = platforms
        self.elevation_m = elevation_m

    # Dunder methods

    def __repr__(self) -> str:
        return f"Station({self.code!r}, {self.name!r})"

    def __str__(self) -> str:
        return f"{self.name} [{self.code}] - {self.city}, {self.state}"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Station) and self.code == other.code

    def __hash__(self) -> int:
        return hash(self.code)

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Station):
            return NotImplemented
        return self.name < other.name

    # Display Helpers

    def brief(self) -> str:
        return f"{self.code:<6} {self.name:<28} {self.city}"

    def summary(self) -> str:
        zone_val = self.zone.value if hasattr(self.zone, "value") else str(self.zone)
        return (
            f"  Name     : {self.name} [{self.code}]\n"
            f"  City     : {self.city}, {self.state}\n"
            f"  Zone     : {zone_val}\n"
            f"  Platforms: {self.platforms}\n"
            f"  Elevation: {self.elevation_m}m"
        )


# ==============================================================================
# Stop Model
# ==============================================================================

class Stop:
    """A single scheduled halt in a train's journey."""

    __slots__ = (
        "station",
        "_arr_str",
        "_dep_str",
        "km",
        "day",
        "platform",
        "halt_min",
        "actual_arrival",
        "actual_departure",
        "passed",
    )

    def __init__(  # Fixed: ___init___ -> __init__
        self,
        station: Station,
        arr_str: str,
        dep_str: str,
        km: float,
        day: int = 1,
        platform: int = 1,
    ) -> None:
        if km < 0:
            raise ValueError("distance (km) cannot be negative")
        if day < 1:
            raise ValueError("day number must be >= 1")
        if platform is not None and platform <= 0:
            raise ValueError("platform number must be positive")

        self.station: Station = station
        self._arr_str: str = arr_str
        self._dep_str: str = dep_str
        self.km: float = km
        self.day: int = day
        self.platform: int = platform
        self.halt_min: int = self._calc_halt()

        # Live fields, mutated by Train.refresh()
        self.actual_arrival: Optional[datetime.time] = None
        self.actual_departure: Optional[datetime.time] = None
        self.passed: bool = False

    @staticmethod
    def _parse(t_str: str) -> Optional[datetime.time]:
        if not t_str or t_str.startswith("-"):
            return None
        parts = t_str.split(":")
        return datetime.time(hour=int(parts[0]), minute=int(parts[1]))

    def _calc_halt(self) -> int:
        arr = self._parse(self._arr_str)
        dep = self._parse(self._dep_str)
        if arr and dep:
            today = datetime.date.today()
            a = datetime.datetime.combine(today, arr)
            d = datetime.datetime.combine(today, dep)
            diff = int((d - a).total_seconds() // 60)
            if diff < 0:
                diff += 24 * 60  # halt crossed midnight
            return diff
        return 0

    @property
    def arr_str(self) -> str:
        return self._arr_str

    @property
    def dep_str(self) -> str:
        return self._dep_str

    @property
    def scheduled_arr(self) -> Optional[datetime.time]:
        return self._parse(self._arr_str)

    @property
    def scheduled_dep(self) -> Optional[datetime.time]:
        return self._parse(self._dep_str)

    @property
    def is_origin(self) -> bool:
        return self._arr_str.startswith("-")

    @property
    def is_terminus(self) -> bool:
        return self._dep_str.startswith("-")

    def scheduled_datetime(
        self, journey_start_date: datetime.date, use_departure: bool = False
    ) -> datetime.datetime:
        t = (
            self.scheduled_dep if (use_departure and self.scheduled_dep)
            else (self.scheduled_arr or self.scheduled_dep or datetime.time(0, 0))
        )
        base = datetime.datetime.combine(journey_start_date, t)
        return base + datetime.timedelta(days=self.day - 1)

    # Dunder methods

    def __repr__(self) -> str:
        return f"Stop({self.station.code}, arr={self._arr_str}, dep={self._dep_str}, {self.km}km)"

    def __str__(self) -> str:
        arr = self._arr_str.rjust(5)
        dep = self._dep_str.rjust(5)
        halt = f"{self.halt_min}m" if self.halt_min else "-"
        flag = "◄" if self.passed else " "
        return (
            f"{flag} {self.station.code:<6} {self.station.name:<26} "
            f"Day {self.day:<2} {arr:>5} {dep:>5} {halt:<5} PF:{self.platform:<2} {self.km:>7.1f} km"
        )

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, Stop)
            and self.station == other.station
            and self.km == other.km
        )

    def __hash__(self) -> int:
        return hash((self.station.code, self.km))


# ==============================================================================
# PNR Record Model
# ==============================================================================

class PNRRecord:
    """Simulated PNR booking record."""

    STATUSES = ("CNF", "RAC", "WL", "PQWL", "GNWL", "CAN")

    _CONFIRMED_CAPACITY = 64
    _RAC_CAPACITY = 10
    _WL_CAPACITY = 20
    _existing_pnrs: set[str] = set()

    def __init__(  # Fixed: ___init___ -> __init__
        self,
        train: Any,
        from_stn: Station,
        to_stn: Station,
        coach_class: Any = "Sleeper (SL)",
        passengers: int = 1,
    ) -> None:
        if passengers <= 0:
            raise BookingError("Passenger count must be at least 1")

        self.pnr: str = self._gen_unique_pnr()
        self.train: Any = train
        self.from_stn: Station = from_stn
        self.to_stn: Station = to_stn
        self.coach_class: Any = coach_class
        self.passengers: int = passengers
        self.booked_on: str = datetime.date.today().isoformat()
        self.fare: float = self._estimate_fare()

        self.status, self.coach_no, self.berth_nos = self._simulate_booking()

    # Internals

    @classmethod
    def _gen_unique_pnr(cls) -> str:
        """10-digit numeric PNR, first digit non-zero, collision-checked."""
        while True:
            pnr = str(random.randint(1, 9)) + "".join(
                random.choices("0123456789", k=9)
            )
            if pnr not in cls._existing_pnrs:
                cls._existing_pnrs.add(pnr)
                return pnr

    def _estimate_fare(self) -> float:
        """Rough fare model based on distance, coach class multiplier, and passenger count."""
        total_dist = getattr(self.train, "total_distance", 500.0)
        distance: float = max(total_dist, 1.0)
        
        class_key = (
            self.coach_class.value
            if hasattr(self.coach_class, "value")
            else str(self.coach_class)
        )

        rates = {
            "Sleeper (SL)": 0.85,
            "3rd AC (3A)": 2.10,
            "2nd AC (2A)": 3.00,
            "1st AC (1A)": 4.80,
            "Chair Car (CC)": 1.60,
            "Executive Chair (EC)": 2.80,
            "General (GN)": 0.40,
            "SL": 0.85,
            "3A": 2.10,
            "2A": 3.00,
            "1A": 4.80,
            "CC": 1.60,
            "EC": 2.80,
            "GEN": 0.40,
        }
        rate_per_km = rates.get(class_key, 1.0)
        fare_per_passenger = (distance * rate_per_km) + 30.0
        return round(fare_per_passenger, 2) * self.passengers

    def _simulate_booking(self) -> tuple[str, str, list[str]]:
        """Assign status/coach/berths based on simulated occupancy."""
        already_taken = random.randint(
            0, self._CONFIRMED_CAPACITY + self._RAC_CAPACITY + self._WL_CAPACITY
        )
        coach_no = random.choice(["S1", "S2", "S3", "B1", "B2", "A1"])
        positions = ["LB", "MB", "UB", "SL", "SU"]

        if already_taken < self._CONFIRMED_CAPACITY:
            status = "CNF"
            berths = [
                f"{random.randint(1, 72)}{random.choice(positions)}"
                for _ in range(self.passengers)
            ]
        elif already_taken < self._CONFIRMED_CAPACITY + self._RAC_CAPACITY:
            status = "RAC"
            berths = [f"RAC-{i + 1}" for i in range(self.passengers)]
        else:
            wl_pos = already_taken - (self._CONFIRMED_CAPACITY + self._RAC_CAPACITY) + 1
            status = f"WL/{wl_pos}"
            coach_no = "NONE"
            berths = ["Pending"] * self.passengers

        return status, coach_no, berths

    # Display

    def __str__(self) -> str:
        berths_str = ", ".join(self.berth_nos)
        class_val = (
            self.coach_class.value
            if hasattr(self.coach_class, "value")
            else str(self.coach_class)
        )
        train_num = getattr(self.train, "number", "N/A")
        train_name = getattr(self.train, "name", "N/A")

        return (
            f"\n {'—' * 52}\n"
            f" PNR Number     : {self.pnr}\n"
            f" Train          : {train_num} {train_name}\n"
            f" From -> To     : {self.from_stn.code} -> {self.to_stn.code}\n"
            f" Class          : {class_val}\n"
            f" Passengers     : {self.passengers}\n"
            f" Coach / Berth  : {self.coach_no} = {berths_str}\n"
            f" Fare           : Rs.{self.fare:.2f}\n"
            f" Booking Status : {self.status}\n"
            f" Booked On      : {self.booked_on}\n"
            f" {'—' * 52}"
        )

    def __repr__(self) -> str:
        train_num = getattr(self.train, "number", "N/A")
        return f"PNRRecord(pnr={self.pnr!r}, train={train_num!r}, status={self.status!r})"