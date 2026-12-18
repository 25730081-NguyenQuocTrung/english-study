# Phần 07: Ôn flashcard

**Mục tiêu:** trang ôn thẻ: hiện từ → lật xem nghĩa → chọn mức nhớ → app tính lịch ôn mới (SM-2) → thẻ tiếp theo.

> **Làm song song:** phần này làm được cùng lúc với 05, 06, 08, sau khi phần [04b](04b-khung-song-song.md) đã có trên `main`.
> Phần này chỉ sửa `GRADE_LABELS`, thân hàm `study`, `review` trong `routes.py`, và tạo `templates/study.html`.
> Chưa có form thêm thẻ (06) hay bộ mẫu (05), nên hãy tạo **dữ liệu thử** theo bước 8 của phần 04b.

## Luồng hoạt động

```
GET /decks/1/study ──▶ lấy thẻ đến hạn sớm nhất ──▶ study.html (mặt trước)
        ▲                                               │ Space / click: lật (JS)
        │                                               ▼
        │                               4 nút: Quên · Khó · Nhớ · Dễ (kèm "ôn lại sau ...")
        │                                               │ submit form
        └──── redirect ◀── POST /cards/5/review ◀───────┘
                          (srs.review → lưu ease, interval, repetitions, due)
```

## Bước 1: Thêm route vào `routes.py`

> **Là gì?** Hai route: hiển thị thẻ đến hạn tiếp theo, và nhận mức nhớ người dùng chọn để cập nhật lịch ôn.
>
> **Vì sao cần?** Đây là chỗ thuật toán SM-2 (phần 04) gặp dữ liệu thật (phần 03). Route đọc thẻ từ DB, đưa cho thuật toán, rồi lưu kết quả; thiếu nó thì thuật toán chỉ nằm trên giấy.

Import đã có sẵn từ khung 04b, **không sửa** dòng import.

Thêm hằng số nhãn nút ngay dưới dòng `bp = Blueprint(...)` (trên filter `humanize`):

```python
GRADE_LABELS = [
    (srs.Grade.AGAIN, "Quên", "again"),
    (srs.Grade.HARD, "Khó", "hard"),
    (srs.Grade.GOOD, "Nhớ", "good"),
    (srs.Grade.EASY, "Dễ", "easy"),
]
```

Trong mục `# ---------- Flashcards ----------`, thay 2 stub `study` và `review` (đang `return todo("Ôn flashcard", "07")`) bằng:

```python
@bp.get("/decks/<int:deck_id>/study")
def study(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    now = utcnow()
    card = deck.cards.filter(Card.due <= now).order_by(Card.due).first()

    choices, next_due_in = [], None
    if card:
        state = srs.SrsState(card.ease, card.interval_days, card.repetitions)
        for grade, label, css in GRADE_LABELS:
            _, due = srs.review(state, grade, now)
            choices.append({"grade": grade, "label": label, "css": css, "after": due - now})
    else:
        upcoming = deck.cards.order_by(Card.due).first()
        if upcoming:
            next_due_in = upcoming.due - now

    return render_template(
        "study.html",
        deck=deck,
        card=card,
        remaining=deck.due_count(now),
        choices=choices,
        next_due_in=next_due_in,
    )


@bp.post("/cards/<int:card_id>/review")
def review(card_id: int):
    card = db.get_or_404(Card, card_id)
    try:
        grade = srs.Grade(int(request.form["grade"]))
    except (KeyError, ValueError):
        abort(400)

    state = srs.SrsState(card.ease, card.interval_days, card.repetitions)
    new, due = srs.review(state, grade, utcnow())
    card.ease, card.interval_days, card.repetitions, card.due = (
        new.ease,
        new.interval_days,
        new.repetitions,
        due,
    )
    db.session.commit()
    return redirect(url_for("main.study", deck_id=card.deck_id))
```

Phân tích:

- **Chọn thẻ**: lọc `due <= now`, sắp theo `due` tăng dần → thẻ "trễ hạn" lâu nhất được ôn trước.
- **Xem trước kết quả**: với mỗi nút, gọi thử `srs.review` (không lưu) để hiện "ôn lại sau 10 phút / 1 ngày / ...". Có được điều này là nhờ `review()` là **hàm thuần**, gọi bao nhiêu lần cũng không có tác dụng phụ.
- **Hết thẻ**: tìm thẻ sắp đến hạn tiếp theo để báo "sau X giờ".
- **Kiểm tra đầu vào**: `request.form["grade"]` thiếu → `KeyError`; `"abc"` hoặc `99` → `ValueError` (vì `Grade(99)` không tồn tại) → `abort(400)`.
- `routes.py` là **lớp keo**: đọc DB → chuyển sang `SrsState` → gọi thuật toán → ghi kết quả vào DB.

