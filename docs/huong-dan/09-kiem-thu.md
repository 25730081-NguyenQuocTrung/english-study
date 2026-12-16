# Phần 09: Kiểm thử và chất lượng code

**Mục tiêu:** test toàn bộ route bằng **test client** của Flask với database tạm trong RAM; dùng `ruff` giữ code sạch.

Ở phần 04 và 08 ta đã test logic thuần (`srs`, `quiz`). Giờ test các tầng có Flask + DB.

## Kiến thức trước khi làm

- **Fixture** (pytest): hàm chuẩn bị "môi trường" cho test. Test nào cần thì khai báo tên fixture làm tham số, pytest tự gọi và truyền vào.
- `yield` trong fixture: phần trước `yield` là **chuẩn bị**, phần sau là **dọn dẹp**.
- `conftest.py`: fixture đặt ở đây dùng được cho mọi file test.
- **Test client**: giả lập trình duyệt gửi request tới app mà **không cần chạy server**.
- `sqlite:///:memory:`: database chỉ tồn tại trong RAM, mỗi test có DB mới tinh, không đụng dữ liệu thật.

Đây là lúc **app factory** (phần 02) phát huy tác dụng: test tạo app riêng với cấu hình riêng.

## Bước 1: `tests/conftest.py`

> **Là gì?** Fixture dùng chung cho mọi test: một app mới với database trống trong RAM, kèm 5 thẻ mẫu.
>
> **Vì sao cần?** Test route cần một app đang chạy và dữ liệu biết trước. Mỗi test có DB riêng, mới tinh, để các test không ảnh hưởng lẫn nhau và không bao giờ đụng vào dữ liệu học thật của bạn.

```python
import pytest

from english_study import create_app
from english_study.models import Deck, db
from english_study.seed import import_csv

CSV = """word,meaning,phonetic,example
apple,quả táo,,I eat an apple.
book,quyển sách,,
cat,con mèo,,
dog,con chó,,
egg,quả trứng,,
"""


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.app_context():
        deck = Deck(name="Test")
        db.session.add(deck)
        import_csv(deck, CSV)
        db.session.commit()
        yield app


@pytest.fixture
def client(app):
    return app.test_client()
```

- `TESTING=True` → `create_app` **không** seed bộ mẫu (phần 05), test chỉ có bộ "Test" 5 thẻ.
- `client` phụ thuộc `app`: fixture có thể dùng fixture khác.
- `import_csv` được dùng lại để tạo dữ liệu test nhanh.

## Bước 2: `tests/test_routes.py`

> **Là gì?** Test các route học tập: trang chủ, ôn thẻ, chấm quiz.
>
> **Vì sao cần?** Phần 04, 08 chỉ test logic riêng lẻ. Cần chứng minh các mảnh ghép **nối với nhau** đúng: gửi request thật, dữ liệu trong DB thay đổi đúng, dữ liệu sai bị từ chối.

```python
from english_study.models import Card, Deck, db, utcnow


def test_index_lists_deck(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Test" in resp.get_data(as_text=True)


def test_review_pushes_card_into_the_future(app, client):
    card = db.session.query(Card).first()
    resp = client.post(f"/cards/{card.id}/review", data={"grade": 4})
    assert resp.status_code == 302
    db.session.refresh(card)
    assert card.due > utcnow()
    assert card.repetitions == 1


def test_review_rejects_bad_grade(client):
    card = db.session.query(Card).first()
    assert client.post(f"/cards/{card.id}/review", data={"grade": 99}).status_code == 400


def test_quiz_grading(client):
    deck = db.session.query(Deck).first()
    cards = deck.cards.all()
    right, wrong = cards[0], cards[1]
    resp = client.post(
        f"/decks/{deck.id}/quiz",
        data={
            "card_id": [right.id, wrong.id],
            f"answer_{right.id}": right.meaning,
            f"answer_{wrong.id}": "sai",
        },
    )
    assert resp.status_code == 200
    assert "Điểm: 1 trên 2" in resp.get_data(as_text=True)
```

- `client.post(url, data={...})` = gửi form. Giá trị dạng list (`"card_id": [..]`) → nhiều trường cùng tên.
- `db.session.refresh(card)`: đọc lại từ DB để thấy thay đổi request vừa ghi.
- Kiểm tra **mã trạng thái** (302, 400) và **nội dung HTML** (`"Điểm: 1 trên 2"` lấy từ `aria-label`).

## Bước 3: `tests/test_manage.py` (các test tiêu biểu)

> **Là gì?** Test các tính năng quản lý: tạo, sửa, xoá, kiểm tra dữ liệu.
>
> **Vì sao cần?** Phần quản lý có nhiều quy tắc dễ vỡ khi sửa code (trùng tên không phân biệt hoa thường, sửa thẻ giữ tiến độ...). Mỗi quy tắc một test, đọc tên test như đọc đặc tả.

