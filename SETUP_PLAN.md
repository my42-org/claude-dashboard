# Claude Code Productivity Setup

## Статус: ✅ Готово к использованию

---

## MCP Servers (в ~/.claude.json)

| MCP | Назначение | Статус |
|-----|------------|--------|
| claude-dashboard | Контекст проектов | ✅ |
| github | GitHub API | ✅ |
| memory | Память между сессиями | ✅ |
| context7 | Актуальная документация | ✅ |
| supabase | Доступ к БД | ✅ (нужен логин) |

---

## Skills (в ~/.claude/skills/)

| Skill | Назначение |
|-------|------------|
| /catchup | Загрузить контекст проекта |
| /done | Коммит + push + PR |
| /status | Статус проекта |
| /remember | Добавить в CLAUDE.md |
| /find | Поиск по проектам |
| /push | Быстрый push |
| /ctx | Контекст через dashboard |
| /init-project | Создать CLAUDE.md |

---

## Hook

SessionStart — показывает проект и ветку при старте сессии.

---

## Dashboard

http://localhost:8042 — запуск через иконку на рабочем столе.
Терминал открывается через Quick Actions.
