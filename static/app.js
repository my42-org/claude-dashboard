// Claude Code Dashboard - Frontend

const API_BASE = '';

// Tab switching
document.querySelectorAll('.tab').forEach(tab => {
    tab.addEventListener('click', () => {
        document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
        tab.classList.add('active');
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        document.getElementById(tab.dataset.tab).classList.add('active');
        loadTabContent(tab.dataset.tab);
    });
});

async function loadTabContent(tabId) {
    switch (tabId) {
        case 'overview': await loadOverview(); break;
        case 'config': await loadConfig(); break;
        case 'mcp': await loadMCP(); break;
        case 'projects': await loadProjects(); break;
        case 'tasks': await loadTasks(); break;
        case 'stats': await loadStats(); break;
        case 'github': await loadGitHub(); break;
        case 'skills': await loadSkills(); break;
        case 'cli': await loadCLI(); break;
    }
}

async function fetchAPI(endpoint) {
    try {
        const response = await fetch(`${API_BASE}/api/${endpoint}`);
        return await response.json();
    } catch (error) {
        console.error(`Error fetching ${endpoint}:`, error);
        return null;
    }
}

function formatDate(dateStr) {
    if (!dateStr) return '--';
    return new Date(dateStr).toLocaleDateString('ru-RU', {
        year: 'numeric', month: 'short', day: 'numeric'
    });
}

// === OVERVIEW ===
async function loadOverview() {
    const data = await fetchAPI('overview');
    if (!data) return;

    document.getElementById('cli-version').textContent = `v${data.cli.version}`;
    document.getElementById('overview-version').textContent = data.cli.version;
    document.getElementById('overview-install').textContent = data.cli.installMethod;
    document.getElementById('overview-mcp').textContent = data.counts.mcpServers;
    document.getElementById('overview-projects').textContent = data.counts.activeProjects;
    document.getElementById('overview-email').textContent = data.account.email || '--';
    document.getElementById('overview-org').textContent = data.account.orgName || '--';
    document.getElementById('overview-first-start').textContent = formatDate(data.dates.firstStart);
    document.getElementById('overview-startups').textContent = data.counts.startups;
    document.getElementById('last-update').textContent = new Date().toLocaleTimeString();

    // Load quick switch
    loadQuickSwitch();
}

async function loadQuickSwitch() {
    const projects = await fetchAPI('quick-switch');
    if (!projects) return;

    const container = document.getElementById('quick-switch');
    container.innerHTML = projects.map(p => `
        <button class="quick-btn" onclick="openTerminal('${p.path}', this)" title="${p.shortPath}">
            <span>${p.name}</span>
        </button>
    `).join('');
}

async function openTerminal(path, btn) {
    btn.classList.add('loading');
    try {
        const response = await fetch('/api/terminal/open', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path, command: 'claude' })
        });
        const data = await response.json();
        if (data.ok) {
            showToast('Terminal opened: ' + path.split('/').pop());
            btn.classList.add('copied');
            setTimeout(() => btn.classList.remove('copied'), 2000);
        } else {
            showToast('Error: ' + data.error);
        }
    } catch (e) {
        showToast('Error: ' + e.message);
    }
    btn.classList.remove('loading');
}

function copyCommand(cmd, btn) {
    navigator.clipboard.writeText(cmd).then(() => {
        btn.classList.add('copied');
        showToast('Copied: ' + cmd);
        setTimeout(() => btn.classList.remove('copied'), 2000);
    });
}

function showToast(message) {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(() => toast.remove(), 3000);
}

// === CONFIG ===
async function loadConfig() {
    const data = await fetchAPI('config');
    if (!data) return;

    const settingsEl = document.getElementById('config-settings');
    settingsEl.innerHTML = `
        <div class="info-row"><span class="info-label">Install Method:</span><span class="info-value">${data.installMethod}</span></div>
        <div class="info-row"><span class="info-label">Auto Updates:</span><span class="info-value">${data.autoUpdates ? 'Enabled' : 'Disabled'}</span></div>
        <div class="info-row"><span class="info-label">Startups:</span><span class="info-value">${data.numStartups}</span></div>
        <div class="info-row"><span class="info-label">Onboarding:</span><span class="info-value">${data.hasCompletedOnboarding ? 'Complete' : 'Pending'}</span></div>
        <div class="info-row"><span class="info-label">Last Version:</span><span class="info-value">${data.lastOnboardingVersion}</span></div>
    `;

    const featuresEl = document.getElementById('config-features');
    const features = Object.entries(data.cachedGrowthBookFeatures || {});
    if (features.length === 0) {
        featuresEl.innerHTML = '<div class="info-row">No enabled features</div>';
    } else {
        featuresEl.innerHTML = features.map(([key, val]) =>
            `<div class="tag active">${key.replace('tengu_', '')}</div>`
        ).join(' ');
    }
}

