# Phần 04b: Khung chung để làm song song phần 05–08

**Mục tiêu:** một người dựng sẵn "bộ khung" (layout, CSS, các route tạm) rồi đẩy lên `main`. Sau đó 4 thành viên làm phần 05, 06, 07, 08 **cùng lúc**, mỗi người một nhánh. Không ai phải chờ ai, và khi gộp lại thì không bị conflict.

## Vì sao cần phần này?

Nếu làm thẳng phần 05–08 thì phần sau phụ thuộc phần trước:

| Phần | Cần thứ gì từ phần khác | Thiếu thì lỗi gì |
|------|--------------------------|------------------|
| 06 | `base.html` (05), filter `humanize` | `TemplateNotFound` |
| 07 | `manage.deck` (06), filter `humanize` | `BuildError` khi `url_for` |
| 08 | `manage.deck` (06), `main.study` (07) | `BuildError` |
| 05 | Nút "Ôn thẻ", "Làm quiz", "Tạo bộ thẻ" trên trang chủ cần route của 06, 07, 08 | `BuildError` |

`url_for('main.study', ...)` chỉ sinh được URL khi route `main.study` **đã được đăng ký**. Ý tưởng của phần này:

1. **Đăng ký trước mọi route** với đúng tên và URL cuối cùng, nhưng thân hàm chỉ trả về một trang "đang xây dựng". Cách làm này gọi là **stub** (hàm giữ chỗ).
2. **Chia quyền sở hữu file**: mỗi phần chỉ sửa file và đoạn code của mình, nhờ vậy git gộp tự động được.

Mỗi thành viên thay stub của mình bằng code thật. Link sang phần chưa xong vẫn bấm được, chỉ hiện trang "đang làm ở phần 0x".

> **Người làm:** 1 người, sau khi phần 04 đã xong. Cả nhóm nên **đọc** phần này, vì đây là "hợp đồng" chung.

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
> **Vì sao cần?** Mọi trang đều có chung phần đầu và CSS. Viết một lần rồi cho các trang khác kế thừa, khỏi lặp lại HTML; sửa thanh trên cùng một chỗ là mọi trang đổi theo. Cả 4 phần đều kế thừa file này, nên nó phải có trước.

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
> **Vì sao cần?** HTML chỉ có cấu trúc; thiếu CSS app vẫn chạy nhưng khó dùng. Tách CSS ra file riêng để trình bày độc lập với nội dung và trình duyệt lưu cache cho nhanh. File này đã chứa sẵn kiểu cho **mọi** trang (trang chủ, quản lý, ôn thẻ, quiz), nên 4 phần sau không ai phải sửa nó.

File CSS gốc dài ~630 dòng, chủ yếu là trang trí. **Hãy copy nguyên file** `src/english_study/static/style.css`
từ repo gốc sang, rồi đọc lướt để hiểu các kỹ thuật sau (đủ để trình bày):

1. **Biến CSS** (custom properties) trong `:root`: `--ink`, `--card`, `--highlight`... Đổi màu cả app ở một chỗ.
2. **Dark mode tự động**: `@media (prefers-color-scheme: dark) { :root { ...màu tối... } }` chỉ cần ghi đè biến.
3. **Thang chữ** `--fs-sm ... --fs-hero` theo tỉ lệ ~1.25; `clamp()` cho chữ to co giãn theo cửa sổ.
4. **Giấy kẻ dòng** của thẻ vẽ bằng `linear-gradient` + `repeating-linear-gradient`, không cần ảnh.
5. **Responsive**: `@media (max-width: ...)` đổi bố cục khi cửa sổ hẹp.
6. **Giảm chuyển động**: `@media (prefers-reduced-motion: reduce)` tắt hiệu ứng cho người nhạy cảm.

Phần lật thẻ 3D sẽ giải thích kỹ ở phần 07.

## Bước 3: Trang tạm: `src/english_study/placeholder.py`

