from playwright.sync_api import sync_playwright
import sqlite3
import time

DB_NAME = "saudi_business.db"
URL = "https://eauthenticate.saudibusiness.gov.sa/inquiry"
SEARCH_TERMS = [
    "عطور", "عطر", "بخور", "عود", "مبخرة", "براند عطور", "تجميل", 
    "مسك", "عنبر", "خشب العود", "زيوت عطرية", "تغليف عطور", 
    "تركيب عطور", "معمول بخور", "عطورات", "رشة عطر", "نخبة العود"
]

def is_already_in_db(name_ar):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM stores WHERE name_ar = ?", (name_ar,))
    exists = cursor.fetchone()
    conn.close()
    return exists is not None

def save_to_db(data):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT OR IGNORE INTO stores 
            (name_ar, name_en, phone, support_phone, email, website, whatsapp, youtube, instagram)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', data)
        conn.commit()
    except Exception as e:
        print(f"❌ خطأ في الحفظ: {e}")
    finally:
        conn.close()

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
    )
    page = context.new_page()
    
    for term in SEARCH_TERMS:
        print(f"\n🔎 جاري البحث عن نيش: {term}")
        
        for attempt in range(3):
            try:
                page.goto(URL, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(2000)
                page.locator("button:has-text('اسم المتجر')").click()
                page.locator("input.h-12.block.w-full").first.fill(term)
                page.locator("button:has-text('بحث')").click()
                page.wait_for_selector("table tbody tr", timeout=20000)
                break 
            except:
                print(f"⚠️ محاولة فاشلة للبحث عن {term}.. ({attempt+1}/3)")
                if attempt == 2: continue

        if not page.locator("table tbody tr").first.is_visible(timeout=5000):
            print(f"❌ لم تظهر نتائج لـ {term}")
            continue

        # نأخذ العدد مرة واحدة
        count = page.locator("table tbody tr").count()
        print(f"✅ وجدنا {count} متجر في هذه الصفحة")

        for i in range(count):
            try:
                # تحديث الـ Locator في كل لفة عشان لو الـ DOM اتغير
                rows = page.locator("table tbody tr")
                row = rows.nth(i)
                
                # انتظار ظهور الصف نفسه
                row.wait_for(state="visible", timeout=10000)
                
                name_in_table = row.locator("td").first.inner_text().strip()

                if is_already_in_db(name_in_table):
                    print(f"⏭️  تخطي (موجود مسبقاً): {name_in_table}")
                    continue

                row.locator("img[alt='عرض']").click()
                page.wait_for_selector("text=معلومات المتجر", timeout=20000)

                def get_txt(label):
                    try: return page.locator(f"text={label}").locator("xpath=following::*[1]").inner_text(timeout=3000).strip()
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

                store_data = (
                    get_txt("اسم المتجر بالعربي"), get_txt("اسم المتجر بالانجليزي"),
                    get_txt("رقم التواصل"), get_txt("رقم الدعم الفني"),
                    get_txt("البريد الإلكتروني"), links["ws"], links["wa"], links["yt"], links["ig"]
                )
                
                save_to_db(store_data)
                print(f"📥 تم الحفظ بنجاح ({i+1}/{count}): {store_data[0]}")

                # العودة بحذر شديد
                page.go_back()
                # أهم سطرين: ننتظر الجدول يترسم تاني، وندي الموقع ثانية يتنفس
                page.wait_for_selector("table tbody tr", state="visible", timeout=20000)
                time.sleep(1) 

            except Exception as e:
                print(f"⚠️ مشكلة في الصف {i+1}.. جاري محاولة استعادة الصفحة بهدوء")
                try:
                    # استعادة محمية بـ try/except عشان لو فشلت متقفلش البرنامج
                    page.goto(URL, wait_until="domcontentloaded", timeout=40000)
                    page.locator("button:has-text('اسم المتجر')").click()
                    page.locator("input.h-12.block.w-full").first.fill(term)
                    page.locator("button:has-text('بحث')").click()
                    page.wait_for_selector("table tbody tr", timeout=20000)
                    time.sleep(2)
                except Exception as inner_e:
                    print(f"❌ فشلت الاستعادة. الموقع ربما حظرنا مؤقتاً. ننتقل للكلمة التالية...")
                    break # نخرج من الـ for loop بتاعة المتاجر ونروح للكلمة (النيش) اللي بعدها

    browser.close()
    print("\n🏁 اكتملت المهمة!")