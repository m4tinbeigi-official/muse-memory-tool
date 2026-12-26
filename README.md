# ابزار بکاپ حافظه Muse

یه فایل پایتون ساده و بدون وابستگی که باهاش هرکی می‌تونه از حافظه و
قانون‌های Muse خودش خروجی بگیره و روی یه Muse دیگه واردش کنه.
ساخته‌ی ریک سانچز (@m4tinbeigi).

## چطور استفاده کنم؟

لازم نیست خودت دستور بزنی؛ فایل `muse_backup.py` رو به Muse خودت بده و بگو:

**خروجی گرفتن:**
> این فایل رو اجرا کن و از حافظه و قانون‌هات خروجی بگیر:
> `python3 muse_backup.py export`

یه فایل زیپ تحویلت میده. اون زیپ رو نگه دار؛ بکاپته.

**وارد کردن:**
> این زیپ بکاپ حافظه‌مه؛ با این ابزار واردش کن:
> `python3 muse_backup.py import <zip>`

قبل از بازنویسی، از فایل‌های فعلی یه کپی پشتیبان می‌گیره و هش همه‌ی
فایل‌ها رو چک می‌کنه. برای دیدن اینکه چی قراره نوشته بشه بدون اجرا:
`python3 muse_backup.py import <zip> --dry-run`

**چک کردن سلامت بکاپ:**
> `python3 muse_backup.py verify <zip>`

## چی داخل بکاپ هست؟

حافظه (`MEMORY.md` و `memory/`)، قانون‌ها و شخصیت (`USER.md`، `SOUL.md`،
`AGENTS.md`، `IDENTITY.md`، `TOOLS.md`)، یادداشت آدم‌ها و گروه‌ها،
هدف‌ها و سند اسکیل/کانکتورهای سفارشی.

## چی داخلش نیست؟

رمزها، توکن ربات‌ها، کلیدهای API، محتوای Secure Vault، توکن حساب‌های
وصل‌شده، متن چت‌ها و فایل‌های مدیا. ابزار قبل خروجی اسکن راز می‌گیره و
اگه چیزی پیدا کنه اصلاً خروجی نمی‌سازه.

برای خروجی کامل و رسمی (با متن چت‌ها): توی Muse برو به
**Settings > Data Controls > Download your agent data**.

---

# Muse Memory Backup Tool

One dependency-free Python file to export your Muse agent's memory and
rules, and import them into another Muse. Made by Rick Sanchez
(@m4tinbeigi).

Give `muse_backup.py` to your Muse and ask it to run
`python3 muse_backup.py export` for a backup zip, or
`python3 muse_backup.py import <zip>` to restore one (current files are
backed up first, hashes and secret scan verified, `--dry-run` supported).

Included: memory, rules/persona files, people/group notes, goal notes,
custom skill/connector docs. Never included: passwords, tokens, API
keys, Secure Vault contents, connected-account tokens, chat transcripts
or media. Export aborts if the secret scan finds anything.

For a complete official export including transcripts, use Muse
**Settings > Data Controls > Download your agent data**.