> **Là gì?** Một hàm `todo()` trả về trang "đang xây dựng" kèm mã HTTP **501 Not Implemented**.
>
> **Vì sao cần?** Các stub ở bước 4 và 5 cần trả về thứ gì đó. Trang tạm vẫn kế thừa `base.html` nên nhìn đúng giao diện, và báo rõ phần nào đang làm trang này. File này **chỉ sống trong giai đoạn làm song song**, sẽ bị xoá ở phần 08b.

```python
"""Temporary page for routes not built yet. Deleted in part 08b."""

from flask import render_template_string

PAGE = """{% extends "base.html" %}
{% block content %}
<section class="done">
  <h1>{{ title }}</h1>
  <p class="lead">Trang này đang được làm ở phần {{ part }}.</p>
  <a class="btn" href="{{ url_for('main.index') }}">Về trang chủ</a>
</section>
{% endblock %}"""


def todo(title: str, part: str):
    return render_template_string(PAGE, title=title, part=part), 501
```

- `render_template_string`: giống `render_template` nhưng nhận template là chuỗi, khỏi tạo thêm file `.html` chỉ để xoá sau.
- Trả về tuple `(nội dung, mã)`: Flask dùng số thứ hai làm mã trạng thái HTTP. 501 nghĩa là "server chưa làm chức năng này".

## Bước 4: Khung `routes.py`

> **Là gì?** File `routes.py` với đầy đủ import, filter `humanize`, và **stub cho mọi route của blueprint `main`**.
>
> **Vì sao cần?** Ba phần 05, 07, 08 cùng thêm route vào file này. Nếu mỗi người tự thêm import và route vào cuối file thì chắc chắn conflict. Dựng sẵn khung, mỗi người chỉ thay **thân hàm của mình** ở đúng chỗ, nên git gộp tự động được.

Thay toàn bộ nội dung `routes.py` bằng:

```python
from flask import Blueprint, abort, redirect, render_template, request, url_for  # noqa: F401

from . import srs
from .models import Card, Deck, db, utcnow  # noqa: F401
from .placeholder import todo

bp = Blueprint("main", __name__)


@bp.app_template_filter("humanize")
def humanize_filter(delta):
    return srs.humanize(delta)


@bp.get("/")
def index():
    return todo("Trang chủ", "05")


# ---------- Flashcards ----------


@bp.get("/decks/<int:deck_id>/study")
def study(deck_id: int):
    return todo("Ôn flashcard", "07")


@bp.post("/cards/<int:card_id>/review")
def review(card_id: int):
    return todo("Ôn flashcard", "07")


# ---------- Quiz ----------


@bp.get("/decks/<int:deck_id>/quiz")
def quiz(deck_id: int):
    return todo("Quiz", "08")


@bp.post("/decks/<int:deck_id>/quiz")
def grade_quiz(deck_id: int):
    return todo("Quiz", "08")
```

Giải thích:

- **Import đầy đủ ngay từ đầu**: đây là mọi thứ mà phần 05, 07, 08 sẽ dùng. Nhờ vậy không ai phải sửa dòng import, tránh conflict ở đầu file. Riêng `from .quiz import build_quiz` do phần 08 thêm, vì lúc này chưa có `quiz.py`.
- `# noqa: F401`: bảo `ruff` bỏ qua lỗi "import chưa dùng" trong lúc các hàm còn là stub. **Đừng chạy `ruff check --fix`** trước phần 08b, vì nó sẽ xoá các import này. Phần 08b sẽ gỡ `noqa`.
- **Filter `humanize`** đổi khoảng thời gian thành chữ như "6 ngày". Template không gọi được hàm Python tuỳ ý, nên ta đăng ký `srs.humanize()` (phần 04) thành filter. `app_template_filter` đăng ký cho **mọi** template của app, dùng như `{{ (card.due - now) | humanize }}`. Phần 06 và 07 đều cần filter này, nên nó nằm ở khung chung.
- Tên hàm và URL của stub **phải đúng như bản cuối**, vì `url_for('main.study', deck_id=...)` tìm theo tên hàm.

