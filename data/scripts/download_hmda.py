"""Verify the official HMDA data publication landing page."""
from urllib.request import urlopen
URL="https://ffiec.cfpb.gov/data-publication/2024"
if __name__ == "__main__":
    with urlopen(URL,timeout=20) as response: print(f"HTTP {response.status}: {response.url}")
