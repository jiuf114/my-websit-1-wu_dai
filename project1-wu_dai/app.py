"""
小队成员展示
自定义标签，简介,,,
共同的游戏时光(视频/图片)
wu_dai的罪证上传
动态信息交互
ps:视频限制100MB(服务器内存有限)
"""

import pymysql
import os
import time
from werkzeug.utils import secure_filename
from flask import (Flask, request, render_template, flash,
                   url_for, redirect, session)

DB_CONFIG = {
    'host': '127.0.0.1',
    'port': 3306,
    'user': 'root',
    'password': 'db123',
    'charset': 'utf8mb4',
    'database': 'wu_dai',
    'cursorclass': pymysql.cursors.DictCursor
}

app = Flask(__name__)
app.secret_key = 'your_secret_key'

UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def init_db():
    """初始化数据库：创建表结构及默认数据（仅第一次执行）"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # 1. 创建 user 表
            cursor.execute("""
                           CREATE TABLE IF NOT EXISTS user
                           (
                               id
                               INT
                               AUTO_INCREMENT
                               PRIMARY
                               KEY,
                               username
                               VARCHAR
                           (
                               50
                           ) NOT NULL UNIQUE,
                               password VARCHAR
                           (
                               100
                           ) NOT NULL,
                               tags VARCHAR
                           (
                               255
                           ) DEFAULT '无',
                               intro TEXT DEFAULT '无',
                               highlight TEXT DEFAULT '暂无高光记录'
                               ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                           """)

            # 2. 创建 comments 表
            cursor.execute("""
                           CREATE TABLE IF NOT EXISTS comments
                           (
                               id
                               INT
                               AUTO_INCREMENT
                               PRIMARY
                               KEY,
                               username
                               VARCHAR
                           (
                               50
                           ) NOT NULL,
                               content TEXT NOT NULL,
                               create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                               ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                           """)

            # 3. 创建 media 表
            cursor.execute("""
                           CREATE TABLE IF NOT EXISTS media
                           (
                               id
                               INT
                               AUTO_INCREMENT
                               PRIMARY
                               KEY,
                               filename
                               VARCHAR
                           (
                               255
                           ) NOT NULL,
                               file_type ENUM
                           (
                               'image',
                               'video'
                           ) NOT NULL,
                               category VARCHAR
                           (
                               50
                           ) DEFAULT 'memory',
                               uploader_id INT DEFAULT NULL,
                               upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                               ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                           """)

            # 4. 检查并插入默认管理员账号
            cursor.execute("SELECT id FROM user WHERE username = 'admin'")
            if not cursor.fetchone():
                cursor.execute("""
                               INSERT INTO user (username, password, tags, intro, highlight)
                               VALUES ('admin', ':123456', '无', '无', '无')
                               """)
                print("✅ 初始化完成：已创建数据表并生成默认管理员 (admin/:123456)")
            else:
                print("ℹ️ 数据库已存在，跳过初始化。")
        conn.commit()
    except pymysql.MySQLError as e:
        print(f"❌ 数据库初始化失败: {e}")
    finally:
        conn.close()

def get_db_connection():
    return pymysql.connect(**DB_CONFIG)

@app.route('/')
def index():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # 增加 WHERE username != 'admin' 过滤掉管理员，在小队列表中影藏管理员
            cursor.execute("SELECT id, username, tags, intro, highlight FROM user WHERE username <> 'admin'")
            members = cursor.fetchall()

            cursor.execute("SELECT username, content, create_time FROM comments ORDER BY create_time DESC")
            comments = cursor.fetchall()

            # 共同的回忆
            cursor.execute("SELECT * FROM media WHERE category = 'memory' ORDER BY upload_time DESC")
            memory_list = cursor.fetchall()

            # 犯罪现场记录 (视频)
            cursor.execute("SELECT * FROM media WHERE category = 'crime' AND file_type = 'video' ORDER BY upload_time DESC")
            crime_videos = cursor.fetchall()

            # 犯罪现场记录 (图片)
            cursor.execute("SELECT * FROM media WHERE category = 'crime' AND file_type = 'image' ORDER BY upload_time DESC")
            crime_images = cursor.fetchall()
    finally:
        conn.close()

    # 判断当前用户是否为管理员
    is_admin = session.get('username') == 'admin'

    return render_template('index.html',
                           members=members,
                           comments=comments,
                           media_list=memory_list,
                           crime_videos=crime_videos,
                           crime_images=crime_images,
                           is_admin=is_admin)


@app.route('/add_comment', methods=['POST'])
def add_comment():
    if 'username' not in session:
        flash("请先登录后再发表评价！")
        return redirect(url_for('login'))

    content = request.form.get('content', '').strip()
    if not content:
        flash("评价内容不能为空！")
        return redirect(url_for('index'))

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO comments (username, content) VALUES (%s, %s)",
                (session['username'], content)
            )
        conn.commit()
        flash("评价发布成功！")
    except Exception as e:
        conn.rollback()
        flash(f"发布失败: {e}")
    finally:
        conn.close()
    return redirect(url_for('index'))


@app.route('/edit_profile/<int:user_id>', methods=['GET', 'POST'])
def edit_profile(user_id):
    '''
    admin::123456
    :param user_id:
    :return:
    '''
    if 'username' not in session:
        flash("请先登录！")
        return redirect(url_for('login'))

    # 判断当前操作者是不是管理员，管理员允许修改所有数据
    is_admin = session.get('username') == 'admin'

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM user WHERE id=%s", (user_id,))
            user_info = cursor.fetchone()

            if not user_info:
                flash("用户不存在！")
                return redirect(url_for('index'))

            # 核心修改：如果不是本人，且不是管理员，则拒绝
            if user_info['username'] != session['username'] and not is_admin:
                flash("你无权修改他人的档案！")
                return redirect(url_for('index'))

            # 如果是管理员修改别人的档案，我们需要同步更新 user 表的 username 吗？
            # 通常管理员改的是别人简介，所以提交上来的表单不包含用户名修改
            if request.method == 'POST':
                tags = request.form.get('tags', '')
                intro = request.form.get('intro', '')
                highlight = request.form.get('highlight', '')
                cursor.execute(
                    "UPDATE user SET tags=%s, intro=%s, highlight=%s WHERE id=%s",
                    (tags, intro, highlight, user_id)
                )
                conn.commit()
                flash("档案已更新！")
                return redirect(url_for('index'))
    finally:
        conn.close()

    return render_template('edit_profile.html', user=user_info)


@app.route('/login', methods=['POST', 'GET'])
def login():
    if request.method == 'POST':
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("用户名和密码都不能为空！")
            return redirect(url_for('login'))

        conn = None
        try:
            conn = get_db_connection()
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT id, username FROM user "
                    "WHERE username=%s AND password=%s",
                    (username, password)
                )
                result = cursor.fetchone()

            if result:
                session['username'] = result['username']
                session['user_id'] = result['id']
                flash(f"欢迎回来，{result['username']}！")
                return redirect(url_for('index'))
            else:
                flash("用户名或密码错误，请重新尝试。")
                return redirect(url_for('login'))
        except pymysql.MySQLError as e:
            flash(f"数据库连接或查询出错: {e}")
            return redirect(url_for('login'))
        finally:
            if conn:
                conn.close()

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('username', None)
    session.pop('user_id', None)
    flash("已退出登录。")
    return redirect(url_for('index'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not username or not password:
            flash("用户名和密码不能为空！", "error")
            return redirect(url_for('register'))

        if password != confirm_password:
            flash("两次输入的密码不一致！", "error")
            return redirect(url_for('register'))

        conn = None
        try:
            conn = get_db_connection()
            with conn.cursor() as cursor:
                cursor.execute("SELECT id FROM user WHERE username=%s", (username,))
                if cursor.fetchone():
                    flash("该用户名已被占用，请换一个！", "error")
                    return redirect(url_for('register'))

                default_tags = "无"
                default_intro = "无"
                default_highlight = "暂无高光记录"

                sql = """
                      INSERT INTO user (username, password, tags, intro, highlight)
                      VALUES (%s, %s, %s, %s, %s)
                      """
                cursor.execute(sql, (username, password, default_tags, default_intro, default_highlight))
                new_user_id = cursor.lastrowid

            conn.commit()

            session['username'] = username
            session['user_id'] = new_user_id
            flash("注册成功！欢迎归队！", "success")
            return redirect(url_for('index'))

        except pymysql.MySQLError as e:
            if conn:
                conn.rollback()
            flash(f"注册失败，数据库错误: {e}", "error")
            return redirect(url_for('register'))
        finally:
            if conn:
                conn.close()

    return render_template('register.html')


@app.route('/account_settings', methods=['GET', 'POST'])
def account_settings():
    if 'username' not in session:
        flash("请先登录！")
        return redirect(url_for('login'))

    if request.method == 'POST':
        old_password = request.form.get('old_password', '')
        new_username = request.form.get('new_username', '').strip()
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not new_username:
            flash("用户名不能为空！", "error")
            return redirect(url_for('account_settings'))

        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM user WHERE username=%s AND password=%s",
                               (session['username'], old_password))
                user = cursor.fetchone()

                if not user:
                    flash("原密码错误，无法修改设置！", "error")
                    return redirect(url_for('account_settings'))

                if new_username != session['username']:
                    cursor.execute("SELECT id FROM user WHERE username=%s", (new_username,))
                    if cursor.fetchone():
                        flash("该用户名已被占用，请换一个！", "error")
                        return redirect(url_for('account_settings'))

                if new_password:
                    if new_password != confirm_password:
                        flash("两次输入的新密码不一致！", "error")
                        return redirect(url_for('account_settings'))
                    update_sql = "UPDATE user SET username=%s, password=%s WHERE id=%s"
                    cursor.execute(update_sql, (new_username, new_password, user['id']))
                else:
                    update_sql = "UPDATE user SET username=%s WHERE id=%s"
                    cursor.execute(update_sql, (new_username, user['id']))

                # 同步更新旧评论的名字
                if new_username != session['username']:
                    cursor.execute("UPDATE comments SET username=%s WHERE username=%s",
                                   (new_username, session['username']))

            conn.commit()

            session.pop('username', None)
            session.pop('user_id', None)
            flash("账户信息修改成功，请重新登录！", "success")
            return redirect(url_for('login'))

        except pymysql.MySQLError as e:
            conn.rollback()
            flash(f"修改失败，数据库错误: {e}", "error")
            return redirect(url_for('account_settings'))
        finally:
            conn.close()

    return render_template('account_settings.html')


@app.route('/upload_media', methods=['POST'])
def upload_media():
    if 'username' not in session:
        flash("请先登录后再上传！")
        return redirect(url_for('login'))

    if 'file' not in request.files:
        flash("没有选择文件！")
        return redirect(url_for('index'))

    file = request.files['file']
    category = request.form.get('category', 'memory')

    if file.filename == '':
        flash("没有选择文件！")
        return redirect(url_for('index'))

    if file:
        ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''

        if ext in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
            file_type = 'image'
        elif ext in ['mp4', 'webm', 'ogg']:
            file_type = 'video'
        else:
            flash("只支持图片(jpg, png等)或视频(mp4等)格式！")
            return redirect(url_for('index'))

        safe_name = secure_filename(file.filename)
        unique_filename = f"{int(time.time())}_{safe_name}"

        file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_filename))

        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                # 重要：保存 uploader_id
                cursor.execute(
                    "INSERT INTO media (filename, file_type, category, uploader_id) VALUES (%s, %s, %s, %s)",
                    (unique_filename, file_type, category, session.get('user_id'))
                )
            conn.commit()
            flash("文件上传成功！")
        except Exception as e:
            conn.rollback()
            flash(f"数据库保存失败: {e}")
        finally:
            conn.close()

    return redirect(url_for('index'))


# ================= 新增：媒体编辑与删除 =================
@app.route('/edit_media/<int:media_id>', methods=['GET', 'POST'])
def edit_media(media_id):
    if 'username' not in session:
        flash("请先登录！")
        return redirect(url_for('login'))

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM media WHERE id=%s", (media_id,))
            media = cursor.fetchone()
            if not media:
                flash("文件不存在！")
                return redirect(url_for('index'))

            # 权限判断：是上传者本人 或 管理员
            is_admin = session.get('username') == 'admin'
            is_owner = media['uploader_id'] == session.get('user_id')

            if not is_admin and not is_owner:
                flash("你无权操作此文件！")
                return redirect(url_for('index'))

            if request.method == 'POST':
                action = request.form.get('action')

                if action == 'delete':
                    cursor.execute("DELETE FROM media WHERE id=%s", (media_id,))
                    conn.commit()
                    file_path = os.path.join(app.config['UPLOAD_FOLDER'], media['filename'])
                    if os.path.exists(file_path):
                        os.remove(file_path)
                    flash("文件已彻底删除！")
                    return redirect(url_for('index'))

                new_category = request.form.get('category')
                if new_category in ['memory', 'crime']:
                    cursor.execute("UPDATE media SET category=%s WHERE id=%s", (new_category, media_id))
                    conn.commit()
                    flash("分类修改成功！")
                    return redirect(url_for('index'))
    finally:
        conn.close()

    return render_template('edit_media.html', media=media)

if __name__ == "__main__":
    init_db()

    app.run(debug=True)