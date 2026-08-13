"""
menu.py
-------
All user-facing CLI interaction lives here: printing menus, reading and
validating input, and calling into Train / PNRRecord / LiveTracker /
database to do the actual work. Model classes never call print()/input()
directly – keeping that boundary clean means the core logic could be
reused behind a different interface (or unit tested) without change.
"""

from __future__ import annotations

import datetime
import time as time_module
from typing import Any

from logging_config import logger
from exception import (
    RailwayError,
    TrainNotFoundError,
    StationNotFoundError,
    InvalidRouteError,
    BookingError,
)
from train import Train
from models import PNRRecord
from tracker import LiveTracker
from rail_enum import CoachClass

W = 66
SEP = "=" * W
S2 = "-" * W


def hdr(title: str) -> None:
    print(f"\n{SEP}\n  {title}\n{SEP}")


def pause() -> None:
    input("\n  Press Enter to continue...")


# ------------------------------------------------------------------------------
# Display helpers
# ------------------------------------------------------------------------------

def print_live_board(train: Train) -> None:
    train.refresh()
    delay: int = train.get_delay_minutes()
    status: str = train.get_status()
    delay_str: str = Train.format_delay(minutes=delay)
    upd: str = (
        train.last_updated.strftime("%H:%M:%S")
        if train.last_updated
        else "-"
    )

    print(f"\n{SEP}")
    print(f"  LIVE STATUS  - {train.number} {train.name}")
    print(S2)
    print(f"  Type          : {train.train_type}")
    print(f"  Zone          : {train.zone}")
    print(
        f"  Route         : {train.origin.station.city} -> "
        f"{train.destination.station.city}"
    )
    print(f"  Total Stops   : {len(train)}")  # uses __len__
    print(f"  Total Distance: {train.total_distance:.0f} km")
    print(S2)
    print(f"  Current Pos   : {train.get_current_location()}")
    print(f"  Running Status: {status}")
    print(f"  Delay         : {delay_str}")

    if train.next_stop:
        ns: Any = train.next_stop
        print(
            f"  Next Station  : {ns.station.name} ({ns.station.code})  "
            f"Dep: {ns.dep_str}"
        )

    print(f"  Last Refreshed: {upd}")
    print(S2)
    classes: str = " | ".join([c.value if hasattr(c, 'value') else str(c) for c in train.coach_classes])
    print(f"  Classes       : {classes}")
    print(SEP)


def print_schedule(train: Train, upcoming_only: bool = False) -> None:
    label: str = "UPCOMING STOPS" if upcoming_only else "FULL SCHEDULE"
    hdr(title=f"{label} - {train.number} {train.name}")
    print(
        f"  {'STN':<6} {'STATION':<26} {'DAY':<5} "
        f"{'ARR':>5} {'DEP':>5} {'HALT':<5} {'PF':<4} {'DIST':>8}"
    )
    print("  " + S2)

    stops: list[Any] = (
        list(train.upcoming_stops()) if upcoming_only else list(train)
    )  # uses __iter__
    cur: Any | None = train.current_stop

    for stop in stops:
        marker: str = "◄" if stop == cur else " "
        print(f" {marker} {stop}")

    print(
        f"\n  Distance: {train.total_distance:.0f} km | "
        f"Stops: {train.total_stops}"
    )


# ------------------------------------------------------------------------------
# Main menu Loop
# ------------------------------------------------------------------------------

def main_menu(stations: dict) -> None:
    print(f"\n{'=' * W}")
    print("  🚄 INDIAN RAILWAYS - Live Train Status System")
    print("  Fully In-Memory Simulation")
    print(f"  {datetime.datetime.now().strftime('%A, %d %B %Y  %H:%M')}")
    print(f"{'=' * W}")

    print("\n  Trains loaded in system:")
    for t in Train.all_trains():
        print(f"   {t.number}  {t.name:<34} {t.get_status()}")

    while True:
        hdr(title="MAIN MENU")
        print("  [1] Search Train by Number")
        print("  [2] Search Train by Name / Number Fragment")
        print("  [3] All Trains - Live Board")
        print("  [4] Full Schedule")
        print("  [5] Upcoming Stops Only")
        print("  [6] Route Between Two Stations")
        print("  [7] Trains via a Station")
        print("  [8] Station Information")
        print("  [9] Book PNR (Simulation)")
        print("  [A] Live Auto-Refresh Tracker")
        print("  [0] Exit")

        choice: str = input("\n  ► Choice: ").strip().upper()

        try:
            if choice == "1":
                _opt_search_by_number()
            elif choice == "2":
                _opt_search_by_fragment()
            elif choice == "3":
                _opt_live_board()
            elif choice == "4":
                _opt_full_schedule()
            elif choice == "5":
                _opt_upcoming_stops()
            elif choice == "6":
                _opt_route_between(stations=stations)
            elif choice == "7":
                _opt_trains_via_station()
            elif choice == "8":
                _opt_station_info(stations=stations)
            elif choice == "9":
                _opt_book_pnr(stations=stations)
            elif choice == "A":
                _opt_live_tracker()
            elif choice == "0":
                print("\n  Thank you for using Indian Railways Tracker. Safe journey!\n")
                return
            else:
                print("  ✗ Invalid choice.")

        except RailwayError as e:
            print(f"\n  ✗ {e}")
        except KeyboardInterrupt:
            print("\n  Cancelled.")
        except (ValueError, TypeError) as e:
            print(f"\n  ✗ Invalid input: {e}")
        except Exception:
            logger.exception("Unexpected error handling menu choice %s", choice)
            print("\n  ✗ An unexpected error occurred. Check logs for details.")

        pause()


