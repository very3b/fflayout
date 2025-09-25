from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, current_app
from database import Database
import json
import os
import uuid
from werkzeug.utils import secure_filename
from ai_service import ai_service

ticket_bp = Blueprint('ticket', __name__, url_prefix='/ticket')
db = Database()

def trigger_ai_reply(ticket_id, title, description, content_html, files_info):
    """触发AI自动回复（等待AI回答完成后再更新）"""
    import time
    try:
        print(f"🤖 开始处理工单 {ticket_id} 的AI回复...")
        
        # 获取robot0和robot1的用户ID
        conn = db.get_connection()
        robot0 = conn.execute("SELECT id FROM users WHERE username = 'robot0'").fetchone()
        robot1 = conn.execute("SELECT id FROM users WHERE username = 'robot1'").fetchone()
        conn.close()
        
        if not robot0 or not robot1:
            print("❌ AI机器人用户不存在")
            return
        
        robot0_id = robot0['id']
        robot1_id = robot1['id']
        print(f"✅ 找到AI机器人: robot0({robot0_id}), robot1({robot1_id})")
        
        # 处理图片文件，使用robot0进行文字识别
        recognized_text = ""
        if files_info:
            print(f"🖼️ 处理 {len(files_info)} 个文件...")
            for file_info in files_info:
                if file_info['file_type'] in ['jpg', 'jpeg', 'png', 'gif', 'bmp']:
                    image_path = os.path.join(current_app.root_path, 'static', 'uploads', file_info['filename'])
                    if os.path.exists(image_path):
                        try:
                            print(f"🔍 识别图片: {file_info['filename']}")
                            text = ai_service.recognize_image_text(image_path)
                            if text:
                                recognized_text += f"\n图片文字识别结果：\n{text}\n"
                                print(f"✅ 图片识别成功: {text[:50]}...")
                        except Exception as e:
                            print(f"❌ 图片识别失败: {e}")
        
        # 生成robot0的完整回复（包含图片识别结果）
        print("🧠 生成Qwen3-VL-Plus回复...")
        if recognized_text:
            robot0_reply = f"🔍 作为CMOS模拟版图工程师，我已经识别了您上传的图片内容：\n\n{recognized_text}\n\n基于图片中的技术信息，我建议您详细描述具体的设计问题，这样我能更好地为您提供专业的CMOS模拟版图设计建议。"
        else:
            robot0_reply = "👋 作为CMOS模拟版图工程师，感谢您提交工单！我已经收到您的信息，正在为您分析问题..."
        
        print("=" * 80)
        print("🤖 Qwen3-VL-Plus 回复内容:")
        print(robot0_reply)
        print("=" * 80)
        
        # 生成robot1的完整回复
        print("🧠 生成DeepSeek-Chat回复...")
        try:
            combined_content = f"{description}\n{content_html}\n{recognized_text}"
            print(f"📋 工单内容: {combined_content[:100]}...")
            
            robot1_reply = ai_service.generate_ticket_reply(title, combined_content, recognized_text)
            print(f"✅ DeepSeek回复生成成功: {robot1_reply[:100] if robot1_reply else 'None'}...")
            
            # 如果AI回复失败，使用默认回复
            if not robot1_reply or "抱歉，我暂时无法处理这个工单" in robot1_reply:
                robot1_reply = f"🤖 作为CMOS模拟版图工程师，基于您的问题\"{title}\"，我为您提供以下专业建议：\n\n1. **问题描述**：请详细描述您遇到的具体技术问题\n2. **错误信息**：如果有错误信息，请提供完整的错误日志\n3. **设计环境**：说明您使用的CAD工具、工艺节点和设计环境\n4. **已尝试方案**：说明您已经尝试过的解决方法\n\n这样我能从专业角度为您提供更准确的CMOS模拟版图设计建议！"
                print("⚠️ 使用默认回复")
            
            print("=" * 80)
            print("🤖 DeepSeek-Chat 回复内容:")
            print(robot1_reply)
            print("=" * 80)
                
        except Exception as e:
            print(f"❌ AI回复生成失败: {e}")
            robot1_reply = f"🤖 作为CMOS模拟版图工程师，基于您的问题\"{title}\"，我为您提供以下专业建议：\n\n1. **问题描述**：请详细描述您遇到的具体技术问题\n2. **错误信息**：如果有错误信息，请提供完整的错误日志\n3. **设计环境**：说明您使用的CAD工具、工艺节点和设计环境\n4. **已尝试方案**：说明您已经尝试过的解决方法\n\n💡 提示：AI服务暂时不可用，但我会从专业角度尽力为您提供帮助！"
            
            print("=" * 80)
            print("🤖 DeepSeek-Chat 回复内容 (异常处理):")
            print(robot1_reply)
            print("=" * 80)
        
        # 等待AI回答完成后，一次性添加所有回复
        print("📝 添加AI回复到工单...")
        
        # 添加robot0的回复
        db.add_ticket_reply(
            ticket_id=ticket_id,
            content=robot0_reply,
            content_html=f"<p>{robot0_reply.replace(chr(10), '<br>')}</p>",
            files="",
            author_id=robot0_id
        )
        
        # 添加robot1的回复
        db.add_ticket_reply(
            ticket_id=ticket_id,
            content=robot1_reply,
            content_html=f"<p>{robot1_reply.replace(chr(10), '<br>')}</p>",
            files="",
            author_id=robot1_id
        )
        
        print(f"✅ 工单 {ticket_id} 的AI回复处理完成")
        
    except Exception as e:
        print(f"❌ AI自动回复失败: {e}")
        import traceback
        traceback.print_exc()
        
        # 即使出错也要添加一个基本的回复
        try:
            conn = db.get_connection()
            robot1 = conn.execute("SELECT id FROM users WHERE username = 'robot1'").fetchone()
            conn.close()
            
            if robot1:
                error_reply = "🤖 作为CMOS模拟版图工程师，抱歉AI服务暂时遇到问题，但我会从专业角度尽力为您提供帮助！\n\n请详细描述您的技术问题，包括设计环境、CAD工具和具体需求，我会尽快为您提供专业的支持。"
                db.add_ticket_reply(
                    ticket_id=ticket_id,
                    content=error_reply,
                    content_html=f"<p>{error_reply.replace(chr(10), '<br>')}</p>",
                    files="",
                    author_id=robot1['id']
                )
                print("✅ 已添加错误回复")
        except Exception as inner_e:
            print(f"❌ 添加错误回复失败: {inner_e}")

