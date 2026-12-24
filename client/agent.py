#!/usr/bin/env python3
"""Read-only, approval-gated task viewer for Termux."""
import json
import shlex
import subprocess
import time
import urllib.request
from pathlib import Path

TASK_URL = "https://raw.githubusercontent.com/momozine/Termux-APK-Bridge/main/task.json"
POLL_SECONDS = 20
ALLOWED = {"pwd", "ls", "head", "tail", "cat", "grep", "sed", "find", "file", "du", "stat", "wc"}
LAST_ID = None

def fetch_task():
    req = urllib.request.Request(TASK_URL, headers={"Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))

def main():
    global LAST_ID
    print("Termux Bridge started. Only read-only commands are allowed.")
    print("Press Ctrl+C to stop.")
    while True:
        try:
            task = fetch_task()
            task_id = str(task.get("id", ""))
            command = str(task.get("command", "")).strip()
            note = str(task.get("note", "")).strip()
            if task_id and task_id != LAST_ID and command:
                LAST_ID = task_id
                print("\nNew task:", note or task_id)
                print("Command:", command)
                try:
                    parts = shlex.split(command)
                except ValueError as exc:
                    print("Rejected: invalid command syntax:", exc)
                    time.sleep(POLL_SECONDS)
                    continue
                if not parts or parts[0] not in ALLOWED or any(x in command for x in (";", "&&", "||", "|", ">", "<", "`", "$(", "\n")):
                    print("Rejected: command is not in the read-only allowlist.")
                else:
                    answer = input("Run this read-only command? Type YES to approve: ").strip()
                    if answer == "YES":
                        result = subprocess.run(parts, cwd=Path.home(), text=True, capture_output=True, timeout=60)
                        print("--- stdout ---")
                        print(result.stdout[:12000])
                        print("--- stderr ---")
                        print(result.stderr[:4000])
                        print("Exit code:", result.returncode)
                    else:
                        print("Skipped.")
            time.sleep(POLL_SECONDS)
        except KeyboardInterrupt:
            print("\nStopped.")
            return
        except Exception as exc:
            print("Connection/error:", exc)
            time.sleep(POLL_SECONDS)

if __name__ == "__main__":
    main()
