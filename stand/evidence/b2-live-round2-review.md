# B2, раунд 2 (9 октября, профиль R5, промпт v2) — разбор по моделям

Метрики ниже описательные, не оценка: число ходов, городов и технологий говорит, куда партия дошла, а не какая модель лучше.
Каждый отказ отнесён либо к модели (сама нарушила правило, которое видела), либо к границе (наш runtime/обвязка не дали законного пути).

**Дефект обвязки, найденный раундом:** рендер показывал `promotion choices: (none)` для всех юнитов, кроме выделенного, а у модели выделения нет — Sonnet и Opus при обязательном повышении (`blocking_type=9`) не видели законного списка и упёрлись в отказы. Исправлено в `stand/play/view.py` после раунда; все отказы по повышениям ниже отнесены к границе. Sonnet дополнительно остановил дефект хоста R-H1-07 (выход 2 на ходе без эффекта).

## Haiku 5.5 medium, потолок $1 — `b2r2-haiku`

Конец: **turn_limit** (N reached). Ходов 30, шагов 123, invalid 3, отказов хоста 0, $0.15, 6.3 с/шаг. Итог: {'cities': 1, 'known_techs': 4, 'own_units': 4, 'total_pop': 3, 'turn': 30}.

**Причины отказов и ошибок:**

- 1× `production outside current own city choices` — модель
- 1× `command params differ from schema` — модель
- 1× `mandatory: end_turn blocking_type=3` — модель

**Ход за ходом (команда → результат; "why" модели в кавычках):**

- **0**: found#1001, research(TECH_POTTERY), production(UNIT_WARRIOR,3,3) ?, train(UNIT_WARRIOR,3,3), skip#1002, skip#1003, end_turn — «Mandatory blocks are cleared: research and production are set and both units have been skipped, so ending the turn is allowed.»
- **1**: move(3,1)#1003, skip#1003, skip#1002, end_turn — «No mandatory blocks remain. Both units have orders or are skipped, and research and production are already set.»
- **2**: move(3,3)#1002, move(3,2)#1003, skip#1002, skip#1003, end_turn — «No mandatory blocks remain. Both units are finished for this turn and research and production are already set, so ending the turn.»
- **3**: skip#1002, skip#1003, end_turn — «Mandatory block is cleared; both units are skipped for this turn, so ending the turn.»
- **4**: skip#1002, skip#1003, end_turn — «Mandatory block is cleared (none). Both units are skipped for this turn, so ending the turn.»
- **5**: skip#1002, skip#1003, end_turn — «Mandatory block is cleared (none). Both units are skipped for this turn, so ending the turn.»
- **6**: skip#1002, skip#1003, end_turn — «Mandatory block is cleared (none). Both units are skipped for this turn, so ending the turn.»
- **7**: skip#1002, skip#1003, end_turn — «Mandatory block is cleared (none). Both units are skipped for this turn, so ending the turn.»
- **8**: skip#1002, skip#1003, end_turn — «Mandatory block is cleared (none). Both units are skipped for this turn, so ending the turn.»
- **9**: skip#1002, skip#1003, end_turn — «Mandatory block is cleared (none). Both units are skipped for this turn, so ending the turn.»
- **10**: train(UNIT_WORKER,3,3), research(TECH_ANIMAL_HUSBANDRY), skip#1002, skip#1003, skip#1017, end_turn — «No mandatory choices remain and all units are skipped for this turn, so I can end the turn.»
- **11**: skip#1002, skip#1003, skip#1017, end_turn — «Mandatory blocking is cleared: no policy, research, production, or unit orders are pending, so I can end the turn.»
- **12**: skip#1002, skip#1003, skip#1017, end_turn — «The mandatory block is cleared and all three units have been skipped for this turn, so I can end the turn.»
- **13**: skip#1002, skip#1003, skip#1017, end_turn — «All three units are skipped and no mandatory choices remain (Mandatory: none), so the turn can end.»
- **14**: skip#1002, skip#1003, skip#1017, end_turn — «Mandatory blocking is cleared: all three units are skipped and no policy, research or production choice is pending. Ending the turn.»
- **15**: skip#1002, skip#1003, skip#1017, end_turn — «Mandatory blocking is cleared: all three units are skipped and no policy, research or production choice is pending. Ending the turn.»
- **16**: skip#1002, skip#1003, skip#1017, end_turn — «Mandatory is now none: all three units are skipped and research and production are set. Ending the turn.»
- **17**: skip#1002, skip#1003, skip#1017, end_turn — «Mandatory blocking is cleared, all three units are skipped, and research and production are already set. Ending the turn.»
- **18**: skip#1002, skip#1003, skip#1017, end_turn — «All three units are skipped and blocking_type is now none. Research and production are already set, so I'm ending the turn.»
- **19**: skip#1002, skip#1003, skip#1017, end_turn — «All three units are skipped and no mandatory choices remain (blocking cleared). Research and production are already set, so I'm ending the t»
- **20**: research(TECH_MINING), skip#1002, skip#1003, skip#1017, end_turn(-1,-1) ?, end_turn — «Mandatory is none and all units are skipped for this turn, so I'm ending the turn with the schema-correct empty params.»
- **21**: skip#1002, skip#1003, skip#1017, end_turn — «No mandatory choices remain and all units are skipped for this turn, so I'm ending the turn.»
- **22**: skip#1002, skip#1017, skip#1003, end_turn — «No mandatory blockers remain. All three units are skipped, research and production are already set, so I'm ending the turn.»
- **23**: skip#1002, skip#1017, skip#1003, end_turn — «No mandatory blockers remain. All three units are skipped for this turn and research and production are already set, so I'm ending the turn.»
- **24**: skip#1002, skip#1017, skip#1003, end_turn — «No mandatory choices remain, and all units are skipped for this turn. Research and production are already set, so I'm ending the turn.»
- **25**: skip#1002, skip#1017, end_turn ?, skip#1003, end_turn — «The mandatory block is cleared and all three units have orders for this turn. Research and production are already set, so I'm ending the tur»
- **26**: skip#1002, skip#1017, skip#1003, end_turn — «Mandatory is now none and all three units are skipped for this turn, so I can end the turn.»
- **27**: skip#1002, skip#1003, skip#1017, end_turn — «All blocking orders are resolved: all three units are skipped and no mandatory choice remains. Ending the turn.»
- **28**: research(TECH_BRONZE_WORKING), skip#1002, skip#1003, skip#1017, end_turn — «Mandatory blocking is cleared and all three units have been skipped for this turn, so ending the turn.»
- **29**: skip#1002, skip#1003, skip#1017, end_turn — «No mandatory blocks remain and all units have orders. Research stays on Bronze Working with its progress banked, so I'm ending the turn.»

