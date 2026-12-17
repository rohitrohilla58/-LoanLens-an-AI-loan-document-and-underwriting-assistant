"""Verify official Fannie Mae Selling Guide topic pages."""
from urllib.request import urlopen
URLS=["https://selling-guide.fanniemae.com/sel/b3-3.1-01/general-income-information","https://selling-guide.fanniemae.com/sel/b3-6-02/debt-income-ratios"]
if __name__ == "__main__":
    for url in URLS:
        with urlopen(url,timeout=20) as response: print(response.status,response.url)
