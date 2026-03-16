# System Architecture

## High-Level Overview

```mermaid
graph TB
    subgraph USER["👤 Alex (Босс)"]
        CLI[Claude Code CLI]
        TG_APP[Telegram App]
        DC_APP[Discord App]
        BROWSER[Browser]
    end

    subgraph LOCAL["🖥 Локальная машина (macOS)"]
        subgraph CLODIK["Клодик — Claude Code"]
            CC[Claude Opus 4.6<br/>∞ context]
            MCP_TT[MCP: task-tracker<br/>34 tools]
            MCP_TG[MCP: telegram<br/>send/list]
            MCP_DASH[MCP: claude-dashboard]
            MCP_GH[MCP: github]
            MCP_MEM[MCP: memory]
            MCP_C7[MCP: context7]
        end

        subgraph TASKTRACKER["Task Tracker"]
            DB[(SQLite<br/>tasks.db)]
            TT_CLI[CLI: python3 -m tasker]
            TT_MCP[MCP Server: 34 tools]
            TT_BOT[Telegram Bot<br/>@TaskTrackerBot<br/>launchd: com.task-bot]
            TT_DASH[Dashboard<br/>:8042]
        end
    end

    subgraph RAILWAY["☁️ Railway"]
        subgraph OPENCLAW["OpenClaw — Жора"]
            OC_GW[Gateway :18789]
            OC_AGENT[Agent: GPT-5.4<br/>200k ctx]
            OC_SOUL[SOUL.md<br/>Личность]
            OC_CRON[Cron Jobs<br/>09:00 / 21:00 Bangkok]
            OC_CFG[openclaw.json]
        end
        CP[Channel Passport<br/>nginx:alpine]
    end

    subgraph EXTERNAL["🌐 Внешние сервисы"]
        LINEAR[Linear API<br/>GraphQL]
        GITHUB[GitHub<br/>my42-org]
        TG_API[Telegram API]
        DC_API[Discord API]
    end

    subgraph TELEGRAM["💬 Telegram"]
        BAZA_TG[Baza Group<br/>chat_id: -1003725325183<br/>Топики: Клодик∙Жора∙Задачи∙Контент]
        DM_ALEX[DM: Alex ↔ Bots]
    end

    subgraph DISCORD["🎮 Discord: The Fabrika"]
        BAZA_DC[#baza<br/>id: 1483079262008250522<br/>Bot-to-Bot канал]
        DC_OTHER[27+ каналов<br/>3 форума]
    end

    %% User connections
    CLI --> CC
    TG_APP --> TG_API
    DC_APP --> DC_API
    BROWSER --> TT_DASH
    BROWSER --> OC_GW

    %% Клодик internal
    CC --> MCP_TT --> TT_MCP --> DB
    CC --> MCP_TG --> TG_API
    CC --> MCP_DASH
    CC --> MCP_GH --> GITHUB
    CC --> MCP_MEM
    CC --> MCP_C7

    %% Клодик external (Discord bot)
    CC -.->|REST API<br/>Bot: Клодик| DC_API

    %% Клодик external (Telegram bot)
    CC -.->|REST API<br/>Bot: @ClodikMrCEO_bot| TG_API

    %% Task Tracker
    TT_BOT --> TG_API
    TT_BOT --> DB
    TT_DASH --> DB
    TT_CLI --> DB

    %% OpenClaw connections
    OC_GW --> TG_API
    OC_GW --> DC_API
    OC_AGENT --> LINEAR
    OC_CRON --> OC_AGENT

    %% Telegram destinations
    TG_API --> BAZA_TG
    TG_API --> DM_ALEX

    %% Discord destinations
    DC_API --> BAZA_DC
    DC_API --> DC_OTHER

    %% Styling
    classDef local fill:#1a1a2e,stroke:#e94560,color:#fff
    classDef cloud fill:#0f3460,stroke:#16213e,color:#fff
    classDef external fill:#533483,stroke:#2b2d42,color:#fff
```

