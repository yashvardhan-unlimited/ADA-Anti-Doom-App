import sys

from backend import window
from backend.startup import QUIET

if window.FLAG in sys.argv:
    window.run(sys.argv[-1])
else:
    from backend.app import main  # only now, because the window doesn't need it
    main(open_dashboard=QUIET not in sys.argv)
