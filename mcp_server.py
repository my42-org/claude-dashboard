#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Claude Dashboard MCP Server - gives Claude Code access to navigation and config."""

import json
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("claude-dashboard")

# Paths
HOME = Path.home()
CLAUDE_CONFIG = HOME / ".claude.json"
CLAUDE_DIR = HOME / ".claude"

# Active projects
PROJECTS = {
    "claude": {
        "name": "Claude Workspace",
        "path": str(HOME / "Desktop" / "Claude"),
        "description": "Main Claude Code working directory",
    },
    "dashboard": {
        "name": "Claude Dashboard",
        "path": str(HOME / "Desktop" / "Claude" / "projects" / "claude-dashboard"),
        "description": "Dashboard and MCP server for Claude Code",
    },
    "personal-brand": {
        "name": "Personal Brand",
        "path": str(HOME / "Desktop" / "Claude" / "projects" / "personal-brand"),
        "description": "Personal brand content and cross-posting",
    },
    "zavod": {
        "name": "Zavod",
        "path": str(HOME / "Desktop" / "Claude" / "projects" / "zavod"),
        "description": "Zavod project documentation",
    },
    "my42-mcp": {
        "name": "my42 MCP",
        "path": str(HOME / "Desktop" / "my42-notify-bot"),
        "description": "MCP server for my42 backend",
    },
}

GITHUB_REPOS = {
    "my42-org": ["my42-backend", "my42-web-frontend", "my42-notify-bot", "landing", "content-factory"],
    "alexmrceo": ["personal-context", "me42"],
}


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except:
        return {}


@mcp.tool()
def list_projects() -> str:
    """List all active projects with paths. Use this to find project locations."""
    lines = ["📂 Active Projects:", ""]
    for key, proj in PROJECTS.items():
        exists = "✓" if Path(proj["path"]).exists() else "✗"
        lines.append(f"[{key}] {proj['name']} ({exists})")
        lines.append(f"    Path: {proj['path']}")
        lines.append(f"    {proj['description']}")
        lines.append("")
    return "\n".join(lines)


@mcp.tool()
def get_project_path(project: str) -> str:
    """Get the full path to a project.

    Args:
        project: Project key (claude, dashboard, personal-brand, zavod, my42-mcp)
    """
    if project in PROJECTS:
        return PROJECTS[project]["path"]
    return f"Unknown project: {project}. Available: {', '.join(PROJECTS.keys())}"


@mcp.tool()
def get_project_files(project: str) -> str:
    """List files in a project directory.

    Args:
        project: Project key
    """
    if project not in PROJECTS:
        return f"Unknown project. Available: {', '.join(PROJECTS.keys())}"

    proj_path = Path(PROJECTS[project]["path"])
    if not proj_path.exists():
        return f"Project path does not exist: {proj_path}"

    files = []
    for f in proj_path.iterdir():
        if f.name.startswith("."):
            continue
        icon = "📁" if f.is_dir() else "📄"
        files.append(f"{icon} {f.name}")

    return f"Files in {project}:\n" + "\n".join(sorted(files)[:30])


@mcp.tool()
def get_claude_config() -> str:
    """Get Claude Code CLI configuration (version, MCP servers, settings)."""
    config = read_json(CLAUDE_CONFIG)

    lines = ["⚙️ Claude Code Config:", ""]

    # CLI info
    lines.append(f"Install method: {config.get('installMethod', 'unknown')}")
    lines.append(f"Auto updates: {config.get('autoUpdates', False)}")
    lines.append(f"Startups: {config.get('numStartups', 0)}")
    lines.append(f"Version: {config.get('lastOnboardingVersion', 'unknown')}")
    lines.append("")

    # Account
    account = config.get("oauthAccount", {})
    if account:
        lines.append(f"Account: {account.get('emailAddress', 'N/A')}")
        lines.append(f"Org: {account.get('organizationName', 'N/A')}")
        lines.append("")

    # MCP servers
    mcp_servers = config.get("mcpServers", {})
    if mcp_servers:
        lines.append(f"🔌 Global MCP Servers ({len(mcp_servers)}):")
        for name, srv in mcp_servers.items():
            lines.append(f"  • {name}: {srv.get('command', '')[:50]}")
        lines.append("")

    # Project count
    projects = config.get("projects", {})
    lines.append(f"📁 Projects in config: {len(projects)}")

    return "\n".join(lines)


