"""Blender --background --python tools/build_white_house.py [-- 1 2 ... scene]"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from white_arch import *
L=Set('WH')
architecture(L)
if not args or 'all' in args or any(L.want(i) for i in range(12,22)):
    from white_rooms import furniture
    furniture(L)
if not args or 'all' in args or 'scene' in args:
    from white_level import residence
    residence(L)
print('WH_OK',args)
