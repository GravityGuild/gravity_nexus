"""
User-defined trigger model.

Mirrors Trigger.cs — supports plain text, full regex, and the simplified
Gina-style {named_group} syntax. Named captures from the search pattern
can be referenced in display/audio output text as {group_name}.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from typing import Dict, Optional

# Matches Gina-style placeholders:  {some_name}
_GINA_PATTERN = re.compile(r"\{(?P<name>\w+)\}")

# What each Gina placeholder expands to in the search regex.
# Allows word characters, spaces, and the backtick that appears in many mob names.
_GINA_REPLACEMENT = r"(?P<\g<name>>[\w` ]+)"


@dataclass
class Trigger:
    trigger_name: str = "New Trigger"
    trigger_enabled: bool = False
    trigger_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # The pattern the user typed — plain text, Gina-style, or full regex.
    search_text: str = ""

    display_text_enabled: bool = False
    display_text: str = ""

    audio_text_enabled: bool = False
    audio_text: str = ""

    # Named-group captures saved after each successful match.
    _captures: Dict[str, str] = field(default_factory=dict, repr=False, compare=False)
    _compiled: Optional[re.Pattern] = field(default=None, repr=False, compare=False)

    # ------------------------------------------------------------------
    # Regex compilation
    # ------------------------------------------------------------------

    @property
    def trigger_regex(self) -> Optional[re.Pattern]:
        """Compile search_text (converting Gina placeholders first)."""
        if self._compiled is None and self.search_text.strip():
            converted = _GINA_PATTERN.sub(_GINA_REPLACEMENT, self.search_text)
            self._compiled = re.compile(converted, re.IGNORECASE)
        return self._compiled

    def invalidate(self) -> None:
        """Call after changing search_text so the regex is recompiled."""
        self._compiled = None

    # ------------------------------------------------------------------
    # Named-group capture storage
    # ------------------------------------------------------------------

    def save_named_group_values(self, match: re.Match) -> None:
        """Persist named captures from a successful regex match."""
        for name, value in match.groupdict().items():
            if value is not None:
                self._captures[name] = value

    # ------------------------------------------------------------------
    # Output text expansion
    # ------------------------------------------------------------------

    def _expand(self, text: str) -> str:
        """Replace {name} placeholders in output text with captured values."""
        def replacer(m: re.Match) -> str:
            key = m.group("name")
            return self._captures.get(key) or m.group(0)

        return _GINA_PATTERN.sub(replacer, text)

    @property
    def expanded_display_text(self) -> str:
        return self._expand(self.display_text)

    @property
    def expanded_audio_text(self) -> str:
        return self._expand(self.audio_text)

    # ------------------------------------------------------------------
    # Match a log line
    # ------------------------------------------------------------------

    def match(self, line: str) -> bool:
        """Return True if line matches, saving any named captures."""
        rx = self.trigger_regex
        if rx is None:
            return False
        m = rx.search(line)
        if m:
            self.save_named_group_values(m)
            return True
        return False
