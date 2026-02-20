from playwright.sync_api import sync_playwright
import pandas as pd
import time

SEARCH_TERM = "عسل"
START_PAGE = 36  
URL = "https://maroof.sa/"

results = []

def save_data(data_list):
    if not data_list: return
    df = pd.DataFrame(data_list)
    cols = ["الاسم التجاري", "رقم الجوال", "موقع ويب", "انستجرام", "تويتر", "سناب شات", "تيك توك", "نبذة عن العمل"]
    for col in cols:
        if col not in df.columns: df[col] = "غير متوفر"
    df = df[cols]
    df.to_excel(f"maroof_{SEARCH_TERM}_part2.xlsx", index=False)
    print(f"💾 تم حفظ البيانات حتى الآن في الملف.. الإجمالي: {len(data_list)}")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    
    # زيادة وقت الانتظار الافتراضي لـ 60 ثانية
    page.set_default_timeout(60000)
    
    print(f"🚀 إعادة تشغيل السكريبت من صفحة {START_PAGE}...")
    
    def safe_goto(target_url):
        """دالة لإعادة المحاولة لو حصل Timeout"""
        for i in range(3): # يحاول 3 مرات
            try:
                page.goto(target_url, wait_until="networkidle", timeout=60000)
                return True
            except:
                print(f"⚠️ فشل التحميل، محاولة رقم {i+1}...")
                time.sleep(5)
        return False

    if not safe_goto(URL):
        print("❌ الموقع مش راضي يفتح خالص!")
        browser.close()
        exit()

    try:
        page.wait_for_selector("#keyword")
        page.fill("#keyword", SEARCH_TERM)
        page.click(".search-btn")
        page.wait_for_selector(".storeCard", timeout=30000)

        if START_PAGE > 1:
            print(f"⏭️ جاري القفز لصفحة {START_PAGE}...")
            for p_num in range(1, START_PAGE):
                next_btn = page.locator("a.page-link:has-text('التالي')")
                if next_btn.count() > 0:
                    next_btn.click()
                    # انتظار تحميل الكروت في كل صفحة تخطي
                    page.wait_for_selector(".storeCard", timeout=30000)
                    time.sleep(1)
                else: break
            print(f"📍 وصلنا لصفحة {START_PAGE} بنجاح!")

        current_page = START_PAGE
        
        while True:
            print(f"\n📑 جاري العمل على الصفحة رقم: {current_page}")
            try:
                page.wait_for_selector(".storeCard", timeout=30000)
            except:
                print("🔄 الصفحة مهنجة، بعمل Refresh...")
                page.reload()
                page.wait_for_selector(".storeCard", timeout=30000)
            
            time.sleep(2)
            stores_count = page.locator(".storeCard").count()
            
            for i in range(stores_count):
                try:
                    store_card = page.locator(".storeCard").nth(i)
                    store_card.click()
                    page.wait_for_selector(".info-card", timeout=20000)
                    
                    def get_text(selector):
                        try:
                            t = page.locator(selector).first.inner_text().strip()
                            return t if t else "غير متوفر"
                        except: return "غير متوفر"

                    name = get_text("div.data-key:has-text('الاسم التجاري') + div.data-value")
                    about = get_text("div.data-key:has-text('نبذه عن العمل') + div.data-value")
                    phone_raw = get_text("span.data-value:has-text('05')")
                    phone = phone_raw if "05" in phone_raw else "غير متوفر"

                    store_data = {
                        "الاسم التجاري": name, "رقم الجوال": phone,
                        "موقع ويب": "غير متوفر", "انستجرام": "غير متوفر", "تويتر": "غير متوفر",
                        "سناب شات": "غير متوفر", "تيك توك": "غير متوفر", "نبذة عن العمل": about
                    }

                    try:
                        links = page.locator(".media-item a").element_handles()
                        for link in links:
                            href = link.get_attribute("href")
                            if not href: continue
                            h = href.lower()
                            if "instagram.com" in h: store_data["انستجرام"] = href
                            elif "twitter.com" in h or "x.com" in h: store_data["تويتر"] = href
                            elif "snapchat.com" in h: store_data["سناب شات"] = href
                            elif "tiktok.com" in h: store_data["تيك توك"] = href
                            elif "http" in h: store_data["موقع ويب"] = href
                    except: pass

                    results.append(store_data)
                    print(f"✅ {len(results)}: {name}")
                    page.go_back()
                    page.wait_for_selector(".storeCard", timeout=20000)
                except Exception as e:
                    print(f"⚠️ مشكلة في متجر، هجرب اللي بعده...")
                    page.goto(page.url) # ريفرش بسيط
                    continue

            save_data(results)

            next_button = page.locator("a.page-link:has-text('التالي')")
            if next_button.count() > 0:
                parent_class = next_button.locator("..").get_attribute("class")
                if "disabled" in (parent_class or ""): break
                next_button.click()
                current_page += 1
                time.sleep(3)
            else: break

    except Exception as e:
        print(f"❌ خطأ كبير: {e}")
        save_data(results) # حفظ آخر حاجة وصل لها قبل ما يقفل

    browser.close()