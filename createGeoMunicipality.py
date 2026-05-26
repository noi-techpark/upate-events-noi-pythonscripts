# SPDX-FileCopyrightText: NOI Techpark <digital@noi.bz.it>
#
# SPDX-License-Identifier: AGPL-3.0-or-laterimport json

import requests
import os
from shapely.geometry import shape
from dotenv import load_dotenv

load_dotenv()

OAUTH_TOKEN_ENDPOINT = os.getenv("OAUTH_TOKEN_ENDPOINT")
OAUTH_CLIENT_ID = os.getenv("OAUTH_CLIENT_ID")
OAUTH_CLIENT_SECRET = os.getenv("OAUTH_CLIENT_SECRET")

URL_MUNICIPALITY = os.getenv("URL_MUNICIPALITY")
URL_GEO_SHAPE = os.getenv("URL_GEO_SHAPE")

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


def normalize(item) -> str:
    
    try:
        geometry = item.get("Geometry") or item.get("geometry")
        if not geometry:
            return None

        geom_shape = shape(geometry)
        wkt_linestring = geom_shape.wkt
        return wkt_linestring

    except (KeyError, IndexError, TypeError):
        print("Geometry not found or invalid format")
        return None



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
        response = requests.put(f"{URL_MUNICIPALITY}/{item_id}", json=item_data, headers=headers)
        response.raise_for_status()
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"  [ERROR] Error updating item: {e}")
        return False

def move_geo_after_source(payload):
    geo = payload.pop("Geo", None)

    new_payload = {}
    for k, v in payload.items():
        new_payload[k] = v
        if k == "Source" and geo is not None:
            new_payload["Geo"] = geo

    return new_payload

def main():

    response = requests.get(URL_MUNICIPALITY)
    response.raise_for_status()

    municipalities = response.json()

    # Putting updated items back to the API
    oauth_token = get_oauth_token()

    for i, item in enumerate(municipalities, start=1):
        titleIt = item.get("Detail", {}).get("it", {}).get("Title")
        titleDe = item.get("Detail", {}).get("de", {}).get("Title")
        detail = item.get("Detail")
        id = item.get("Id")
        
        item["Detail"] = clean_text_fields(detail)

        if not titleIt:
            print(f"{i}: Titolo non disponibile")
            continue

        if titleDe != titleIt:
            title = titleIt + "/" + titleDe
        else:
            title = titleIt
        
        mapping = {
            "Rasun Anterselva": "Rasun-Anterselva",
            "San Vigilio": "Marebbe/Enneberg",
            "Santa Cristina Val Gardena": "Santa Cristina Valgardena/St. Christina in Gröden",
            "Tires al Catinaccio": "Tires/Tiers",
            "Senale-S.Felice": "Senale-San Felice/Unsere Liebe Frau im Walde-St. Felix",
            "Badia": "Badia/Abtei",
            "Ora": "Ora/Auer",
            "San Martino": "San Martino in Badia/St. Martin in Thurn",
            "Stelvio": "Stelvio/Stilfs",
            "Selva": "Selva di Val Gardena/Wolkenstein in Gröden"
        }

        title = mapping.get(titleIt, titleIt)

        params = {
            "type": "municipality",
            "searchfilter": title
        }

        try:
            geo_response = requests.get(URL_GEO_SHAPE, params=params)
            geo_response.raise_for_status()
            geo_data = geo_response.json()

            items = geo_data.get("Items", [])
        
            if items:
                if len(items) == 1:
                    name = items[0].get("Name", "Nome non disponibile")
                    print(f"   Title {title} and corrispondenting name : {name}")

                    if item["Geo"] is not None:
                        item.pop("Geo", None)
                    
                    # Create Geo
                    item["Geo"] = build_geo_structure(item, normalize(items[0]))
                    #item = move_geo_after_source(item)

                    # Remove GpsPoints if exists
                    item.pop("GpsPoints", None)

                    if put_item(id, item, oauth_token):
                        print(f"   [OK] Item updated successfully\n")
                    else:
                        print(f"  [ERROR] Failed to update municipality\n")

        except requests.exceptions.RequestException as e:
            print(f"    Errore nella richiesta GeoShape: {e}")
    
    print("\nRicerca completata.")

if __name__ == "__main__":
    main()