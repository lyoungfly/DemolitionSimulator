"""Blender --background --python tools/build_british_museum.py [-- arch roof sculpture exhibits scene]"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from museum_export import *
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if not args or 'arch' in args:arch_assets()
if not args or 'roof' in args:roof_assets()
if not args or 'sculpture' in args:
    from museum_sculpture import sculptures
    sculptures()
if not args or 'exhibits' in args:
    from museum_exhibits import exhibits
    exhibits()
if not args or 'scene' in args:
    from museum_level import level
    level()
print('BUILD_OK',args)
