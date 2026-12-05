# -*- coding: utf-8 -*-
"""
BÓC KHỐI LƯỢNG TỔNG HỢP CÔNG TRÌNH NHIỀU TUYẾN: THOÁT NƯỚC + GIAO THÔNG
------------------------------------------------------------------------
Dùng khi công trình có NHIỀU TUYẾN, mỗi tuyến có bản vẽ trắc dọc thoát nước riêng (file DXF riêng)
và bảng khối lượng đường riêng (file CSV anddesign riêng). Ra 1 file Excel chung theo mẫu
mau-boc-khoi-luong-tong-hop.xlsx, có thêm sheet "Cong theo tuyen" (cộng riêng từng tuyến + tổng cộng).

  - Dao dap cong, Dao dap ho ga, Moi noi-goi cong : bóc TỰ ĐỘNG từ các file DXF, mỗi tuyến một đoạn liền nhau,
                                                    tên giếng có kèm tên tuyến (vd T1-HG01).
  - Dao dap nen duong : các file CSV, mỗi tuyến 1 khối, có dòng "Cộng tuyến ..." và dòng TỔNG chung.
  - Tong hop          : tổng của TOÀN công trình.
  - Cong theo tuyen   : từng hạng mục cộng riêng theo từng tuyến, cột cuối là tổng cộng.

Công trình chỉ 1 tuyến: dùng boc-tong-hop-thoat-nuoc-giao-thong.py (đơn giản hơn).

Cần: Python + ezdxf + openpyxl  (cài 1 lần: pip install ezdxf openpyxl)
Chạy: sửa phần CẤU HÌNH rồi chạy, hoặc nhấp đúp chay-boc-nhieu-tuyen.bat.

LƯU Ý: các cột trong chương trình phải KHỚP TIÊU ĐỀ từng tab của file mẫu. Sửa bố cục cột trong mẫu thì phải chỉnh lại chương trình.
"""
import importlib.util, openpyxl, os, csv, tempfile, re, sys, copy
from openpyxl.utils import get_column_letter, column_index_from_string
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.page import PageMargins
from openpyxl.worksheet.pagebreak import Break, Break as DongNgat

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)

# ================== CẤU HÌNH (anh sửa ở đây) ==================
# Tên công trình, địa điểm: chương trình tự điền vào đầu các sheet. Gõ giữa 2 dấu ngoặc kép, vd "SỬA CHỮA ĐƯỜNG ...".
# Để "" thì hiện "......" cho anh điền sau.
TEN_CONG_TRINH = "NÂNG CẤP, SỬA CHỮA CỤM TUYẾN XÃ TÂN HIỆP CŨ (HL60-6 + HL60-6A + HL60-6A1 + HL60-10 + TH12-6 + TH12-10 + TH15-1 + TH1-7) "
DIA_DIEM = "XÃ HÓC MÔN, THÀNH PHỐ HỒ CHÍ MINH"
MAU = os.path.join(PROJ, "template", "du-toan", "thoat-nuoc-giao-thong",
                   "mau-boc-khoi-luong-tong-hop.xlsx")       # file mẫu tổng hợp (không sửa file này)
OUT = r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\KL-tong-hop_TAN_HIEP_nhieu-tuyen.xlsx"   # file kết quả (ĐƯỜNG DẪN FILE .xlsx, không phải thư mục)

