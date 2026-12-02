const BASE_PATH = window.location.pathname.startsWith('/nextcontribution') ? '/nextcontribution' : '';

const I18N = {
  tr: {
    appTitle: 'NextContribution',
    phaseBadge: 'NCT-A01 · PUANLAMADAN ÖNCE GÖRÜNÜRLÜK',
    subtitle: 'İnsan ve Yapay Zekâ Destekli Katkı Kayıt, Doğrulama ve Onay Merkezi',
    btnRefresh: 'Yenile',
    disclosureLabel: 'YÖNETİŞİM İLKESİ',
    disclosureBanner: 'Sayısal kişi puanlaması kapalıdır. Emek (girdi), katkı (çıktı) ve insan faydası (sonuç — NextResult) ayrı kaydedilir; yapay zekâ onay veremez, öz-onay ve öz-doğrulama yasaktır.',
    tabRegistry: 'Katkılar ve Onay Merkezi',
    tabQueue: 'Onay Kuyruğu',
    tabDeclare: 'Yeni Katkı Beyanı',
    tabGovernance: 'Yönetişim & Sözleşme',
    listTitle: 'Katkı Kayıtları',
    selectPrompt: 'İncelemek, doğrulamak veya onaylamak için soldan bir katkı kaydı seçin.',
    queueTitle: 'İnsan Onayı ve İnceleme Bekleyen Katkılar',
    queueHint: 'Onay bekleyen, düzeltme istenen veya itiraz açılmış kayıtlar burada toplanır. Bir kayda tıklayarak doğrudan onay panelini açabilirsiniz.',
    declareTitle: 'Yeni Katkı Beyanı Oluştur',
    declareHint: 'Kodsuz fikirler, çoklu commit çalışmaları, inceleme/test, tasarım veya İnsan-AI işbirliklerini puanlamadan görünür biçimde kaydedin.',
    govTitle: 'NextContribution NCT-A01 Yönetişim Sözleşmesi',
    signIn: 'NextID ile Giriş Yap',
    signOut: 'Çıkış Yap',
    navDashboard: 'Dashboard',
    portalHome: 'NextLife Portal',
    signInRequired: 'Katkı kayıtlarını görmek ve onay işlemleri yapmak için NextID ile giriş yapın.'
  },
  en: {
    appTitle: 'NextContribution',
    phaseBadge: 'NCT-A01 · VISIBILITY BEFORE SCORING',
    subtitle: 'Human & AI-Assisted Contribution Attribution, Verification and Approval Center',
    btnRefresh: 'Refresh',
    disclosureLabel: 'GOVERNANCE PRINCIPLE',
    disclosureBanner: 'Numerical person scoring is disabled. Effort (input), contribution (output), and human benefit (outcome — NextResult) are recorded separately; AI cannot approve and self-review/self-approval are prohibited.',
    tabRegistry: 'Contributions & Approvals',
    tabQueue: 'Approval Queue',
    tabDeclare: 'Declare Contribution',
    tabGovernance: 'Governance & Contract',
    listTitle: 'Contribution Records',
    selectPrompt: 'Select a contribution record on the left to inspect, verify, or approve.',
    queueTitle: 'Contributions Awaiting Human Approval & Review',
    queueHint: 'Pending approvals, correction requests, and open appeals appear here. Click any item to open its approval panel.',
    declareTitle: 'Declare a New Contribution',
    declareHint: 'Record commitless ideas, multi-commit code, reviews/tests, design, or human-AI collaboration with full visibility and zero scoring.',
    govTitle: 'NextContribution NCT-A01 Governance Contract',
    signIn: 'Sign in with NextID',
    signOut: 'Sign Out',
    navDashboard: 'Dashboard',
    portalHome: 'NextLife Portal',
    signInRequired: 'Sign in with NextID to view contributions and perform approval actions.'
  },
  de: {
    appTitle: 'NextContribution',
    phaseBadge: 'NCT-A01 · SICHTBARKEIT VOR BEWERTUNG',
    subtitle: 'Mensch- & KI-gestützte Beitragszuordnung, Prüfung und Freigabezentrale',
    btnRefresh: 'Aktualisieren',
    disclosureLabel: 'GOVERNANCE-PRINZIP',
    disclosureBanner: 'Numerische Personenbewertung ist deaktiviert. Aufwand, Beitrag und menschlicher Nutzen (NextResult) werden getrennt erfasst; KI darf nicht freigeben.',
    tabRegistry: 'Beiträge & Freigaben',
    tabQueue: 'Freigabe-Warteschlange',
    tabDeclare: 'Beitrag erfassen',
    tabGovernance: 'Governance & Vertrag',
    listTitle: 'Beitragsregister',
    selectPrompt: 'Wählen Sie links einen Beitrag aus, um ihn zu prüfen oder freizugeben.',
    queueTitle: 'Ausstehende menschliche Freigaben',
    queueHint: 'Ausstehende Freigaben, Korrekturanforderungen und Einsprüche.',
    declareTitle: 'Neuen Beitrag erfassen',
    declareHint: 'Ideen ohne Commit, Code, Reviews oder Mensch-KI-Zusammenarbeit transparent erfassen.',
    govTitle: 'NextContribution NCT-A01 Governance-Vertrag',
    signIn: 'Mit NextID anmelden',
    signOut: 'Abmelden',
    navDashboard: 'Dashboard',
    portalHome: 'NextLife Portal',
    signInRequired: 'Bitte melden Sie sich mit NextID an.'
  },
  ar: {
    appTitle: 'NextContribution',
    phaseBadge: 'NCT-A01 · الشفافية قبل التقييم',
    subtitle: 'مركز توثيق ومراجعة واعتماد المساهمات البشرية والمدعومة بالذكاء الاصطناعي',
    btnRefresh: 'تحديث',
    disclosureLabel: 'مبدأ الحوكمة',
    disclosureBanner: 'التقييم الرقمي للأفراد معطّل. يتم تسجيل الجهد والمساهمة والمنفعة البشرية (NextResult) بشكل منفصل؛ لا يمكن للذكاء الاصطناعي الاعتماد.',
    tabRegistry: 'المساهمات والاعتماد',
    tabQueue: 'قائمة الاعتماد',
    tabDeclare: 'تسجيل مساهمة جديدة',
    tabGovernance: 'الحوكمة والعقد',
    listTitle: 'سجلات المساهمات',
    selectPrompt: 'اختر مساهمة من القائمة لعرضها أو التحقق منها أو اعتمادها.',
    queueTitle: 'المساهمات بانتظار الاعتماد البشري',
    queueHint: 'تظهر هنا السجلات المعلقة وطلبات التصحيح والطعون المفتوحة.',
    declareTitle: 'تسجيل مساهمة جديدة',
    declareHint: 'وثّق الأفكار والمراجعات والتعاون بين الإنسان والذكاء الاصطناعي بشفافية.',
    govTitle: 'عقد حوكمة NextContribution NCT-A01',
    signIn: 'تسجيل الدخول عبر NextID',
    signOut: 'تسجيل الخروج',
    navDashboard: 'لوحة التحكم',
    portalHome: 'بوابة NextLife',
    signInRequired: 'يرجى تسجيل الدخول عبر NextID.'
  }
};

