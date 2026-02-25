from playwright.sync_api import sync_playwright
import pandas as pd
import os

FILE_NAME = "saudi_business_final_v2.xlsx"
SEARCH_TERMS = [
    "تمور", "تمر", "عجوة", "سكري", "خلاص", 
    "مجدول", "صقعي", "خضري", "نخيل", "نخلة", 
    "مزارع", "مزرعة", "مصنع تمور", "تعبئة تمور", 
    "رطب", "تمور القصيم", "تمور المدينة", "معمول", 
    "دبس", "حلويات شعبية", "عجينة تمر"
]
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
    page = browser.new_page()
    
    for term in SEARCH_TERMS:
        print(f"🔎 جاري البحث عن: {term}")
        page.goto(URL, wait_until="networkidle")
        
        page.locator("button:has-text('اسم المتجر')").click()
        page.locator("input.h-12.block.w-full").first.fill(term)
        page.locator("button:has-text('بحث')").click()
        
        # انتظار الجدول يظهر (زودنا الوقت لـ 30 ثانية)
        try:
            page.wait_for_selector("table tbody tr", timeout=30000)
        except:
            print(f"❌ لم تظهر نتائج لـ {term}")
            continue

        count = page.locator("table tbody tr").count()
        print(f"✅ تم العثور على {count} متجر")

        for i in range(count):
            try:
                # التأكد من وجود الصف
                row = page.locator("table tbody tr").nth(i)
                row.scroll_into_view_if_needed() # حركة ذكية عشان الـ Timeout
                
                row.locator("img[alt='عرض']").click()
                
                # انتظار تحميل التفاصيل
                page.wait_for_selector("text=معلومات المتجر", timeout=20000)
                
                # دالة استخراج نصوص ذكية
                def get_txt(label):
                    try:
                        element = page.locator(f"text={label}").locator("xpath=following::*[1]")
                        text = element.inner_text().strip()
                        return text if text else "غير متوفر"
                    except:
                        return "غير متوفر"

                # استخراج روابط السوشيال ميديا
                links = {"ws": "غير متوفر", "wa": "غير متوفر", "yt": "غير متوفر", "ig": "غير متوفر"}
                try:
                    platform_links = page.locator("div.icon-card a")
                    for j in range(platform_links.count()):
                        href = platform_links.nth(j).get_attribute("href")
                        if not href: continue
                        if "wa.me" in href: links["wa"] = href
                        elif "youtube" in href: links["yt"] = href
                        elif "instagram" in href: links["ig"] = href
                        else: links["ws"] = href
                except:
                    pass

                # تجميع البيانات
                store_ar = get_txt("اسم المتجر بالعربي")
                current_row = [
                    store_ar,
                    get_txt("اسم المتجر بالانجليزي"),
                    get_txt("رقم التواصل"),
                    get_txt("رقم الدعم الفني"),
                    get_txt("البريد الإلكتروني"),
                    links["ws"], links["wa"], links["yt"], links["ig"]
                ]
                
                save_to_excel(current_row)
                print(f"   📥 تم حفظ {i+1}/{count}: {store_ar}")

                # الرجوع للجدول
                page.go_back()
                # انتظار الجدول "بصبر"
                page.wait_for_selector("table tbody tr", timeout=30000)
                page.wait_for_timeout(1000) # راحة للموقع

            except Exception as e:
                print(f"⚠️ خطأ في الصف {i+1}: جاري محاولة التخطي..")
                # لو علق خالص نرجع لصفحة البحث
                if "timeout" in str(e).lower():
                    page.goto(URL)
                    page.locator("button:has-text('اسم المتجر')").click()
                    page.locator("input.h-12.block.w-full").first.fill(term)
                    page.locator("button:has-text('بحث')").click()
                    page.wait_for_selector("table tbody tr", timeout=30000)
                continue

    browser.close()
print("🏁 المهمة اكتملت!")