File gốc có 17 test; dưới đây là những test minh hoạ từng kỹ thuật. Gõ chúng trước, phần còn lại copy từ `tests/test_manage.py` của repo gốc và đọc hiểu.

```python
from datetime import timedelta

from english_study.models import Card, Deck, db, utcnow
from english_study.seed import SAMPLE_DECK_NAME, seed_sample_deck_once


def _deck():
    return db.session.query(Deck).filter_by(name="Test").one()


def test_create_deck_redirects_to_its_page(client):
    resp = client.post("/decks/new", data={"name": "  IELTS   Writing ", "description": "x"})
    assert resp.status_code == 302
    deck = db.session.query(Deck).filter_by(name="IELTS Writing").one()
    assert resp.headers["Location"].endswith(f"/decks/{deck.id}")


def test_deck_name_must_be_unique_ignoring_case(client):
    resp = client.post("/decks/new", data={"name": "test"})
    assert "Đã có bộ thẻ trùng tên" in resp.get_data(as_text=True)


def test_add_card_keeps_typed_values_on_error(client):
    deck = _deck()
    resp = client.post(f"/decks/{deck.id}/cards", data={"word": "fish", "meaning": ""})
    html = resp.get_data(as_text=True)
    assert resp.status_code == 422
    assert "Nhập nghĩa của từ." in html
    assert 'value="fish"' in html


def test_edit_card_keeps_review_progress(client):
    card = _deck().cards.filter_by(word="apple").one()
    due = utcnow() + timedelta(days=6)
    card.repetitions, card.interval_days, card.due = 2, 6, due
    db.session.commit()

    resp = client.post(
        f"/cards/{card.id}/edit",
        data={"word": "apple", "meaning": "quả táo tây", "phonetic": "", "example": ""},
    )
    assert resp.status_code == 302
    db.session.refresh(card)
    assert card.meaning == "quả táo tây"
    assert (card.repetitions, card.interval_days, card.due) == (2, 6, due)


def test_delete_deck_removes_its_cards(client):
    deck = _deck()
    assert client.get(f"/decks/{deck.id}/delete").status_code == 200  # confirmation page
    resp = client.post(f"/decks/{deck.id}/delete")
    assert resp.status_code == 302
    assert db.session.query(Deck).count() == 0
    assert db.session.query(Card).count() == 0


def test_sample_deck_is_seeded_only_once(app):
    db.session.query(Card).delete()
    db.session.query(Deck).delete()
    db.session.commit()

    seed_sample_deck_once()
    assert db.session.query(Deck).filter_by(name=SAMPLE_DECK_NAME).count() == 1

    db.session.query(Card).delete()
    db.session.query(Deck).delete()
    db.session.commit()
    seed_sample_deck_once()  # user deleted everything: do not bring it back
    assert db.session.query(Deck).count() == 0
```

Mỗi test kiểm tra **một yêu cầu nghiệp vụ** và tên test mô tả yêu cầu đó, nên đọc danh sách tên test như đọc đặc tả:
"tạo bộ thẻ thì chuyển tới trang của nó", "tên bộ thẻ không được trùng, không phân biệt hoa thường", "sửa thẻ giữ tiến độ ôn"...

## Bước 4: Chạy test và lint

> **Là gì?** Các lệnh chạy test và kiểm tra chất lượng code.
>
> **Vì sao cần?** Viết test xong phải chạy thường xuyên, nhất là trước khi commit. Ruff bắt lỗi và giữ code đồng nhất mà không cần chạy app.

```bash
uv run pytest            # toàn bộ (~30 test)
uv run pytest -v -k quiz # chỉ test có chữ "quiz" trong tên
uv run ruff check .      # tìm lỗi, import thừa, cú pháp cũ
uv run ruff check . --fix
uv run ruff format .     # định dạng code đồng nhất
```

## ✅ Kiểm tra

Tất cả test xanh. Thử "phá" code để thấy test bắt lỗi, ví dụ trong `manage.py` bỏ dòng `q = q.filter(Card.id != card.id)` →
`test_edit_card_may_keep_its_own_word` thất bại. Khôi phục lại.

```bash
git add . && git commit -m "Phần 09: test route và quản lý"
```

## 🧠 Ghi nhớ

- **Kim tự tháp test**: nhiều unit test nhanh (srs, quiz), ít hơn integration test (route + DB).
- Thiết kế code để **dễ test** (hàm thuần, app factory, tiêm `now`/`rng`) quan trọng không kém viết test.
- Test là **lưới an toàn** khi sửa code: sửa xong chạy `pytest` là biết có làm hỏng gì không.

## 💬 Câu hỏi tự kiểm tra

- Fixture `app` chuẩn bị gì, và dọn dẹp khi nào?
- Vì sao test không làm mất dữ liệu thật của bạn?
- Nếu bỏ tham số `test_config` khỏi `create_app` thì test khó viết hơn thế nào?
