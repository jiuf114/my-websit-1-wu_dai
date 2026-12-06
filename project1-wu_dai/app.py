"""
小队成员展示
自定义标签，简介,,,
共同的游戏时光(视频/图片)
wu_dai的罪证上传
动态信息交互
ps:视频限制100MB(服务器内存有限)
"""

import os
import time
from werkzeug.utils import secure_filename
from flask import (Flask, request, render_template, flash,
                   url_for, redirect, session)
import models
from init_db import init_database

app = Flask(__name__)
app.secret_key = 'your_secret_key'

UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


@app.route('/')
def index():
    members = models.get_all_members()
    memory_list = models.get_media_by_category('memory')
    crime_videos = models.get_media_by_category('crime', 'video')
    crime_images = models.get_media_by_category('crime', 'image')
    sins_list = models.get_all_sins()

    is_admin = session.get('username') == 'admin'

    return render_template('index.html',
                           members=members,
                           media_list=memory_list,
                           crime_videos=crime_videos,
                           crime_images=crime_images,
                           sins_list=sins_list,
                           is_admin=is_admin)


# ================= 罪行相关路由 =================
@app.route('/add_sin', methods=['POST'])
def add_sin():
    if 'username' not in session:
        flash("请先登录后再揭露罪行！")
        return redirect(url_for('login'))

    content = request.form.get('content', '').strip()
    if not content:
        flash("罪行内容不能为空！")
        return redirect(url_for('index'))

    try:
        models.create_sin(session.get('user_id'), content)
        flash("罪行已记录！")
    except Exception as e:
        flash(f"记录失败: {e}")
    return redirect(url_for('index'))


@app.route('/edit_sin/<int:sin_id>', methods=['POST'])
def edit_sin(sin_id):
    if 'username' not in session:
        return redirect(url_for('login'))

    new_content = request.form.get('content', '').strip()
    if not new_content:
        return redirect(url_for('index'))

    sin = models.get_sin_by_id(sin_id)
    if not sin:
        return redirect(url_for('index'))

    if session.get('username') != 'admin' and sin['uploader_id'] != session.get('user_id'):
        flash("你无权修改此罪行！")
        return redirect(url_for('index'))

    try:
        models.update_sin(sin_id, new_content)
        flash("罪行修改成功！")
    except Exception as e:
        flash(f"修改失败: {e}")
    return redirect(url_for('index'))


@app.route('/delete_sin/<int:sin_id>', methods=['POST'])
def delete_sin(sin_id):
    if 'username' not in session:
        return redirect(url_for('login'))

    sin = models.get_sin_by_id(sin_id)
    if not sin:
        return redirect(url_for('index'))

    if session.get('username') != 'admin' and sin['uploader_id'] != session.get('user_id'):
        flash("你无权删除此罪行！")
        return redirect(url_for('index'))

    try:
        models.delete_sin(sin_id)
        flash("罪行已撤销！")
    except Exception as e:
        flash(f"删除失败: {e}")
    return redirect(url_for('index'))


@app.route('/edit_profile/<int:user_id>', methods=['GET', 'POST'])
def edit_profile(user_id):
    if 'username' not in session:
        flash("请先登录！")
        return redirect(url_for('login'))

    is_admin = session.get('username') == 'admin'
    user_info = models.get_user_by_id(user_id)

    if not user_info:
        flash("用户不存在！")
        return redirect(url_for('index'))

    if user_info['username'] != session['username'] and not is_admin:
        flash("你无权修改他人的档案！")
        return redirect(url_for('index'))

    if request.method == 'POST':
        tags = request.form.get('tags', '')
        intro = request.form.get('intro', '')
        highlight = request.form.get('highlight', '')
        try:
            models.update_user_profile(user_id, tags, intro, highlight)
            flash("档案已更新！")
            return redirect(url_for('index'))
        except Exception as e:
            flash(f"更新失败: {e}")

    return render_template('edit_profile.html', user=user_info)


