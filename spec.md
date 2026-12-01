# Crane Operator Desktop App

## Purpose

Rebuild the earlier Crane Operator web app as a Python desktop game. The player practices how load weight and trolley radius affect a lift by moving a tower crane, picking up staged loads, and delivering them to marked building locations before time runs out. The crane uses the assignment's example load chart, not a real crane chart.

## Inputs

- **Trolley radius (ft):** exact number field from 50 to 150 ft in 1 ft steps. Left/right arrow keys and the on-screen buttons move it by 5 ft.
- **Hook height (ft):** up/down arrow keys and on-screen buttons move it by 5 ft, clamped from 0 to 100 ft.
- **Staged load (lb):** number field from 1,000 to 25,000 lb in 10 lb steps. New jobs use 4,000, 6,000, 8,000, 10,000, 12,000, and 15,000 lb in order.
- **Pick up / set down:** Space bar or button. Pickup is available at the staging area (50 ft radius, 0 ft height). Set down is available at the current job's target (within 5 ft horizontally and at 30 ft height).
- **New game:** button resets the jobs, crane, score, and 90 second timer.
- **Save game / Open game:** File menu stores/restores current game state and lift history in a JSON file selected by the user.
- **Export lift history:** button writes completed lift rows to a CSV file selected by the user.

## Calculations

- Current radius `r` is the trolley's distance from the mast, in ft.
- **Example load chart** (radius ft, capacity lb): (50, 20,000), (75, 13,000), (100, 9,000), (125, 7,000), (150, 5,500).
- For a radius between rows, use the smallest listed radius greater than or equal to the current radius. At an exact chart radius, use that row. The crane cannot move outside 50–150 ft.
- Utilization (%) = load weight (lb) / chart capacity (lb) × 100. Show a warning when utilization is at least 90%; tip the crane and end the game when it is greater than 100%.
- Movement is 5 ft per key/button step. Hook height stays between 0 and 100 ft. The pickup point is 50 ft radius and 0 ft height. The target height is 30 ft. A job's target radius is the farthest chart radius whose capacity can carry that load. Delivery succeeds within 5 ft of that radius at 30 ft hook height.
- A successful lift earns 100 base points plus a placement bonus: `max(0, 50 − 10 × error_ft)`, where `error_ft` is horizontal placement error in feet. A delivery is accepted within 5 ft.
- The timer starts at 90 seconds and counts down once per second. The game ends at 0 seconds or after a tip-over.
- Lift history records each delivered load's weight (lb), delivery radius (ft), highest utilization (%), placement error (ft), and points.

## Outputs

- A labeled side-view drawing of the tower crane, trolley, hook, load, staging point, building, and current job target.
- Current load (lb), radius (ft), chart capacity (lb), utilization (%), remaining capacity (lb), hook height (ft), remaining time (s), and score (points).
- A load-chart table with the current row highlighted and utilization shown.
- A status message for safe operation, 90% warning, tip-over, delivered load, timeout, or idle state.
- Completed-job scoreboard and lift-history table.
- A confirmation message after saving/opening a JSON game file or exporting a CSV.

## Look and feel

Use a finished construction-site theme with a large crane drawing on the left and compact game status, controls, load chart, scoreboard, and history on the right. Keep labels and units beside all measurements. The app starts with an 8,000 lb load, a 50 ft radius, hook height 0 ft, and 90 seconds. Show keyboard hints and provide clickable movement buttons for users who do not want to use the keyboard.

## Validation

Expected values below are worked by hand from the assignment's example chart above. The chart rule is conservative: use the next listed radius at or above the entered radius. Warning thresholds are 90% of capacity; tipping occurs only above capacity.

| Radius (ft) | Chart row (ft) | Expected capacity (lb) | Expected 90% threshold (lb) | Expected tip condition |
|---:|---:|---:|---:|---|
| 74 | 75 | 13,000 | 11,700 | load > 13,000 lb |
| 76 | 100 | 9,000 | 8,100 | load > 9,000 lb |
| 101 | 125 | 7,000 | 6,300 | load > 7,000 lb |

## Features

The previous web app already had a placement bonus and lift-history table. This desktop port keeps both and adds these two desktop features that were not in the web app:

1. **Save and open game files:** save/reload the current game, timer, score, job progress, crane position, and completed lift history as JSON.
2. **Export lift history to CSV:** export completed lifts in a spreadsheet-friendly format.

## Out of scope

- Real crane certification or use of real manufacturer charts.
- Wind, deflection, ground/outrigger stability, or collision physics.
- Multiple cranes, levels, network leaderboards, or extra game modes.

## Platform

- Python 3.10 or newer.
- Tkinter and `ttk` for the interface; these are included with most standard Python installations. No third-party packages are required.
- Start the app from a terminal with `python app.py`.
- Target operating systems: macOS, Windows, and Linux installations that include Tk support.

## Validation results

The app's validation check uses the same capacity lookup, warning, and tip-over calculations as the game. The actual values below were returned by running `python app.py --validate`.

| Radius (ft) | Expected capacity (lb) | Actual capacity (lb) | Expected warning at load (lb) | Actual warning | Expected tip at load (lb) | Actual tip | Result |
|---:|---:|---:|---:|---|---:|---|---|
| 74 | 13,000 | 13,000 | 11,700 | Yes; not tipped | 13,010 | Yes | Pass |
| 76 | 9,000 | 9,000 | 8,100 | Yes; not tipped | 9,010 | Yes | Pass |
| 101 | 7,000 | 7,000 | 6,300 | Yes; not tipped | 7,010 | Yes | Pass |

Property check: increasing radius from 74 ft to 76 ft must not increase capacity; the actual change was 13,000 lb to 9,000 lb. Pass.

These actual values came from `python app.py --validate`, which calls the same calculation functions used by the game. The three expected capacities and 90% thresholds were calculated by hand from the class example chart.

GUI check: to confirm one case in the running app, enter a 76 ft radius and 8,100 lb load; the status should show a 90.0% warning without tipping. The calculation check passed, but this visual confirmation still needs to be completed by the student.

## Build stages

1. Create the desktop spec, standing instructions, and prompt log.
2. Build the Tkinter crane scene, controls, game rules, scoreboard, and lift history.
3. Run the three hand-calculated validation cases and record actual results.
4. Add JSON save/open as one feature and rerun validation.
5. Add CSV lift-history export as a second feature and rerun validation.
