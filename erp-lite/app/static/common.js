const API_BASE = window.location.origin;

function getToken() { return sessionStorage.getItem("erp_token"); }
function getUsername() { return sessionStorage.getItem("erp_username"); }
function setSession(token, username) {
  sessionStorage.setItem("erp_token", token);
  sessionStorage.setItem("erp_username", username);
}
function clearSession() {
  sessionStorage.removeItem("erp_token");
  sessionStorage.removeItem("erp_username");
}

async function api(path, opts = {}) {
  const headers = Object.assign({ "Content-Type": "application/json" }, opts.headers || {});
  const token = getToken();
  if (token) headers["Authorization"] = "Bearer " + token;
  const res = await fetch(API_BASE + path, Object.assign({}, opts, { headers }));
  if (res.status === 401) {
    clearSession();
    throw new Error("登录已过期，请重新登录");
  }
  if (!res.ok) {
    let detail = "";
    try { detail = (await res.json()).detail || ""; } catch (e) { /* not json */ }
    throw new Error(detail || `${res.status} ${res.statusText}`);
  }
  if (res.status === 204) return null;
  return res.json();
}

async function login(username, password) {
  const body = new URLSearchParams({ username, password });
  const res = await fetch(API_BASE + "/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });
  if (!res.ok) throw new Error("用户名或密码错误 (" + res.status + ")");
  const data = await res.json();
  setSession(data.access_token, username);
  return data;
}

const NAV_PAGES = [
  { href: "/dashboard", label: "生产看板" },
  { href: "/entry", label: "员工录入" },
  { href: "/admin", label: "管理员导入" },
  { href: "/docs", label: "API 文档" },
];

function buildNav(active) {
  const nav = document.createElement("nav");
  nav.className = "top-nav";
  NAV_PAGES.forEach(p => {
    const a = document.createElement("a");
    a.href = p.href;
    a.textContent = p.label;
    if (p.href === active) a.className = "active";
    nav.appendChild(a);
  });
  return nav;
}

function renderAuthBarInto(bar, onChange) {
  bar.innerHTML = "";
  const token = getToken();
  if (token) {
    const span = document.createElement("span");
    span.className = "auth-status";
    span.textContent = "已登录: " + getUsername();
    const btn = document.createElement("button");
    btn.className = "secondary";
    btn.textContent = "退出登录";
    btn.onclick = () => {
      clearSession();
      renderAuthBarInto(bar, onChange);
      if (onChange) onChange(false);
    };
    bar.appendChild(span);
    bar.appendChild(btn);
  } else {
    const u = document.createElement("input");
    u.placeholder = "用户名"; u.autocomplete = "username"; u.value = "admin";
    const p = document.createElement("input");
    p.placeholder = "密码"; p.type = "password"; p.autocomplete = "current-password";
    const btn = document.createElement("button");
    btn.textContent = "登录";
    const err = document.createElement("span");
    err.className = "auth-error";
    const doLogin = async () => {
      err.textContent = "";
      try {
        await login(u.value.trim(), p.value);
        renderAuthBarInto(bar, onChange);
        if (onChange) onChange(true);
      } catch (e) {
        err.textContent = e.message;
      }
    };
    btn.onclick = doLogin;
    p.addEventListener("keydown", (e) => { if (e.key === "Enter") doLogin(); });
    bar.appendChild(u); bar.appendChild(p); bar.appendChild(btn); bar.appendChild(err);
  }
}

function buildAuthBar(onChange) {
  const bar = document.createElement("div");
  bar.className = "auth-bar";
  renderAuthBarInto(bar, onChange);
  return bar;
}

function showToast(msg, isError) {
  let toast = document.getElementById("__toast");
  if (!toast) {
    toast = document.createElement("div");
    toast.id = "__toast";
    toast.className = "toast";
    document.body.appendChild(toast);
  }
  toast.textContent = msg;
  toast.classList.toggle("error", !!isError);
  toast.classList.add("show");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => toast.classList.remove("show"), 3200);
}

function initPage(activePath, onReady) {
  const navHost = document.getElementById("navHost");
  const authHost = document.getElementById("authHost");
  if (navHost) navHost.appendChild(buildNav(activePath));
  if (authHost) authHost.appendChild(buildAuthBar((loggedIn) => { if (loggedIn) onReady(); }));
  if (getToken()) onReady();
}
