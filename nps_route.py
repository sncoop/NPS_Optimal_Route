# imports
import arcpy
import datetime
import pandas as pd

# environment, inputs, and outputs
workspace = input("Enter a folder path where we will store inputs/outputs: ") # "C:/Users/.../GEOG 562/Final Project"
home = input("Enter lat, long as the route start and end stop: ") # OSU Campus: "44.564, -123.279"
username = input("Enter OSU Email: ")
gdb =  f"{workspace}/Default.gdb" # geodatabase path
nps = f"{workspace}/nps_boundary/nps_boundary.shp" # downloaded nps data path
output_route = f"{gdb}/optimized_stops" # where route will be stored
direction_points = f"{gdb}/route_directions_points" # where direction table will be stored

try:
    # Create the File Geodatabase
    arcpy.management.CreateFileGDB(workspace, "Default")

    # export national parks in lower 48 only
    arcpy.management.MakeFeatureLayer(nps, "nps_lyr")
    arcpy.conversion.ExportFeatures(
        in_features="nps_lyr", 
        out_features=f"{gdb}/national_parks", 
        where_clause="UNIT_TYPE = 'National Parks' AND STATE NOT IN('AK', 'HI', 'AS', 'GU','VI', 'PR')"
    )

    # create points to represent the national parks
    park_points = arcpy.management.FeatureToPoint(
        'national_parks', 
        'park_points', 
        'INSIDE') # use "INSIDE" so point is not (as likely to be) in an "unrouteable" area
    # needs to be a layer to be loaded into a route as stops
    arcpy.management.MakeFeatureLayer(park_points, "park_points_lyr")

    # create home point
    coords = home.split(',')
    lat = float(coords[0].strip())
    long = float(coords[1].strip())
    home_point = arcpy.PointGeometry(arcpy.Point(long, lat), arcpy.Describe(park_points).spatialReference)

    # network analysis -> route
    network_dataset_url = "https://osugisci.maps.arcgis.com/"
    route = arcpy.nax.Route(network_dataset_url)
    route.searchTolerance = 50000 # remote parks/island parks might be missed due to search radius/routability
    route.searchToleranceUnits = arcpy.nax.DistanceUnits.Meters
    route.timeOfDay = datetime.datetime(2026, 5, 29, 8, 0, 0) # departure time
    route.travelMode = arcpy.nax.GetTravelModes(network_dataset_url)["Driving Time"] # car travel
    route.findBestSequence = True # reorder stops to find the best sequence 
    route.preserveFirstStop = True # keep "Home" as first stop
    route.preserveLastStop = True # keep "Home" as last stop 
    route.returnToStart = True # make it a loop
    route.allowSaveLayerFile = True # so we can visualize route on the Map
    route.returnDirections = True # so we can print directions

    # insert Home first so it is the first stop (and last since its a loop)
    with route.insertCursor(arcpy.nax.RouteInputDataType.Stops, ["SHAPE@", "Name"]) as cur:
        cur.insertRow([home_point, "HOME LOCATION"])
    # load park points as stops
    field_mappings = route.fieldMappings(arcpy.nax.RouteInputDataType.Stops)
    field_mappings["Name"].mappedFieldName = "UNIT_NAME"
    route.load(arcpy.nax.RouteInputDataType.Stops, "park_points_lyr", field_mappings, append=True)

    # calculate TSP
    print("routing...")
    result = route.solve()

    # export the results to a feature class and add layer to map as well as export the directions
    if result.solveSucceeded:
        result.export(arcpy.nax.RouteOutputDataType.Routes, output_route)
        route_lyr = arcpy.management.MakeFeatureLayer(output_route, "route_lyr")
        result.export(arcpy.nax.RouteOutputDataType.DirectionPoints, direction_points)
    else:
        print("Solved failed")
        print(result.solverMessages(arcpy.nax.MessageSeverity.All))

    # reference project, map, and layer to access symbology
    aprx = arcpy.mp.ArcGISProject("CURRENT")
    m = aprx.listMaps("Map")[0] 
    # turn off nps_lyr
    lyr = m.listLayers("nps_lyr")[0]
    lyr.visible = False
    # update national parks to leaf green
    lyr = m.listLayers("national_parks")[0]
    sym = lyr.symbology
    if sym.renderer.type != "SimpleRenderer":
        sym.updateRenderer("SimpleRenderer")
    sym.renderer.symbol.color = {'RGB': [89, 197, 68, 100]}
    lyr.symbology = sym

    # create layout
    layout = aprx.createLayout(8.5, 11, 'INCH', "Optimal Route")

    # create title
    title_element = aprx.createTextElement(
        layout,
        arcpy.Point(0.5, 10),
        "POINT",
        "Optimal Route for NPS in Lower 48 by Driving Time",
        "Map_Title"
    )
    title_element.textSize = 24

    # create map frame
    def MakeRec_LL(llx, lly, w, h):
        xyRecList = [[llx, lly], [llx, lly+h], [llx+w,lly+h], [llx+w,lly], [llx,lly]]
        array = arcpy.Array([arcpy.Point(*coords) for coords in xyRecList])
        rec = arcpy.Polygon(array)
        return rec
    map_frame = layout.createMapFrame(MakeRec_LL(0.5,4.5,7.5,5), m, "NPS Route")
    usa_extent = arcpy.Extent(-125.0, 24.5, -66.9, 49.4) # extent covering the contiguous USA
    map_frame.camera.setExtent(usa_extent)

    # create a north arrow
    naStyle = aprx.listStyleItems('ArcGIS 2D', 'North_Arrow', 'Compass North 1')[0]
    north_arrow = layout.createMapSurroundElement(arcpy.Point(7,9), 'North_Arrow', map_frame, naStyle, "Compass North Arrow")
    north_arrow.elementWidth = 0.25  

    # create a scale bar
    sbName = 'Double Alternating Scale Bar 1 Metric'
    sbStyle = aprx.listStyleItems('ArcGIS 2D', 'Scale_bar', sbName)[0]
    sbEnv = MakeRec_LL(0.5, 4, 2.5, 0.5)
    scalebar = layout.createMapSurroundElement(sbEnv, 'Scale_bar', map_frame, sbStyle, 'New Scale Bar')

    # create credits
    credits_tag = '<dyn type="layout" name="Optimal Route" property="serviceLayerCredits"/>'
    box_points = arcpy.Array([
        arcpy.Point(4.0, 3.0),  # Bottom-Left
        arcpy.Point(7.5, 3.0),  # Bottom-Right
        arcpy.Point(7.5, 4.5),  # Top-Right
        arcpy.Point(4.0, 4.5)   # Top-Left
    ])
    credits_element = aprx.createTextElement(
        layout, 
        arcpy.Polygon(box_points),
        "POLYGON",
        credits_tag, 
        "Credits"
    )
    credits_element.textSize = 12

    # create legend
    legSi = aprx.listStyleItems('ArcGIS 2D', 'LEGEND', 'Legend 3' )[0]
    leg = layout.createMapSurroundElement(arcpy.Point(0.75,3.5), 'LEGEND', map_frame, legSi, 'New Legend Element')
    leg.elementWidth = 5
    leg.elementHeight = 3
    leg.fittingStrategy = 'AdjustFontSize'
    leg.columnCount = 5
    leg.title = 'NP Routing'
    for item in leg.items:
        if item.name == "park_points_lyr":
            leg.removeItem(item)

    # create date and author text
    author = username.split('@')[0].strip()
    date = datetime.date.today()
    creation_element = aprx.createTextElement(
        layout, 
        arcpy.Point(5, 2), 
        "POINT",
        f'{author} {date}', 
        "Date/Author"
    )
    creation_element.textSize = 18

    layout.openView()

    # print directions
    fields = ["DisplayText"]
    data = [row for row in arcpy.da.SearchCursor(direction_points, fields)]
    df = pd.DataFrame(data, columns=fields)
    print(df)

except Exception as e:
    print(e)
