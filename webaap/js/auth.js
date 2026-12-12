const errEl = document.getElementById('auth-error');

function showError(msg) {
  errEl.textContent = msg || '';
}

document.querySelectorAll('.auth-tab').forEach(tab => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.auth-tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.auth-panel').forEach(p => p.classList.remove('active'));
    tab.classList.add('active');
    document.getElementById('tab-' + tab.dataset.tab).classList.add('active');
    showError('');
  });
});

async function api(path, body) {
  const r = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify(body),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.detail || data.message || 'Ошибка');
  return data;
}

function afterAuth(data) {
  if (data.token) localStorage.setItem('fav_token', data.token);
  window.location.href = '/';
}

document.getElementById('btn-login').onclick = async () => {
  showError('');
  try {
    const data = await api('/api/auth/login', {
      email: document.getElementById('email').value.trim(),
      password: document.getElementById('password').value,
    });
    afterAuth(data);
  } catch (e) { showError(e.message); }
};

document.getElementById('btn-register').onclick = async () => {
  showError('');
  try {
    const data = await api('/api/auth/register', {
      email: document.getElementById('email').value.trim(),
      password: document.getElementById('password').value,
      name: document.getElementById('email').value.trim().split('@')[0],
    });
    afterAuth(data);
  } catch (e) { showError(e.message); }
};

document.getElementById('btn-send-code').onclick = async () => {
  showError('');
  try {
    const phone = document.getElementById('phone').value.trim();
    const data = await api('/api/auth/phone/request', { phone });
    document.getElementById('phone-code-block').style.display = 'block';
    if (data.dev_code) {
      document.getElementById('dev-code-hint').textContent = 'Код (dev): ' + data.dev_code;
    }
  } catch (e) { showError(e.message); }
};

document.getElementById('btn-verify-code').onclick = async () => {
  showError('');
  try {
    const data = await api('/api/auth/phone/verify', {
      phone: document.getElementById('phone').value.trim(),
      code: document.getElementById('phone-code').value.trim(),
    });
    afterAuth(data);
  } catch (e) { showError(e.message); }
};

document.getElementById('btn-vk').onclick = async () => {
  showError('');
  try {
    const r = await fetch('/api/auth/vk/url', { credentials: 'include' });
    const data = await r.json();
    if (!r.ok) throw new Error(data.detail || 'VK не настроен');
    window.location.href = data.url;
  } catch (e) { showError(e.message); }
};

// Telegram Login Widget
(async () => {
  try {
    const r = await fetch('/api/auth/providers');
    const p = await r.json();
    if (p.telegram && p.telegram_bot) {
      const s = document.createElement('script');
      s.src = 'https://telegram.org/js/telegram-widget.js?22';
      s.async = true;
      s.setAttribute('data-telegram-login', p.telegram_bot);
      s.setAttribute('data-size', 'large');
      s.setAttribute('data-radius', '10');
      s.setAttribute('data-onauth', 'onTelegramAuth(user)');
      s.setAttribute('data-request-access', 'write');
      document.getElementById('telegram-login-slot').appendChild(s);
    }
  } catch {}
})();

window.onTelegramAuth = async function (user) {
  try {
    const data = await api('/api/auth/telegram', user);
    afterAuth(data);
  } catch (e) { showError(e.message); }
};

document.getElementById('btn-tg').onclick = () => {
  showError('Используйте виджет Telegram ниже или настройте TELEGRAM_BOT_USERNAME в .env');
};

// token from VK redirect
const params = new URLSearchParams(location.search);
if (params.get('auth')) {
  localStorage.setItem('fav_token', params.get('auth'));
  history.replaceState({}, '', '/');
  location.href = '/';
}
