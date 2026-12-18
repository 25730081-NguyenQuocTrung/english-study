# Phần 08: Quiz trắc nghiệm

**Mục tiêu:** mỗi bộ thẻ có quiz 10 câu, mỗi câu 4 đáp án nghĩa; hiện từng câu một, báo đúng/sai ngay, cuối cùng chấm điểm.

> **Làm song song:** phần này làm được cùng lúc với 05, 06, 07, sau khi phần [04b](04b-khung-song-song.md) đã có trên `main`.
> Phần này tạo `quiz.py`, `tests/test_quiz.py`, `templates/quiz.html`, `quiz_result.html`; trong `routes.py` chỉ thêm
> một dòng import và thay thân hàm `quiz`, `grade_quiz`. Bước 1–2 là Python thuần, làm được ngay cả khi chưa có khung.
> Để thử trên trình duyệt, hãy tạo **dữ liệu thử** theo bước 8 của phần 04b.

## Bước 1: Logic sinh câu hỏi: `src/english_study/quiz.py`

> **Là gì?** Hàm sinh danh sách câu hỏi trắc nghiệm từ các thẻ của một bộ.
>
> **Vì sao cần?** Quiz là cách luyện thứ hai, kiểm tra nhận diện nghĩa. Giống `srs.py`, viết tách khỏi Flask để test được với dữ liệu giả và kết quả ngẫu nhiên có thể lặp lại.

Giống `srs.py`, module này **không biết gì về Flask/DB**, chỉ nhận danh sách tuple.

```python
"""Multiple-choice quiz generation, independent of Flask/DB."""

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    card_id: int
    word: str
    options: list[str]  # meanings, one of them correct
    answer: str


def build_quiz(
    cards: list[tuple[int, str, str]],
    num_questions: int = 10,
    num_options: int = 4,
    rng: random.Random | None = None,
) -> list[Question]:
    """cards: (card_id, word, meaning). Distractors are meanings of other cards."""
    rng = rng or random.Random()
    meanings = list({meaning for _, _, meaning in cards})
    picked = rng.sample(cards, k=min(num_questions, len(cards)))

    questions = []
    for card_id, word, meaning in picked:
        others = [m for m in meanings if m != meaning]
        distractors = rng.sample(others, k=min(num_options - 1, len(others)))
        options = [meaning, *distractors]
        rng.shuffle(options)
        questions.append(Question(card_id=card_id, word=word, options=options, answer=meaning))
    return questions
```

Ý tưởng:

1. **Đáp án nhiễu** (distractor) = nghĩa của **các thẻ khác** trong bộ, nên luôn "trông hợp lý".
2. `{... for ...}` là **set comprehension**: loại nghĩa trùng, để 4 đáp án không bao giờ giống nhau.
3. `rng.sample` chọn **không lặp lại**; `min(...)` để bộ ít thẻ không bị lỗi (bộ 2 thẻ → 2 câu, mỗi câu 2 đáp án).
4. `rng` truyền vào được → test dùng `random.Random(1)` (có **seed**) cho kết quả lặp lại được. Cùng tư tưởng với `now` ở SM-2: **tiêm phụ thuộc** (dependency injection).

## Bước 2: Test: `tests/test_quiz.py`

> **Là gì?** Test cho hàm sinh quiz.
>
> **Vì sao cần?** Code ngẫu nhiên dễ sai ở trường hợp biên: đáp án trùng, bộ quá ít thẻ. Test chứng minh đáp án đúng luôn có mặt và 4 lựa chọn không trùng nhau.

```python
import random

from english_study.quiz import build_quiz

CARDS = [(i, f"word{i}", f"meaning{i}") for i in range(10)]


def test_each_question_has_correct_answer_among_unique_options():
    questions = build_quiz(CARDS, num_questions=5, rng=random.Random(1))
    assert len(questions) == 5
    for q in questions:
        assert q.answer in q.options
        assert len(q.options) == 4
        assert len(set(q.options)) == 4


def test_small_deck_gets_fewer_options():
    questions = build_quiz(CARDS[:2], num_questions=10)
    assert len(questions) == 2
    assert all(len(q.options) == 2 for q in questions)
```

