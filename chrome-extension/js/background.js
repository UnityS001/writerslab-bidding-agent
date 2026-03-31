// WritersLab Bidding Agent - Chrome Extension Background Service Worker

// Update icon badge with stats every 30 seconds
setInterval(updateBadge, 30000);

async function updateBadge() {
    try {
        const response = await fetch('http://localhost:8000/api/stats');
        const data = await response.json();
        
        // Show number of active accounts on the extension icon
        if (data.active_accounts > 0) {
            chrome.action.setBadgeText({ text: String(data.active_accounts) });
            chrome.action.setBadgeBackgroundColor({ color: '#667eea' });
        }
    } catch (error) {
        console.error('Error updating badge:', error);
    }
}

// Listen for messages from popup
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === 'getStats') {
        fetch('http://localhost:8000/api/stats')
            .then(r => r.json())
            .then(data => sendResponse(data))
            .catch(err => sendResponse({ error: err.message }));
        return true; // Will respond asynchronously
    }
});

// Update badge on extension install
chrome.runtime.onInstalled.addListener(() => {
    updateBadge();
});