## Bước 2: `templates/study.html`

> **Là gì?** Template trang ôn: thẻ hai mặt, 4 nút mức nhớ, và JavaScript lật thẻ + phím tắt.
>
> **Vì sao cần?** Người học cần tự nhớ nghĩa trước khi xem đáp án, nên mặt sau và các nút bị giấu đến khi lật thẻ. Phím tắt giúp ôn nhanh hàng chục thẻ mà không cần chuột.

```html
{% extends "base.html" %}
{% block title %}{{ deck.name }}: ôn thẻ{% endblock %}
{% block body_class %}study{% endblock %}
{% block topbar %}
  <a class="topbar-context" href="{{ url_for('manage.deck', deck_id=deck.id) }}">{{ deck.name }}</a>
  {% if card %}<span class="topbar-meta">Còn {{ remaining }} thẻ</span>{% endif %}
{% endblock %}
{% block content %}
{% if card %}
  <div class="stage">
    <div class="flashcard" id="flashcard" role="button" tabindex="0"
         aria-label="Thẻ {{ card.word }}. Nhấn để xem nghĩa" aria-pressed="false">
      <div class="flashcard-inner">
        <div class="face face-front">
          <p class="headword">{{ card.word }}</p>
          {% if card.phonetic %}<p class="phonetic">{{ card.phonetic }}</p>{% endif %}
        </div>
        <div class="face face-back" aria-hidden="true">
          <p class="headword headword-sm">{{ card.word }}{% if card.phonetic %} <span class="phonetic">{{ card.phonetic }}</span>{% endif %}</p>
          <p class="meaning">{{ card.meaning }}</p>
          {% if card.example %}<p class="example">{{ card.example }}</p>{% endif %}
        </div>
      </div>
    </div>

    <p class="flip-hint" id="flip-hint">Nhấn <kbd>Space</kbd> hoặc bấm vào thẻ để xem nghĩa</p>

    <form method="post" action="{{ url_for('main.review', card_id=card.id) }}"
          class="grades" id="grades" hidden>
      <p class="grades-question">Bạn nhớ từ này thế nào?</p>
      <div class="grades-row">
        {% for c in choices %}
          <button class="grade grade-{{ c.css }}" name="grade" value="{{ c.grade.value }}"
                  data-key="{{ loop.index }}">
            <span class="grade-label">{{ c.label }}</span>
            <span class="grade-after">ôn lại sau {{ c.after | humanize }}</span>
            <kbd>{{ loop.index }}</kbd>
          </button>
        {% endfor %}
      </div>
    </form>
  </div>
{% else %}
  {% if not deck.cards.count() %}
  <section class="done">
    <h1>Bộ thẻ còn trống</h1>
    <p class="lead">Thêm vài từ vào bộ “{{ deck.name }}” để bắt đầu ôn.</p>
    <div class="done-actions">
      <a class="btn btn-ink" href="{{ url_for('manage.deck', deck_id=deck.id) }}">Thêm thẻ</a>
    </div>
  </section>
  {% else %}
  <section class="done">
    <h1>Đã ôn hết thẻ đến hạn</h1>
    {% if next_due_in %}
      <p class="lead">Thẻ tiếp theo của bộ “{{ deck.name }}” sẽ đến hạn sau {{ next_due_in | humanize }}.</p>
    {% endif %}
    <div class="done-actions">
      <a class="btn btn-ink" href="{{ url_for('main.quiz', deck_id=deck.id) }}">Làm quiz bộ này</a>
      <a class="btn" href="{{ url_for('main.index') }}">Về danh sách bộ thẻ</a>
    </div>
  </section>
  {% endif %}
{% endif %}
{% endblock %}

{% block scripts %}
{% if card %}
<script>
(() => {
  const card = document.getElementById("flashcard");
  const grades = document.getElementById("grades");
  const hint = document.getElementById("flip-hint");
  const back = card.querySelector(".face-back");
  const front = card.querySelector(".face-front");

  function flip() {
    const flipped = card.classList.toggle("is-flipped");
    card.setAttribute("aria-pressed", String(flipped));
    back.setAttribute("aria-hidden", String(!flipped));
    front.setAttribute("aria-hidden", String(flipped));
    if (flipped) {
      grades.hidden = false;
      hint.hidden = true;
    }
  }

  card.addEventListener("click", flip);
  card.focus();

  document.addEventListener("keydown", (e) => {
    if (e.target.closest("button") && e.target !== card) return;
    if (e.key === " " || e.key === "Enter") {
      e.preventDefault();
      flip();
      return;
    }
    if (grades.hidden) return;
    const btn = grades.querySelector(`[data-key="${e.key}"]`);
    if (btn) btn.click();
  });
})();
</script>
{% endif %}
{% endblock %}
```