## Bước 5: Khung `manage.py`

> **Là gì?** Blueprint `manage` với stub cho 8 route quản lý bộ thẻ và thẻ.
>
> **Vì sao cần?** Trang chủ (05), trang ôn (07) và quiz (08) đều có link tới trang bộ thẻ `manage.deck`. Có stub thì link đó dùng được ngay. Phần 06 sẽ **thay toàn bộ file** này, và chỉ phần 06 đụng vào nó.

Tạo `src/english_study/manage.py`:

```python
"""Creating, editing and deleting decks and cards."""

from flask import Blueprint

from .placeholder import todo

bp = Blueprint("manage", __name__)


@bp.route("/decks/new", methods=["GET", "POST"])
def new_deck():
    return todo("Tạo bộ thẻ", "06")


@bp.get("/decks/<int:deck_id>")
def deck(deck_id: int):
    return todo("Trang bộ thẻ", "06")


@bp.route("/decks/<int:deck_id>/edit", methods=["GET", "POST"])
def edit_deck(deck_id: int):
    return todo("Sửa bộ thẻ", "06")


@bp.route("/decks/<int:deck_id>/delete", methods=["GET", "POST"])
def delete_deck(deck_id: int):
    return todo("Xoá bộ thẻ", "06")


@bp.post("/decks/<int:deck_id>/cards")
def add_card(deck_id: int):
    return todo("Thêm thẻ", "06")


@bp.route("/cards/<int:card_id>/edit", methods=["GET", "POST"])
def edit_card(card_id: int):
    return todo("Sửa thẻ", "06")


@bp.post("/cards/<int:card_id>/reset")
def reset_card(card_id: int):
    return todo("Học lại thẻ", "06")


@bp.post("/cards/<int:card_id>/delete")
def delete_card(card_id: int):
    return todo("Xoá thẻ", "06")
```

## Bước 6: Đăng ký blueprint trong `__init__.py`

> **Là gì?** Khai báo blueprint `manage` với app.
>
> **Vì sao cần?** Blueprint chỉ là nhóm route nằm im; chưa đăng ký thì Flask không biết các URL `/decks/...` tồn tại. Đăng ký ngay ở khung để phần 06 không phải sửa `__init__.py`, vì phần 05 cũng sửa file này.

Sửa đoạn đăng ký blueprint trong `create_app`:

```python
    from .manage import bp as manage_bp
    from .routes import bp

    app.register_blueprint(bp)
    app.register_blueprint(manage_bp)
```

## Bước 7: Hợp đồng chung của nhóm

> **Là gì?** Bảng ai sở hữu file nào, và danh sách tên route cố định.
>
> **Vì sao cần?** Git chỉ gộp tự động được khi hai nhánh **không sửa cùng một chỗ**. Bảng này là cam kết để giữ điều đó.

### Ai sửa file nào

| Phần | Được tạo / sửa | Ghi chú |
|------|----------------|---------|
| **05** | `seed.py`, `data/sample_words.csv`, `templates/index.html` | |
| | `__init__.py` | **Chỉ** thêm khối gọi seed |
| | `routes.py` | **Chỉ** thân hàm `index` |
| **06** | `manage.py` (thay toàn bộ), `templates/_forms.html`, `deck_form.html`, `deck_delete.html`, `deck.html`, `card_form.html` | |
| **07** | `templates/study.html` | |
| | `routes.py` | **Chỉ** `GRADE_LABELS` (dưới dòng `bp = ...`) và thân hàm `study`, `review` |
| **08** | `quiz.py`, `tests/test_quiz.py`, `templates/quiz.html`, `quiz_result.html` | |
| | `routes.py` | **Chỉ** dòng `from .quiz import build_quiz` và thân hàm `quiz`, `grade_quiz` |

**Không ai sửa** `base.html`, `style.css`, `placeholder.py` trong giai đoạn song song. Muốn đổi thì báo nhóm, để dành đến phần 08b.

