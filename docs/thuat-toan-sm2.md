# Thuật toán SM-2 trong English Study

Tài liệu này giải thích thuật toán lặp lại ngắt quãng **SM-2**: nó là gì, app này cài đặt nó ra sao,
và một lần bấm nút "Nhớ" đi qua những tầng nào của app. Mọi con số ví dụ bên dưới đều được tính bằng chính
code của app (`src/english_study/srs.py`), không phải tính tay.

> Muốn tự gõ lại code từng bước, xem [huong-dan/04-thuat-toan-srs.md](huong-dan/04-thuat-toan-srs.md) (thuật toán)
> và [huong-dan/07-on-flashcard.md](huong-dan/07-on-flashcard.md) (ghép thuật toán vào trang ôn).

---

## 1. Bài toán: ôn từ nào, vào lúc nào?

Người học có hàng trăm từ. Có hai cách ôn quen thuộc, và cả hai đều kém hiệu quả:

- **Ôn tất cả mỗi ngày**: tốn thời gian vào những từ đã thuộc lòng.
- **Ôn ngẫu nhiên**: từ khó bị bỏ quên, từ dễ lại bị ôn thừa.

**Đường cong quên** (Hermann Ebbinghaus, 1885) cho thấy trí nhớ phai dần theo thời gian, và mỗi lần ôn lại
**đúng lúc sắp quên** thì đường cong thoải hơn: lần sau nhớ được lâu hơn lần trước.

```
Mức nhớ
100% ┤█╲        █╲                 █╲
     │  ╲         ╲                  ╲
     │   ╲          ╲                  ╲___
     │    ╲           ╲___                  ╲______
 ngưỡng ··················╲······························
 quên│                         (lần ôn sau càng lúc càng xa)
     └──┬──────────┬───────────────────┬──────────────▶ thời gian
      ôn lần 1   ôn lần 2            ôn lần 3
```

**Lặp lại ngắt quãng** (spaced repetition) biến quan sát đó thành lịch: mỗi thẻ có một **ngày đến hạn**,
và khoảng cách giữa các lần ôn **giãn dần** theo độ khó của từng thẻ.

## 2. SM-2 là gì?

**SM-2** (SuperMemo 2) do Piotr Woźniak công bố năm 1987, là thuật toán lặp lại ngắt quãng đơn giản và phổ biến nhất.
Anki và nhiều app flashcard khác xuất phát từ nó.

Mỗi thẻ chỉ cần nhớ **3 con số**:

| Biến | Ý nghĩa | Giá trị ban đầu |
|------|---------|-----------------|
| `ease` (EF, *easiness factor*) | Độ dễ của thẻ, là **hệ số nhân** cho khoảng cách. Càng cao thì khoảng cách càng giãn nhanh. Không bao giờ dưới **1.3**. | 2.5 |
| `interval_days` | Khoảng cách (số ngày) đã dùng cho lần hẹn gần nhất | 0 |
| `repetitions` | Số lần **nhớ liên tiếp** (quên là về 0) | 0 |

Sau mỗi lần ôn, người học tự chấm **chất lượng nhớ** `q` theo thang 0–5:
`q ≥ 3` là nhớ được, `q < 3` là quên.

### Ba quy tắc của SM-2

**Quy tắc 1: quên (`q < 3`)** thì học lại từ đầu: `repetitions = 0`.

**Quy tắc 2: nhớ (`q ≥ 3`)** thì cập nhật độ dễ:

```
ease_mới = ease + (0.1 − (5 − q) × (0.08 + (5 − q) × 0.02))      (không nhỏ hơn 1.3)
```

| Nút | q | Phép tính | Thay đổi `ease` |
|-----|---|-----------|-----------------|
| Dễ | 5 | 0.1 − 0 × (…) | **+0.10** |
| Nhớ | 4 | 0.1 − 1 × (0.08 + 0.02) | **±0.00** |
| Khó | 3 | 0.1 − 2 × (0.08 + 0.04) | **−0.14** |

