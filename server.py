#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Claude Code Dashboard - FastAPI Server"""

import json
import os
import sqlite3
import subprocess
from pathlib import Path
from datetime import datetime, date
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI(title="Claude Code Dashboard")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Paths
HOME = Path.home()
CLAUDE_CONFIG = HOME / ".claude.json"
CLAUDE_DIR = HOME / ".claude"
CLAUDE_DESKTOP_CONFIG = HOME / "Library" / "Application Support" / "Claude"

# Task Tracker DB
TASKS_DB = HOME / "Desktop" / "Claude" / "task-tracker" / "data" / "tasks.db"

# Slug → local path mapping (for quick-switch / open terminal)
PROJECT_PATHS = {
    "zavod": str(HOME / "Desktop" / "Claude" / "projects" / "zavod"),
    "my42": str(HOME / "Desktop" / "my42-notify-bot"),
    "claude-dashboard": str(HOME / "Desktop" / "Claude" / "projects" / "claude-dashboard"),
    "task-tracker": str(HOME / "Desktop" / "Claude" / "task-tracker"),
    "content-factory": str(HOME / "Desktop" / "Claude" / "projects" / "content-factory"),
}


def query_tasks_db(sql, params=()):
    """Read-only query to task-tracker SQLite DB"""
    try:
        conn = sqlite3.connect(str(TASKS_DB))
        conn.row_factory = sqlite3.Row
        rows = conn.execute(sql, params).fetchall()
        conn.close()
        return [dict(r) for r in rows]
    except Exception:
        return []

# GitHub repos (my42-org)
GITHUB_REPOS = {
    "my42-org": [
        "my42-backend",
        "my42-web-frontend",
        "my42-notify-bot",
        "landing",
        "content-factory",
        "personal-context",
        "demo-dashboard",
    ],
    "alexmrceo": [
        "personal-context",
        "me42",
    ]
}


def read_json_file(path: Path) -> dict:
    """Read JSON file safely"""
    try:
        with open(path, "r") as f:
            return json.load(f)
    except Exception:
        return {}


def run_command(cmd: list) -> str:
    """Run shell command and return output"""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        return result.stdout.strip() if result.returncode == 0 else ""
    except Exception:
        return ""


def get_claude_version() -> dict:
    """Get Claude Code CLI version info"""
    version = run_command(["claude", "--version"])
    if version:
        parts = version.split()
        return {
            "version": parts[0] if parts else "unknown",
            "full": version,
        }
    return {"version": "unknown", "full": ""}


# === API ENDPOINTS ===

@app.get("/api/overview")
async def get_overview():
    """Dashboard overview"""
    config = read_json_file(CLAUDE_CONFIG)
    version_info = get_claude_version()

    # Count MCP servers (global + per-project)
    global_mcp = config.get("mcpServers", {})
    project_mcp_count = sum(
        len(p.get("mcpServers", {}))
        for p in config.get("projects", {}).values()
    )

    return {
        "cli": {
            "version": version_info["version"],
            "fullVersion": version_info["full"],
            "installMethod": config.get("installMethod", "unknown"),
            "autoUpdates": config.get("autoUpdates", False),
        },
        "account": {
            "email": config.get("oauthAccount", {}).get("emailAddress", ""),
            "displayName": config.get("oauthAccount", {}).get("displayName", ""),
            "orgName": config.get("oauthAccount", {}).get("organizationName", ""),
        },
        "counts": {
            "mcpServers": len(global_mcp) + project_mcp_count,
            "globalMcp": len(global_mcp),
            "projectMcp": project_mcp_count,
            "projects": len(config.get("projects", {})),
            "activeProjects": len(query_tasks_db("SELECT id FROM projects WHERE archived_at IS NULL")),
            "startups": config.get("numStartups", 0),
        },
        "dates": {
            "firstStart": config.get("firstStartTime"),
            "onboardingVersion": config.get("lastOnboardingVersion"),
        }
    }


