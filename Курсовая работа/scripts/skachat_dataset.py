import os
import urllib.request
import ssl
import zipfile

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

ZIP_PATH = os.path.join(RAW_DIR, "uci_credit_card.zip")
UCI_URL = "https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip"


def download_data():
    print(f"Downloading dataset from {UCI_URL}...")
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    req = urllib.request.Request(UCI_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, context=ctx) as response, open(ZIP_PATH, "wb") as out_file:
        data = response.read()
        out_file.write(data)
    print(f"Downloaded {len(data)} bytes to {ZIP_PATH}")

    with zipfile.ZipFile(ZIP_PATH, "r") as zip_ref:
        zip_ref.extractall(RAW_DIR)
        print("Extracted contents:", zip_ref.namelist())


if __name__ == "__main__":
    download_data()
