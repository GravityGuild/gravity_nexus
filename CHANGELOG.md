# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

- `Added` for new features.
- `Changed` for changes in existing functionality.
- `Deprecated` for soon-to-be removed features.
- `Removed` for now removed features.
- `Fixed` for any bug fixes.
- `Security` in case of vulnerabilities.


## Unreleased


## v0.3.0-alpha.1
### Added
- Overlay windows now have individual accept/cancel buttons on them when in positioning mode
- Overlay windows can be individually shown for positioning
- New "Tell Commands" that are triggered using /t with a command from in game
  - `/t who`: Open search bar to look up character data
  - `/t whome`: Lookup your own character data
  - `/t item`: Open search bar to look up item history
  - `/t dkp`: Open search bar to look up members dkp
  - `/t dkpme`: Look up your own dkp
  - `/t dkptop`: Get a leaderboard of top dkp memebers

### Changed
- Updated default overlay window layout
- Added new notification card for when updates are available

## Fixed
- Fixed a bug causing you to need to re-authenticate too often
- Overlay opacity now only applies to the background of the overlay


## v0.2.0

### Added
- The app now sends current character info to gravity bot
- Send /who command results to gravity bot
- Added /who character lookup


## v0.1.0

### Added
- Capturing /who raid logs and sending them to gravity bot to automatically update attendance
- Forwarding guild chat to gravity bot to be displayed in guild-chat-stream
- Login through the gravityp99.com website
