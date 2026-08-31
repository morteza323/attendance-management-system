/**
 * AMS Web v6 – closer feature parity with desktop
 * IndexedDB: users(local), classes, students, records, settings
 */
const DB_NAME = "AMS_Web_v6";
const DB_VER = 3;
let db = null;
let lang = localStorage.getItem("ams_lang") || "en";
let currentUser = JSON.parse(localStorage.getItem("ams_user") || "null");

const i18n = {
  en: {
    title: "Attendance Management System", subtitle: "Web v6 · Offline",
    login: "Login", register: "Register", guest: "Guest (view only)",
    username: "Username", password: "Password", fullName: "Full name",
    home: "Home", manage: "Manage Students", classes: "Classes",
    history: "History", settings: "Settings", start: "Start Attendance",
    modeManual: "Manual Entry", saveStudents: "Save", loadStudents: "Load",
    clearStudents: "Clear", present: "Present", absent: "Absent", late: "Late",
    excused: "Excused", next: "Next", prev: "Previous", skip: "Skip",
    finish: "Finish", progress: "Progress", name: "Name / ID", date: "Date",
    status: "Status", submit: "Submit", exportCsv: "CSV", exportHtml: "HTML",
    clearHistory: "Clear History", noStudents: "No students in this class.",
    sessionDone: "Session saved.", saved: "Saved", language: "Language",
    back: "Back", total: "Total", search: "Search...", studentId: "ID",
    studentName: "Name", addClass: "Add Class", className: "Class name",
    selectClass: "Select class", logout: "Logout", role: "Role",
    studentsPlaceholder: "One per line: StudentID, Name",
    guestNotice: "Guest: view-only. Codes and names are partially hidden.",
  },
  fa: {
    title: "سیستم مدیریت حضور و غیاب", subtitle: "وب نسخه ۶ · آفلاین",
    login: "ورود", register: "ثبت‌نام", guest: "مهمان (فقط مشاهده)",
    username: "نام کاربری", password: "رمز", fullName: "نام کامل",
    home: "خانه", manage: "مدیریت دانشجویان", classes: "کلاس‌ها",
    history: "تاریخچه", settings: "تنظیمات", start: "شروع حضور و غیاب",
    modeManual: "ورود دستی", saveStudents: "ذخیره", loadStudents: "بارگذاری",
    clearStudents: "پاک کردن", present: "حاضر", absent: "غایب", late: "تأخیر",
    excused: "موجه", next: "بعدی", prev: "قبلی", skip: "رد",
    finish: "پایان", progress: "پیشرفت", name: "نام / شماره", date: "تاریخ",
    status: "وضعیت", submit: "ثبت", exportCsv: "CSV", exportHtml: "HTML",
    clearHistory: "پاک کردن تاریخچه", noStudents: "دانشجویی در این کلاس نیست.",
    sessionDone: "جلسه ذخیره شد.", saved: "ذخیره شد", language: "زبان",
    back: "بازگشت", total: "جمع", search: "جستجو...", studentId: "شماره",
    studentName: "نام", addClass: "افزودن کلاس", className: "نام کلاس",
    selectClass: "انتخاب کلاس", logout: "خروج", role: "نقش",
    studentsPlaceholder: "هر خط: شماره، نام",
    guestNotice: "مهمان: فقط مشاهده. کد و نام تا حدی مخفی است.",
  },
};

