@echo off
setlocal
python -m pip install -r requirements-build.txt
python -m PyInstaller --noconfirm --clean --onedir --windowed ^
  --name GrovityWaterQuality ^
  --paths src ^
  --add-data "src/aqualog/resources; aqualog/resources" ^
  --add-data "data/fixtures/water_quality_rfp; data/fixtures/water_quality_rfp" ^
  scripts/run_gui.py
endlocal
