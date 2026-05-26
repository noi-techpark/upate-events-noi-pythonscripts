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

# Function to retrieve items with the old value in AnchorVenue
def get_items(old_value: str, eventlocation: str) -> list:

    # Requests will handle the automatic encoding
    filter_query = f"eq(AnchorVenue,'{old_value}')"
    
    params = {
        "rawfilter": filter_query,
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

# Function to update a single item by replacing values in AnchorVenue and AnchorVenueShort
def update_item(item: dict, old_value: str, new_value: str) -> dict:

    if "AnchorVenue" in item and isinstance(item["AnchorVenue"], str) and item["AnchorVenue"] == old_value:
        item["AnchorVenue"] = new_value

    if "AnchorVenueShort" in item and isinstance(item["AnchorVenueShort"], str) and item["AnchorVenueShort"] == old_value:
        item["AnchorVenueShort"] = new_value

    return item

# Function to send a PUT request to update the item
def put_item(item_id: str, item_data: dict, oauth_token: str = None) -> bool:

    url = f"{URL_EVENTSHORT}/{item_id}"
    
    # Perpare the header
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
        description="Update AnchorVenue and AnchorVenueShort in EventShort items"
    )

    parser.add_argument(
        "old_value",
        help="Value to search for (e.g. 'NOI Seminar 1')"
    )

    parser.add_argument(
        "new_value",
        help="New value to set (e.g. 'Seminar 1')"
    )

    parser.add_argument(
        "eventlocation",
        help="Event location (e.g. 'noi')"
    )
    
    parser.add_argument(
        "token",
        help="OAuth2 token"
    )

    args = parser.parse_args()

    old_value = args.old_value
    new_value = args.new_value
    eventlocation = args.eventlocation
    token = args.token

    print("-" * 70)
    print("UPDATE ANCHOR VENUE FIELDS")
    print("-" * 70 + "\n")
    
    # Retrieve the items
    items = get_items(old_value, eventlocation)
    
    if not items:
        print("No items found. Ending script.")
        return
    
    # Update the items
    successful = 0
    failed = 0
    
    for idx, item in enumerate(items, 1):
        item_id = item.get("Id")
        print(f"[{idx}/{len(items)}] Updating item: {item_id}")
        
        # Update the values in AnchorVenue and AnchorVenueShort
        updated_item = update_item(item, old_value, new_value)
        
        # Print the updated fields
        print(
            f"  - AnchorVenue: {updated_item.get('AnchorVenue')} | "
            f"AnchorVenueShort: {updated_item.get('AnchorVenueShort')}"
        )
        
        # Send the PUT request
        if put_item(item_id, updated_item, token):
            print(f"  [OK] Item updated successfully\n")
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
    print(f"[ERROR] Failed updates: {failed}")
    print("-" * 70)


if __name__ == "__main__":
    main()