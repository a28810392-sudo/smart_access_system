from flask import Flask, request, jsonify, render_template
from database import get_connection
import re

app = Flask(__name__)


# =========================
# Dashboard
# =========================

@app.route("/")
def home():
    return render_template("index.html")


# =========================
# RFID 門禁驗證
# =========================

@app.route("/api/verify", methods=["POST"])
def verify():

    data = request.get_json(silent=True) or {}
    uid = str(data.get("uid", "")).strip().upper()

    if not uid:
        return jsonify({"error": "缺少 UID"}), 400

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM users WHERE uid = %s",
            (uid,)
        )

        user = cursor.fetchone()

        if user is None:
            name = None
            result = "denied"
            reason = "未註冊卡片"

        elif user["status"] == "blocked":
            name = user["name"]
            result = "denied"
            reason = "黑名單卡片"

        else:
            name = user["name"]
            result = "allowed"
            reason = "白名單卡片"

        cursor.execute("""
            INSERT INTO access_logs
            (uid, name, result, reason)
            VALUES (%s, %s, %s, %s)
        """, (uid, name, result, reason))

        conn.commit()

        return jsonify({
            "uid": uid,
            "name": name,
            "result": result,
            "reason": reason
        })

    finally:
        cursor.close()
        conn.close()


# =========================
# 使用者管理
# =========================

@app.route("/api/users", methods=["GET"])
def get_users():

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("SELECT * FROM users ORDER BY id")
        return jsonify(cursor.fetchall())

    finally:
        cursor.close()
        conn.close()


@app.route("/api/users", methods=["POST"])
def add_user():

    data = request.get_json(silent=True) or {}

    uid = str(data.get("uid", "")).strip().upper()
    name = str(data.get("name", "")).strip()
    status = data.get("status", "allowed")

    if not re.fullmatch(r"[0-9A-F]{2}( [0-9A-F]{2}){3}", uid):
        return jsonify({"error": "UID 格式錯誤"}), 400

    if not name or len(name) > 50:
        return jsonify({"error": "姓名格式錯誤"}), 400

    if status not in ["allowed", "blocked"]:
        return jsonify({"error": "權限設定錯誤"}), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO users (uid, name, status)
            VALUES (%s, %s, %s)
        """, (uid, name, status))

        conn.commit()

        return jsonify({"message": "新增成功"}), 201

    except Exception as e:
        conn.rollback()

        if getattr(e, "errno", None) == 1062:
            return jsonify({"error": "UID 已存在"}), 409

        return jsonify({"error": "資料庫寫入失敗"}), 500

    finally:
        cursor.close()
        conn.close()


@app.route("/api/users/<int:user_id>", methods=["PUT"])
def update_user(user_id):

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    status = data.get("status")

    if not name or len(name) > 50:
        return jsonify({"error": "姓名格式錯誤"}), 400

    if status not in ["allowed", "blocked"]:
        return jsonify({"error": "權限設定錯誤"}), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            UPDATE users
            SET name = %s, status = %s
            WHERE id = %s
        """, (name, status, user_id))

        conn.commit()

        return jsonify({"message": "修改成功"})

    finally:
        cursor.close()
        conn.close()


@app.route("/api/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "DELETE FROM users WHERE id = %s",
            (user_id,)
        )

        conn.commit()

        return jsonify({"message": "刪除成功"})

    finally:
        cursor.close()
        conn.close()


# =========================
# 門禁紀錄
# =========================

@app.route("/api/logs", methods=["GET"])
def get_logs():

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT id, uid, name, result, reason,
            DATE_FORMAT(
                access_time,
                '%Y-%m-%d %H:%i:%s'
            ) AS access_time
            FROM access_logs
            ORDER BY access_time DESC, id DESC
        """)

        return jsonify(cursor.fetchall())

    finally:
        cursor.close()
        conn.close()


# =========================
# 統計資料
# =========================

@app.route("/api/stats")
def get_stats():

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(result = 'allowed'), 0)
                    AS allowed,
                COALESCE(SUM(result = 'denied'), 0)
                    AS denied
            FROM access_logs
            WHERE DATE(access_time) = CURDATE()
        """)

        stats = cursor.fetchone()

        cursor.execute("""
            SELECT COUNT(*) AS users FROM users
        """)

        stats["users"] = cursor.fetchone()["users"]

        return jsonify({
            key: int(value)
            for key, value in stats.items()
        })

    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )