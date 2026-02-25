import sqlite3
import pandas as pd
from datetime import datetime

# اسم قاعدة البيانات
DB_NAME = "saudi_business.db"

def export_db_to_excel():
    try:
        # الاتصال بالقاعدة
        conn = sqlite3.connect(DB_NAME)
        
        # قراءة كل البيانات من جدول stores
        print("⏳ جاري قراءة البيانات من الداتا بيز...")
        df = pd.read_sql_query("SELECT * FROM stores", conn)
        
        # إنشاء اسم ملف جديد فيه التاريخ والوقت عشان ميمسحش القديم
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        new_file_name = f"All_Stores_Export_{timestamp}.xlsx"
        
        # تحويل البيانات لإكسيل
        df.to_excel(new_file_name, index=False)
        
        conn.close()
        print("-" * 30)
        print(f"✅ تم بنجاح استخراج {len(df)} سجل.")
        print(f"📂 اسم الملف الجديد: {new_file_name}")
        print("-" * 30)
        
    except Exception as e:
        print(f"❌ حدث خطأ أثناء الاستخراج: {e}")

if __name__ == "__main__":
    export_db_to_excel()