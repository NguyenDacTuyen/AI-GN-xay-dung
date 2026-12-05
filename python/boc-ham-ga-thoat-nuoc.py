# -*- coding: utf-8 -*-
"""
BÓC KHỐI LƯỢNG ĐÀO ĐẮP HẦM GA (GIẾNG THU) TỪ BẢN VẼ TRẮC DỌC THOÁT NƯỚC
- Đọc số liệu ĐỘNG từ file DXF (bao nhiêu giếng cũng được).
- Lấy file Excel MẪU làm nền -> giữ nguyên 100% định dạng (in ngang, lề, hàng, cột, số lẻ...).
- Chỉ thêm/bớt số hàng cho khớp số giếng của công trình, rồi điền số liệu + công thức.

Cần cài sẵn: Python + thư viện ezdxf, openpyxl  (cài 1 lần: pip install ezdxf openpyxl)

CÁCH DÙNG: sửa 3 đường dẫn trong phần CẤU HÌNH bên dưới rồi chạy
(hoặc nhấp đúp file chay-boc-ham-ga.bat).
"""
import ezdxf, openpyxl, copy, os, re, sys
from openpyxl.utils import get_column_letter

# ================== CẤU HÌNH (anh sửa ở đây) ==================
DXF = r"F:/demo/Acad_BD_TD_TN Nhi Binh 5.dxf"   # bản vẽ trắc dọc thoát nước của công trình
MAU = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "template", "du-toan", "thoat-nuoc-giao-thong", "mau-boc-khoi-luong-tong-hop.xlsx")  # file mẫu chuẩn trong template (không sửa file này)
OUT = r"D:/SOFTWARE/15. AI/15.4 Claude/15.4.1 Lop hoc Cesslobal/02. AI_Xay Dung/AI_Cad_K1/ket-qua/KL-dao-dap-ham-ga_CONGTRINHMOI.xlsx"

# Tên LAYER trong bản vẽ (nếu công trình mới đặt tên layer khác thì sửa đúng tên ở đây):
LAYER_CAODO_TU_NHIEN = "TP33_TD_Caodotunhien"        # cao độ mặt đất tự nhiên
LAYER_DAY_CONG       = "TP115_TD_Caodo_daycong_TR"   # cao độ đáy (lòng trong) cống
LAYER_NAP_GIENG      = "TP45_TD_Caodo_dinhGiengthu"  # cao độ đỉnh/nắp giếng (mỗi giếng 1 giá trị)
LAYER_DAY_GIENG      = "TP46_TD_Caodo_daygienhthu"   # cao độ đáy hố ga/giếng
LAYER_DUONGKINH      = "TP118_TD_Khoangcachgiengthu" # chứa text đường kính %%cNNN
# Hai "móc" dành cho chương trình tổng hợp (nhiều tuyến trong 1 bản vẽ). Chạy riêng thì để None:
TEN_GIENG = None   # hàm: vị trí X của giếng -> tên hầm ga. None = đặt HG01, HG02...
LOC_GIENG = None   # hàm: vị trí X của giếng -> True nếu TÍNH hầm ga này. None = tính tất cả
# ============================================================

NCOL=24; HROW=5; DSTART=6; BASE_N=30; TS="'Thong so'"

NGUON = None   # (chương trình nhiều tuyến) danh sách nguồn dict(dxf=, off=, xtu=, xden=). None = đọc 1 file DXF như thường
_CACHE = {}

def _mo(dxf):
    if dxf not in _CACHE: _CACHE[dxf] = ezdxf.readfile(dxf)
    return _CACHE[dxf]

