# Своя модель Мику (формат miku-model)

Один JSON-файл. Загрузка: приложение → «🎨 Моя модель Мику» → «📥 Загрузить модель».
Проще всего: нажми «📋 Скопировать промпт для ИИ», вставь в чат с Claude/любым ИИ, опиши персонажа, сохрани ответ как `.json`.
Шаблон: кнопка «💾 Сохранить шаблон модели» (или `sample_model.json`).

- `format`: "miku-model", `version`: 1, `name`: имя, `scale`: во сколько раз увеличить пиксельные кадры (1–16, по умолчанию 8).
- `palette`: {"символ": "#RRGGBB[AA]"}; `.` и пробел — прозрачный пиксель.
- `frames`: кадры. Либо массив строк (пиксель-арт, все строки одной длины, до 128x128), либо {"png": "<base64 PNG до 1024px>"}. Обязателен кадр `idle`. До 150 кадров.
- `animations` (необязательно): id → {"loop": true, "speed": 1, "frames": [["кадр", мс], ...], "motion": {...}}.
  Используемые id: idle, blink, talk, walk, run, think, happy, hop, cheer, laugh, wave, dance, dance_fast, surprised, held, sleep, yawn, love, pet, shy, wink, sparkle, sad, angry, look, land.
  Если анимации нет — Мику двигает кадр idle встроенным движением (прыжки, наклоны).
  Если кадра нет — показывается idle.
- `motion` (все поля необязательны): bobY, bobHz, rotate, rotateHz, swayX, hop, hopHz, squash, tilt.
Размер файла до ~6 МБ. Ошибки формата приложение показывает понятным текстом.

## Дополнения (десктоп-версия)
Необязательные поля корня JSON:
- `theme`: {"accent": "#RRGGBB", "accent2": "#RRGGBB"} — цвета интерфейса (иначе берутся из кадра idle автоматически).
- `personality`: характер персонажа (используется, пока в настройках стоит характер по умолчанию).
- `lines`: {"greet_day": ["реплика", ...], "pet": [...]} — свои реплики; `{n}` подставляет имя. Ключи: greet_morning/day/evening/night, wake, pet, mini_on, mini_off, chatter, chatter_night, stopped, cancel, steps_limit, err_net, err_key, err_model, err_busy, err_generic, model_loaded, model_reset, saved, key_missing, think.
- Новые id анимаций: spin, nod, shake, panic, bounce, proud, sigh, excited, bow, dizzy.