**Quy tắc 3: tính khoảng cách mới** dựa trên số lần nhớ liên tiếp:

| Lần nhớ liên tiếp thứ | Khoảng cách |
|------------------------|-------------|
| 1 | 1 ngày |
| 2 | 6 ngày |
| 3 trở đi | `interval cũ × ease` (làm tròn) |

Ý tưởng cốt lõi: **khoảng cách tăng theo cấp số nhân**, và `ease` quyết định tốc độ tăng của **từng thẻ**.
Từ dễ có `ease` cao nên giãn nhanh; từ khó có `ease` thấp nên được ôn dày hơn.

## 3. Phiên bản SM-2 trong app

### 3.1. Bốn nút thay cho thang 0–5

Thang 6 mức của SM-2 gốc khó chọn. App rút gọn thành 4 nút và ánh xạ sang `q`
([`srs.py`](../src/english_study/srs.py), class `Grade`):

| Nút | Phím tắt | `Grade` | q |
|-----|----------|---------|---|
| Quên | 1 | `AGAIN` | 1 |
| Khó | 2 | `HARD` | 3 |
| Nhớ | 3 | `GOOD` | 4 |
| Dễ | 4 | `EASY` | 5 |

`Grade` là một `IntEnum`: vừa có tên dễ đọc (`Grade.GOOD`), vừa là số (`int(Grade.GOOD) == 4`) để đưa thẳng vào công thức.

### 3.2. Hàm `review()`: toàn bộ thuật toán trong 20 dòng

```python
def review(state: SrsState, grade: Grade, now: datetime) -> tuple[SrsState, datetime]:
    q = int(grade)

    if q < 3:
        # Forgot: start over, see it again in 10 minutes.
        new = SrsState(ease=max(MIN_EASE, state.ease - 0.2), interval_days=0, repetitions=0)
        return new, now + timedelta(minutes=10)

    ease = state.ease + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    ease = max(MIN_EASE, ease)

    if state.repetitions == 0:
        interval = 1
    elif state.repetitions == 1:
        interval = 6
    else:
        interval = round(state.interval_days * ease)

    new = SrsState(ease=ease, interval_days=interval, repetitions=state.repetitions + 1)
    return new, now + timedelta(days=interval)
```

**Đầu vào:** trạng thái hiện tại của thẻ, nút người học bấm, và thời điểm hiện tại.
**Đầu ra:** trạng thái mới, và **thời điểm đến hạn tiếp theo** (`due`).

### 3.3. Những chỗ app khác SM-2 gốc

| Điểm | SM-2 gốc | App này | Lý do |
|------|----------|---------|-------|
| Khi quên, `ease` | Giữ nguyên | **Giảm 0.2** (giống Anki) | Thẻ hay quên sẽ giãn chậm hơn về sau, nên được ôn dày hơn |
| Khi quên, hẹn lại | Ôn lại trong cùng buổi học | Sau đúng **10 phút** | Đơn giản: thẻ quay lại hàng đợi sau 10 phút |
| Thang điểm | 6 mức (0–5) | 4 nút | Dễ chọn hơn, nhanh hơn |
| `ease` dùng để nhân | Có nhiều cách hiểu | Dùng `ease` **vừa cập nhật** | Bấm "Khó" thì lần này đã giãn ít hơn ngay |

> Đây là điểm "tuỳ biến" nên nhắc khi thuyết trình: app không chép nguyên SM-2, mà chỉnh lại cho hợp với cách học bằng 4 nút.

## 4. Ví dụ chạy thật

Các bảng sau được in ra bằng cách gọi `review()` liên tiếp trên một thẻ mới.

### Luôn bấm "Nhớ"

