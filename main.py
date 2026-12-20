from app.config import APP_NAME
from app.bot import run_bot


def main():
    print(f"Starting {APP_NAME}...")
    run_bot()


if __name__ == "__main__":
    main()