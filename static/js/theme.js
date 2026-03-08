// 主题切换功能

let currentTheme = 'light';

async function loadTheme() {
    try {
        const response = await fetch('/api/user');
        const data = await response.json();
        currentTheme = data.theme || 'light';
        applyTheme(currentTheme);
    } catch (error) {
        console.error('Failed to load theme:', error);
        const saved = localStorage.getItem('theme');
        if (saved) {
            currentTheme = saved;
            applyTheme(currentTheme);
        }
    }
}

function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    currentTheme = theme;
    localStorage.setItem('theme', theme);
    
    const toggle = document.getElementById('themeToggle');
    if (toggle) {
        const icon = toggle.querySelector('.icon');
        if (icon) {
            icon.textContent = theme === 'dark' ? '☀️' : '🌙';
        }
    }
}

async function toggleTheme() {
    const newTheme = currentTheme === 'light' ? 'dark' : 'light';
    
    try {
        await fetch('/api/user/theme', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ theme: newTheme })
        });
    } catch (error) {
        console.error('Failed to save theme:', error);
    }
    
    applyTheme(newTheme);
}

document.addEventListener('DOMContentLoaded', function() {
    const toggle = document.getElementById('themeToggle');
    if (toggle) {
        toggle.addEventListener('click', toggleTheme);
    }
});