function t(k) { return (i18n[lang] || i18n.en)[k] || k; }
function toast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg; el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), 2200);
}
function show(id) {
  ["auth","home","manage","classes","session","manual","history","settings"].forEach((p) => {
    const el = document.getElementById("panel-" + p);
    if (el) el.classList.toggle("hidden", p !== id);
  });
}
function esc(s) {
  return String(s || "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}
function censorId(s) {
  s = String(s || "");
  return s.length <= 2 ? "**" : s[0] + "***" + s.slice(-1);
}
function censorName(n) {
  return String(n || "").split(/\s+/).map((p) => p ? p.slice(0, 2) + "***" : "").join(" ");
}

function openDB() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VER);
    req.onupgradeneeded = (e) => {
      const d = e.target.result;
      if (!d.objectStoreNames.contains("users")) d.createObjectStore("users", { keyPath: "username" });
      if (!d.objectStoreNames.contains("classes")) d.createObjectStore("classes", { keyPath: "id", autoIncrement: true });
      if (!d.objectStoreNames.contains("students")) d.createObjectStore("students", { keyPath: "id", autoIncrement: true });
      if (!d.objectStoreNames.contains("records")) d.createObjectStore("records", { keyPath: "id", autoIncrement: true });
      if (!d.objectStoreNames.contains("teacher_classes")) d.createObjectStore("teacher_classes", { keyPath: "id", autoIncrement: true });
    };
    req.onsuccess = () => { db = req.result; resolve(db); };
    req.onerror = () => reject(req.error);
  });
}
function txDone(tx) { return new Promise((res, rej) => { tx.oncomplete = () => res(); tx.onerror = () => rej(tx.error); }); }
function getAll(store) {
  return new Promise((res, rej) => {
    const r = db.transaction(store, "readonly").objectStore(store).getAll();
    r.onsuccess = () => res(r.result || []); r.onerror = () => rej(r.error);
  });
}
function put(store, obj) {
  return new Promise((res, rej) => {
    const tx = db.transaction(store, "readwrite");
    const r = tx.objectStore(store).put(obj);
    r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
  });
}
function add(store, obj) {
  return new Promise((res, rej) => {
    const r = db.transaction(store, "readwrite").objectStore(store).add(obj);
    r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
  });
}
function clearStore(store) {
  return new Promise((res, rej) => {
    const tx = db.transaction(store, "readwrite"); tx.objectStore(store).clear();
    tx.oncomplete = () => res(); tx.onerror = () => rej(tx.error);
  });
}
function del(store, key) {
  return new Promise((res, rej) => {
    const tx = db.transaction(store, "readwrite"); tx.objectStore(store).delete(key);
    tx.oncomplete = () => res(); tx.onerror = () => rej(tx.error);
  });
}

async function ensureAdmin() {
  const users = await getAll("users");
  if (!users.length) {
    await put("users", { username: "admin", password: "admin123", fullName: "Admin", role: "admin" });
  }
}

function isGuest() { return !currentUser || currentUser.role === "guest"; }
function isAdmin() { return currentUser && currentUser.role === "admin"; }

async function myClassIds() {
  if (!currentUser || currentUser.role === "admin" || currentUser.role === "head") return null;
  if (currentUser.role === "guest") return [];
  const rows = await getAll("teacher_classes");
  return rows.filter((r) => r.username === currentUser.username).map((r) => r.classId);
}

async function login() {
  const u = document.getElementById("auth-user").value.trim();
  const p = document.getElementById("auth-pass").value;
  const users = await getAll("users");
  const found = users.find((x) => x.username === u.toLowerCase() && x.password === p);
  if (found) {
    currentUser = { username: found.username, fullName: found.fullName, role: found.role };
    localStorage.setItem("ams_user", JSON.stringify(currentUser));
    enterApp();
    return;
  }
  // Student: name + student code
  const students = await getAll("students");
  const stu = students.find((s) => s.studentId === p && (s.name || "").toLowerCase() === u.toLowerCase());
  if (stu) {
    currentUser = { username: "student:" + stu.studentId, fullName: stu.name, role: "student", studentId: stu.studentId };
    localStorage.setItem("ams_user", JSON.stringify(currentUser));
    enterApp();
    return;
  }
  toast("Login failed");
}
async function register() {
  const u = document.getElementById("auth-user").value.trim().toLowerCase();
  const p = document.getElementById("auth-pass").value;
  const n = document.getElementById("auth-name").value.trim() || u;
  if (!u || !p) { toast("Required"); return; }
  try {
    await add("users", { username: u, password: p, fullName: n, role: "professor" });
    toast(t("saved"));
  } catch { toast("Username taken"); }
}
function guestEnter() {
  currentUser = { username: "guest", fullName: "Guest", role: "guest" };
  localStorage.setItem("ams_user", JSON.stringify(currentUser));
  enterApp();
}
function logout() {
  currentUser = null;
  localStorage.removeItem("ams_user");
  show("auth");
}