## Sonnet 5.5 medium, потолок $3 — `b2r2-sonnet`

Конец: **error** (RuntimeError: missing/truncated/oversized runtime reply; see session_result.json). Ходов 10, шагов 80, invalid 10, отказов хоста 10, $1.74, 6.2 с/шаг. Итог: {'cities': 1, 'known_techs': 2, 'own_units': 3, 'total_pop': 2, 'turn': 10}.

**Причины отказов и ошибок:**

- 7× `session move requires an adjacent destination` — модель
- 7× `command must contain exactly type, unit, params` — модель
- 2× `promotion not applicable to the owned unit` — граница
- 1× `unit missing or command not applicable` — модель
- 1× `no JSON object in the response` — модель
- 1× `unknown command type or non-integer unit` — модель
- 1× `promotion outside that unit's legal list` — граница
- 1× `runtime action failed; see session_result.json` — граница

**Ход за ходом (команда → результат; "why" модели в кавычках):**

- **0**: found#1001, research(TECH_POTTERY), train(UNIT_WARRIOR,3,3), skip#1002, move(5,2)#1003 ✗, move(4,2)#1003, move(5,2)#1003, move(6,2)#1003, skip#1002 ✗, end_turn — «No mandatory choices remain; the skip was refused, so try ending the turn.»
- **1**: move(6,3)#1003, move(6,4)#1003, move(6,5)#1003, move(2,5)#1002, move(1,5)#1002, end_turn — «No mandatory choices remain; all units have used their moves.»
- **2**: move(1,6)#1002, move(1,7)#1002, move(6,6)#1003, move(6,7)#1003, move(6,8)#1003, end_turn — «No mandatory choices remain and all units have acted this turn.»
- **3**: move(2,6)#1002, move(2,5)#1002, move(5,8)#1003, move(6,8)#1003, skip#1003 ?, skip#1003, end_turn — «No mandatory choices remain; all units have orders, so end the turn.»
- **4**: move(5,6)#1003 ✗, move(5,7)#1003, move(6,7)#1003, move(7,7)#1003, move(2,4)#1002, move(3,3)#1002 ✗, move(3,4)#1002, end_turn ?, end_turn — «No mandatory choices remain and the warrior has no moves left, so end the turn.»
- **5**: move(7,6)#1003, move(6,5)#1003, move(5,4)#1003 ✗, move(5,5)#1003, skip#1002 ?, skip#1002, end_turn — «All units have orders and nothing mandatory remains, so end the turn.»
- **6**: move(7,4)#1003 ✗, move(6,5)#1003, move(7,5)#1003, move(8,4)#1003, skip#1002 ?, skip#1002, end_turn — «No mandatory choices remain and all units have orders; end the turn.»
- **7**: none ?, skip#1002, move(9,4)#1003, move(10,4)#1003, move(11,4)#1003, end_turn ?, end_turn — «No mandatory choices remain; the pathfinder is out of moves and the warrior is already skipped.»
- **8**: move(11,2)#1003 ✗, move(10,3)#1003, move(9,3)#1003, move(10,3)#1003, skip#1002 ?, skip#1002, end_turn — «All units have orders and no mandatory choices remain; end the turn.»
- **9**: move(8,4)#1003 ✗, move(9,3)#1003, skip#1003 ?, skip#1003, skip#1002, end_turn — «All units have orders and no mandatory choices remain; end the turn.»
- **10**: research(TECH_MINING), train(UNIT_WORKER,3,3)#UNIT_WORKER ?, train(UNIT_WORKER,3,3), promote(PROMOTION_DRILL_1)#1003 ✗, promote(PROMOTION_SHOCK_1)#1003 ✗, promotion(PROMOTION_SHOCK_1)#1003 ?, skip#1002, move(9,4)#1003 ‼ — «Pathfinder is next to a barbarian warrior. Moving it away and hoping a promotion choice appears, since the promotion lists are empty.»

