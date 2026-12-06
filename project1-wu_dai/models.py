"""
数据访问层（DAL）
只负责与数据库交互，不处理请求、session、flash 等 Web 层逻辑。
所有函数只接收业务参数，返回数据或抛出异常。
"""

import pymysql

DB_CONFIG = {
    'host': '127.0.0.1',
    'port': 3306,
    'user': 'root',
    'password': 'db123',
    'charset': 'utf8mb4',
    'database': 'wu_dai',
    'cursorclass': pymysql.cursors.DictCursor
}


def get_db_connection():
    return pymysql.connect(**DB_CONFIG)


# ================= 用户 User =================

def get_all_members(exclude_username='admin'):
    """获取除管理员外的所有成员"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, username, tags, intro, highlight FROM user WHERE username <> %s",
                (exclude_username,)
            )
            return cursor.fetchall()
    finally:
        conn.close()


def get_user_by_id(user_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM user WHERE id=%s", (user_id,))
            return cursor.fetchone()
    finally:
        conn.close()


def get_user_by_credentials(username, password):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, username FROM user WHERE username=%s AND password=%s",
                (username, password)
            )
            return cursor.fetchone()
    finally:
        conn.close()


def get_user_id_by_username(username):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id FROM user WHERE username=%s", (username,))
            row = cursor.fetchone()
            return row['id'] if row else None
    finally:
        conn.close()


def create_user(username, password, tags='无', intro='无', highlight='暂无高光记录'):
    """创建用户，返回新用户 id"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO user (username, password, tags, intro, highlight) VALUES (%s, %s, %s, %s, %s)",
                (username, password, tags, intro, highlight)
            )
            new_id = cursor.lastrowid
        conn.commit()
        return new_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_user_profile(user_id, tags, intro, highlight):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE user SET tags=%s, intro=%s, highlight=%s WHERE id=%s",
                (tags, intro, highlight, user_id)
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_user_credentials(user_id, new_username, new_password=None):
    """更新用户名（和可选密码）"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            if new_password:
                cursor.execute(
                    "UPDATE user SET username=%s, password=%s WHERE id=%s",
                    (new_username, new_password, user_id)
                )
            else:
                cursor.execute(
                    "UPDATE user SET username=%s WHERE id=%s",
                    (new_username, user_id)
                )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ================= 罪行 Sins =================

def get_all_sins():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT s.id, s.content, s.uploader_id, s.create_time, u.username
                FROM sins s
                LEFT JOIN user u ON s.uploader_id = u.id
                ORDER BY s.create_time DESC
            """)
            return cursor.fetchall()
    finally:
        conn.close()


def get_sin_by_id(sin_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT uploader_id FROM sins WHERE id=%s", (sin_id,))
            return cursor.fetchone()
    finally:
        conn.close()


def create_sin(uploader_id, content):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO sins (uploader_id, content) VALUES (%s, %s)",
                (uploader_id, content)
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_sin(sin_id, content):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE sins SET content=%s WHERE id=%s", (content, sin_id))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_sin(sin_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM sins WHERE id=%s", (sin_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ================= 媒体 Media =================

def get_media_by_category(category, file_type=None):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            if file_type:
                cursor.execute(
                    "SELECT * FROM media WHERE category=%s AND file_type=%s ORDER BY upload_time DESC",
                    (category, file_type)
                )
            else:
                cursor.execute(
                    "SELECT * FROM media WHERE category=%s ORDER BY upload_time DESC",
                    (category,)
                )
            return cursor.fetchall()
    finally:
        conn.close()


def get_media_by_id(media_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM media WHERE id=%s", (media_id,))
            return cursor.fetchone()
    finally:
        conn.close()


def create_media(filename, file_type, category, uploader_id, description=''):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO media (filename, file_type, category, uploader_id, description) "
                "VALUES (%s, %s, %s, %s, %s)",
                (filename, file_type, category, uploader_id, description)
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_media(media_id, category, description):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE media SET category=%s, description=%s WHERE id=%s",
                (category, description, media_id)
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_media(media_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM media WHERE id=%s", (media_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()