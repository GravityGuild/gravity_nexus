"""
EQ log reader — reads an EverQuest log file and dispatches each line
through the parsers, yielding event objects.

Usage example:
    from parse_spells import get_spells
    from eq_spells import EQSpells
    from parsers import (
        YouBeginCastingParser, YouFinishCastingParser,
        SpellWornOffSelfParser, SpellWornOffOtherParser,
        SpellCastOnOtherParser, TriggerHandler,
    )
    from log_reader import read_log
    from models import PlayerClasses

    spells   = get_spells("C:/EverQuest/spells_us.txt")
    eq       = EQSpells(spells)

    begin    = YouBeginCastingParser(eq, PlayerClasses.Wizard, 60)
    finish   = YouFinishCastingParser(eq, begin, PlayerClasses.Wizard, 60)
    worn_self  = SpellWornOffSelfParser(eq)
    worn_other = SpellWornOffOtherParser()
    cast_other = SpellCastOnOtherParser(eq, begin, PlayerClasses.Wizard, 60)
    triggers   = TriggerHandler([])

    for event in read_log("C:/EverQuest/Logs/eqlog_Yourname_server.txt",
                          begin, finish, worn_self, worn_other, cast_other, triggers):
        print(event)
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Generator, Optional

from parsers import (
    SpellCastOnOtherParser,
    SpellWornOffOtherParser,
    SpellWornOffSelfParser,
    TriggerHandler,
    YouBeginCastingParser,
    YouFinishCastingParser,
)

# EQ log line format:  [Mon Jan 01 00:00:00 2000] rest of line
_TIMESTAMP_RE = re.compile(
    r"^\[(?P<ts>\w{3} \w{3} [ \d]\d \d{2}:\d{2}:\d{2} \d{4})\] (?P<body>.*)$"
)
_TS_FORMAT = "%a %b %d %H:%M:%S %Y"

AnyEvent = object  # any of the event dataclasses from models.py


def _parse_timestamp(ts_str: str) -> Optional[datetime]:
    try:
        return datetime.strptime(ts_str.strip(), _TS_FORMAT)
    except ValueError:
        return None


def read_log(
    log_path: str,
    begin_casting: YouBeginCastingParser,
    finish_casting: YouFinishCastingParser,
    worn_off_self: SpellWornOffSelfParser,
    worn_off_other: SpellWornOffOtherParser,
    cast_on_other: SpellCastOnOtherParser,
    trigger_handler: TriggerHandler,
    tail: bool = False,
) -> Generator[AnyEvent, None, None]:
    """
    Read an EQ log file from start to finish (or tail it live if tail=True).

    Yields event objects for every matched line. Lines that match no parser
    are silently skipped.
    """
    import time

    with open(log_path, "r", encoding="utf-8", errors="replace") as f:
        line_counter = 0
        while True:
            raw = f.readline()
            if not raw:
                if tail:
                    time.sleep(0.05)
                    continue
                break

            line_counter += 1
            m = _TIMESTAMP_RE.match(raw.rstrip("\n"))
            if not m:
                continue

            timestamp = _parse_timestamp(m.group("ts"))
            if timestamp is None:
                continue
            body = m.group("body")

            # parsers are tried in priority order; most are non-exclusive
            # (a line can produce a trigger event AND a spell event)
            parsers = [
                begin_casting,
                finish_casting,
                worn_off_self,
                worn_off_other,
                cast_on_other,
            ]

            for parser in parsers:
                event = parser.handle(body, timestamp, line_counter)
                if event is not None:
                    yield event
                    break  # first spell-parser match wins

            # triggers always run regardless of spell-parser outcome
            for event in trigger_handler.handle(body, timestamp, line_counter):
                yield event