Điểm cần hiểu:

- **4 nút là 4 nút submit** cùng `name="grade"` nhưng `value` khác nhau: nút nào được bấm thì giá trị đó được gửi. **Không cần JS** để gửi điểm: việc gửi và lưu là HTML form thuần, JS chỉ lo lật thẻ và phím tắt.
- Form ban đầu `hidden`; JS chỉ hiện ra khi đã lật thẻ, buộc người học **tự nhớ trước khi xem đáp án**.
- **Phím tắt**: Space/Enter lật thẻ, 1–4 chọn mức. `data-key` gắn số phím với nút.
- `(() => { ... })()`: IIFE, gói biến vào phạm vi riêng, không làm "bẩn" biến toàn cục.
- `role="button" tabindex="0"`: thẻ `div` dùng được bằng bàn phím như nút thật.
- Link tới `manage.deck` (06) và `main.quiz` (08) dùng được ngay nhờ stub; bấm vào thì ra trang tạm cho tới khi gộp.

## Bước 3: Hiểu CSS lật thẻ 3D (trong `style.css`)

> **Là gì?** Giải thích đoạn CSS tạo hiệu ứng lật thẻ 3D (đã có sẵn trong file CSS).
>
> **Vì sao cần?** Hiệu ứng lật giống thẻ giấy thật làm thao tác dễ hiểu. Đọc để nắm cách CSS tạo không gian 3D, và cách JS chỉ bật/tắt một class còn CSS lo chuyển động.

```css
.flashcard        { perspective: 1600px; }                 /* tạo chiều sâu 3D */
.flashcard-inner  { transform-style: preserve-3d;           /* con giữ không gian 3D */
                    transition: transform 520ms ...; }      /* chuyển động mượt */
.flashcard.is-flipped .flashcard-inner { transform: rotateY(180deg) ...; }  /* xoay nửa vòng */
.face             { position: absolute; inset: 0;           /* 2 mặt chồng lên nhau */
                    backface-visibility: hidden; }          /* mặt quay lưng thì ẩn */
.face-back        { transform: rotateY(180deg); }           /* mặt sau quay sẵn 180° */
```

JS chỉ **bật/tắt class** `is-flipped`; CSS lo hiệu ứng. Đây là cách tách **hành vi** (JS) khỏi **trình bày** (CSS).
Với người bật "giảm chuyển động", khối `prefers-reduced-motion` thay hiệu ứng xoay bằng ẩn/hiện mặt.

## ✅ Kiểm tra

Mở thẳng `http://127.0.0.1:5000/decks/<id>/study`, với `<id>` là id bộ "dữ liệu thử" in ra ở phần 04b.

1. Nhấn Space: thẻ lật, hiện 4 nút "ôn lại sau 10 phút / 1 ngày / 1 ngày / 1 ngày" (thẻ mới).
2. Nhấn phím 3 ("Nhớ") → sang thẻ khác, "Còn N thẻ" giảm 1.
3. Bấm "Quên" một thẻ → thẻ đó quay lại sau 10 phút.
4. Ôn hết 5 thẻ → trang "Đã ôn hết thẻ đến hạn", báo thẻ tiếp theo đến hạn sau bao lâu.
5. Thử gửi điểm sai:

```bash
curl -i -X POST -d "grade=99" http://127.0.0.1:5000/cards/1/review   # HTTP/1.1 400 BAD REQUEST
```

Việc kiểm tra "trang quản lý hiện *ôn sau 1 ngày* cho thẻ vừa ôn" cần phần 06, nên để dành tới phần 08b.

```bash
git add . && git commit -m "Phần 07: ôn flashcard"
```

## 💬 Câu hỏi tự kiểm tra

- Làm sao app biết hiện "ôn lại sau 6 ngày" trên nút **trước khi** người dùng bấm?
- Phần nào của trang ôn do HTML form đảm nhận, phần nào do JavaScript? (Gợi ý: form đang `hidden`, nên nếu tắt JS sẽ ra sao?)
- Vai trò của `perspective` và `backface-visibility`?
