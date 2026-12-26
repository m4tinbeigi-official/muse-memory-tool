# متن آماده برای دادن به Muse بقیه

## خروجی گرفتن

فایل muse_backup.py رو به Muse خودت بده و این متن رو بفرست:

«این ابزار بکاپ حافظه‌ست. اجراش کن و از حافظه و قانون‌هات خروجی بگیر:
python3 muse_backup.py export
بعد فایل زیپ خروجی رو بهم تحویل بده و بگو چند فایل داخلشه و اسکن رازش تمیز بود یا نه.»

## وارد کردن

فایل muse_backup.py و زیپ بکاپ رو به Muse مقصد بده و این متن رو بفرست:

«این زیپ بکاپ حافظه‌ی Muse قبلیمه. اول با
python3 muse_backup.py verify <zip>
سلامتش رو چک کن، بعد با
python3 muse_backup.py import <zip>
واردش کن. قبل بازنویسی از فایل‌های فعلی کپی پشتیبان بگیر و بعدش بگو چی وارد شد.»

---

# Ready-to-paste prompts (English)

Export: "This is a memory backup tool. Run
`python3 muse_backup.py export`, hand me the zip, and tell me how many
files are inside and whether the secret scan was clean."

Import: "This zip is my previous Muse's memory backup. Verify it with
`python3 muse_backup.py verify <zip>`, then restore it with
`python3 muse_backup.py import <zip>`, backing up current files first,
and tell me what was imported."