// === MCP ===
async function loadMCP() {
    const data = await fetchAPI('mcp');
    if (!data) return;

    const globalEl = document.getElementById('mcp-global');
    if (data.global.length === 0) {
        globalEl.innerHTML = '<div class="list-item"><span class="list-item-title">No global MCP servers</span></div>';
    } else {
        globalEl.innerHTML = data.global.map(srv => `
            <div class="list-item">
                <div class="list-item-header">
                    <span class="list-item-title">${srv.name}</span>
                    <span class="list-item-badge">${srv.type}</span>
                </div>
                <div class="list-item-meta">${srv.command}</div>
                ${srv.env.length > 0 ? `<div class="list-item-tags">${srv.env.map(e => `<span class="tag">ENV: ${e}</span>`).join('')}</div>` : ''}
            </div>
        `).join('');
    }

    const projectsEl = document.getElementById('mcp-projects');
    if (data.projects.length === 0) {
        projectsEl.innerHTML = '<div class="list-item"><span class="list-item-title">No per-project MCP servers</span></div>';
    } else {
        projectsEl.innerHTML = data.projects.map(srv => `
            <div class="list-item">
                <div class="list-item-header">
                    <span class="list-item-title">${srv.name}</span>
                    <span class="list-item-badge">${srv.project}</span>
                </div>
                <div class="list-item-meta">${srv.command}</div>
            </div>
        `).join('');
    }
}

// === PROJECTS ===
async function loadProjects() {
    const projects = await fetchAPI('projects/list');
    if (!projects) return;

    const listEl = document.getElementById('projects-list');
    listEl.innerHTML = projects.map(proj => {
        const pct = proj.tasks.total > 0 ? Math.round((proj.tasks.done / proj.tasks.total) * 100) : 0;
        return `
        <div class="list-item" onclick="showProjectDetail('${proj.slug}')">
            <div class="list-item-header">
                <span class="list-item-title">${proj.name}</span>
                <span class="list-item-badge">${proj.tasks.done}/${proj.tasks.total} tasks</span>
            </div>
            ${proj.summary ? `<div class="list-item-desc">${proj.summary}</div>` : ''}
            <div class="progress-bar" style="margin-top:8px">
                <div class="progress-fill" style="width:${pct}%"></div>
            </div>
            <div class="list-item-tags" style="margin-top:8px">
                ${proj.tags.map(t => `<span class="tag">${t}</span>`).join('')}
                ${proj.goals.total > 0 ? `<span class="tag active">${proj.goals.done}/${proj.goals.total} goals</span>` : ''}
                ${proj.path && proj.exists ? `<span class="tag active">local</span>` : ''}
            </div>
            ${proj.path ? `<div style="margin-top:6px">
                <button class="quick-btn" onclick="event.stopPropagation(); openTerminal('${proj.path}', this)" style="font-size:12px;padding:4px 8px">Open Terminal</button>
            </div>` : ''}
        </div>
    `}).join('');
}

async function showProjectDetail(slug) {
    const detail = await fetchAPI(`projects/${slug}`);
    if (!detail || detail.error) return;

    document.getElementById('project-detail-name').textContent = detail.name;

    let content = `<div class="info-section">`;
    if (detail.summary) content += `<div class="info-row"><span class="info-label">Summary:</span><span class="info-value">${detail.summary}</span></div>`;
    if (detail.path) content += `<div class="info-row"><span class="info-label">Path:</span><span class="info-value">${detail.path}</span></div>`;
    if (detail.tags.length) content += `<div class="info-row"><span class="info-label">Tags:</span><span class="info-value">${detail.tags.join(', ')}</span></div>`;
    content += `</div>`;

    if (detail.goals && detail.goals.length > 0) {
        content += `<h3>Goals</h3><div class="list">`;
        for (const g of detail.goals) {
            content += `
                <div class="list-item small">
                    <div class="list-item-header">
                        <span><span class="goal-status ${g.status}"></span>${g.title}</span>
                        <span class="list-item-badge">${g.status}</span>
                    </div>
                    ${g.target_date ? `<div class="list-item-meta">Target: ${g.target_date}</div>` : ''}
                </div>`;
        }
        content += `</div>`;
    }

    if (detail.tasks && detail.tasks.length > 0) {
        content += `<h3>Tasks</h3><div class="list">`;
        for (const t of detail.tasks) {
            const prioClass = t.priority ? `p${t.priority}` : '';
            content += `
                <div class="task-row">
                    <span>${t.title}</span>
                    <span>
                        ${t.priority ? `<span class="priority-badge ${prioClass}">P${t.priority}</span>` : ''}
                        <span class="list-item-badge ${t.status === 'done' ? 'success' : ''}">${t.status}</span>
                        ${t.due_date ? `<span class="list-item-meta">${t.due_date}</span>` : ''}
                    </span>
                </div>`;
        }
        content += `</div>`;
    }

    document.getElementById('project-detail-content').innerHTML = content;
    document.getElementById('project-detail').classList.remove('hidden');
}