@app.get("/api/config")
async def get_config():
    """Full Claude config"""
    config = read_json_file(CLAUDE_CONFIG)

    # Filter sensitive data
    safe_config = {
        "installMethod": config.get("installMethod"),
        "autoUpdates": config.get("autoUpdates"),
        "numStartups": config.get("numStartups"),
        "hasCompletedOnboarding": config.get("hasCompletedOnboarding"),
        "lastOnboardingVersion": config.get("lastOnboardingVersion"),
        "cachedStatsigGates": config.get("cachedStatsigGates", {}),
        "cachedGrowthBookFeatures": {
            k: v for k, v in config.get("cachedGrowthBookFeatures", {}).items()
            if isinstance(v, bool) and v
        },
    }

    return safe_config


@app.get("/api/mcp")
async def get_mcp_servers():
    """All MCP servers (global + per-project)"""
    config = read_json_file(CLAUDE_CONFIG)

    result = {
        "global": [],
        "projects": [],
    }

    # Global MCP servers
    for name, server in config.get("mcpServers", {}).items():
        result["global"].append({
            "name": name,
            "type": server.get("type", "stdio"),
            "command": server.get("command", ""),
            "args": server.get("args", []),
            "env": list(server.get("env", {}).keys()),
            "scope": "global",
        })

    # Per-project MCP servers
    for proj_path, proj_config in config.get("projects", {}).items():
        proj_mcp = proj_config.get("mcpServers", {})
        if proj_mcp:
            proj_name = Path(proj_path).name
            for name, server in proj_mcp.items():
                result["projects"].append({
                    "name": name,
                    "project": proj_name,
                    "projectPath": proj_path,
                    "type": server.get("type", "stdio"),
                    "command": server.get("command", ""),
                    "args": server.get("args", []),
                    "scope": "project",
                })

    return result


@app.get("/api/projects/list")
async def get_projects_list():
    """All projects from task-tracker DB with task/goal counts"""
    projects = query_tasks_db("SELECT id, slug, name, summary FROM projects WHERE archived_at IS NULL")
    result = []

    for proj in projects:
        pid = proj["id"]

        # Task counts
        tasks = query_tasks_db(
            "SELECT status, COUNT(*) as cnt FROM tasks WHERE project_id = ? GROUP BY status", (pid,)
        )
        task_counts = {r["status"]: r["cnt"] for r in tasks}
        total_tasks = sum(task_counts.values())
        done_tasks = task_counts.get("done", 0) + task_counts.get("canceled", 0)
        open_tasks = total_tasks - done_tasks

        # Goal counts
        goals = query_tasks_db(
            "SELECT status, COUNT(*) as cnt FROM goals WHERE project_id = ? GROUP BY status", (pid,)
        )
        goal_counts = {r["status"]: r["cnt"] for r in goals}
        total_goals = sum(goal_counts.values())
        done_goals = goal_counts.get("done", 0)

        # Tags
        tags = query_tasks_db(
            "SELECT t.name FROM tags t JOIN project_tags pt ON t.id = pt.tag_id WHERE pt.project_id = ?", (pid,)
        )

        local_path = PROJECT_PATHS.get(proj["slug"])
        exists = Path(local_path).exists() if local_path else False

        result.append({
            "slug": proj["slug"],
            "name": proj["name"],
            "summary": proj["summary"],
            "path": local_path,
            "exists": exists,
            "tags": [t["name"] for t in tags],
            "tasks": {"total": total_tasks, "open": open_tasks, "done": done_tasks},
            "goals": {"total": total_goals, "done": done_goals},
        })

    return result


