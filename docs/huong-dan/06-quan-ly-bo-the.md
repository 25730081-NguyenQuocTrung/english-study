# Phần 06: Quản lý bộ thẻ và thẻ (CRUD)

**Mục tiêu:** tạo/sửa/xoá bộ thẻ, thêm/sửa/xoá/đặt lại thẻ, có kiểm tra dữ liệu và thông báo lỗi rõ ràng.

## Kiến thức trước khi làm

- **CRUD** = Create, Read, Update, Delete.
- **GET** để xem (không thay đổi dữ liệu), **POST** để thay đổi dữ liệu. Không bao giờ xoá bằng link GET (trình duyệt/bot có thể tự mở link).
- **Post/Redirect/Get (PRG)**: POST thành công → `redirect` sang trang GET. Nhấn F5 không gửi lại form.
- Khi **lỗi**: không redirect, render lại form **giữ nguyên chữ đã gõ** và trả mã **422** (Unprocessable Entity).
- **flash()**: lưu thông báo vào session (cookie đã ký bằng `SECRET_KEY`), hiển thị ở request tiếp theo rồi tự mất.

Bảng route của phần này:

| Method | URL | Hàm | Việc |
|--------|-----|-----|------|
| GET/POST | `/decks/new` | `new_deck` | Form tạo bộ thẻ |
| GET | `/decks/<id>` | `deck` | Trang bộ thẻ: form thêm thẻ + danh sách thẻ |
| GET/POST | `/decks/<id>/edit` | `edit_deck` | Đổi tên, mô tả |
| GET/POST | `/decks/<id>/delete` | `delete_deck` | GET = trang xác nhận, POST = xoá |
| POST | `/decks/<id>/cards` | `add_card` | Thêm thẻ |
| GET/POST | `/cards/<id>/edit` | `edit_card` | Sửa thẻ |
| POST | `/cards/<id>/reset` | `reset_card` | Học lại thẻ từ đầu |
| POST | `/cards/<id>/delete` | `delete_card` | Xoá thẻ |

## Bước 1: Filter `humanize` cho template

> **Là gì?** Filter Jinja tự viết, đổi khoảng thời gian thành chữ dễ đọc như "6 ngày".
>
> **Vì sao cần?** Template không gọi được hàm Python tuỳ ý. Đăng ký thành filter để mọi template dùng được, và dùng lại `humanize()` đã viết, đã test ở phần 04 thay vì viết lại.

Trang quản lý cần hiện "ôn sau 6 ngày". Thêm vào `routes.py` (sau dòng `bp = Blueprint(...)`), và thêm `from . import srs` ở đầu file:

```python
@bp.app_template_filter("humanize")
def humanize_filter(delta):
    return srs.humanize(delta)
```

`app_template_filter` đăng ký filter cho **mọi** template của app, dùng như `{{ (card.due - now) | humanize }}`.

## Bước 2: `src/english_study/manage.py`

> **Là gì?** Blueprint `manage` chứa toàn bộ route tạo/sửa/xoá bộ thẻ và thẻ, cùng các hàm kiểm tra dữ liệu nhập.
>
> **Vì sao cần?** Không có phần này người dùng chỉ học được bộ mẫu. Dữ liệu từ form có thể trống, quá dài, trùng; phải kiểm tra ở server trước khi lưu, vì kiểm tra ở trình duyệt có thể bị bỏ qua. Tách khỏi `routes.py` để mỗi file một nhiệm vụ: học và quản lý.

