function urlBase64ToUint8Array(base64String) {
  const padding = '='.repeat((4 - base64String.length % 4) % 4);
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
  const rawData = atob(base64);
  return Uint8Array.from([...rawData].map(char => char.charCodeAt(0)));
}

// Notification permission is requested only after the user chooses to enable it.
(() => {
  const panel = document.querySelector('[data-notification-panel]');
  if (!panel) return;
  const message = panel.querySelector('[data-notification-message]');
  const button = panel.querySelector('[data-notification-enable]');
  const supported = 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window;

  const setState = (text, buttonText, disabled = false) => {
    if (message) message.textContent = text;
    if (button) { button.textContent = buttonText; button.disabled = disabled; }
  };

  if (!supported) {
    setState('This browser does not support web push notifications. Your tasks will continue to work normally.', 'Not supported', true);
    return;
  }
  if (Notification.permission === 'granted') {
    setState('Browser permission is already allowed. Finish connecting this browser to task reminders.', 'Finish setup', false);
  } else if (Notification.permission === 'denied') {
    setState('Notifications are blocked by your browser. To enable them, open this site’s permissions in your browser settings and allow notifications.', 'Blocked in browser', true);
  }

  button?.addEventListener('click', async () => {
    button.disabled = true;
    try {
      const permission = await Notification.requestPermission();
      if (permission === 'denied') {
        setState('Notifications are blocked. Change this site’s notification permission in your browser settings, then reload this page.', 'Blocked in browser', true);
        return;
      }
      if (permission !== 'granted') {
        setState('Permission was not granted. You can enable notifications later from your browser settings.', 'Try again later', false);
        return;
      }
      const registration = await navigator.serviceWorker.register('/static/service-worker.js');
      const keyResponse = await fetch('/api/push/public-key');
      if (!keyResponse.ok) {
        const detail = await keyResponse.json().catch(() => ({}));
        throw new Error(detail.error || 'Push notifications are not configured on the server.');
      }
      const { publicKey } = await keyResponse.json();
      const applicationServerKey = urlBase64ToUint8Array(publicKey);
      let subscription = await registration.pushManager.getSubscription();
      if (!subscription) {
        subscription = await registration.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey
        });
      }
      const saveResponse = await fetch('/api/push/subscribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(subscription)
      });
      if (!saveResponse.ok) throw new Error('Could not save this browser subscription.');
      setState('Notifications are enabled. You will receive reminders 30 minutes before, at the deadline, and once 15 minutes after if the task remains incomplete.', 'Notifications enabled', true);
    } catch (error) {
      console.error('Notification setup failed:', error);
      setState(error.message || 'We could not complete notification setup. Check HTTPS or localhost and your server VAPID configuration, then try again.', 'Try again', false);
    } finally {
      if (button && button.textContent === 'Try again later') button.disabled = false;
    }
  });
})();