function closeProjectDetail() {
    document.getElementById('project-detail').classList.add('hidden');
}

// === TASKS ===
async function loadTasks() {
    const data = await fetchAPI('tasks/overview');
    if (!data) return;

    const c = data.counts;

    // Summary cards
    document.getElementById('tasks-summary').innerHTML = `
        <div class="card">
            <div class="card-title">Projects</div>
            <div class="card-value">${c.projects}</div>
        </div>
        <div class="card">
            <div class="card-title">Goals</div>
            <div class="card-value">${c.goals.done}<span style="font-size:14px;color:var(--text-secondary)">/${c.goals.total}</span></div>
        </div>
        <div class="card">
            <div class="card-title">Open Tasks</div>
            <div class="card-value">${c.tasks.open}</div>
        </div>
        <div class="card">
            <div class="card-title">Overdue</div>
            <div class="card-value ${c.tasks.overdue > 0 ? 'overdue' : ''}">${c.tasks.overdue}</div>
        </div>
    `;

    // Projects progress
    const projEl = document.getElementById('tasks-projects');
    projEl.innerHTML = data.projects.map(p => {
        const pct = p.tasks_total > 0 ? Math.round((p.tasks_done / p.tasks_total) * 100) : 0;
        const goalsHtml = p.goals.map(g =>
            `<span><span class="goal-status ${g.status}"></span>${g.title}</span>`
        ).join(' &nbsp; ');
        return `
            <div class="list-item">
                <div class="list-item-header">
                    <span class="list-item-title">${p.name}</span>
                    <span class="list-item-badge">${p.tasks_done}/${p.tasks_total} (${pct}%)</span>
                </div>
                ${p.summary ? `<div class="list-item-desc">${p.summary}</div>` : ''}
                <div class="progress-bar" style="margin-top:8px">
                    <div class="progress-fill" style="width:${pct}%"></div>
                </div>
                ${p.goals.length > 0 ? `<div style="margin-top:8px;font-size:13px;color:var(--text-secondary)">${goalsHtml}</div>` : ''}
            </div>
        `;
    }).join('');

    // Overdue
    const urgentEl = document.getElementById('tasks-urgent');
    if (data.overdue.length === 0) {
        urgentEl.innerHTML = '<div class="list-item small"><span class="list-item-meta">No overdue tasks</span></div>';
    } else {
        urgentEl.innerHTML = data.overdue.map(t => renderTaskRow(t, true)).join('');
    }

    // Upcoming
    const upcomingEl = document.getElementById('tasks-upcoming');
    if (data.upcoming.length === 0) {
        upcomingEl.innerHTML = '<div class="list-item small"><span class="list-item-meta">No upcoming tasks</span></div>';
    } else {
        upcomingEl.innerHTML = data.upcoming.map(t => renderTaskRow(t, false)).join('');
    }
}

function renderTaskRow(t, isOverdue) {
    const prioClass = t.priority ? `p${t.priority}` : '';
    return `
        <div class="task-row" style="padding:8px 12px;background:var(--bg-secondary);border:1px solid var(--border);border-radius:6px;margin-bottom:4px">
            <span>
                ${t.priority ? `<span class="priority-badge ${prioClass}">P${t.priority}</span>` : ''}
                <span ${isOverdue ? 'class="overdue"' : ''}>${t.title}</span>
            </span>
            <span style="font-size:12px;color:var(--text-secondary)">
                ${t.project_name ? `<span class="tag">${t.project_name}</span>` : ''}
                ${t.due_date ? `<span class="${isOverdue ? 'overdue' : ''}">${t.due_date}</span>` : ''}
            </span>
        </div>
    `;
}

// === STATS ===
async function loadStats() {
    const stats = await fetchAPI('stats');
    if (!stats || stats.error) return;

    document.getElementById('stats-sessions').textContent = stats.totalSessions;
    document.getElementById('stats-messages').textContent = stats.totalMessages?.toLocaleString() || '--';
    document.getElementById('stats-first').textContent = formatDate(stats.firstSessionDate);

    renderDailyChart(stats.dailyActivity || []);
    renderHourChart(stats.hourCounts || {});
}