## Opus 5.5 low, потолок $5 — `b2r2-opus`

Конец: **refused** (three consecutive host refusals). Ходов 16, шагов 97, invalid 2, отказов хоста 11, $4.32, 9.9 с/шаг. Итог: {'cities': 1, 'known_techs': 2, 'own_units': 2, 'total_pop': 2, 'turn': 16}.

**Причины отказов и ошибок:**

- 5× `move destination not applicable: cannot end movement on target` — модель
- 4× `promotion not applicable to the owned unit` — граница
- 1× `session move requires an adjacent destination` — модель
- 1× `wrong parameter type: target_player` — модель
- 1× `mandatory: end_turn blocking_type=9` — граница
- 1× `unit missing or command not applicable` — модель

**Ход за ходом (команда → результат; "why" модели в кавычках):**

- **0**: found#1001, research(TECH_POTTERY), production(BUILDING_MONUMENT,3,3), move(3,3)#1002, skip#1002, move(3,1)#1003, move(4,0)#1003 ✗, move(4,1)#1003, move(5,1)#1003, end_turn — «No mandatory actions remain; warrior is fortified in capital.»
- **1**: move(6,2)#1003, move(6,3)#1003, move(6,4)#1003, skip#1002, end_turn — «All units ordered; end turn.»
- **2**: move(6,5)#1003, move(6,6)#1003, move(6,7)#1003, skip#1002, end_turn — «All units ordered; end turn.»
- **3**: move(6,8)#1003, move(6,9)#1003 ✗, move(7,8)#1003, move(8,8)#1003, skip#1002, end_turn — «All units ordered; end turn.»
- **4**: move(9,8)#1003, move(10,8)#1003, move(11,8)#1003, skip#1002, end_turn — «All units ordered; no mandatory choices remain.»
- **5**: move(12,9)#1003 ✗, move(10,8)#1003, move(9,8)#1003, move(8,8)#1003, skip#1002, end_turn — «All units ordered; no mandatory choices remain.»
- **6**: move(7,8)#1003, move(6,8)#1003, move(5,8)#1003, skip#1002, end_turn — «All units ordered; no mandatory choices remain.»
- **7**: move(4,8)#1003, move(3,7)#1003, move(3,6)#1003, skip#1002, end_turn — «All units ordered; no mandatory choices remain.»
- **8**: move(2,6)#1003, move(1,6)#1003, move(0,6)#1003 ✗, move(1,5)#1003, skip#1002, end_turn — «All units ordered; no mandatory choices remain.»
- **9**: move(0,4)#1003 ✗, move(2,6)#1003, move(2,5)#1003, move(3,4)#1003, skip#1002, end_turn — «All units have orders; no mandatory choices remain.»
- **10**: research(TECH_MINING), skip#1002, move(4,4)#1003, move(5,4)#1003, move(6,3)#1003 ✗, move(6,4)#1003, end_turn — «No mandatory blockers; warrior is fortified in the capital and the pathfinder is out of moves.»
- **11**: skip#1002, move(7,4)#1003, move(7,5)#1003, move(8,5)#1003, end_turn — «No mandatory items remain and all units are handled, so ending the turn.»
- **12**: skip#1002, move(9,5)#1003, move(10,5)#1003, skip#1003, end_turn — «All units have orders and nothing mandatory remains; end the turn.»
- **13**: skip#1002, move(9,5)#1003, move(8,5)#1003, end_turn — «Nothing is mandatory and all units have orders, so end the turn.»
- **14**: skip#1002, skip#1003, end_turn — «Both units are skipped and nothing is mandatory, so end the turn.»
- **15**: promote(PROMOTION_SHOCK_1)#1003 ✗, promote(PROMOTION_DRILL_1)#1003 ✗, attack(63,1016,7,5)#1003 ?, attack(63,1016,7,5)#1003, skip#1002, end_turn — «Nothing is blocking the turn: the warrior is garrisoned, the pathfinder has no moves, and production and research are set.»
- **16**: move(7,4)#1003, move(6,4)#1003, move(5,4)#1003, skip#1002, promote(PROMOTION_SHOCK_1)#1003 ✗, promote(PROMOTION_DRILL_1)#1003 ✗, end_turn ?, skip#1003 ✗ — «No promotion choices are listed and the legacy promotions were refused. Skipping the pathfinder may clear the promotion block on end_turn.»

