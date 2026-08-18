# Cách push lên GitHub (chạy trên máy Mac của bạn)

Repo đã được `git init` + commit sẵn. Còn đúng **3 lệnh** để đưa lên GitHub.

## Bước 1 — Kiểm tra (repo đã sẵn sàng)

```bash
cd ~/Downloads/research_new_material/AlHfNbTaTiZr_UVNS_MD
git status          # -> nothing to commit, working tree clean
git log --oneline   # -> 2 commit
```

## Bước 2 — Tạo repo rỗng trên GitHub

Vào <https://github.com/new>, đặt tên **`AlHfNbTaTiZr`**, để **Public** hoặc **Private** tùy ý.

⚠️ **KHÔNG** tích "Add a README file", "Add .gitignore", hay "Choose a license" — repo phải rỗng hoàn toàn, nếu không sẽ bị xung đột khi push.

## Bước 3 — Push

Remote đã được cấu hình sẵn, chỉ cần:

```bash
git push -u origin main
```

Nếu GitHub hỏi mật khẩu: từ 2021 GitHub **không nhận mật khẩu tài khoản** nữa. Chọn một trong hai cách:

**Cách A — Personal Access Token (nhanh nhất)**

1. Vào <https://github.com/settings/tokens> → *Generate new token (classic)*
2. Tích quyền **`repo`**, đặt hạn dùng, bấm Generate
3. Copy token. Khi git hỏi:
   - `Username:` → `redeem123`
   - `Password:` → **dán token** (không phải mật khẩu tài khoản)

Lưu token vào Keychain để khỏi nhập lại:
```bash
git config --global credential.helper osxkeychain
```

**Cách B — SSH (gọn hơn về lâu dài)**

```bash
ssh-keygen -t ed25519 -C "viettanhngo@gmail.com"     # Enter hết
pbcopy < ~/.ssh/id_ed25519.pub                        # đã copy vào clipboard
```
Dán vào <https://github.com/settings/keys> → *New SSH key*. Rồi:
```bash
git remote set-url origin git@github.com:redeem123/AlHfNbTaTiZr.git
git push -u origin main
```

---

## Kiểm tra sau khi push

```bash
git log --oneline           # 2 commit
git ls-files | wc -l        # 33
du -sh .git                 # ~4M
```

Trên GitHub phải thấy **33 file**, dung lượng repo **~4 MB**. Nếu thấy con số hàng GB nghĩa là `.gitignore` không ăn — dừng lại và kiểm tra `git ls-files | grep outputs` (phải trống).

---

## Sau đó, trên máy Windows

```bash
# trong Ubuntu (WSL2), KHÔNG phải PowerShell
mkdir -p ~/research && cd ~/research
git clone https://github.com/redeem123/AlHfNbTaTiZr.git
cd AlHfNbTaTiZr
```

Rồi làm theo [`docs/INSTALL_WINDOWS_WSL2.md`](docs/INSTALL_WINDOWS_WSL2.md) từ Bước 0.

---

## Những gì KHÔNG lên GitHub

| Nội dung | Dung lượng | Lý do |
|---|---|---|
| `outputs/` (dump, restart, log 304 MB) | ~7,9 GB | Kết quả chạy được, và vốn đã sinh từ input **có lỗi** |
| `simulation/*.lmp` | 7,7 MB | Tái tạo bằng `python simulation/build_structure.py --a0 <validated>` (seed 42) |
| `archive/latex_aux/` | ~60 KB | Rác biên dịch LaTeX |

Dữ liệu tham chiếu đã được nén lại và **có** trong repo tại `reference/` (156 KB) để so sánh trước/sau khi sửa. Bản gốc `outputs/` vẫn nằm nguyên trên máy Mac của bạn — không có gì bị xóa.
