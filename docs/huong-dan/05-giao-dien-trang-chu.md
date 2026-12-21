# Phần 05: Dữ liệu mẫu và trang chủ

**Mục tiêu:** nạp sẵn bộ thẻ mẫu ở lần chạy đầu, trang chủ liệt kê các bộ thẻ và cho biết hôm nay cần ôn bao nhiêu thẻ.

> **Làm song song:** phần này làm được cùng lúc với 06, 07, 08, sau khi phần [04b](04b-khung-song-song.md) đã có trên `main`.
> `base.html`, `style.css` và cú pháp Jinja2 đã có ở phần 04b. Theo bảng sở hữu của 04b, phần này chỉ sửa
> `seed.py`, `data/sample_words.csv`, `templates/index.html`, khối seed trong `__init__.py` và thân hàm `index` trong `routes.py`.

> **Lưu ý:** phần này dùng `PRAGMA user_version`, chỉ có ở SQLite. Repo gốc hiện dùng bảng `app_meta` để chạy được cả MySQL, xem [phần 11b](11b-mysql-model-seed.md).

## Bước 1: Dữ liệu mẫu: `data/sample_words.csv`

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

## Bước 2: Nạp dữ liệu: `src/english_study/seed.py`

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

## Bước 3: Gọi seed trong `create_app`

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

## Bước 4: Trang chủ: `routes.py`

> **Là gì?** Route `/`: tính số thẻ, số thẻ đến hạn, số thẻ đã học của từng bộ rồi gửi sang template.
>
> **Vì sao cần?** Trang chủ trả lời câu hỏi quan trọng nhất của người học: "hôm nay cần ôn bao nhiêu?". Tính toán đặt ở Python (route), template chỉ hiển thị, để logic dễ đọc và dễ test.

Trong `routes.py`, thay stub `index` (đang `return todo("Trang chủ", "05")`) bằng hàm dưới đây.
Import đã có sẵn từ khung, **không sửa** dòng import và các hàm khác.

```python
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

## Bước 5: Template: `templates/index.html`

> **Là gì?** Template HTML hiển thị trang chủ: lời chào theo tình trạng ôn, danh sách bộ thẻ kèm tiến độ và các nút.
>
> **Vì sao cần?** Cần thấy kết quả của route trong trình duyệt. Nhờ stub ở phần 04b, các nút "Ôn thẻ", "Làm quiz", "Tạo bộ thẻ"
> đã dùng được `url_for` ngay, nên viết luôn bản đầy đủ. Bấm vào sẽ ra trang tạm cho tới khi phần 06, 07, 08 được gộp.

```html
{% extends "base.html" %}
{% block body_class %}home{% endblock %}
{% block content %}
<section class="today">
  {% if total_due %}
    <h1>Hôm nay cần ôn {{ total_due }} thẻ</h1>
    <p class="lead">Ôn đúng lúc sắp quên giúp nhớ từ lâu hơn. Mỗi lượt chỉ mất vài phút.</p>
    <a class="btn btn-ink btn-lg" href="{{ url_for('main.study', deck_id=first_due.id) }}">Bắt đầu ôn</a>
  {% elif decks %}
    <h1>Bạn đã ôn xong hôm nay</h1>
    <p class="lead">Không còn thẻ nào đến hạn. Làm một bài quiz hoặc thêm từ mới nếu muốn luyện thêm.</p>
  {% else %}
    <h1>Bắt đầu bằng một bộ thẻ</h1>
    <p class="lead">Gom những từ bạn muốn nhớ vào một bộ thẻ. App sẽ nhắc bạn ôn đúng lúc.</p>
    <a class="btn btn-ink btn-lg" href="{{ url_for('manage.new_deck') }}">Tạo bộ thẻ</a>
  {% endif %}
</section>

