---
name: meeting-report
description: >-
  Транскрибирует локальную аудио/видеозапись встречи (Телемост, Zoom, диктофон;
  webm/mp4/m4a/wav/ogg/mp3) через faster-whisper с таймкодами и собирает
  проверяемый отчёт: автономный HTML и PDF с основными пунктами обсуждения,
  договорённостями (таймкод + цитата-доказательство из транскрипта), открытыми
  вопросами и следующими шагами. Запись не покидает машину; диаризация не
  выполняется, атрибуция по содержанию с оговоркой. Use when asked to
  transcribe a meeting recording, produce meeting minutes or a meeting summary
  report, extract decisions and action items from audio/video, or convert a
  recording into standalone HTML and PDF. Триггеры: транскрибация встречи,
  расшифровка записи, протокол встречи, итоги встречи, договорённости из
  записи, meeting transcription, meeting minutes, transcript report,
  decisions from recording.
---

# meeting-report — запись встречи → транскрипт → HTML + PDF

Навык превращает локальную запись встречи в транскрипт с таймкодами и проверяемый
отчёт: автономный HTML и PDF. Каждая договорённость в отчёте обязана иметь
таймкод и цитату, совпадающую с транскриптом; это проверяется валидаторами.

Домен — отчётность: каталог `reports/meeting-report/`. Навык не разделяет
спикеров (диаризация — не-цель v1) и не отправляет отчёт куда-либо.

## Когда применять

- есть локальная запись встречи (аудио или видео) и нужен транскрипт;
- нужны итоги встречи: пункты обсуждения, договорённости, открытые вопросы, шаги;
- нужен отчёт в HTML и/или PDF, открываемый с диска без сети;
- нужен готовый транскрипт встречи как вход для отчёта (сокращённый путь).

Не применять:

- для диаризации («кто именно сказал») — v1 атрибутирует по содержанию;
- для облачной транскрибации конфиденциальных записей — навык локальный;
- для юридически значимого протокола — отчёт является черновиком для проверки;
- для чатов и переписки — это `pachca-report`; для презентаций — `pptx-report`.

## Зависимости (объяснение по §4.4 AGENTS.md)

| Группа | Зависимости | Сеть |
|---|---|---|
| Проверка и сборка (`build_report.py`, `validate_analysis.py`, `check_report.py`, `make_pdf.py`, `make_example.py`) | только стандартная библиотека Python 3.9+ | нет |
| Транскрибация (`extract_audio.py`, `transcribe.py`) | `faster-whisper`, `av`, `numpy` (pip) | модель скачивается с Hugging Face при первом запуске; далее офлайн |
| PDF (`make_pdf.py`) | установленный Chrome или Edge | нет |

Подготовка ASR-окружения (один раз):

```powershell
python -m venv .asr-venv
.asr-venv\Scripts\python.exe -m pip install faster-whisper av numpy
```

```bash
python3 -m venv .asr-venv
.asr-venv/bin/python -m pip install faster-whisper av numpy
```

На NVIDIA GPU transcribe.py использует cuda/float16; при ошибке (OOM, нет CUDA)
автоматически переходит на cpu/int8. Модель по умолчанию — `large-v3`; на слабом
железе передайте `--model small` или `--model medium`. Локальная модель —
`--model-dir`. Параметры и основания: `references/asr-notes.md`.

## Артефакты

```text
<каталог встречи>/
├── transcript.json           # машинный транскрипт с таймкодами
├── транскрипт-встречи.txt     # человекочитаемый транскрипт [MM:SS]
├── analysis.json             # анализ агента (контракт: references/report-contract.md)
├── итоги-встречи.html         # автономный отчёт
└── итоги-встречи.pdf          # PDF-версия
```

Имена файлов могут быть другими по запросу пользователя; состав сохраняется.

## Процедура

### 1. Проверить вход и подготовить каталог

- Убедиться, что файл записи существует; уточнить у пользователя язык, если
  встреча не на русском (`--language`).