function enterApp() {
  applyLang();
  document.getElementById("whoami").textContent = currentUser
    ? `${currentUser.fullName} (${currentUser.role})` : "";
  show("home");
  refreshClassSelects();
}

async function refreshClassSelects() {
  const classes = await getAll("classes");
  const allowed = await myClassIds();
  const filtered = allowed === null ? classes : classes.filter((c) => allowed.includes(c.id));
  const fills = ["class-select", "att-class-select", "stu-class-select"];
  fills.forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.innerHTML = filtered.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("");
  });
  renderClassesList();
}

async function addClass() {
  if (isGuest()) return;
  const name = document.getElementById("new-class-name").value.trim();
  if (!name) return;
  await add("classes", { name, code: String(Math.floor(10000 + Math.random() * 90000)) });
  document.getElementById("new-class-name").value = "";
  toast(t("saved"));
  refreshClassSelects();
}

async function renderClassesList() {
  const el = document.getElementById("classes-list");
  if (!el) return;
  const classes = await getAll("classes");
  const students = await getAll("students");
  const allowed = await myClassIds();
  el.innerHTML = "";
  classes.forEach((c) => {
    if (allowed !== null && !allowed.includes(c.id)) return;
    const count = students.filter((s) => s.classId === c.id).length;
    const div = document.createElement("div");
    div.className = "card";
    div.style.marginBottom = "0.5rem";
    div.innerHTML = `<strong>${esc(c.name)}</strong> · ${c.code || ""} · ${t("total")}: ${count}`;
    el.appendChild(div);
  });
}

async function saveStudentsFromText() {
  if (isGuest()) return;
  const classId = parseInt(document.getElementById("stu-class-select").value, 10);
  if (!classId) { toast(t("selectClass")); return; }
  const text = document.getElementById("students-text").value;
  const lines = text.split("\n").map((l) => l.trim()).filter(Boolean);
  let n = 0;
  for (const line of lines) {
    const parts = line.replace("\t", ",").split(",").map((x) => x.trim());
    if (parts.length < 2) continue;
    const studentId = parts[0] || String(Math.floor(10000 + Math.random() * 90000));
    const name = parts[1];
    await add("students", { studentId, name, classId });
    n++;
  }
  toast(t("saved") + " (" + n + ")");
}

async function loadStudentsForClass() {
  const classId = parseInt(document.getElementById("stu-class-select").value, 10);
  const students = await getAll("students");
  const rows = students.filter((s) => s.classId === classId);
  const guest = isGuest();
  document.getElementById("students-text").value = rows
    .map((s) => guest ? `${censorId(s.studentId)}, ${censorName(s.name)}` : `${s.studentId}, ${s.name}`)
    .join("\n");
  if (guest) document.getElementById("students-text").setAttribute("readonly", "readonly");
  else document.getElementById("students-text").removeAttribute("readonly");
}

let sessionList = [], sessionIndex = 0, sessionClassId = null;

async function startSession() {
  if (isGuest()) { toast(t("guestNotice")); return; }
  const classId = parseInt(document.getElementById("att-class-select").value, 10);
  const allowed = await myClassIds();
  if (allowed !== null && !allowed.includes(classId)) { toast("Not assigned"); return; }
  const students = await getAll("students");
  sessionList = students.filter((s) => s.classId === classId);
  if (!sessionList.length) { toast(t("noStudents")); return; }
  sessionIndex = 0; sessionClassId = classId;
  show("session");
  renderSessionStudent();
}
function renderSessionStudent() {
  if (sessionIndex >= sessionList.length) { finishSession(); return; }
  const s = sessionList[sessionIndex];
  document.getElementById("session-progress").textContent = `${t("progress")}: ${sessionIndex + 1} / ${sessionList.length}`;
  document.getElementById("session-student").textContent = `${s.name}\n${s.studentId || ""}`;
}
async function markSession(status) {
  const s = sessionList[sessionIndex];
  await add("records", {
    studentId: s.studentId, name: s.name, status, classId: sessionClassId,
    date: new Date().toISOString().slice(0, 10), by: currentUser.username,
    createdAt: new Date().toISOString(),
  });
  sessionIndex++;
  if (sessionIndex >= sessionList.length) finishSession();
  else renderSessionStudent();
}
function navSession(d) {
  sessionIndex = Math.max(0, Math.min(sessionList.length - 1, sessionIndex + d));
  renderSessionStudent();
}
async function finishSession() {
  toast(t("sessionDone")); show("home"); await renderHistory();
}

