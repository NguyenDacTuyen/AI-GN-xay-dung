# -*- coding: utf-8 -*-
"""
DÀN TRANG IN 2 SHEET "Cong theo tuyen" VÀ "Dao dap nen duong": tự chỉnh bề rộng cột (và chiều cao dòng)
cho bảng lấp đầy trang, dù có ít hay nhiều tuyến / hạng mục / công tác.

Giữ nguyên khổ giấy, hướng giấy, lề đang có trong file. Chỉ đổi bề rộng cột, chiều cao dòng số liệu,
vùng in và chế độ "thu vừa trang". Không đổi số liệu, công thức.

Hai chương trình bóc khối lượng tự gọi. Cũng chạy riêng được cho file ĐÃ CÓ (đóng file trong Excel trước):
    python dan_trang.py "đường dẫn file.xlsx"
(bản cũ được chép vào thư mục _backup cạnh file).
"""
import os, sys, shutil, datetime
import openpyxl
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

A4 = (595.3, 841.9)          # point
PX = 0.75                    # 1 pixel = 0,75 point
CHUA = 0.985                 # chừa 1,5% để Excel không đẩy cột cuối sang trang khác
# Excel in ra lệch với số khai báo (đo trên bản in thử): bề ngang to hơn ~0,5%, chiều cao dòng thấp hơn ~5%
IN_NGANG = 1.005
IN_DOC = 0.945


def _vung_in(ws):
    """Phần in được (bề ngang, chiều cao) theo hướng giấy và lề đang có, quy về point khai báo trong Excel."""
    ngang = ws.page_setup.orientation == "landscape"
    w, h = (A4[1], A4[0]) if ngang else A4
    m = ws.page_margins
    return (w - (m.left + m.right) * 72) / IN_NGANG, (h - (m.top + m.bottom) * 72) / IN_DOC


def _cao(ws, r):
    return ws.row_dimensions[r].height or 15.0


def _dong_cuoi(ws, cot=1):
    for r in range(ws.max_row, 5, -1):
        if ws.cell(r, cot).value not in (None, ""):
            return r
    return 6


def _rong_cot(ws, rong_px):
    """rong_px: {số cột: pixel}. Xóa khai báo cột gộp nhóm cũ rồi ghi từng cột."""
    ws.column_dimensions.clear()
    for c, px in rong_px.items():
        ws.column_dimensions[get_column_letter(c)].width = int(px) / 7


def _chia_deu(trong_so, dich):
    """Chia tổng 'dich' pixel theo trọng số, làm tròn xuống nhưng không hụt quá vài pixel."""
    tong = sum(trong_so.values()); kq = {}; da = 0.0; truoc = 0
    for c, v in trong_so.items():
        da += dich * v / tong
        kq[c] = int(da) - truoc; truoc = int(da)
    return kq


CAO_DONG_CTT = 24.95      # chiều cao dòng sheet "Cong theo tuyen"


def cong_theo_tuyen(ws):
    cuoi = _dong_cuoi(ws)
    # các khối cột: mỗi khối bắt đầu bằng ô "Hạng mục" ở dòng 5 (2 khối = 2 trang)
    cot_cuoi = max(c for c in range(1, ws.max_column + 1) if ws.cell(5, c).value not in (None, ""))
    dau = [c for c in range(1, cot_cuoi + 1) if ws.cell(5, c).value == "Hạng mục"]
    if not dau: return
    khoi = [(a, (dau[k + 1] - 1 if k + 1 < len(dau) else cot_cuoi)) for k, a in enumerate(dau)]
    mot_trang = len(khoi) == 1
    pw, _ = _vung_in(ws)

    # định dạng theo file anh Tuyên đã chỉnh: dòng số liệu cao 25, in tỷ lệ 100%, dài thì sang trang (lặp dòng 5)
    for r in range(6, cuoi + 1): ws.row_dimensions[r].height = CAO_DONG_CTT
    ty_le = 1.0 if mot_trang else 0.8
    dich = pw / ty_le / PX * CHUA                  # bề ngang bảng cần đạt (pixel)

    rong = {}
    for a, z in khoi:
        cot_tong = z if ws.cell(5, z).value == "TỔNG CỘNG" else None
        so_cot = [c for c in range(a + 2, z + 1)]
        he_so = dich / (210 + 56 + 68 * len(so_cot) + (21 if cot_tong else 0))
        ra = max(190, min(320, 210 * he_so)); rb = max(45, min(90, 56 * he_so))
        ts = {c: (1.25 if c == cot_tong else 1.0) for c in so_cot}
        phan = max(dich - ra - rb, 55 * sum(ts.values()))
        rong[a], rong[a + 1] = ra, rb
        rong.update(_chia_deu(ts, phan))
    _rong_cot(ws, rong)

    ws.print_area = "A1:%s%d" % (get_column_letter(cot_cuoi), cuoi)
    if mot_trang:
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    else:
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=False)
        ws.page_setup.scale = 80


