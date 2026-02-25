from playwright.sync_api import sync_playwright
import pandas as pd
import time

SEARCH_TERM = "قهوة"
URL = "https://maroof.sa/"

results = []

def save_data(data_list):
    """دالة لحفظ البيانات أول بأول"""
    df = pd.DataFrame(data_list)
    cols = ["الاسم التجاري", "رقم الجوال", "موقع ويب", "انستجرام", "تويتر", "سناب شات", "تيك توك", "نبذة عن العمل"]
    # التأكد من وجود الأعمدة حتى لو الداتا ناقصة
    for col in cols:
        if col not in df.columns:
            df[col] = "غير متوفر"
    df = df[cols]
    df.to_excel("maroof_full_database.xlsx", index=False)
    print(f"💾 تم تحديث ملف الإكسيل.. إجمالي السجلات الحالية: {len(data_list)}")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    
    print(f"🚀 انطلاق! البحث عن: {SEARCH_TERM}")
    page.goto(URL, timeout=60000)
    
    try:
        # 1. تنفيذ البحث الأولي
        page.wait_for_selector("#keyword")
        page.fill("#keyword", SEARCH_TERM)
        page.click(".search-btn")
        
        current_page = 1
        
        while True:
            print(f"\n📑 جاري العمل على الصفحة رقم: {current_page}")
            page.wait_for_selector(".storeCard", timeout=20000)
            time.sleep(2) # انتظار استقرار الكروت
            
            stores_count = page.locator(".storeCard").count()
            
            for i in range(stores_count):
                try:
                    # الضغط على المتجر
                    store_card = page.locator(".storeCard").nth(i)
                    store_card.click()
                    
                    page.wait_for_selector(".info-card", timeout=15000)
                    time.sleep(1)

                    def get_text(selector):
                        try:
                            text = page.locator(selector).first.inner_text().strip()
                            return text if text else "غير متوفر"
                        except:
                            return "غير متوفر"

                    name = get_text("div.data-key:has-text('الاسم التجاري') + div.data-value")
                    about = get_text("div.data-key:has-text('نبذه عن العمل') + div.data-value")
                    phone_raw = get_text("span.data-value:has-text('05')")
                    phone = phone_raw if "05" in phone_raw else "غير متوفر"

                    store_data = {
                        "الاسم التجاري": name,
                        "رقم الجوال": phone,
                        "موقع ويب": "غير متوفر", "انستجرام": "غير متوفر", "تويتر": "غير متوفر",
                        "سناب شات": "غير متوفر", "تيك توك": "غير متوفر", "نبذة عن العمل": about
                    }

                    # سحب الروابط
                    try:
                        links = page.locator(".media-item a").element_handles()
                        for link in links:
                            href = link.get_attribute("href")
                            if not href: continue
                            h_low = href.lower()
                            if "instagram.com" in h_low: store_data["انستجرام"] = href
                            elif "twitter.com" in h_low or "x.com" in h_low: store_data["تويتر"] = href
                            elif "snapchat.com" in h_low: store_data["سناب شات"] = href
                            elif "tiktok.com" in h_low: store_data["تيك توك"] = href
                            elif "http" in h_low: store_data["موقع ويب"] = href
                    except: pass

                    results.append(store_data)
                    print(f"✅ {len(results)}: {name}")

                    page.go_back()
                    page.wait_for_selector(".storeCard", timeout=15000)

                except Exception:
                    print(f"⚠️ سجل معلق.. تخطي")
                    page.goto(page.url) # إعادة إنعاش الصفحة
                    page.wait_for_selector(".storeCard")
                    continue

            # حفظ البيانات بعد نهاية كل صفحة
            save_data(results)

            # --- الانتقال للصفحة التالية ---
            next_button = page.locator("a[aria-label='Next']")
            
            # التأكد إن الزرار موجود ومش "Disabled"
            if next_button.count() > 0:
                # فحص الـ class لو فيه كلمة disabled
                parent_class = next_button.locator("..").get_attribute("class")
                if "disabled" in parent_class:
                    print("🏁 وصلنا لآخر صفحة!")
                    break
                
                print("➡️ جاري الانتقال للصفحة التالية...")
                next_button.click()
                current_page += 1
                time.sleep(3) # وقت إضافي لتحميل الصفحة الجديدة
            else:
                print("🏁 لا يوجد صفحات أخرى.")
                break

    except Exception as e:
        print(f"❌ خطأ غير متوقع: {e}")

    browser.close()

print(f"\n✨ المهمة تمت بنجاح! إجمالي المتاجر: {len(results)}")