async function submitManual(e) {
  e.preventDefault();
  if (isGuest()) return;
  const name = document.getElementById("manual-name").value.trim();
  const date = document.getElementById("manual-date").value;
  const status = document.getElementById("manual-status").value;
  if (!name || !date) return;
  await add("records", { studentId: "", name, status, date, by: currentUser.username, createdAt: new Date().toISOString() });
  document.getElementById("manual-name").value = "";
  toast(t("saved"));
  renderHistory();
}

async function renderHistory(filter) {
  filter = filter || "";
  let records = await getAll("records");
  const allowed = await myClassIds();
  if (allowed !== null) records = records.filter((r) => !r.classId || allowed.includes(r.classId));
  const q = filter.trim().toLowerCase();
  if (q) records = records.filter((r) => (r.name || "").toLowerCase().includes(q));
  records = records.slice().reverse();
  const guest = isGuest();
  const tbody = document.getElementById("hist-body");
  tbody.innerHTML = "";
  records.forEach((r) => {
    const tr = document.createElement("tr");
    const sid = guest ? censorId(r.studentId) : esc(r.studentId);
    const nm = guest ? censorName(r.name) : esc(r.name);
    tr.innerHTML = `<td>${r.id||""}</td><td>${sid}</td><td>${nm}</td><td>${r.date||""}</td><td>${r.status||""}</td>`;
    tbody.appendChild(tr);
  });
  document.getElementById("hist-total").textContent = `${t("total")}: ${records.length}`;
}

async function exportCSV() {
  if (isGuest()) return;
  const records = await getAll("records");
  const header = "ID,StudentID,Name,Date,Status\n";
  const rows = records.map((r) => `${r.id},"${r.studentId}","${r.name}",${r.date},${r.status}`).join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([header + rows], { type: "text/csv" }));
  a.download = "attendance.csv"; a.click();
}
async function exportHTML() {
  if (isGuest()) return;
  const records = await getAll("records");
  let h = "<html><body><h1>Attendance</h1><table border=1>";
  records.forEach((r) => { h += `<tr><td>${r.id}</td><td>${esc(r.name)}</td><td>${r.date}</td><td>${r.status}</td></tr>`; });
  h += "</table></body></html>";
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([h], { type: "text/html" }));
  a.download = "attendance.html"; a.click();
}
async function clearHistory() {
  if (isGuest() || !isAdmin()) return;
  if (!confirm("Clear?")) return;
  await clearStore("records");
  renderHistory();
}

function applyLang() {
  document.documentElement.lang = lang === "fa" ? "fa" : "en";
  document.body.classList.toggle("rtl", lang === "fa");
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const k = el.getAttribute("data-i18n");
    if (k) el.textContent = t(k);
  });
}

async function exportSyncJson() {
  const departments = [];
  const classes = await getAll("classes");
  const students = await getAll("students");
  const records = await getAll("records");
  const teacher_classes = await getAll("teacher_classes");
  const payload = {
    format: "ams-web-v1",
    version: "7.1",
    exported_at: new Date().toISOString(),
    departments,
    classes: classes.map((c) => ({ id: c.id, name: c.name, code: c.code, department_id: c.departmentId || null })),
    students: students.map((s) => ({
      id: s.id, student_id: s.studentId, name: s.name, class_id: s.classId,
    })),
    teacher_classes: teacher_classes.map((t) => ({ username: t.username, class_id: t.classId })),
    records: records.map((r) => ({
      id: r.id, studentId: r.studentId, name: r.name, status: r.status,
      date: r.date, classId: r.classId, by: r.by,
    })),
    attendance: [],
  };
  // map records into a desktop-friendly attendance-ish list
  payload.attendance = payload.records.map((r) => ({
    student_name: r.name, status: r.status, marked_by: r.by, notes: r.date || "",
  }));
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "ams_web_sync.json";
  a.click();
  toast(t("saved"));
}

