"""Community Cloud entry point. Keep its dependency file beside this script."""
from pathlib import Path
import sys,runpy
root=Path(__file__).resolve().parents[1]
if str(root) not in sys.path:
    sys.path.insert(0,str(root))
runpy.run_path(str(root/'app.py'),run_name='__main__')