- Создать рабочий каталог рядом с записью (или указанный пользователем).
- Если ASR-окружение не готово — выполнить подготовку из раздела «Зависимости».

### 2. Извлечь аудио

```bash
python scripts/extract_audio.py --src "запись.webm" --out meeting-16k.wav
```

PyAV декодирует контейнер и ресемплит в 16 кГц моно PCM; внешний ffmpeg не нужен.
Если аудиодорожек несколько, берётся первая (фиксируется в логе).

### 3. Транскрибировать

```bash
python scripts/transcribe.py --wav meeting-16k.wav \
  --out-json transcript.json --out-txt транскрипт-встречи.txt \
  --model large-v3 --device auto --language ru
```

Длительная операция: запускать в фоне и отслеживать прогресс (скрипт печатает
пройденное время каждые 2 минуты аудио). VAD-фильтр и
`condition_on_previous_text=False` обязательны (против галлюцинаций и дрейфа).

Сокращённый путь: если у пользователя уже есть транскрипт с таймкодами,
собрать `transcript.json` по контракту (`references/report-contract.md`) и
пропустить шаги 2–3. Поле `duration` обязательно.

### 4. Анализ агентом → analysis.json

Прочитать транскрипт целиком и заполнить `analysis.json` по контракту
`references/report-contract.md`:

- `meeting` — название, дата, стороны/роли; `name` только если имя звучит в записи;
- `summary` — 2–4 предложения об итоге;
- `topics` — пункты обсуждения с таймкодами;
- `agreements` — договорённости: формулировка, кто, статус, таймкоды и **дословная
  цитата** из транскрипта;
- `open_questions`, `next_steps` — с таймкодами, где возможно;
- `warnings` — оговорка об атрибуции без диаризации и о возможных ошибках
  распознавания имён/терминов.

Правила честности при анализе:

- не добавлять договорённости, которых нет в записи;
- спорные термины и имена помечать «как слышится», не угадывать;
- сегменты с `no_speech` > 0.8 не использовать как доказательства;
- пустые секции допустимы, но в отчёте выводится явное «не зафиксировано».

### 5. Собрать HTML и проверить

```bash
python scripts/build_report.py --transcript transcript.json --analysis analysis.json \
  -o итоги-встречи.html --strict
python scripts/validate_analysis.py transcript.json analysis.json --strict
python scripts/check_report.py итоги-встречи.html
```

`--strict` отказывается собирать отчёт, если хотя бы одна договорённость без
валидного таймкода или цитаты-подстроки транскрипта. Исправлять `analysis.json`
по транскрипту, а не ослаблять проверку.

### 6. Экспортировать PDF

```bash
python scripts/make_pdf.py итоги-встречи.html -o итоги-встречи.pdf
```

Headless-печать Chrome/Edge; скрипт проверяет сигнатуру `%PDF-` и непустой файл.
Код 2 = браузер не найден: сообщить пользователю, HTML остаётся основным
артефактом.

### 7. Сдать результат

Показать пользователю краткое резюме в чате и пути к артефактам (транскрипт,
HTML, PDF). Ничего не отправлять вовне без явного решения пользователя.

## Границы и честность

- Транскрипт — первичный источник; отчёт — производный черновик для проверки.
- Таймкоды сегментов приблизительны (порядок секунд); это указано в отчёте.
- Спикеры не разделены: атрибуция по содержанию, обязательная оговорка в шапке.
- ASR может ошибаться в именах, терминах, числах; спорное помечается, не выдумывается.
- Запись и транскрипт не покидают машину; сеть — только скачивание модели.
- В общих примерах — только синтетические встречи.

## Типовые ошибки

