# CLAUDE.md – Dự án AI_Cad_K1

Thông tin về anh Tuyên, cách trả lời, nguyên tắc chung, định mức, văn bản pháp lý và biện pháp thi công nằm trong **CLAUDE.md global** (`C:\Users\Desktop\.claude\CLAUDE.md`), áp dụng cho mọi dự án. File này chỉ ghi phần riêng của dự án `AI_Cad_K1`.

## Mục đích thư mục này

Dùng AI để hỗ trợ công việc xây dựng hằng ngày:

1. **Tự động hóa AutoCAD:** viết AutoLISP và Python để vẽ, sửa, thống kê bản vẽ
2. **Bóc khối lượng:** đọc bản vẽ DWG/DXF để bóc tách khối lượng và vật tư
3. **Dự toán, tổng mức đầu tư:** lập dự toán, tổng mức, bảng so sánh giá thầu vật tư
4. **Biện pháp thi công:** soạn thuyết minh và hỗ trợ bản vẽ biện pháp thi công
5. **Thẩm tra:** thẩm tra hồ sơ thiết kế bản vẽ thi công và dự toán

## Skill theo từng lĩnh vực

Quy tắc chi tiết của từng lĩnh vực nằm trong các skill ở thư mục `.claude/skills/`. Claude tự mở skill khi việc khớp lĩnh vực; anh cũng có thể gọi thẳng bằng `/tên-skill`.

| Skill | Dùng cho |
|---|---|
| `/gn-banvecad-isocty` | Vẽ, sửa, kiểm tra bản vẽ thi công trên AutoCAD theo template ISO_CTY.dwt; viết LISP/Python cho AutoCAD; vẽ trực tiếp qua MCP `autocad`; khung tên, Layout, layer, style, in PDF |
| `/gn-dutoan` | Bóc khối lượng, lập dự toán, tổng mức đầu tư, bảng khối lượng mời thầu, so sánh giá vật tư, xuất Excel |
| `/tham-tra` | Thẩm tra thiết kế và dự toán: ý kiến TK/DT mức A/B/C, báo cáo kết quả thẩm tra theo mẫu công ty |

Khi thêm lĩnh vực mới: tạo skill mới trong `.claude/skills/`, rồi thêm một dòng vào bảng này. Không viết thêm quy tắc chi tiết vào CLAUDE.md.

Thư mục `.claude/skills/` còn 8 skill `vn-*` (nhà phố, thư viện vncad, từ repo bên ngoài, không theo dõi bằng Git). Chúng **không thuộc** quy trình công trình nhà xưởng, hạ tầng, giao thông của công ty; chỉ dùng khi anh yêu cầu làm hồ sơ nhà phố.

## Đội agent

Các agent ở `.claude/agents/`, mỗi agent theo một skill ở trên. Agent điều phối `tiep-nhan-yeu-cau` chia việc; kết quả bàn giao ghi trong `handoff/` (quy ước số thứ tự và vị trí nằm trong file agent đó).

| Agent | Việc | Skill |
|---|---|---|
| `tiep-nhan-yeu-cau` | Làm rõ yêu cầu, chia việc, tổng hợp | |
| `ky-su-ban-ve-cad` | Vẽ, sửa, thống kê bản vẽ; LISP, Python | `gn-banvecad-isocty` |
| `ky-su-boc-khoi-luong` | Bóc khối lượng từ bản vẽ | `gn-dutoan` |
| `chuyen-vien-du-toan` | Dự toán, tổng mức, so sánh giá | `gn-dutoan` |
| `ky-su-bien-phap-thi-cong` | Thuyết minh biện pháp thi công | |
| `chuyen-vien-tham-tra` | Thẩm tra thiết kế, dự toán | `tham-tra` |
| `kiem-tra-khoi-luong` | Soát số học, khối lượng Excel (chỉ đọc) | `gn-dutoan` |
| `ky-su-kiem-tra` | Soát cả bộ hồ sơ trước khi giao (chỉ đọc) | |

## Tổ chức thư mục

```
AI_Cad_K1/
├── CLAUDE.md          ← file này (chỉ phần riêng của dự án)
├── .claude/agents/    ← đội agent (mỗi file một agent)
├── .claude/skills/    ← quy tắc chi tiết theo lĩnh vực
│   ├── gn-banvecad-isocty/      SKILL.md + template-ISO_CTY.md (bảng layer, style, khung tên, Layout) + mcp-autocad.md (vẽ qua MCP)
│   ├── gn-dutoan/               SKILL.md + mau-hang-muc-chung.md + 3 file mẫu theo lĩnh vực + mau-tong-hop.md + mau-thuyet-minh.md + boc-tu-trac-doc.md (bóc thoát nước) + quy-trinh-f1.md + khai-bao-du-an.md
│   └── tham-tra/                SKILL.md + mau-bao-cao.md (bố cục mẫu báo cáo, căn cứ pháp lý)
├── template/          ← mẫu công ty, chỉ đọc, không sửa
│   ├── ban-ve/        ← ISO_CTY.dwt (template bản vẽ)
│   ├── du-toan/       ← mẫu dự toán Excel: dan-dung-cong-nghiep/, ha-tang-ky-thuat/, giao-thong/, thoat-nuoc-giao-thong/, tong-hop/
│   ├── Chu-dau-tu/    ← văn bản, hợp đồng mẫu của chủ đầu tư (tham khảo, chỉ đọc)
│   └── tham-tra/      ← Bia tham tra.docx + Bao cao tham tra.docx (mẫu báo cáo thẩm tra)
├── lisp/              ← các file AutoLISP (.lsp)
├── python/            ← các file Python (.py), HUONG-DAN-boc-ham-ga.md, chay-du-toan.bat
├── chay-boc-*.bat     ← 4 file chạy nhanh bộ bóc khối lượng thoát nước (hầm ga, cống + mối nối, tổng hợp 1 tuyến, tổng hợp nhiều tuyến)
├── ban-ve/            ← bản vẽ đầu vào (DWG/DXF), chỉ đọc, không sửa
├── ket-qua/           ← file Excel, Word xuất ra
├── tham-tra/          ← mỗi dự án thẩm tra 1 thư mục con: dau-vao/ (hồ sơ nhận, chỉ đọc) và ket-qua/
├── tai-lieu/          ← định mức, đơn giá, tiêu chuẩn tham khảo
├── _backup/           ← bản cũ trước khi sửa (cũng có _backup/ cạnh từng file đã sửa)
└── _luu-tru/          ← bản sao lưu cũ thời kỳ đầu (đã được thay bằng _backup/ và Git; giữ nguyên, không xóa)
```
