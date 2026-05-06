from playwright.sync_api import sync_playwright
import sqlite3
import time

# --- إعدادات قاعدة البيانات ---
DB_NAME = "saudi_business_fire.db"
URL = "https://eauthenticate.saudibusiness.gov.sa/inquiry"
SEARCH_TERMS = [
    "طفاية حريق",
    "طفايات حريق",
    "مطفأة حريق",
    "مطفأة بودرة",
    "مطفأة CO2",
    "مطفأة ثاني أكسيد الكربون",
    "طفاية حريق 6 كيلو",
    "طفاية حريق 9 كيلو",
    "طفاية حريق 12 كيلو",
    "طفاية حريق 50 كيلو",
    "طفاية حريق رغوية",
    "طفاية حريق مياه",
    "طفاية حريق للمطبخ",
    "طفاية حريق للسيارة",
    "أنظمة مكافحة الحريق",
    "معدات مكافحة الحريق",
    "خراطيم حريق",
    "بكرة خرطوم حريق",
    "صندوق خرطوم حريق",
    "جهاز إنذار حريق",
    "كاشف دخان",
    "كاشف حرارة",
    "لوحة إنذار حريق",
    "جرس إنذار حريق",
    "رشاشات حريق",
    "شبكة إطفاء حريق",
    "صيانة طفايات حريق",
    "تعبئة طفايات حريق",
    "فحص طفايات حريق",
    "عقد صيانة أنظمة حريق",
    "مؤسسة سلامة معتمدة",
    "معدات سلامة",
    "معدات دفاع مدني",
    "لوحات إرشادية سلامة",
    "طفاية حريق معتمدة الدفاع المدني",
    "توريد وتركيب أنظمة حريق",
    "اشتراطات الدفاع المدني",
    "معدات السلامة الصناعية"
]

def is_already_in_db(name_ar):
    if not name_ar or name_ar == "غير متوفر": return False
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    # بنعمل strip و lower عشان نضمن التطابق حتى لو فيه مسافات زيادة
    cursor.execute("SELECT 1 FROM stores WHERE TRIM(name_ar) = ?", (name_ar.strip(),))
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
    except Exception as e: print(f"❌ خطأ حفظ: {e}")
    finally: conn.close()

def perform_search(page, term):
    page.goto(URL, wait_until="networkidle", timeout=60000)
    page.locator("button:has-text('اسم المتجر')").click()
    page.locator("input.h-12.block.w-full").first.fill(term)
    page.locator("button:has-text('بحث')").click()
    page.wait_for_selector("table tbody tr", timeout=30000)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/119.0.0.0 Safari/537.36")
    page = context.new_page()
    
    for term in SEARCH_TERMS:
        print(f"\n🔎 نيش: {term}")
        try: perform_search(page, term)
        except: continue

        count = page.locator("table tbody tr").count()
        for i in range(count):
            try:
                row = page.locator("table tbody tr").nth(i)
                
                # --- التعديل الجوهري هنا بناءً على صورتك ---
                # العمود الرابع (index 3) هو "اسم المتجر (عربي)"
                name_in_table = row.locator("td").nth(3).inner_text().strip()

                if is_already_in_db(name_in_table):
                    print(f"⏭️  تخطي: {name_in_table}")
                    continue

                # ضغطة العرض (الأيقونة في آخر صف)
                row.locator("img[alt='عرض']").click()
                page.wait_for_selector("text=معلومات المتجر", timeout=20000)

                def get_txt(label):
                    try: return page.locator(f"text={label}").locator("xpath=following::*[1]").inner_text(timeout=3000).strip()
                    except: return "غير متوفر"

                # سحب السوشيال
                links = {"ws": "غير متوفر", "wa": "غير متوفر", "yt": "غير متوفر", "ig": "غير متوفر"}
                p_links = page.locator("div.icon-card a")
                for j in range(p_links.count()):
                    h = p_links.nth(j).get_attribute("href")
                    if h:
                        if "wa.me" in h: links["wa"] = h
                        elif "youtube" in h: links["yt"] = h
                        elif "instagram" in h: links["ig"] = h
                        else: links["ws"] = h

                store_data = (get_txt("اسم المتجر بالعربي"), get_txt("اسم المتجر بالانجليزي"),
                             get_txt("رقم التواصل"), get_txt("رقم الدعم الفني"),
                             get_txt("البريد الإلكتروني"), links["ws"], links["wa"], links["yt"], links["ig"])
                
                save_to_db(store_data)
                print(f"📥 حفظ ({i+1}/{count}): {store_data[0]}")

                page.go_back()
                page.wait_for_selector("table tbody tr", timeout=20000)
                time.sleep(1)

            except Exception:
                print(f"⚠️ استعادة الصف {i+1}...")
                try: 
                    perform_search(page, term)
                    time.sleep(2)
                except: break

    browser.close()
    print("\n🏁 خلصنا!")