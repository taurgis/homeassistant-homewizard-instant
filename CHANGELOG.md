# Changelog

## 1.0.5

### Patch Changes

- 5ee3583: Fix device registration so Home Assistant no longer warns that DeviceInfo mapping access and device info constants will stop working in 2027.12.

## 1.0.4

### Patch Changes

- c959880: Correct the quality-scale checklist, point logger settings at the HomeWizard Energy library, and document the entities this integration creates.
- 90b6dbe: Fix external meter links to use the parent device id so Home Assistant stops logging the via_device deprecation warning.

## 1.0.3

### Patch Changes

- 90afcd1: Relax the python-homewizard-energy requirement from an exact pin (==10.0.1) to a range (>=10.0.1) so the integration no longer conflicts with Home Assistant core's HomeWizard integration, regardless of the exact version core pins (#7).

## 1.0.2

### Patch Changes

- 89f52c4: Add Changesets-based release preparation and automation.

All notable changes to this project will be documented in this file.

## [1.0.1] - 2026-02-27

### Changed

- Improved discovery and config flow handling for existing devices, including IP update scenarios.
- Refined entity and sensor handling to improve integration stability and measurement accuracy.

### Testing

- Added regression coverage for config flow, entity behavior, and sensor updates.

## [1.0.0] - 2026-01-31

### Added

- Initial stable release of the HomeWizard Instant integration.