<section class="decks" aria-labelledby="decks-heading">
  <div class="decks-head">
    <h2 id="decks-heading" class="section-title">Bộ thẻ</h2>
    <a class="btn" href="{{ url_for('manage.new_deck') }}">Tạo bộ thẻ</a>
  </div>
  {% for d in decks %}
    {% set pct = (100 * d.learned / d.total) | round | int if d.total else 0 %}
    <article class="deck">
      <div class="deck-info">
        <h3 class="deck-name"><a href="{{ url_for('manage.deck', deck_id=d.deck.id) }}">{{ d.deck.name }}</a></h3>
        {% if d.deck.description %}<p class="deck-desc">{{ d.deck.description }}</p>{% endif %}
        <div class="deck-progress">
          <div class="meter" role="progressbar" aria-valuemin="0" aria-valuemax="{{ d.total }}"
               aria-valuenow="{{ d.learned }}" aria-label="Đã học">
            <span style="width: {{ pct }}%"></span>
          </div>
          <span class="deck-count">Đã học {{ d.learned }}/{{ d.total }} từ</span>
        </div>
      </div>
      <div class="deck-due">
        {% if not d.total %}
          <span class="quiet">Chưa có thẻ</span>
        {% elif d.due %}
          <span class="highlight">{{ d.due }} thẻ cần ôn</span>
        {% else %}
          <span class="quiet">Không có thẻ đến hạn</span>
        {% endif %}
      </div>
      <div class="deck-actions">
        {% if d.total %}
          <a class="btn {{ 'btn-ink' if d.due else '' }}" href="{{ url_for('main.study', deck_id=d.deck.id) }}">Ôn thẻ</a>
          <a class="btn" href="{{ url_for('main.quiz', deck_id=d.deck.id) }}">Làm quiz</a>
        {% else %}
          <a class="btn btn-ink" href="{{ url_for('manage.deck', deck_id=d.deck.id) }}">Thêm thẻ</a>
        {% endif %}
      </div>
    </article>
  {% else %}
    <p class="empty">Chưa có bộ thẻ nào. Tạo một bộ, ví dụ theo chủ đề hoặc theo giáo trình bạn đang học, rồi thêm từ vào.</p>
  {% endfor %}
</section>
{% endblock %}
```

- `{% for %}...{% else %}` của Jinja: nhánh `else` chạy khi danh sách rỗng.
- Trang chủ có **3 trạng thái**: có thẻ cần ôn / đã ôn xong / chưa có bộ thẻ nào. Thiết kế "trạng thái rỗng" (empty state)
  tốt giúp người mới biết phải làm gì.
- `role="progressbar"` + `aria-valuenow`: trình đọc màn hình đọc được thanh tiến độ.

## ✅ Kiểm tra

```bash
uv run english-study --debug
```

Thấy "Hôm nay cần ôn 20 thẻ" và bộ "Từ vựng cơ bản". Tắt rồi chạy lại: **không** bị thêm bộ thứ hai.
Bấm "Bắt đầu ôn", "Làm quiz" hay tên bộ thẻ: ra trang tạm "đang được làm ở phần 0x" (mã 501). Đó là đúng, vì các phần đó đang do người khác làm.

> Nếu bạn đã chạy lệnh tạo "dữ liệu thử" ở phần 04b trước đó, database đã có bộ thẻ nên seed sẽ **không** tạo bộ mẫu
> (xem giải thích `PRAGMA user_version` ở bước 2). Muốn thấy bộ mẫu, xoá file database rồi chạy lại.

Xem database thật (macOS):

```bash
sqlite3 ~/Library/Application\ Support/EnglishStudy/english_study.db "PRAGMA user_version; SELECT count(*) FROM card;"
```

```bash
git add . && git commit -m "Phần 05: seed, trang chủ"
```

## 💬 Câu hỏi tự kiểm tra

- `PRAGMA user_version` giải quyết vấn đề gì?
- Vì sao tính số liệu trong route thay vì trong template?
- Trang chủ có những trạng thái nào, và vì sao cần thiết kế trạng thái rỗng?
