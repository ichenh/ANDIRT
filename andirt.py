"""
Apache/Nginx Directory Index Recursion Tool (ANDIRT)
Author: ichenh (physchen.com)
Version: 0.1.0

Description:
    ANDIRT is a specialized Python crawler designed to recursively scrape open directory listings, typically found on Apache/Nginx servers.
    The tool downloads academic document formats (PDF, DOCX, TXT, etc.) and archives (ZIP, TAR, 7Z, etc.) while ignoring non-essential web assets like HTML and CSS files.

    This tool respects server rules and is intended for educational and research purposes only.

Usage:
    python andirt.py [URL] [--output OUTPUT_DIR]

Arguments:
    url (required): 
        The target URL of the directory listing to scrape. Must start with http:// or https://.
    
    --output, -o (optional): 
        The local path where files will be saved. Defaults to "./downloads" in the current directory.

Examples:
    # 1. Basic usage (saves to ./downloads)
    python andirt.py http://archive.ubuntu.com/ubuntu/indices/

    # 2. Specify a custom download folder
    python andirt.py http://example.com/public-datasets/ --output "D:/Research_Data"

Notes:
    - The script implements a 0.1-second delay between requests to avoid server blocking.
    - It automatically skips files that already exist locally.
    - Only files with extensions in ALLOWED_EXTENSIONS will be downloaded.
    - Users must respect the target website's Terms of Service (TOS) and copyright laws.

Warning:
    **Usage of this tool for downloading copyrighted material without permission is strictly prohibited. Users are responsible for complying with target website TOS.**
"""

import os
import time
import requests
import argparse
import logging
from bs4 import BeautifulSoup
from urllib.parse import urljoin, unquote
from concurrent.futures import ThreadPoolExecutor

# Default headers to mimic a legitimate browser
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# Supported academic/data formats
ALLOWED_EXTENSIONS = {
    '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt', '.csv', '.tex', '.bib',
    '.zip', '.tar', '.gz', '.7z', '.rar'
}

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s]: %(message)s")
logger = logging.getLogger()

def is_target_file(filename):
    """
    Check if a file is one of the allowed types based on its extension.

    Args:
        filename (str): The name of the file to check.

    Returns:
        bool: True if the file's extension is in ALLOWED_EXTENSIONS, False otherwise.
    
    Example:
        >>> is_target_file("example.pdf")
        True
        >>> is_target_file("example.html")
        False
    """
    _, ext = os.path.splitext(filename)
    return ext.lower() in ALLOWED_EXTENSIONS

def download_asset(url, save_dir):
    """
    Stream download an asset (file) from the given URL and save it to the specified directory.

    Args:
        url (str): The URL of the file to download.
        save_dir (str): The directory where the file will be saved.

    Returns:
        None: The function saves the file to disk and logs the status.

    Raises:
        Exception: If the file download fails, an exception is logged.

    Example:
        >>> download_asset("http://example.com/file.pdf", "./downloads")
        [DOWNLOADING] file.pdf ...
    """
    filename = unquote(url.split("/")[-1])
    local_path = os.path.join(save_dir, filename)

    if os.path.exists(local_path):
        logger.info(f"[SKIP] Exists: {filename}")
        return

    logger.info(f"[DOWNLOADING] {filename} ...")
    try:
        with requests.get(url, headers=HEADERS, stream=True, timeout=30) as r:
            r.raise_for_status()
            with open(local_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        time.sleep(0.1)  # Respectful delay
    except Exception as e:
        logger.error(f"Failed to retrieve {filename}: {e}")

def traverse_directory(url, local_dir):
    """
    Recursively traverse the directory at the given URL and download valid files.

    This function performs a depth-first search (DFS) on the directory listings,
    downloading files that match the allowed extensions and recursing into subdirectories.

    Args:
        url (str): The URL of the directory to scan.
        local_dir (str): The local directory to save the downloaded files.

    Returns:
        None: The function downloads files to disk and logs progress.

    Raises:
        Exception: If the directory scan fails or a network error occurs, a warning is logged.

    Example:
        >>> traverse_directory("http://example.com/files/", "./downloads")
        [SCANNING] http://example.com/files/
        [DOWNLOADING] file.pdf ...
        [DOWNLOADING] document.zip ...
    """
    if not os.path.exists(local_dir):
        os.makedirs(local_dir)

    logger.info(f"\n[SCANNING] {url}")
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Heuristic: Find all links, ignoring parent directory navigation
        with ThreadPoolExecutor(max_workers=5) as executor:
            for link in soup.find_all("a"):
                href = link.get("href")
                text = link.text.strip()
                
                if not href or href.startswith("?") or href in ["../", "/"]:
                    continue
                if "Parent Directory" in text:
                    continue

                full_url = urljoin(url, href)

                if href.endswith("/"):
                    # It's a directory -> Recurse
                    new_dir = os.path.join(local_dir, unquote(href.strip("/")))
                    executor.submit(traverse_directory, full_url, new_dir)
                elif is_target_file(href):
                    # It's a target asset -> Download
                    executor.submit(download_asset, full_url, local_dir)
                
    except Exception as e:
        logger.warning(f"Access denied or network error at {url}: {e}")

def main():
    """
    Main entry point for the script. Parses command-line arguments and starts the directory traversal.

    This function sets up argument parsing, logs the start of the task, and calls
    `traverse_directory` to begin downloading the files from the specified URL.

    Returns:
        None: The function manages the command-line interface and logging.

    Example:
        >>> python andirt.py http://example.com/files/ --output ./downloads
        Starting archival task for: http://example.com/files/
        [SCANNING] http://example.com/files/
        [DOWNLOADING] file.pdf ...
    """
    parser = argparse.ArgumentParser(
        description="Recursive Open Directory Downloader (Apache/Nginx)",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("url", help="Target URL (e.g., https://example.com/files/)")
    parser.add_argument("--output", "-o", default="./downloads", help="Local output directory")
    
    args = parser.parse_args()
    
    logger.info(f"Starting archival task for: {args.url}")
    traverse_directory(args.url, args.output)
    logger.info("\nTask Completed.")

if __name__ == "__main__":
    main()
