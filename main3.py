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

# دالة لجلب الأسماء اللي اتسحبت قبل كدة عشان مانكررهاش
def get_collected_titles():
    if os.path.isfile(FILE_NAME):
        try:
            df = pd.read_excel(FILE_NAME)
            return set(df["اسم المتجر عربي"].astype(str).str.strip().tolist())
        except:
            return set()
    return set()

def save_to_excel(new_row_data):
    columns = ["اسم المتجر عربي", "اسم المتجر انجليزي", "رقم التواصل", "رقم الدعم", "البريد الالكتروني", "الموقع الالكتروني", "واتساب", "يوتيوب", "انستجرام"]
    new_df = pd.DataFrame([new_row_data], columns=columns)
    if not os.path.isfile(FILE_NAME):
        new_df.to_excel(FILE_NAME, index=False)
    else:
        with pd.ExcelWriter(FILE_NAME, engine='openpyxl', mode='a', if_sheet_exists='overlay') as writer:
            existing_df = pd.read_excel(FILE_NAME)
            new_df.to_excel(writer, index=False, header=False, startrow=len(existing_df) + 1)

# تحميل الأسماء المسحوبة
collected_titles = get_collected_titles()
print(f"✅ تم تحميل {len(collected_titles)} سجل سابق لتجنب التكرار.")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
    page = context.new_page()
    
    for term in SEARCH_TERMS:
        print(f"\n🔎 جاري البحث عن: {term}")
        
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(2000)
        page.locator("button:has-text('اسم المتجر')").click()
        page.locator("input.h-12.block.w-full").first.fill(term)
        page.locator("button:has-text('بحث')").click()

        has_next_page = True
        page_num = 1

        while has_next_page:
            try:
                # انتظار تحميل الجدول في الصفحة الحالية
                page.wait_for_selector("table tbody tr", timeout=20000)
                rows_count = page.locator("table tbody tr").count()
                print(f"📄 معالجة الصفحة رقم {page_num}...")

                for i in range(rows_count):
                    try:
                        row = page.locator("table tbody tr").nth(i)
                        store_name_table = row.locator("td").first.inner_text().strip()

                        # تخطي لو الاسم موجود مسبقاً
                        if store_name_table in collected_titles:
                            continue

                        row.locator("img[alt='عرض']").click()
                        page.wait_for_selector("text=معلومات المتجر", timeout=15000)
                        
                        def get_txt(label):
                            try:
                                return page.locator(f"text={label}").locator("xpath=following::*[1]").inner_text(timeout=5000).strip()
                            except: return "غير متوفر"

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
                        collected_titles.add(data[0]) # إضافة الاسم للذاكرة لمنع التكرار اللحظي
                        print(f"   📥 تم حفظ: {data[0]}")

                        page.go_back()
                        page.wait_for_selector("table tbody tr", timeout=20000)
                        page.wait_for_timeout(500)

                    except Exception as e:
                        print(f"⚠️ خطأ في صف، جاري التخطي...")
                        page.goto(URL) # إعادة ضبط لو تاه
                        break

                # --- كود الباجنيشن (الانتقال للصفحة التالية) ---
                # بنستهدف زرار السهم الأخير في الترقيم (غالباً بيكون سهم لليمين)
                next_button = page.locator("ul.pagination li:last-child a, button i.fa-chevron-left, .next-page").first
                
                if next_button.is_visible() and next_button.is_enabled():
                    print("➡️ الانتقال للصفحة التالية...")
                    next_button.click()
                    page_num += 1
                    page.wait_for_timeout(2000) # انتظار رندر الصفحة الجديدة
                else:
                    print(f"✅ خلصنا كل صفحات المصطلح: {term}")
                    has_next_page = False
            
            except Exception as e:
                print(f"🏁 لا توجد صفحات إضافية أو حدث خطأ: {term}")
                has_next_page = False

    browser.close()
    print("\n🔥 مبروك! الداتا كلها في جيبك.")