from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from database import db
import json

qa_bp = Blueprint('qa', __name__, url_prefix='/qa')

@qa_bp.route('/')
def index():
    """问答系统首页"""
    if not session.get('username'):
        flash('请先登录', 'error')
        return redirect(url_for('main.login'))
    
    # 根据用户角色显示不同内容
    if session.get('role') == 'teacher':
        # 教师：显示自己创建的活动
        activities = db.get_qa_activities(creator_id=session.get('user_id'))
        return render_template('qa/teacher_index.html', activities=activities)
    else:
        # 学生：显示自己班级的活动（包括已结束的，用于显示倒计时）
        activities = db.get_qa_activities(class_name=session.get('class_name'))
        leaderboard = db.get_qa_leaderboard(session.get('class_name'))
        return render_template('qa/student_index.html', activities=activities, leaderboard=leaderboard)

@qa_bp.route('/create', methods=['GET', 'POST'])
def create():
    """创建问答活动（仅教师）"""
    if session.get('role') != 'teacher':
        flash('只有教师可以创建问答活动', 'error')
        return redirect(url_for('qa.index'))
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        question_type = request.form.get('question_type', 'choice')
        question_text = request.form.get('question_text', '').strip()
        reward_stars = int(request.form.get('reward_stars', 1))
        time_limit = int(request.form.get('time_limit', 60))
        class_name = request.form.get('class_name', '').strip()
        
        # 详细的输入验证
        if not title:
            flash('活动标题不能为空', 'error')
            return render_template('qa/create.html', classes=db.get_all_classes(), default_title=f"第{len(db.get_qa_activities(creator_id=session.get('user_id'))) + 1}次问答/抢答")
        
        if not question_text:
            flash('题目内容不能为空', 'error')
            return render_template('qa/create.html', classes=db.get_all_classes(), default_title=f"第{len(db.get_qa_activities(creator_id=session.get('user_id'))) + 1}次问答/抢答")
        
        if not class_name:
            flash('请选择面向班级', 'error')
            return render_template('qa/create.html', classes=db.get_all_classes(), default_title=f"第{len(db.get_qa_activities(creator_id=session.get('user_id'))) + 1}次问答/抢答")
        
        # 合并标题和题目内容
        question_content = f"【{title}】\n\n题目：{question_text}"
        
        # 处理选择题选项
        options = ''
        correct_answer = ''
        if question_type == 'choice':
            options_list = []
            for i in range(1, 5):  # A、B、C、D四个选项
                option = request.form.get(f'option_{i}', '').strip()
                if not option:
                    flash(f'选项{chr(64+i)}不能为空', 'error')
                    return render_template('qa/create.html', classes=db.get_all_classes(), default_title=f"第{len(db.get_qa_activities(creator_id=session.get('user_id'))) + 1}次问答/抢答")
                options_list.append(option)
            
            options = json.dumps(options_list)
            
            # 处理多选答案
            correct_answers = request.form.getlist('correct_answer')
            if not correct_answers:
                flash('请选择至少一个正确答案', 'error')
                return render_template('qa/create.html', classes=db.get_all_classes(), default_title=f"第{len(db.get_qa_activities(creator_id=session.get('user_id'))) + 1}次问答/抢答")
            
            # 将多选答案转换为逗号分隔的字符串
            correct_answer = ','.join(sorted(correct_answers))
        
        # 创建活动
        try:
            activity_id = db.create_qa_activity(
                question_content=question_content,
                question_type=question_type,
                correct_answer=correct_answer,
                options=options,
                reward_stars=reward_stars,
                time_limit=time_limit,
                class_name=class_name,
                creator_id=session.get('user_id')
            )
            
            if activity_id:
                # 直接发布活动
                success = db.start_qa_activity(activity_id, session.get('user_id'))
                if success:
                    flash('问答活动发布成功，学生现在可以看到并参与！', 'success')
                    return redirect(url_for('qa.index'))
                else:
                    flash('问答活动创建成功，但发布失败', 'warning')
                    return redirect(url_for('qa.edit', activity_id=activity_id))
            else:
                flash('问答活动创建失败：未知错误', 'error')
                
        except ValueError as e:
            flash(f'问答活动创建失败：{str(e)}', 'error')
        except Exception as e:
            flash(f'问答活动创建失败：系统错误 - {str(e)}', 'error')
    
    # 获取当前教师创建的活动数量，用于生成默认标题
    activities = db.get_qa_activities(creator_id=session.get('user_id'))
    activity_count = len(activities) + 1
    
    return render_template('qa/create.html', classes=db.get_all_classes(), default_title=f"第{activity_count}次问答/抢答")