def _texts(dxf, layer):
    """Chữ (TEXT) của 1 layer: [(x, nội dung)]. Nhiều nguồn: lọc theo khoảng X (xtu, xden) và cộng 'off' vào X để các tuyến không lẫn nhau."""
    r = []
    for g in (NGUON or [dict(dxf=dxf)]):
        for e in _mo(g["dxf"]).modelspace():
            if e.dxftype() == "TEXT" and e.dxf.layer == layer:   # xét loại TEXT trước: đối tượng Civil 3D (DBALIGNMENT...) không có layer
                x = e.dxf.insert.x
                if g.get("xtu") is not None and x < g["xtu"]: continue
                if g.get("xden") is not None and x > g["xden"]: continue
                r.append((x + g.get("off", 0.0), e.dxf.text.strip()))
    return r

def doc_ban_ve(dxf):
    for g in (NGUON or [dict(dxf=dxf)]):
        have=[l.dxf.name for l in _mo(g["dxf"]).layers]
        for lay in (LAYER_CAODO_TU_NHIEN,LAYER_DAY_CONG,LAYER_NAP_GIENG,LAYER_DAY_GIENG,LAYER_DUONGKINH):
            if lay not in have:
                print("!! Khong tim thay layer:",lay)
                print("   Cac layer co trong ban ve (loc 'gieng/cong/caodo'):")
                for l in sorted(have):
                    if any(k in l.lower() for k in ("ieng","cong","caodo","day")): print("    -",l)
                sys.exit("=> Sua lai ten layer trong phan CAU HINH roi chay lai.")
    def nums(l):
        r=[]
        for x,tx in _texts(dxf,l):
            try: r.append((x,float(tx.replace(",","."))))
            except: pass
        return r
    dia=[]
    for x,tx in _texts(dxf,LAYER_DUONGKINH):
        m=re.match(r'%%[cC](\d+)',tx)
        if m: dia.append((x,int(m.group(1))))
    def nr(x,a):
        b=None;bd=1e18
        for xx,v in a:
            if abs(x-xx)<bd: bd=abs(x-xx);b=v
        return b
    md=nums(LAYER_CAODO_TU_NHIEN);dc=nums(LAYER_DAY_CONG);dg=nums(LAYER_DAY_GIENG)
    nap=sorted(nums(LAYER_NAP_GIENG))
    return [dict(x=x,O=(nr(x,dia) if nr(x,dia) in (400,600,800) else 600),
                 nap=h,tn=nr(x,md),dayHG=nr(x,dg),daycong=nr(x,dc)) for x,h in nap]

# Tiêu đề các cột từ S trở đi (cột Q, R giữ tiêu đề của file mẫu)
TIEU_DE = {19: "V hố ga chiếm chỗ (m³)", 20: "Đắp cát phui hố ga (m³)", 21: "Cát đệm hố ga (m³)", 22: "BT bản đáy HG M200 (m³)", 23: "VK bản đáy HG (m²)", 24: "DT cừ tràm đáy HG (m²)"}

def _cot_cuoi(ws,r):
    """Cột Q..X của 1 dòng hầm ga."""
    ct = {17: f"=4*I{r}*{TS}!$B$14",                                   # VK lót (m2)
          18: f"=I{r}^2*{TS}!$B$14",                                    # BT lót M150 (m3)
          19: f"=I{r}^2*({TS}!$B$13+{TS}!$B$14)+(H{r}+2*{TS}!$B$12)^2*MAX(0,MIN(D{r},E{r})-F{r}+{TS}!$B$18)",  # chiếm chỗ: cát đệm + BT lót + khối hố ga dưới mặt đất
          20: f"=L{r}-S{r}",                                            # đắp trả = đào - chiếm chỗ
          21: f"=I{r}^2*{TS}!$B$13",                                    # cát đệm hố ga: cạnh bằng bê tông lót (m3)
          22: f"=(H{r}+2*{TS}!$B$12)^2*{TS}!$B$18",                     # BT bản đáy: cạnh ngoài thân hố ga (m3)
          23: f"=4*(H{r}+2*{TS}!$B$12)*{TS}!$B$18",                      # VK bản đáy: chu vi cạnh ngoài thân hố ga x chiều dày bản đáy (m2)
          24: f"=J{r}^2"}                                               # DT cừ tràm (m2)
    for c,v in ct.items(): ws.cell(r,c).value=v

