"""
scheduler.py — OPTIONAL weekly reminder.

You post manually, so full automation isn't needed. But if you want your computer
to remind you every Saturday to open the dashboard, run this in the background:

    python scheduler.py

It just prints (and can be extended to email/notify) a reminder each Saturday 9am.
Leave it running, or skip it entirely and just open the dashboard yourself.
"""
import time
from datetime import datetime

print("Weekly reminder running. Leave this window open. Ctrl+C to stop.")
_last = None
while True:
    now = datetime.now()
    key = now.strftime("%Y-%W")            # year-week
    if now.weekday() == 5 and now.hour == 9 and _last != key:  # Saturday 9am
        _last = key
        print(f"\n[{now:%A %d %b %H:%M}]  It's planning day. "
              f"Open the dashboard:  streamlit run app.py\n")
    time.sleep(30)
