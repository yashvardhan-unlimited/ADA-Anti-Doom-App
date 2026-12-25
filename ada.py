import sys

from backend.app import main
from backend.startup import QUIET

main(open_dashboard=QUIET not in sys.argv)
