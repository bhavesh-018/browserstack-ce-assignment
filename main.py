"""
El País Opinion Scraper
BrowserStack Technical Assignment
"""

import os
from dotenv import load_dotenv

load_dotenv()

BROWSERSTACK_USERNAME = os.getenv("BROWSERSTACK_USERNAME")
BROWSERSTACK_ACCESS_KEY = os.getenv("BROWSERSTACK_ACCESS_KEY")


def main():
    print("Environment loaded.")
    print(f"BrowserStack user: {BROWSERSTACK_USERNAME}")


if __name__ == "__main__":
    main()