### Tên route (endpoint) dùng trong `url_for`

| Endpoint | URL | Phần làm |
|----------|-----|----------|
| `main.index` | `/` | 05 |
| `manage.new_deck` | `/decks/new` | 06 |
| `manage.deck` | `/decks/<deck_id>` | 06 |
| `manage.edit_deck`, `manage.delete_deck` | `/decks/<deck_id>/edit`, `/delete` | 06 |
| `manage.add_card` | `/decks/<deck_id>/cards` (POST) | 06 |
| `manage.edit_card`, `manage.reset_card`, `manage.delete_card` | `/cards/<card_id>/...` | 06 |
| `main.study` | `/decks/<deck_id>/study` | 07 |
| `main.review` | `/cards/<card_id>/review` (POST) | 07 |
| `main.quiz`, `main.grade_quiz` | `/decks/<deck_id>/quiz` (GET, POST) | 08 |

Mỗi phần cứ dùng `url_for` tới endpoint của phần khác **như thể nó đã xong**.

## Bước 8: Dữ liệu thử cho từng nhánh

> **Là gì?** Lệnh tạo nhanh một bộ thẻ 5 từ trong database.
>
> **Vì sao cần?** Dữ liệu mẫu do phần 05 làm, form thêm thẻ do phần 06 làm. Người làm 07, 08 không chờ được hai phần đó, nên cần một cách tự tạo dữ liệu để thử.

```bash
uv run python -c "
from english_study import create_app
from english_study.models import Card, Deck, db

app = create_app()
with app.app_context():
    d = Deck(name='Thử nghiệm')
    db.session.add(d)
    for w, m in [('apple', 'quả táo'), ('book', 'quyển sách'), ('cat', 'con mèo'),
                 ('dog', 'con chó'), ('egg', 'quả trứng')]:
        db.session.add(Card(deck=d, word=w, meaning=m))
    db.session.commit()
    print('Đã tạo bộ thẻ id =', d.id)
"
```

Chạy **một lần** là đủ, vì tên bộ thẻ là duy nhất và chạy lại sẽ báo `IntegrityError`. Ghi nhớ `id` được in ra để mở `/decks/<id>/study` hoặc `/decks/<id>/quiz`.

## ✅ Kiểm tra

```bash
uv run english-study --debug
```

Mở http://127.0.0.1:5000 → thấy thanh trên cùng "English Study" và trang "Trang chủ: đang được làm ở phần 05". Thử `/decks/new`, `/decks/1/study`: cũng là trang tạm.

```bash
uv run pytest      # test của phần 04 vẫn xanh
git add . && git commit -m "Phần 04b: khung chung để làm song song" && git push
```

## Bắt đầu làm song song

Mỗi thành viên lấy bản mới nhất rồi tạo nhánh riêng:

```bash
git switch main && git pull
git switch -c phan-05-trang-chu      # hoặc phan-06-quan-ly, phan-07-on-the, phan-08-quiz
```

Làm xong phần của mình thì commit, đẩy nhánh lên (`git push -u origin <tên-nhánh>`), rồi chờ phần 08b để gộp.

## 🧠 Ghi nhớ

- **Stub** = hàm giữ chỗ có đúng tên và chữ ký thật. Nhờ stub, code phụ thuộc (link, `url_for`) chạy được trước khi phần thật xong.
- Thống nhất **giao diện giữa các phần** (tên route, URL) trước, rồi mới chia việc. Đây là cách các nhóm phần mềm thật làm song song.
- Git gộp tự động khi hai nhánh sửa **những chỗ khác nhau**; chia quyền sở hữu file là cách rẻ nhất để tránh conflict.

## 💬 Câu hỏi tự kiểm tra

- Vì sao `url_for('main.study', ...)` báo `BuildError` nếu chưa có hàm `study`, kể cả khi không ai bấm vào link?
- Vì sao khung `routes.py` import sẵn cả những thứ chưa dùng?
- Mã 501 khác 404 thế nào?
