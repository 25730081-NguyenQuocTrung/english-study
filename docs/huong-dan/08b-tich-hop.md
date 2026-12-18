# Phần 08b: Tích hợp các phần 05–08

**Mục tiêu:** gộp 4 nhánh làm song song vào `main`, dọn bộ khung tạm của phần 04b, rồi kiểm tra các luồng đi **xuyên qua nhiều phần**, những luồng mà từng nhánh riêng không thử được.

> **Người làm:** 1 người gộp; cả nhóm nên ngồi cùng ở bước 4 để mỗi người kiểm tra phần mình trong app hoàn chỉnh.
> **Điều kiện:** cả 4 nhánh đã commit và đẩy lên (`git push -u origin <tên-nhánh>`).

## Kiến thức trước khi làm

- **Merge**: git ghép lịch sử của một nhánh vào nhánh hiện tại. Nếu hai nhánh sửa **những dòng khác nhau**, git tự ghép.
  Nếu cùng sửa **một chỗ**, git dừng lại và đánh dấu **conflict** để người quyết định.
- **Tích hợp** là bước nối các phần đã làm riêng thành một sản phẩm, và kiểm tra chỗ nối giữa chúng.
  Mỗi phần đúng khi đứng riêng chưa chắc đã đúng khi ghép lại.

## Bước 1: Gộp 4 nhánh vào `main`

> **Là gì?** Ghép code của phần 05, 06, 07, 08 vào nhánh chính.
>
> **Vì sao cần?** Mỗi nhánh mới chỉ có phần của một người, các phần khác vẫn là trang tạm. Phải gộp lại mới có app hoàn chỉnh.

```bash
git switch main && git pull
git fetch
git merge origin/phan-05-trang-chu
git merge origin/phan-06-quan-ly
git merge origin/phan-07-on-the
git merge origin/phan-08-quiz
```

Nếu nhóm dùng GitHub, có thể mở 4 Pull Request rồi bấm Merge lần lượt. Kết quả giống nhau.

**Kết quả mong đợi: không có conflict.** Ba nhánh 05, 07, 08 đều sửa `routes.py`, nhưng mỗi nhánh sửa một đoạn riêng
(thân hàm của mình), nên git in `Auto-merging src/english_study/routes.py` rồi tự ghép. Thứ tự gộp không quan trọng.

### Nếu vẫn bị conflict

Conflict nghĩa là có người đã sửa ngoài phần của mình trong bảng sở hữu ở phần 04b (thường gặp: sửa dòng import, sửa `style.css`,
hoặc chạy `ruff check --fix`). Cách gỡ:

```bash
git status                    # file nào "both modified"
```

Mở file đó, tìm đoạn:

```
<<<<<<< HEAD
...code đang có trên main...
=======
...code của nhánh đang gộp...
>>>>>>> origin/phan-07-on-the
```

Sửa thành bản đúng (thường là **giữ cả hai**), xoá 3 dòng đánh dấu, rồi:

```bash
git add <file> && git commit  # hoàn tất merge
```

So với bản cuối trong repo gốc nếu không chắc nên giữ gì.

## Bước 2: Dọn bộ khung tạm

> **Là gì?** Xoá `placeholder.py`, dòng import `todo` và các chú thích `# noqa: F401` của phần 04b.
>
> **Vì sao cần?** Giờ mọi stub đã được thay bằng code thật. Code không ai gọi tới (dead code) chỉ làm người đọc rối, và `noqa` để lại
> sẽ che mất lỗi import thừa thật sự về sau.

1. Kiểm tra không còn stub nào:

   ```bash
   grep -rn "todo(" src/english_study/*.py
   ```

   Chỉ còn đúng dòng `def todo(` trong `placeholder.py`. Nếu thấy `return todo(...)` ở `routes.py` hay `manage.py`,
   phần tương ứng chưa được gộp hoặc chưa làm xong.

2. Xoá file tạm:

   ```bash
   git rm src/english_study/placeholder.py
   ```

3. Đầu `routes.py` trở thành bản cuối cùng (bỏ dòng `placeholder`, bỏ `# noqa: F401`):

   ```python
   from flask import Blueprint, abort, redirect, render_template, request, url_for

   from . import srs
   from .models import Card, Deck, db, utcnow
   from .quiz import build_quiz
   ```

