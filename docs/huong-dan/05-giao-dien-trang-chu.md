# Phần 05: Giao diện nền, dữ liệu mẫu và trang chủ

**Mục tiêu:** có layout chung cho mọi trang, nạp sẵn bộ thẻ mẫu ở lần chạy đầu, trang chủ liệt kê các bộ thẻ.

## Kiến thức trước khi làm: Jinja2

| Cú pháp | Dùng để |
|---------|---------|
| `{{ biến }}` | In giá trị (tự **escape** HTML, chống chèn mã độc XSS) |
| `{% if %}...{% endif %}`, `{% for %}...{% endfor %}` | Điều kiện, vòng lặp |
| `{% extends "base.html" %}` + `{% block x %}` | **Kế thừa**: trang con chỉ điền vào các "chỗ trống" của khung |
| `{{ x \| filter }}` | Biến đổi giá trị, ví dụ `round`, `length` |
| `url_for('static', filename='style.css')` | Sinh URL file tĩnh |

## Bước 1: Layout chung: `templates/base.html`

> **Là gì?** Template khung chung cho mọi trang: phần `<head>`, thanh trên cùng, vùng thông báo, vùng nội dung.
>
> **Vì sao cần?** Mọi trang đều có chung phần đầu và CSS. Viết một lần rồi cho các trang khác kế thừa, khỏi lặp lại HTML; sửa thanh trên cùng một chỗ là mọi trang đổi theo.

```html
<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}English Study{% endblock %}</title>
  <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body class="{% block body_class %}{% endblock %}">
  <header class="topbar">
    <a class="brand" href="{{ url_for('main.index') }}">
      <span class="brand-mark" aria-hidden="true"></span>English Study
    </a>
    {% block topbar %}{% endblock %}
  </header>
  <main class="page">
    {% with messages = get_flashed_messages() %}
      {% if messages %}
        <div class="notice" role="status">
          {% for m in messages %}<p>{{ m }}</p>{% endfor %}
        </div>
      {% endif %}
    {% endwith %}
    {% block content %}{% endblock %}
  </main>
  {% block scripts %}{% endblock %}
</body>
</html>
```

- 5 block để trang con điền: `title`, `body_class` (để CSS tạo kiểu riêng từng trang), `topbar`, `content`, `scripts`.
- `get_flashed_messages()` hiển thị thông báo một lần như "Đã thêm thẻ" (dùng ở phần 06).
- `role="status"`, `aria-hidden`: thuộc tính **accessibility** giúp trình đọc màn hình.

## Bước 2: CSS: `static/style.css`

> **Là gì?** File CSS quyết định màu sắc, bố cục, hiệu ứng của toàn bộ app.
>
> **Vì sao cần?** HTML chỉ có cấu trúc; thiếu CSS app vẫn chạy nhưng khó dùng. Tách CSS ra file riêng để trình bày độc lập với nội dung và trình duyệt lưu cache cho nhanh.

File CSS gốc dài ~630 dòng, chủ yếu là trang trí. **Hãy copy nguyên file** `src/english_study/static/style.css`
từ repo gốc sang, rồi đọc lướt để hiểu các kỹ thuật sau (đủ để trình bày):

1. **Biến CSS** (custom properties) trong `:root`: `--ink`, `--card`, `--highlight`... Đổi màu cả app ở một chỗ.
2. **Dark mode tự động**: `@media (prefers-color-scheme: dark) { :root { ...màu tối... } }` chỉ cần ghi đè biến.
3. **Thang chữ** `--fs-sm ... --fs-hero` theo tỉ lệ ~1.25; `clamp()` cho chữ to co giãn theo cửa sổ.
4. **Giấy kẻ dòng** của thẻ vẽ bằng `linear-gradient` + `repeating-linear-gradient`, không cần ảnh.
5. **Responsive**: `@media (max-width: ...)` đổi bố cục khi cửa sổ hẹp.
6. **Giảm chuyển động**: `@media (prefers-reduced-motion: reduce)` tắt hiệu ứng cho người nhạy cảm.

Phần lật thẻ 3D sẽ giải thích kỹ ở phần 07.

## Bước 3: Dữ liệu mẫu: `data/sample_words.csv`

