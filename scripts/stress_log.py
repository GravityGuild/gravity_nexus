#!/usr/bin/env python3
"""Stress-test the Gravity Nexus log parser.

Writes synthetic EverQuest log lines to eqlog_{character}_project1999.txt at a
configurable rate.  Run alongside the app with its log directory pointed at
--output-dir to exercise the full file-watching pipeline.

Usage:
    python scripts/stress_log.py --output-dir C:\\EQ\\Logs
    python scripts/stress_log.py --output-dir C:\\EQ\\Logs --rate 1000 --duration 60
    python scripts/stress_log.py --output-dir C:\\EQ\\Logs --prefill 200mb --rate 200
"""
from __future__ import annotations

import argparse
import random
import time
from pathlib import Path

# -- Content pools ------------------------------------------------------------

_GUILD_LINES = [
    "Zandakon tells the guild, 'Ready for the pull?'",
    "Satoshibtc tells the guild, 'MT is in position'",
    "Kronz tells the guild, 'CR incoming — hold DPS'",
    "Reprobate tells the guild, 'oom, med please'",
    "Horza tells the guild, 'Slowing target now'",
    "Sugarfoot tells the guild, 'Clear on east side'",
    "Wulfhere tells the guild, 'Cleric is buffing'",
    "Aradune tells the guild, 'Stand by for evac'",
    "Zandakon tells the guild, 'Enrage in 30s'",
    "Kronz tells the guild, 'CH chain incoming'",
]

_COMBAT_LINES = [
    "A gnoll hits YOU for 42 points of damage.",
    "YOU hit a giant rat for 23 points of damage.",
    "A skeleton is slain by YOUR hand!",
    "You gain experience!!",
    "Your Frost Bolt spell fizzles!",
    "You dodge an attack!",
    "A gnoll says, 'You will not pass!'",
    "Kronz hit a gnoll for 156 points of damage.",
    "A gnoll has been charmed.",
    "Your root spell has worn off.",
    "Someone begins to cast a spell.",
    "Satoshibtc hit a gnoll for 87 points of damage.",
    "You begin casting Heal.",
    "You have healed Kronz for 502 points.",
    "A gnoll misses YOU.",
    "YOU miss a gnoll.",
    "You begin to beg.",
    "Your spell is interrupted!",
    "The gnoll tries to flee!",
    "You gain 14 platinum, 2 gold from the corpse.",
]

_ZONES = [
    "East Commonlands",
    "West Commonlands",
    "North Karana",
    "South Karana",
    "Kithicor Forest",
    "Greater Faydark",
    "The Wakening Lands",
    "Plane of Fear",
    "Plane of Hate",
    "Lower Guk",
]

# (name, level_or_None, class_or_None, race_or_None, guild_or_None)
_WHO_ENTRIES = [
    ("Satoshibtc", "60", "Warlord", "Barbarian", "Gravity"),
    ("Zandakon", "55", "Wizard", "High Elf", "Gravity"),
    ("Kronz", "60", "Cleric", "Dwarf", "Gravity"),
    ("Wulfhere", "58", "Warrior", "Human", "Gravity"),
    ("Reprobate", None, None, None, None),
    ("Horza", "48", "Druid", "Half Elf", "Fuse"),
    ("Sugarfoot", None, None, None, "Fuse"),
    ("Aradune", "52", "Necromancer", "Iksar", None),
]


# -- Line generators ----------------------------------------------------------

def _ts() -> str:
    return time.strftime("[%a %b %d %H:%M:%S %Y]")


def _combat_line() -> str:
    return f"{_ts()} {random.choice(_COMBAT_LINES)}"


def _guild_line() -> str:
    return f"{_ts()} {random.choice(_GUILD_LINES)}"


def _zone_line(zone: str) -> str:
    return f"{_ts()} You have entered {zone}."


def _who_block() -> list[str]:
    ts = _ts()
    sample = random.sample(_WHO_ENTRIES, k=random.randint(3, len(_WHO_ENTRIES)))
    lines = [
        f"{ts} Players on EverQuest:",
        f"{ts} ---------------------------",
    ]
    for name, level, cls, race, guild in sample:
        if level is not None:
            player = f"[{level} {cls}] {name} ({race})"
        else:
            player = f"[ANONYMOUS] {name}"
        if guild:
            player += f" <{guild}>"
        lines.append(f"{ts} {player}")
    n = len(sample)
    plural = "s" if n != 1 else ""
    verb = "are" if n != 1 else "is"
    lines.append(f"{ts} There {verb} {n} player{plural} in {random.choice(_ZONES)}.")
    return lines


# -- Phases -------------------------------------------------------------------

def _parse_size(s: str) -> int:
    s = s.strip().lower()
    if s.endswith("gb"):
        return int(s[:-2]) * 1024 ** 3
    if s.endswith("mb"):
        return int(s[:-2]) * 1024 ** 2
    if s.endswith("kb"):
        return int(s[:-2]) * 1024
    return int(s)