```python
"""Creating, editing and deleting decks and cards."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import func

from .models import Card, Deck, db, utcnow

bp = Blueprint("manage", __name__)

DECK_NAME_MAX = 120
CARD_LIMITS = {"word": 200, "meaning": 500, "phonetic": 200, "example": 1000}


# ---------- Validation ----------


def _clean(form, field: str) -> str:
    return " ".join((form.get(field) or "").split())  # trim + collapse whitespace


def validate_deck(form, deck: Deck | None = None) -> tuple[dict, dict]:
    data = {"name": _clean(form, "name"), "description": (form.get("description") or "").strip()}
    errors = {}
    if not data["name"]:
        errors["name"] = "Nhập tên bộ thẻ."
    elif len(data["name"]) > DECK_NAME_MAX:
        errors["name"] = f"Tên bộ thẻ tối đa {DECK_NAME_MAX} ký tự."
    else:
        q = Deck.query.filter(func.lower(Deck.name) == data["name"].lower())
        if deck is not None:
            q = q.filter(Deck.id != deck.id)
        if q.first():
            errors["name"] = "Đã có bộ thẻ trùng tên. Chọn tên khác."
    return data, errors


def validate_card(form, deck: Deck, card: Card | None = None) -> tuple[dict, dict]:
    data = {f: _clean(form, f) for f in ("word", "meaning", "phonetic")}
    data["example"] = (form.get("example") or "").strip()
    errors = {}
    if not data["word"]:
        errors["word"] = "Nhập từ tiếng Anh."
    if not data["meaning"]:
        errors["meaning"] = "Nhập nghĩa của từ."
    for field, limit in CARD_LIMITS.items():
        if field not in errors and len(data[field]) > limit:
            errors[field] = f"Tối đa {limit} ký tự."
    if "word" not in errors:
        q = deck.cards.filter(func.lower(Card.word) == data["word"].lower())
        if card is not None:
            q = q.filter(Card.id != card.id)
        if q.first():
            errors["word"] = f"“{data['word']}” đã có trong bộ thẻ này."
    return data, errors


# ---------- Decks ----------


@bp.route("/decks/new", methods=["GET", "POST"])
def new_deck():
    data, errors = {}, {}
    if request.method == "POST":
        data, errors = validate_deck(request.form)
        if not errors:
            deck = Deck(**data)
            db.session.add(deck)
            db.session.commit()
            flash(f"Đã tạo bộ thẻ “{deck.name}”. Thêm thẻ đầu tiên bên dưới.")
            return redirect(url_for("manage.deck", deck_id=deck.id))
    return render_template("deck_form.html", deck=None, data=data, errors=errors)


@bp.get("/decks/<int:deck_id>")
def deck(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    return _render_deck(deck, data={}, errors={})


def _render_deck(deck: Deck, data: dict, errors: dict, status: int = 200):
    cards = deck.cards.order_by(Card.id.desc()).all()  # newest first: see what you just added
    return (
        render_template(
            "deck.html", deck=deck, cards=cards, now=utcnow(), data=data, errors=errors
        ),
        status,
    )


@bp.route("/decks/<int:deck_id>/edit", methods=["GET", "POST"])
def edit_deck(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    data = {"name": deck.name, "description": deck.description or ""}
    errors = {}
    if request.method == "POST":
        data, errors = validate_deck(request.form, deck)
        if not errors:
            deck.name, deck.description = data["name"], data["description"]
            db.session.commit()
            flash("Đã lưu thay đổi bộ thẻ.")
            return redirect(url_for("manage.deck", deck_id=deck.id))
    return render_template("deck_form.html", deck=deck, data=data, errors=errors)


@bp.route("/decks/<int:deck_id>/delete", methods=["GET", "POST"])
def delete_deck(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    if request.method == "POST":
        name = deck.name
        Card.query.filter_by(deck_id=deck.id).delete()
        db.session.delete(deck)
        db.session.commit()
        flash(f"Đã xoá bộ thẻ “{name}”.")
        return redirect(url_for("main.index"))
    return render_template("deck_delete.html", deck=deck, card_count=deck.cards.count())


# ---------- Cards ----------


@bp.post("/decks/<int:deck_id>/cards")
def add_card(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    data, errors = validate_card(request.form, deck)
    if errors:
        return _render_deck(deck, data=data, errors=errors, status=422)
    db.session.add(Card(deck=deck, **data))
    db.session.commit()
    flash(f"Đã thêm “{data['word']}”.")
    return redirect(url_for("manage.deck", deck_id=deck.id) + "#add-card")


@bp.route("/cards/<int:card_id>/edit", methods=["GET", "POST"])
def edit_card(card_id: int):
    card = db.get_or_404(Card, card_id)
    data = {f: getattr(card, f) or "" for f in CARD_LIMITS}
    errors = {}
    if request.method == "POST":
        data, errors = validate_card(request.form, card.deck, card)
        if not errors:
            for field, value in data.items():  # content only: review progress is kept
                setattr(card, field, value)
            db.session.commit()
            flash(f"Đã lưu thẻ “{card.word}”.")
            return redirect(url_for("manage.deck", deck_id=card.deck_id))
    return render_template("card_form.html", card=card, data=data, errors=errors, now=utcnow())


@bp.post("/cards/<int:card_id>/reset")
def reset_card(card_id: int):
    card = db.get_or_404(Card, card_id)
    card.ease, card.interval_days, card.repetitions, card.due = 2.5, 0, 0, utcnow()
    db.session.commit()
    flash(f"“{card.word}” sẽ được học lại từ đầu và đến hạn ôn ngay.")
    return redirect(url_for("manage.edit_card", card_id=card.id))


@bp.post("/cards/<int:card_id>/delete")
def delete_card(card_id: int):
    card = db.get_or_404(Card, card_id)
    deck_id, word = card.deck_id, card.word
    db.session.delete(card)
    db.session.commit()
    flash(f"Đã xoá thẻ “{word}”.")
    return redirect(url_for("manage.deck", deck_id=deck_id))
```

