let users = [];
let logs = [];

const $ = id => document.getElementById(id);


// API 請求
async function api(url, method = "GET", data = null) {

    const options = { method };

    if (data !== null) {
        options.headers = {
            "Content-Type": "application/json"
        };

        options.body = JSON.stringify(data);
    }

    const response = await fetch(url, options);
    const result = await response.json();

    if (!response.ok) {
        throw new Error(result.error || "操作失敗");
    }

    return result;
}


// 避免使用者輸入被當成 HTML
function escapeHTML(value) {

    return String(value ?? "").replace(
        /[&<>"']/g,
        char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        })[char]
    );
}


// 更新統計資料
async function loadStats() {

    const stats = await api("/api/stats");

    $("total").textContent = stats.total;
    $("allowed").textContent = stats.allowed;
    $("denied").textContent = stats.denied;
    $("userCount").textContent = stats.users;

    const rate = stats.total
        ? Math.round(stats.allowed / stats.total * 100)
        : 0;

    $("rate").textContent = rate + "%";

    $("donut").style.background = stats.total
        ? `conic-gradient(
            #269675 0% ${rate}%,
            #d65b64 ${rate}% 100%
        )`
        : "#dce2e9";
}


// 使用者資料
async function loadUsers() {

    users = await api("/api/users");

    $("userTable").innerHTML = users.map(user => `
        <tr>
            <td>${user.id}</td>
            <td>${escapeHTML(user.uid)}</td>
            <td>${escapeHTML(user.name)}</td>

            <td>
                <span class="badge ${
                    user.status === "allowed"
                        ? "allowed" : "denied"
                }">
                    ${
                        user.status === "allowed"
                            ? "白名單" : "黑名單"
                    }
                </span>
            </td>

            <td>
                <button class="edit"
                    onclick="editUser(${user.id})">
                    編輯
                </button>

                <button class="delete"
                    onclick="deleteUser(${user.id})">
                    刪除
                </button>
            </td>
        </tr>
    `).join("");
}


// 新增使用者
$("userForm").addEventListener("submit", async event => {

    event.preventDefault();

    try {

        await api("/api/users", "POST", {
            uid: $("uid").value.trim().toUpperCase(),
            name: $("name").value.trim(),
            status: $("status").value
        });

        event.target.reset();

        await loadUsers();
        await loadStats();

    } catch (error) {

        alert(error.message);

    }
});


// 編輯使用者
async function editUser(id) {

    const user = users.find(item => item.id === id);

    if (!user) return;

    const name = prompt("修改使用者姓名", user.name);

    if (name === null) return;

    const status = prompt(
        "輸入 allowed（白名單）或 blocked（黑名單）",
        user.status
    );

    if (status === null) return;

    if (!["allowed", "blocked"].includes(status)) {
        alert("權限格式錯誤");
        return;
    }

    try {

        await api(`/api/users/${id}`, "PUT", {
            name,
            status
        });

        await loadUsers();

    } catch (error) {

        alert(error.message);

    }
}


// 刪除使用者
async function deleteUser(id) {

    if (!confirm("確定刪除此使用者？")) return;

    try {

        await api(`/api/users/${id}`, "DELETE");

        await loadUsers();
        await loadStats();

    } catch (error) {

        alert(error.message);

    }
}


// 門禁紀錄
async function loadLogs() {

    logs = await api("/api/logs");

    renderLogs();
    renderLatest();
}


// 顯示最新感應結果
function renderLatest() {

    if (!logs.length) return;

    const latest = logs[0];

    $("latestUID").textContent = latest.uid;

    $("latestName").textContent =
        latest.name || "未註冊使用者";

    $("latestTime").textContent = latest.access_time;

    const allowed = latest.result === "allowed";

    $("latestResult").textContent = allowed
        ? "允許通行"
        : "拒絕通行";

    $("latestResult").className = allowed
        ? "badge allowed"
        : "badge denied";
}


// 搜尋與篩選
function renderLogs() {

    const keyword = $("search").value.toLowerCase();
    const filter = $("filter").value;

    const filtered = logs.filter(log => {

        const matchKeyword =
            log.uid.toLowerCase().includes(keyword) ||
            (log.name || "").toLowerCase().includes(keyword);

        const matchStatus =
            filter === "all" || log.result === filter;

        return matchKeyword && matchStatus;
    });

    $("logTable").innerHTML = filtered.map(log => `
        <tr>
            <td>${log.id}</td>
            <td>${escapeHTML(log.access_time)}</td>
            <td>${escapeHTML(log.uid)}</td>
            <td>${escapeHTML(log.name || "未註冊")}</td>

            <td>
                <span class="badge ${
                    log.result === "allowed"
                        ? "allowed" : "denied"
                }">
                    ${
                        log.result === "allowed"
                            ? "允許通行" : "拒絕通行"
                    }
                </span>
            </td>

            <td>${escapeHTML(log.reason)}</td>
        </tr>
    `).join("");
}


$("search").addEventListener("input", renderLogs);
$("filter").addEventListener("change", renderLogs);


// 自動更新
async function refresh() {

    try {

        await Promise.all([
            loadStats(),
            loadUsers(),
            loadLogs()
        ]);

        $("connection").textContent = "● 系統運作中";
        $("connection").className = "online";

    } catch (error) {

        $("connection").textContent = "● API 連線異常";
        $("connection").className = "online offline";

        console.error(error);

    } finally {

        setTimeout(refresh, 2000);

    }
}


refresh();