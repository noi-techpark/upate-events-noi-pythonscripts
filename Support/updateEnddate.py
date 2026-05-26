# SPDX-FileCopyrightText: NOI Techpark <digital@noi.bz.it>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

import requests
import sys
import argparse
import os
from dotenv import load_dotenv

load_dotenv()

URL_EVENTSHORT = os.getenv("URL_EVENTSHORT")

toUpdate = 0

# Function to retrieve items
def get_items(eventlocation: str) -> list:
    
    params = {
        "eventlocation": eventlocation,
        "pagesize": 0
    }
    
    try:       
        response = requests.get(URL_EVENTSHORT, params=params)
        response.raise_for_status()
        
        data = response.json()
        items = data.get("Items", [])
        print(f"[OK] Found {len(items)} items\n")
        
        return items
        
    except requests.exceptions.RequestException as e:
        print(f"[ERROR] Error in GET request: {e}")
        sys.exit(1)

# Function to replace values ending with T00:00:00 with T23:59:59
def fix_midnight_enddate(value):

    if isinstance(value, str) and value.endswith("T00:00:00"):
        return value.replace("T00:00:00", "T23:59:59")
    return value

# Function to update a single item by replacing values in EndDate and/or RoomBooked.[*].EndDate
def update_item(item: dict, idx: int) -> bool:
    
    global toUpdate

    modified = False
    modified_enddate = False

    if "EndDate" in item and isinstance(item["EndDate"], str) and item["EndDate"].endswith("T00:00:00"):
        item["EndDate"] = fix_midnight_enddate(item["EndDate"])
        item_id = item.get("Id")
        modified = True
        print(f"[{idx}] Updating item: {item_id}")
        print(f"  - EndDate updated to: {item['EndDate']}")
        toUpdate += 1
    

    for room in item.get("RoomBooked", []):
        enddates = room.get("EndDate")

        if isinstance(enddates, list):
            new_enddates = []

            for d in enddates:
                if isinstance(d, str) and d.endswith("T00:00:00"):
                    new_enddates.append(fix_midnight_enddate(d))
                    modified_enddate = True
                    toUpdate += 1
                else:
                    new_enddates.append(d)

            room["EndDate"] = new_enddates

        elif isinstance(enddates, str) and enddates.endswith("T00:00:00"):
            room["EndDate"] = fix_midnight_enddate(enddates)
            modified_enddate = True
            toUpdate += 1

    if modified and modified_enddate:
        print("  - RoomBooked.EndDate entries updated")
    elif modified_enddate and not modified:
        print(f"[{idx}] Updating item: {item.get('Id')}")
        print("  - RoomBooked.EndDate entries updated")

    return modified or modified_enddate

# Function to send a PUT request to update the item
def put_item(item_id: str, item_data: dict, oauth_token: str = None) -> bool:

    url = f"{URL_EVENTSHORT}/{item_id}"
    
    # Prepare the header
    headers = {
        "Content-Type": "application/json"
    }
    
    # Adding the OAuth2 token if available
    if oauth_token:
        headers["Authorization"] = f"Bearer {oauth_token}"
    
    try:
        response = requests.put(url, json=item_data, headers=headers)
        response.raise_for_status()
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"  [ERROR] Error updating item {item_id}: {e}")
        return False


def main():
    
    # Usage instructions
    parser = argparse.ArgumentParser(
        description="Update EndDate in EventShort items"
    )

    parser.add_argument(
        "eventlocation",
        help="Event location (e.g. 'noi')"
    )

    parser.add_argument(
        "token",
        help="OAuth2 token (if not provided, it will be obtained automatically)"
    )

    args = parser.parse_args()

    eventlocation = args.eventlocation
    oauth_token = args.token

    print("-" * 70)
    print("UPDATE ENDDATE FIELDS")
    print("-" * 70 + "\n")
       
    # Retrieve the items
    items = get_items(eventlocation)
    
    if not items:
        print("No items found. Ending script.\n")
        return
    
    # Update the items
    successful = 0
    failed = 0
    
    for idx, item in enumerate(items, 1):
        item_id = item.get("Id")
        
        # Update the values in EndDate and RoomBooked.[*].EndDate
        if update_item(item, idx):
            if put_item(item_id, item, oauth_token):
                print(f"   [OK] Item updated successfully\n")
                successful += 1
            else:
                failed += 1
                print(f"  [ERROR] Failed to update item {item_id}\n")
    
    # Summary
    print("-" * 70)
    print("SUMMARY")
    print("-" * 70)
    print(f"Total items processed: {len(items)}")
    print(f"[OK] Successful updates: {successful}")
    print(f"[OK] Items to update: {toUpdate}")
    print(f"[ERROR] Failed updates: {failed}")
    print("-" * 70)


if __name__ == "__main__":
    main()