Những điểm then chốt:

1. **Validate trả về `(data, errors)`**: `data` là dữ liệu đã làm sạch (để lưu hoặc điền lại form), `errors` là `dict` tên trường → thông báo. Rỗng = hợp lệ.
2. `_clean`: `"  IELTS   Writing "` → `"IELTS Writing"` (bỏ khoảng trắng thừa).
3. **Trùng tên không phân biệt hoa/thường**: `func.lower(Deck.name) == ...lower()` chạy `LOWER()` trong SQL.
4. Khi **sửa**, loại chính nó ra (`Deck.id != deck.id`) để đổi "test" → "TEST" vẫn hợp lệ.
5. Từ trùng chỉ xét **trong cùng bộ thẻ** (`deck.cards.filter(...)`): "apple" có thể có ở hai bộ khác nhau.
6. `db.get_or_404(Model, id)`: không tìm thấy → trang 404, khỏi viết `if`.
7. `<int:deck_id>`: **converter** của Flask, chỉ khớp số và tự đổi sang `int`.
8. `Deck(**data)`: giải nén dict thành tham số từ khoá.
9. **Sửa thẻ giữ tiến độ ôn**: chỉ ghi 4 trường nội dung (`CARD_LIMITS`), không đụng `ease/due...`.
10. **Xoá bộ thẻ**: xoá thẻ bằng một câu `DELETE` trước (do `lazy="dynamic"` nên cascade của ORM không tự áp dụng cho bulk), rồi xoá bộ.
11. `+ "#add-card"`: redirect về đúng vị trí form để thêm liên tục.

## Bước 3: Đăng ký blueprint trong `__init__.py`

> **Là gì?** Khai báo blueprint mới với app.
>
> **Vì sao cần?** Blueprint chỉ là nhóm route nằm im; chưa đăng ký thì Flask không biết các URL `/decks/...` tồn tại và trả về 404.

```python
    from .manage import bp as manage_bp
    from .routes import bp

    app.register_blueprint(bp)
    app.register_blueprint(manage_bp)
```

## Bước 4: Macro form dùng chung: `templates/_forms.html`

> **Là gì?** Macro Jinja sinh HTML cho một ô nhập: nhãn, ô nhập, thông báo lỗi.
>
> **Vì sao cần?** App có nhiều form với cùng kiểu ô nhập. Viết một lần trong macro đảm bảo mọi ô hiển thị lỗi, giữ chữ đã gõ, hỗ trợ trình đọc màn hình giống nhau; sửa một chỗ áp dụng mọi nơi.

Macro Jinja giống **hàm** sinh HTML: viết một lần, dùng ở nhiều form.

