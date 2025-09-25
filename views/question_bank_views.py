#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify, send_file
from database import db
import json
import io
import datetime

question_bank_bp = Blueprint('question_bank', __name__, url_prefix='/question_bank')

@question_bank_bp.route('/')
def index():
    """题库管理首页"""
    if not session.get('username'):
        flash('请先登录', 'error')
        return redirect(url_for('main.login'))
    
    if session.get('role') not in ['teacher', 'itmgr']:
        flash('只有教师和管理员可以管理题库', 'error')
        return redirect(url_for('main.index'))
    
    # 获取筛选条件
    question_type = request.args.get('type', '')
    class_name = request.args.get('class', '')
    
    # 获取题库题目
    questions = db.get_questions(
        creator_id=session.get('user_id'),
        question_type=question_type if question_type else None,
        class_name=class_name if class_name else None
    )
    
    # 获取班级列表
    classes = db.get_all_classes()
    
    return render_template('question_bank/index.html', 
                         questions=questions, 
                         classes=classes,
                         current_type=question_type,
                         current_class=class_name)

@question_bank_bp.route('/create')
def create():
    """创建题库题目"""
    if not session.get('username'):
        flash('请先登录', 'error')
        return redirect(url_for('main.login'))
    
    if session.get('role') not in ['teacher', 'itmgr']:
        flash('只有教师和管理员可以创建题库题目', 'error')
        return redirect(url_for('main.index'))
    
    classes = db.get_all_classes()
    return render_template('question_bank/create.html', classes=classes)

@question_bank_bp.route('/create', methods=['POST'])
def create_post():
    """创建题库题目提交"""
    if not session.get('username'):
        flash('请先登录', 'error')
        return redirect(url_for('main.login'))
    
    if session.get('role') not in ['teacher', 'itmgr']:
        flash('只有教师和管理员可以创建题库题目', 'error')
        return redirect(url_for('main.index'))
    
    title = request.form.get('title', '').strip()
    question_content = request.form.get('question_content', '').strip()
    question_type = request.form.get('question_type', 'open')
    class_name = request.form.get('class_name', '').strip()
    reward_stars = int(request.form.get('reward_stars', 1))
    time_limit = int(request.form.get('time_limit', 60))
    
    if not title or not question_content:
        flash('标题和题目内容不能为空', 'error')
        return redirect(url_for('question_bank.create'))
    
    correct_answer = ''
    options = ''
    
    if question_type == 'choice':
        # 处理选择题
        options_list = []
        for i in range(1, 5):  # A、B、C、D四个选项
            option = request.form.get(f'option_{i}', '').strip()
            if not option:
                flash(f'选项{chr(64+i)}不能为空', 'error')
                return redirect(url_for('question_bank.create'))
            options_list.append(option)
        
        options = json.dumps(options_list)
        
        # 处理多选答案
        correct_answers = request.form.getlist('correct_answer')
        if not correct_answers:
            flash('请选择至少一个正确答案', 'error')
            return redirect(url_for('question_bank.create'))
        
        # 将多选答案转换为逗号分隔的字符串
        correct_answer = ','.join(sorted(correct_answers))
    
    # 创建题目
    question_id = db.create_question(
        title=title,
        question_content=question_content,
        question_type=question_type,
        correct_answer=correct_answer,
        options=options,
        reward_stars=reward_stars,
        time_limit=time_limit,
        class_name=class_name,
        creator_id=session.get('user_id')
    )
    
    if question_id:
        flash('题库题目创建成功', 'success')
        return redirect(url_for('question_bank.index'))
    else:
        flash('题库题目创建失败', 'error')
        return redirect(url_for('question_bank.create'))

@question_bank_bp.route('/<int:question_id>/use')
def use_question(question_id):
    """使用题库题目创建问答活动"""
    if not session.get('username'):
        flash('请先登录', 'error')
        return redirect(url_for('main.login'))
    
    if session.get('role') not in ['teacher', 'itmgr']:
        flash('只有教师和管理员可以使用题库题目', 'error')
        return redirect(url_for('main.index'))
    
    question = db.get_question_by_id(question_id)
    if not question:
        flash('题库题目不存在', 'error')
        return redirect(url_for('question_bank.index'))
    
    # 构建重定向URL，包含题目参数
    import urllib.parse
    
    params = {
        'title': question['title'],
        'question_content': question['question_content'],
        'question_type': question['question_type'],
        'correct_answer': question['correct_answer'],
        'options': question['options'] or '',
        'reward_stars': str(question['reward_stars']),
        'time_limit': str(question['time_limit']),
        'class_name': question['class_name'] or ''
    }
    
    # 编码参数
    encoded_params = {}
    for key, value in params.items():
        encoded_params[key] = urllib.parse.quote(str(value))
    
    query_string = urllib.parse.urlencode(encoded_params)
    redirect_url = f"{url_for('qa.create')}?{query_string}"
    
    return redirect(redirect_url)