| Lần | `ease` | `repetitions` | Khoảng cách | App hiển thị |
|-----|--------|---------------|-------------|--------------|
| 1 | 2.50 | 1 | 1 ngày | 1 ngày |
| 2 | 2.50 | 2 | 6 ngày | 6 ngày |
| 3 | 2.50 | 3 | 15 ngày (6 × 2.5) | 15 ngày |
| 4 | 2.50 | 4 | 38 ngày (15 × 2.5 = 37.5 → 38) | 1 tháng |
| 5 | 2.50 | 5 | 95 ngày | 3 tháng |
| 6 | 2.50 | 6 | 238 ngày | 8 tháng |

Chỉ **6 lần ôn** là thẻ đã được hẹn tới 8 tháng sau. Đó là sức mạnh của khoảng cách tăng theo cấp số nhân.

### So sánh ba cách trả lời (từ lần 3 trở đi mới thấy khác biệt)

| Lần | Luôn "Dễ" | Luôn "Nhớ" | Luôn "Khó" |
|-----|-----------|------------|------------|
| 1 | 1 ngày (ease 2.60) | 1 ngày (ease 2.50) | 1 ngày (ease 2.36) |
| 2 | 6 ngày (2.70) | 6 ngày (2.50) | 6 ngày (2.22) |
| 3 | 17 ngày (2.80) | 15 ngày (2.50) | 12 ngày (2.08) |
| 4 | 49 ngày (2.90) | 38 ngày (2.50) | 23 ngày (1.94) |
| 5 | 147 ngày (3.00) | 95 ngày (2.50) | 41 ngày (1.80) |

Sau 5 lần, thẻ "Dễ" được hẹn xa gấp **3.5 lần** thẻ "Khó". Đây chính là việc **cá nhân hoá theo từng thẻ**.

### Quên giữa chừng

| Lần | Nút | `ease` | `repetitions` | Hẹn lại |
|-----|-----|--------|---------------|---------|
| 1–4 | Nhớ | 2.50 | 1 → 4 | 1, 6, 15, 38 ngày |
| 5 | **Quên** | 2.50 → **2.30** | **0** | **10 phút** |
| 6 | Nhớ | 2.30 | 1 | 1 ngày |
| 7 | Nhớ | 2.30 | 2 | 6 ngày |
| 8 | Nhớ | 2.30 | 3 | 14 ngày (lần đầu là 15) |
| 9 | Nhớ | 2.30 | 4 | 32 ngày (lần đầu là 38) |

Quên một lần thì thẻ phải đi lại chuỗi 1 → 6 ngày, và vì `ease` đã giảm nên về sau nó giãn **chậm hơn** trước.
App "nhớ" rằng thẻ này từng bị quên.

## 5. SM-2 nằm ở đâu trong app?

### 5.1. Bốn tầng, mỗi tầng một việc

```
┌─────────────────────────────────────────────────────────────────────┐
│ Giao diện  study.html, index.html, deck.html                        │
│            hiện thẻ, 4 nút "ôn lại sau …", số thẻ cần ôn             │
├─────────────────────────────────────────────────────────────────────┤
│ Điều khiển routes.py: study(), review()                             │
│            "lớp keo": đọc DB → gọi thuật toán → ghi DB               │
├─────────────────────────────────────────────────────────────────────┤
│ Thuật toán srs.py: Grade, SrsState, review(), humanize()            │
│            Python thuần, không biết Flask hay database               │
├─────────────────────────────────────────────────────────────────────┤
│ Dữ liệu    models.py: Card.ease, interval_days, repetitions, due     │
│            lưu trong SQLite                                          │
└─────────────────────────────────────────────────────────────────────┘
```

**`srs.py` không import Flask hay SQLAlchemy.** Đây là quyết định thiết kế quan trọng nhất:

- **Dễ test**: `tests/test_srs.py` gọi `review()` với một `datetime` cố định, không cần server hay database.
- **Gọi thử bao nhiêu lần cũng được**: `review()` là **hàm thuần** (pure function). Nó không sửa gì bên ngoài,
  và không tự đọc đồng hồ (`now` được truyền vào). Mục 5.3 sẽ tận dụng tính chất này.
