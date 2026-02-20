from playwright.sync_api import sync_playwright
import pandas as pd
import time

SEARCH_TERM = "قهوة"
URL = "https://maroof.sa/"

results = []

with sync_playwright() as p:
    # headless=False عشان تشوف العملية قدام عينك
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    
    print(f"🚀 جاري فتح منصة معروف للبحث عن: {SEARCH_TERM}")
    page.goto(URL, timeout=60000)
    
    try:
        # 1. البحث
        page.wait_for_selector("#keyword")
        page.fill("#keyword", SEARCH_TERM)
        page.click(".search-btn")
        
        # انتظار تحميل الكروت
        page.wait_for_selector(".storeCard", timeout=20000)
        time.sleep(2) # راحة بسيطة للتأكد من استقرار الصفحة
        
        # 2. حصر عدد الكروت في الصفحة الحالية
        stores_count = page.locator(".storeCard").count()
        print(f"✅ تم العثور على {stores_count} متجر في الصفحة الأولى")

        for i in range(stores_count):
            try:
                # الضغط على كارت المتجر (الصور أو العنوان)
                # بنستخدم nth(i) عشان نفتح واحد واحد
                store_card = page.locator(".storeCard").nth(i)
                store_card.click()
                
                # انتظار تحميل صفحة البيانات
                page.wait_for_selector(".info-card", timeout=10000)
                time.sleep(1)

                # --- سحب البيانات ---
                
                # الاسم التجاري
                try:
                    name = page.locator("div.data-key:has-text('الاسم التجاري') + div.data-value").inner_text().strip()
                except: name = "غير متوفر"

                # نبذة عن العمل
                try:
                    about = page.locator("div.data-key:has-text('نبذه عن العمل') + div.data-value").inner_text().strip()
                except: about = "غير متوفر"

                # رقم خدمة العملاء
                try:
                    phone = page.locator("span.data-key:has-text('خدمة عملاء') + span.data-value").inner_text().strip()
                except: phone = "غير متوفر"

                # رابط الموقع
                try:
                    website = page.locator(".website-img + .media-info a").get_attribute("href")
                except: website = "غير متوفر"

                # رابط انستجرام
                try:
                    instagram = page.locator(".instgram-img + .media-info a").get_attribute("href")
                except: instagram = "غير متوفر"

                print(f"🔎 تم سحب: {name} | جوال: {phone}")

                results.append({
                    "الاسم التجاري": name,
                    "رقم الجوال": phone,
                    "نبذة": about,
                    "الموقع الإلكتروني": website,
                    "انستجرام": instagram
                })

                # العودة لصفحة النتائج
                page.go_back()
                page.wait_for_selector(".storeCard", timeout=10000)
                time.sleep(1)

            except Exception as e:
                print(f"⚠️ خطأ في السجل رقم {i+1}: {e}")
                page.goto(URL) # إعادة محاولة لو حصل تعليق
                page.fill("#keyword", SEARCH_TERM)
                page.click(".search-btn")
                page.wait_for_selector(".storeCard")
                continue

    except Exception as e:
        print(f"❌ حدث خطأ أثناء البحث: {e}")

    browser.close()

# حفظ البيانات
df = pd.DataFrame(results)
df.to_excel("maroof_test_results.xlsx", index=False)
print(f"\n✨ انتهت التجربة! تم جمع {len(results)} متجر.")