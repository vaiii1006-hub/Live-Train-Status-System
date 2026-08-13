"""
database.py
-----------
In-memory seed data only - no files, no DB. build_database() creates all
Station objects and all Train objects (which self-register into
Train._registry via their constructor) and returns the station dict for
the CLI layer to use directly.
"""

from __future__ import annotations

from typing import Any
from models import Station, Stop
from train import Train
from rail_enum import Zone, TrainType, CoachClass


def build_database() -> dict[str, Station]:
    """
    Creates all stations and trains in memory.
    Returns station dict (code -> Station) for CLI use.
    """
    Train.reset_registry()

    # --- Stations -------------------------------------------------------------
    raw: list[tuple[Any, ...]] = [
        ("NDLS", "New Delhi", "New Delhi", "Delhi", Zone.NR, 16, 213),
        ("CNB", "Kanpur Central", "Kanpur", "UP", Zone.NR, 10, 126),
        ("ALD", "Prayagraj Jn", "Prayagraj", "UP", Zone.NR, 6, 98),
        ("MGS", "Mughal Sarai Jn", "Varanasi", "UP", Zone.ER, 8, 84),
        ("PNBE", "Patna Jn", "Patna", "Bihar", Zone.ER, 10, 53),
        ("HWH", "Howrah Jn", "Kolkata", "WB", Zone.ER, 23, 6),
        ("MAS", "Chennai Central", "Chennai", "TN", Zone.SR, 12, 7),
        ("SBC", "KSR Bengaluru", "Bengaluru", "Karnataka", Zone.SR, 10, 920),
        ("BCT", "Mumbai Central", "Mumbai", "Maharashtra", Zone.WR, 7, 11),
        ("PUNE", "Pune Jn", "Pune", "Maharashtra", Zone.CR, 6, 559),
        ("SC", "Secunderabad Jn", "Hyderabad", "Telangana", Zone.SCR, 10, 530),
        ("NGP", "Nagpur Jn", "Nagpur", "Maharashtra", Zone.CR, 8, 310),
        ("BPL", "Bhopal Jn", "Bhopal", "MP", Zone.WR, 5, 497),
        ("JP", "Jaipur Jn", "Jaipur", "Rajasthan", Zone.NR, 6, 431),
        ("ADI", "Ahmedabad Jn", "Ahmedabad", "Gujarat", Zone.WR, 7, 55),
        ("LKO", "Lucknow NR", "Lucknow", "UP", Zone.NR, 8, 111),
        ("GHY", "Guwahati", "Guwahati", "Assam", Zone.NER, 5, 55),
        ("VSKP", "Visakhapatnam", "Vizag", "AP", Zone.SCR, 6, 11),
    ]

    stations: dict[str, Station] = {
        code: Station(
            code=code,
            name=name,
            city=city,
            state=state,
            zone=zone,
            platforms=platforms,
            elevation_m=dist,
        )
        for code, name, city, state, zone, platforms, dist in raw
    }
    S: dict[str, Station] = stations  # alias

    # --- Helper ---------------------------------------------------------------
    def mk(num, name, ttype, zone, classes, stop_data) -> Train:
        t = Train(
            number=num,
            name=name,
            train_type=ttype,
            zone=zone,
            coach_classes=classes,
        )
        for code, arr, dep, km, day, pf in stop_data:
            t.add_stop(
                stop=Stop(
                    station=S[code],
                    arr_str=arr,
                    dep_str=dep,
                    km=km,
                    day=day,
                    platform=pf,
                )
            )
        t.refresh()
        return t

    # --- 5 Trains -------------------------------------------------------------
    # 1. Howrah Rajdhani Express
    mk(
        num="12302",
        name="Howrah Rajdhani Express",
        ttype=TrainType.RAJDHANI,
        zone=Zone.NR,
        classes=[CoachClass.AC1, CoachClass.AC2, CoachClass.AC3],
        stop_data=[
            ("NDLS", "--:--", "17:05", 0.0, 1, 3),
            ("CNB", "21:10", "21:20", 449.0, 1, 2),
            ("ALD", "23:20", "23:30", 634.0, 1, 1),
            ("MGS", "01:05", "01:15", 793.0, 2, 4),
            ("PNBE", "03:00", "03:15", 994.0, 2, 2),
            ("HWH", "09:55", "--:--", 1450.0, 2, 8),
        ],
    )

    # 2. Bhopal Shatabdi Express
    mk(
        num="12001",
        name="Bhopal Shatabdi Express",
        ttype=TrainType.SHATABDI,
        zone=Zone.NR,
        classes=[CoachClass.EC, CoachClass.CC],
        stop_data=[
            ("NDLS", "--:--", "06:00", 0.0, 1, 1),
            ("CNB", "09:45", "09:50", 449.0, 1, 3),
            ("LKO", "11:00", "11:05", 571.0, 1, 2),
            ("BPL", "18:30", "--:--", 902.0, 1, 5),
        ],
    )

    # 3. Mumbai Duronto Express
    mk(
        num="12221",
        name="Mumbai Duronto Express",
        ttype=TrainType.DURONTO,
        zone=Zone.WR,
        classes=[CoachClass.AC1, CoachClass.AC2, CoachClass.AC3, CoachClass.SL],
        stop_data=[
            ("BCT", "--:--", "23:00", 0.0, 1, 1),
            ("PUNE", "02:00", "02:10", 192.0, 2, 3),
            ("SC", "11:00", "11:15", 711.0, 2, 6),
            ("NGP", "18:45", "19:00", 1052.0, 2, 2),
            ("NDLS", "08:15", "--:--", 1447.0, 3, 4),
        ],
    )

    # 4. Chennai Mail
    mk(
        num="12658",
        name="Chennai Mail",
        ttype=TrainType.EXPRESS,
        zone=Zone.SR,
        classes=[CoachClass.SL, CoachClass.AC3, CoachClass.AC2, CoachClass.GEN],
        stop_data=[
            ("MAS", "--:--", "22:00", 0.0, 1, 3),
            ("VSKP", "09:15", "09:30", 800.0, 2, 2),
            ("SC", "16:45", "17:00", 1096.0, 2, 5),
            ("NGP", "23:30", "23:45", 1437.0, 2, 1),
            ("NDLS", "20:00", "--:--", 2180.0, 3, 7),
        ],
    )

    # 5. Amritsar Express
    mk(
        num="12483",
        name="Amritsar Express",
        ttype=TrainType.SUPERFAST,
        zone=Zone.NR,
        classes=[CoachClass.SL, CoachClass.AC3, CoachClass.GEN],
        stop_data=[
            ("BCT", "--:--", "11:00", 0.0, 1, 2),
            ("ADI", "14:00", "14:15", 493.0, 1, 4),
            ("JP", "20:30", "20:45", 987.0, 1, 3),
            ("NDLS", "00:30", "00:45", 1425.0, 2, 6),
            ("LKO", "06:15", "06:30", 1747.0, 2, 1),
        ],
    )

    return stations