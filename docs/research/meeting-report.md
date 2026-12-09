# Research ledger: `meeting-report`

| Поле | Значение |
|---|---|
| Навык | `meeting-report` |
| Домен | `reports` |
| Приоритет | `P1` (по отдельному решению пользователя — запрос от 2026-12-09) |
| Автор | Kauter1989 (агент lead) |
| Дата начала | 2026-12-09 |
| Дата снимка источников | 2026-12-09 |
| Статус | `approved` (2026-12-09, подтверждение пользователя «Утвердить — делай») |

## 1. Задача

Повторяющаяся задача: локальная аудио/видеозапись встречи (Телемост, Zoom, диктофон)
превращается в транскрипт с таймкодами и проверяемый отчёт — автономный HTML и PDF
с основными пунктами обсуждения, договорённостями (с таймкодами-доказательствами),
открытыми вопросами и следующими шагами.

**Не входит в задачу:** диаризация (разделение спикеров) в v1; облачные ASR-API;
оценка участников; отправка отчёта куда-либо (только локальные файлы); работа
с уже готовым текстовым транскриптом без аудио — допустима как сокращённый вход,
но навык не является инструментом редактирования чужих протоколов.

## 2. Поисковые запросы

- GitHub: `meeting transcription summarization minutes whisper pipeline`,
  `github agent skill meeting transcript html report`,
  `whisperX speaker diarization word timestamps github`,
  `faster-whisper CTranslate2 github license`.
- Научные базы: arXiv (Whisper — Radford et al.; WhisperX — Bain et al.,
  INTERSPEECH 2023).
- Официальные спецификации: Chrome Headless mode (developer.chrome.com),
  ISO 32000-1:2008 (PDF 1.7), PyAV documentation (pyav.org),
  README SYSTRAN/faster-whisper.

## 3. GitHub-аналоги

