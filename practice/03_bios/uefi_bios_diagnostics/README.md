# Практические задания по BIOS/UEFI

| ФИО | Продан Илья |
| :--- | :--- |
| Группа | РПО/1 |
| Дисциплина | Архитектура аппаратных средств |

## Что внутри

[Исходный отчёт](./report.md) и [девять снимков симулятора](./screens) для Lenovo ThinkPad T14s Gen 4. В работе рассмотрены параметры процессора, TPM, питание, загрузка, пароли и восстановление настроек.

## Сверка со снимками

Текст отчёта сохранён. Ниже указано, какие действия и значения подтверждаются снимками. При расхождениях в названиях пунктов меню следует ориентироваться на изображения и руководство к своей модели.

| Задача | Что видно на снимке |
| :--- | :--- |
| [1. Процессор](./screens/task01_cpu.png) | В разделе `Config → CPU` включён Hyper-Threading. Это технология многопоточности. Состояние аппаратной виртуализации VT-x на снимке не показано. |
| [2. TPM](./screens/task02_tpm.png) | В `Security → Security Chip` указан TPM 2.0, переключатель установлен в `On`. BitLocker допускает и конфигурацию без TPM, например с ключом запуска на USB при поддержке прошивки. |
| [3. Питание](./screens/task03_no_power.png) | Раздел `Config → Power` есть. Видно `Power On with AC Attach → Off`. Отдельного выбора `After Power Loss` на этом экране нет. |
| [4. Secure Boot](./screens/task04_secure_boot.png) | На снимке настройки защиты переключатель в положении `Off`. На [экране Main](./screens/task08_no_eventlog.png) указано `On`. Последовательность этих состояний по снимкам установить нельзя. |
| [5. Загрузка](./screens/task05_fastboot.png) | На вкладке `Startup` показаны `Boot Mode → Quick` и включённое меню F12. Снимок не подтверждает отключение Fast Boot. Приоритет устройств настраивается в `Boot`. |
| [6. Пароль включения](./screens/task06_password.png) | Открыта форма ввода учебного пароля до подтверждения. Введённое значение видно на снимке. Использовать его на настоящем устройстве нельзя. |
| [7. Накопители](./screens/task07_no_storage.png) | В показанном списке `Config` нет раздела `Storage`. Смена режима контроллера может нарушить загрузку Windows, если системе недоступен нужный драйвер. |
| [8. Журнал](./screens/task08_no_eventlog.png) | Строка `Main → BIOS Event log` есть. Пометка `Simulator not support` означает, что симулятор не показывает содержимое. Просмотр и очистка не подтверждены. |
| [9. Восстановление](./screens/task09_defaults.png) | Открыто предупреждение `Security → Reset System to Factory Defaults` о полном сбросе с удалением данных. Выделено `No`. Снимок не подтверждает выполнение сброса или загрузку обычных настроек по умолчанию. |

## Документация

- Microsoft объясняет [условия использования BitLocker без TPM](https://learn.microsoft.com/en-us/windows/security/operating-system-security/data-protection/bitlocker/faq) и [причины ошибки INACCESSIBLE_BOOT_DEVICE](https://learn.microsoft.com/en-us/windows/client-management/troubleshoot-inaccessible-boot-device).
- Lenovo различает [восстановление параметров BIOS](https://download.lenovo.com/pccbbs/pubs/t14_p14s_gen4_t16_p16s_gen2/ug/html_en/en/Customize_BIOS_Defaults.html) и [полный сброс системы](https://download.lenovo.com/pccbbs/pubs/t14_p14s_gen4_t16_p16s_gen2/ug/html_en/en/Reset_system_to_factory_defaults.html). Примеры из руководства для родственных моделей ThinkPad поясняют разницу между этими действиями.