def nen_duong(ws):
    cot_cuoi = max(c for c in range(1, ws.max_column + 1) if ws.cell(6, c).value not in (None, "")
                   or ws.cell(5, c).value not in (None, ""))
    if cot_cuoi < 5: return
    cuoi = _dong_cuoi(ws)
    pw, ph = _vung_in(ws)
    dich = pw / PX * CHUA
    ts = {1: 38.0, 2: 54.0, 3: 56.0}                                     # STT, tên cọc, khoảng cách
    for c in range(4, cot_cuoi + 1): ts[c] = 54.0 if c % 2 == 0 else 62.0   # diện tích, khối lượng
    tu_nhien = sum(ts.values())
    # ít công tác: giãn cột cho đầy bề ngang; nhiều công tác: giữ cỡ chuẩn, Excel tự thu vừa bề ngang
    _rong_cot(ws, _chia_deu(ts, max(dich, tu_nhien)))
    ty_le = min(1.0, dich / tu_nhien)

    # ít cọc (cả bảng nằm gọn 1 trang): nới dòng số liệu cho cân trang (tối đa 30)
    tren = sum(_cao(ws, r) for r in range(1, 7)); n = cuoi - 6
    if n > 0 and tren + n * 20 <= ph / ty_le * CHUA:
        cao_dong = min(30.0, int((ph / ty_le * CHUA - tren) / n * 4) / 4)
        for r in range(7, cuoi + 1): ws.row_dimensions[r].height = cao_dong

    ws.print_area = "A1:%s%d" % (get_column_letter(cot_cuoi), cuoi)
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0


# bề rộng chuẩn (pixel) các cột sheet "Dao dap ho ga", theo thứ tự A..X
RONG_HO_GA = [34, 52, 48, 48, 48, 48, 48, 48, 48, 48, 50, 60, 66, 66, 62, 62, 60, 62, 62, 62, 58, 60, 60, 60]


def ho_ga(ws):
    """Sheet 'Dao dap ho ga': chia bề rộng các cột cho vừa khít bề ngang trang đang định dạng."""
    cot_cuoi = max(c for c in range(1, ws.max_column + 1) if ws.cell(5, c).value not in (None, ""))
    pw, _ = _vung_in(ws)
    ts = {c: (RONG_HO_GA[c - 1] if c <= len(RONG_HO_GA) else 60) for c in range(1, cot_cuoi + 1)}
    _rong_cot(ws, _chia_deu(ts, max(pw / PX * CHUA, sum(ts.values()))))
    ws.print_area = "A1:%s%d" % (get_column_letter(cot_cuoi), _dong_cuoi(ws))
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0


def dan_trang(wb):
    if "Cong theo tuyen" in wb.sheetnames: cong_theo_tuyen(wb["Cong theo tuyen"])
    if "Dao dap nen duong" in wb.sheetnames: nen_duong(wb["Dao dap nen duong"])


if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
    if len(sys.argv) != 2 or not os.path.isfile(sys.argv[1]):
        sys.exit('Cách dùng: python dan_trang.py "đường dẫn file.xlsx"')
    f = os.path.abspath(sys.argv[1])
    bk = os.path.join(os.path.dirname(f), "_backup"); os.makedirs(bk, exist_ok=True)
    ten, duoi = os.path.splitext(os.path.basename(f))
    shutil.copy2(f, os.path.join(bk, "%s_%s%s" % (ten, datetime.datetime.now().strftime("%Y%m%d-%H%M%S"), duoi)))
    wb = openpyxl.load_workbook(f)
    dan_trang(wb)
    try:
        wb.save(f); print("XONG. Đã dàn trang:", f)
    except PermissionError:
        sys.exit("!! File đang mở trong Excel. Đóng file rồi chạy lại.")