- **Dễ thay thuật toán**: muốn đổi sang FSRS chỉ cần viết lại `srs.py`; route và template gần như giữ nguyên.

`SrsState` là `@dataclass(frozen=True)`, tức là **bất biến**: không ai sửa được trạng thái cũ, hàm buộc phải trả về trạng thái **mới**.

### 5.2. Trạng thái SM-2 nằm ngay trong bảng `Card`

```python
# models.py
ease = db.Column(db.Float, nullable=False, default=2.5)
interval_days = db.Column(db.Integer, nullable=False, default=0)
repetitions = db.Column(db.Integer, nullable=False, default=0)
due = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)
```

- Ba cột đầu là 3 biến của SM-2; cột `due` là **kết quả** thuật toán trả về.
- Thẻ mới có `due = lúc tạo`, nên **đến hạn ngay**: thêm từ là ôn được liền.
- `index=True` trên `due`: câu hỏi "thẻ nào đã đến hạn?" được hỏi ở mọi trang, nên đánh chỉ mục để truy vấn nhanh.
- Vì trạng thái nằm trong thẻ, **sửa chữ hay nghĩa không làm mất tiến độ ôn**.

### 5.3. Một vòng ôn thẻ, từ đầu đến cuối

```
 Trình duyệt                       routes.py                         srs.py        SQLite
     │  GET /decks/1/study             │                                │             │
     │────────────────────────────────▶│ thẻ due <= now, due nhỏ nhất ──┼────────────▶│
     │                                 │◀───────────────────────────────┼─────────────│
     │                                 │ gọi thử review() cho 4 nút ───▶│ (không lưu) │
     │                                 │◀── 4 thời điểm đến hạn ────────│             │
     │◀── study.html: mặt trước thẻ ───│                                │             │
     │                                 │                                │             │
     │  [Space] lật thẻ (chỉ JS)        │                                │             │
     │  [3] bấm "Nhớ"                  │                                │             │
     │  POST /cards/5/review grade=4   │                                │             │
     │────────────────────────────────▶│ review(state, GOOD, now) ─────▶│             │
     │                                 │◀── SrsState mới + due mới ─────│             │
     │                                 │ ghi 4 cột rồi commit ──────────┼────────────▶│
     │◀── 302 redirect /decks/1/study ─│                                │             │
     │  GET /decks/1/study (thẻ tiếp)  │                                │             │
```

**Bước 1: Chọn thẻ** ([`routes.py`](../src/english_study/routes.py), hàm `study`)

```python
card = deck.cards.filter(Card.due <= now).order_by(Card.due).first()
```

Chỉ lấy thẻ **đã đến hạn**, và thẻ **trễ hạn lâu nhất** được ôn trước. Thẻ chưa đến hạn không bao giờ hiện ra,
nên người học không thể "ôn sớm" làm lệch lịch.

**Bước 2: Xem trước kết quả từng nút**

```python
state = srs.SrsState(card.ease, card.interval_days, card.repetitions)
for grade, label, css in GRADE_LABELS:
    _, due = srs.review(state, grade, now)
    choices.append({"grade": grade, "label": label, "css": css, "after": due - now})
```

Route gọi `review()` **4 lần** (một lần cho mỗi nút) nhưng **không lưu** kết quả, chỉ lấy khoảng thời gian
để hiện trên nút: "ôn lại sau 10 phút / 1 ngày / …". Làm được vậy là nhờ `review()` là hàm thuần.
Filter `humanize` đổi `timedelta` thành chữ ("6 ngày", "3 tháng").

**Bước 3: Người học tự nhớ trước, rồi mới chấm**

