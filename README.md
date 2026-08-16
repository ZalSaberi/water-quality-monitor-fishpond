# Grovity Water Quality — Fishpond Monitor

نمونه اولیه دسکتاپ برای **ثبت، تحلیل، مشاهده روند و هشدار کیفیت آب استخر پرورش ماهی** مطابق RFP پروژه 6172.

## دامنه نسخه 0.2

هسته برنامه روی چهار پارامتر موردنیاز RFP متمرکز است:

- Temperature (°C)
- pH
- Dissolved Oxygen (mg/L)
- Electrical Conductivity (µS/cm)

پروفایل فعال نسخه فعلی `WarmWater_RFP` است. دامنه‌های تحلیل از استاندارد ملی ایران 8726 (نسخه آپلودشده پروژه) و برای مرز عملیاتی ترجیحی DO از مطالعه ایرانی استخرهای گرم‌آبی استفاده شده‌اند. نسخه سردآبی در معماری به‌صورت reference نگه داشته شده، اما چون جدول آپلودشده برای EC سردآبی عدد صریح ندارد، در Runtime این نسخه فعال نشده است.

## قابلیت‌ها

- ثبت دستی نمونه و ذخیره در SQLite
- Import از CSV / XLSX / XLSM با aliasهای رایج ستون‌ها
- تحلیل مستقل هر چهار پارامتر: `Preferred / Suitable / Below Range / Above Range`
- دو خروجی مستقل:
  - `INSO Compliance`: Compliant / Non-compliant
  - `Operational Status`: Normal / Review / Alert
- هشدار متنی برای عبور از دامنه‌ها
- Dashboard و نمودار روند Temperature / pH / DO / EC
- آرشیو، فیلتر و مشاهده جزئیات نمونه
- خروجی Excel از آرشیو
- Seed خودکار `core_600.csv` روی دیتابیس خالی
- Boundary و regression tests بر اساس Master Dataset

## نصب

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install --upgrade pip
pip install -r requirements-core.txt
pip install -r requirements-gui.txt
pip install -r requirements-export.txt
python -m pip install -e .
```

## تست

```bash
python -m pytest
```

## اجرا

```bash
python scripts/run_gui.py
```

## داده Runtime

دیتابیس پیش‌فرض جدید:

```text
data/database/water_quality.sqlite3
```

Seed پیش‌فرض:

```text
data/fixtures/water_quality_rfp/core_600.csv
```

برای غیرفعال‌کردن seed خودکار:

```bash
GROVITY_WATER_AUTO_SEED=0
```

برای تغییر مسیر دیتابیس:

```bash
GROVITY_WATER_DB=/path/to/water_quality.sqlite3
```

## نکته علمی مهم

`source_class` دیتاست اصلی یک metadata پژوهشی است و Ground Truth نرم‌افزار محسوب نمی‌شود. نرم‌افزار همه وضعیت‌ها را از روی چهار پارامتر RFP و Rule Engine خود محاسبه می‌کند.

همچنین نسخه استاندارد 8726 در منابع پروژه چاپ اول است؛ پیش از استفاده محصولی/رسمی باید آخرین تجدیدنظر از مرجع رسمی سازمان ملی استاندارد بررسی شود.


## کیفیت کد

برای توسعه محلی، ابزارهای کیفیت کد را نصب کنید:

```bash
pip install -r requirements-dev.txt
```

سپس قبل از commit:

```bash
ruff check . --fix
ruff format .
ruff check .
ruff format --check .
python -m pytest
```

در نسخه فعلی فقط ترکیب `fish_farm + WarmWater_RFP` در Runtime پشتیبانی می‌شود. سایر محیط‌ها برای توسعه آینده در مدل دامنه نگه داشته شده‌اند، اما تا زمان تعریف پروفایل معتبر در Backend پذیرفته نمی‌شوند.