const state = {
  lang: localStorage.getItem('nct_lang') || localStorage.getItem('nd_lang') || 'tr',
  activeTab: 'registry',
  config: null,
  oidcMode: false,
  accessToken: sessionStorage.getItem('nct_access_token') || null,
  currentActor: null,
  modules: [],
  contributions: [],
  summary: null,
  status: null,
  selectedId: null
};

function t(key) {
  return (I18N[state.lang] && I18N[state.lang][key]) || I18N.tr[key] || key;
}

function apiUrl(subPath) {
  return `${BASE_PATH}${subPath}`;
}

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function formatTime(iso) {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleString(state.lang === 'tr' ? 'tr-TR' : state.lang);
  } catch {
    return iso;
  }
}

function hideToast() {
  const el = document.getElementById('feedback-toast');
  if (el) el.className = 'toast hidden';
}

function showToast(msg, isError = false) {
  const el = document.getElementById('feedback-toast');
  if (!el) return;
  el.textContent = msg;
  el.className = `toast ${isError ? 'toast-err' : 'toast-ok'}`;
}

function applyLanguage(lang) {
  const safe = I18N[lang] ? lang : 'tr';
  state.lang = safe;
  localStorage.setItem('nct_lang', safe);
  document.documentElement.lang = safe;
  document.documentElement.dir = safe === 'ar' ? 'rtl' : 'ltr';
  document.querySelectorAll('[data-i18n]').forEach((el) => {
    const k = el.getAttribute('data-i18n');
    if (t(k)) el.textContent = t(k);
  });
  document.querySelectorAll('.lang-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.lang === safe);
  });
  renderAuthControls();
  renderSidebarModules();
}

/* ==========================================================================
   NextID OIDC PKCE + Silent SSO
   ========================================================================== */

function base64Url(bytes) {
  let s = '';
  bytes.forEach((b) => { s += String.fromCharCode(b); });
  return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function parseJwtPayload(token) {
  try {
    const part = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
    return JSON.parse(atob(part));
  } catch {
    return null;
  }
}

function isTokenExpiredOrExpiring(token, skewSeconds = 30) {
  const payload = parseJwtPayload(token);
  if (!payload || typeof payload.exp !== 'number') return true;
  return payload.exp <= Math.floor(Date.now() / 1000) + skewSeconds;
}

function clearOidcTokens() {
  sessionStorage.removeItem('nct_access_token');
  sessionStorage.removeItem('nct_refresh_token');
  sessionStorage.removeItem('nct_id_token');
  state.accessToken = null;
  state.currentActor = null;
}

async function startOidcLogin({ silent = false } = {}) {
  const { url, realm, clientId } = state.config.auth;
  const verifier = base64Url(crypto.getRandomValues(new Uint8Array(32)));
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier));
  const challenge = base64Url(new Uint8Array(digest));
  const stateVal = base64Url(crypto.getRandomValues(new Uint8Array(16)));

  sessionStorage.setItem('nct_pkce_verifier', verifier);
  sessionStorage.setItem('nct_oidc_state', stateVal);
  if (silent) {
    sessionStorage.setItem('nct_oidc_silent', '1');
  } else {
    sessionStorage.removeItem('nct_oidc_silent');
    sessionStorage.removeItem('nct_signed_out');
    sessionStorage.removeItem('nct_silent_sso_checked');
  }

  const params = new URLSearchParams({
    client_id: clientId,
    redirect_uri: `${window.location.origin}${BASE_PATH}/auth/callback`,
    response_type: 'code',
    scope: 'openid profile email',
    state: stateVal,
    code_challenge: challenge,
    code_challenge_method: 'S256'
  });
  if (silent) params.set('prompt', 'none');
  window.location.href = `${url.replace(/\/+$/, '')}/realms/${realm}/protocol/openid-connect/auth?${params}`;
}

async function refreshAccessToken() {
  const refreshToken = sessionStorage.getItem('nct_refresh_token');
  if (!refreshToken || !state.config?.auth) return false;
  try {
    const { url, realm, clientId } = state.config.auth;
    const tokenUrl = `${url.replace(/\/+$/, '')}/realms/${realm}/protocol/openid-connect/token`;
    const resp = await fetch(tokenUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({
        grant_type: 'refresh_token',
        client_id: clientId,
        refresh_token: refreshToken
      })
    });
    const data = await resp.json();
    if (!resp.ok || !data.access_token) {
      clearOidcTokens();
      return false;
    }
    state.accessToken = data.access_token;
    sessionStorage.setItem('nct_access_token', data.access_token);
    if (data.refresh_token) sessionStorage.setItem('nct_refresh_token', data.refresh_token);
    if (data.id_token) sessionStorage.setItem('nct_id_token', data.id_token);
    sessionStorage.removeItem('nct_signed_out');
    sessionStorage.removeItem('nct_silent_sso_checked');
    return true;
  } catch {
    return false;
  }
}