| Симптом | Причина | Что делать |
|---|---|---|
| CUDA OOM / ошибка загрузки модели | мало видеопамяти, нет CUDA | `--device cpu --model small` (int8) |
| пустой транскрипт | нет аудиодорожки / тишина | проверить `extract_audio.py` лог; послушать запись |
| повторяющиеся фразы подряд | галлюцинация на шуме/тишине | VAD включён; проверить `no_speech`, удалить сегмент из доказательств |
| `quote is not a transcript substring` | анализ пересказал вместо цитаты | взять дословный фрагмент из транскрипта |
| `timecode exceeds duration` | таймкод выдуман | сверить с transcript.json |
| `name does not occur in the transcript` | имя угадано | поставить `null`, описать ролью |
| PDF код 2 | нет Chrome/Edge | установить браузер или `--browser PATH`; сдать HTML |
| внешние ресурсы в HTML | добавлен CDN/шрифт | убрать; отчёт только автономный |

## QA-чек-лист

- [ ] Запись существовала; аудио извлечено (16 кГц моно).
- [ ] Транскрипт непустой; `duration` > 0; язык верный.
- [ ] `analysis.json` заполнен по контракту; имена только звучащие.
- [ ] Каждая договорённость: таймкод ≤ длительности + дословная цитата.
- [ ] `validate_analysis.py --strict` — PASS.
- [ ] `build_report.py --strict` собрал HTML.
- [ ] `check_report.py` — PASS, external resources: none.
- [ ] PDF создан и начинается с `%PDF-` (или сообщено об отсутствии браузера).
- [ ] В отчёте есть оговорка об атрибуции и методика (движок, модель, сегменты).
- [ ] Артефакты переданы пользователю; ничего не отправлено вовне.

## Проверка примера

```bash
cd reports/meeting-report
python scripts/make_example.py
python scripts/build_report.py --example -o examples/example-report.html --strict
python scripts/validate_analysis.py examples/example-transcript.json examples/example-analysis.json --strict
python scripts/check_report.py examples/example-report.html
python scripts/make_pdf.py examples/example-report.html -o examples/example-report.pdf
```

Ожидаемо: 22 сегмента (320 с), 4 темы, 8 договорённостей, 2 открытых вопроса,
3 шага; HTML без внешних ресурсов; PDF валиден при наличии браузера (без браузера
шаг PDF завершается кодом 2 — это не ошибка примера). Пример синтетический:
встреча, стороны и цифры вымышлены, ASR не запускался.

## Файлы

| Файл | Содержание |
|---|---|
| `references/report-contract.md` | контракты transcript.json / analysis.json / HTML / PDF, strict-правила |
| `references/asr-notes.md` | модели, устройства, VAD, галлюцинации, атрибуция, приватность |
| `scripts/extract_audio.py` | PyAV → WAV 16 кГц (зависимости: av, numpy) |
| `scripts/transcribe.py` | faster-whisper → transcript.json/txt (зависимость: faster-whisper) |
| `scripts/build_report.py` | HTML из шаблона, --strict/--example (stdlib) |
| `scripts/validate_analysis.py` | проверка доказательств по транскрипту (stdlib) |
| `scripts/check_report.py` | автономность и секции HTML (stdlib) |
| `scripts/make_pdf.py` | headless-печать PDF, проверка %PDF- (stdlib) |
| `scripts/make_example.py` | синтетический пример (stdlib) |
| `templates/report.html` | автономный шаблон отчёта, печать A4 |
| `examples/` | example-transcript.json, example-analysis.json, example-report.html |

## Источники

- Whisper: <https://arxiv.org/abs/2212.04356> (Radford et al., ICML 2023)
- WhisperX (VAD против галлюцинаций): <https://arxiv.org/abs/2303.00747> (INTERSPEECH 2023)
- faster-whisper: <https://github.com/SYSTRAN/faster-whisper> (MIT)
- PyAV: <https://pyav.org/docs/stable/>
- Chrome Headless: <https://developer.chrome.com/docs/automation-and-testing/headless>
- PDF 1.7: <https://www.iso.org/standard/51502.html>
- Research ledger: `docs/research/meeting-report.md`; ревью: `docs/reviews/meeting-report.html`
