# پروژه پایگاه داده بلیت قطار علی‌بابا — فاز دوم

**گروه ۱۲:** محمدپارسا اسمعیلی (۴۰۳۳۱۰۰۲) و محمدامین باغبان والی (۴۰۳۳۱۰۰۷)

مدل نهایی پایگاه داده شامل **۲۴ جدول** و **۳۱ کلید خارجی** در دو شِما است: شِمای `public` (۱۴ جدول عملیاتی فاز اول) و شِمای `rail_real` (۱۰ جدول داده‌های جست‌وجو همراه با نمای `route_summary`). جدول `public.railway_company` میان دو بخش مشترک است. شِمای `train_stage` صرفاً برای بارگذاری و کنترل تطبیق (staging) استفاده می‌شود و در آمار نهایی لحاظ نمی‌شود.

جزئیات تصمیم‌های طراحی، تغییرات نسبت به فاز اول و مستندات تحلیلی در فایل‌های زیر قرار دارند:
- [گزارش نهایی فاز دوم (PDF)](phase2/docs/Alibaba_Train_Phase2_Report.pdf)
- [مدل پایگاه داده و تغییرات طراحی](phase2/docs/database-model.md)
- [نمودار یکپارچه ERD](phase2/docs/Code_Generated_Image.png)
- [خروجی‌های ثبت‌شدهٔ آزمون و پرس‌وجوها](phase2/docs/results/)

---

## بازسازی آفلاین پایگاه داده

این پروژه با **Python 3.11** و **PostgreSQL 18** آزمایش شده است. برای بازسازی کامل بدون نیاز به اجرای مجدد خزشگر، دستورهای زیر را از ریشهٔ مخزن یا بستهٔ تحویل، روی یک پایگاه دادهٔ **جدید و خالی** اجرا کنید (تنظیمات اتصال و احراز هویت را در محیط PostgreSQL مشخص کنید):

```powershell
createdb project_db
psql -X -v ON_ERROR_STOP=1 -d project_db -f phase2/sql/build_real.sql
psql -X -v ON_ERROR_STOP=1 -d project_db -f phase2/sql/check_staging.sql
psql -X -v ON_ERROR_STOP=1 -d project_db -f phase2/sql/verify_real.sql
python phase2/generator/generate.py --orders 600000 --users 100000 --trains 100
psql -X -v ON_ERROR_STOP=1 -d project_db -f phase2/sql/load_synthetic.sql
psql -X -v ON_ERROR_STOP=1 -d project_db -f phase2/sql/queries.sql
psql -X -v ON_ERROR_STOP=1 -d project_db -f phase2/sql/count_rows.sql
```

> در بستهٔ تحویلی نهایی، فایل‌های میان‌بر `build_real.sql`، `load_synthetic.sql`، `queries.sql` و `count_rows.sql` در ریشهٔ بسته نیز قرار دارند و دقیقاً همان فایل‌های داخل `phase2/sql/` را فراخوانی می‌کنند.

### بازسازی خودکار از داده‌های خام

بستهٔ تحویل شامل پاسخ‌های خام JSON (`phase2/data/raw/`)، کاتالوگ مکان‌ها (`phase2/data/reference/train_locations.csv`)، فایل‌های مسیر (`phase2/data/details/`) و اسکریپت‌های SQL پردازش‌شده است. برای بازتولید کامل فایل‌های پردازش‌شده از ورودی‌های خام و اجرای خودکار تمامی مراحل ساخت، کنترل و بارگذاری روی یک پایگاه خالی، از دستور زیر استفاده کنید:

```powershell
python phase2/src/rebuild.py --database project_db
```

- گزینهٔ `--real-only` تولید و بارگذاری داده‌های عملیاتی مصنوعی را حذف می‌کند (مجموعهٔ جست‌وجو همچنان کامل ساخته می‌شود).
- گزینهٔ `--psql` در صورت نبود `psql` در `PATH`، مسیر فایل اجرایی آن را دریافت می‌کند.
- برای اجرای اختیاری گردآوری جدید با `phase2/src/collect_searches.py`، نصب وابستگی‌های `phase2/requirements.txt` و مرورگر Firefox متعلق به Playwright لازم است.

---

## داده‌های واقعی، تکمیلی و مصنوعی

- **داده‌های واقعی و تکمیلی (`build_real.sql`):** داده‌های خزش مستقیم (۱٬۶۸۷ مشاهده، ۱٬۶۱۶ پیشنهاد یکتا و ۱٬۳۰۹ بخش سفر معادل ۸٬۱۳۲ ردیف) همراه با بخش تکمیلی قابل تنظیم (۶٬۸۴۹ ردیف با برچسب `filename = 'search-scenario.csv'`) را یکجا بارگذاری می‌کند و مجموع ردیف‌های بخش جست‌وجو و شرکت ریلی را به **۱۴٬۹۸۱ ردیف** می‌رساند. حجم بخش تکمیلی در اجرای مستقیم `psql` با پارامترهای `-v segment_count=...`، `-v offer_count=...` و `-v observation_count=...` قابل تنظیم است.
- **داده‌های مصنوعی عملیاتی (`generate.py` و `load_synthetic.sql`):** مولد، فایل تراکنشی `phase2/data/processed/synthetic.sql` را تولید می‌کند (این فایل موقت در بستهٔ تحویل قرار ندارد). بارگذاری آن از طریق `load_synthetic.sql` تراکنشی است و بدون حذف داده‌های واقعی، **۲٬۰۴۲٬۲۸۶ ردیف** مصنوعی (شامل ۶۰۰٬۰۰۰ سفارش و بلیت، ۶۲۴٬۰۰۰ تراکنش پرداخت و استرداد، ۱۰۰٬۰۰۰ کاربر و مسافر، ۱۰۰ قطار، ۸٬۰۰۰ صندلی، ۷٬۵۰۰ سفر، ۲٬۵۰۰ توقف و ۳۰ قانون کنسلی) را با پیشوند `SYNTH-` به جداول `public` اضافه می‌کند.

---

## کنترل صحت و آمار نهایی

- در خروجی `check_staging.sql` تمامی ۷ شاخص خطا برابر `0` هستند.
- در خروجی `verify_real.sql` هر ۷ موجودیت گردآوری‌شده با `differences = 0` و `passed = true` با داده‌های ورودی تطبیق داده می‌شوند.
- در خروجی `count_rows.sql` مجموع کل پایگاه داده نهایی برابر **۲٬۰۵۷٬۲۶۷ ردیف** (۱۴٬۹۸۱ ردیف در ستون `real_rows` شامل داده‌های گردآوری‌شده و تکمیلی، به‌علاوه ۲٬۰۴۲٬۲۸۶ ردیف در ستون `synthetic_rows`) است و ۴٬۸۳۶ ردیف شِمای موقت `train_stage` به‌صورت مجزا گزارش می‌شود.
