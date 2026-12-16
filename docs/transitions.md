## Состояния

| Код | Название | Тип | Описание |
|---|---|---|---|
| draft | Черновик | начальное | Отдел качества оформил рекламацию по браку, выявленному при приёмке, и может её дорабатывать. |
| on_inspection | На проверке | промежуточное | Склад осматривает партию, а юрист параллельно проверяет договор поставки. |
| inspected | Проверена | промежуточное | Обе проверки завершены, отдел качества принимает решение по их результатам. |
| sent_to_supplier | Направлена поставщику | промежуточное | Рекламация отправлена поставщику, идёт срок ответа 10 дней. |
| satisfied | Удовлетворена | конечное | Поставщик признал рекламацию (замена товара или возврат денег). |
| rejected | Отклонена | конечное | Брак не подтвердился при осмотре или поставщик отказал. |
| expired | Закрыта по сроку | конечное | Поставщик не ответил в установленный срок. |
| cancelled | Отменена | конечное | Отдел качества отозвал рекламацию до отправки поставщику. |

## Поля результатов параллельных ветвей

| Поле | Ветвь | Значения |
|---|---|---|
| warehouse_result | Осмотр партии (склад) | confirmed — брак подтверждён, not_confirmed — не подтверждён |
| legal_result | Проверка договора (юрист) | approved — требования обоснованы, need_rework — нужна доработка |

## Таблица переходов

| № | Текущее состояние | Действие | Роль | Условие перехода | Новое состояние |
|---|---|---|---|---|---|
| 1 | — | create | quality | — | draft |
| 2 | draft | submit | quality | defect_qty > 0 и claim_amount > 0 | on_inspection |
| 3 | draft | cancel | quality | — | cancelled |
| 4 | on_inspection | inspect | warehouse | legal_result пусто | on_inspection |
| 5 | on_inspection | inspect | warehouse | legal_result задан | inspected |
| 6 | on_inspection | legal_review | lawyer | warehouse_result пусто | on_inspection |
| 7 | on_inspection | legal_review | lawyer | warehouse_result задан | inspected |
| 8 | on_inspection | cancel | quality | — | cancelled |
| 9 | inspected | send | quality | warehouse_result = confirmed и legal_result = approved | sent_to_supplier |
| 10 | inspected | reject | quality | warehouse_result = not_confirmed | rejected |
| 11 | inspected | return_for_rework | quality | warehouse_result = confirmed и legal_result = need_rework | draft |
| 12 | inspected | cancel | quality | — | cancelled |
| 13 | sent_to_supplier | accept | supplier | — | satisfied |
| 14 | sent_to_supplier | decline | supplier | — | rejected |
| 15 | sent_to_supplier | expire | system | истёк срок ответа (10 дней) | expired |
