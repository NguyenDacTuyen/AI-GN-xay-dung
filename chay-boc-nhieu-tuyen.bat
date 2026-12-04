@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ==========================================================
echo   BOC KHOI LUONG TONG HOP CONG TRINH NHIEU TUYEN
echo   (thoat nuoc + giao thong, moi tuyen 1 DXF + 1 CSV)
echo   (Sua danh sach TUYEN / OUT trong file:
echo    python\boc-tong-hop-nhieu-tuyen.py  truoc khi chay)
echo   Cong trinh chi 1 tuyen: dung chay-boc-tong-hop.bat
echo ==========================================================
python -I "python\boc-tong-hop-nhieu-tuyen.py"
echo.
pause