@app.get("/api/projects/{slug}")
async def get_project_details(slug: str):
    """Get project details from DB"""
    projects = query_tasks_db("SELECT id, slug, name, summary FROM projects WHERE slug = ?", (slug,))
    if not projects:
        return {"error": "Project not found"}

    proj = projects[0]
    pid = proj["id"]

    goals = query_tasks_db(
        "SELECT id, title, description, horizon, status, target_date FROM goals WHERE project_id = ? ORDER BY status, target_date", (pid,)
    )
    tasks = query_tasks_db(
        "SELECT id, title, status, priority, due_date, goal_id FROM tasks WHERE project_id = ? ORDER BY priority, due_date", (pid,)
    )
    tags = query_tasks_db(
        "SELECT t.name FROM tags t JOIN project_tags pt ON t.id = pt.tag_id WHERE pt.project_id = ?", (pid,)
    )

    local_path = PROJECT_PATHS.get(slug)

    return {
        "slug": proj["slug"],
        "name": proj["name"],
        "summary": proj["summary"],
        "path": local_path,
        "tags": [t["name"] for t in tags],
        "goals": goals,
        "tasks": tasks,
    }


@app.get("/api/tasks/overview")
async def get_tasks_overview():
    """Task tracker overview — counts, project progress, overdue, upcoming"""
    today = date.today().isoformat()

    # Counts
    projects = query_tasks_db("SELECT COUNT(*) as cnt FROM projects WHERE archived_at IS NULL")
    goals_total = query_tasks_db("SELECT COUNT(*) as cnt FROM goals")
    goals_done = query_tasks_db("SELECT COUNT(*) as cnt FROM goals WHERE status = 'done'")
    tasks_total = query_tasks_db("SELECT COUNT(*) as cnt FROM tasks")
    tasks_open = query_tasks_db("SELECT COUNT(*) as cnt FROM tasks WHERE status NOT IN ('done', 'canceled')")
    tasks_done = query_tasks_db("SELECT COUNT(*) as cnt FROM tasks WHERE status = 'done'")
    tasks_overdue = query_tasks_db(
        "SELECT COUNT(*) as cnt FROM tasks WHERE due_date < ? AND status NOT IN ('done', 'canceled')", (today,)
    )

    counts = {
        "projects": projects[0]["cnt"] if projects else 0,
        "goals": {"total": goals_total[0]["cnt"], "done": goals_done[0]["cnt"]},
        "tasks": {
            "total": tasks_total[0]["cnt"],
            "open": tasks_open[0]["cnt"],
            "done": tasks_done[0]["cnt"],
            "overdue": tasks_overdue[0]["cnt"],
        },
    }

    # Per-project progress
    proj_rows = query_tasks_db("SELECT id, slug, name, summary FROM projects WHERE archived_at IS NULL")
    project_progress = []
    for p in proj_rows:
        pid = p["id"]
        t_total = query_tasks_db("SELECT COUNT(*) as cnt FROM tasks WHERE project_id = ?", (pid,))
        t_done = query_tasks_db("SELECT COUNT(*) as cnt FROM tasks WHERE project_id = ? AND status = 'done'", (pid,))
        g = query_tasks_db(
            "SELECT id, title, status, target_date FROM goals WHERE project_id = ? ORDER BY status, target_date", (pid,)
        )
        project_progress.append({
            "slug": p["slug"],
            "name": p["name"],
            "summary": p["summary"],
            "tasks_total": t_total[0]["cnt"],
            "tasks_done": t_done[0]["cnt"],
            "goals": g,
        })

    # Overdue tasks
    overdue = query_tasks_db(
        """SELECT t.id, t.title, t.priority, t.due_date, t.status, p.slug as project_slug, p.name as project_name
           FROM tasks t LEFT JOIN projects p ON t.project_id = p.id
           WHERE t.due_date < ? AND t.status NOT IN ('done', 'canceled')
           ORDER BY t.due_date, t.priority""", (today,)
    )

    # Upcoming (next 3 days)
    from datetime import timedelta
    upcoming_date = (date.today() + timedelta(days=3)).isoformat()
    upcoming = query_tasks_db(
        """SELECT t.id, t.title, t.priority, t.due_date, t.status, p.slug as project_slug, p.name as project_name
           FROM tasks t LEFT JOIN projects p ON t.project_id = p.id
           WHERE t.due_date >= ? AND t.due_date <= ? AND t.status NOT IN ('done', 'canceled')
           ORDER BY t.due_date, t.priority""", (today, upcoming_date)
    )

    return {
        "counts": counts,
        "projects": project_progress,
        "overdue": overdue,
        "upcoming": upcoming,
    }