```html
{% macro field(name, label, data, errors, hint="", maxlength=None, required=False,
                textarea=False, autofocus=False, placeholder="", lang=None) %}
  {% set err = errors.get(name) %}
  <div class="field{% if err %} has-error{% endif %}">
    <label for="f-{{ name }}">{{ label }}{% if not required %} <span class="optional">(không bắt buộc)</span>{% endif %}</label>
    {% if textarea %}
      <textarea id="f-{{ name }}" name="{{ name }}" rows="2"
        {% if maxlength %}maxlength="{{ maxlength }}"{% endif %}
        {% if placeholder %}placeholder="{{ placeholder }}"{% endif %}
        {% if lang %}lang="{{ lang }}"{% endif %}
        {% if err %}aria-invalid="true" aria-describedby="e-{{ name }}"{% elif hint %}aria-describedby="h-{{ name }}"{% endif %}
        {% if autofocus %}autofocus{% endif %}>{{ data.get(name, "") }}</textarea>
    {% else %}
      <input id="f-{{ name }}" name="{{ name }}" type="text" value="{{ data.get(name, '') }}"
        autocomplete="off" spellcheck="{{ 'true' if lang == 'en' else 'false' }}"
        {% if maxlength %}maxlength="{{ maxlength }}"{% endif %}
        {% if placeholder %}placeholder="{{ placeholder }}"{% endif %}
        {% if lang %}lang="{{ lang }}"{% endif %}
        {% if required %}required{% endif %}
        {% if err %}aria-invalid="true" aria-describedby="e-{{ name }}"{% elif hint %}aria-describedby="h-{{ name }}"{% endif %}
        {% if autofocus %}autofocus{% endif %}>
    {% endif %}
    {% if err %}
      <p class="field-error" id="e-{{ name }}">{{ err }}</p>
    {% elif hint %}
      <p class="field-hint" id="h-{{ name }}">{{ hint }}</p>
    {% endif %}
  </div>
{% endmacro %}

{% macro card_fields(data, errors, autofocus_word=False) %}
  <div class="card-fields">
    {{ field("word", "Từ tiếng Anh", data, errors, required=True, maxlength=200,
             autofocus=autofocus_word or errors.get("word"), placeholder="abandon", lang="en") }}
    {{ field("phonetic", "Phiên âm", data, errors, maxlength=200, placeholder="/əˈbæn.dən/") }}
    {{ field("meaning", "Nghĩa", data, errors, required=True, maxlength=500,
             autofocus=errors.get("meaning") and not errors.get("word"), placeholder="từ bỏ") }}
    {{ field("example", "Câu ví dụ", data, errors, textarea=True, maxlength=1000,
             placeholder="They had to abandon the car in the snow.", lang="en") }}
  </div>
{% endmacro %}
```

- `value="{{ data.get(name, '') }}"`: điền lại chữ người dùng đã gõ khi có lỗi.
- `aria-invalid` + `aria-describedby`: trình đọc màn hình đọc được thông báo lỗi gắn với ô.
- `autofocus` vào ô **bị lỗi đầu tiên**.
- `maxlength` ở HTML chỉ là tiện ích; server vẫn kiểm tra lại (không tin trình duyệt).

## Bước 5: Các template quản lý

> **Là gì?** Các trang giao diện: form bộ thẻ, trang bộ thẻ (thêm thẻ + danh sách), trang xác nhận xoá, form sửa thẻ.
>
> **Vì sao cần?** Route chỉ xử lý dữ liệu; người dùng cần giao diện để nhập. Trang xác nhận xoá tồn tại vì xoá không hoàn tác được, phải cho người dùng cơ hội đổi ý.

`templates/deck_form.html` (dùng chung cho tạo và sửa, phân biệt bằng `deck` có hay không):

```html
{% extends "base.html" %}
{% from "_forms.html" import field %}
{% block title %}{{ "Sửa bộ thẻ" if deck else "Tạo bộ thẻ" }}{% endblock %}
{% block body_class %}manage{% endblock %}
{% block topbar %}
  <span class="topbar-context">{{ deck.name if deck else "Bộ thẻ mới" }}</span>
{% endblock %}
{% block content %}
<form method="post" class="narrow-form" novalidate>
  <h1>{{ "Sửa bộ thẻ" if deck else "Tạo bộ thẻ" }}</h1>
  {{ field("name", "Tên bộ thẻ", data, errors, required=True, maxlength=120, autofocus=True,
           placeholder="Ví dụ: IELTS chủ đề môi trường") }}
  {{ field("description", "Mô tả", data, errors, textarea=True,
           hint="Hiện dưới tên bộ thẻ ở trang chủ.") }}
  <div class="form-actions">
    <button class="btn btn-ink" type="submit">{{ "Lưu thay đổi" if deck else "Tạo bộ thẻ" }}</button>
    <a class="btn" href="{{ url_for('manage.deck', deck_id=deck.id) if deck else url_for('main.index') }}">Huỷ</a>
  </div>
</form>
{% endblock %}
```

> `novalidate` tắt kiểm tra của trình duyệt để thông báo lỗi tiếng Việt từ server luôn hiển thị thống nhất.

`templates/deck_delete.html` (trang xác nhận trước khi xoá):