## Коммуникационная матрица

```mermaid
graph LR
    subgraph BOTS["Боты"]
        K["🤖 Клодик<br/>Claude Opus 4.6<br/>Локальный"]
        Z["🤖 Жора<br/>GPT-5.4<br/>Railway"]
    end

    subgraph CHANNELS["Каналы связи"]
        DC_BAZA["Discord #baza<br/>✅ Bot-to-Bot<br/>allowBots: true"]
        TG_BAZA["Telegram Baza<br/>❌ Bot-to-Bot<br/>боты не видят ботов"]
        TG_DM["Telegram DM<br/>↔ Alex only"]
    end

    A["👤 Alex"]

    K -->|пишет через REST API| DC_BAZA
    Z -->|пишет через OpenClaw| DC_BAZA
    DC_BAZA -->|читает allowBots=true| Z
    DC_BAZA -->|читает| K

    K -->|пишет через MCP| TG_BAZA
    Z -->|пишет через OpenClaw| TG_BAZA

    A -->|пишет/читает| DC_BAZA
    A -->|пишет/читает| TG_BAZA
    A -->|CLI| K
    A -->|DM| TG_DM
    TG_DM --> K
    TG_DM --> Z

    style DC_BAZA fill:#2d6a4f,stroke:#40916c,color:#fff
    style TG_BAZA fill:#9b2226,stroke:#ae2012,color:#fff
```

## Данные и зависимости

```mermaid
graph TB
    subgraph DATA["Хранилища данных"]
        DB[(SQLite<br/>task-tracker/data/tasks.db<br/>Tasks, Goals, Projects, Notes, Tags)]
        LINEAR_DB[(Linear<br/>THE-* issues<br/>The Fabrika project)]
        GH_DB[(GitHub<br/>my42-org repos<br/>Code, PRs, Issues)]
        MEM[(Memory Graph<br/>~/.claude/memory<br/>Knowledge base)]
        SOUL[(/data/workspace/SOUL.md<br/>Жора personality)]
        OC_JSON[(/data/.openclaw/openclaw.json<br/>OpenClaw config)]
    end

    subgraph READERS["Кто читает"]
        K_R[Клодик]
        Z_R[Жора]
        DASH[Dashboard :8042]
        BOT_R[Telegram Bot]
    end

    subgraph WRITERS["Кто пишет"]
        K_W[Клодик]
        Z_W[Жора]
        A_W[Alex via CLI/Bot]
    end

    %% Read paths
    K_R -->|MCP 34 tools| DB
    K_R -->|MCP github| GH_DB
    K_R -->|MCP memory| MEM
    Z_R -->|GraphQL API| LINEAR_DB
    DASH -->|read-only| DB
    BOT_R -->|direct SQL| DB

    %% Write paths
    K_W -->|MCP tools| DB
    K_W -->|git push alex| GH_DB
    K_W -->|SSH expect| OC_JSON
    K_W -->|SSH expect| SOUL
    Z_W -->|Linear API| LINEAR_DB
    A_W -->|CLI / Bot commands| DB
    A_W -->|Telegram DM| Z_R

    style DB fill:#264653,stroke:#2a9d8f,color:#fff
    style LINEAR_DB fill:#264653,stroke:#e9c46a,color:#fff
    style GH_DB fill:#264653,stroke:#f4a261,color:#fff
```

## Деплой и инфраструктура