> **Là gì?** File CSV chứa danh sách từ vựng mẫu.
>
> **Vì sao cần?** Người dùng mới mở app thấy trống trơn sẽ không biết bắt đầu từ đâu. Có sẵn một bộ thẻ mẫu để thử ngay tính năng ôn và quiz. Để dạng CSV vì dễ sửa bằng Excel hay trình soạn thảo, không cần đụng code.

Copy file từ repo gốc, hoặc tự tạo (dòng đầu là tiêu đề):

```csv
word,meaning,phonetic,example
abandon,từ bỏ,/əˈbæn.dən/,They had to abandon the car in the snow.
achieve,đạt được,/əˈtʃiːv/,She worked hard to achieve her goals.
benefit,lợi ích,/ˈben.ɪ.fɪt/,Regular exercise has many benefits.
challenge,thử thách,/ˈtʃæl.ɪndʒ/,Learning a language is a big challenge.
```

Lưu với mã hoá **UTF-8**.

## Bước 4: Nạp dữ liệu: `src/english_study/seed.py`

> **Là gì?** Hàm đọc CSV thành thẻ, và hàm tạo bộ thẻ mẫu đúng một lần ở lần chạy đầu.
>
> **Vì sao cần?** Phải có code biến file CSV thành dữ liệu trong DB. Và phải nhớ "đã tạo rồi" để không tạo lại bộ mẫu mỗi lần mở app, hoặc làm nó sống lại khi người dùng đã cố ý xoá.

```python
import csv
import io
from importlib import resources

from sqlalchemy import text

from .models import Card, Deck, db

SAMPLE_DECK_NAME = "Từ vựng cơ bản"

# SQLite's PRAGMA user_version marks that first-run setup already happened,
# so deleting every deck does not bring the sample deck back.
SEEDED_VERSION = 1


def import_csv(deck: Deck, text_: str) -> int:
    """Add cards from CSV text with header: word,meaning[,phonetic,example]."""
    count = 0
    for row in csv.DictReader(io.StringIO(text_)):
        word = (row.get("word") or "").strip()
        meaning = (row.get("meaning") or "").strip()
        if not word or not meaning:
            continue
        db.session.add(
            Card(
                deck=deck,
                word=word,
                meaning=meaning,
                phonetic=(row.get("phonetic") or "").strip(),
                example=(row.get("example") or "").strip(),
            )
        )
        count += 1
    return count


def seed_sample_deck_once() -> None:
    version = db.session.execute(text("PRAGMA user_version")).scalar()
    if version >= SEEDED_VERSION:
        return
    # Databases created before the marker existed already have their decks.
    if db.session.query(Deck.id).first() is None:
        deck = Deck(name=SAMPLE_DECK_NAME, description="20 từ thông dụng để bắt đầu")
        db.session.add(deck)
        csv_text = (
            resources.files("english_study.data").joinpath("sample_words.csv").read_text("utf-8")
        )
        import_csv(deck, csv_text)
    db.session.execute(text(f"PRAGMA user_version = {SEEDED_VERSION}"))
    db.session.commit()
```

Kỹ thuật đáng chú ý:

- `csv.DictReader` đọc mỗi dòng thành `dict` theo tiêu đề cột. `row.get("x") or ""` an toàn khi thiếu cột.
- `importlib.resources.files(...)` đọc file **nằm trong package**: chạy đúng dù bạn khởi động app từ thư mục nào, và cả khi package được cài vào chỗ khác.
- **Vấn đề:** nếu chỉ "seed khi chưa có bộ thẻ nào", người dùng xoá hết bộ thẻ thì lần mở sau bộ mẫu lại hiện ra.
  **Giải pháp:** `PRAGMA user_version` là một số nguyên SQLite lưu sẵn trong file DB. Đặt nó = 1 sau lần seed đầu → "đã khởi tạo rồi, đừng làm nữa".

## Bước 5: Gọi seed trong `create_app`

> **Là gì?** Gọi hàm tạo dữ liệu mẫu ngay khi app khởi động.
>
> **Vì sao cần?** Hàm đã viết nhưng chưa ai gọi. Đặt trong `create_app` để chắc chắn chạy trước khi người dùng mở trang đầu tiên; bỏ qua khi test để test tự kiểm soát dữ liệu của mình.

Sửa khối `with app.app_context():` trong `__init__.py`:

```python
    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            from .seed import seed_sample_deck_once

            seed_sample_deck_once()
```

Khi chạy test (`TESTING=True`) thì không seed, để test tự kiểm soát dữ liệu.

## Bước 6: Trang chủ: `routes.py`

> **Là gì?** Route `/`: tính số thẻ, số thẻ đến hạn, số thẻ đã học của từng bộ rồi gửi sang template.
>
> **Vì sao cần?** Trang chủ trả lời câu hỏi quan trọng nhất của người học: "hôm nay cần ôn bao nhiêu?". Tính toán đặt ở Python (route), template chỉ hiển thị, để logic dễ đọc và dễ test.

Thay nội dung `routes.py` bằng:

```python
from flask import Blueprint, render_template

from .models import Card, Deck, utcnow

bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    now = utcnow()
    decks = [
        {
            "deck": d,
            "total": d.cards.count(),
            "due": d.due_count(now),
            "learned": d.cards.filter(Card.repetitions > 0).count(),
        }
        for d in Deck.query.order_by(Deck.name).all()
    ]
    total_due = sum(d["due"] for d in decks)
    first_due = next((d["deck"] for d in decks if d["due"]), None)
    return render_template("index.html", decks=decks, total_due=total_due, first_due=first_due)
```

- Route **chuẩn bị dữ liệu**, template **chỉ hiển thị**. Mỗi bộ thẻ kèm: tổng số thẻ, số đến hạn, số đã học.
- `next(..., None)`: lấy bộ thẻ đầu tiên có thẻ đến hạn (cho nút "Bắt đầu ôn"), không có thì `None`.
- `now` tính **một lần** rồi dùng lại, để mọi con số nhất quán trong cùng một request.

## Bước 7: Template tạm: `templates/index.html`

> **Là gì?** Template HTML hiển thị trang chủ (bản rút gọn).
>
> **Vì sao cần?** Cần thấy kết quả của route trong trình duyệt. Dùng bản rút gọn vì các trang ôn/quiz/quản lý chưa có; link tới trang chưa tồn tại sẽ làm Flask báo lỗi.

Bản tạm thời, **chưa có nút** dẫn tới trang ôn/quiz/quản lý (vì các route đó chưa tồn tại, `url_for` sẽ báo lỗi `BuildError`).
Bản đầy đủ ở cuối phần 08.

```html
{% extends "base.html" %}
{% block body_class %}home{% endblock %}
{% block content %}
<section class="today">
  {% if total_due %}
    <h1>Hôm nay cần ôn {{ total_due }} thẻ</h1>
  {% else %}
    <h1>Bạn đã ôn xong hôm nay</h1>
  {% endif %}
</section>

<section class="decks">
  <h2 class="section-title">Bộ thẻ</h2>
  {% for d in decks %}
    {% set pct = (100 * d.learned / d.total) | round | int if d.total else 0 %}
    <article class="deck">
      <div class="deck-info">
        <h3 class="deck-name">{{ d.deck.name }}</h3>
        {% if d.deck.description %}<p class="deck-desc">{{ d.deck.description }}</p>{% endif %}
        <div class="deck-progress">
          <div class="meter"><span style="width: {{ pct }}%"></span></div>
          <span class="deck-count">Đã học {{ d.learned }}/{{ d.total }} từ</span>
        </div>
      </div>
      <div class="deck-due"><span class="highlight">{{ d.due }} thẻ cần ôn</span></div>
    </article>
  {% else %}
    <p class="empty">Chưa có bộ thẻ nào.</p>
  {% endfor %}
</section>
{% endblock %}
```

`{% for %}...{% else %}` của Jinja: nhánh `else` chạy khi danh sách rỗng.

## ✅ Kiểm tra

```bash
uv run english-study --debug
```

Thấy "Hôm nay cần ôn 20 thẻ" và bộ "Từ vựng cơ bản". Tắt rồi chạy lại: **không** bị thêm bộ thứ hai.

Xem database thật (macOS):

```bash
sqlite3 ~/Library/Application\ Support/EnglishStudy/english_study.db "PRAGMA user_version; SELECT count(*) FROM card;"
```

```bash
git add . && git commit -m "Phần 05: layout, seed, trang chủ"
```

## 💬 Câu hỏi tự kiểm tra

- `{% extends %}` giúp tránh lặp code thế nào?
- Vì sao `{{ }}` tự escape HTML lại quan trọng?
- `PRAGMA user_version` giải quyết vấn đề gì?