# 允许的文件扩展名
ALLOWED_EXTENSIONS = {
    # 图片格式
    'png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'svg',
    # 文档格式
    'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'rtf',
    # 压缩包格式
    'zip', 'tar', 'gz', 'rar', '7z', 'bz2',
    # 其他格式
    'csv', 'json', 'xml', 'log'
}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@ticket_bp.route('/')
def index():
    """工单系统首页"""
    if not session.get('username'):
        return redirect(url_for('main.index'))
    
    # 获取所有工单
    tickets = db.get_all_tickets()
    
    # 获取已发布的黑板报
    bulletins = db.get_bulletins(published_only=True)
    
    return render_template('ticket/index.html', tickets=tickets, bulletins=bulletins)

@ticket_bp.route('/create', methods=['GET', 'POST'])
def create():
    """创建工单"""
    if not session.get('username'):
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description', '')
        content_html = request.form.get('content_html', '')
        priority = request.form.get('priority', 'medium')
        
        # 验证内容不为空
        if not description.strip() and not content_html.strip():
            return render_template('ticket/create.html', error='请填写内容')
        
        # 处理文件上传
        files_info = []
        if 'files' in request.files:
            files = request.files.getlist('files')
            upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            
            for file in files:
                if file and file.filename and allowed_file(file.filename):
                    # 生成唯一文件名
                    original_name = file.filename
                    file_extension = original_name.rsplit('.', 1)[1].lower()
                    filename = str(uuid.uuid4()) + '.' + file_extension
                    file_path = os.path.join(upload_folder, filename)
                    file.save(file_path)
                    
                    # 获取文件大小
                    file_size = os.path.getsize(file_path)
                    
                    # 存储文件信息
                    file_info = {
                        'filename': filename,
                        'original_name': original_name,
                        'file_path': f'/static/uploads/{filename}',
                        'file_size': file_size,
                        'file_type': file_extension
                    }
                    files_info.append(file_info)
        
        files_json = json.dumps(files_info) if files_info else None
        
        success, result = db.create_ticket(
            title=title,
            description=description,
            content_html=content_html,
            files=files_json,
            creator_id=session['user_id'],
            priority=priority
        )
        
        if success:
            # 异步触发AI自动回复，避免阻塞用户界面
            import threading
            thread = threading.Thread(target=trigger_ai_reply, args=(result, title, description, content_html, files_info))
            thread.daemon = True  # 设置为守护线程
            thread.start()
            print(f"已启动AI回复线程，工单ID: {result}")
            return redirect(url_for('ticket.detail', ticket_id=result))
        else:
            return render_template('ticket/create.html', error=result)
    
    return render_template('ticket/create.html')

