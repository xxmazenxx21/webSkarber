from playwright.sync_api import sync_playwright
import pandas as pd
import os
import time

FILE_NAME = "perfum.xlsx"
SEARCH_TERMS = [
    "عطور", "عطر", "بخور", "عود",  
    "مبخرة", "براند عطور", "تجميل", "مسك", "عنبر", 
    "خشب العود", "زيوت عطرية", "تغليف عطور", "تركيب عطور", 
    "معمول بخور", "عطورات", "رشة عطر", "نخبة العود", "لوازم عطور"
]# ابدأ بكلمات قليلة للتجربة

URL = "https://eauthenticate.saudibusiness.gov.sa/inquiry"

def save_to_excel(new_row_data):
    columns = ["اسم المتجر عربي", "اسم المتجر انجليزي", "رقم التواصل", "رقم الدعم", "البريد الالكتروني", "الموقع الالكتروني", "واتساب", "يوتيوب", "انستجرام"]
    new_df = pd.DataFrame([new_row_data], columns=columns)
    if not os.path.isfile(FILE_NAME):
        new_df.to_excel(FILE_NAME, index=False)
    else:
        with pd.ExcelWriter(FILE_NAME, engine='openpyxl', mode='a', if_sheet_exists='overlay') as writer:
            existing_df = pd.read_excel(FILE_NAME)
            new_df.to_excel(writer, index=False, header=False, startrow=len(existing_df) + 1)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    # استخدام User Agent حقيقي عشان الموقع ميشكش
    context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
    page = context.new_page()
    
    for term in SEARCH_TERMS:
        print(f"\n🔎 جاري البحث عن: {term}")
        
        # محاولة الدخول والبحث (حتى 3 محاولات لو الموقع علق)
        for attempt in range(3):
            try:
                page.goto(URL, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(2000)
                page.locator("button:has-text('اسم المتجر')").click()
                page.locator("input.h-12.block.w-full").first.fill(term)
                page.locator("button:has-text('بحث')").click()
                
                # انتظار الجدول
                page.wait_for_selector("table tbody tr", timeout=20000)
                break 
            except:
                print(f"⚠️ محاولة فاشلة للبحث عن {term}.. جاري الإعادة ({attempt+1}/3)")
                page.reload()
                if attempt == 2: continue

        # إذا لم يجد جدول بعد المحاولات
        if not page.locator("table tbody tr").first.is_visible(timeout=5000):
            print(f"❌ لم تظهر نتائج لـ {term} بعد عدة محاولات.")
            continue

        count = page.locator("table tbody tr").count()
        print(f"✅ تم العثور على {count} متجر")

        for i in range(count):
            try:
                # التأكد من ثبات الجدول قبل الضغط
                row = page.locator("table tbody tr").nth(i)
                if not row.is_visible(): break
                
                row.locator("img[alt='عرض']").click()
                
                # انتظار صفحة التفاصيل
                page.wait_for_selector("text=معلومات المتجر", timeout=20000)
                
                # استخراج البيانات بدالة آمنة
                def get_txt(label):
                    try:
                        return page.locator(f"text={label}").locator("xpath=following::*[1]").inner_text(timeout=5000).strip()
                    except: return "غير متوفر"

                # روابط السوشيال
                links = {"ws": "غير متوفر", "wa": "غير متوفر", "yt": "غير متوفر", "ig": "غير متوفر"}
                try:
                    p_links = page.locator("div.icon-card a")
                    for j in range(p_links.count()):
                        h = p_links.nth(j).get_attribute("href")
                        if h:
                            if "wa.me" in h: links["wa"] = h
                            elif "youtube" in h: links["yt"] = h
                            elif "instagram" in h: links["ig"] = h
                            else: links["ws"] = h
                except: pass

                data = [get_txt("اسم المتجر بالعربي"), get_txt("اسم المتجر بالانجليزي"), 
                        get_txt("رقم التواصل"), get_txt("رقم الدعم الفني"), 
                        get_txt("البريد الإلكتروني"), links["ws"], links["wa"], links["yt"], links["ig"]]
                
                save_to_excel(data)
                print(f"   📥 تم حفظ {i+1}/{count}: {data[0]}")

                # العودة بحذر
                page.go_back()
                # أهم سطر: استقرار الجدول بعد العودة
                page.wait_for_selector("table tbody tr", timeout=20000)
                page.wait_for_timeout(1000)

            except Exception as e:
                print(f"⚠️ خطأ في الصف {i+1}.. جاري استعادة الصفحة")
                # لو حصل خطأ "تايم أوت" كبير، أعد تحميل صفحة البحث فوراً
                page.goto(URL)
                page.locator("button:has-text('اسم المتجر')").click()
                page.locator("input.h-12.block.w-full").first.fill(term)
                page.locator("button:has-text('بحث')").click()
                page.wait_for_selector("table tbody tr", timeout=20000)
                continue

    browser.close()