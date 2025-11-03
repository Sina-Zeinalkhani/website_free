#!/usr/bin/env python3
"""
Freepik Downloader
------------------
Download free images and PSD files from Freepik
"""

import os
import re
import sys
import time
import random
import requests
from urllib.parse import quote_plus
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# Configuration
SCROLL_PAUSE = 2
MAX_SCROLLS = 25
DOWNLOAD_TIMEOUT = 20
REQUEST_DELAY = 1

def ensure_folder(name):
    """Create folder if it doesn't exist"""
    if not os.path.exists(name):
        os.makedirs(name)

def save_file(url, path, file_type="image"):
    """Download and save file"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://www.freepik.com/',
            'Accept': '*/*'
        }
        
        response = requests.get(url, timeout=DOWNLOAD_TIMEOUT, headers=headers, stream=True)
        response.raise_for_status()
        
        with open(path, 'wb') as f:
            for chunk in response.iter_content(8192):
                f.write(chunk)
        
        file_size = os.path.getsize(path) / 1024
        return file_size > 10
            
    except Exception as e:
        print(f"    ❌ Download error: {e}")
        return False

def setup_driver():
    """Browser setup"""
    opts = Options()
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option('useAutomationExtension', False)
    
    return webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=opts
    )

def extract_image_urls(driver):
    """Extract image URLs from page"""
    image_urls = set()
    
    print("🔍 Extracting images...")
    
    # Extract from img elements
    img_elements = driver.find_elements(By.TAG_NAME, "img")
    print(f"📷 Found {len(img_elements)} image elements")
    
    for img in img_elements:
        try:
            src = img.get_attribute("src")
            data_src = img.get_attribute("data-src")
            
            for url in [src, data_src]:
                if url and any(ext in url.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                    if 'freepik.com' in url or 'img.freepik.com' in url:
                        if 'premium' not in url.lower() and 'watermark' not in url.lower():
                            clean_url = url.split('?')[0]
                            image_urls.add(clean_url)
        except:
            continue
    
    return image_urls

def extract_psd_urls(driver, query):
    """Extract PSD URLs by clicking on items"""
    psd_urls = set()
    
    print("🎨 Searching for PSD files...")
    
    # Find all clickable items (cards)
    cards = driver.find_elements(By.XPATH, "//a[contains(@href, '/psd') or contains(@class, 'card') or contains(@class, 'item')]")
    cards.extend(driver.find_elements(By.XPATH, "//div[contains(@class, 'card') or contains(@class, 'item')]"))
    
    print(f"🔘 Found {len(cards)} potential PSD items")
    
    # Try first 5 items to avoid too many clicks
    for i, card in enumerate(cards[:5]):
        try:
            print(f"   🔎 Checking item {i+1}...")
            
            # Scroll to element and click
            driver.execute_script("arguments[0].scrollIntoView();", card)
            time.sleep(1)
            driver.execute_script("arguments[0].click();", card)
            time.sleep(3)
            
            # Now we're on the detail page, look for download links
            download_links = driver.find_elements(By.XPATH, "//a[contains(@href, 'download') or contains(@href, '.psd')]")
            download_buttons = driver.find_elements(By.XPATH, "//button[contains(text(), 'Download') or contains(text(), 'Free')]")
            
            # Check download links
            for link in download_links:
                href = link.get_attribute("href")
                if href and ('.psd' in href.lower() or 'download' in href.lower()):
                    psd_urls.add(href)
                    print(f"   ✅ Found PSD download: {href[:80]}...")
                    break
            
            # Check download buttons
            for button in download_buttons:
                try:
                    # Click button to see if it reveals download link
                    driver.execute_script("arguments[0].click();", button)
                    time.sleep(2)
                    
                    # Check current URL
                    current_url = driver.current_url
                    if '.psd' in current_url.lower():
                        psd_urls.add(current_url)
                        print(f"   ✅ Found PSD from button: {current_url[:80]}...")
                        break
                except:
                    continue
            
            # Go back to search results
            driver.execute_script("window.history.go(-1)")
            time.sleep(3)
            
        except Exception as e:
            print(f"   ❌ Error checking item {i+1}: {e}")
            # Try to return to search page
            try:
                driver.get(f"https://www.freepik.com/search?format=search&type=psd&query={quote_plus(query)}")
                time.sleep(3)
            except:
                pass
    
    return psd_urls

def main():
    if len(sys.argv) < 3:
        print("Usage: python freepik_downloader.py \"search query\" num_files [--psd]")
        print("Example: python freepik_downloader.py \"business card\" 5 --psd")
        sys.exit(1)

    query = sys.argv[1]
    num_files = int(sys.argv[2])
    download_psd = "--psd" in sys.argv
    
    # Create folders
    timestamp = int(time.time())
    safe_query = re.sub(r'\W+', '_', query)
    
    image_folder = f"freepik_images_{safe_query}_{timestamp}"
    ensure_folder(image_folder)
    
    if download_psd:
        psd_folder = f"freepik_psd_{safe_query}_{timestamp}"
        ensure_folder(psd_folder)

    driver = setup_driver()
    
    # Initialize counters
    image_count = 0
    psd_count = 0
    
    try:
        # Open search page
        if download_psd:
            search_url = f"https://www.freepik.com/search?format=search&type=psd&query={quote_plus(query)}"
        else:
            search_url = f"https://www.freepik.com/search?format=search&query={quote_plus(query)}"
        
        print(f"🌐 Opening: {search_url}")
        driver.get(search_url)
        time.sleep(5)
        
        # Accept cookies
        try:
            cookie_btn = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Accept')]"))
            )
            cookie_btn.click()
            print("✅ Cookies accepted")
            time.sleep(2)
        except:
            print("ℹ️ No cookie banner found")
        
        # Scroll to load content
        print("🔄 Scrolling...")
        last_height = driver.execute_script("return document.body.scrollHeight")
        
        for i in range(MAX_SCROLLS):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(SCROLL_PAUSE)
            new_height = driver.execute_script("return document.body.scrollHeight")
            
            if new_height == last_height:
                print(f"🛑 Stopped scrolling after {i+1} attempts")
                break
            last_height = new_height
        
        # Extract image URLs
        image_urls = extract_image_urls(driver)
        print(f"🖼️ Found {len(image_urls)} images")
        
        # Extract PSD URLs if requested
        psd_urls = set()
        if download_psd:
            psd_urls = extract_psd_urls(driver, query)
            print(f"🎨 Found {len(psd_urls)} PSD files")
        
        # Download images
        if image_urls:
            image_urls = list(image_urls)
            random.shuffle(image_urls)
            
            if len(image_urls) > num_files:
                image_urls = image_urls[:num_files]
            
            print(f"⬇️ Downloading {len(image_urls)} images...")
            
            for i, url in enumerate(image_urls, 1):
                print(f"   📥 [{i}/{len(image_urls)}] Downloading image...")
                ext = url.split('.')[-1].split('?')[0]
                if len(ext) > 4:
                    ext = 'jpg'
                path = os.path.join(image_folder, f"image_{i:03d}.{ext}")
                
                if save_file(url, path, "image"):
                    image_count += 1
                    print(f"   ✅ [{i}] Saved: {os.path.basename(path)}")
                else:
                    print(f"   ❌ [{i}] Download failed")
                
                time.sleep(REQUEST_DELAY)
        
        # Download PSD files
        if download_psd and psd_urls:
            psd_urls = list(psd_urls)
            random.shuffle(psd_urls)
            
            if len(psd_urls) > num_files:
                psd_urls = psd_urls[:num_files]
            
            print(f"⬇️ Downloading {len(psd_urls)} PSD files...")
            
            for i, url in enumerate(psd_urls, 1):
                print(f"   📥 [{i}/{len(psd_urls)}] Downloading PSD...")
                path = os.path.join(psd_folder, f"design_{i:03d}.psd")
                
                if save_file(url, path, "psd"):
                    psd_count += 1
                    print(f"   ✅ [{i}] Saved: {os.path.basename(path)}")
                else:
                    print(f"   ❌ [{i}] PSD download failed")
                
                time.sleep(REQUEST_DELAY)
        
        # Final report
        print(f"\n🎉 Download completed!")
        print(f"   📁 Images folder: '{image_folder}'")
        if download_psd:
            print(f"   📁 PSD folder: '{psd_folder}'")
            print(f"   📊 Images: {image_count}, PSDs: {psd_count}")
        else:
            print(f"   📊 Images downloaded: {image_count}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        driver.quit()

if __name__ == "__main__":
    main()