@question_bank_bp.route('/<int:question_id>/edit')
def edit(question_id):
    """编辑题库题目"""
    if not session.get('username'):
        flash('请先登录', 'error')
        return redirect(url_for('main.login'))
    
    if session.get('role') not in ['teacher', 'itmgr']:
        flash('只有教师和管理员可以编辑题库题目', 'error')
        return redirect(url_for('main.index'))
    
    question = db.get_question_by_id(question_id)
    if not question:
        flash('题库题目不存在', 'error')
        return redirect(url_for('question_bank.index'))
    
    if question['creator_id'] != session.get('user_id'):
        flash('您只能编辑自己创建的题库题目', 'error')
        return redirect(url_for('question_bank.index'))
    
    classes = db.get_all_classes()
    return render_template('question_bank/edit.html', question=question, classes=classes)

@question_bank_bp.route('/<int:question_id>/edit', methods=['POST'])
def edit_post(question_id):
    """编辑题库题目提交"""
    if not session.get('username'):
        flash('请先登录', 'error')
        return redirect(url_for('main.login'))
    
    if session.get('role') not in ['teacher', 'itmgr']:
        flash('只有教师和管理员可以编辑题库题目', 'error')
        return redirect(url_for('main.index'))
    
    question = db.get_question_by_id(question_id)
    if not question:
        flash('题库题目不存在', 'error')
        return redirect(url_for('question_bank.index'))
    
    if question['creator_id'] != session.get('user_id'):
        flash('您只能编辑自己创建的题库题目', 'error')
        return redirect(url_for('question_bank.index'))
    
    title = request.form.get('title', '').strip()
    question_content = request.form.get('question_content', '').strip()
    question_type = request.form.get('question_type', 'open')
    class_name = request.form.get('class_name', '').strip()
    reward_stars = int(request.form.get('reward_stars', 1))
    time_limit = int(request.form.get('time_limit', 60))
    
    if not title or not question_content:
        flash('标题和题目内容不能为空', 'error')
        return redirect(url_for('question_bank.edit', question_id=question_id))
    
    correct_answer = ''
    options = ''
    
    if question_type == 'choice':
        # 处理选择题
        options_list = []
        for i in range(1, 5):  # A、B、C、D四个选项
            option = request.form.get(f'option_{i}', '').strip()
            if not option:
                flash(f'选项{chr(64+i)}不能为空', 'error')
                return redirect(url_for('question_bank.edit', question_id=question_id))
            options_list.append(option)
        
        options = json.dumps(options_list)
        
        # 处理多选答案
        correct_answers = request.form.getlist('correct_answer')
        if not correct_answers:
            flash('请选择至少一个正确答案', 'error')
            return redirect(url_for('question_bank.edit', question_id=question_id))
        
        # 将多选答案转换为逗号分隔的字符串
        correct_answer = ','.join(sorted(correct_answers))
    
    # 更新题目
    success = db.update_question(
        question_id=question_id,
        title=title,
        question_content=question_content,
        question_type=question_type,
        correct_answer=correct_answer,
        options=options,
        reward_stars=reward_stars,
        time_limit=time_limit,
        class_name=class_name
    )
    
    if success:
        flash('题库题目更新成功', 'success')
        return redirect(url_for('question_bank.index'))
    else:
        flash('题库题目更新失败', 'error')
        return redirect(url_for('question_bank.edit', question_id=question_id))

@question_bank_bp.route('/<int:question_id>/delete', methods=['POST'])
def delete(question_id):
    """删除题库题目"""
    if not session.get('username'):
        flash('请先登录', 'error')
        return redirect(url_for('main.login'))
    
    if session.get('role') not in ['teacher', 'itmgr']:
        flash('只有教师和管理员可以删除题库题目', 'error')
        return redirect(url_for('main.index'))
    
    success = db.delete_question(question_id, session.get('user_id'))
    
    if success:
        flash('题库题目删除成功', 'success')
    else:
        flash('题库题目删除失败', 'error')
    
    return redirect(url_for('question_bank.index'))

@question_bank_bp.route('/export')
def export():
    """导出题库题目"""
    if not session.get('username'):
        flash('请先登录', 'error')
        return redirect(url_for('main.login'))
    
    if session.get('role') not in ['teacher', 'itmgr']:
        flash('只有教师和管理员可以导出题库题目', 'error')
        return redirect(url_for('main.index'))
    
    # 获取筛选条件
    question_type = request.args.get('type', '')
    class_name = request.args.get('class', '')
    
    # 导出JSON数据
    json_data = db.export_questions_to_json(
        creator_id=session.get('user_id'),
        question_type=question_type if question_type else None,
        class_name=class_name if class_name else None
    )
    
    # 创建文件响应
    filename = f"question_bank_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    
    return send_file(
        io.BytesIO(json_data.encode('utf-8')),
        as_attachment=True,
        download_name=filename,
        mimetype='application/json'
    )