@mcp.tool()
def get_mcp_servers() -> str:
    """List all configured MCP servers (global and per-project)."""
    config = read_json(CLAUDE_CONFIG)
    lines = ["🔌 MCP Servers:", ""]

    # Global
    global_mcp = config.get("mcpServers", {})
    if global_mcp:
        lines.append("Global:")
        for name, srv in global_mcp.items():
            lines.append(f"  • {name}")
            lines.append(f"    Command: {srv.get('command', '')}")
            lines.append("")

    # Per-project
    has_project_mcp = False
    for proj_path, proj_config in config.get("projects", {}).items():
        proj_mcp = proj_config.get("mcpServers", {})
        if proj_mcp:
            if not has_project_mcp:
                lines.append("Per-project:")
                has_project_mcp = True
            proj_name = Path(proj_path).name
            for name, srv in proj_mcp.items():
                lines.append(f"  • {name} ({proj_name})")
                lines.append(f"    Command: {srv.get('command', '')}")
                lines.append("")

    if not global_mcp and not has_project_mcp:
        lines.append("No MCP servers configured")

    return "\n".join(lines)


@mcp.tool()
def get_stats() -> str:
    """Get Claude Code usage statistics."""
    stats = read_json(CLAUDE_DIR / "stats-cache.json")

    if not stats:
        return "No stats available"

    lines = ["📊 Usage Stats:", ""]
    lines.append(f"Total sessions: {stats.get('totalSessions', 0)}")
    lines.append(f"Total messages: {stats.get('totalMessages', 0):,}")
    lines.append(f"First session: {stats.get('firstSessionDate', 'N/A')[:10]}")
    lines.append("")

    # Recent activity
    daily = stats.get("dailyActivity", [])
    if daily:
        lines.append("Recent activity:")
        for day in daily[-5:]:
            lines.append(f"  {day['date']}: {day['messageCount']} msgs, {day['sessionCount']} sessions")

    return "\n".join(lines)


@mcp.tool()
def get_github_repos() -> str:
    """List GitHub repositories for my42-org and alexmrceo."""
    lines = ["🐙 GitHub Repos:", ""]

    for org, repos in GITHUB_REPOS.items():
        lines.append(f"{org}:")
        for repo in repos:
            lines.append(f"  • {repo}")
            lines.append(f"    https://github.com/{org}/{repo}")
        lines.append("")

    return "\n".join(lines)


@mcp.tool()
def get_paths() -> str:
    """Get all important paths for Claude Code."""
    lines = ["📍 Important Paths:", ""]

    lines.append(f"Home: {HOME}")
    lines.append(f"Claude config: {CLAUDE_CONFIG}")
    lines.append(f"Claude dir: {CLAUDE_DIR}")
    lines.append("")

    lines.append("Projects:")
    for key, proj in PROJECTS.items():
        lines.append(f"  {key}: {proj['path']}")

    return "\n".join(lines)


@mcp.tool()
def read_claude_md(project: str) -> str:
    """Read CLAUDE.md from a project.

    Args:
        project: Project key
    """
    if project not in PROJECTS:
        return f"Unknown project. Available: {', '.join(PROJECTS.keys())}"

    claude_md = Path(PROJECTS[project]["path"]) / "CLAUDE.md"
    if not claude_md.exists():
        return f"No CLAUDE.md in {project}"

    try:
        content = claude_md.read_text()
        return f"CLAUDE.md for {project}:\n\n{content}"
    except Exception as e:
        return f"Error reading CLAUDE.md: {e}"


if __name__ == "__main__":
    mcp.run()