function renderDailyChart(data) {
    const container = document.getElementById('stats-chart');
    if (data.length === 0) {
        container.innerHTML = '<p>No activity data</p>';
        return;
    }

    const maxMessages = Math.max(...data.map(d => d.messageCount));

    container.innerHTML = `
        <div class="chart-bar-container">
            ${data.map(day => {
                const height = (day.messageCount / maxMessages) * 120;
                return `
                    <div class="chart-bar">
                        <div class="chart-bar-value">${day.messageCount}</div>
                        <div class="chart-bar-fill" style="height: ${height}px"></div>
                        <div class="chart-bar-label">${day.date.slice(5)}</div>
                    </div>
                `;
            }).join('')}
        </div>
    `;
}

function renderHourChart(hourCounts) {
    const container = document.getElementById('hour-chart');
    const hours = Object.entries(hourCounts).sort((a, b) => parseInt(a[0]) - parseInt(b[0]));

    if (hours.length === 0) {
        container.innerHTML = '<p>No hour data</p>';
        return;
    }

    const maxCount = Math.max(...hours.map(h => h[1]));

    container.innerHTML = `
        <div class="chart-bar-container">
            ${hours.map(([hour, count]) => {
                const height = (count / maxCount) * 80;
                return `
                    <div class="chart-bar">
                        <div class="chart-bar-value">${count}</div>
                        <div class="chart-bar-fill" style="height: ${height}px"></div>
                        <div class="chart-bar-label">${hour}h</div>
                    </div>
                `;
            }).join('')}
        </div>
    `;
}

// === GITHUB ===
async function loadGitHub() {
    const data = await fetchAPI('github');
    if (!data) return;

    const container = document.getElementById('github-repos');
    let html = '';

    for (const [org, repos] of Object.entries(data)) {
        html += `<h3>${org}</h3><div class="list">`;
        for (const repo of repos) {
            html += `
                <div class="list-item small">
                    <div class="list-item-header">
                        <span class="list-item-title">${repo.name}</span>
                        ${repo.pushedAt ? `<span class="list-item-badge">pushed: ${repo.pushedAt}</span>` : ''}
                    </div>
                    <div class="list-item-meta"><a href="${repo.url}" target="_blank">${repo.fullName}</a></div>
                </div>
            `;
        }
        html += '</div>';
    }

    container.innerHTML = html;
}

// === CLI ===
async function loadCLI() {
    const data = await fetchAPI('cli');
    if (!data) return;

    document.getElementById('cli-version-main').textContent = data.version;
    document.getElementById('cli-install-method').textContent = data.installMethod;
    document.getElementById('cli-auto-updates').textContent = data.autoUpdates ? 'Enabled' : 'Disabled';
    document.getElementById('cli-startups').textContent = data.numStartups;

    // Update badge
    const badge = document.getElementById('cli-update-badge');
    if (data.hasUpdate && data.latestVersion) {
        badge.innerHTML = `<span class="update-available">Update: ${data.latestVersion}</span>`;
    } else {
        badge.innerHTML = `<span class="up-to-date">Up to date</span>`;
    }

    // Paths
    document.getElementById('cli-path-config').textContent = data.paths.config;
    document.getElementById('cli-path-dir').textContent = data.paths.dir;
    document.getElementById('cli-path-skills').textContent = data.paths.skills;
}

// === SKILLS ===
async function loadSkills() {
    const data = await fetchAPI('skills');
    if (!data) return;

    // Custom skills
    const customEl = document.getElementById('skills-custom');
    if (data.custom.length === 0) {
        customEl.innerHTML = `<div class="list-item"><span class="list-item-meta">No custom skills. Create in: ${data.skillsDir}</span></div>`;
    } else {
        customEl.innerHTML = data.custom.map(skill => `
            <div class="list-item" onclick="showSkillDetail('${skill.name.replace('/', '')}')">
                <div class="list-item-header">
                    <span class="list-item-title">${skill.name}</span>
                    <span class="list-item-badge">custom</span>
                </div>
                <div class="list-item-meta">${skill.description}</div>
            </div>
        `).join('');
    }

    // Built-in commands
    const builtinEl = document.getElementById('skills-builtin');
    builtinEl.innerHTML = data.builtin.map(cmd => `
        <div class="list-item small">
            <div class="list-item-header">
                <span class="list-item-title">${cmd.name}</span>
            </div>
            <div class="list-item-meta">${cmd.description}</div>
        </div>
    `).join('');
}

async function showSkillDetail(name) {
    const detail = await fetchAPI(`skills/${name}`);
    if (!detail || detail.error) return;

    document.getElementById('skill-detail-name').textContent = `/${detail.name}`;
    document.getElementById('skill-detail-content').textContent = detail.content;
    document.getElementById('skill-detail').classList.remove('hidden');
}

function closeSkillDetail() {
    document.getElementById('skill-detail').classList.add('hidden');
}

// === HELPERS ===
function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// Initial load
loadOverview();