```bash
uv run pytest tests/test_quiz.py -v
```

## Bước 3: Route trong `routes.py`

> **Là gì?** Hai route: tạo bài quiz (GET) và chấm bài đã nộp (POST).
>
> **Vì sao cần?** Nối hàm sinh câu hỏi với dữ liệu thật. Chấm điểm ở server dựa vào DB, vì dữ liệu từ trình duyệt có thể bị sửa.

Thêm **một dòng** import ngay dưới dòng `from .placeholder import todo` (giữ thứ tự chữ cái để `ruff` không báo lỗi):

```python
from .quiz import build_quiz
```

Trong mục `# ---------- Quiz ----------` cuối file, thay 2 stub `quiz` và `grade_quiz` (đang `return todo("Quiz", "08")`) bằng:

```python
@bp.get("/decks/<int:deck_id>/quiz")
def quiz(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    cards = [(c.id, c.word, c.meaning) for c in deck.cards]
    questions = build_quiz(cards, num_questions=10)
    return render_template("quiz.html", deck=deck, questions=questions)


@bp.post("/decks/<int:deck_id>/quiz")
def grade_quiz(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    card_ids = [int(i) for i in request.form.getlist("card_id")]
    cards = {c.id: c for c in deck.cards.filter(Card.id.in_(card_ids))}

    results = []
    for cid in card_ids:
        card = cards.get(cid)
        if card is None:
            continue
        chosen = request.form.get(f"answer_{cid}", "")
        results.append((card, chosen, chosen == card.meaning))

    score = sum(ok for _, _, ok in results)
    return render_template("quiz_result.html", deck=deck, results=results, score=score)
```

- Cùng URL `/decks/<id>/quiz`: **GET** làm bài, **POST** nộp bài.
- Form gửi lên nhiều `card_id` cùng tên → `request.form.getlist("card_id")` lấy cả danh sách.
- Mỗi câu có nhóm radio tên `answer_<card_id>`.
- **Chấm ở server** bằng cách đọc lại nghĩa đúng từ DB, không tin dữ liệu từ trình duyệt.
- `Card.id.in_(...)` = `WHERE id IN (...)`: một truy vấn cho tất cả thẻ; lọc trong `deck.cards` nên không chấm được thẻ của bộ khác.
- `sum(ok ...)`: trong Python `True == 1`, nên tổng các `True` là số câu đúng.

## Bước 4: `templates/quiz.html`

> **Là gì?** Template làm bài: một form chứa mọi câu, JavaScript hiện từng câu một và báo đúng/sai ngay.
>
> **Vì sao cần?** Báo kết quả ngay sau mỗi câu giúp học tốt hơn đợi đến cuối. Gom mọi câu vào một form để chỉ gửi lên server một lần khi nộp bài.