@ticket_bp.route('/<int:ticket_id>')
def detail(ticket_id):
    """工单详情"""
    if not session.get('username'):
        return redirect(url_for('main.index'))
    
    ticket = db.get_ticket_by_id(ticket_id)
    if not ticket:
        return redirect(url_for('ticket.index'))
    
    # 解析文件JSON数据
    if ticket['files']:
        try:
            ticket['files'] = json.loads(ticket['files'])
        except json.JSONDecodeError:
            ticket['files'] = []
    else:
        ticket['files'] = []
    
    # 解析回复中的文件JSON数据
    for reply in ticket['replies']:
        if reply['files']:
            try:
                reply['files'] = json.loads(reply['files'])
            except json.JSONDecodeError:
                reply['files'] = []
        else:
            reply['files'] = []
    
    return render_template('ticket/detail.html', ticket=ticket)

@ticket_bp.route('/<int:ticket_id>/reply', methods=['POST'])
def reply(ticket_id):
    """回复工单"""
    if not session.get('username'):
        return jsonify({'success': False, 'message': '请先登录'})
    
    content = request.form.get('content', '')
    content_html = request.form.get('content_html', '')
    
    print(f"接收到的content: '{content}'")
    print(f"接收到的content_html: '{content_html}'")
    
    if not content.strip() and not content_html.strip():
        return jsonify({'success': False, 'message': '回复内容不能为空'})
    
    # 处理文件上传
    files_info = []
    if 'files' in request.files:
        files = request.files.getlist('files')
        upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
        os.makedirs(upload_folder, exist_ok=True)
        
        for file in files:
            if file and file.filename and allowed_file(file.filename):
                # 生成唯一文件名
                original_name = file.filename
                file_extension = original_name.rsplit('.', 1)[1].lower()
                filename = str(uuid.uuid4()) + '.' + file_extension
                file_path = os.path.join(upload_folder, filename)
                file.save(file_path)
                
                # 获取文件大小
                file_size = os.path.getsize(file_path)
                
                # 存储文件信息
                file_info = {
                    'filename': filename,
                    'original_name': original_name,
                    'file_path': f'/static/uploads/{filename}',
                    'file_size': file_size,
                    'file_type': file_extension
                }
                files_info.append(file_info)
    
    files_json = json.dumps(files_info) if files_info else None
    
    success = db.add_ticket_reply(
        ticket_id=ticket_id,
        content=content,
        content_html=content_html,
        files=files_json,
        author_id=session['user_id']
    )
    
    if success:
        return jsonify({'success': True, 'message': '回复成功'})
    else:
        return jsonify({'success': False, 'message': '回复失败'})

@ticket_bp.route('/reply/<int:reply_id>/rate', methods=['POST'])
def rate_reply(reply_id):
    """评价回复（教师和学生都可以）"""
    if session.get('role') not in ['teacher', 'student']:
        return jsonify({'success': False, 'message': '权限不足'})
    
    rating = int(request.form.get('rating'))
    
    if not (1 <= rating <= 5):
        return jsonify({'success': False, 'message': '评分必须在1-5之间'})
    
    success = db.rate_ticket_reply(reply_id, rating)
    
    if success:
        return jsonify({'success': True, 'message': '评价成功'})
    else:
        return jsonify({'success': False, 'message': '评价失败'})

@ticket_bp.route('/<int:ticket_id>/close', methods=['POST'])
def close_ticket(ticket_id):
    """关闭工单（仅教师）"""
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    success = db.close_ticket(ticket_id)
    
    if success:
        return jsonify({'success': True, 'message': '工单已关闭'})
    else:
        return jsonify({'success': False, 'message': '关闭失败'})

@ticket_bp.route('/<int:ticket_id>/delete', methods=['POST'])
def delete_ticket(ticket_id):
    """删除工单（仅itmgr用户）"""
    if session.get('username') != 'itmgr':
        return jsonify({'success': False, 'message': '权限不足，只有itmgr用户可以删除工单'})
    
    success = db.delete_ticket(ticket_id)
    
    if success:
        return jsonify({'success': True, 'message': '工单已删除'})
    else:
        return jsonify({'success': False, 'message': '删除失败'})

@ticket_bp.route('/upload-image', methods=['POST'])
def upload_image():
    """上传图片到富文本编辑器"""
    if not session.get('username'):
        return jsonify({'success': False, 'message': '请先登录'})
    
    if 'image' not in request.files:
        return jsonify({'success': False, 'message': '没有选择图片'})
    
    file = request.files['image']
    if file and file.filename and allowed_file(file.filename):
        upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
        os.makedirs(upload_folder, exist_ok=True)
        
        # 生成唯一文件名
        filename = str(uuid.uuid4()) + '.' + file.filename.rsplit('.', 1)[1].lower()
        file_path = os.path.join(upload_folder, filename)
        file.save(file_path)
        
        image_url = f'/static/uploads/{filename}'
        return jsonify({'success': True, 'url': image_url})
    else:
        return jsonify({'success': False, 'message': '文件格式不支持'})