def _prefill(path: Path, target_bytes: int) -> None:
    mb_target = target_bytes / (1024 ** 2)
    print(f"Pre-filling {path.name} to {mb_target:.0f} MB...")
    written = 0
    last_report = 0
    report_every = 10 * 1024 ** 2

    with open(path, "w", encoding="utf-8") as fh:
        while written < target_bytes:
            line = _combat_line() + "\n"
            fh.write(line)
            written += len(line.encode())
            if written - last_report >= report_every:
                last_report = written
                print(f"  {written / (1024 ** 2):.0f} MB...", flush=True)

    size_mb = path.stat().st_size / (1024 ** 2)
    print(f"Pre-fill done: {size_mb:.1f} MB on disk\n")


def _live_phase(path: Path, rate: int, duration: int) -> None:
    # Batch writes every 10 ms to avoid Windows sleep-granularity issues
    batch_interval = max(0.01, 1.0 / rate)
    batch_size = max(1, round(rate * batch_interval))

    print(f"Live: {rate} lines/s target, {batch_size} lines/batch, {duration}s duration")
    print(f"File: {path}")
    print("(Ctrl-C to stop early)\n")

    start = time.monotonic()
    deadline = start + duration
    last_who = start - 999.0   # trigger immediately
    last_zone = start - 999.0
    zone_idx = 0
    who_every = 2.0   # one /who block per N seconds
    zone_every = 10.0  # one zone change per N seconds

    lines_written = 0
    bytes_written = 0
    last_report = start
    report_every = 5.0

    with open(path, "a", encoding="utf-8") as fh:
        while True:
            batch_start = time.monotonic()
            if batch_start >= deadline:
                break

            batch: list[str] = []
            now = batch_start

            # Periodic injections (not per-line, so they don't distort rate)
            if now - last_who >= who_every:
                last_who = now
                batch.extend(_who_block())

            if now - last_zone >= zone_every:
                last_zone = now
                zone_idx = (zone_idx + 1) % len(_ZONES)
                batch.append(_zone_line(_ZONES[zone_idx]))

            # Fill remaining batch slots
            remaining = batch_size - len(batch)
            if remaining > 0:
                for _ in range(remaining):
                    if random.random() < 0.20:
                        batch.append(_guild_line())
                    else:
                        batch.append(_combat_line())

            chunk = "\n".join(batch) + "\n"
            fh.write(chunk)
            fh.flush()
            lines_written += len(batch)
            bytes_written += len(chunk.encode())

            # Progress report
            now = time.monotonic()
            if now - last_report >= report_every:
                elapsed = now - start
                actual_rate = lines_written / elapsed if elapsed else 0
                mb = bytes_written / (1024 ** 2)
                print(
                    f"  {elapsed:5.1f}s │ {lines_written:>8,} lines │"
                    f" {actual_rate:6.0f} lines/s │ {mb:.2f} MB",
                    flush=True,
                )
                last_report = now

            # Rate-limit: sleep for the remainder of the batch window
            sleep_for = batch_interval - (time.monotonic() - batch_start)
            if sleep_for > 0:
                time.sleep(sleep_for)

    elapsed = time.monotonic() - start
    actual_rate = lines_written / elapsed if elapsed else 0
    mb = bytes_written / (1024 ** 2)
    print(f"\nDone: {lines_written:,} lines in {elapsed:.1f}s "
          f"({actual_rate:.0f} lines/s, {mb:.2f} MB written)")


# -- Entry point --------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Write synthetic EQ log lines to stress-test the Gravity Nexus log parser.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--output-dir", default=None, metavar="PATH",
        help="Directory to write the log file (default: scripts/stress_logs/)",
    )
    parser.add_argument(
        "--character", default="StressTest", metavar="NAME",
        help="Character name used in the filename (default: StressTest)",
    )
    parser.add_argument(
        "--rate", type=int, default=500, metavar="N",
        help="Target lines per second during the live phase (default: 500)",
    )
    parser.add_argument(
        "--duration", type=int, default=30, metavar="SECS",
        help="Live phase duration in seconds (default: 30)",
    )
    parser.add_argument(
        "--prefill", default=None, metavar="SIZE",
        help="Pre-fill the file to SIZE before the live phase, e.g. 50mb, 200mb, 1gb",
    )
    args = parser.parse_args()

    out_dir = Path(args.output_dir) if args.output_dir else Path(__file__).parent / "stress_logs"
    out_dir.mkdir(parents=True, exist_ok=True)

    log_path = out_dir / f"eqlog_{args.character}_project1999.txt"

    if args.prefill:
        target = _parse_size(args.prefill)
        _prefill(log_path, target)
    elif log_path.exists():
        log_path.unlink()
        print(f"Removed existing {log_path.name}\n")

    try:
        _live_phase(log_path, args.rate, args.duration)
    except KeyboardInterrupt:
        print("\nStopped early.")


if __name__ == "__main__":
    main()
