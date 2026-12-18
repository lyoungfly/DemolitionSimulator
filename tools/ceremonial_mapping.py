"""Fracture map shared by GLB writer and proof renderer."""
def core(key):
    if key in ('OAK','RED','LAC','POLY','HEXI','PLAQUE','TABLET','SIGN','DRAGON','JADE','BLUE','LAND','DUSK','GOLD','BROCADE'):return 'ASH'
    if key in ('BR','PAT','VERDIGRIS'):return 'COPPER'
    return {'WS':'QUARRY','HM':'CHALK','MA':'CHALK','TILE':'TERRA','GD':'CORE','RG':'GR','CE':'CLAY','PA':'IR'}.get(key,key)
