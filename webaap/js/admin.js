const tokenKey = 'fav_token';
let me = null;

async function api(path, opts = {}) {
  const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
  const t = localStorage.getItem(tokenKey);
  if (t) headers.Authorization = 'Bearer ' + t;
  const r = await fetch(path, { ...opts, headers, credentials: 'include' });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.detail || 'Ошибка ' + r.status);
  return data;
}

async function checkMe() {
  try {
    const data = await api('/api/auth/me');
    me = data.user;
    if (me && me.is_admin) {
      document.getElementById('admin-gate').style.display = 'none';
      document.getElementById('admin-content').style.display = 'block';
      loadSection('stats');
    }
  } catch {}
}

document.getElementById('adm-login').onclick = async () => {
  const err = document.getElementById('adm-err');
  err.textContent = '';
  try {
    const data = await api('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({
        email: document.getElementById('adm-email').value.trim(),
        password: document.getElementById('adm-pass').value,
      }),
    });
    // fix: api helper needs method for login
  } catch (e) {
    // try proper login
  }
  try {
    const r = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({
        email: document.getElementById('adm-email').value.trim(),
        password: document.getElementById('adm-pass').value,
      }),
    });
    const data = await r.json();
    if (!r.ok) throw new Error(data.detail || 'Ошибка входа');
    if (!data.user?.is_admin) throw new Error('Нет прав администратора');
    localStorage.setItem(tokenKey, data.token);
    me = data.user;
    document.getElementById('admin-gate').style.display = 'none';
    document.getElementById('admin-content').style.display = 'block';
    loadSection('stats');
  } catch (e) {
    document.getElementById('adm-err').textContent = e.message;
  }
};

document.getElementById('btn-logout').onclick = async () => {
  await fetch('/api/auth/logout', { method: 'POST', credentials: 'include' });
  localStorage.removeItem(tokenKey);
  location.reload();
};

document.querySelectorAll('.admin-nav[data-sec]').forEach(btn => {
  btn.onclick = () => {
    document.querySelectorAll('.admin-nav').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    loadSection(btn.dataset.sec);
  };
});

async function loadSection(sec) {
  const title = { stats: 'Обзор', users: 'Пользователи', clubs: 'Клубы', players: 'Игроки' }[sec] || sec;
  document.getElementById('sec-title').textContent = title;
  const body = document.getElementById('sec-body');
  body.innerHTML = 'Загрузка…';
  try {
    if (sec === 'stats') {
      const s = await api('/api/admin/stats');
      body.innerHTML = `<div class="stat-row">
        <div class="stat-pill"><b>${s.users}</b><span>Пользователи</span></div>
        <div class="stat-pill"><b>${s.clubs}</b><span>Клубы</span></div>
        <div class="stat-pill"><b>${s.players}</b><span>Игроки</span></div>
      </div>`;
    } else if (sec === 'users') {
      const users = await api('/api/admin/users');
      body.innerHTML = `<table class="admin-table"><thead><tr>
        <th>ID</th><th>Имя</th><th>Email</th><th>Телефон</th><th>Admin</th><th>Active</th><th></th>
      </tr></thead><tbody>
        ${users.map(u => `<tr>
          <td>${u.id}</td><td>${u.display_name || ''}</td><td>${u.email || ''}</td><td>${u.phone || ''}</td>
          <td>${u.is_admin ? '✓' : ''}</td><td>${u.is_active ? '✓' : '✗'}</td>
          <td>
            <button class="btn btn-outline btn-sm" onclick="toggleAdmin(${u.id}, ${!u.is_admin})">Admin</button>
            <button class="btn btn-outline btn-sm" onclick="toggleActive(${u.id}, ${!u.is_active})">Active</button>
          </td>
        </tr>`).join('')}
      </tbody></table>`;
    } else if (sec === 'clubs') {
      const clubs = await api('/api/admin/clubs');
      body.innerHTML = `<table class="admin-table"><thead><tr>
        <th>ID</th><th>Название</th><th>Owner</th><th>Баланс</th><th>Див</th><th>Сезон</th><th></th>
      </tr></thead><tbody>
        ${clubs.map(c => `<tr>
          <td>${c.id}</td>
          <td><input id="cn${c.id}" value="${c.name}" style="width:140px"/></td>
          <td>${c.owner_id}</td>
          <td><input id="cb${c.id}" type="number" value="${c.balance}" style="width:110px"/></td>
          <td><input id="cd${c.id}" type="number" value="${c.division}" style="width:50px"/></td>
          <td><input id="cs${c.id}" type="number" value="${c.season}" style="width:50px"/></td>
          <td><button class="btn btn-primary btn-sm" onclick="saveClub(${c.id})">Сохранить</button></td>
        </tr>`).join('')}
      </tbody></table>`;
    } else if (sec === 'players') {
      const players = await api('/api/admin/players');
      body.innerHTML = `<table class="admin-table"><thead><tr>
        <th>ID</th><th>Клуб</th><th>Имя</th><th>Поз</th><th>OVR</th><th>Возраст</th><th></th>
      </tr></thead><tbody>
        ${players.map(p => `<tr>
          <td>${p.id}</td><td>${p.club_id}</td>
          <td><input id="pn${p.id}" value="${p.name}" style="width:140px"/></td>
          <td><input id="pp${p.id}" value="${p.position}" style="width:50px"/></td>
          <td><input id="pr${p.id}" type="number" value="${p.rating}" style="width:50px"/></td>
          <td><input id="pa${p.id}" type="number" value="${p.age}" style="width:50px"/></td>
          <td><button class="btn btn-primary btn-sm" onclick="savePlayer(${p.id})">OK</button></td>
        </tr>`).join('')}
      </tbody></table>`;
    }
  } catch (e) {
    body.innerHTML = `<p class="auth-error">${e.message}</p>`;
  }
}

window.toggleAdmin = async (id, val) => {
  await api('/api/admin/users/' + id, { method: 'PATCH', body: JSON.stringify({ is_admin: val }) });
  loadSection('users');
};
window.toggleActive = async (id, val) => {
  await api('/api/admin/users/' + id, { method: 'PATCH', body: JSON.stringify({ is_active: val }) });
  loadSection('users');
};
window.saveClub = async (id) => {
  await api('/api/admin/clubs/' + id, {
    method: 'PATCH',
    body: JSON.stringify({
      name: document.getElementById('cn' + id).value,
      balance: +document.getElementById('cb' + id).value,
      division: +document.getElementById('cd' + id).value,
      season: +document.getElementById('cs' + id).value,
    }),
  });
  loadSection('clubs');
};
window.savePlayer = async (id) => {
  await api('/api/admin/players/' + id, {
    method: 'PATCH',
    body: JSON.stringify({
      name: document.getElementById('pn' + id).value,
      position: document.getElementById('pp' + id).value,
      rating: +document.getElementById('pr' + id).value,
      age: +document.getElementById('pa' + id).value,
    }),
  });
  loadSection('players');
};

checkMe();
