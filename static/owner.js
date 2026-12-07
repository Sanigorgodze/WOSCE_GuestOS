// Read-only polling; keep the draft form and QR outside the refreshed region.
const live = document.querySelector('#owner-live');
const statusLabel = document.querySelector('#live-status');
let previous = live.innerHTML.trim();
let submitting = false;
document.addEventListener('submit', () => { submitting = true; });
async function refreshOwner() {
    try {
        if (submitting || live.contains(document.activeElement)) return;
        const response = await fetch('/owner/live', {cache: 'no-store'});
        if (!response.ok) throw new Error('Dashboard unavailable');
        const html = (await response.text()).trim();
        if (!submitting && !live.contains(document.activeElement) && html !== previous) {
            live.innerHTML = html;
            previous = html;
        }
        statusLabel.textContent = '● Live · ' + new Date().toLocaleTimeString();
    } catch (error) {
        statusLabel.textContent = 'Connection interrupted · retrying';
    } finally {
        if (!submitting) setTimeout(refreshOwner, 2000);
    }
}
setTimeout(refreshOwner, 2000);
