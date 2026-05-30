"""
fetch_toei_reports.py
─────────────────────
Downloads specific Financial Data (決算計数資料) for FY2016-FY2025.
No scraping logic—only direct, reproducible URL mapping.
"""

import os
import requests

# --- PATH CONFIG ---
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWNLOAD_DIR = os.path.join(PROJECT_ROOT, "data", "raw", "toei_reports")

# --- STATIC URL MAPPING ---
# These URLs are sourced from Toei's IR Library.
YEAR_URL_MAP = {
    2025: "https://data.swcms.net/file/toei-anim/dam/jcr:0a4de4de-aabd-4bac-9b35-cb92671dcc75/140120250516556133.pdf",
    2024: "https://data.swcms.net/file/toei-anim/dam/jcr:0673acf4-ab33-4b9b-a0f4-15fb238b90e8/140120240513591646.pdf",
    2023: "https://data.swcms.net/file/toei-anim/dam/jcr:e4f2cc0b-65fe-4156-87f7-045be558f6db/140120230511566083.pdf",
    2022: "https://data.swcms.net/file/toei-anim/dam/jcr:6d800d53-23da-42c3-867f-0e5583be38aa/140120220511540706.pdf",
    2021: "https://data.swcms.net/file/toei-anim/dam/jcr:2e4aabbe-c77c-464c-9e4a-d30edf010310/140120210513415261.pdf",
    2020: "https://corp.toei-anim.co.jp/ja/ir/library/result/main/01/teaserItems1/01/linkList/03/link/20200514_keisu_82th4Q.pdf",
    2019: "https://corp.toei-anim.co.jp/ja/ir/library/result/main/02/teaserItems1/01/linkList/04/link/201903_4Q_keisu.pdf",
    2018: "https://corp.toei-anim.co.jp/ja/ir/library/result/main/03/teaserItems1/01/linkList/04/link/201803_4Q_keisu.pdf",
    2017: "https://corp.toei-anim.co.jp/ja/ir/library/result/main/04/teaserItems1/01/linkList/03/link/201703_4Q_keisu.pdf",
    2016: "https://corp.toei-anim.co.jp/ja/ir/library/result/main/05/teaserItems1/01/linkList/03/link/201603_4Q_keisu.pdf",
}

def fetch_toei_reports():
    if not os.path.exists(DOWNLOAD_DIR):
        os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    headers = {"User-Agent": "Mozilla/5.0"}

    print(f"Target directory: {DOWNLOAD_DIR}")
    
    for fy, url in YEAR_URL_MAP.items():
        file_name = os.path.join(DOWNLOAD_DIR, f"toei_data_fy{fy}.pdf")
        
        if not os.path.exists(file_name):
            print(f"Downloading FY{fy} data...")
            try:
                response = requests.get(url, headers=headers)
                response.raise_for_status()
                with open(file_name, 'wb') as f:
                    f.write(response.content)
                print(f"✓ Saved: {os.path.basename(file_name)}")
            except Exception as e:
                print(f"✗ Failed to download FY{fy}: {e}")
        else:
            print(f"Skipping (already exists): {os.path.basename(file_name)}")

if __name__ == "__main__":
    fetch_toei_reports()