async function importSyncJson(file) {
  const text = await file.text();
  const data = JSON.parse(text);
  if (!data || !data.format) { toast("Invalid file"); return; }
  // import classes
  for (const c of data.classes || []) {
    try { await add("classes", { name: c.name, code: c.code || "" }); } catch (e) {}
  }
  const classes = await getAll("classes");
  const byName = {};
  classes.forEach((c) => { byName[c.name] = c.id; });
  for (const s of data.students || []) {
    const classId = s.class_id || s.classId || byName[(data.classes || []).find((x) => x.id === (s.class_id || s.classId))?.name] || null;
    try {
      await add("students", {
        studentId: s.student_id || s.studentId || "",
        name: s.name,
        classId: classId,
      });
    } catch (e) {}
  }
  for (const r of data.records || data.attendance || []) {
    try {
      await add("records", {
        studentId: r.studentId || r.student_id || "",
        name: r.name || r.student_name || "",
        status: r.status || "Present",
        date: r.date || (r.notes || "").slice(0, 10) || new Date().toISOString().slice(0, 10),
        by: r.by || r.marked_by || "",
        classId: r.classId || r.class_id || null,
        createdAt: new Date().toISOString(),
      });
    } catch (e) {}
  }
  toast(t("saved"));
  refreshClassSelects();
  renderHistory();
}

function setLang(l) { lang = l; localStorage.setItem("ams_lang", l); applyLang(); }

document.addEventListener("DOMContentLoaded", async () => {
  await openDB();
  await ensureAdmin();
  applyLang();
  document.getElementById("manual-date").value = new Date().toISOString().slice(0, 10);

  document.getElementById("btn-login").onclick = login;
  document.getElementById("btn-register").onclick = register;
  document.getElementById("btn-guest").onclick = guestEnter;
  document.getElementById("btn-logout").onclick = logout;
  document.getElementById("btn-home").onclick = () => show("home");
  document.getElementById("btn-manage").onclick = () => { show("manage"); loadStudentsForClass(); };
  document.getElementById("btn-classes").onclick = () => { show("classes"); renderClassesList(); };
  document.getElementById("btn-manual").onclick = () => { if (!isGuest()) show("manual"); else toast(t("guestNotice")); };
  document.getElementById("btn-history").onclick = () => { show("history"); renderHistory(); };
  document.getElementById("btn-settings").onclick = () => show("settings");
  document.getElementById("btn-start").onclick = startSession;
  document.getElementById("btn-add-class").onclick = addClass;
  document.getElementById("btn-save-students").onclick = saveStudentsFromText;
  document.getElementById("btn-load-students").onclick = loadStudentsForClass;
  document.getElementById("stu-class-select").onchange = loadStudentsForClass;
  document.getElementById("btn-present").onclick = () => markSession("Present");
  document.getElementById("btn-absent").onclick = () => markSession("Absent");
  document.getElementById("btn-late").onclick = () => markSession("Late");
  document.getElementById("btn-excused").onclick = () => markSession("Excused");
  document.getElementById("btn-prev").onclick = () => navSession(-1);
  document.getElementById("btn-skip").onclick = () => navSession(1);
  document.getElementById("btn-finish").onclick = finishSession;
  document.getElementById("form-manual").onsubmit = submitManual;
  document.getElementById("hist-search").oninput = (e) => renderHistory(e.target.value);
  document.getElementById("btn-csv").onclick = exportCSV;
  document.getElementById("btn-html").onclick = exportHTML;
  document.getElementById("btn-clear-hist").onclick = clearHistory;
  document.getElementById("lang-select").onchange = (e) => setLang(e.target.value);
  document.getElementById("lang-select").value = lang;
  const btnEx = document.getElementById("btn-export-json");
  const btnIm = document.getElementById("btn-import-json");
  const fileIm = document.getElementById("file-import-json");
  if (btnEx) btnEx.onclick = exportSyncJson;
  if (btnIm && fileIm) btnIm.onclick = () => fileIm.click();
  if (fileIm) fileIm.onchange = () => { if (fileIm.files[0]) importSyncJson(fileIm.files[0]); };


  if (currentUser) enterApp();
  else show("auth");
});