async function handleOidcCallbackIfPresent() {
  if (!window.location.pathname.startsWith(`${BASE_PATH}/auth/callback`)) {
    return { handled: false, signedIn: false };
  }
  const params = new URLSearchParams(window.location.search);
  const error = params.get('error');
  const wasSilent = sessionStorage.getItem('nct_oidc_silent') === '1';
  sessionStorage.removeItem('nct_oidc_silent');

  if (error) {
    sessionStorage.removeItem('nct_pkce_verifier');
    sessionStorage.removeItem('nct_oidc_state');
    if (wasSilent && ['login_required', 'interaction_required', 'consent_required'].includes(error)) {
      sessionStorage.setItem('nct_silent_sso_checked', '1');
    } else {
      showToast(`OIDC giriş hatası: ${params.get('error_description') || error}`, true);
    }
    window.history.replaceState({}, '', `${BASE_PATH}/`);
    return { handled: true, signedIn: false };
  }

  const code = params.get('code');
  const returnedState = params.get('state');
  const expectedState = sessionStorage.getItem('nct_oidc_state');
  const verifier = sessionStorage.getItem('nct_pkce_verifier');

  if (!code || !verifier || returnedState !== expectedState) {
    sessionStorage.setItem('nct_silent_sso_checked', '1');
    window.history.replaceState({}, '', `${BASE_PATH}/`);
    return { handled: true, signedIn: false };
  }

  const { url, realm, clientId } = state.config.auth;
  const tokenUrl = `${url.replace(/\/+$/, '')}/realms/${realm}/protocol/openid-connect/token`;
  const resp = await fetch(tokenUrl, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      grant_type: 'authorization_code',
      client_id: clientId,
      code,
      redirect_uri: `${window.location.origin}${BASE_PATH}/auth/callback`,
      code_verifier: verifier
    })
  });
  const data = await resp.json();
  if (!resp.ok || !data.access_token) {
    showToast(`OIDC token değişimi başarısız: ${data.error_description || data.error || resp.status}`, true);
    sessionStorage.setItem('nct_silent_sso_checked', '1');
    window.history.replaceState({}, '', `${BASE_PATH}/`);
    return { handled: true, signedIn: false };
  }
  state.accessToken = data.access_token;
  sessionStorage.setItem('nct_access_token', data.access_token);
  if (data.refresh_token) sessionStorage.setItem('nct_refresh_token', data.refresh_token);
  if (data.id_token) sessionStorage.setItem('nct_id_token', data.id_token);
  sessionStorage.removeItem('nct_signed_out');
  sessionStorage.removeItem('nct_silent_sso_checked');
  window.history.replaceState({}, '', `${BASE_PATH}/`);
  return { handled: true, signedIn: true };
}

function signOutOidc() {
  const idToken = sessionStorage.getItem('nct_id_token');
  clearOidcTokens();
  sessionStorage.setItem('nct_signed_out', '1');
  sessionStorage.removeItem('nct_silent_sso_checked');
  sessionStorage.removeItem('nct_oidc_silent');
  const { url, realm } = state.config.auth;
  const params = new URLSearchParams({ post_logout_redirect_uri: `${window.location.origin}${BASE_PATH}/` });
  if (idToken) params.set('id_token_hint', idToken);
  window.location.href = `${url.replace(/\/+$/, '')}/realms/${realm}/protocol/openid-connect/logout?${params}`;
}

async function apiFetch(path, options = {}, retriedAfterRefresh = false) {
  if (state.oidcMode && state.accessToken && isTokenExpiredOrExpiring(state.accessToken)) {
    await refreshAccessToken();
  }
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (state.oidcMode && state.accessToken) {
    headers.Authorization = `Bearer ${state.accessToken}`;
  }
  const res = await fetch(apiUrl(path), { ...options, headers });
  const text = await res.text();
  let json = null;
  try { json = text ? JSON.parse(text) : null; } catch { json = { raw: text }; }
  if (!res.ok) {
    if (res.status === 401 && state.oidcMode) {
      if (!retriedAfterRefresh && await refreshAccessToken()) {
        return apiFetch(path, options, true);
      }
      clearOidcTokens();
      if (sessionStorage.getItem('nct_signed_out') !== '1' && sessionStorage.getItem('nct_silent_sso_checked') !== '1') {
        await startOidcLogin({ silent: true });
        return null;
      }
      renderAuthControls();
      throw new Error(t('signInRequired'));
    }
    throw new Error(json?.message || json?.error || text || `HTTP ${res.status}`);
  }
  return json;
}

/* ==========================================================================
   Shared NextLife Shell (Topbar Auth + Shared Sidebar)
   ========================================================================== */

