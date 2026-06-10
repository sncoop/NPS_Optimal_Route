## Purpose: 
Create an optimal route to all the national parks in the lower 48 states of the USA given a "Home" start and stop location and then export results as a map layout and directions table.

## Inputs: 
Download data from: https://data-usdot.opendata.arcgis.com/datasets/usdot::national-parks/about

Workspace: Where inputs and outputs will be stored, a path to a folder that ArcGIS can read/write to (where downloaded data is stored) (make sure to flip '/')

Username: For author credits

Home: For the route start and end location. Example for OSU Campus is "44.564, -123.279"

## Workflow:
1. Download data from: https://data-usdot.opendata.arcgis.com/datasets/usdot::national-parks/about
    a. Place in a folder (you will need the folder path for workspace)
2. Open ArcGIS Pro -> Start without Template
    a. Need to sign because we will use the OSU enterprise network dataset and network analysis credits
3. Click Insert -> New Map
4. Click Analysis -> Python -> Python Notebook
5. Copy and Paste nps_route.py lines into code block and hit run
    a. You will need to input workspace, home, and username
    b. routing takes a couple of minutes

## Outputs:
Route Layer (Layer with details on how all the parks, and home location, are optimally routed)

Map Layout (Map Frame, Title, Author, Credits, Date, Orientation, Legend)

Table of step by step directions
