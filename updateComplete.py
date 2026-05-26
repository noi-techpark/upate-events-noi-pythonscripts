# SPDX-FileCopyrightText: NOI Techpark <digital@noi.bz.it>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

import csv
import subprocess
import sys
import os
import argparse
import requests
from dotenv import load_dotenv

load_dotenv()

OAUTH_TOKEN_ENDPOINT = os.getenv("OAUTH_TOKEN_ENDPOINT")
OAUTH_CLIENT_ID = os.getenv("OAUTH_CLIENT_ID")
OAUTH_CLIENT_SECRET = os.getenv("OAUTH_CLIENT_SECRET")


SPACE_SCRIPT = "Support/update_spaces.py"
ANCHOR_SCRIPT = "Support/update_anchorVenue.py"
ENDDATE_SCRIPT = "Support/update_enddate.py"
SEARCH_SCRIPT = "Support/search.py"

# Obtaining the OAuth2 token
def get_oauth_token() -> str:

    if not OAUTH_TOKEN_ENDPOINT or not OAUTH_CLIENT_ID or not OAUTH_CLIENT_SECRET:
        return None
    
    try:
        body = {
            "client_id": OAUTH_CLIENT_ID,
            "client_secret": OAUTH_CLIENT_SECRET,
            "grant_type": "client_credentials"
        }
        
        response = requests.post(
            OAUTH_TOKEN_ENDPOINT,
            data=body,
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        response.raise_for_status()
        
        data = response.json()
        token = data.get("access_token")
        
        if token:
            print("[OK] Token OAuth2 obtained successfully\n")
            return token
        else:
            print("[ERROR] No token in OAuth2 response\n")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"[ERROR] Error obtaining OAuth2 token: {e}\n")
        return None

# Run a child script with given parameters
def run_script_search(script, old_value, new_value, oauth_token):

    cmd = [
        sys.executable,
        script,
        old_value,
        new_value,
        oauth_token
    ]

    result = subprocess.run(cmd)

    if result.returncode != 0:
        print(f"[ERROR] Error running {script}")
        return False

    return True


# Run a child script with given parameters
def run_script_EndDate(script, eventlocation, oauth_token):

    cmd = [
        sys.executable,
        script,
        eventlocation,
        oauth_token
    ]

    result = subprocess.run(cmd)

    if result.returncode != 0:
        print(f"[ERROR] Error running {script}")
        return False

    return True

# Run a child script with given parameters
def run_script(script, old_value, new_value, eventlocation, oauth_token):

    cmd = [
        sys.executable,
        script,
        old_value,
        new_value,
        eventlocation,
        oauth_token
    ]

    result = subprocess.run(cmd)

    if result.returncode != 0:
        print(f"[ERROR] Error running {script}")
        return False

    return True


def main():
    
    # Usage instructions
    parser = argparse.ArgumentParser(
        description="Batch update of AnchorVenue and Space fields from a CSV file"
    )

    parser.add_argument(
        "csv_file",
        help="CSV input file with columns: old_value,new_value"
    )
    parser.add_argument(
        "eventlocation",
        help="Event location (e.g. 'noi')"
    )

    args = parser.parse_args()
    input_file = args.csv_file
    eventlocation = args.eventlocation


    if not os.path.exists(input_file):
        print(f"[ERROR] File not found: {input_file}")
        sys.exit(1)

    print("\n" + "|" * 80 + "\n")
    print(f"UPDATING EVENTS FROM EVENTLOCATION : {eventlocation}")
    print("\n" + "|" * 80 + "\n")

    # Obtain the OAuth2 token automatically
    oauth_token = get_oauth_token()
    sys.stdout.flush()

    # 1️⃣ Update SpaceDesc
    if not run_script_EndDate(ENDDATE_SCRIPT,eventlocation, oauth_token):
        print("[ERROR] Error updating EndDate fields")

    with open(input_file, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

        for idx, row in enumerate(rows, 1):
            old_value = row["old_value"]
            new_value = row["new_value"]

            print("\n" + "=" * 80)
            print(f"[{idx}] Processing:")
            print(f"  Old value: {old_value}")
            print(f"  New value: {new_value}")
            print(f"  Event location: {eventlocation}")
            print("=" * 80 + "\n")

            sys.stdout.flush()

            # 1️⃣ Update SpaceDesc
            if not run_script(SPACE_SCRIPT, old_value, new_value, eventlocation, oauth_token):
                print("[ERROR] Error updating Space fields")

            # 2️⃣ Update AnchorVenue
            if not run_script(ANCHOR_SCRIPT, old_value, new_value, eventlocation, oauth_token):
                print("[ERROR] Error updating AnchorVenue fields")

        print("\n" + "=" * 80)
        print("Searching for outliers...")
        print("=" * 80 + "\n")

        for idx, row in enumerate(rows, 1):
            old_value = row["old_value"]
            new_value = row["new_value"]

            sys.stdout.flush()

            # Update SpaceDesc
            if not run_script_search(SEARCH_SCRIPT, old_value, new_value, oauth_token):
                print("[ERROR] Error searching fields")

    print("\n[OK] Batch update completed")

if __name__ == "__main__":
    main()