# ------------------------------------------------------------------------------
# Option handlers
# ------------------------------------------------------------------------------

def _opt_search_by_number() -> None:
    num: str = input("  Train Number: ").strip()
    t: Train = Train.find(number=num)
    print_live_board(train=t)


def _opt_search_by_fragment() -> None:
    frag: str = input("  Search (name or number): ").strip()
    results: list[Any] = Train.search(fragment=frag)
    if results:
        hdr(title=f"SEARCH RESULTS - '{frag}'")
        for t in results:
            t.refresh()
            print(
                f"   {t.number}  {t.name:<34} "
                f"{Train.format_delay(minutes=t.get_delay_minutes()):<16} "
                f"{t.get_status()}"
            )
    else:
        print(f"  ✗ No trains found for '{frag}'.")


def _opt_live_board() -> None:
    hdr(title="LIVE TRAIN BOARD")
    trains: list[Any] = sorted(Train.all_trains(), key=lambda t: t.number)
    print(f"  {'No.':<8} {'Name':<34} {'Status':<22} {'Delay':<16} {'At'}")
    print(f"  {S2}")
    for t in trains:
        t.refresh()
        print(
            f"   {t.number:<7} {t.name:<34} {t.get_status():<22} "
            f"{Train.format_delay(minutes=t.get_delay_minutes()):<16} "
            f"{t.get_current_location()}"
        )


def _opt_full_schedule() -> None:
    num: str = input("  Train Number: ").strip()
    t: Train = Train.find(number=num)
    t.refresh()
    print_schedule(train=t, upcoming_only=False)


def _opt_upcoming_stops() -> None:
    num: str = input("  Train Number: ").strip()
    t: Train = Train.find(number=num)
    t.refresh()
    print_schedule(train=t, upcoming_only=True)


def _opt_route_between(stations: dict) -> None:
    num: str = input("  Train Number : ").strip()
    t: Train = Train.find(number=num)
    codes: str = " -> ".join(s.station.code for s in t)  # uses __iter__
    print(f"\n  Route: {codes}\n")
    src: str = input("  From Station Code: ").strip().upper()
    dest: str = input("  To   Station Code: ").strip().upper()
    hdr(title=f"ROUTE {src} -> {dest} on {t.number}")
    stops: list[Any] = list(t.stops_between(from_code=src, to_code=dest))
    for stop in stops:
        print(stop)
    dist: Any = stops[-1].km - stops[0].km
    print(f"\n  Segment: {len(stops)} stops  |  {dist:.0f} km")


def _opt_trains_via_station() -> None:
    code: str = input("  Station Code (e.g. NDLS): ").strip().upper()
    trains_via: list[Any] = Train.trains_via(station_code=code)  # uses __contains__
    if trains_via:
        hdr(title=f"TRAINS VIA {code}")
        for t in trains_via:
            t.refresh()
            stop: Any | None = next((s for s in t if s.station.code == code), None)
            arr: Any = stop.arr_str if stop else "-"
            dep: Any = stop.dep_str if stop else "-"
            print(f"   {t.number}  {t.name:<34} Arr:{arr}  Dep:{dep}")
    else:
        print(f"  ✗ No trains found via {code}.")


def _opt_station_info(stations: dict) -> None:
    code: str = input("  Station Code: ").strip().upper()
    s: Any | None = stations.get(code)
    if not s:
        avail: list[Any] = sorted(stations.keys())
        raise StationNotFoundError(
            f"Station '{code}' not found. Available codes: {', '.join(avail)}"
        )
    hdr(title=f"STATION - {s.name}")
    print(s.summary())
    via: list[Any] = Train.trains_via(station_code=code)
    print(f"\n  Trains stopping here: {len(via)}")
    for t in via:
        print(f"   {t.number}  {t.name}")


def _opt_book_pnr(stations: dict) -> None:
    num: str = input("  Train Number : ").strip()
    t: Train = Train.find(number=num)

    print("  Stations on this route:")
    for stop in t:
        print(f"   {stop.station.code:<6} {stop.station.name}")

    src_code: str = input("  From Station Code: ").strip().upper()
    dest_code: str = input("  To   Station Code: ").strip().upper()
    from_stn: Any | None = stations.get(src_code)
    to_stn: Any | None = stations.get(dest_code)
    if not from_stn or not to_stn:
        raise BookingError("Invalid station code(s).")

    # validate the route actually makes sense for this train
    list(t.stops_between(from_code=src_code, to_code=dest_code))  # raises if invalid

    print("  Coach class   : [1] SL  [2] 3A  [3] 2A  [4] 1A  [5] CC")


def _opt_live_tracker() -> None:
    num: str = input("  Train Number : ").strip()
    t: Train = Train.find(number=num)
    sec_str: str = input("  Refresh interval (seconds, default 3): ").strip()
    interval: int = int(sec_str) if sec_str.isdigit() and int(sec_str) > 0 else 3

    hdr(title=f"LIVE AUTO-TRACKER - {t.number} {t.name}")
    print(f"  Starting auto-refresh every {interval} second(s)... Press Ctrl+C to stop.\n")

    try:
        with LiveTracker(train=t, interval_sec=interval) as tracker:
            while True:
                time_module.sleep(interval)
                print_live_board(train=t)
                print(f"  [Auto-tracker ticks: {tracker.ticks}]")
    except KeyboardInterrupt:
        print("\n  Stopped live auto-tracker.")