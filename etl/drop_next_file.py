import shutil
from pathlib import Path

FEED, INBOX = Path("data/feed"), Path("data/inbox")
PROCESSED, FAILED = Path("data/processed"), Path("data/failed")


def already_seen(name):
    return any((folder / name).exists() for folder in (INBOX, PROCESSED, FAILED))


def main():
    INBOX.mkdir(parents=True, exist_ok=True)
    for f in sorted(FEED.glob("orders_*.csv")):
        if not already_seen(f.name):
            shutil.copy(f, INBOX / f.name)
            print("Dropped", f.name)
            return f.name
    print("No new feed files left")
    return None


if __name__ == "__main__":
    main()