Trong `study.html`, form chứa 4 nút bị `hidden` cho tới khi lật thẻ. Thứ tự này rất quan trọng với SM-2:
**điểm tự chấm chỉ có ý nghĩa nếu người học đã thật sự cố nhớ trước khi xem đáp án.**
4 nút là 4 nút submit cùng `name="grade"`, mỗi nút một `value` (1, 3, 4, 5), nên gửi điểm không cần JavaScript.

**Bước 4: Chấm và lưu** (hàm `review` trong `routes.py`)

```python
try:
    grade = srs.Grade(int(request.form["grade"]))
except (KeyError, ValueError):
    abort(400)

state = srs.SrsState(card.ease, card.interval_days, card.repetitions)
new, due = srs.review(state, grade, utcnow())
card.ease, card.interval_days, card.repetitions, card.due = (
    new.ease, new.interval_days, new.repetitions, due,
)
db.session.commit()
return redirect(url_for("main.study", deck_id=card.deck_id))
```

- `srs.Grade(99)` báo `ValueError` vì 99 không phải nút hợp lệ, nên dữ liệu giả mạo bị từ chối bằng mã **400**.
  Enum vừa đặt tên cho các nút, vừa là bộ kiểm tra đầu vào.
- Route chỉ **chuyển dữ liệu**: cột DB → `SrsState` → `review()` → cột DB. Mọi quyết định "bao lâu nữa ôn" nằm trong `srs.py`.
- **Post/Redirect/Get**: lưu xong thì redirect, nên nhấn F5 không chấm lại thẻ lần nữa.

**Bước 5: Hết thẻ đến hạn**

```python
upcoming = deck.cards.order_by(Card.due).first()
if upcoming:
    next_due_in = upcoming.due - now
```

Trang hiện "Thẻ tiếp theo sẽ đến hạn sau 9 phút" thay vì một trang trống.

### 5.4. Kết quả SM-2 hiện ra ở những trang khác

| Trang | Hiển thị | Lấy từ |
|-------|----------|--------|
| Trang chủ | "Hôm nay cần ôn N thẻ", "N thẻ cần ôn" mỗi bộ | `Deck.due_count(now)`: đếm `due <= now` |
| Trang chủ | Thanh tiến độ "Đã học X/Y từ" | Đếm thẻ có `repetitions > 0` |
| Trang bộ thẻ | "Đến hạn" hoặc "ôn sau 6 ngày" từng thẻ | `card.due` so với `now`, qua filter `humanize` |
| Sửa thẻ | "Đã nhớ 3 lần liên tiếp. Ôn lại sau 15 ngày." | `repetitions`, `due` |
| Sửa thẻ | Nút "Học lại từ đầu" | `reset_card` trong `manage.py`: đặt lại `2.5, 0, 0, now` |

Lưu ý: vì "đã học" tính theo `repetitions > 0`, một thẻ đã thuộc mà bị bấm "Quên" sẽ **rời khỏi** số "đã học"
cho tới khi được nhớ lại.

## 6. Thời gian: vì sao dùng UTC và vì sao truyền `now` vào?

- `models.utcnow()` trả về giờ **UTC** không kèm múi giờ, vì SQLite không lưu múi giờ. Dùng một chuẩn thống nhất
  thì phép so sánh `due <= now` luôn đúng, kể cả khi máy đổi múi giờ.
- Mỗi request tính `now` **một lần** rồi dùng chung, nên mọi con số trên cùng một trang nhất quán với nhau.
- `review()` nhận `now` làm tham số thay vì tự gọi `datetime.now()`. Đây là **tiêm phụ thuộc** (dependency injection):
  test truyền vào một ngày cố định nên kết quả luôn giống nhau.

```python
NOW = datetime(2026, 1, 1, 12, 0)
state, due = review(SrsState(), Grade.GOOD, NOW)
assert due == NOW + timedelta(days=1)
```

## 7. Hạn chế của phiên bản hiện tại

Những điểm này nên biết để trả lời câu hỏi "app còn thiếu gì?", và cũng là gợi ý để phát triển tiếp:

