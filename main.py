import requests
import subprocess
import os
import shutil
from pathlib import Path
from urllib.parse import urlparse, urlunparse

# --- 1. CONFIGURATION (Generalized) ---
DOC_CONFIG = {
    "Doc_1": os.getenv("URL_DOC_1"),
    "Doc_2": os.getenv("URL_DOC_2")
}

FINAL_DIR = os.getenv("SYNC_FINAL_DIR")
TEMP_DIR = os.getenv("SYNC_TEMP_DIR")
BASE_NAME = os.getenv("SYNC_BASE_NAME")

# Core Logic
def get_direct_download_url(url):
    """
    Strips existing query parameters and forces ?download=1.
    Ensures SharePoint links trigger a raw file download.
    """
    if not url:
        return None
    parsed = urlparse(url)
    # Rebuild URL using only the base parts, then add our parameter
    clean_url = urlunparse((parsed.scheme, parsed.netloc, parsed.path, '', '', ''))
    return f"{clean_url}?download=1"

def clean_and_prep(directory):
    if os.path.exists(directory):
        shutil.rmtree(directory)
    os.makedirs(directory, exist_ok=True)

def download_file(url, target_path):
    direct_url = get_direct_download_url(url)
    print(f"  ⏬ Downloading from: {direct_url}")
    
    response = requests.get(direct_url, timeout=15)
    response.raise_for_status()
    Path(target_path).write_bytes(response.content)

def convert_to_pdf(input_path, output_dir):
    print(f"  🔄 Converting to PDF...")
    # Normalizing paths for Windows compatibility
    clean_input = os.path.normpath(input_path)
    clean_output = os.path.normpath(output_dir)

    result = subprocess.run([
        "soffice", "--headless", "--convert-to", "pdf", 
        clean_input, "--outdir", clean_output
    ], capture_output=True, text=True)

    if result.returncode != 0:
        print(f"❌ Conversion Error: {result.stderr}")
        raise subprocess.CalledProcessError(result.returncode, result.args)

def finalize_build(staging, production):
    print(f"\n🚀 Promoting staging to production...")
    # Normalize production path for the move
    prod_path = os.path.normpath(production)
    
    if os.path.exists(prod_path):
        shutil.rmtree(prod_path)
    
    shutil.move(staging, prod_path)
    print(f"✨ Success! Files available in: {prod_path}")

# Orchestrator
def main():
    if not all([DOC_CONFIG["Doc_1"], DOC_CONFIG["Doc_2"], FINAL_DIR, TEMP_DIR, BASE_NAME]):
        print("❌ Error: Missing environment variables. Please check your .env file via the launcher.")
        return

    try:
        abs_temp = os.path.abspath(TEMP_DIR)
        abs_final = os.path.abspath(FINAL_DIR)

        clean_and_prep(abs_temp)
        
        for label, url in DOC_CONFIG.items():
            print(f"\n--- Synchronizing [{label.replace('_', ' ').upper()}] ---")
            docx_path = os.path.join(abs_temp, f"{BASE_NAME}_{label}.docx")
            
            download_file(url, docx_path)
            convert_to_pdf(docx_path, abs_temp)
            print(f"  ✅ {label} processed successfully.")

        finalize_build(abs_temp, abs_final)

    except Exception as e:
        print(f"\n❌ PIPELINE FAILED: {e}")
        print("⚠️ Rollback: Production directory was not modified.")

if __name__ == "__main__":
    main()