@app.route('/login', methods=['POST', 'GET'])
def login():
    if request.method == 'POST':
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("用户名和密码都不能为空！")
            return redirect(url_for('login'))

        try:
            result = models.get_user_by_credentials(username, password)
            if result:
                session['username'] = result['username']
                session['user_id'] = result['id']
                flash(f"欢迎回来，{result['username']}！")
                return redirect(url_for('index'))
            else:
                flash("用户名或密码错误，请重新尝试。")
                return redirect(url_for('login'))
        except Exception as e:
            flash(f"数据库连接或查询出错: {e}")
            return redirect(url_for('login'))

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

        if models.get_user_id_by_username(username):
            flash("该用户名已被占用，请换一个！", "error")
            return redirect(url_for('register'))

        try:
            new_user_id = models.create_user(username, password)
            session['username'] = username
            session['user_id'] = new_user_id
            flash("注册成功！欢迎归队！", "success")
            return redirect(url_for('index'))
        except Exception as e:
            flash(f"注册失败，数据库错误: {e}", "error")
            return redirect(url_for('register'))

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

        # 验证原密码
        user = models.get_user_by_credentials(session['username'], old_password)
        if not user:
            flash("原密码错误，无法修改设置！", "error")
            return redirect(url_for('account_settings'))

        # 换名时检查占用
        if new_username != session['username']:
            if models.get_user_id_by_username(new_username):
                flash("该用户名已被占用，请换一个！", "error")
                return redirect(url_for('account_settings'))

        if new_password and new_password != confirm_password:
            flash("两次输入的新密码不一致！", "error")
            return redirect(url_for('account_settings'))

        try:
            models.update_user_credentials(user['id'], new_username, new_password or None)
            session.pop('username', None)
            session.pop('user_id', None)
            flash("账户信息修改成功，请重新登录！", "success")
            return redirect(url_for('login'))
        except Exception as e:
            flash(f"修改失败，数据库错误: {e}", "error")
            return redirect(url_for('account_settings'))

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
    description = request.form.get('description', '').strip()

    if file.filename == '':
        flash("没有选择文件！")
        return redirect(url_for('index'))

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

    try:
        models.create_media(unique_filename, file_type, category,
                            session.get('user_id'), description)
        flash("文件上传成功！")
    except Exception as e:
        # 数据库失败则清理已保存的文件
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        if os.path.exists(file_path):
            os.remove(file_path)
        flash(f"数据库保存失败: {e}")

    return redirect(url_for('index'))


# ================= 媒体编辑与删除 =================
@app.route('/edit_media/<int:media_id>', methods=['GET', 'POST'])
def edit_media(media_id):
    if 'username' not in session:
        flash("请先登录！")
        return redirect(url_for('login'))

    media = models.get_media_by_id(media_id)
    if not media:
        flash("文件不存在！")
        return redirect(url_for('index'))

    is_admin = session.get('username') == 'admin'
    is_owner = media['uploader_id'] == session.get('user_id')

    if not is_admin and not is_owner:
        flash("你无权操作此文件！")
        return redirect(url_for('index'))

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'delete':
            try:
                models.delete_media(media_id)
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], media['filename'])
                if os.path.exists(file_path):
                    os.remove(file_path)
                flash("文件已彻底删除！")
            except Exception as e:
                flash(f"删除失败: {e}")
            return redirect(url_for('index'))

        new_category = request.form.get('category')
        new_description = request.form.get('description', '').strip()

        if new_category in ['memory', 'crime']:
            try:
                models.update_media(media_id, new_category, new_description)
                flash("分类与简介修改成功！")
            except Exception as e:
                flash(f"修改失败: {e}")
            return redirect(url_for('index'))

    return render_template('edit_media.html', media=media)


if __name__ == "__main__":
    # init_db()
    app.run(debug=True)