| # | Репозиторий | Лицензия | Последний коммит (pushed_at) | Что делает | Что берём | Что отвергаем |
|---|---|---|---|---|---|---|
| 1 | [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) | MIT | 2026-11-25 | ASR-движок Whisper на CTranslate2: faster-whisper, VAD-фильтр, квантование int8/float16 | Движок транскрибации; VAD-фильтрация тишины; выбор устройства cuda/cpu и compute_type; `condition_on_previous_text=False` против дрейфа | Не решает задачу отчёта — только ASR |
| 2 | [m-bain/whisperX](https://github.com/m-bain/whisperX) | BSD-2-Clause | 2026-11-21 | ASR с пословными таймкодами (forced alignment) и диаризацией pyannote; VAD Cut & Merge | Принцип VAD-предсегментации длинных записей (снижает галлюцинации, ускоряет); пословные таймкоды как ориентир точности | Диаризация pyannote требует gated-моделей и HF-токена (сеть, секреты) — вне v1; тяжёлые зависимости выравнивания |
| 3 | [terravic/meeting-transcript-summary-skill](https://github.com/terravic/meeting-transcript-summary-skill) | Apache-2.0 | 2026-12-04 | Агент-навык: готовый транскрипт → executive summary, решения с rationale, action items; опциональный HTML-дашборд | Структуру артефакта (решения / action items / обоснования); правило фактической обоснованности каждого пункта | Вход только готовый транскрипт (нет ASR); нет PDF; дашборд опционален и сложнее, чем нужно |
| 4 | [gnurio/where-did-we-land](https://github.com/gnurio/where-did-we-land) | MIT | 2026-08-21 | Навык: транскрипт → один автономный HTML «ledger»: куда пришла каждая ветка обсуждения, цитата-доказательство, open loops, commitments | Цитата/таймкод-доказательство для каждого решения; секция открытых вопросов; автономность HTML (открывается с диска, без сети) | Тематическое оформление (noir) не нужно; нет ASR и PDF |

Дополнительно просмотрены (вспомогательные, не counted): seyyednavid/ai-meeting-assistant
(аудио → Whisper → минуты MD, Gradio-приложение), khaledAlzeer/ai-meeting-minutes-generator
(Whisper + Llama 3.2), michmill1970/meeting-recorder (desktop-рекордер).
Паттерн у всех: ASR → структурированные минуты (обзор, решения, action items).

## 4. Научные источники и стандарты

| # | Источник | Тип | Метод / вклад | Ограничение | Как относится к навыку |
|---|---|---|---|---|---|
| 1 | Radford et al., «Robust Speech Recognition via Large-Scale Weak Supervision», [arXiv:2212.04356](https://arxiv.org/abs/2212.04356) (ICML 2023) | paper | Whisper: 680 000 ч слабо-размеченных данных; zero-shot перенос на домены и языки, приближение к человеческой точности | Таймкоды сегментов приблизительные; на длинном аудио возможны галлюцинации/повторы | Обосновывает выбор Whisper large-v3 для русской речи без дообучения; требует оговорки о точности таймкодов |
| 2 | Bain et al., «WhisperX: Time-Accurate Speech Transcription of Long-Form Audio», [arXiv:2303.00747](https://arxiv.org/abs/2303.00747) (INTERSPEECH 2023) | paper | VAD Cut & Merge предсегментация улучшает качество длинных записей и даёт 12× ускорение батч-инференсом; sliding window склонен к дрейфу, галлюцинациям и повторам | Пословная точность требует forced alignment (wav2vec2) — отдельные модели | Обосновывает VAD-фильтр и `condition_on_previous_text=False` в конвейере; предупреждение о галлюцинациях в тишине — в QA |
| 3 | Chrome Headless mode, [developer.chrome.com/docs/automation-and-testing/headless](https://developer.chrome.com/docs/automation-and-testing/headless) (обновлено 2024-10-21) | official spec | `--headless` запускает браузер без UI; единый headless с Chrome 112; CLI `--print-to-pdf` | Нужен установленный Chrome/Edge; параметры печати ограничены CLI | Обосновывает PDF-экспорт headless-печатью HTML без новых зависимостей |
| 4 | ISO 32000-1:2008, [iso.org/standard/51502.html](https://www.iso.org/standard/51502.html) (подтверждён 2023) | standard | Стандарт формата PDF 1.7 | Не регламентирует процессы конвертации в PDF | PDF-валидация ограничена проверяемыми признаками (сигнатура `%PDF-`, непустой файл); выбор конвертера свободен |
| 5 | PyAV Documentation, [pyav.org/docs/stable/](https://pyav.org/docs/stable/) | official spec | Python-биндинг FFmpeg: контейнеры, декодирование, `AudioResampler` (s16/mono/16 кГц) | Бинарные wheels содержат FFmpeg; ответственность за корректность ресемплинга на пользователе | Обосновывает извлечение аудио без внешнего ffmpeg в PATH |
| 6 | README SYSTRAN/faster-whisper, [github.com/SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) | official spec | API `WhisperModel.transcribe`: `vad_filter`, `beam_size`, `language`, `initial_prompt`, прогресс-итерация сегментов | Модель скачивается с HF при первом запуске (сеть) | Параметры транскрибации и объяснение сетевой зависимости в SKILL.md |

### Waiver научной части

Не требуется: есть два рецензированных источника (ICML 2023, INTERSPEECH 2023)
и четыре официальных спецификации.

## 5. Синтез

- **Повторяющиеся паттерны:** (1) ASR → структурированные минуты с решениями и
  action items; (2) автономный HTML без сети как форма отчёта; (3) доказательство
  (цитата/таймкод) для каждого зафиксированного решения; (4) VAD-предсегментация
  длинных записей против галлюцинаций.
- **Противоречия между источниками:** Whisper «приближается к человеческой
  точности» (источник 1), но на длинном аудио дрейфует и галлюцинирует
  (источник 2) — навык обязан включать VAD и предупреждать о неточности
  таймкодов и распознавания имён/терминов.
- **Пробелы:** ни один из аналогов не покрывает полную цепочку «запись → транскрипт →
  HTML → PDF» с проверяемыми доказательствами; диаризация везде либо отсутствует,
  либо требует gated-моделей и токенов.
- **Что подтверждено эмпирически:** качество Whisper zero-shot (источник 1);
  эффект VAD Cut & Merge (источник 2); работоспособность headless-печати PDF
  (источник 3, подтверждено локальным прогоном 2026-12-09: HTML 41 КБ → PDF 293 КБ).
- **Что является мнением автора:** выбор large-v3 по умолчанию на GPU и
  int8-фолбэка на CPU; отказ от диаризации в v1; формат analysis.json.

## 6. Выводы для дизайна

| Решение | Основание | Альтернатива | Почему не она |
|---|---|---|---|
| faster-whisper large-v3 (GPU float16) / medium или small int8 (CPU) | источники 1, 6; локальный прогон 55 мин ≈ 6 мин на RTX 3080 | whisper.cpp | отдельная сборка бинарника; Python-стек уже стандарт библиотеки |
| VAD-фильтр + `condition_on_previous_text=False` | источник 2 | sliding window без VAD | дрейф, повторы, галлюцинации на тишине |
| PyAV → 16 кГц моно WAV | источник 5 | внешний ffmpeg | ffmpeg часто отсутствует в PATH; PyAV wheels самодостаточны |
| Каждая договорённость — таймкод + цитата из транскрипта; строгая проверка подстроки | аналоги 3, 4 | свободный пересказ без доказательств | нельзя проверить, риск выдуманных договорённостей |
| Автономный HTML (inline CSS, без CDN) + PDF headless-печатью | аналоги 3, 4; источники 3, 4 | weasyprint / reportlab | тяжёлые зависимости и расхождения CSS; браузер уже установлен |
| Диаризация — явный не-цель v1, атрибуция по содержанию с оговоркой | источник 2 (pyannote gated) | WhisperX + pyannote | HF-токены и gated-модели нарушают локальность и простоту установки |
| Проверочные скрипты — только stdlib; ASR-скрипты — объяснённые зависимости (faster-whisper, av, numpy) | правило §4.4 AGENTS.md | всё на stdlib | ASR невозможен на stdlib |

## 7. Открытые вопросы для ревью

1. Имя `meeting-report` (домен `reports`, без префикса) — утвердить?
2. Диаризация вне v1 (атрибуция по содержанию + явная оговорка) — приемлемо?
3. PDF через headless Chrome/Edge (требует браузер; при отсутствии — понятная
   ошибка, HTML остаётся) — приемлемо?
4. Модель по умолчанию: large-v3 на GPU, int8-фолбэк на CPU — утвердить?
5. Синтетический пример (вымышленная встреча, без реальных имён и проектов)
   воспроизводится без ASR и сети — достаточен для Verification Gate?

## 8. Что дальше

- [x] Собран `docs/reviews/meeting-report.html`
- [x] Ревью проведено, статус `approved` (2026-12-09)
- [x] Создан каталог навыка и `SKILL.md`
- [x] Пример воспроизводится (22 сегмента, 8 договорённостей; strict PASS; PDF %PDF-)
- [x] Обновлены `docs/skills-map.html` и `README.md`

## 9. Источники

1. `SYSTRAN/faster-whisper` — <https://github.com/SYSTRAN/faster-whisper> — доступно 2026-12-09 (GitHub API: MIT, pushed_at 2026-11-25).
2. `m-bain/whisperX` — <https://github.com/m-bain/whisperX> — доступно 2026-12-09 (GitHub API: BSD-2-Clause, pushed_at 2026-11-21).
3. `terravic/meeting-transcript-summary-skill` — <https://github.com/terravic/meeting-transcript-summary-skill> — доступно 2026-12-09 (GitHub API: Apache-2.0, pushed_at 2026-12-04).
4. `gnurio/where-did-we-land` — <https://github.com/gnurio/where-did-we-land> — доступно 2026-12-09 (GitHub API: MIT, pushed_at 2026-08-21).
5. `Radford et al., Robust Speech Recognition via Large-Scale Weak Supervision` — <https://arxiv.org/abs/2212.04356> — доступно 2026-12-09.
6. `Bain et al., WhisperX: Time-Accurate Speech Transcription of Long-Form Audio` — <https://arxiv.org/abs/2303.00747> — доступно 2026-12-09.
7. `Chrome Headless mode` — <https://developer.chrome.com/docs/automation-and-testing/headless> — доступно 2026-12-09.
8. `ISO 32000-1:2008 (PDF 1.7)` — <https://www.iso.org/standard/51502.html> — доступно 2026-12-09.
9. `PyAV Documentation` — <https://pyav.org/docs/stable/> — доступно 2026-12-09.
10. Вспомогательные: <https://github.com/seyyednavid/ai-meeting-assistant>, <https://github.com/khaledAlzeer/ai-meeting-minutes-generator>, <https://github.com/michmill1970/meeting-recorder> — просмотрены в поисковой выдаче 2026-12-09.
