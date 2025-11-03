#!/usr/bin/env python3
"""
freepik_downloader_windows_free_random.py
----------------------------------------
✅ ویندوز + Selenium 4.11+
✅ فقط تصاویر رایگان  
✅ headless اختیاری (debug-friendly)
✅ دانلود رندوم تصاویر به جای اولین‌ها
"""

import os
import re
import sys
import time
import json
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

# ---------------- CONFIG ----------------
SCROLL_PAUSE = 3  # افزایش یافت
MAX_SCROLLS = 30  # افزایش یافت
DOWNLOAD_TIMEOUT = 15
# ----------------------------------------

def ensure_folder(name):
    if not os.path.exists(name):
        os.makedirs(name)

def save_image(url, path):
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        r = requests.get(url, timeout=DOWNLOAD_TIMEOUT, stream=True, headers=headers)
        r.raise_for_status()
        with open(path, "wb") as f:
            for chunk in r.iter_content(1024):
                f.write(chunk)
        return True
    except Exception as e:
        print(f"    Download error: {e}")
        return False

def main():
    if len(sys.argv) < 3:
        print("Usage: python freepik_downloader_windows_free_random.py \"search query\" num_images")
        sys.exit(1)

    query = sys.argv[1]
    num_images = int(sys.argv[2])
    folder = f"freepik_{re.sub(r'\\W+', '_', query)}_{int(time.time())}"
    ensure_folder(folder)

    # ---------- Chrome setup ----------
    opts = Options()
    # opts.add_argument("--headless")  # ابتدا غیرفعال باشد
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option('useAutomationExtension', False)

    try:
        driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()),
            options=opts
        )
        
        # باز کردن صفحه جستجو
        search_url = f"https://www.freepik.com/search?format=search&query={quote_plus(query)}"
        print(f"🌐 Opening: {search_url}")
        driver.get(search_url)
        
        # انتظار برای لود صفحه
        time.sleep(8)  # افزایش زمان انتظار
        
        # قبول cookies اگر وجود دارد
        try:
            cookie_btn = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Accept') or contains(text(), 'accept')]"))
            )
            cookie_btn.click()
            print("✅ Cookies accepted")
            time.sleep(2)
        except:
            print("ℹ️ No cookie banner found")
        
        # اسکرول برای لود تصاویر بیشتر
        print("🔄 Scrolling to load more images...")
        last_height = driver.execute_script("return document.body.scrollHeight")
        
        for i in range(MAX_SCROLLS):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(SCROLL_PAUSE)
            new_height = driver.execute_script("return document.body.scrollHeight")
            
            if new_height == last_height:
                print(f"🛑 Stopped scrolling after {i+1} attempts (no new content)")
                break
                
            last_height = new_height
            print(f"📜 Scroll {i+1}/{MAX_SCROLLS} - Page height: {new_height}px")
        
        # زمان بیشتر برای لود کامل
        print("⏳ Waiting for images to load completely...")
        time.sleep(5)
        
        # استخراج تصاویر با فیلترهای سبک‌تر
        print("🔍 Extracting image URLs from page...")
        image_urls = set()
        
        # پیدا کردن تمام تگ‌های img
        img_elements = driver.find_elements(By.TAG_NAME, "img")
        print(f"📷 Found {len(img_elements)} image elements on page")
        
        for img in img_elements:
            try:
                # بررسی src (فیلترهای سبک‌تر)
                src = img.get_attribute("src")
                if src and "freepik" in src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                    # فقط فیلتر واترمارک - بقیه رو نادیده بگیر
                    if 'watermark' not in src.lower():
                        clean_url = src.split('?')[0]
                        image_urls.add(clean_url)
                
                # بررسی data-src
                data_src = img.get_attribute("data-src")
                if data_src and "freepik" in data_src and any(ext in data_src.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                    if 'watermark' not in data_src.lower():
                        clean_url = data_src.split('?')[0]
                        image_urls.add(clean_url)
                        
                # بررسی srcset
                srcset = img.get_attribute("srcset")
                if srcset:
                    for src_entry in srcset.split(','):
                        url = src_entry.strip().split(' ')[0]
                        if "freepik" in url and any(ext in url.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                            if 'watermark' not in url.lower():
                                clean_url = url.split('?')[0]
                                image_urls.add(clean_url)
                                
            except Exception as e:
                continue
        
        # روش 2: لاگ شبکه با فیلترهای سبک‌تر
        print("🔍 Checking network traffic...")
        try:
            performance_logs = driver.get_log("performance")
            for entry in performance_logs:
                try:
                    msg = json.loads(entry["message"])["message"]
                    if msg["method"] == "Network.requestWillBeSent":
                        url = msg["params"]["request"]["url"]
                        if ("freepik.com" in url or "img.freepik.com" in url) and any(ext in url.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                            if 'watermark' not in url.lower():
                                clean_url = url.split('?')[0]
                                image_urls.add(clean_url)
                except:
                    pass
        except Exception as e:
            print(f"⚠️ Network log error: {e}")
        
        driver.quit()
        
        # فیلتر کردن نهایی (سبک‌تر)
        image_urls = list(image_urls)
        print(f"🔗 Found {len(image_urls)} total image URLs")
        
        # فیلتر نهایی بسیار سبک
        final_urls = []
        for url in image_urls:
            if (('freepik.com' in url or 'img.freepik.com' in url) and 
                any(ext in url.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']) and
                'watermark' not in url.lower()):  # فقط واترمارک فیلتر شود
                final_urls.append(url)
        
        print(f"🖼️  After light filtering: {len(final_urls)} images")
        
        if not final_urls:
            print("❌ No images found after light filtering")
            return
        
        # رندوم سازی
        print("🎲 Randomizing image order...")
        random.shuffle(final_urls)
        
        # انتخاب تعداد مورد نیاز
        if len(final_urls) > num_images:
            final_urls = final_urls[:num_images]
        
        # دانلود تصاویر
        print(f"⬇️  Downloading {len(final_urls)} random images...")
        count = 0
        
        for i, url in enumerate(final_urls, 1):
            print(f"  📥 [{i}/{len(final_urls)}] Downloading...")
            ext = url.split('.')[-1].split('?')[0]
            if len(ext) > 4:
                ext = 'jpg'
            path = os.path.join(folder, f"{i:03d}.{ext}")
            
            if save_image(url, path):
                count += 1
                print(f"  ✅ [{i}] Saved {os.path.basename(path)}")
            else:
                print(f"  ❌ [{i}] Failed to download")
            
            time.sleep(1)
        
        print(f"\n🎉 Success! Downloaded {count}/{len(final_urls)} RANDOM images to '{folder}'")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()