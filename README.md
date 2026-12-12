# UptimeWatch

A small Python command-line tool that checks whether websites are up and how fast they respond.

## Features
- Reads URLs from `sites.txt` (change the file, not the code)
- Shows UP/DOWN, HTTP status code and response time in milliseconds
- Treats status codes >= 400 as DOWN
- 5-second timeout and error handling, so one bad site never crashes the run
- Exits with code `1` if any site is down, `0` if all are up (CI/cron friendly)
- Optional `--json` output

## Install
```bash
git clone https://github.com/Parth-2006/uptimewatch.git
cd uptimewatch
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Usage
```bash
python check.py                 # uses sites.txt
python check.py other.txt       # use a different file
python check.py --json          # JSON output
```

Check the exit code:
```bash
echo $?                # Linux/macOS/Git Bash
echo %errorlevel%      # Windows cmd
```

## Example output
![Sample output](screenshot.png)
![All sites up](screenshot2.png)

## sites.txt format
One URL per line. Blank lines and lines starting with `#` are ignored.

## Exit codes
| Code | Meaning |
|------|---------|
| 0 | All sites are up |
| 1 | At least one site is down |
| 2 | Input file not found |