@question_bank_bp.route('/import', methods=['POST'])
def import_questions():
    """导入题库题目"""
    if not session.get('username'):
        flash('请先登录', 'error')
        return redirect(url_for('main.login'))
    
    if session.get('role') not in ['teacher', 'itmgr']:
        flash('只有教师和管理员可以导入题库题目', 'error')
        return redirect(url_for('main.index'))
    
    if 'file' not in request.files:
        flash('请选择要导入的文件', 'error')
        return redirect(url_for('question_bank.index'))
    
    file = request.files['file']
    if file.filename == '':
        flash('请选择要导入的文件', 'error')
        return redirect(url_for('question_bank.index'))
    
    if not file.filename.endswith('.json'):
        flash('只支持JSON格式的文件', 'error')
        return redirect(url_for('question_bank.index'))
    
    try:
        # 读取文件内容
        json_data = file.read().decode('utf-8')
        print(f"文件内容长度: {len(json_data)}")
        print(f"文件内容前100字符: {json_data[:100]}")
        
        # 导入题目
        imported_count = db.import_questions_from_json(json_data, session.get('user_id'))
        print(f"导入结果: {imported_count} 道题目")
        
        if imported_count > 0:
            flash(f'成功导入 {imported_count} 道题目', 'success')
        else:
            flash('没有导入任何题目，请检查文件格式', 'error')
        
    except Exception as e:
        print(f"导入题库题目失败: {e}")
        import traceback
        traceback.print_exc()
        flash(f'导入失败: {str(e)}', 'error')
    
    return redirect(url_for('question_bank.index'))


@question_bank_bp.route('/api/questions')
def api_questions():
    """API: 获取题库题目列表"""
    if not session.get('username'):
        return jsonify({'success': False, 'message': '请先登录'})
    
    if session.get('role') not in ['teacher', 'itmgr']:
        return jsonify({'success': False, 'message': '权限不足'})
    
    questions = db.get_questions(creator_id=session.get('user_id'))
    
    # 简化数据，只返回必要字段
    simplified_questions = []
    for question in questions:
        simplified_questions.append({
            'id': question['id'],
            'title': question['title'],
            'question_type': question['question_type']
        })
    
    return jsonify({
        'success': True,
        'questions': simplified_questions
    })

@question_bank_bp.route('/api/questions/<int:question_id>')
def api_question_detail(question_id):
    """API: 获取题库题目详情"""
    try:
        print(f"API请求: 获取题目详情，ID: {question_id}")
        print(f"用户信息: {session.get('username')}, 角色: {session.get('role')}, 用户ID: {session.get('user_id')}")
        
        if not session.get('username'):
            print("错误: 用户未登录")
            return jsonify({'success': False, 'message': '请先登录'})
        
        if session.get('role') not in ['teacher', 'itmgr']:
            print("错误: 用户权限不足")
            return jsonify({'success': False, 'message': '权限不足，只有教师和管理员可以访问'})
        
        question = db.get_question_by_id(question_id)
        if not question:
            print(f"错误: 题目不存在，ID: {question_id}")
            return jsonify({'success': False, 'message': '题目不存在'})
        
        print(f"题目信息: 创建者ID: {question['creator_id']}, 当前用户ID: {session.get('user_id')}")
        
        # 注释掉创建者检查，允许所有教师和管理员访问所有题目
        # if question['creator_id'] != session.get('user_id'):
        #     print("错误: 用户无权访问该题目")
        #     return jsonify({'success': False, 'message': '权限不足，只能访问自己创建的题目'})
        
        print(f"成功返回题目详情")
        return jsonify({
            'success': True,
            'question': question
        })
        
    except Exception as e:
        print(f"API错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'服务器错误: {str(e)}'})

@question_bank_bp.route('/delete_all', methods=['POST'])
def delete_all():
    """删除所有题库题目"""
    if not session.get('username'):
        flash('请先登录', 'error')
        return redirect(url_for('main.login'))
    
    if session.get('role') not in ['teacher', 'itmgr']:
        flash('只有教师和管理员可以删除题库', 'error')
        return redirect(url_for('question_bank.index'))
    
    try:
        # 获取当前用户的题目数量
        user_questions = db.get_questions(creator_id=session.get('user_id'))
        question_count = len(user_questions)
        
        if question_count == 0:
            flash('题库中没有任何题目', 'info')
            return redirect(url_for('question_bank.index'))
        
        # 删除所有题目
        conn = db.get_connection()
        cursor = conn.cursor()
        
        # 删除当前用户创建的所有题目
        cursor.execute('DELETE FROM question_bank WHERE creator_id = ?', (session.get('user_id'),))
        
        deleted_count = cursor.rowcount
        conn.commit()
        conn.close()
        
        flash(f'成功删除 {deleted_count} 道题目', 'success')
        
    except Exception as e:
        print(f"删除所有题库失败: {e}")
        import traceback
        traceback.print_exc()
        flash(f'删除失败: {str(e)}', 'error')
    
    return redirect(url_for('question_bank.index'))