function initialsOf(name) {
  return String(name || 'NL')
    .split(/[._\-\s@]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join('') || 'NL';
}

function renderAuthControls() {
  const box = document.getElementById('auth-controls');
  if (!box) return;
  box.innerHTML = '';
  if (state.oidcMode) {
    if (state.accessToken) {
      const payload = parseJwtPayload(state.accessToken);
      const displayName = payload?.name || payload?.preferred_username || payload?.sub || 'NextID User';
      const chip = document.createElement('div');
      chip.className = 'profile-chip';
      const avatar = document.createElement('span');
      avatar.className = 'avatar';
      avatar.setAttribute('aria-hidden', 'true');
      avatar.textContent = initialsOf(displayName);
      const nameEl = document.createElement('span');
      nameEl.className = 'profile-name';
      nameEl.textContent = displayName;
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'profile-logout';
      btn.textContent = t('signOut');
      btn.onclick = signOutOidc;
      chip.append(avatar, nameEl, btn);
      box.append(chip);
    } else {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn btn-primary';
      btn.textContent = t('signIn');
      btn.onclick = () => startOidcLogin({ silent: false });
      box.append(btn);
    }
  } else {
    const chip = document.createElement('div');
    chip.className = 'profile-chip';
    chip.innerHTML = `<span class="avatar">LP</span><span class="profile-name">Local Pilot</span>`;
    box.append(chip);
  }
}

async function loadNextLifeModules() {
  try {
    const res = await fetch('/api/modules', { cache: 'no-store' });
    if (res.ok) {
      const data = await res.json();
      state.modules = Array.isArray(data) ? data : (Array.isArray(data.modules) ? data.modules : []);
    }
  } catch {
    state.modules = [];
  }
  renderSidebarModules();
}

function renderSidebarModules() {
  const nav = document.getElementById('nextlife-modules');
  if (!nav) return;
  nav.innerHTML = '';

  const homeUrl = state.config?.portalHomeUrl || '/home';
  const sections = [
    {
      title: 'Kontrol Merkezi',
      items: [{ id: 'home', label: t('navDashboard'), url: homeUrl, icon: '⌂', description: t('portalHome') }]
    }
  ];

  const modules = state.modules.length
    ? state.modules
    : [
        { id: 'nextcontribution', label: 'NextContribution', url: `${BASE_PATH}/`, section: 'Analiz ve Sistem', icon: 'CT' },
        { id: 'nextdeveloper', label: 'NextDeveloper', url: '/nextdeveloper/', section: 'Analiz ve Sistem', icon: 'DV' }
      ];

  const grouped = new Map();
  const sectionOrder = [];
  modules.forEach((m) => {
    const sec = m.section || m.category || 'Analiz ve Sistem';
    if (!grouped.has(sec)) {
      grouped.set(sec, []);
      sectionOrder.push(sec);
    }
    grouped.get(sec).push({
      id: m.id,
      label: m.label || m.name || m.title || m.id,
      url: m.url || m.entryUrl || `/${m.id}`,
      icon: m.icon || m.shortCode || String(m.label || m.name || m.id || 'NL').replace(/^Next/i, '').slice(0, 2).toUpperCase(),
      description: m.description || m.label || m.name || m.id
    });
  });

  sectionOrder.forEach((title) => {
    sections.push({ title, items: grouped.get(title) });
  });

  sections.forEach((sec) => {
    const sectionEl = document.createElement('section');
    sectionEl.className = 'nav-section';
    const heading = document.createElement('h2');
    heading.textContent = sec.title;
    sectionEl.append(heading);

    sec.items.forEach((item) => {
      const a = document.createElement('a');
      if (item.id === 'nextcontribution') {
        a.className = 'active';
        a.setAttribute('aria-current', 'page');
      }
      a.href = item.url || '#';
      a.title = item.description || item.label;

      const iconEl = document.createElement('span');
      iconEl.className = 'nav-icon';
      iconEl.setAttribute('aria-hidden', 'true');
      iconEl.textContent = item.icon;

      const labelEl = document.createElement('span');
      labelEl.className = 'nav-label';
      labelEl.textContent = item.label;

      a.append(iconEl, labelEl);
      sectionEl.append(a);
    });
    nav.append(sectionEl);
  });
}

/* ==========================================================================
   Rendering Contributions, KPI Strip, Approval Queue & Governance
   ========================================================================== */

function approvalBadge(status) {
  switch (status) {
    case 'HUMAN_APPROVED':
      return '<span class="nct-pill approved">✓ HUMAN_APPROVED</span>';
    case 'CORRECTION_REQUESTED':
      return '<span class="nct-pill warning">✎ DÜZELTME İSTENDİ</span>';
    case 'REJECTED':
      return '<span class="nct-pill danger">✕ REDDEDİLDİ</span>';
    default:
      return '<span class="nct-pill pending">⏳ ONAY BEKLİYOR</span>';
  }
}

function verificationBadge(status) {
  switch (status) {
    case 'INDEPENDENTLY_VERIFIED':
      return '<span class="nct-pill approved">✓ BAĞIMSIZ DOĞRULANDI</span>';
    case 'CORRECTION_REQUESTED':
      return '<span class="nct-pill warning">✎ DÜZELTME</span>';
    case 'CONTESTED_APPEAL_OPEN':
      return '<span class="nct-pill danger">⚖ İTİRAZ AÇIK</span>';
    default:
      return '<span class="nct-pill pending">BEYAN EDİLDİ</span>';
  }
}

function renderSummaryStrip() {
  const strip = document.getElementById('summary-strip');
  if (!strip) return;
  const s = state.summary || {
    total: state.contributions.length,
    pendingApproval: 0,
    humanApproved: 0,
    independentlyVerified: 0,
    contestedAppeal: 0,
    aiAssisted: 0
  };
  strip.innerHTML = `
    <article class="metric-card"><span>Toplam Katkı</span><strong>${s.total}</strong></article>
    <article class="metric-card"><span>Onay Bekleyen</span><strong>${s.pendingApproval}</strong></article>
    <article class="metric-card"><span>İnsan Onaylı</span><strong>${s.humanApproved}</strong></article>
    <article class="metric-card"><span>Bağımsız Doğrulanan</span><strong>${s.independentlyVerified}</strong></article>
    <article class="metric-card"><span>İtiraz / Düzeltme</span><strong>${(s.contestedAppeal || 0) + (s.correctionRequested || 0)}</strong></article>
    <article class="metric-card"><span>AI Destekli / İnsan</span><strong>${s.aiAssisted} / ${s.humanOnly ?? (s.total - s.aiAssisted)}</strong></article>
  `;
}

function filteredContributions() {
  const q = (document.getElementById('filter-search')?.value || '').trim().toLowerCase();
  const appFilter = document.getElementById('filter-approval')?.value || 'ALL';
  const verFilter = document.getElementById('filter-verification')?.value || 'ALL';
  return state.contributions.filter((c) => {
    if (appFilter !== 'ALL' && c.approvalStatus !== appFilter) return false;
    if (verFilter !== 'ALL' && c.verificationStatus !== verFilter) return false;
    if (q) {
      const hay = [
        c.contributionId, c.projectId, c.taskId, c.title, c.uploaderActorId,
        ...(c.contributors || []).map((x) => `${x.actorId} ${x.role} ${x.workSegment}`)
      ].join(' ').toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function renderContributionList() {
  const listEl = document.getElementById('contribution-list');
  const countEl = document.getElementById('list-count');
  if (!listEl) return;

  if (state.oidcMode && !state.accessToken) {
    listEl.innerHTML = `<div class="empty-state">${escapeHtml(t('signInRequired'))}</div>`;
    if (countEl) countEl.textContent = '0';
    return;
  }

  const items = filteredContributions();
  if (countEl) countEl.textContent = String(items.length);

  if (!items.length) {
    listEl.innerHTML = `<div class="empty-state">Filtreye uyan katkı kaydı bulunamadı.</div>`;
    return;
  }

  listEl.innerHTML = '';
  items.forEach((c) => {
    const card = document.createElement('button');
    card.type = 'button';
    card.className = `task-item${c.contributionId === state.selectedId ? ' selected' : ''}`;
    card.innerHTML = `
      <div class="task-item-top">
        <strong>${escapeHtml(c.title)}</strong>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:6px;margin:6px 0;">
        ${approvalBadge(c.approvalStatus)}
        ${verificationBadge(c.verificationStatus)}
        ${c.aiAssisted ? '<span class="nct-pill ai">AI Destekli</span>' : ''}
      </div>
      <div class="task-meta">
        <code>${escapeHtml(c.projectId)}</code> · Yükleyen: <strong>${escapeHtml(c.uploaderActorId)}</strong> · ${escapeHtml(formatTime(c.recordedAt))}
      </div>
    `;
    card.onclick = () => {
      state.selectedId = c.contributionId;
      renderContributionList();
      renderDetail(c);
    };
    listEl.append(card);
  });
}

function isCurrentUserSelfFor(record) {
  const me = state.currentActor?.actorId;
  if (!me) return false;
  if (record.uploaderActorId === me) return true;
  return (record.contributors || []).some((c) => c.actorId === me);
}

function renderDetail(c) {
  const panel = document.getElementById('detail-panel');
  if (!panel) return;
  if (!c) {
    panel.innerHTML = `<div class="empty-state">${escapeHtml(t('selectPrompt'))}</div>`;
    return;
  }

  const isSelf = isCurrentUserSelfFor(c);
  const contributorsHtml = (c.contributors || []).map((seg) => `
    <div class="nct-timeline-item" style="border-left-color:${seg.actorType === 'HUMAN' ? '#087f86' : '#6d28d9'};">
      <strong>${escapeHtml(seg.actorId)}</strong>
      <span class="nct-pill ${seg.actorType === 'HUMAN' ? 'approved' : 'ai'}">${escapeHtml(seg.actorType)}</span>
      <code>${escapeHtml(seg.role)}</code>
      ${seg.aiProvider ? ` · Model: <code>${escapeHtml(seg.aiProvider)}${seg.aiModelVersion ? '/' + escapeHtml(seg.aiModelVersion) : ''}</code>` : ''}
      <div style="margin-top:4px;">${escapeHtml(seg.workSegment)}</div>
    </div>
  `).join('');

  const approvalsHtml = (c.approvals && c.approvals.length)
    ? c.approvals.map((a) => `
      <div class="nct-timeline-item ${a.decision === 'REJECT' ? 'rejected' : a.decision === 'REQUEST_CORRECTION' ? 'correction' : ''}">
        <strong>${escapeHtml(a.decision)}</strong> · ${escapeHtml(a.approverName || a.approverActorId)} (<code>${escapeHtml(a.approverActorId)}</code>)
        <span class="muted"> · ${escapeHtml(formatTime(a.decidedAt))}</span>
        <div style="margin-top:4px;">${escapeHtml(a.rationale)}</div>
      </div>
    `).join('')
    : '<p class="muted">Henüz insan onay kararı kaydedilmedi.</p>';

  const reviewsHtml = (c.reviews && c.reviews.length)
    ? c.reviews.map((r) => `
      <div class="nct-timeline-item ${r.outcome === 'CORRECTION_REQUESTED' ? 'correction' : ''}">
        <strong>${escapeHtml(r.outcome)}</strong> · İnceleyici: <code>${escapeHtml(r.reviewerActorId)}</code>
        <span class="muted"> · ${escapeHtml(formatTime(r.reviewedAt))}</span>
        <div style="margin-top:4px;">${escapeHtml(r.rationale)}</div>
      </div>
    `).join('')
    : '<p class="muted">Henüz bağımsız insan doğrulaması yapılmadı.</p>';

  const correctionsHtml = (c.corrections && c.corrections.length)
    ? c.corrections.map((cr) => `
      <div class="nct-timeline-item correction">
        <strong>${escapeHtml(cr.correctionType)}</strong> · Talep Eden: <code>${escapeHtml(cr.requesterActorId)}</code>
        <span class="muted"> · ${escapeHtml(formatTime(cr.recordedAt))}</span>
        <div style="margin-top:4px;">${escapeHtml(cr.description)}</div>
        ${cr.updatedHumanAiDivision ? `<div class="muted" style="margin-top:3px;">Güncellenen İnsan/AI İş Bölümü: ${escapeHtml(cr.updatedHumanAiDivision)}</div>` : ''}
      </div>
    `).join('')
    : '<p class="muted">Düzeltme veya itiraz kaydı yok.</p>';

  panel.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap;">
      <div>
        <h2 style="margin:0 0 6px 0;">${escapeHtml(c.title)}</h2>
        <div class="muted">
          ID: <code>${escapeHtml(c.contributionId)}</code> · Proje: <code>${escapeHtml(c.projectId)}</code>
          ${c.taskId ? ` · Görev: <code>${escapeHtml(c.taskId)}</code>` : ''}
          ${c.revisionId ? ` · Revizyon: <code>${escapeHtml(c.revisionId)}</code>` : ''}
        </div>
      </div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;">
        ${approvalBadge(c.approvalStatus)}
        ${verificationBadge(c.verificationStatus)}
        ${c.aiAssisted ? '<span class="nct-pill ai">AI Destekli</span>' : '<span class="nct-pill approved">İnsan Üretimi</span>'}
      </div>
    </div>

    <div class="nct-dim-grid">
      <div class="nct-dim-card">
        <h4>1. Emek Profili (Girdi)</h4>
        <div class="nct-kv"><strong>Süre:</strong> ${escapeHtml(c.effort?.declaredDurationNaturalUnit)}</div>
        <div class="nct-kv"><strong>Nitelik:</strong> ${escapeHtml(c.effort?.workNature)}</div>
        <div class="nct-kv"><strong>Zorluklar:</strong> ${escapeHtml(c.effort?.difficultyAndObstacles)}</div>
        <div class="nct-kv"><strong>Uzmanlık:</strong> ${escapeHtml(c.effort?.expertiseApplied)}</div>
        <div class="nct-kv"><strong>İnsan/AI Bölümü:</strong> ${escapeHtml(c.effort?.humanAiWorkDivision)}</div>
      </div>
      <div class="nct-dim-card">
        <h4>2. Katkı Profili (Çıktı)</h4>
        <div class="nct-kv"><strong>Tür:</strong> <code>${escapeHtml(c.contribution?.contributionType)}</code></div>
        <div class="nct-kv"><strong>Bağlam:</strong> ${escapeHtml(c.contribution?.problemSolvingContext)}</div>
        <div class="nct-kv"><strong>Doğrulanabilirlik:</strong> ${escapeHtml(c.contribution?.qualityAndVerifiabilityContext)}</div>
        <div class="nct-kv"><strong>Sürdürülebilirlik:</strong> ${escapeHtml(c.contribution?.maintainabilityAndSharingContext)}</div>
        <div class="nct-kv"><strong>Kanıtlar:</strong> ${escapeHtml((c.contribution?.evidenceRefs || []).join(', ') || '—')}</div>
      </div>
      <div class="nct-dim-card">
        <h4>3. İnsan Faydası (NextResult)</h4>
        <div class="nct-kv"><strong>Durum:</strong> <code>${escapeHtml(c.humanBenefit?.status)}</code></div>
        <div class="nct-kv"><strong>Etkilenenler:</strong> ${escapeHtml(c.humanBenefit?.affectedPeople)}</div>
        <div class="nct-kv"><strong>Beklenen Hedef:</strong> ${escapeHtml(c.humanBenefit?.expectedTarget)}</div>
        <div class="nct-kv"><strong>Gözlemlenen:</strong> ${escapeHtml(c.humanBenefit?.observedOutcome)}</div>
        <div class="nct-kv"><strong>Belirsizlik/Risk:</strong> ${escapeHtml(c.humanBenefit?.potentialHarmsAndUncertainty)}</div>
      </div>
    </div>

    <div class="nct-action-card">
      <h3>Katkıda Bulunanlar &amp; Yükleyici Ayrımı</h3>
      <div class="muted">Kaydı Yükleyen: <code>${escapeHtml(c.uploaderActorId)}</code> (${escapeHtml(c.uploaderActorType)}) · Kayıt: ${escapeHtml(formatTime(c.recordedAt))}</div>
      <div class="nct-timeline">${contributorsHtml}</div>
    </div>

    <div class="nct-action-card approval-highlight">
      <h3>İnsan Onay Süreci (Katkı Onay Kapısı)</h3>
      <p class="muted" style="margin:0 0 8px 0;">
        Yalnızca kimliği doğrulanmış <strong>bağımsız bir insan</strong> onay verebilir. Yapay zekâ ve öz-onay sistem tarafından engellenir.
      </p>
      <textarea id="approval-rationale" rows="2" style="width:100%;padding:9px;border:1px solid var(--nl-border);border-radius:10px;" placeholder="Onay, düzeltme talebi veya ret gerekçenizi yazın (zorunlu)..."></textarea>
      <div class="nct-btn-row">
        <button type="button" class="btn btn-primary" id="btn-approve" ${isSelf ? 'disabled' : ''}>✓ Onayla (HUMAN_APPROVED)</button>
        <button type="button" class="btn btn-ghost" id="btn-approve-correction" ${isSelf ? 'disabled' : ''}>✎ Düzeltme İste</button>
        <button type="button" class="btn btn-danger" id="btn-approve-reject" ${isSelf ? 'disabled' : ''}>✕ Reddet (REJECTED)</button>
      </div>
      ${isSelf ? `<div class="nct-self-note">⚠ Bu kaydın yükleyicisi veya katkı sahibi olduğunuz için (<code>${escapeHtml(state.currentActor?.actorId)}</code>) öz-onay ve öz-doğrulama kuralları gereği başka bir bağımsız insan onaylamalıdır.</div>` : ''}
      <div class="nct-timeline" style="margin-top:12px;">${approvalsHtml}</div>
    </div>

    <div class="nct-action-card">
      <h3>Bağımsız İnsan Doğrulaması (Independent Review)</h3>
      <textarea id="review-rationale" rows="2" style="width:100%;padding:9px;border:1px solid var(--nl-border);border-radius:10px;" placeholder="Bağımsız teknik/kanıt doğrulama notunuzu yazın..."></textarea>
      <div class="nct-btn-row">
        <button type="button" class="btn btn-primary" id="btn-verify" ${isSelf ? 'disabled' : ''}>✓ Bağımsız Doğrula (VERIFIED)</button>
        <button type="button" class="btn btn-ghost" id="btn-review-correction" ${isSelf ? 'disabled' : ''}>✎ İncelemede Düzeltme İste</button>
      </div>
      <div class="nct-timeline" style="margin-top:12px;">${reviewsHtml}</div>
    </div>

    <div class="nct-action-card">
      <h3>Düzeltme Talebi / İtiraz (Correction &amp; Appeal)</h3>
      <div class="nct-two-col" style="margin-bottom:8px;">
        <select id="corr-type" style="padding:9px;border:1px solid var(--nl-border);border-radius:10px;">
          <option value="CORRECTION">CORRECTION — Katkı / İş Bölümü Düzeltmesi</option>
          <option value="APPEAL">APPEAL — Resmi İtiraz (CONTESTED_APPEAL_OPEN)</option>
        </select>
        <input id="corr-division" style="padding:9px;border:1px solid var(--nl-border);border-radius:10px;" placeholder="Güncellenmiş İnsan/AI iş bölümü (isteğe bağlı)" />
      </div>
      <textarea id="corr-desc" rows="2" style="width:100%;padding:9px;border:1px solid var(--nl-border);border-radius:10px;" placeholder="Düzeltme veya itiraz açıklamasını yazın..."></textarea>
      <div class="nct-btn-row">
        <button type="button" class="btn btn-ghost" id="btn-submit-correction">Düzeltme / İtiraz Kaydet</button>
      </div>
      <div class="nct-timeline" style="margin-top:12px;">${correctionsHtml}</div>
    </div>
  `;

  document.getElementById('btn-approve')?.addEventListener('click', () => handleApproval(c.contributionId, 'APPROVE'));
  document.getElementById('btn-approve-correction')?.addEventListener('click', () => handleApproval(c.contributionId, 'REQUEST_CORRECTION'));
  document.getElementById('btn-approve-reject')?.addEventListener('click', () => handleApproval(c.contributionId, 'REJECT'));
  document.getElementById('btn-verify')?.addEventListener('click', () => handleReview(c.contributionId, 'VERIFIED'));
  document.getElementById('btn-review-correction')?.addEventListener('click', () => handleReview(c.contributionId, 'CORRECTION_REQUESTED'));
  document.getElementById('btn-submit-correction')?.addEventListener('click', () => handleCorrection(c.contributionId));
}

function renderQueue() {
  const el = document.getElementById('queue-list');
  if (!el) return;
  const pending = state.contributions.filter((c) =>
    c.approvalStatus === 'PENDING_APPROVAL'
    || c.approvalStatus === 'CORRECTION_REQUESTED'
    || c.verificationStatus === 'CONTESTED_APPEAL_OPEN'
  );
  if (!pending.length) {
    el.innerHTML = '<div class="empty-state">Onay veya inceleme bekleyen katkı kaydı bulunmuyor.</div>';
    return;
  }
  el.innerHTML = '';
  pending.forEach((c) => {
    const card = document.createElement('article');
    card.className = 'nct-queue-item';
    card.innerHTML = `
      <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;">
        ${approvalBadge(c.approvalStatus)}
        ${verificationBadge(c.verificationStatus)}
      </div>
      <strong>${escapeHtml(c.title)}</strong>
      <div class="muted">Proje: <code>${escapeHtml(c.projectId)}</code> · Yükleyen: <code>${escapeHtml(c.uploaderActorId)}</code></div>
      <div class="muted">${escapeHtml(formatTime(c.recordedAt))}</div>
      <div>
        <button type="button" class="btn btn-primary">İncele ve Onayla →</button>
      </div>
    `;
    card.querySelector('button').onclick = () => {
      state.selectedId = c.contributionId;
      switchTab('registry');
      renderContributionList();
      renderDetail(c);
    };
    el.append(card);
  });
}

function renderGovernance() {
  const el = document.getElementById('governance-cards');
  if (!el) return;
  const st = state.status || {};
  el.innerHTML = `
    <article class="nct-gov-card">
      <h4>Modül Durumu</h4>
      <div><code>${escapeHtml(st.module || 'nextcontribution')}</code> · <strong>${escapeHtml(st.status || 'UNKNOWN')}</strong></div>
      <div class="muted">Sözleşme Sürümü: <code>${escapeHtml(st.contractVersion || 'nct-v1-pilot')}</code></div>
    </article>
    <article class="nct-gov-card">
      <h4>Puanlamadan Önce Görünürlük</h4>
      <div>Sayısal Kişi Puanlaması: <strong>${st.scoringDisabled !== false ? 'KAPALI (Zorunlu)' : 'AÇIK'}</strong></div>
      <div class="muted">Blockchain / Tokenizasyon: <code>${String(Boolean(st.blockchainEnabled))}</code> (PostgreSQL off-chain kayıt)</div>
    </article>
    <article class="nct-gov-card">
      <h4>İnsan Onayı ve Görevler Ayrılığı</h4>
      <div>Onay Akışı: <strong>${st.approvalWorkflowEnabled !== false ? 'AKTİF' : 'PASİF'}</strong></div>
      <div class="muted">Yapay zekâ onay veremez (HTTP 403); yükleyici veya katkı sahibi kendi kaydını doğrulayamaz veya onaylayamaz.</div>
    </article>
    <article class="nct-gov-card">
      <h4>İnsan Faydası Sınırı (NextResult)</h4>
      <div><code>UNKNOWN ≠ 0</code></div>
      <div class="muted">Tamamlanan yazılım veya katkı, insan faydasının doğrulandığı anlamına gelmez; sonuç doğrulaması NextResult modülüne aittir.</div>
    </article>
  `;
}

/* ==========================================================================
   API Actions (Load, Approve, Review, Correct, Declare)
   ========================================================================== */

async function loadAllData() {
  try {
    state.status = await apiFetch('/api/v1/status');
    renderGovernance();
  } catch { /* status is public */ }

  if (state.oidcMode && !state.accessToken) {
    renderSummaryStrip();
    renderContributionList();
    return;
  }

  try {
    const [me, list, summary] = await Promise.all([
      apiFetch('/api/v1/me'),
      apiFetch('/api/v1/contributions'),
      apiFetch('/api/v1/contributions/summary')
    ]);
    if (!list) return;
    state.currentActor = me;
    state.contributions = Array.isArray(list) ? list : [];
    state.summary = summary;
    renderSummaryStrip();
    renderContributionList();
    renderQueue();

    const active = state.contributions.find((c) => c.contributionId === state.selectedId) || state.contributions[0] || null;
    if (active) {
      state.selectedId = active.contributionId;
      renderContributionList();
      renderDetail(active);
    } else {
      renderDetail(null);
    }
  } catch (err) {
    showToast(err.message, true);
  }
}

async function handleApproval(contributionId, decision) {
  const rationale = (document.getElementById('approval-rationale')?.value || '').trim();
  if (!rationale) {
    showToast('Onay, düzeltme veya ret kararı için gerekçe yazmanız zorunludur.', true);
    return;
  }
  try {
    const updated = await apiFetch(`/api/v1/contributions/${encodeURIComponent(contributionId)}/approvals`, {
      method: 'POST',
      body: JSON.stringify({
        approverActorId: state.currentActor?.actorId || 'local-pilot-approver',
        approverActorType: 'HUMAN',
        approverName: state.currentActor?.displayName || 'Human Approver',
        decision,
        rationale
      })
    });
    if (!updated) return;
    showToast(`İnsan onay kararı kaydedildi: ${updated.approvalStatus}`);
    await loadAllData();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function handleReview(contributionId, outcome) {
  const rationale = (document.getElementById('review-rationale')?.value || '').trim();
  if (!rationale) {
    showToast('Bağımsız doğrulama için gerekçe yazmanız zorunludur.', true);
    return;
  }
  try {
    const updated = await apiFetch(`/api/v1/contributions/${encodeURIComponent(contributionId)}/reviews`, {
      method: 'POST',
      body: JSON.stringify({
        reviewerActorId: state.currentActor?.actorId || 'local-pilot-reviewer',
        reviewerActorType: 'HUMAN',
        outcome,
        rationale
      })
    });
    if (!updated) return;
    showToast(`Bağımsız doğrulama kaydedildi: ${updated.verificationStatus}`);
    await loadAllData();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function handleCorrection(contributionId) {
  const correctionType = document.getElementById('corr-type')?.value || 'CORRECTION';
  const description = (document.getElementById('corr-desc')?.value || '').trim();
  const updatedHumanAiDivision = (document.getElementById('corr-division')?.value || '').trim();
  if (!description) {
    showToast('Düzeltme veya itiraz açıklaması zorunludur.', true);
    return;
  }
  try {
    const updated = await apiFetch(`/api/v1/contributions/${encodeURIComponent(contributionId)}/corrections`, {
      method: 'POST',
      body: JSON.stringify({
        requesterActorId: state.currentActor?.actorId || 'local-pilot-operator',
        correctionType,
        description,
        updatedHumanAiDivision: updatedHumanAiDivision || null
      })
    });
    if (!updated) return;
    showToast(`Kayıt güncellendi: ${updated.verificationStatus}`);
    await loadAllData();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function handleDeclareSubmit(ev) {
  ev.preventDefault();
  const aiAssisted = document.getElementById('decl-ai-assisted').checked;
  const contributorId = document.getElementById('decl-contributor-id').value.trim();
  const contributorRole = document.getElementById('decl-contributor-role').value.trim();
  const workSegment = document.getElementById('decl-work-segment').value.trim();
  const aiModel = document.getElementById('decl-ai-model').value.trim();
  const segments = [{
    actorId: contributorId,
    actorType: 'HUMAN',
    role: contributorRole,
    workSegment,
    humanAuthorshipDeclared: true
  }];
  if (aiAssisted) {
    segments.push({
      actorId: aiModel ? `ai-${aiModel.toLowerCase().replace(/[^a-z0-9]+/g, '-')}` : 'ai-assistant',
      actorType: 'AI_WORKLOAD',
      role: contributorRole,
      workSegment: 'AI-assisted drafting/analysis declared transparently',
      humanAuthorshipDeclared: false,
      aiProvider: aiModel || 'declared-ai',
      aiModelVersion: aiModel || 'unspecified'
    });
  }

  const payload = {
    eventId: `evt-ui-${Date.now()}-${Math.random().toString(16).slice(2, 8)}`,
    projectId: document.getElementById('decl-project-id').value.trim(),
    uploaderActorId: state.currentActor?.actorId || 'local-pilot-operator',
    uploaderActorType: 'HUMAN',
    title: document.getElementById('decl-title').value.trim(),
    contributors: segments,
    aiAssisted,
    effort: {
      declaredDurationNaturalUnit: document.getElementById('decl-duration').value.trim() || 'Bilinmiyor',
      workNature: document.getElementById('decl-type').value,
      difficultyAndObstacles: 'Beyan edildi',
      expertiseApplied: contributorRole,
      responsibilityAssumed: contributorId,
      humanAiWorkDivision: document.getElementById('decl-division').value.trim()
    },
    contribution: {
      contributionType: document.getElementById('decl-type').value,
      problemSolvingContext: document.getElementById('decl-problem').value.trim(),
      qualityAndVerifiabilityContext: 'Bağımsız insan incelemesine açık',
      maintainabilityAndSharingContext: 'NextContribution kaydı',
      groupedCommitRefs: [],
      evidenceRefs: []
    },
    humanBenefit: {
      status: 'EXPECTED',
      affectedPeople: 'Harran NextLife kullanıcıları',
      baseline: 'Mevcut süreç',
      expectedTarget: document.getElementById('decl-benefit').value.trim(),
      observedOutcome: 'UNKNOWN (NextResult ile ölçülecek)',
      potentialHarmsAndUncertainty: 'Canlı kullanımda NextResult ile doğrulanacaktır.'
    }
  };

  try {
    const created = await apiFetch('/api/v1/contributions', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
    if (!created) return;
    state.selectedId = created.contributionId;
    document.getElementById('decl-title').value = '';
    document.getElementById('decl-work-segment').value = '';
    showToast(`Katkı beyanı kaydedildi: ${created.contributionId} (Onay Bekliyor)`);
    switchTab('registry');
    await loadAllData();
  } catch (err) {
    showToast(err.message, true);
  }
}

function switchTab(tab) {
  state.activeTab = tab;
  hideToast();
  document.querySelectorAll('.tab-btn').forEach((btn) => {
    const active = btn.dataset.tab === tab;
    btn.classList.toggle('active', active);
    btn.setAttribute('aria-selected', String(active));
  });
  ['registry', 'queue', 'declare', 'governance'].forEach((id) => {
    document.getElementById(`tab-${id}`)?.classList.toggle('hidden', id !== tab);
  });
  if (tab === 'queue') renderQueue();
  if (tab === 'governance') renderGovernance();
}

function initSidebarToggle() {
  const toggle = document.getElementById('sidebar-toggle');
  const sidebar = document.getElementById('nl-sidebar');
  const backdrop = document.getElementById('sidebar-backdrop');
  if (!toggle || !sidebar) return;
  const setOpen = (open) => {
    sidebar.classList.toggle('open', open);
    backdrop?.classList.toggle('hidden', !open);
    toggle.setAttribute('aria-pressed', String(open));
  };
  toggle.onclick = () => setOpen(!sidebar.classList.contains('open'));
  backdrop?.addEventListener('click', () => setOpen(false));
}

async function bootstrap() {
  initSidebarToggle();
  const logo = document.getElementById('brand-logo');
  logo?.addEventListener('error', () => {
    logo.classList.add('hidden');
    document.getElementById('brand-fallback')?.classList.remove('hidden');
  });

  document.querySelectorAll('.lang-btn').forEach((btn) => {
    btn.onclick = () => applyLanguage(btn.dataset.lang);
  });
  document.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.onclick = () => switchTab(btn.dataset.tab);
  });
  document.getElementById('hero-refresh')?.addEventListener('click', () => loadAllData());
  document.getElementById('refresh-queue')?.addEventListener('click', () => loadAllData());
  document.getElementById('filter-search')?.addEventListener('input', () => renderContributionList());
  document.getElementById('filter-approval')?.addEventListener('change', () => renderContributionList());
  document.getElementById('filter-verification')?.addEventListener('change', () => renderContributionList());
  document.getElementById('declare-form')?.addEventListener('submit', handleDeclareSubmit);

  try {
    const cfgRes = await fetch(`${BASE_PATH}/assets/runtime-config.json`, { cache: 'no-store' });
    if (cfgRes.ok) {
      state.config = await cfgRes.json();
      state.oidcMode = Boolean(state.config?.auth?.enabled);
      if (state.config?.portalHomeUrl) {
        const homeLink = document.getElementById('portal-home-link');
        if (homeLink) homeLink.href = state.config.portalHomeUrl;
      }
    }
  } catch {
    state.oidcMode = false;
  }

  applyLanguage(state.lang);

  if (state.oidcMode) {
    const cb = await handleOidcCallbackIfPresent();
    if (!cb.signedIn && !state.accessToken) {
      const refreshed = await refreshAccessToken();
      if (!refreshed && sessionStorage.getItem('nct_signed_out') !== '1' && sessionStorage.getItem('nct_silent_sso_checked') !== '1') {
        await startOidcLogin({ silent: true });
        return;
      }
    }
  }

  renderAuthControls();
  await Promise.all([loadNextLifeModules(), loadAllData()]);
}

bootstrap();
