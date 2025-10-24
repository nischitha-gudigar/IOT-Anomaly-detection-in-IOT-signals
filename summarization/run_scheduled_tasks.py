import json
import subprocess
import os
import time
from apscheduler.schedulers.blocking import BlockingScheduler

# Load interval from config
CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'scheduler_config.json')
CLEANING_SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../cleaning/data_cleaning.py'))
SUMMARIZATION_SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), 'data_summarization.py'))

with open(CONFIG_PATH) as f:
    config = json.load(f)
interval = config.get('interval_minutes', 1)

def run_cleaning_and_summarization():
    print('Running data cleaning...')
    subprocess.run(['python3', CLEANING_SCRIPT])
    print('Running data summarization...')
    subprocess.run(['python3', SUMMARIZATION_SCRIPT])

if __name__ == "__main__":
    scheduler = BlockingScheduler()
    scheduler.add_job(run_cleaning_and_summarization, 'interval', minutes=interval)
    print(f"Scheduler started. Running every {interval} minute(s). Press Ctrl+C to exit.")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("Scheduler stopped.")
