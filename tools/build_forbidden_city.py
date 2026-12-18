"""Blender --background --python tools/build_forbidden_city.py [-- 1 ... 27 scene]."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from palace_roof import *
L=Set('FC')
if any(L.want(i) for i in range(13,18)):roof(L)
if any(L.want(i) for i in [*range(1,13),27]):
    from palace_arch import architecture
    architecture(L)
if any(L.want(i) for i in range(18,27)):
    from palace_treasures import treasures
    treasures(L)
if not args or 'all' in args or 'scene' in args:
    from palace_level import palace
    palace(L)
print('FC_OK',args)