@qa_bp.route('/<int:activity_id>/edit', methods=['GET', 'POST'])
def edit(activity_id):
    """编辑问答活动（仅教师）"""
    if session.get('role') != 'teacher':
        flash('只有教师可以编辑问答活动', 'error')
        return redirect(url_for('qa.index'))
    
    activity = db.get_qa_activity_by_id(activity_id)
    if not activity:
        flash('问答活动不存在', 'error')
        return redirect(url_for('qa.index'))
    
    if activity['creator_id'] != session.get('user_id'):
        flash('您只能编辑自己创建的问答活动', 'error')
        return redirect(url_for('qa.index'))
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        question_type = request.form.get('question_type', 'choice')
        question_text = request.form.get('question_text', '').strip()
        reward_stars = int(request.form.get('reward_stars', 1))
        time_limit = int(request.form.get('time_limit', 60))
        class_name = request.form.get('class_name', '').strip()
        
        if not title or not question_text or not class_name:
            flash('标题、题目内容和班级不能为空', 'error')
            return render_template('qa/edit.html', activity=activity, classes=db.get_all_classes())
        
        # 合并标题和题目内容
        question_content = f"【{title}】\n\n题目：{question_text}"
        
        # 处理选择题选项
        options = ''
        correct_answer = ''
        if question_type == 'choice':
            options_list = []
            for i in range(1, 5):  # A、B、C、D四个选项
                option = request.form.get(f'option_{i}', '').strip()
                if not option:
                    flash(f'选项{chr(64+i)}不能为空', 'error')
                    return render_template('qa/edit.html', activity=activity, classes=db.get_all_classes())
                options_list.append(option)
            
            options = json.dumps(options_list)
            
            # 处理多选答案
            correct_answers = request.form.getlist('correct_answer')
            if not correct_answers:
                flash('请选择至少一个正确答案', 'error')
                return render_template('qa/edit.html', activity=activity, classes=db.get_all_classes())
            
            # 将多选答案转换为逗号分隔的字符串
            correct_answer = ','.join(sorted(correct_answers))
        
        # 更新活动
        success = db.update_qa_activity(
            activity_id=activity_id,
            question_content=question_content,
            question_type=question_type,
            correct_answer=correct_answer,
            options=options,
            reward_stars=reward_stars,
            time_limit=time_limit,
            class_name=class_name,
            creator_id=session.get('user_id')
        )
        
        if success:
            flash('问答活动更新成功', 'success')
            return redirect(url_for('qa.edit', activity_id=activity_id))
        else:
            flash('问答活动更新失败', 'error')
    
    # 解析现有活动的问题内容，提取标题
    question_content = activity.get('question_content', '')
    default_title = "第1次问答/抢答"  # 默认值
    
    # 尝试从问题内容中提取标题
    if question_content.startswith('【') and '】' in question_content:
        try:
            title_end = question_content.index('】')
            default_title = question_content[1:title_end]
        except:
            pass
    
    return render_template('qa/edit.html', activity=activity, classes=db.get_all_classes(), default_title=default_title)

@qa_bp.route('/<int:activity_id>/start', methods=['POST'])
def start(activity_id):
    """开始问答活动（仅教师）"""
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '只有教师可以开始问答活动'})
    
    activity = db.get_qa_activity_by_id(activity_id)
    if not activity:
        return jsonify({'success': False, 'message': '问答活动不存在'})
    
    if activity['creator_id'] != session.get('user_id'):
        return jsonify({'success': False, 'message': '您只能开始自己创建的问答活动'})
    
    success = db.start_qa_activity(activity_id, session.get('user_id'))
    
    if success:
        return jsonify({'success': True, 'message': '问答活动已开始'})
    else:
        return jsonify({'success': False, 'message': '开始问答活动失败'})

@qa_bp.route('/<int:activity_id>/finish', methods=['POST'])
def finish(activity_id):
    """结束问答活动（仅教师）"""
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '只有教师可以结束问答活动'})
    
    activity = db.get_qa_activity_by_id(activity_id)
    if not activity:
        return jsonify({'success': False, 'message': '问答活动不存在'})
    
    if activity['creator_id'] != session.get('user_id'):
        return jsonify({'success': False, 'message': '您只能结束自己创建的问答活动'})
    
    success = db.finish_qa_activity(activity_id, session.get('user_id'))
    
    if success:
        return jsonify({'success': True, 'message': '问答活动已结束'})
    else:
        return jsonify({'success': False, 'message': '结束问答活动失败'})

