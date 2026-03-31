// WritersLab Bidding Agent - Chrome Extension Popup Script

document.addEventListener('DOMContentLoaded', () => {
    loadStats();
    loadAccounts();
    
    document.getElementById('refresh-btn').addEventListener('click', () => {
        loadStats();
        loadAccounts();
    });

    document.getElementById('dashboard-btn').addEventListener('click', () => {
        chrome.tabs.create({ url: 'http://localhost:8000/dashboard' });
    });

    document.getElementById('settings-btn').addEventListener('click', () => {
        chrome.tabs.create({ url: 'http://localhost:8000/settings' });
    });
});

async function loadStats() {
    try {
        const response = await fetch('http://localhost:8000/api/stats');
        const data = await response.json();

        document.getElementById('active-accounts').textContent = data.active_accounts || 0;
        document.getElementById('total-bids').textContent = data.total_bids || 0;
        document.getElementById('confirmed-orders').textContent = data.confirmed_orders || 0;
        document.getElementById('total-value').textContent = `$${(data.total_value || 0).toFixed(2)}`;

        const statusEl = document.getElementById('status');
        if (data.is_running) {
            statusEl.textContent = '🟢 Online';
            statusEl.classList.add('online');
        } else {
            statusEl.textContent = '🔴 Offline';
            statusEl.classList.add('offline');
        }

        document.getElementById('last-updated').textContent = new Date().toLocaleTimeString();
    } catch (error) {
        console.error('Error loading stats:', error);
        document.getElementById('status').textContent = '⚠️ Cannot connect to agent';
    }
}

async function loadAccounts() {
    try {
        const response = await fetch('http://localhost:8000/api/accounts');
        const accounts = await response.json();

        const list = document.getElementById('accounts-list');
        list.innerHTML = '';

        if (accounts.length === 0) {
            list.innerHTML = '<p>No accounts configured</p>';
            return;
        }

        accounts.forEach(acc => {
            const item = document.createElement('div');
            item.className = 'account-item';
            item.innerHTML = `
                <div class="email">${acc.email}</div>
                <span class="status-badge ${acc.is_active ? '' : 'inactive'}">
                    ${acc.is_active ? '✓ Active' : '✗ Inactive'}
                </span>
            `;
            list.appendChild(item);
        });
    } catch (error) {
        console.error('Error loading accounts:', error);
        document.getElementById('accounts-list').innerHTML = '<p>Error loading accounts</p>';
    }
}
