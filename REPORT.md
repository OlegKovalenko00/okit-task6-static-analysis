# ДЗ 6. Статический анализ и CI

## До и после

Фрагменты исходного вывода в порядке проверок (Black, Flake8, CCR001, Pyrefly, Vulture, Bandit, pytest).

```text
would reformat src/ru/hse/Account.py
src/ru/hse/client/AccountManager.py:117:75: E999 IndentationError: unindent does not match any outer indentation level
src/ru/hse/Account.py:25:5: CCR001 Cognitive complexity is too high (11 > 7)
 INFO 39 errors (1 warning)
src/ru/hse/Account.py:60: unreachable code after 'return' (100% confidence)
>> Issue: [B501:request_with_no_cert_validation] Call to requests with verify=False disabling SSL certificate checks, security issue.
!!!!!!!!!!!!!!!!!!! Interrupted: 4 errors during collection !!!!!!!!!!!!!!!!!!!!
```

После исправлений все шесть проверок и pytest вернули 0. Pyrefly выдал `INFO 0 errors`, Bandit `No issues identified.`
В [полном выводе](static-analysis.md) также зафиксирован 81 пройденный тест.

## Исправления

1. **Black и Flake8.** Исправлен отступ `call_register`, убраны лишние импорты и повторный импорт `Lock`, применён Black.
   Необъявленные `random` и `timeout` исчезли вместе с мёртвым кодом. Лимит 88 в `.flake8` согласован с Black.
2. **CCR001.** Общая проверка числового тела сохранила коды операций и снизила сложность `withdraw`, `deposit`, `get_balance`
   с 11, 8, 9 до 6, 5, 6. Выделение разбора тела в `from_string` снизило сложность с 8 до 5. Порог 7 сохранён.
3. **Pyrefly и протокол.** После правки отступа осталось 18 ошибок и 1 предупреждение. Типизированы хранилища и сессия,
   проверяется результат кодирования пароля. Сессия 0 валидна, отсутствие сессии проверяется через `is None`.
   `OperationException` принимает `OperationResponse`, список исключений возвращается копией. Параметр `deposit` совпадает
   с интерфейсом. Константы стали `ClassVar`, `__str__` возвращает строку, неверный разделитель даёт `UNDEFINED_ERROR`.
   Сохранены три режима протокола и исходная причина ошибки сериализации. `pyrefly.toml` сохранён, добавлен `types-requests`.
4. **Vulture.** Удалены недостижимый `return 42`, `elif False`, неиспользуемые `helper_function` и `ping_server`.
   В белом списке остаются `ping`, `Client`, `Client.get_account_manager` и семь констант, доступных потребителям вне `src`.
5. **Bandit.** У шести POST появился таймаут соединения и чтения (B113), возвращена проверка TLS (B501). Удалена ветка
   с `timeout` и `sleep("5")`. `ping` запускается по абсолютному пути без shell, с таймаутом и повторами (B602).
   Удалён неиспользуемый генератор ключа (B311), пустой пароль по умолчанию заменён на `None` (B107), три `assert`
   инициализации заменены явными проверками (B101).
   B403 оставляет `pickle.dumps` для исходящих ответов, входящий режим 2 читает `javaobj`. B404 нужен для импорта
   `subprocess`, B603 оставляет вызов с отдельным аргументом хоста и таймаутом. `--ignore-nosec` показывает только эти три случая.
6. **CI и тесты.** Версии анализаторов зафиксированы для воспроизводимости. Black проверяет файлы по одному из-за IPC,
   любой ненулевой код останавливает цепочку. Системные тесты запускают исходный JAR со свободным портом и временной БД,
   ждут готовности сервера. Это устраняет HTTP 404 при занятом порту 7000. Сохранены исходные проверки, добавлены 10 регрессий.

## Анализ тестов

1. `vulture tests`. Из 117 замечаний 84 относились к `return_value`, `side_effect` и `autouse`-фикстуре. Удалены 32 мёртвых
   присваивания, исправлен `activeSession`. Фикстура передаётся явно. Остались 5 чтений `side_effect` и 1 `Mock.text` через моки.
2. `bandit -r tests`. Убраны 2 широких перехвата (B110), путь к Java стал абсолютным (B607). Остальные 194 замечания относятся
   к `assert` pytest (156 B101), тестовым паролям (33 B105), генерации логинов (2 B311), импорту `subprocess` (2 B404)
   и вызову исходного JAR по списку аргументов (1 B603).
