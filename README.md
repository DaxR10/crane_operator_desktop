# Crane Operator Desktop App

## Requirements

- Python 3.10 or newer.
- Tkinter, included with most Python installers. No pip packages are needed.

On macOS, install Python from python.org if your existing Python does not include Tkinter. On Windows, use the standard python.org installer and leave its Tcl/Tk option enabled. On Debian or Ubuntu Linux, install the `python3-tk` package if Tkinter is missing.

## Run

Open this folder in VS Code. In VS Code, choose **Terminal → New Terminal**, then run:

```bash
python app.py
```

If your computer uses `python3` for Python 3, run `python3 app.py` instead.

## Controls

- Left/right arrows move the trolley in 5 ft steps.
- Up/down arrows raise or lower the hook in 5 ft steps.
- Space picks up a staged load or sets it down at its target.
- The on-screen buttons do the same actions.
- Enter radius (ft) and load weight (lb) in their number fields for exact settings.
- Use **File → Save Game** / **Open Game** (Ctrl+S / Ctrl+O; Command+S / Command+O on macOS) to save or restore progress as JSON.
- Choose **Export CSV…** in the lift-history panel to save completed lifts for a spreadsheet.

To run the included chart validation check, use:

```bash
python app.py --validate
```

## Publish the existing Git history to GitHub

This project folder contains the five staged commits required by the assignment. When you create a new empty GitHub repository, open this folder in VS Code and run the following in its terminal, replacing the URL with the address GitHub gives you:

```bash
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Then paste the repository address into the Learning Suite submission comments.

## Project files

- `app.py` — Tkinter app and calculation validation command.
- `spec.md` — app requirements and validation results.
- `prompts.md` — project prompt log.
- `AGENTS.md` — standing development instructions.