@qa_bp.route('/<int:activity_id>/participate', methods=['GET', 'POST'])
def participate(activity_id):
    """参与问答活动（仅学生）"""
    if session.get('role') != 'student':
        flash('只有学生可以参与问答活动', 'error')
        return redirect(url_for('qa.index'))
    
    activity = db.get_qa_activity_by_id(activity_id)
    if not activity:
        flash('问答活动不存在', 'error')
        return redirect(url_for('qa.index'))
    
    if activity['class_name'] != session.get('class_name'):
        flash('您不能参与其他班级的问答活动', 'error')
        return redirect(url_for('qa.index'))
    
    if activity['status'] != 'active':
        flash('问答活动未开始或已结束', 'error')
        return redirect(url_for('qa.index'))
    
    if request.method == 'POST':
        if activity['question_type'] == 'choice':
            # 处理多选答案
            answers = request.form.getlist('answer')
            if not answers:
                flash('请选择至少一个答案', 'error')
                return render_template('qa/participate.html', activity=activity)
            answer = ','.join(sorted(answers))
        else:
            # 处理开放式抢答题（不需要答案内容，只记录抢答时间）
            answer = request.form.get('answer', '').strip()
            # 开放式抢答题不需要验证答案内容，允许空答案
        
        success = db.submit_qa_response(activity_id, session.get('user_id'), answer)
        
        if success:
            if activity['question_type'] == 'choice':
                flash('答案提交成功', 'success')
            else:
                flash('抢答成功！系统已记录您的抢答时间', 'success')
            return redirect(url_for('qa.result', activity_id=activity_id))
        else:
            flash('提交失败', 'error')
    
    return render_template('qa/participate.html', activity=activity)

@qa_bp.route('/<int:activity_id>/result')
def result(activity_id):
    """查看问答结果"""
    if not session.get('username'):
        flash('请先登录', 'error')
        return redirect(url_for('main.login'))
    
    activity = db.get_qa_activity_by_id(activity_id)
    if not activity:
        flash('问答活动不存在', 'error')
        return redirect(url_for('qa.index'))
    
    # 获取用户自己的回答
    responses = db.get_qa_responses(activity_id)
    user_response = None
    user_rank = None
    
    for i, response in enumerate(responses):
        if response['student_id'] == session.get('user_id'):
            user_response = response
            user_rank = i + 1  # 排位从1开始
            break
    
    return render_template('qa/result.html', activity=activity, user_response=user_response, user_rank=user_rank)

@qa_bp.route('/<int:activity_id>/responses')
def responses(activity_id):
    """查看问答活动的所有回答（仅教师）"""
    if session.get('role') != 'teacher':
        flash('只有教师可以查看回答详情', 'error')
        return redirect(url_for('qa.index'))
    
    activity = db.get_qa_activity_by_id(activity_id)
    if not activity:
        flash('问答活动不存在', 'error')
        return redirect(url_for('qa.index'))
    
    if activity['creator_id'] != session.get('user_id'):
        flash('您只能查看自己创建的问答活动的回答', 'error')
        return redirect(url_for('qa.index'))
    
    responses = db.get_qa_responses(activity_id)
    return render_template('qa/responses.html', activity=activity, responses=responses)

@qa_bp.route('/response/<int:response_id>/rate', methods=['POST'])
def rate_response(response_id):
    """给抢答评价星星（仅教师）"""
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '只有教师可以给抢答评价'})
    
    try:
        data = request.get_json()
        stars = data.get('stars', 0)
        
        if not stars or stars < 1 or stars > 5:
            return jsonify({'success': False, 'message': '星星数量必须在1-5之间'})
        
        # 获取回答信息
        conn = db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT qr.*, qa.creator_id, qa.question_type
            FROM qa_responses qr
            JOIN qa_activities qa ON qr.activity_id = qa.id
            WHERE qr.id = ?
        ''', (response_id,))
        
        response_data = cursor.fetchone()
        if not response_data:
            return jsonify({'success': False, 'message': '回答不存在'})
        
        # 检查是否是教师创建的活动
        if response_data['creator_id'] != session.get('user_id'):
            return jsonify({'success': False, 'message': '您只能评价自己创建的活动'})
        
        # 检查是否是开放式抢答题
        if response_data['question_type'] != 'open':
            return jsonify({'success': False, 'message': '只能给开放式抢答题评价'})
        
        # 更新星星数量
        cursor.execute('''
            UPDATE qa_responses 
            SET stars_earned = ?
            WHERE id = ?
        ''', (stars, response_id))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': '评价成功'})
        
    except Exception as e:
        print(f"评价抢答失败: {e}")
        return jsonify({'success': False, 'message': '评价失败：系统错误'})

@qa_bp.route('/<int:activity_id>/delete', methods=['POST'])
def delete(activity_id):
    """删除问答活动（仅教师）"""
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '只有教师可以删除问答活动'})
    
    activity = db.get_qa_activity_by_id(activity_id)
    if not activity:
        return jsonify({'success': False, 'message': '问答活动不存在'})
    
    if activity['creator_id'] != session.get('user_id'):
        return jsonify({'success': False, 'message': '您只能删除自己创建的问答活动'})
    
    success = db.delete_qa_activity(activity_id, session.get('user_id'))
    
    if success:
        return jsonify({'success': True, 'message': '问答活动删除成功'})
    else:
        return jsonify({'success': False, 'message': '删除问答活动失败'})
