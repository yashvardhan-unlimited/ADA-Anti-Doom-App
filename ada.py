import os
import sys

DEMO = os.environ.get("ADA_DEMO") == "1"
if DEMO:
    from backend import demo
    demo.keep_apart()  # before anything else is imported
from backend import removal, window
from backend.startup import QUIET

if window.FLAG in sys.argv:
    window.run(sys.argv[-1])
elif removal.STOP in sys.argv:
    removal.stop()
elif removal.DELETE in sys.argv:
    removal.stop()
    removal.delete_data()
elif not DEMO or QUIET in sys.argv or demo.begin():
    from backend.app import main  # only now, because the others don't need it
    main(open_dashboard=QUIET not in sys.argv)