1. **Hai lần đầu, "Khó", "Nhớ", "Dễ" cho cùng một khoảng cách** (1 ngày, rồi 6 ngày). Chúng chỉ khác nhau ở `ease`,
   tức là chỉ khác từ lần thứ 3. Trên trang ôn, thẻ mới luôn hiện "10 phút / 1 ngày / 1 ngày / 1 ngày".
2. **Nút có thể hiện chữ giống nhau dù số ngày khác nhau.** Ví dụ thẻ đang ở mốc 15 ngày: "Khó" = 35 ngày,
   "Nhớ" = 38 ngày, "Dễ" = 39 ngày, nhưng `humanize` làm tròn cả ba thành "1 tháng".
3. **Ôn trễ không được tính.** Thẻ hẹn 6 ngày mà 20 ngày sau mới ôn, và vẫn nhớ, thì lần sau vẫn tính từ
   `interval_days = 6` chứ không thưởng cho việc nhớ được lâu hơn dự kiến.
4. **Không có "fuzz" (độ lệch ngẫu nhiên).** Các thẻ học cùng ngày, cùng câu trả lời sẽ đến hạn cùng một lúc,
   dễ dồn thành ngày ôn rất nặng. Anki cộng thêm vài phần trăm ngẫu nhiên vào khoảng cách để rải đều.
5. **Ngưỡng "ngày" theo đồng hồ, không theo ngày học.** Hẹn "1 ngày" là đúng 24 giờ sau, nên học lúc 22h thì
   hôm sau phải đợi tới 22h thẻ mới đến hạn.
6. **SM-2 đã cũ.** Thuật toán mới hơn như **FSRS** (Anki dùng từ 2023) dự đoán xác suất nhớ bằng mô hình học từ dữ liệu,
   nên đạt cùng mức nhớ với ít lượt ôn hơn. Nhờ `srs.py` tách riêng, thay thuật toán chỉ đụng một file.

## 8. Câu hỏi hay gặp khi thuyết trình

**Vì sao bấm "Quên" thì hẹn 10 phút chứ không phải 0?**
Hẹn 0 thì thẻ hiện lại ngay lập tức, người học chỉ nhắc lại từ trí nhớ ngắn hạn. Đợi 10 phút, xen giữa là các thẻ khác,
thì lần gặp lại mới thật sự kiểm tra trí nhớ.

**Vì sao `ease` có mức sàn 1.3?**
Không có sàn thì bấm "Khó" nhiều lần sẽ đẩy `ease` xuống dưới 1, và khoảng cách sẽ **co lại** sau mỗi lần nhớ: vô lý.
1.3 là giá trị Woźniak chọn từ thực nghiệm.

**Làm sao app biết hiện "ôn lại sau 6 ngày" trên nút trước khi người dùng bấm?**
Route gọi thử `review()` cho cả 4 nút mà không lưu. `review()` là hàm thuần nên gọi thử không có tác dụng phụ.

**Người dùng sửa HTML để gửi `grade=99` thì sao?**
`srs.Grade(99)` báo `ValueError`, route trả về **400 Bad Request** và không ghi gì vào DB.

**Tự tính: thẻ mới bấm "Dễ" 3 lần thì sao?**
Lần 1: ease 2.6, 1 ngày. Lần 2: ease 2.7, 6 ngày. Lần 3: ease 2.8, round(6 × 2.8) = **17 ngày**.

## Tóm tắt

- SM-2 lưu **3 con số** mỗi thẻ (`ease`, `interval_days`, `repetitions`) và tính ra **ngày đến hạn** `due`.
- Nhớ thì khoảng cách **nhân lên** theo `ease`; quên thì **làm lại từ đầu** và `ease` giảm.
- Trong app, thuật toán là **hàm thuần** trong `srs.py`; `routes.py` chỉ là lớp keo giữa database và thuật toán;
  giao diện đọc `due` và `repetitions` để hiện số thẻ cần ôn, tiến độ và lịch ôn.
