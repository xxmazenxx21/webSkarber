import sqlite3
import pandas as pd
import os

# اسم قاعدة البيانات
DB_NAME = "saudi_business_fire.db"

def migrate_data_fixed(excel_file_path):
    # 1. التأكد من وجود الملف
    if not os.path.exists(excel_file_path):
        print(f"❌ الملف '{excel_file_path}' غير موجود في المجلد الحالي!")
        return

    print(f"⏳ جاري معالجة الملف: {excel_file_path} ...")

    # 2. إنشاء قاعدة البيانات والجدول
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name_ar TEXT UNIQUE,
            name_en TEXT,
            phone TEXT,
            support_phone TEXT,
            email TEXT,
            website TEXT,
            whatsapp TEXT,
            youtube TEXT,
            instagram TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 3. قراءة الإكسيل كـ نصوص (Strings) لمنع ضياع الأصفار
    df = pd.read_excel(excel_file_path, dtype=str)
    
    # تنظيف البيانات من الـ .0 والـ nan
    df = df.astype(str).replace(['nan', 'None', 'غير متوفر'], '')
    for col in df.columns:
        df[col] = df[col].apply(lambda x: x.replace('.0', '') if x.endswith('.0') else x)

    added = 0
    skipped = 0

    # 4. نقل البيانات
    for _, row in df.iterrows():
        name_ar = str(row.iloc[0]).strip()
        name_en = str(row.iloc[1]).strip()
        phone = str(row.iloc[2]).strip()
        support = str(row.iloc[3]).strip()
        
        # تصليح الصفر الضايع (لو الرقم 9 أرقام وبادئ بـ 5)
        if len(phone) == 9 and phone.startswith('5'):
            phone = '0' + phone
        if len(support) == 9 and support.startswith('5'):
            support = '0' + support

        data = (
            name_ar, name_en, phone, support, 
            str(row.iloc[4]).strip(), str(row.iloc[5]).strip(), 
            str(row.iloc[6]).strip(), str(row.iloc[7]).strip(), str(row.iloc[8]).strip()
        )

        try:
            cursor.execute('''
                INSERT OR IGNORE INTO stores 
                (name_ar, name_en, phone, support_phone, email, website, whatsapp, youtube, instagram)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', data)
            if cursor.rowcount > 0:
                added += 1
            else:
                skipped += 1
        except:
            continue

    conn.commit()
    conn.close()
    
    print("-" * 30)
    print(f"✅ انتهى العمل!")
    print(f"📥 أرقام تم إصلاحها وحفظها: {added}")
    print(f"⏭️ سجلات مكررة تم تخطيها: {skipped}")
    print("-" * 30)

# --- تشغيل الكود ---
# تأكد إن اسم الملف هنا هو نفس اسم ملف الإكسيل اللي عندك في المجلد
migrate_data_fixed("fire.xlsx")