@app.get("/api/stats")
async def get_stats():
    """Usage statistics"""
    stats_file = CLAUDE_DIR / "stats-cache.json"
    stats = read_json_file(stats_file)

    if not stats:
        return {"error": "No stats found"}

    return {
        "totalSessions": stats.get("totalSessions", 0),
        "totalMessages": stats.get("totalMessages", 0),
        "firstSessionDate": stats.get("firstSessionDate"),
        "lastComputedDate": stats.get("lastComputedDate"),
        "dailyActivity": stats.get("dailyActivity", [])[-14:],  # Last 14 days
        "hourCounts": stats.get("hourCounts", {}),
        "modelUsage": stats.get("modelUsage", {}),
        "longestSession": stats.get("longestSession"),
    }


@app.get("/api/github")
async def get_github_repos():
    """GitHub repos info"""
    result = {}

    for org, repos in GITHUB_REPOS.items():
        result[org] = []
        for repo in repos:
            # Get last commit date
            cmd = ["gh", "repo", "view", f"{org}/{repo}", "--json", "pushedAt", "-q", ".pushedAt"]
            pushed = run_command(cmd)

            result[org].append({
                "name": repo,
                "fullName": f"{org}/{repo}",
                "pushedAt": pushed[:10] if pushed else None,
                "url": f"https://github.com/{org}/{repo}",
            })

    return result


@app.get("/api/paths")
async def get_paths():
    """All important paths for navigation"""
    return {
        "home": str(HOME),
        "claudeConfig": str(CLAUDE_CONFIG),
        "claudeDir": str(CLAUDE_DIR),
        "desktopClaude": str(CLAUDE_DESKTOP_CONFIG),
        "projects": PROJECT_PATHS,
        "github": GITHUB_REPOS,
    }


# Built-in commands
BUILTIN_COMMANDS = [
    {"name": "/help", "description": "Справка по командам"},
    {"name": "/clear", "description": "Очистить контекст"},
    {"name": "/compact", "description": "Сжать контекст"},
    {"name": "/config", "description": "Настройки"},
    {"name": "/cost", "description": "Статистика токенов"},
    {"name": "/init", "description": "Создать CLAUDE.md"},
    {"name": "/memory", "description": "Редактировать CLAUDE.md"},
    {"name": "/mcp", "description": "Управление MCP"},
    {"name": "/model", "description": "Выбор модели"},
    {"name": "/plan", "description": "Режим планирования"},
    {"name": "/resume", "description": "Возобновить сессию"},
    {"name": "/stats", "description": "Статистика использования"},
    {"name": "/vim", "description": "Vim-режим редактирования"},
]


@app.get("/api/skills")
async def get_skills():
    """Get all skills (built-in + custom)"""
    result = {
        "builtin": BUILTIN_COMMANDS,
        "custom": [],
        "skillsDir": str(CLAUDE_DIR / "skills"),
    }

    # Scan custom skills
    skills_dir = CLAUDE_DIR / "skills"
    if skills_dir.exists():
        for skill_dir in skills_dir.iterdir():
            if skill_dir.is_dir():
                skill_md = skill_dir / "SKILL.md"
                if skill_md.exists():
                    try:
                        content = skill_md.read_text()
                        # Parse frontmatter
                        lines = content.split("\n")
                        name = skill_dir.name
                        description = ""

                        in_frontmatter = False
                        for line in lines:
                            if line.strip() == "---":
                                in_frontmatter = not in_frontmatter
                                continue
                            if in_frontmatter:
                                if line.startswith("name:"):
                                    name = line.split(":", 1)[1].strip()
                                elif line.startswith("description:"):
                                    description = line.split(":", 1)[1].strip()

                        result["custom"].append({
                            "name": f"/{name}",
                            "description": description,
                            "path": str(skill_md),
                            "size": len(content),
                        })
                    except Exception:
                        pass

    return result


