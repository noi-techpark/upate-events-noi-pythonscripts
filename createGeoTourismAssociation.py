import requests
from collections import defaultdict
from shapely import wkt
from shapely.ops import unary_union
import os
from dotenv import load_dotenv

load_dotenv()

OAUTH_TOKEN_ENDPOINT = os.getenv("OAUTH_TOKEN_ENDPOINT")
OAUTH_CLIENT_ID = os.getenv("OAUTH_CLIENT_ID")
OAUTH_CLIENT_SECRET = os.getenv("OAUTH_CLIENT_SECRET")

URL_MUNICIPALITY = os.getenv("URL_MUNICIPALITY")
URL_TOURISM_ASSOCIATION = os.getenv("URL_TOURISM_ASSOCIATION")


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

# -----------------------------
# merge polygons
# -----------------------------
def merge_polygons(wkt_list):
    geoms = []

    for g in wkt_list:
        if g:
            try:
                geom = wkt.loads(g).buffer(0)  # fix geometrie
                geoms.append(geom)
            except:
                continue

    if not geoms:
        return None

    merged = unary_union(geoms)
    return merged.wkt

def build_geo_structure(item, wkt_linestring):
    # base structure
    geo = {
        "track": {
            "Default": True,
            "Gpstype": None,
            "Altitude": None,
            "Geometry": None,
            "Latitude": None,
            "Longitude": None,
            "AltitudeUnitofMeasure": None
        },
        "position": {
            "Default": False,
            "Gpstype": None,
            "Altitude": None,
            "Geometry": None,
            "Latitude": None,
            "Longitude": None,
            "AltitudeUnitofMeasure": None
        }
    }

    gps_info = item.get("GpsInfo", [])

    # if GPS exists 
    if gps_info:
        gps = gps_info[0]
        geo["position"]["Gpstype"] = gps.get("Gpstype")
        geo["position"]["Altitude"] = gps.get("Altitude")
        geo["position"]["Geometry"] = "POINT ({} {})".format(gps.get("Longitude"), gps.get("Latitude"))
        geo["position"]["Latitude"] = gps.get("Latitude")
        geo["position"]["Longitude"] = gps.get("Longitude")
        geo["position"]["AltitudeUnitofMeasure"] = gps.get("AltitudeUnitofMeasure")

    # geometry from GeoShape API
    if wkt_linestring:
        geo["track"]["Geometry"] = wkt_linestring

    return geo

def clean_text_fields(detail):
    if not detail:
        return detail

    for lang, content in detail.items():
        if not isinstance(content, dict):
            continue

        for field in ["BaseText", "IntroText"]:
            value = content.get(field)

            # If value is None, skip it
            if value is None:
                continue

            # If it's an empty string or only whitespace → set to None
            if isinstance(value, str) and value.strip() == "":
                content[field] = None

    return detail

# Function to send a PUT request to update the item
def put_item(item_id: str, item_data: dict, oauth_token: str = None) -> bool:
    
    # Prepare the header
    headers = {
        "Content-Type": "application/json"
    }
    
    # Adding the OAuth2 token if available
    if oauth_token:
        headers["Authorization"] = f"Bearer {oauth_token}"
    
    try:
        response = requests.put(f"{URL_TOURISM_ASSOCIATION}/{item_id}", json=item_data, headers=headers)
        response.raise_for_status()
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"  [ERROR] Error updating item: {e}")
        return False


# -----------------------------
# MAIN
# -----------------------------
def main():
    print("Download municipalities...")

    response = requests.get(URL_MUNICIPALITY)
    response.raise_for_status()

    municipalities = response.json()

    tourism_association_polygons = defaultdict(list)

    print("Processing municipalities...")

    for item in municipalities:

        tourism_association = item.get("Tourismassociation")
        if not tourism_association:
            print(f"[WARN] No tourism association for {item.get('Id')}")
            continue

        tourism_association_id = tourism_association.get("Id")

        # Geometry direct from Geo
        geo = item.get("Geo", {})
        position = geo.get("track", {})
        geometry = position.get("Geometry")

        if not geometry:
            print(f"[WARN] No geometry for {item.get('Id')}")
            continue

        tourism_association_polygons[tourism_association_id].append(geometry)

    print("\nMerging per tourism association...")

    merged_tourism_associations = {}

    for tourism_association_id, wkts in tourism_association_polygons.items():
        print(f"Tourism Association {tourism_association_id} ({len(wkts)} comuni)")

        merged_wkt = merge_polygons(wkts)

        if merged_wkt:
            merged_tourism_associations[tourism_association_id] = merged_wkt
            print("[OK]")
        else:
            print("[ERROR] Merge failed")

    # -----------------------------
    # OUTPUT
    # -----------------------------
    print("\nRISULTATI:\n")

    oauth_token = get_oauth_token()

    tourism_association_response = requests.get(URL_TOURISM_ASSOCIATION)
    tourism_association_response.raise_for_status()

    tourism_associations = tourism_association_response.json()

    for i,item in enumerate(tourism_associations, start=1):
        
        detail = item.get("Detail")
        id = item.get("Id")

        item["Detail"] = clean_text_fields(detail)

        geom = merged_tourism_associations.get(id) 
        
        # Remove GpsPoints if exists
        item.pop("GpsPoints", None)

        #print(geom)
        if not geom:
            print(f"   [WARN] No geometry for tourism association {id}, skipping update\n")
            print(f"   {URL_TOURISM_ASSOCIATION + '/' + id} \n")
            continue

        item["Geo"] = build_geo_structure(item, geom)


        if put_item(id, item, oauth_token):
            print(f"   [OK] Item updated successfully\n")
        else:
            print(f"   [ERROR] Failed to update tourism association\n")

    print("COMPLETATO")


if __name__ == "__main__":
    main()