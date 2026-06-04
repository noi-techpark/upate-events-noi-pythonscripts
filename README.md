<!--
SPDX-FileCopyrightText: NOI Techpark <digital@noi.bz.it>

SPDX-License-Identifier: CC0-1.0
-->

# Guide to Use Python Scripts

This repository contains a set of Python scripts designed to clean, enrich, and standardize data across different endpoints of the system (events, municipalities, regions, and tourism associations).

The scripts address common data quality issues such as inconsistent naming, missing geographic information, and incomplete spatial hierarchies. Each script focuses on a specific task and can be executed independently, while some are designed to work together as part of a data processing workflow.

Below is a quick overview of the available scripts and their purpose:

- [EventShort endpoint](#updatecompletepy)  
  Standardizes venue (room) names across events and fixes legacy data inconsistencies.

- [Municipality endpoint](#creategeomunicipalitypy)  
  Adds GEO multipolygon data to each municipality using shapes retrieved from the GeoShape service.

- [Region endpoint](#creategeoregionpy)  
  Builds region-level GEO multipolygons by merging the geometries of their municipalities.

- [TourismAssociation endpoint](#creategeotourismassociationpy)  
  Generates GEO multipolygons for tourism associations by aggregating the geometries of related municipalities.

Each section below provides details on how the script works, required parameters (if any), and example usage.

## updateComplete.py

This script is used to standardize the names of event venues (rooms) across the system.  
In the past, room names were entered manually, which led to inconsistencies (e.g. the same room having multiple variations of its name). This script automates the process of normalizing those values.

In detail, the script performs the following steps:
- Authenticates against the API using OAuth2 credentials defined in the environment variables
- Reads a CSV file containing mappings between old and new room names
- For each mapping (old value → new value), executes a set of supporting scripts to update all affected events
- Ensures that inconsistent or edge-case data is handled correctly (e.g. invalid dates or uncommon formats)

The script acts as an **orchestrator**, delegating the actual updates to several specialized sub-scripts:

- **updateSpaces**
  - Filters events where the `Space` field matches the old value
  - Updates the fields `Space`, `SpaceDesc`, and `SpaceAbbrev` with the new standardized value

- **updateAnchorVenue**
  - Filters events where the `AnchorVenue` field matches the old value
  - Updates the fields `AnchorVenue` and `AnchorVenueShort`

- **updateEventend**
  - Fixes legacy events where `StartDate` and `EndDate` were both set to `00:00:00`
  - Since the system requires `EndDate > StartDate`, it updates `EndDate` to `23:59:59` to allow further modifications

- **searchOutliers**
  - Performs an additional validation step
  - Detects events not caught by the previous scripts due to uncommon formats or edge cases
  - Helps ensure that all events have been correctly updated

### Parameters

The script requires two parameters:

- **CSV file**
  - Contains the mappings of room names to update
  - Format:
    ```
    old value,new value
    "NOI Foyer","Foyer"
    ```
  - Example files are available in the `Support` folder

- **eventlocation**
  - Specifies which dataset to process
  - Allowed values:
    - `noi`
    - `noibruneck`
    - `ec` (Eurac)
    - `out`

### Example

```
.\updateComplete.py .\Support\noiVenues.csv noi
```

### Running on Windows (PowerShell)

On Windows, use `python` explicitly instead of the `.\script` shebang syntax:

```powershell
python .\updateComplete.py .\Support\noiVenues.csv noi
```

If you haven't set up the virtual environment yet:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python .\updateComplete.py .\Support\noiVenues.csv noi
```

Make sure your `.env` file contains valid credentials (see `.env.example` for the required variables).

## createGeoMunicipality.py

This script is used to enrich each municipality with its corresponding GEO multipolygon.  
The geometries are retrieved from the GeoShape endpoint and then assigned to the municipality items.

In detail, the script performs the following steps:
- Authenticates against the API using OAuth2 credentials defined in the environment variables
- Retrieves the list of municipalities from the configured endpoint
- Retrieves the corresponding geometries (multipolygon shapes) from the GeoShape endpoint
- Matches each municipality with its geometry (normalizing names when necessary)
- Builds the GEO structure in the expected format (including track and position objects)
- Cleans unnecessary or empty fields in the payload
- Updates each municipality by sending a PUT request with the new GEO data

This ensures that every municipality has a consistent and usable geographic representation, which can be used for mapping, spatial queries, and aggregation in higher-level entities such as regions or tourism associations.

Script running:
```
.\createGeoMunicipality.py
```

## createGeoRegion.py

This script is used to enrich each region with its corresponding GEO multipolygon by merging the geometries of its municipalities.

In detail, the script performs the following steps:
- Authenticates against the API using OAuth2 credentials defined in the environment variables
- Retrieves the list of municipalities along with their GEO data
- Groups municipalities by region
- Extracts the multipolygon geometry (in WKT format) from each municipality
- Merges all municipality geometries belonging to the same region using spatial union operations
- Builds the GEO structure in the expected format (including track and position objects)
- Cleans unnecessary or empty fields in the payload
- Updates each region by sending a PUT request with the newly computed GEO multipolygon

This process ensures that each region has a consistent geographic representation derived from its municipalities, making it suitable for map visualization, spatial analysis, and aggregation.

Script running: 
```
.\createGeoRegion.py
```

## createGeoTourismAssociation.py

This script is used to enrich each tourism association with its corresponding GEO multipolygon by merging the geometries of the municipalities that belong to it.

In detail, the script performs the following steps:
- Authenticates against the API using OAuth2 credentials defined in the environment variables
- Retrieves the list of municipalities along with their GEO data
- Groups municipalities by tourism association
- Extracts the multipolygon geometry (in WKT format) from each municipality
- Merges all municipality geometries belonging to the same tourism association using spatial union operations
- Builds the GEO structure in the expected format (including track and position objects)
- Cleans unnecessary or empty fields in the payload
- Updates each tourism association by sending a PUT request with the newly computed GEO multipolygon

This ensures that each tourism association has a consistent and complete geographic representation derived from its municipalities, which is useful for visualization, spatial queries, and territorial analysis.

Script running:
```
.\createGeoTourismAssociation.py
```