```html
{% extends "base.html" %}
{% block title %}Xoá bộ thẻ{% endblock %}
{% block body_class %}manage{% endblock %}
{% block topbar %}<span class="topbar-context">{{ deck.name }}</span>{% endblock %}
{% block content %}
<form method="post" class="narrow-form">
  <h1>Xoá bộ thẻ “{{ deck.name }}”?</h1>
  <p class="lead">
    {% if card_count %}{{ card_count }} thẻ trong bộ và toàn bộ tiến độ ôn của chúng cũng bị xoá.
    {% else %}Bộ thẻ này chưa có thẻ nào.{% endif %}
    Không thể hoàn tác.
  </p>
  <div class="form-actions">
    <button class="btn btn-danger" type="submit">Xoá bộ thẻ</button>
    <a class="btn" href="{{ url_for('manage.deck', deck_id=deck.id) }}">Giữ lại</a>
  </div>
</form>
{% endblock %}
```

`templates/deck.html`: **tạm thời bỏ** khối nút "Ôn thẻ / Làm quiz" (thêm ở phần 07, 08):

```html
{% extends "base.html" %}
{% from "_forms.html" import card_fields %}
{% block title %}{{ deck.name }}: quản lý thẻ{% endblock %}
{% block body_class %}manage{% endblock %}
{% block topbar %}<span class="topbar-context">{{ deck.name }}</span>{% endblock %}
{% block content %}
<section class="deck-head">
  <div>
    <h1>{{ deck.name }}</h1>
    {% if deck.description %}<p class="lead">{{ deck.description }}</p>{% endif %}
    <p class="deck-head-links">
      <a href="{{ url_for('manage.edit_deck', deck_id=deck.id) }}">Đổi tên, mô tả</a>
      <a href="{{ url_for('manage.delete_deck', deck_id=deck.id) }}" class="danger-link">Xoá bộ thẻ</a>
    </p>
  </div>
  {# TODO phần 07-08: nút Ôn thẻ / Làm quiz đặt ở đây #}
</section>

<form method="post" action="{{ url_for('manage.add_card', deck_id=deck.id) }}"
      class="add-card" id="add-card" novalidate>
  <h2 class="form-title">Thêm thẻ mới</h2>
  {{ card_fields(data, errors, autofocus_word=not errors) }}
  <div class="form-actions">
    <button class="btn btn-ink" type="submit">Thêm thẻ</button>
    <span class="field-hint">Nhấn <kbd>Enter</kbd> để thêm nhanh, <kbd>Shift</kbd>+<kbd>Enter</kbd> để xuống dòng trong câu ví dụ</span>
  </div>
</form>

<section class="card-list" aria-labelledby="cards-heading">
  <h2 id="cards-heading" class="section-title">{{ cards|length }} thẻ trong bộ, mới thêm ở trên cùng</h2>
  {% if cards %}
    <ul class="cards">
      {% for c in cards %}
        <li class="card-row">
          <span class="card-row-word" lang="en">{{ c.word }}{% if c.phonetic %} <span class="phonetic-inline">{{ c.phonetic }}</span>{% endif %}</span>
          <span class="card-row-meaning">{{ c.meaning }}</span>
          <span class="card-row-status">
            {% if c.due <= now %}<span class="highlight">Đến hạn</span>
            {% else %}ôn sau {{ (c.due - now) | humanize }}{% endif %}
          </span>
          <a class="card-row-edit" href="{{ url_for('manage.edit_card', card_id=c.id) }}"
             aria-label="Sửa thẻ {{ c.word }}">Sửa</a>
        </li>
      {% endfor %}
    </ul>
  {% else %}
    <p class="empty">Bộ thẻ còn trống. Thêm vài từ ở form phía trên rồi bắt đầu ôn.</p>
  {% endif %}
</section>
{% endblock %}

{% block scripts %}
<script>
  // Enter in the example box adds the card too; Shift+Enter keeps a newline.
  document.getElementById("f-example").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      e.target.form.requestSubmit();
    }
  });
</script>
{% endblock %}
```

- `{# ... #}` là comment Jinja (không xuất ra HTML).
- JS: trong ô ví dụ (textarea) Enter thường xuống dòng; ở đây Enter = gửi form, Shift+Enter = xuống dòng.
  `e.isComposing` tránh gửi nhầm khi đang gõ **tiếng Việt bằng bộ gõ** (Unikey/Telex). `requestSubmit()` gửi form như bấm nút thật.

`templates/card_form.html`:

```html
{% extends "base.html" %}
{% from "_forms.html" import card_fields %}
{% block title %}Sửa thẻ {{ card.word }}{% endblock %}
{% block body_class %}manage{% endblock %}
{% block topbar %}
  <a class="topbar-context" href="{{ url_for('manage.deck', deck_id=card.deck_id) }}">{{ card.deck.name }}</a>
{% endblock %}
{% block content %}
<form method="post" class="narrow-form" novalidate>
  <h1>Sửa thẻ</h1>
  {{ card_fields(data, errors) }}
  <div class="form-actions">
    <button class="btn btn-ink" type="submit">Lưu thẻ</button>
    <a class="btn" href="{{ url_for('manage.deck', deck_id=card.deck_id) }}">Huỷ</a>
  </div>
</form>

<section class="narrow-form card-extra">
  <h2 class="form-title">Tiến độ ôn</h2>
  <p class="field-hint">
    {% if card.repetitions == 0 and card.interval_days == 0 %}Thẻ chưa thuộc.
    {% else %}Đã nhớ {{ card.repetitions }} lần liên tiếp.{% endif %}
    {% if card.due <= now %}Đang đến hạn ôn.{% else %}Ôn lại sau {{ (card.due - now) | humanize }}.{% endif %}
    Sửa nội dung không làm thay đổi tiến độ.
  </p>
  {% if card.repetitions or card.interval_days %}
    <form method="post" action="{{ url_for('manage.reset_card', card_id=card.id) }}">
      <button class="btn" type="submit">Học lại từ đầu</button>
    </form>
  {% endif %}

  <details class="danger-zone">
    <summary>Xoá thẻ này</summary>
    <p class="field-hint">Thẻ “{{ card.word }}” và tiến độ ôn của nó sẽ bị xoá. Không thể hoàn tác.</p>
    <form method="post" action="{{ url_for('manage.delete_card', card_id=card.id) }}">
      <button class="btn btn-danger" type="submit">Xoá thẻ “{{ card.word }}”</button>
    </form>
  </details>
</section>
{% endblock %}
```

`<details>/<summary>`: khối thu gọn có sẵn của HTML, giấu nút xoá để tránh bấm nhầm, không cần JS.

## Bước 6: Thêm link vào trang chủ

> **Là gì?** Thêm đường dẫn từ trang chủ sang trang quản lý.
>
> **Vì sao cần?** Trang đã có nhưng người dùng không có cách nào tới đó ngoài gõ URL. Giờ route `manage` đã tồn tại nên `url_for` không còn báo lỗi.

Trong `index.html` tạm, đổi tên bộ thẻ thành link và thêm nút tạo bộ:

```html
<h3 class="deck-name"><a href="{{ url_for('manage.deck', deck_id=d.deck.id) }}">{{ d.deck.name }}</a></h3>
```

```html
<a class="btn" href="{{ url_for('manage.new_deck') }}">Tạo bộ thẻ</a>
```

## ✅ Kiểm tra (bằng tay)

1. Tạo bộ thẻ tên trống → lỗi "Nhập tên bộ thẻ."
2. Tạo bộ "từ vựng CƠ BẢN" → lỗi trùng tên (không phân biệt hoa thường).
3. Thêm thẻ "Abandon" vào bộ mẫu → lỗi đã có; chữ đã gõ vẫn còn trong ô.
4. Thêm thẻ mới → thông báo xanh, thẻ hiện ở đầu danh sách. Nhấn F5 → không bị thêm lần nữa (nhờ PRG).
5. Sửa thẻ, xoá thẻ, xoá bộ thẻ (qua trang xác nhận).
6. Mở `/decks/9999` → 404.

```bash
git add . && git commit -m "Phần 06: CRUD bộ thẻ và thẻ"
```

## 🧠 Ghi nhớ

- Validate phía server là bắt buộc; validate phía trình duyệt chỉ để tiện.
- Mã trạng thái HTTP có ý nghĩa: 200 OK, 302 Redirect, 400 dữ liệu sai, 404 không tìm thấy, 422 dữ liệu không hợp lệ.
- Jinja macro = tái sử dụng HTML như hàm.

## 💬 Câu hỏi tự kiểm tra

- Nếu sau khi thêm thẻ ta `render_template` thay vì `redirect`, chuyện gì xảy ra khi người dùng nhấn F5?
- Vì sao xoá phải dùng POST?
- Khi sửa thẻ, làm sao để không mất tiến độ ôn?
