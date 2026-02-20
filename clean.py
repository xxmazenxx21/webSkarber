import pandas as pd

# 1. قراءة الملف
file_path = 'Egypt_Leads_Full.csv'
df = pd.read_csv(file_path)

# 2. تنظيف عمود التليفون عشان نضمن إن المقارنة صح
# بنشيل العلامة (') لو موجودة وبنحول كل حاجة لنص
df['Phone'] = df['Phone'].astype(str).str.replace("'", "", regex=False).str.strip()

# 3. إزالة التكرار
# هنخلي البرنامج يشيل المكرر في "Phone" 
# بس بنستثني كلمة "غير متوفر" عشان المحلات اللي ملهاش رقم متتحذفش
actual_numbers = df[~df['Phone'].isin(['غير متوفر', 'nan', 'NaN', 'None'])]
no_numbers = df[df['Phone'].isin(['غير متوفر', 'nan', 'NaN', 'None'])]

# حذف المكرر من الأرقام الحقيقية فقط
actual_numbers_unique = actual_numbers.drop_duplicates(subset=['Phone'], keep='first')

# دمج البيانات مرة تانية
df_final = pd.concat([actual_numbers_unique, no_numbers])

# 4. حفظ الملف الجديد
output_file = 'Egypt_Leads_No_Duplicates.csv'
df_final.to_csv(output_file, index=False, encoding='utf-8-sig')

print(f"تم بنجاح! الملف الجديد اسمه: {output_file}")
print(f"عدد الصفوف قبل: {len(df)}")
print(f"عدد الصفوف بعد حذف المكرر: {len(df_final)}")