def _dinh_dang_cot_moi(ws,tong):
    """Kẻ khung, font, tiêu đề cho cột Q..X theo kiểu cột P; nới ô gộp tên bảng ra đến cột cuối."""
    for r in range(HROW,tong+1):
        for c in range(17,NCOL+1):
            s=ws.cell(r,16); d=ws.cell(r,c); tieu=ws.cell(HROW,c).value
            d.font=copy.copy(s.font);d.fill=copy.copy(s.fill);d.border=copy.copy(s.border);d.alignment=copy.copy(s.alignment)
            d.number_format = s.number_format if r in (HROW,tong) else "0.000"
            if r==HROW: d.value=TIEU_DE.get(c,tieu)
    for m in [m for m in list(ws.merged_cells.ranges) if m.max_row<HROW and m.min_col==1]:
        r=m.min_row; ws.unmerge_cells(str(m)); ws.merge_cells(start_row=r,start_column=1,end_row=r,end_column=NCOL)

def _sua_tong_hop_ham_ga(wb):
    """Sheet Tong hop: thêm các dòng chiếm chỗ, đắp trả, cát đệm, bản đáy hố ga; thêm dòng VK bản đáy; trỏ dòng cừ tràm sang cột X."""
    if "Tong hop" not in wb.sheetnames: return
    ws=wb["Tong hop"]
    hang=next((r for r in range(1,ws.max_row+1) if ws.cell(r,1).value=="Dao ham ga"),None)
    if hang is None or ws.cell(hang+1,1).value=="V ham ga chiem cho": return
    them=(("V ham ga chiem cho","m3","S","Cát đệm + BT lót + khối hố ga dưới mặt đất"),
          ("Dap cat phui ham ga","m3","T","V đào - V chiếm chỗ"),
          ("Cat dem ham ga","m3","U","Cạnh BT lót × chiều dày cát đệm (B13)"),
          ("BT ban day ham ga M200","m3","V","Cạnh ngoài thân HG × chiều dày bản đáy (B18)"),
          ("VK ban day ham ga","m2","W","Chu vi ngoài thân HG × chiều dày bản đáy (B18)"))
    ws.move_range(f"A{hang+1}:D{ws.max_row}",rows=len(them))    # công thức chỉ trỏ sang sheet khác nên giữ nguyên chữ công thức
    for k,(ten,dvt,cot,ghi) in enumerate(them):
        r=hang+1+k
        for c in range(1,5): ws.cell(r,c)._style=copy.copy(ws.cell(hang,c)._style)
        ws.cell(r,1).value=ten; ws.cell(r,2).value=dvt; ws.cell(r,4).value=ghi
        ws.cell(r,3).value=f"=INDEX('Dao dap ho ga'!{cot}:{cot},MATCH(\"TỔNG\",'Dao dap ho ga'!A:A,0))"
    for r in range(1,ws.max_row+1):
        if ws.cell(r,1).value=="Cu tram gia co":
            ws.cell(r,3).value=f"=INDEX('Dao dap ho ga'!X:X,MATCH(\"TỔNG\",'Dao dap ho ga'!A:A,0))*{TS}!$B$16"
            ws.cell(r,4).value="DT cừ tràm đáy HG (cột X) × mật độ cừ (B16)"

def _dt():
    import importlib.util
    s=importlib.util.spec_from_file_location("dtr",os.path.join(os.path.dirname(os.path.abspath(__file__)),"dan_trang.py"))
    m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