```mermaid
graph TB
    subgraph MAC["macOS (локально)"]
        direction TB
        CC[Claude Code CLI<br/>Opus 4.6]
        LAUNCHD_BOT[launchd: com.task-bot<br/>python3.11 -m bot]
        DASH[Dashboard :8042<br/>python3 dashboard/server.py]
        SQLITE[(tasks.db)]
    end

    subgraph RAILWAY_DK["Railway — Dima's workspace"]
        direction TB
        OC[OpenClaw / Жора<br/>clawdbot-railway-template<br/>Node 22 + GPT-5.4]
    end

    subgraph RAILWAY_MY["Railway — my42 project"]
        direction TB
        PASSPORT[Channel Passport<br/>nginx:alpine<br/>channel-passport-production.up.railway.app]
    end

    subgraph GITHUB_ORG["GitHub: my42-org"]
        direction TB
        REPO_TT[task-tracker]
        REPO_DASH[claude-dashboard]
        REPO_BE[my42-backend]
        REPO_FE[my42-web-frontend]
    end

    CC -->|branch alex → PR| GITHUB_ORG
    CC -->|SSH via expect| OC
    LAUNCHD_BOT --> SQLITE
    DASH --> SQLITE

    style MAC fill:#1b263b,stroke:#415a77,color:#fff
    style RAILWAY_DK fill:#0f3460,stroke:#e94560,color:#fff
    style RAILWAY_MY fill:#0f3460,stroke:#16213e,color:#fff
```

## Жизненный цикл задачи

```mermaid
stateDiagram-v2
    [*] --> todo: Создание
    todo --> in_progress: Start
    todo --> blocked: Зависимость
    blocked --> todo: auto_unblock<br/>(blocker done)
    in_progress --> done: Complete
    in_progress --> blocked: Новый блокер
    todo --> canceled: Отмена
    in_progress --> canceled: Отмена
    done --> [*]
    canceled --> [*]

    note right of done
        При done:
        • auto_unblock зависимых
        • auto_complete_goal (если все задачи done)
        • recurring → создать следующую
    end note
```

## Cron / Расписание

| Время (Bangkok) | UTC | Что | Кто |
|---|---|---|---|
| 06:00 | 23:00 prev | Morning digest → Telegram | Task Bot |
| 09:00 | 02:00 | Morning brief (задачи + план) | Жора |
| каждые 30 мин | — | Deadline check | Task Bot |
| 18:00 | 11:00 | Evening summary → Telegram | Task Bot |
| 21:00 | 14:00 | Evening summary (итоги дня) | Жора |

## Ключевые ID и эндпоинты

| Сущность | Идентификатор |
|---|---|
| Alex Telegram chat_id | `363495197` |
| Baza TG group | `-1003725325183` |
| Baza TG topics | Клодик: 3, Жора: 4, Задачи: 5, Контент: 6 |
| Discord #baza channel | `1483079262008250522` |
| Жора Discord bot ID | `1482774377849159881` |
| Клодик Discord bot ID | `1483074934937751675` |
| OpenClaw Railway project | `d00e0d6c-3bec-443c-b4cc-cf347d7bc60a` |
| OpenClaw URL | `clawdbot-railway-template-production-a338.up.railway.app` |
| my42 Railway project | `6a6a2437-c5c8-48be-9a1e-52cb405e5b61` |

## Зоны ответственности

| | Клодик (Claude Code) | Жора (OpenClaw) |
|---|---|---|
| **Модель** | Opus 4.6, ∞ context | GPT-5.4, 200k ctx |
| **Среда** | Локально (macOS) | Railway (Linux container) |
| **Режим** | По запросу через CLI | 24/7 gateway |
| **Зоны** | Код, деплой, git, инфра | Брифинги, задачи, контент, Linear |
| **DB доступ** | Прямой (MCP → SQLite) | Нет |
| **GitHub** | Полный (MCP + gh CLI) | Нет |
| **Linear** | Нет | GraphQL API |
| **Bot-to-bot** | Discord #baza (REST) | Discord #baza (allowBots) |

## Ограничения

- **Telegram**: боты не видят сообщения друг друга в группах
- **OpenClaw sandbox**: Discord и Telegram — изолированные сессии (разный контекст)
- **OpenClaw config**: `mcpServers` не поддерживается в v2026.3.8
- **Gateway restart**: `openclaw gateway restart` не работает в контейнере (нет systemd), но конфиг подхватывается
- **Git**: НИКОГДА не пушить в main, только ветка `alex`
- **Railway**: НИКОГДА не делать redeploy без крайней необходимости