# Mỗi tuyến một dòng, xếp theo thứ tự muốn hiện trong bảng:
#   ten  : (ghi ngắn, sẽ nằm trong tên giếng, vd T1-HG01)
#   dxf  : file DXF trắc dọc thoát nước của tuyến ("" nếu tuyến không có thoát nước)
#   csv  : file CSV giao thông của tuyến ("" nếu tuyến không có giao thông)
#   xtu, xden (không bắt buộc): chỉ lấy phần bản vẽ có X từ xtu đến xden. Chỉ cần khi MỘT file DXF chứa
#            nhiều trắc dọc của nhiều tuyến (vd công trình TX257 dưới đây). Quên khai báo thì chương trình tự báo.
TUYEN = [
    dict(ten="HL60-6",  dxf=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\01. Tuyen hem HL60-6\Cum 60_6_CAD.dxf",
         csv=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\01. Tuyen hem HL60-6\KLDUONGHEM HL60-6.csv"),
    dict(ten="HL60-6A", dxf=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\02. Tuyen hem HL60-6A\Cum 60_6A_CAD.dxf",
         csv=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\02. Tuyen hem HL60-6A\KLDUONG HEM HL60-6A.csv"),
    dict(ten="HL60-6A1", dxf=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\03. Tuyen hem HL60-6A1\Cum 60_6A1_CAD.dxf",
         csv=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\03. Tuyen hem HL60-6A1\KLDUONG HEM HL60-6A1.csv"),
    dict(ten="HL60-10", dxf=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\04. Tuyen hem HL60-10\Ban ve thiet ke_TUYEN HL60.dxf",
         csv=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\04. Tuyen hem HL60-10\KLDUONG HL60-10.csv"),
    dict(ten="TH12-6", dxf=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\05. Tuyen hem TH12-6\Tuyen TH12_6_cad.dxf",
         csv=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\05. Tuyen hem TH12-6\KLduong.csv"),
    dict(ten="TH12-10", dxf=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\06. Tuyen hem TH12-10\TUYEN TH12_10_CAD.dxf",
         csv=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\06. Tuyen hem TH12-10\klDUONG.csv"),
    dict(ten="TH15-1", dxf=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\07. Tuyen hem TH15-1\TUYEN TH15_ACAD.dxf",
         csv=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\07. Tuyen hem TH15-1\BANG KHOI LUONG DUONG.csv"),
    dict(ten="TH1-7", dxf=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\08. Tuyen hem TH1-7\TH1-7.dxf",
         csv=r"F:\NAM 2026\05. HOCMON\3.2 THIET KE\ho so\01. cum Tan Hiep cu\Khoiluong\08. Tuyen hem TH1-7\KLduong.csv"),
]


# Tên công tác giao thông, theo đúng THỨ TỰ cột trong CSV anddesign (mọi tuyến phải cùng số cột, cùng thứ tự):
CONGTAC_GIAOTHONG = ["Đào đường cũ", "BTXM M300", "Cấp phối đá dăm loại 1", "Bù vênh đường cũ",
                     "Đào cống", "Đắp VL", "Đắp cát lưng cống"]

LAYER_TEN_GIENG = "TP48_TD_tengieng"   # layer chứa tên giếng (HG01, HGhh...); không có thì đặt HG01, HG02...
KHOANG_TACH_TUYEN = 100                # 2 giếng cách nhau quá số này (m) trong cùng 1 tuyến thì chương trình coi là 2 trắc dọc khác nhau
# Hố ga "hh": False = vẫn tính như hầm ga mới; True = bỏ khỏi bảng hầm ga (cống nối vào vẫn tính).
BO_HG_HIEN_HUU = False
# =============================================================

OFFSET = 1e8   # mỗi tuyến cộng thêm i x OFFSET vào X để các tuyến không lẫn nhau khi ghép giếng (đừng sửa)


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def _so(t):
    try: float(t.replace(",", ".")); return True
    except Exception: return False


def _chuan(s): return re.sub(r"\s+", "", s or "").lower()


def _doc_csv(csvf):
    """Đọc 1 file CSV anddesign -> (tên công tác theo tiêu đề CSV, số công tác, danh sách cọc [tên, [diện tích...], khoảng cách tới cọc sau])."""
    raw = open(csvf, "rb").read()
    try: s = raw.decode("utf-8-sig")
    except UnicodeDecodeError: s = raw.decode("cp1258", errors="replace")
    rows = list(csv.reader(s.splitlines(), delimiter=","))
    hdr0 = rows[0]; end = len(hdr0)
    for i, v in enumerate(hdr0):
        if "trung" in v.lower() and i > 3: end = i; break
    nct = end - 3
    ten_csv = [rows[1][3 + i].strip() if len(rows) > 1 and len(rows[1]) > 3 + i else "" for i in range(nct)]
    cocs = []
    for jdx, r in enumerate(rows):
        if len(r) > 3 + nct - 1 and r[0].strip().isdigit():
            ten = r[1].strip(); dt = []
            for c in range(3, 3 + nct):
                try: dt.append(float(r[c].replace(",", ".")))
                except Exception: dt.append(0.0)
            kc = None
            if jdx + 1 < len(rows) and len(rows[jdx + 1]) > 2:
                try: kc = float(rows[jdx + 1][2].strip().replace(",", "."))
                except Exception: kc = None
            cocs.append([ten, dt, kc])
    return ten_csv, nct, cocs


def _nhom_tuyen(x):
    return int(round(x / OFFSET))


def _chuan_bi(hg, cm):
    """Kiểm tra từng tuyến, lập danh sách nguồn đọc, hai hàm đặt tên và lọc giếng. Báo tóm tắt từng tuyến."""
    if not TUYEN: sys.exit("!! TUYEN dang rong.")
    ten_tuyen = [t["ten"] for t in TUYEN]
    if len(set(ten_tuyen)) != len(ten_tuyen): sys.exit("!! Ten tuyen bi trung: %s" % ten_tuyen)
    nguon = []
    for i, t in enumerate(TUYEN):
        if t.get("dxf"):
            if not os.path.isfile(t["dxf"]): sys.exit("!! KHONG THAY file DXF cua tuyen %s: %s" % (t["ten"], t["dxf"]))
            nguon.append(dict(dxf=t["dxf"], off=i * OFFSET, xtu=t.get("xtu"), xden=t.get("xden")))
        if t.get("csv") and not os.path.isfile(t["csv"]):
            sys.exit("!! KHONG THAY file CSV cua tuyen %s: %s" % (t["ten"], t["csv"]))
    if not nguon: sys.exit("!! Khong tuyen nao co file DXF.")
    da_co = {}                                    # 2 tuyến dùng CSV nội dung giống hệt nhau -> thường là xuất/chép nhầm file
    for t in TUYEN:
        if t.get("csv"):
            with open(t["csv"], "rb") as fh: nd = fh.read()
            if nd in da_co:
                print("!! CANH BAO: CSV cua tuyen %s GIONG HET CSV cua tuyen %s -> khoi luong giao thong dang bi tinh 2 lan. Xuat lai CSV dung tuyen roi chay lai." % (t["ten"], da_co[nd]))
            else: da_co[nd] = t["ten"]
    hg.NGUON = nguon; cm.NGUON = nguon
    dxf0 = nguon[0]["dxf"]; hg.DXF = dxf0; cm.DXF = dxf0

    nap = sorted(x for x, t in hg._texts(dxf0, hg.LAYER_NAP_GIENG) if _so(t))
    tn = {}
    for x in nap: tn.setdefault(_nhom_tuyen(x), []).append(x)
    ten_dxf = hg._texts(dxf0, LAYER_TEN_GIENG)
    lens = [(x, float(t.replace(",", "."))) for x, t in cm._texts(dxf0, cm.LAYER_CHIEUDAI)
            if not t.endswith("%") and re.match(r"^[\d\.,]+$", t)]
    dias = [(x, int(mm.group(1))) for x, t in cm._texts(dxf0, cm.LAYER_DUONGKINH) for mm in [re.match(r"%%[cC](\d+)", t)] if mm]

    # mỗi tuyến phải là MỘT cụm giếng liền nhau
    for i, t in enumerate(TUYEN):
        if not t.get("dxf"): continue
        xs = tn.get(i, [])
        if not xs: sys.exit("!! Tuyen %s: khong doc duoc gieng nao trong ban ve (kiem tra file DXF, layer, xtu/xden)." % t["ten"])
        cum = [[xs[0]]]
        for x in xs[1:]:
            if x - cum[-1][-1] <= KHOANG_TACH_TUYEN: cum[-1].append(x)
            else: cum.append([x])
        if len(cum) > 1:
            print("!! Tuyen %s: trong DXF co %d trac doc tach roi nhau (X thuc te, don vi ban ve):" % (t["ten"], len(cum)))
            for c in cum: print("     %d gieng, X tu %.0f den %.0f" % (len(c), c[0] - i * OFFSET, c[-1] - i * OFFSET))
            sys.exit("=> Dat xtu, xden cho tuyen %s (vd xtu=%.0f, xden=%.0f) hoac tach thanh nhieu tuyen." % (t["ten"], cum[0][0] - i * OFFSET - 10, cum[0][-1] - i * OFFSET + 10))

    # Ghép tên giếng theo THỨ TỰ trái sang phải (chữ tên thường đặt lệch so với chữ cao độ, 2 giếng sát nhau thì lấy "gần nhất" sẽ nhầm)
    ghep = {}
    for i, xs in tn.items():
        nh = sorted((xx, tt) for xx, tt in ten_dxf if _nhom_tuyen(xx) == i and xs[0] - 10 <= xx <= xs[-1] + 10)
        if len(nh) == len(xs) and all(abs(a - xx) <= 10 for a, (xx, tt) in zip(xs, nh)):
            for a, (xx, tt) in zip(xs, nh): ghep[a] = tt

    def ten_goc(x):
        if x in ghep: return ghep[x]
        t, bd = None, 10
        for xx, tt in ten_dxf:
            if abs(xx - x) <= bd: bd, t = abs(xx - x), tt
        if not t:
            c = tn[_nhom_tuyen(x)]; t = "HG%02d" % (min(range(len(c)), key=lambda k: abs(c[k] - x)) + 1)
        return t

    def ten(x): return TUYEN[_nhom_tuyen(x)]["ten"] + "-" + ten_goc(x)

    tong_csv = {}
    for t in TUYEN:
        if t.get("csv"):
            try: tong_csv[t["ten"]] = sum(c[2] for c in _doc_csv(t["csv"])[2] if c[2])
            except Exception: pass
    print("-- Tom tat thoat nuoc theo tuyen (doi chieu voi ban ve):")
    for i, t in enumerate(TUYEN):
        if not t.get("dxf"): print("   %-8s: khong co thoat nuoc" % t["ten"]); continue
        xs = tn[i]
        L = sum(v for x, v in lens if _nhom_tuyen(x) == i)
        dk = sorted({v for x, v in dias if _nhom_tuyen(x) == i})
        nhh = sum(1 for x in xs if ten_goc(x).lower().endswith("hh"))
        print("   %-8s: %d giếng (%d hố ga 'hh'), cong %s, tong dai cong %.2f m" % (t["ten"], len(xs), nhh, dk, L))
        if t["ten"] in tong_csv and tong_csv[t["ten"]] > 0:
            ty = L / tong_csv[t["ten"]]
            print("            so voi chieu dai tuyen trong CSV giao thong %.2f m: %.0f%% -> %s" % (
                tong_csv[t["ten"]], ty * 100, "khop" if 0.7 <= ty <= 1.05 else "!! LECH - kiem tra lai tuyen/dxf/csv"))
        if any(d not in (400, 600) for d in dk):
            print("            !! Co duong kinh ngoai D400/D600: sheet Tong hop chi co 2 dong cong doc D400, D600.")
        if nhh and not BO_HG_HIEN_HUU:
            print("            !! %d ho ga 'hh' dang duoc TINH nhu ham ga moi. Neu la ho ga HIEN HUU: dat BO_HG_HIEN_HUU = True." % nhh)
    loc = (lambda x: not ten_goc(x).lower().endswith("hh")) if BO_HG_HIEN_HUU else None
    return ten, loc


def _khoi_hang(ws, ten_tuyen, c_ten, r1, r2):
    """Duyệt cột tên (c_ten) từ dòng r1 đến r2, trả về {tên tuyến: (dòng đầu, dòng cuối)}. Tên giếng dạng 'TUYẾN-HG01'."""
    kq = {}
    for r in range(r1, r2 + 1):
        v = str(ws.cell(r, c_ten).value or "")
        best = None
        for tt in ten_tuyen:
            if v.startswith(tt + "-") and (best is None or len(tt) > len(best)): best = tt
        if best:
            a, b = kq.get(best, (r, r)); kq[best] = (min(a, r), max(b, r))
    return kq


def _bo_cuc(nt):
    """Khổ in sheet 'Cong theo tuyen' theo số tuyến (anh Tuyên chốt 04/12/2026):
      1-4 tuyến : 1 trang A4 DỌC
      5-10 tuyến: 1 trang A4 NGANG
      từ 11     : 2 trang A4 NGANG, mỗi trang một nửa số tuyến (trang 2 lặp lại cột Hạng mục, ĐVT; TỔNG CỘNG ở trang 2)
    Bề rộng cột tính bằng pixel. Trả về dict: hướng giấy, số trang, a, b, mỗi tuyến, tổng, chiều cao tối đa của bảng (point)."""
    if nt <= 10:
        doc = nt <= 4
        rong = 660 if doc else 1170                  # bề ngang bảng (pixel)
        a, b, tong = 210, 56, 89
        moi = (rong - a - b - tong) // nt
        if moi > 105:                                # ít tuyến: giãn đều tất cả các cột cho lấp đủ bề ngang
            he_so = rong / (a + b + 105 * nt + tong)
            a, b, moi, tong = int(a * he_so), int(b * he_so), int(105 * he_so), int(tong * he_so)
        return dict(huong="portrait" if doc else "landscape", trang=1, a=a, b=b, moi=moi, tong=tong, cao=720 if doc else 605)
    k1 = (nt + 1) // 2; k2 = nt - k1
    a, b, tong, rong = 190, 50, 89, 1185             # bề ngang mỗi trang khi in tỷ lệ 80%
    moi = max(32, min(130, (rong - a - b) // k1, (rong - a - b - tong) // k2))
    return dict(huong="landscape", trang=2, a=a, b=b, moi=moi, tong=tong, cao=612)


def _cong_theo_tuyen(wb, hang_tuyen, names):
    """Sheet 'Cong theo tuyen': mỗi hạng mục cộng riêng từng tuyến, cột cuối là tổng cộng toàn công trình."""
    ten_tuyen = [t["ten"] for t in TUYEN]
    wh, wc, wm = wb["Dao dap ho ga"], wb["Dao dap cong"], wb["Moi noi-goi cong"]
    def tong_row(w):
        for r in range(w.max_row, 1, -1):
            if w.cell(r, 1).value == "TỔNG": return r
    kh = _khoi_hang(wh, ten_tuyen, 2, 6, tong_row(wh) - 1)
    kc = _khoi_hang(wc, ten_tuyen, 2, 6, tong_row(wc) - 1)
    HG, CG, MN = "'Dao dap ho ga'", "'Dao dap cong'", "'Moi noi-goi cong'"
    def S(sh, col, a, b): return f"SUM({sh}!{col}{a}:{col}{b})"
    dks = sorted({int(wm.cell(r, 2).value) for r in range(6, tong_row(wm)) if isinstance(wm.cell(r, 2).value, (int, float))})   # các đường kính cống có trong công trình
    DOAN_ONG = ((4, "D"), (3, "E"), (2, "F"), (1, "G"))                 # (chiều dài đoạn ống, cột đếm trong sheet mối nối)
    for L, cot in DOAN_ONG:                                              # sheet mối nối đổi cột thì dừng, không cộng nhầm
        tieu = " ".join(str(wm.cell(r, column_index_from_string(cot)).value or "") for r in (4, 5))
        if "%dm" % L not in tieu.replace(" ", ""): sys.exit("!! Sheet moi noi: cot %s khong phai doan L=%dm (tieu de: %r)" % (cot, L, tieu))
    # (tên hạng mục, ĐVT, hàm tạo công thức theo (khối hầm ga, khối cống), định dạng số)
    muc = [
        ("Giếng thu (hầm ga)", "cái", lambda h, c: f"=COUNTA({HG}!B{h[0]}:B{h[1]})" if h else "=0", "#,##0"),
        ("Cống dọc D400", "m", lambda h, c: f"=SUMIF({CG}!H{c[0]}:H{c[1]},400,{CG}!D{c[0]}:D{c[1]})" if c else "=0", "#,##0.00"),
        ("Cống dọc D600", "m", lambda h, c: f"=SUMIF({CG}!H{c[0]}:H{c[1]},600,{CG}!D{c[0]}:D{c[1]})" if c else "=0", "#,##0.00"),
        ("Đào móng hào cống", "m3", lambda h, c: "=" + S(CG, "R", *c) if c else "=0", "#,##0.000"),
        ("Cát đệm 5cm dưới cống", "m3", lambda h, c: "=" + S(MN, "N", *c) if c else "=0", "#,##0.000"),
        ("BT lót M150 dưới cống", "m3", lambda h, c: "=" + S(MN, "P", *c) if c else "=0", "#,##0.000"),
        ("Đắp trả hào cống", "m3", lambda h, c: "=" + S(CG, "T", *c) if c else "=0", "#,##0.000"),
        ("Đào hầm ga", "m3", lambda h, c: "=" + S(HG, "L", *h) if h else "=0", "#,##0.000"),
        ("Đắp cát phui hố ga", "m3", lambda h, c: "=" + S(HG, "T", *h) if h else "=0", "#,##0.000"),
        ("Thép thân hầm ga Φ≤10", "kg", lambda h, c: "=" + S(HG, "M", *h) if h else "=0", "#,##0.000"),
        ("Thép thang hầm ga Φ>10", "kg", lambda h, c: "=" + S(HG, "N", *h) if h else "=0", "#,##0.000"),
        ("VK thành hầm ga", "m2", lambda h, c: "=" + S(HG, "O", *h) if h else "=0", "#,##0.000"),
        ("BT thành hầm ga M200", "m3", lambda h, c: "=" + S(HG, "P", *h) if h else "=0", "#,##0.000"),
        ("Cát đệm hầm ga", "m3", lambda h, c: "=" + S(HG, "U", *h) if h else "=0", "#,##0.000"),
        ("BT bản đáy hầm ga M200", "m3", lambda h, c: "=" + S(HG, "V", *h) if h else "=0", "#,##0.000"),
        ("VK bản đáy hầm ga", "m2", lambda h, c: "=" + S(HG, "W", *h) if h else "=0", "#,##0.000"),
        ("Mối nối cống", "mối", lambda h, c: "=" + S(MN, "H", *c) if c else "=0", "#,##0"),
        *[("Gối cống Ø%d" % dk, "gối", lambda h, c, dk=dk: f"=SUMIF({MN}!B{c[0]}:B{c[1]},{dk},{MN}!I{c[0]}:I{c[1]})" if c else "=0", "#,##0") for dk in dks],
        ("Bê tông chèn gối cống", "m3", lambda h, c: "=" + S(MN, "L", *c) if c else "=0", "#,##0.000"),
        ("Vữa mối nối cống", "m3", lambda h, c: "=" + S(MN, "J", *c) if c else "=0", "#,##0.000"),
        ("Ván khuôn bê tông chèn mối nối cống", "m2", lambda h, c: "=" + S(MN, "K", *c) if c else "=0", "#,##0.000"),
        # số ống cống theo đường kính và chiều dài đoạn: cột D, E, F, G của sheet mối nối là đoạn 4m, 3m, 2m, 1m
        *[("Ống cống Ø%d - đoạn L=%dm" % (dk, L), "cái",
           lambda h, c, dk=dk, cot=cot: f"=SUMIF({MN}!B{c[0]}:B{c[1]},{dk},{MN}!{cot}{c[0]}:{cot}{c[1]})" if c else "=0", "#,##0")
          for dk in dks for L, cot in DOAN_ONG],
        ("VK bê tông lót cống", "m2", lambda h, c: "=" + S(MN, "O", *c) if c else "=0", "#,##0.000"),
        ("BT lót hầm ga M150", "m3", lambda h, c: "=" + S(HG, "R", *h) if h else "=0", "#,##0.000"),
        ("VK lót hầm ga", "m2", lambda h, c: "=" + S(HG, "Q", *h) if h else "=0", "#,##0.000"),
        ("Cừ tràm gia cố (cây)", "cây", lambda h, c: "=" + S(HG, "X", *h) + "*'Thong so'!$B$16" if h else "=0", "#,##0"),
        ("Nắp hầm ga M300", "cái", lambda h, c: f"=COUNTA({HG}!B{h[0]}:B{h[1]})" if h else "=0", "#,##0"),
    ]
    SHN = "Cong theo tuyen"
    if SHN in wb.sheetnames: wb.remove(wb[SHN])
    ws = wb.create_sheet(SHN, wb.sheetnames.index("Tong hop") + 1)
    # ---- Trình bày theo định dạng anh Tuyên đã chỉnh; khổ in theo số tuyến (xem _bo_cuc) ----
    def F(sz=11, dam=False): return Font(name="Times New Roman", size=sz, bold=dam)
    thin = Side(style="thin"); med = Side(style="medium"); KE = Border(thin, thin, thin, thin)
    xam = PatternFill("solid", fgColor="FFDDEBF7"); xanh = PatternFill("solid", fgColor="FFE2EFDA")
    GIUA = Alignment("center", "center", wrap_text=True); TRAI = Alignment("left", "center", wrap_text=True)
    SO = Alignment("center", "center", shrink_to_fit=True)          # số quá dài thì tự thu chữ, không hiện ###
    nt = len(ten_tuyen); bc = _bo_cuc(nt)

    # chia khối cột: 1 trang = 1 khối; 2 trang = 2 khối, mỗi khối tự có cột Hạng mục, ĐVT
    nhom = [list(range(nt))] if bc["trang"] == 1 else [list(range((nt + 1) // 2)), list(range((nt + 1) // 2, nt))]
    khoi = []; c = 1
    for k, ds in enumerate(nhom):
        co_tong = (k == len(nhom) - 1)
        cot = {i: c + 2 + n for n, i in enumerate(ds)}               # chỉ số tuyến -> cột
        cot_tong = c + 2 + len(ds) if co_tong else None
        cuoi = cot_tong or (c + 1 + len(ds))
        khoi.append(dict(dau=c, cuoi=cuoi, cot=cot, tong=cot_tong))
        ws.column_dimensions[get_column_letter(c)].width = bc["a"] / 7
        ws.column_dimensions[get_column_letter(c + 1)].width = bc["b"] / 7
        for x in cot.values(): ws.column_dimensions[get_column_letter(x)].width = bc["moi"] / 7
        if cot_tong: ws.column_dimensions[get_column_letter(cot_tong)].width = bc["tong"] / 7
        c = cuoi + 1
    rong_khoi = min(sum((ws.column_dimensions[get_column_letter(x)].width * 7) for x in range(k["dau"], k["cuoi"] + 1)) for k in khoi) * 0.75

    def cao_chu(chuoi, thap_nhat):                                    # tiêu đề dài / bảng hẹp thì nới cao dòng
        return max(thap_nhat, 17.5 * (int(len(chuoi) / (rong_khoi / 8.0)) + 1))
    cao_dau = {1: 35 if rong_khoi >= 520 else 55, 2: cao_chu("CÔNG TRÌNH: " + TEN_CONG_TRINH.strip(), 35),
               3: cao_chu("ĐỊA ĐIỂM: " + DIA_DIEM.strip(), 25), 4: 15.75}
    so_dong_ten = max(len(x) for x in ten_tuyen) * 6 // max(1, int(bc["moi"] * 0.75) - 4) + 1
    cao_dau[5] = 30 if so_dong_ten <= 2 else 14.5 * so_dong_ten + 2
    for r, v in cao_dau.items(): ws.row_dimensions[r].height = v

    # danh sách dòng của bảng
    # gom khối lượng theo phần (anh Tuyên chốt 05/12/2026): hố ga / cống / gối cống, mối nối
    NHOM = [("PHẦN HỐ GA", ["Giếng thu (hầm ga)", "Nắp hầm ga M300", "Đào hầm ga", "Đắp cát phui hố ga", "Cừ tràm gia cố (cây)",
                            "Cát đệm hầm ga", "VK lót hầm ga", "BT lót hầm ga M150", "BT bản đáy hầm ga M200", "VK bản đáy hầm ga", "VK thành hầm ga",
                            "BT thành hầm ga M200", "Thép thân hầm ga Φ≤10", "Thép thang hầm ga Φ>10"]),
            ("PHẦN CỐNG", ["Cống dọc D400", "Cống dọc D600"] + ["Ống cống Ø%d - đoạn L=%dm" % (dk, L) for dk in dks for L, _ in DOAN_ONG]
                          + ["Đào móng hào cống", "Cát đệm 5cm dưới cống", "VK bê tông lót cống", "BT lót M150 dưới cống", "Đắp trả hào cống"]),
            ("PHẦN GỐI CỐNG, MỐI NỐI", ["Gối cống Ø%d" % dk for dk in dks] + ["Bê tông chèn gối cống", "Mối nối cống",
                           "Vữa mối nối cống", "Ván khuôn bê tông chèn mối nối cống"])]
    theo_ten = {m[0]: m for m in muc}
    thieu = set(theo_ten) ^ {t for _, ds in NHOM for t in ds}
    if thieu: sys.exit("!! Cong theo tuyen: hang muc chua xep nhom: %s" % sorted(thieu))
    dong = []
    for tieu, ds in NHOM:
        dong.append(("nhom", tieu))
        for t in ds:
            ten, dvt, fn, nf = theo_ten[t]
            dong.append(("so", ten, dvt, [fn(kh.get(tt), kc.get(tt)) for tt in ten_tuyen]))
    if names and hang_tuyen:
        dong.append(("nhom", "GIAO THÔNG (ĐÀO ĐẮP NỀN ĐƯỜNG)"))
        for i, nm in enumerate(names):
            kl = get_column_letter(5 + 2 * i)          # cột Khối lượng của công tác thứ i trong sheet giao thông
            dong.append(("so", nm, "m3", [f"='Dao dap nen duong'!{kl}{hang_tuyen[tt]}" if tt in hang_tuyen else 0 for tt in ten_tuyen]))
    # chiều cao dòng số liệu: vừa đủ để cả bảng nằm trong 1 trang theo chiều dọc (16 đến 25)
    cao_dong = max(16, min(25, int((bc["cao"] - sum(cao_dau.values())) / len(dong) * 4) / 4))
    cuoi_bang = 5 + len(dong)

    for kx, k in enumerate(khoi):
        a, z = k["dau"], k["cuoi"]
        for r, v, font in ((1, "TỔNG HỢP KHỐI LƯỢNG THEO TỪNG TUYẾN", F(20 if rong_khoi >= 520 else 16, True)),
                           (2, "='Dao dap cong'!A2", F(14, True)), (3, "='Dao dap cong'!A3", F(13, True))):
            o = ws.cell(r, a, v); o.font = font; o.alignment = GIUA
            ws.merge_cells(start_row=r, start_column=a, end_row=r, end_column=z)
        tieu_cot = {a: "Hạng mục", a + 1: "ĐVT"}
        tieu_cot.update({x: ten_tuyen[i] for i, x in k["cot"].items()})
        if k["tong"]: tieu_cot[k["tong"]] = "TỔNG CỘNG"
        for x, h in tieu_cot.items():
            o = ws.cell(5, x, h); o.font = F(dam=True); o.alignment = GIUA; o.fill = xam; o.border = Border(thin, thin, med, thin)
        for n, d in enumerate(dong):
            r = 6 + n
            ws.row_dimensions[r].height = cao_dong
            if d[0] == "nhom":
                ws.cell(r, a, d[1])
                for x in range(a, z + 1):
                    o = ws.cell(r, x); o.fill = xanh; o.border = KE; o.font = F(dam=True); o.alignment = Alignment("left", "center")
                ws.merge_cells(start_row=r, start_column=a, end_row=r, end_column=z)
                continue
            _, ten, dvt, gia_tri = d
            ws.cell(r, a, ten if kx == 0 else f"=A{r}"); ws.cell(r, a + 1, dvt if kx == 0 else f"=B{r}")
            for i, x in k["cot"].items(): ws.cell(r, x).value = gia_tri[i]
            if k["tong"]:
                vung = ",".join(f"{get_column_letter(min(q['cot'].values()))}{r}:{get_column_letter(max(q['cot'].values()))}{r}" for q in khoi if q["cot"])
                ws.cell(r, k["tong"]).value = f"=SUM({vung})"
            for x in range(a, z + 1):
                o = ws.cell(r, x); o.border = KE; o.font = F(dam=(x == k["tong"]))
                o.alignment = TRAI if x == a else (GIUA if x == a + 1 else SO)
                if x >= a + 2: o.number_format = "#,##0.000"
        for rr in range(5, cuoi_bang + 1):                             # khung ngoài nét đậm
            for x in range(a, z + 1):
                o = ws.cell(rr, x); bd = o.border
                o.border = Border(left=med if x == a else bd.left, right=med if x == z else bd.right,
                                  top=med if rr == 5 else bd.top, bottom=med if rr == cuoi_bang else bd.bottom)
    # ngắt trang trước nhóm nào không còn đủ chỗ, để một nhóm không bị cắt đôi
    cap = ((595.3 if bc["huong"] == "landscape" else 841.9) - (0.5 + 0.65) * 72) / 0.945 / (1.0 if bc["trang"] == 1 else 0.8)
    dau_nhom = [6 + n for n, d in enumerate(dong) if d[0] == "nhom"]
    da_dung = sum(cao_dau.values())
    for i, r in enumerate(dau_nhom):
        cao_nhom = ((dau_nhom[i + 1] if i + 1 < len(dau_nhom) else cuoi_bang + 1) - r) * 24.95
        if da_dung + cao_nhom > cap and r > 6:
            ws.row_breaks.append(DongNgat(id=r - 1)); da_dung = cao_dau[5]
        da_dung += cao_nhom
    # ---- Trang in ----
    ws.page_setup.paperSize = 9; ws.page_setup.orientation = bc["huong"]
    ws.page_margins = PageMargins(left=0.75, right=0.2, top=0.5, bottom=0.65, header=0.5, footer=0.5)
    ws.print_title_rows = "5:5"
    ws.oddFooter.center.text = "Trang &P/&N"; ws.oddFooter.center.font = "Times New Roman,Regular"
    if bc["trang"] == 1:
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)      # luôn gọn đúng 1 trang
        ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 1
    else:
        ws.page_setup.scale = 80
        ws.col_breaks.append(Break(id=khoi[0]["cuoi"]))
    print("   Cong theo tuyen: %d tuyen -> be ngang %d trang A4 %s, dong cao 25, dai thi sang trang" % (nt, bc["trang"], "doc" if bc["huong"] == "portrait" else "ngang"))


def _tach_theo_tuyen(wb):
    """Sheet 'Dao dap cong', 'Moi noi-goi cong', 'Dao dap ho ga': thêm 1 dòng tiêu đề 'TUYẾN ...' trên mỗi tuyến và bỏ tên tuyến trước tên hố ga.
    Dời dòng thì công thức trong dòng dời theo; dòng TỔNG và sheet 'Cong theo tuyen' được trỏ lại đúng dòng mới.
    Chạy lại lần nữa trên file đã tách thì không làm gì."""
    ten_tuyen = [t["ten"] for t in TUYEN]
    xam = PatternFill("solid", fgColor="DDEBF7")
    bang_dong = {}                                           # {tên sheet: {dòng cũ: dòng mới}}
    wc = wb["Dao dap cong"]
    tc = next(r for r in range(wc.max_row, 1, -1) if wc.cell(r, 1).value == "TỔNG")
    khoi_cong = _khoi_hang(wc, ten_tuyen, 2, 6, tc - 1)    # sheet mối nối không có tên giếng: cùng thứ tự dòng với sheet cống
    for sn, cot_ten, ncol in (("Dao dap cong", (2, 3), 20), ("Moi noi-goi cong", (), 17), ("Dao dap ho ga", (2,), 24)):
        ws = wb[sn]
        tong = next(r for r in range(ws.max_row, 1, -1) if ws.cell(r, 1).value == "TỔNG")
        khoi = khoi_cong if sn == "Moi noi-goi cong" else _khoi_hang(ws, ten_tuyen, 2, 6, tong - 1)
        ds = sorted(khoi.items(), key=lambda kv: kv[1][0])
        n = len(ds)
        if not n: continue
        maxr = ws.max_row; L = get_column_letter(max(ws.max_column, ncol))
        cao = {r: ws.row_dimensions[r].height for r in range(6, maxr + 1)}
        gop = [m for m in list(ws.merged_cells.ranges) if m.min_row >= tong]
        for m in gop: ws.merged_cells.ranges.remove(m)
        ws.move_range(f"A{tong}:{L}{maxr}", rows=n, translate=True)       # dời dòng TỔNG (và phần dưới) trước
        for m in gop: m.shift(0, n); ws.merged_cells.ranges.add(m)
        for r in range(tong, maxr + 1): ws.row_dimensions[r + n].height = cao[r]
        moi = {}; bang_dong[sn] = {}
        for k in range(n - 1, -1, -1):                                    # dời từ tuyến cuối lên tuyến đầu
            tt, (a, b) = ds[k]
            ws.move_range(f"A{a}:{L}{b}", rows=k + 1, translate=True)
            moi[tt] = (a + k + 1, b + k + 1)
            for r in range(a, b + 1): bang_dong[sn][r] = r + k + 1
        for tt, (a, b) in moi.items():
            h = a - 1
            kieu = [copy.copy(ws.cell(a, c)._style) for c in range(1, ncol + 1)]
            ws.cell(h, 1).value = "TUYẾN " + tt
            ws.merge_cells(start_row=h, start_column=1, end_row=h, end_column=ncol)
            for c in range(1, ncol + 1):
                cell = ws.cell(h, c); cell._style = copy.copy(kieu[c - 1])
                cell.font = Font(name="Times New Roman", size=11, bold=True); cell.fill = xam
                cell.alignment = Alignment("left", "center")
            ws.row_dimensions[h].height = cao.get(6)
            for r in range(a, b + 1):
                ws.row_dimensions[r].height = cao.get(6)
                for c in cot_ten:
                    v = str(ws.cell(r, c).value or "")
                    if v.startswith(tt + "-"): ws.cell(r, c).value = v[len(tt) + 1:]
        moi_tong = tong + n
        for c in range(1, ncol + 1):
            v = ws.cell(moi_tong, c).value
            if isinstance(v, str) and v.startswith("=SUM("):
                cl = get_column_letter(c); ws.cell(moi_tong, c).value = f"=SUM({cl}6:{cl}{moi_tong-1})"
    # trỏ lại công thức trong sheet cộng theo tuyến
    if "Cong theo tuyen" in wb.sheetnames:
        def doi(mm):
            sn, c1, r1, c2, r2 = mm.group(1), mm.group(2), int(mm.group(3)), mm.group(4), int(mm.group(5))
            d = bang_dong.get(sn, {})
            return f"'{sn}'!{c1}{d.get(r1, r1)}:{c2}{d.get(r2, r2)}"
        for row in wb["Cong theo tuyen"].iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    cell.value = re.sub(r"'(Dao dap cong|Moi noi-goi cong|Dao dap ho ga)'!([A-Z]+)(\d+):([A-Z]+)(\d+)", doi, cell.value)
    return bang_dong


def main():
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # in tiếng Việt không lỗi trên mọi cửa sổ lệnh
    except Exception: pass
    tmp = tempfile.mkdtemp(prefix="boctonghop_")
    s1 = os.path.join(tmp, "s1.xlsx"); s2 = os.path.join(tmp, "s2.xlsx")
    hg = _load("bhg", "boc-ham-ga-thoat-nuoc.py"); hg.MAU = MAU; hg.OUT = s1
    cm = _load("bcm", "boc-cong-moinoi-thoat-nuoc.py"); cm.MAU = s1; cm.OUT = s2
    ten, loc = _chuan_bi(hg, cm)
    hg.TEN_GIENG = ten; hg.LOC_GIENG = loc; cm.TEN_GIENG = ten

    # --- 1) Hầm ga -> tab "Dao dap ho ga"; 2) Cống + mối nối/gối -> "Dao dap cong" + "Moi noi-goi cong" ---
    hg.main()
    cm.main()

    wb = openpyxl.load_workbook(s2)
    thin = Side(style="thin"); med = Side(style="medium"); BOX = Border(thin, thin, thin, thin)
    TN = Font(name="Times New Roman", size=11); DAM = Font(name="Times New Roman", size=11, bold=True)
    CEN = Alignment("center", "center", wrap_text=True)

    def find_tong(w):
        for rr in range(w.max_row, 1, -1):
            if w.cell(rr, 1).value == "TỔNG": return rr

    # --- 3) Hầm ga: cột Q..V (VK lót, BT lót, chiều cao đổ BT, chiếm chỗ, đắp trả, cừ tràm) đã ghi trong boc-ham-ga-thoat-nuoc.py ---

    # tên hố ga đã bỏ tên tuyến (xem bước 4d) -> giữ bề rộng cột tên theo file mẫu để bảng không tràn sang trang bên

    # --- 4) Giao thông: dựng lại sheet "Dao dap nen duong" theo các CSV (mỗi tuyến 1 khối) ---
    names = None; hang_tuyen = None
    ds_csv = [(t["ten"], t["csv"]) for t in TUYEN if t.get("csv")]
    if ds_csv:
        names, hang_tuyen = _boc_giao_thong(wb, ds_csv, med, thin, TN, DAM)

    # --- 4b) Sheet Tong hop: sửa dòng cống dọc + dựng lại khối giao thông theo đúng công tác của công trình ---
    _sua_tong_hop(wb, names, BOX, TN)
    # --- 4c) Sheet Cong theo tuyen ---
    _cong_theo_tuyen(wb, hang_tuyen, names)
    # --- 4d) Cống, hầm ga: chia theo từng tuyến (dòng tiêu đề), bỏ tên tuyến trước tên hố ga ---
    _tach_theo_tuyen(wb)
    # --- 4e) Tên công trình, địa điểm: ghi ở sheet cống; hầm ga, mối nối, giao thông lấy theo (sửa 1 chỗ là đổi hết) ---
    wc = wb["Dao dap cong"]
    wc["A2"].value = "CÔNG TRÌNH: " + (TEN_CONG_TRINH.strip() or "......")
    wc["A3"].value = "ĐỊA ĐIỂM: " + (DIA_DIEM.strip() or "......")
    for sn in ("Dao dap ho ga", "Moi noi-goi cong", "Dao dap nen duong"):
        if sn == "Dao dap nen duong" and not names: continue      # không có CSV giao thông thì giữ nguyên sheet mẫu
        wb[sn]["A2"].value = "='Dao dap cong'!A2"; wb[sn]["A3"].value = "='Dao dap cong'!A3"
    if len(wc["A2"].value) > 85:                               # tên công trình dài: cho xuống dòng, nới cao hàng tiêu đề
        cao = 19 * min(4, len(wc["A2"].value) // 85 + 1)
        for sn in ("Dao dap cong", "Dao dap ho ga", "Moi noi-goi cong", "Dao dap nen duong"):
            if sn == "Dao dap nen duong" and not names: continue
            wb[sn]["A2"].alignment = Alignment("center", "center", wrap_text=True); wb[sn].row_dimensions[2].height = cao

    # --- 5a) In ấn: số lớn ở dòng TỔNG tự thu chữ cho vừa ô (không nới cột, tránh tràn trang); sheet Tong hop thu gọn cho vừa khổ dọc ---
    for sn in ("Dao dap cong", "Moi noi-goi cong", "Dao dap ho ga", "Dao dap nen duong"):
        w = wb[sn]; rt = find_tong(w)
        if rt:
            for cell in w[rt]:
                if cell.column > 1 and cell.value is not None:
                    cell.alignment = Alignment("center", "center", shrink_to_fit=True)
    th = wb["Tong hop"]
    th.column_dimensions["A"].width = 28.7; th.column_dimensions["D"].width = 30.7
    for r in range(4, th.max_row + 1):
        for c in range(1, 5):
            al = copy.copy(th.cell(r, c).alignment); th.cell(r, c).alignment = Alignment(al.horizontal, al.vertical or "center", wrap_text=True)

    # --- 5) Viền ngoài cùng mọi bảng = nét đậm (medium), giữ nguyên viền trong ---
    for sn in ("Dao dap cong", "Moi noi-goi cong", "Dao dap ho ga", "Dao dap nen duong"):
        if sn in wb.sheetnames: _vien_ngoai_dam(wb[sn], med)

    # --- 6) Dàn trang: cột (và dòng) tự giãn cho bảng lấp đầy trang in, ít hay nhiều hạng mục đều cân (xem dan_trang.py) ---
    dt = _load("dtr", "dan_trang.py")
    dt.dan_trang(wb)
    dt.ho_ga(wb["Dao dap ho ga"])

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    try:
        wb.save(OUT); print("XONG. File tong hop:", OUT)
    except PermissionError:
        print("!! Khong ghi duoc file ket qua. Neu OUT la ten file: dong file trong Excel roi chay lai. OUT phai la DUONG DAN FILE .xlsx, khong phai thu muc.")


def _sua_tong_hop(wb, names, BOX, TN):
    ws = wb["Tong hop"]
    # (a) Cống dọc D400, D600: mẫu cũ tra theo cột B (tên giếng) nên luôn ra 0 -> tra theo cột H (đường kính)
    for r in range(1, ws.max_row + 1):
        a = str(ws.cell(r, 1).value or "")
        for dk in (400, 600):
            if a == "Cong doc D%d" % dk:
                ws.cell(r, 3).value = f"=SUMIF('Dao dap cong'!H6:H1000,{dk},'Dao dap cong'!D6:D1000)"
    # (b) Khối giao thông: ghi đúng tên công tác của công trình này (mẫu ghi cứng 9 công tác của Nhị Bình)
    if not names: return
    r0 = None
    for r in range(1, ws.max_row + 1):
        if str(ws.cell(r, 1).value or "").startswith("KHỐI LƯỢNG GIAO THÔNG"): r0 = r; break
    if r0 is None: print("!! Khong thay khoi KHOI LUONG GIAO THONG trong sheet Tong hop"); return
    first = r0 + 2                       # dòng đầu của bảng (sau dòng tiêu đề cột)
    old = 0
    while ws.cell(first + old, 1).value: old += 1
    mau_dong = [copy.copy(ws.cell(first, c)._style) for c in (1, 2, 3, 4)]
    for k in range(max(old, len(names))):
        r = first + k
        if k < len(names):
            ws.cell(r, 1).value = names[k]; ws.cell(r, 2).value = "m3"
            ws.cell(r, 3).value = ('=INDEX(\'Dao dap nen duong\'!$A:$AZ,MATCH("TỔNG",\'Dao dap nen duong\'!$A:$A,0),'
                                   f'MATCH("{names[k]}",\'Dao dap nen duong\'!$5:$5,0)+1)')
            for c in (1, 2, 3, 4): ws.cell(r, c)._style = copy.copy(mau_dong[c - 1])
        else:   # dòng thừa của mẫu cũ: xóa chữ và viền
            for c in range(1, 5):
                ws.cell(r, c).value = None; ws.cell(r, c).border = Border()


def _boc_giao_thong(wb, ds_csv, med, thin, TN, DAM):
    ds = []
    for ten, f in ds_csv:
        ten_csv, n, cocs = _doc_csv(f); ds.append((ten, f, ten_csv, n, cocs))
    nct = ds[0][3]
    for ten, f, ten_csv, n, cocs in ds:
        if n != nct: sys.exit("!! Cac file CSV giao thong co SO CONG TAC khac nhau (%s: %d, %s: %d). Moi tuyen phai cung cot." % (ds[0][0], nct, ten, n))
    names = [CONGTAC_GIAOTHONG[i] if i < len(CONGTAC_GIAOTHONG) else (ds[0][2][i] or "Công tác %d" % (i + 1)) for i in range(nct)]
    if len(CONGTAC_GIAOTHONG) != nct:
        print("!! CONGTAC_GIAOTHONG co %d ten nhung CSV co %d cong tac." % (len(CONGTAC_GIAOTHONG), nct))
    for ten, f, ten_csv, n, cocs in ds:           # ghép cột theo TÊN công tác (mỗi CSV có thể xếp cột khác thứ tự)
        co = [_chuan(s) for s in ten_csv]
        thieu = [nm for nm in names if _chuan(nm) not in co]
        if thieu or len(set(co)) != len(co):
            sys.exit("!! CSV tuyen %s khong khop ten cong tac.\n   Thieu: %s\n   CSV dang co: %s\n=> Sua CONGTAC_GIAOTHONG hoac xuat lai CSV." % (ten or f, thieu, ten_csv))
        perm = [co.index(_chuan(nm)) for nm in names]
        if perm != list(range(nct)):
            for c in cocs: c[1] = [c[1][k] for k in perm]
            print("   Tuyen %s: CSV xep cot khac thu tu CONGTAC_GIAOTHONG -> da tu sap lai theo ten cong tac." % ten)
    nhieu = len(ds) > 1
    ncol = 3 + 2 * nct

    SHN = "Dao dap nen duong"
    idx = wb.sheetnames.index(SHN); wb.remove(wb[SHN]); ws = wb.create_sheet(SHN, idx)
    T20 = Font(name="Times New Roman", size=20, bold=True); T14 = Font(name="Times New Roman", size=14, bold=True)
    T13 = Font(name="Times New Roman", size=13, bold=True); IT = Font(name="Times New Roman", size=10, italic=True)
    xam = PatternFill("solid", fgColor="DDEBF7"); xanh = PatternFill("solid", fgColor="E2EFDA")
    vang = PatternFill("solid", fgColor="FFF2CC"); C = Alignment("center", "center", wrap_text=True)
    ws.page_setup.orientation = "landscape"; ws.page_setup.paperSize = 9; ws.print_title_rows = "5:6"
    ws.cell(1, 1, "BẢNG TÍNH KHỐI LƯỢNG ĐÀO ĐẮP NỀN ĐƯỜNG").font = T20; ws.cell(1, 1).alignment = C
    ws.cell(2, 1, "CÔNG TRÌNH: ......").font = T14; ws.cell(2, 1).alignment = C
    ws.cell(3, 1, "ĐỊA ĐIỂM: ......").font = T13; ws.cell(3, 1).alignment = C
    H1, H2 = 5, 6
    for i, h in enumerate(["STT", "Tên cọc", "Khoảng cách lẻ (m)"], 1):
        cell = ws.cell(H1, i, h); cell.font = DAM; cell.alignment = C; cell.fill = xam; ws.cell(H2, i).fill = xam
    c = 4
    for nm in names:
        cell = ws.cell(H1, c, nm); cell.font = DAM; cell.alignment = C; cell.fill = xam; ws.cell(H1, c + 1).fill = xam
        ws.cell(H2, c, "Diện tích (m²)").font = DAM; ws.cell(H2, c).alignment = C; ws.cell(H2, c).fill = xanh
        ws.cell(H2, c + 1, "Khối lượng (m³)").font = DAM; ws.cell(H2, c + 1).alignment = C; ws.cell(H2, c + 1).fill = xam
        c += 2

    r = 7; kind = {}          # kind[dòng] = "tieude" | "coc" | "cong" | "tong"
    cong_rows = []; n_coc = 0
    for ten, f, ten_csv, n, cocs in ds:
        if nhieu:
            ws.cell(r, 1, "TUYẾN " + ten); kind[r] = "tieude"; r += 1
        r_dau = r
        for i, (tenc, dt, kc) in enumerate(cocs):
            ws.cell(r, 1, i + 1); ws.cell(r, 2, tenc); ws.cell(r, 3, (0 if i == 0 else cocs[i - 1][2]))
            ws.cell(r, 3).number_format = "0.00"
            cc = 4
            for di in range(nct):
                ws.cell(r, cc, round(dt[di], 2)); ws.cell(r, cc).number_format = "0.00"; ws.cell(r, cc).fill = vang
                X = get_column_letter(cc)
                ws.cell(r, cc + 1).value = 0 if i == 0 else f"=({X}{r}+{X}{r-1})/2*C{r}"
                ws.cell(r, cc + 1).number_format = "0.000"; cc += 2
            kind[r] = "coc"; r += 1; n_coc += 1
        r_cuoi = r - 1
        if nhieu:
            ws.cell(r, 1, "Cộng tuyến " + ten); cc = 4
            for di in range(nct):
                kl = get_column_letter(cc + 1)
                ws.cell(r, cc + 1).value = f"=SUM({kl}{r_dau}:{kl}{r_cuoi})"; ws.cell(r, cc + 1).number_format = "0.000"; cc += 2
            kind[r] = "cong"; cong_rows.append(r); r += 1
    tong = r; kind[tong] = "tong"
    ws.cell(tong, 1, "TỔNG"); cc = 4
    for di in range(nct):
        ws.cell(tong, cc).number_format = "0.00"; kl = get_column_letter(cc + 1)
        if nhieu: ws.cell(tong, cc + 1).value = "=" + "+".join(f"{kl}{x}" for x in cong_rows)
        else: ws.cell(tong, cc + 1).value = f"=SUM({kl}7:{kl}{tong-1})"
        ws.cell(tong, cc + 1).number_format = "0.000"; cc += 2

    for rr in range(H1, tong + 1):
        k = kind.get(rr)
        for cc in range(1, ncol + 1):
            cell = ws.cell(rr, cc)
            cell.border = Border(left=med if cc == 1 else thin, right=med if cc == ncol else thin,
                                 top=med if rr == H1 else thin, bottom=med if rr == tong else thin)
            cell.font = DAM if (rr in (H1, H2) or k in ("tieude", "cong", "tong") or cc == 2) else TN
            cell.alignment = Alignment("left", "center") if k == "tieude" else C
            if k == "tieude": cell.fill = xam
            if k == "cong": cell.fill = xanh
    for r_ in (1, 2, 3): ws.merge_cells(start_row=r_, start_column=1, end_row=r_, end_column=ncol)
    for i in (1, 2, 3): ws.merge_cells(start_row=H1, start_column=i, end_row=H2, end_column=i)
    c = 4
    for _ in names: ws.merge_cells(start_row=H1, start_column=c, end_row=H1, end_column=c + 1); c += 2
    for rr, k in kind.items():
        if k == "tieude": ws.merge_cells(start_row=rr, start_column=1, end_row=rr, end_column=ncol)
        if k in ("cong", "tong"): ws.merge_cells(start_row=rr, start_column=1, end_row=rr, end_column=3)
    ws.cell(4, 1, "Phương pháp mặt cắt: KL = (DT mặt cắt này + DT mặt cắt trước)/2 × khoảng cách lẻ. Số liệu từ bảng khối lượng anddesign.").font = IT
    ws.column_dimensions["A"].width = 5.140625; ws.column_dimensions["B"].width = 6.7109375; ws.column_dimensions["C"].width = 7.5
    cc = 4
    for di in range(nct):
        ws.column_dimensions[get_column_letter(cc)].width = 6.42578125
        ws.column_dimensions[get_column_letter(cc + 1)].width = 8.7109375; cc += 2
    ws.row_dimensions[1].height = 35.1; ws.row_dimensions[2].height = 24.95; ws.row_dimensions[3].height = 24.95
    ws.row_dimensions[4].height = 15.75; ws.row_dimensions[5].height = 35.1; ws.row_dimensions[6].height = 53.25
    for rr in range(7, tong + 1): ws.row_dimensions[rr].height = 24.95
    ws.page_margins = PageMargins(left=0.492126, right=0.2, top=0.5, bottom=0.65)
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    # chot canh phai cho o tieu de gop cuoi cung (o gop hay bi bo sot)
    for rr in (5, 6):
        cc = ws.cell(rr, ncol); b = cc.border
        cc.border = Border(left=b.left, right=med, top=med if rr == 5 else b.top, bottom=b.bottom)
    print("   Giao thong: so cong tac", nct, "| so tuyen", len(ds), "| so coc", n_coc,
          "(" + ", ".join("%s: %d" % (d[0] or "-", len(d[4])) for d in ds) + ")")
    hang_tuyen = {ds[i][0]: (cong_rows[i] if nhieu else tong) for i in range(len(ds))}
    return names, hang_tuyen


def _vien_ngoai_dam(w, med):
    rmin = rmax = cmin = cmax = None
    for row in w.iter_rows():
        for cell in row:
            b = cell.border
            if b and any(s and s.style for s in (b.left, b.right, b.top, b.bottom)):
                r, c = cell.row, cell.column
                rmin = r if rmin is None else min(rmin, r); rmax = r if rmax is None else max(rmax, r)
                cmin = c if cmin is None else min(cmin, c); cmax = c if cmax is None else max(cmax, c)
    if rmin is None: return
    for r in range(rmin, rmax+1):
        for c in range(cmin, cmax+1):
            if not (r in (rmin, rmax) or c in (cmin, cmax)): continue
            cell = w.cell(r, c); b = cell.border
            try:
                cell.border = Border(left=med if c == cmin else b.left, right=med if c == cmax else b.right,
                                     top=med if r == rmin else b.top, bottom=med if r == rmax else b.bottom)
            except Exception: pass


if __name__ == "__main__":
    main()