```html
{% extends "base.html" %}
{% block title %}{{ deck.name }}: quiz{% endblock %}
{% block body_class %}quiz{% endblock %}
{% block topbar %}
  <span class="topbar-context">Quiz: {{ deck.name }}</span>
  {% if questions|length >= 2 %}
    <span class="topbar-meta" id="quiz-counter">{{ questions|length }} câu</span>
  {% endif %}
{% endblock %}
{% block content %}
{% if questions|length < 2 %}
  <section class="done">
    <h1>Bộ thẻ này chưa đủ từ để tạo quiz</h1>
    <p class="lead">Cần ít nhất 2 từ. Thêm từ vào bộ “{{ deck.name }}” rồi quay lại.</p>
    <a class="btn btn-ink" href="{{ url_for('manage.deck', deck_id=deck.id) }}">Thêm thẻ</a>
  </section>
{% else %}
  <div class="quiz-progress" aria-hidden="true"><span id="quiz-bar"></span></div>
  <form method="post" id="quiz-form" class="quiz-form">
    {% for q in questions %}
      <fieldset class="question" data-answer="{{ q.answer }}" {% if not loop.first %}hidden{% endif %}>
        <legend class="question-prompt">
          <span class="question-word">{{ q.word }}</span>
          <span class="question-ask">nghĩa là gì?</span>
        </legend>
        <input type="hidden" name="card_id" value="{{ q.card_id }}">
        <div class="options">
          {% for opt in q.options %}
            <label class="option">
              <input type="radio" name="answer_{{ q.card_id }}" value="{{ opt }}" required>
              <kbd>{{ loop.index }}</kbd>
              <span class="option-text">{{ opt }}</span>
            </label>
          {% endfor %}
        </div>
        <p class="feedback" aria-live="polite"></p>
      </fieldset>
    {% endfor %}
    <div class="quiz-nav">
      <button type="button" class="btn btn-ink btn-lg" id="quiz-next" disabled>Câu tiếp theo</button>
    </div>
  </form>
{% endif %}
{% endblock %}

{% block scripts %}
{% if questions|length >= 2 %}
<script>
(() => {
  const form = document.getElementById("quiz-form");
  const questions = [...form.querySelectorAll(".question")];
  const next = document.getElementById("quiz-next");
  const counter = document.getElementById("quiz-counter");
  const bar = document.getElementById("quiz-bar");
  let index = 0;

  function show(i) {
    questions.forEach((q, j) => (q.hidden = j !== i));
    counter.textContent = `Câu ${i + 1}/${questions.length}`;
    bar.style.width = `${(i / questions.length) * 100}%`;
    next.disabled = true;
    next.textContent = i === questions.length - 1 ? "Xem kết quả" : "Câu tiếp theo";
    questions[i].querySelector("input[type=radio]").focus();
  }

  function answer(q, input) {
    if (q.classList.contains("is-answered")) return;
    q.classList.add("is-answered");
    const correct = q.dataset.answer;
    const ok = input.value === correct;
    q.querySelectorAll(".option").forEach((label) => {
      const radio = label.querySelector("input");
      if (radio.value === correct) label.classList.add("is-correct");
      else if (radio === input) label.classList.add("is-wrong");
      else label.classList.add("is-dimmed");
      if (radio !== input) radio.disabled = true;
    });
    q.querySelector(".feedback").textContent = ok
      ? "Chính xác."
      : `Chưa đúng. Đáp án: ${correct}`;
    q.querySelector(".feedback").className = `feedback ${ok ? "ok" : "bad"}`;
    bar.style.width = `${((index + 1) / questions.length) * 100}%`;
    next.disabled = false;
    next.focus();
  }

  form.addEventListener("change", (e) => {
    if (e.target.type === "radio") answer(e.target.closest(".question"), e.target);
  });

  next.addEventListener("click", () => {
    if (index === questions.length - 1) {
      // disabled radios are not submitted; re-enable before sending
      form.querySelectorAll("input:disabled").forEach((r) => (r.disabled = false));
      form.submit();
    } else {
      show(++index);
    }
  });

  document.addEventListener("keydown", (e) => {
    const q = questions[index];
    const n = Number(e.key);
    if (n >= 1 && n <= 4 && !q.classList.contains("is-answered")) {
      const radio = q.querySelectorAll("input[type=radio]")[n - 1];
      if (radio) { radio.checked = true; answer(q, radio); }
    } else if (e.key === "Enter" && !next.disabled && e.target !== next) {
      e.preventDefault();
      next.click();
    }
  });

  show(0);
})();
</script>
{% endif %}
{% endblock %}
```

Kỹ thuật JS:

- **Một form chứa tất cả câu**, JS chỉ ẩn/hiện từng `fieldset` → chỉ cần **một** request nộp bài.
- `data-answer` + `q.dataset.answer`: truyền dữ liệu từ server sang JS qua thuộc tính HTML để báo đúng/sai **ngay** không cần gọi server.
  (Đánh đổi: người rành có thể xem nguồn trang để thấy đáp án. Chấp nhận được với app tự học; điểm cuối vẫn chấm ở server.)