## Bước 3: Chạy test và lint

> **Là gì?** Chạy toàn bộ test hiện có và `ruff` trên code đã gộp.
>
> **Vì sao cần?** Bắt lỗi ghép sai trước khi kiểm tra bằng tay. `ruff` còn là phép thử nhanh: nếu vẫn báo `F401` (import thừa)
> thì có hàm nào đó chưa được thay code thật.

```bash
uv run pytest                 # test của phần 04 (srs) và 08 (quiz) đều xanh
uv run ruff check .           # All checks passed!
```

Phần 09 sẽ viết thêm test cho các route và trang quản lý.

## Bước 4: Kiểm tra các luồng xuyên phần

> **Là gì?** Đi thử các luồng mà người dùng thật sẽ đi, mỗi luồng chạm vào nhiều phần.
>
> **Vì sao cần?** Đây là những thứ **không nhánh nào tự kiểm tra được**, vì phần bên kia khi đó còn là trang tạm.

Muốn thấy bộ mẫu "Từ vựng cơ bản", xoá database cũ, vì database đã có "dữ liệu thử" của phần 04b thì seed sẽ bỏ qua:

```bash
rm ~/Library/Application\ Support/EnglishStudy/english_study.db    # macOS
uv run english-study --debug
```

| # | Thao tác | Mong đợi | Nối phần |
|---|----------|----------|----------|
| 1 | Mở trang chủ | "Hôm nay cần ôn 20 thẻ", bộ "Từ vựng cơ bản", **không còn** trang "đang được làm" ở bất kỳ đâu | 05 |
| 2 | Bấm tên bộ thẻ | Trang quản lý bộ thẻ, 20 thẻ "Đến hạn" | 05 → 06 |
| 3 | Bấm "Ôn thẻ", ôn 3 thẻ bằng phím 3 ("Nhớ") | Mỗi lần "Còn N thẻ" giảm 1 | 06 → 07 |
| 4 | Bấm tên bộ thẻ trên thanh trên cùng | Về trang quản lý; 3 thẻ vừa ôn hiện "ôn sau 1 ngày" | 07 → 06 |
| 5 | Về trang chủ | "cần ôn 17 thẻ", thanh tiến độ "Đã học 3/20 từ" | 07 → 05 |
| 6 | Bấm "Làm quiz" trên trang chủ, làm hết 10 câu | Trang kết quả có điểm; "Ôn thẻ bộ này" mở trang ôn | 05 → 08 → 07 |
| 7 | Tạo bộ mới chỉ có 1 từ, mở quiz của bộ đó | "Bộ thẻ này chưa đủ từ để tạo quiz", nút "Thêm thẻ" mở trang quản lý | 06 → 08 |
| 8 | Ôn hết thẻ đến hạn của một bộ | Trang "Đã ôn hết thẻ đến hạn"; nút "Làm quiz bộ này" mở quiz | 07 → 08 |
| 9 | Xoá hết bộ thẻ | Trang chủ hiện trạng thái thứ 3 "Bắt đầu bằng một bộ thẻ"; mở lại app, bộ mẫu **không** quay lại | 06 → 05 |

Gặp lỗi ở dòng nào thì người phụ trách các phần ở cột "Nối phần" cùng xem.

```bash
git add . && git commit -m "Phần 08b: tích hợp phần 05–08" && git push
```

## 🧠 Ghi nhớ

- Làm song song cần **thống nhất giao diện trước** (tên route, URL), dùng **stub** để giữ chỗ, và **chia quyền sở hữu file**.
- Gộp xong phải **dọn khung tạm**: stub, file tạm và `noqa` chỉ có ích trong lúc làm song song.
- Test từng phần (unit test) không thay được việc kiểm tra **chỗ nối** giữa các phần (integration test). Phần 09 sẽ tự động hoá việc này bằng test client.

## 💬 Câu hỏi tự kiểm tra

- Vì sao ba nhánh cùng sửa `routes.py` mà git vẫn tự gộp được?
- Nếu quên xoá `# noqa: F401`, sau này điều gì có thể bị che mất?
- Kể một lỗi chỉ xuất hiện khi đã gộp, mà không nhánh riêng nào phát hiện được.
