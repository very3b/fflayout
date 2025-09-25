from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify, current_app
from database import db
import os
import uuid
import json
from werkzeug.utils import secure_filename

bulletin_bp = Blueprint('bulletin', __name__, url_prefix='/bulletin')

# 允许的文件扩展名
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'zip', 'rar', 'tar', 'gz'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@bulletin_bp.route('/')
def index():
    """黑板报列表页面"""
    if not session.get('username'):
        flash('请先登录', 'error')
        return redirect(url_for('auth.login'))
    
    # 如果是管理员，显示所有黑板报（包括草稿）
    if session.get('username') == 'itmgr':
        bulletins = db.get_bulletins()
        return render_template('bulletin/index.html', bulletins=bulletins)
    else:
        # 普通用户只能看到已发布的黑板报
        bulletins = db.get_bulletins(published_only=True)
        return render_template('bulletin/view.html', bulletins=bulletins)

@bulletin_bp.route('/create', methods=['GET', 'POST'])
def create():
    """创建黑板报"""
    if session.get('username') != 'itmgr':
        flash('只有管理员可以创建黑板报', 'error')
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content_html = request.form.get('content_html', '')
        content = request.form.get('content', '').strip()
        
        if not title:
            flash('标题不能为空', 'error')
            return render_template('bulletin/create.html')
        
        if not content:
            flash('内容不能为空', 'error')
            return render_template('bulletin/create.html')
        
        # 处理文件上传
        files_info = []
        if 'files' in request.files:
            uploaded_files = request.files.getlist('files')
            for file in uploaded_files:
                if file and file.filename and allowed_file(file.filename):
                    # 生成唯一文件名
                    filename = secure_filename(file.filename)
                    unique_filename = f"{uuid.uuid4().hex}_{filename}"
                    
                    # 确保上传目录存在
                    upload_dir = os.path.join(current_app.static_folder, 'uploads', 'bulletins')
                    os.makedirs(upload_dir, exist_ok=True)
                    
                    # 保存文件
                    file_path = os.path.join(upload_dir, unique_filename)
                    file.save(file_path)
                    
                    # 记录文件信息
                    file_info = {
                        'filename': unique_filename,
                        'original_name': filename,
                        'file_path': f'/static/uploads/bulletins/{unique_filename}',
                        'file_size': os.path.getsize(file_path)
                    }
                    files_info.append(file_info)
        
        # 保存到数据库
        bulletin_id = db.create_bulletin(
            title=title,
            content=content,
            content_html=content_html,
            files=json.dumps(files_info) if files_info else '',
            author_id=session.get('user_id')
        )
        
        if bulletin_id:
            flash('黑板报创建成功', 'success')
            return redirect(url_for('bulletin.edit', bulletin_id=bulletin_id))
        else:
            flash('黑板报创建失败', 'error')
    
    return render_template('bulletin/create.html')

@bulletin_bp.route('/<int:bulletin_id>/edit', methods=['GET', 'POST'])
def edit(bulletin_id):
    """编辑黑板报"""
    if session.get('username') != 'itmgr':
        flash('只有管理员可以编辑黑板报', 'error')
        return redirect(url_for('auth.login'))
    
    bulletin = db.get_bulletin_by_id(bulletin_id)
    if not bulletin:
        flash('黑板报不存在', 'error')
        return redirect(url_for('bulletin.index'))
    
    if bulletin['author_id'] != session.get('user_id'):
        flash('您只能编辑自己创建的黑板报', 'error')
        return redirect(url_for('bulletin.index'))
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content_html = request.form.get('content_html', '')
        content = request.form.get('content', '').strip()
        
        if not title:
            flash('标题不能为空', 'error')
            return render_template('bulletin/edit.html', bulletin=bulletin)
        
        if not content:
            flash('内容不能为空', 'error')
            return render_template('bulletin/edit.html', bulletin=bulletin)
        
        # 处理文件上传
        files_info = []
        if bulletin['files']:
            try:
                files_info = json.loads(bulletin['files'])
            except:
                files_info = []
        
        if 'files' in request.files:
            uploaded_files = request.files.getlist('files')
            for file in uploaded_files:
                if file and file.filename and allowed_file(file.filename):
                    # 生成唯一文件名
                    filename = secure_filename(file.filename)
                    unique_filename = f"{uuid.uuid4().hex}_{filename}"
                    
                    # 确保上传目录存在
                    upload_dir = os.path.join(current_app.static_folder, 'uploads', 'bulletins')
                    os.makedirs(upload_dir, exist_ok=True)
                    
                    # 保存文件
                    file_path = os.path.join(upload_dir, unique_filename)
                    file.save(file_path)
                    
                    # 记录文件信息
                    file_info = {
                        'filename': unique_filename,
                        'original_name': filename,
                        'file_path': f'/static/uploads/bulletins/{unique_filename}',
                        'file_size': os.path.getsize(file_path)
                    }
                    files_info.append(file_info)
        
        # 更新数据库
        success = db.update_bulletin(
            bulletin_id=bulletin_id,
            title=title,
            content=content,
            content_html=content_html,
            files=json.dumps(files_info) if files_info else '',
            author_id=session.get('user_id')
        )
        
        if success:
            flash('黑板报更新成功', 'success')
            return redirect(url_for('bulletin.edit', bulletin_id=bulletin_id))
        else:
            flash('黑板报更新失败', 'error')
    
    return render_template('bulletin/edit.html', bulletin=bulletin)