- **Event delegation**: chỉ gắn một listener `change` trên `form`, bắt sự kiện của mọi radio bên trong.
- Khoá các đáp án khác (`disabled`) để không đổi ý sau khi biết kết quả. Nhưng **input bị disabled không được gửi** theo form → trước khi `submit()` phải bật lại. Đây là một "bẫy" HTML đáng kể khi thuyết trình.
- `aria-live="polite"`: trình đọc màn hình tự đọc "Chính xác."

## Bước 5: `templates/quiz_result.html`

> **Là gì?** Template trang kết quả: điểm và danh sách đáp án.
>
> **Vì sao cần?** Người học cần biết mình sai từ nào và đáp án đúng là gì; đó mới là lúc học được nhiều nhất.

```html
{% extends "base.html" %}
{% block title %}Kết quả quiz{% endblock %}
{% block body_class %}result{% endblock %}
{% block topbar %}<span class="topbar-context">Quiz: {{ deck.name }}</span>{% endblock %}
{% block content %}
{% set total = results|length %}
<section class="score-sheet">
  <div class="score" aria-label="Điểm: {{ score }} trên {{ total }}">
    <span><span class="score-num">{{ score }}</span><span class="score-den">/{{ total }}</span></span>
  </div>
  <div>
    <h1>
      {% if score == total %}Đúng hết, rất tốt
      {% elif score >= total * 0.7 %}Khá tốt, còn {{ total - score }} từ cần xem lại
      {% else %}Cần ôn thêm {{ total - score }} từ
      {% endif %}
    </h1>
    <div class="done-actions">
      <a class="btn btn-ink" href="{{ url_for('main.quiz', deck_id=deck.id) }}">Làm quiz mới</a>
      <a class="btn" href="{{ url_for('main.study', deck_id=deck.id) }}">Ôn thẻ bộ này</a>
    </div>
  </div>
</section>

<ol class="answers">
  {% for card, chosen, ok in results %}
    <li class="answer {{ 'is-correct' if ok else 'is-wrong' }}">
      <span class="answer-word">{{ card.word }}</span>
      <span class="answer-meaning">
        {% if not ok %}<s>{{ chosen or "bỏ trống" }}</s>{% endif %}
        <mark>{{ card.meaning }}</mark>
      </span>
    </li>
  {% endfor %}
</ol>
{% endblock %}
```

> Trang kết quả trả về trực tiếp từ POST (không redirect) vì nó **không thay đổi dữ liệu**; F5 chỉ chấm lại cùng bài.

Nút "Ôn thẻ bộ này" trỏ tới `main.study` của phần 07: dùng được ngay nhờ stub, bấm vào ra trang tạm cho tới khi gộp.

## ✅ Kiểm tra

Mở thẳng `http://127.0.0.1:5000/decks/<id>/quiz`, với `<id>` là id bộ "dữ liệu thử" in ra ở phần 04b.

1. `uv run pytest tests/test_quiz.py -v`: 2 test xanh.
2. Làm quiz bằng phím 1–4 và Enter; câu sai hiện đáp án đúng. Bộ 5 thẻ → quiz 5 câu.
3. Trang kết quả hiện điểm và danh sách đáp án.
4. Mở `/decks/9999/quiz` → 404.

Trường hợp "bộ chỉ có 1 từ → chưa đủ từ để tạo quiz" cần form của phần 06 để tạo bộ nhỏ, nên để dành tới phần 08b.

```bash
git add . && git commit -m "Phần 08: quiz trắc nghiệm"
```

## 💬 Câu hỏi tự kiểm tra

- Đáp án nhiễu được lấy từ đâu? Vì sao 4 đáp án không bao giờ trùng nhau?
- Vì sao phải bật lại các radio bị `disabled` trước khi nộp?
- Tại sao vẫn chấm điểm ở server dù JS đã biết đúng/sai?
