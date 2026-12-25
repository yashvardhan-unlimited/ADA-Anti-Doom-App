import threading


def run(job, *args):
    """Do something slow without making the rest of ADA wait. Never keeps ADA from quitting."""
    threading.Thread(target=job, args=args, daemon=True).start()