@bulletin_bp.route('/<int:bulletin_id>/publish', methods=['POST'])
def publish(bulletin_id):
    """发布黑板报"""
    if session.get('username') != 'itmgr':
        return jsonify({'success': False, 'message': '只有管理员可以发布黑板报'})
    
    bulletin = db.get_bulletin_by_id(bulletin_id)
    if not bulletin:
        return jsonify({'success': False, 'message': '黑板报不存在'})
    
    if bulletin['author_id'] != session.get('user_id'):
        return jsonify({'success': False, 'message': '您只能发布自己创建的黑板报'})
    
    success = db.publish_bulletin(bulletin_id, session.get('user_id'))
    
    if success:
        return jsonify({'success': True, 'message': '黑板报发布成功'})
    else:
        return jsonify({'success': False, 'message': '黑板报发布失败'})

@bulletin_bp.route('/<int:bulletin_id>/unpublish', methods=['POST'])
def unpublish(bulletin_id):
    """取消发布黑板报"""
    if session.get('username') != 'itmgr':
        return jsonify({'success': False, 'message': '只有管理员可以取消发布黑板报'})
    
    bulletin = db.get_bulletin_by_id(bulletin_id)
    if not bulletin:
        return jsonify({'success': False, 'message': '黑板报不存在'})
    
    if bulletin['author_id'] != session.get('user_id'):
        return jsonify({'success': False, 'message': '您只能取消发布自己创建的黑板报'})
    
    success = db.unpublish_bulletin(bulletin_id, session.get('user_id'))
    
    if success:
        return jsonify({'success': True, 'message': '黑板报取消发布成功'})
    else:
        return jsonify({'success': False, 'message': '黑板报取消发布失败'})

@bulletin_bp.route('/<int:bulletin_id>/delete', methods=['POST'])
def delete(bulletin_id):
    """删除黑板报"""
    if session.get('username') != 'itmgr':
        return jsonify({'success': False, 'message': '只有管理员可以删除黑板报'})
    
    bulletin = db.get_bulletin_by_id(bulletin_id)
    if not bulletin:
        return jsonify({'success': False, 'message': '黑板报不存在'})
    
    if bulletin['author_id'] != session.get('user_id'):
        return jsonify({'success': False, 'message': '您只能删除自己创建的黑板报'})
    
    # 删除相关文件
    if bulletin['files']:
        try:
            files_info = json.loads(bulletin['files'])
            for file_info in files_info:
                file_path = os.path.join(current_app.static_folder, 'uploads', 'bulletins', file_info['filename'])
                if os.path.exists(file_path):
                    os.remove(file_path)
        except:
            pass
    
    success = db.delete_bulletin(bulletin_id, session.get('user_id'))
    
    if success:
        return jsonify({'success': True, 'message': '黑板报删除成功'})
    else:
        return jsonify({'success': False, 'message': '黑板报删除失败'})

@bulletin_bp.route('/upload_image', methods=['POST'])
def upload_image():
    """上传图片（用于富文本编辑器）"""
    if session.get('username') != 'itmgr':
        return jsonify({'success': False, 'message': '只有管理员可以上传图片'})
    
    if 'image' not in request.files:
        return jsonify({'success': False, 'message': '没有选择图片'})
    
    file = request.files['image']
    if file and file.filename and allowed_file(file.filename):
        # 生成唯一文件名
        filename = secure_filename(file.filename)
        unique_filename = f"{uuid.uuid4().hex}_{filename}"
        
        # 确保上传目录存在
        upload_dir = os.path.join(current_app.static_folder, 'uploads', 'bulletins', 'images')
        os.makedirs(upload_dir, exist_ok=True)
        
        # 保存文件
        file_path = os.path.join(upload_dir, unique_filename)
        file.save(file_path)
        
        # 返回图片URL
        image_url = f'/static/uploads/bulletins/images/{unique_filename}'
        return jsonify({'success': True, 'url': image_url})
    else:
        return jsonify({'success': False, 'message': '无效的图片文件'})