def main():
    gieng=doc_ban_ve(DXF)
    if LOC_GIENG: gieng=[g for g in gieng if LOC_GIENG(g["x"])]
    N=len(gieng)
    wb=openpyxl.load_workbook(MAU); ws=wb["Dao dap ho ga"]
    # them/bot hang cho khop N (giu dinh dang mau)
    extra=N-BASE_N; old_tong=DSTART+BASE_N
    def copy_row_style(src,dst):
        ws.row_dimensions[dst].height=ws.row_dimensions[src].height
        for c in range(1,NCOL+1):
            s=ws.cell(src,c);d=ws.cell(dst,c)
            d.font=copy.copy(s.font);d.fill=copy.copy(s.fill);d.border=copy.copy(s.border)
            d.alignment=copy.copy(s.alignment);d.number_format=s.number_format
    # openpyxl không tự dời ô gộp khi chèn/xóa hàng: nhớ các ô gộp từ dòng TỔNG trở xuống rồi dời theo
    # (không dời thì ô gộp cũ đè lên dòng số liệu và làm MẤT số khi công trình nhiều giếng hơn mẫu)
    gop=[m for m in list(ws.merged_cells.ranges) if m.min_row>=old_tong] if extra else []
    for m in gop: ws.merged_cells.ranges.remove(m)
    if extra>0:
        ws.insert_rows(old_tong,extra)
        for rr in range(old_tong,old_tong+extra): copy_row_style(DSTART,rr)
    elif extra<0:
        ws.delete_rows(DSTART+N,-extra)
    for m in gop: m.shift(0,extra); ws.merged_cells.ranges.add(m)
    tong=DSTART+N
    for i,g in enumerate(gieng):
        r=DSTART+i
        ws.cell(r,1).value=i+1; ws.cell(r,2).value=(TEN_GIENG(g["x"]) if TEN_GIENG else "HG%02d"%(i+1)); ws.cell(r,3).value=g["O"]
        ws.cell(r,4).value=round(g["nap"],2)
        ws.cell(r,5).value=round(g["tn"],2) if g["tn"] is not None else None
        ws.cell(r,6).value=round(g["dayHG"],2) if g["dayHG"] is not None else None
        ws.cell(r,7).value=round(g["daycong"],2) if g["daycong"] is not None else None
        ws.cell(r,8).value=f"=IF(C{r}=600,{TS}!$B$11,{TS}!$B$10)"
        ws.cell(r,9).value=f"=H{r}+2*{TS}!$B$12+2*{TS}!$B$19"
        ws.cell(r,10).value=f"=I{r}+2*{TS}!$B$3"
        ws.cell(r,11).value=f"=E{r}-F{r}+{TS}!$B$18+{TS}!$B$14+{TS}!$B$13"
        ws.cell(r,12).value=f"=J{r}^2*K{r}"
        ws.cell(r,13).value=f"={TS}!$B$15*(D{r}-F{r})"
        ws.cell(r,14).value=f"=(D{r}-F{r})/{TS}!$B$20*{TS}!$B$21*{TS}!$B$22"
        ws.cell(r,15).value=f"=(4*H{r}+4*(H{r}+2*{TS}!$B$12))*(D{r}-F{r})"
        ws.cell(r,16).value=f"=((H{r}+2*{TS}!$B$12)^2-H{r}^2)*(D{r}-F{r})"
        _cot_cuoi(ws,r)
    ws.cell(tong,1).value="TỔNG"
    for c in range(12,NCOL+1):
        cl=get_column_letter(c); ws.cell(tong,c).value=f"=SUM({cl}{DSTART}:{cl}{tong-1})"
    _dinh_dang_cot_moi(ws,tong)
    _sua_tong_hop_ham_ga(wb)
    _dt().ho_ga(ws)                             # dàn bề rộng cột cho khớp trang in ngang
    os.makedirs(os.path.dirname(OUT),exist_ok=True)
    try:
        wb.save(OUT); print("XONG. So gieng =",N,"| File:",OUT)
    except PermissionError:
        print("!! File dang mo trong Excel. Dong file roi chay lai, hoac doi ten OUT.")

if __name__=="__main__":
    main()