@app.get("/api/skills/{name}")
async def get_skill_content(name: str):
    """Get skill content"""
    skill_md = CLAUDE_DIR / "skills" / name / "SKILL.md"
    if skill_md.exists():
        try:
            return {"name": name, "content": skill_md.read_text()}
        except Exception as e:
            return {"error": str(e)}
    return {"error": "Skill not found"}


@app.get("/api/sessions/recent")
async def get_recent_sessions():
    """Get recent Claude sessions"""
    result = []

    # Read from history.jsonl (last entries)
    history_file = CLAUDE_DIR / "history.jsonl"
    if history_file.exists():
        try:
            lines = history_file.read_text().strip().split("\n")[-20:]
            seen_sessions = set()
            for line in reversed(lines):
                try:
                    entry = json.loads(line)
                    session_id = entry.get("sessionId", "")
                    if session_id and session_id not in seen_sessions:
                        seen_sessions.add(session_id)
                        result.append({
                            "sessionId": session_id,
                            "timestamp": entry.get("timestamp"),
                            "directory": entry.get("cwd", ""),
                        })
                        if len(result) >= 5:
                            break
                except:
                    continue
        except:
            pass

    return result


@app.post("/api/terminal/open")
async def open_terminal(data: dict):
    """Open Terminal.app in project directory and run claude"""
    path = data.get("path", "")
    command = data.get("command", "claude")

    if not path or not Path(path).exists():
        return {"error": "Invalid path"}

    # Create temp script and open it
    import tempfile
    script_content = f'''#!/bin/bash
cd "{path}"
{command}
exec $SHELL
'''

    # Write temp .command file
    tmp_script = Path(tempfile.gettempdir()) / "claude_open.command"
    tmp_script.write_text(script_content)
    tmp_script.chmod(0o755)

    try:
        subprocess.run(["open", "-a", "Terminal", str(tmp_script)], check=True)
        return {"ok": True, "path": path}
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/cli")
async def get_cli_info():
    """Get detailed CLI information"""
    config = read_json_file(CLAUDE_CONFIG)
    version_info = get_claude_version()

    # Check for updates
    latest_version = run_command(["claude", "update", "--check"])
    has_update = "New version available" in latest_version if latest_version else False
    latest = ""
    if has_update:
        # Extract version from output
        import re
        match = re.search(r'(\d+\.\d+\.\d+)', latest_version)
        if match:
            latest = match.group(1)

    return {
        "version": version_info["version"],
        "fullVersion": version_info["full"],
        "installMethod": config.get("installMethod", "unknown"),
        "autoUpdates": config.get("autoUpdates", False),
        "hasUpdate": has_update,
        "latestVersion": latest,
        "firstStart": config.get("firstStartTime"),
        "lastOnboardingVersion": config.get("lastOnboardingVersion"),
        "numStartups": config.get("numStartups", 0),
        "paths": {
            "config": str(CLAUDE_CONFIG),
            "dir": str(CLAUDE_DIR),
            "skills": str(CLAUDE_DIR / "skills"),
        },
        "commands": {
            "update": "claude update",
            "doctor": "claude doctor",
            "mcpList": "claude mcp list",
        }
    }


@app.get("/api/quick-switch")
async def get_quick_switch():
    """Get data for quick project switcher"""
    db_projects = query_tasks_db("SELECT slug, name FROM projects WHERE archived_at IS NULL")
    result = []

    for proj in db_projects:
        local_path = PROJECT_PATHS.get(proj["slug"])
        if not local_path:
            continue
        p = Path(local_path)
        short = f"~/{p.relative_to(HOME)}" if str(p).startswith(str(HOME)) else local_path
        result.append({
            "key": proj["slug"],
            "name": proj["name"],
            "path": local_path,
            "shortPath": short,
            "command": f"cd {local_path} && claude",
        })

    return result


# Static files
static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/")
async def index():
    """Serve index.html"""
    return FileResponse(static_dir / "index.html")


if __name__ == "__main__":
    print("🚀 Claude Code Dashboard: http://localhost:8042")
    uvicorn.run(app, host="127.0.0.1", port=8042)
