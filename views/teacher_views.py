from flask import render_template, request, redirect, url_for, session, flash, jsonify, make_response
from . import teacher_bp
from database import db
from datetime import datetime, timedelta
import csv
import io

@teacher_bp.route('/')
def dashboard():
    if session.get('role') != 'teacher':
        return redirect(url_for('main.index'))
    
    # 获取班级列表
    classes = db.get_classes()
    
    # 获取当前班级的学生信息
    current_class = request.args.get('class', classes[0]['class_name'] if classes else '')
    students = []
    if current_class:
        students = db.get_class_students(current_class)
    
    # 获取评价任务完成状况
    evaluation_tasks = []
    if current_class:
        evaluation_tasks = db.get_evaluation_tasks(current_class)
    
    return render_template('teacher_dashboard.html', 
                         classes=classes, 
                         current_class=current_class,
                         students=students,
                         evaluation_tasks=evaluation_tasks)

@teacher_bp.route('/import_students', methods=['POST'])
def import_students():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': '没有选择文件'})
    
    file = request.files['file']
    class_name = request.form.get('class')
    
    if file.filename == '':
        return jsonify({'success': False, 'message': '没有选择文件'})
    
    success, message = db.import_students(file, class_name)
    return jsonify({'success': success, 'message': message})

@teacher_bp.route('/get_class_students')
def get_class_students():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    class_name = request.args.get('class')
    if not class_name:
        return jsonify({'success': False, 'message': '班级参数缺失'})
    
    students = db.get_class_students(class_name)
    
    return jsonify({
        'success': True, 
        'students': [{'id': s['id'], 'username': s['username'], 'name': s['name']} for s in students]
    })

@teacher_bp.route('/get_ungrouped_students')
def get_ungrouped_students():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    class_name = request.args.get('class')
    if not class_name:
        return jsonify({'success': False, 'message': '班级参数缺失'})
    
    students = db.get_ungrouped_students(class_name)
    
    return jsonify({
        'success': True, 
        'students': [{'id': s['id'], 'username': s['username'], 'name': s['name']} for s in students]
    })

@teacher_bp.route('/get_student_details/<int:student_id>')
def get_student_details(student_id):
    """获取学生详情"""
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    conn = db.get_connection()
    try:
        # 获取学生基本信息
        student = conn.execute('''
            SELECT u.id, u.username, u.name, u.class_name, u.phone, g.group_name,
                   CASE WHEN gm.user_id IS NOT NULL THEN 1 ELSE 0 END as is_grouped,
                   COALESCE((
                       SELECT SUM(er.score * et.weight_percentage / 100)
                       FROM evaluation_results er
                       JOIN evaluation_tasks et ON er.task_id = et.id
                       WHERE er.evaluated_user_id = u.id AND et.class_name = u.class_name
                   ), 0) as total_score,
                   COALESCE((
                       SELECT SUM(tr.rating)
                       FROM ticket_replies tr
                       JOIN tickets t ON tr.ticket_id = t.id
                       WHERE tr.author_id = u.id AND tr.rating IS NOT NULL
                   ), 0) as ticket_stars
            FROM users u
            LEFT JOIN group_members gm ON u.id = gm.user_id
            LEFT JOIN groups g ON gm.group_id = g.id
            WHERE u.id = ? AND u.role = 'student'
        ''', (student_id,)).fetchone()
        
        if not student:
            return jsonify({'success': False, 'message': '学生不存在'})
        
        # 获取学生的评价任务得分详情
        evaluation_details_raw = conn.execute('''
            SELECT et.task_name, et.task_type, et.weight_percentage,
                   er.score, er.created_at as evaluated_at, et.id as task_id
            FROM evaluation_results er
            JOIN evaluation_tasks et ON er.task_id = et.id
            WHERE er.evaluated_user_id = ? AND et.class_name = ?
            ORDER BY er.created_at DESC
        ''', (student_id, student['class_name'])).fetchall()
        
        # 为每个评价记录计算映射得分
        evaluation_details = []
        for detail in evaluation_details_raw:
            detail_dict = dict(detail)
            mapped_score = db.get_student_mapped_score(student_id, detail['task_id'])
            detail_dict['mapped_score'] = mapped_score if mapped_score is not None else 0
            evaluation_details.append(detail_dict)
        
        # 获取学生给其他同学的评价情况
        evaluation_given = conn.execute('''
            SELECT et.task_name, et.task_type, et.weight_percentage,
                   COUNT(er.id) as evaluations_count,
                   AVG(er.score) as avg_score_given,
                   MIN(er.created_at) as first_evaluation,
                   MAX(er.created_at) as last_evaluation
            FROM evaluation_results er
            JOIN evaluation_tasks et ON er.task_id = et.id
            WHERE er.evaluator_id = ? AND et.class_name = ?
            GROUP BY et.id, et.task_name, et.task_type, et.weight_percentage
            ORDER BY er.created_at DESC
        ''', (student_id, student['class_name'])).fetchall()
        
        # 获取学生给其他同学评价的详细列表
        evaluation_given_details = conn.execute('''
            SELECT et.task_name, et.task_type,
                   u.name as evaluated_student_name, u.username as evaluated_student_username,
                   g.group_name as evaluated_student_group,
                   er.score, er.created_at as evaluation_time
            FROM evaluation_results er
            JOIN evaluation_tasks et ON er.task_id = et.id
            JOIN users u ON er.evaluated_user_id = u.id
            LEFT JOIN group_members gm ON u.id = gm.user_id
            LEFT JOIN groups g ON gm.group_id = g.id
            WHERE er.evaluator_id = ? AND et.class_name = ?
            ORDER BY er.created_at DESC
        ''', (student_id, student['class_name'])).fetchall()
        
        conn.close()
        
        return jsonify({
            'success': True,
            'student': dict(student),
            'evaluation_details': [dict(detail) for detail in evaluation_details],
            'evaluation_given': [dict(eval_given) for eval_given in evaluation_given],
            'evaluation_given_details': [dict(detail) for detail in evaluation_given_details]
        })
        
    except Exception as e:
        conn.close()
        print(f"获取学生详情失败: {e}")
        return jsonify({'success': False, 'message': f'获取学生详情失败: {str(e)}'})

@teacher_bp.route('/delete_class', methods=['POST'])
def delete_class():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    data = request.get_json()
    class_name = data.get('class_name')
    
    if not class_name:
        return jsonify({'success': False, 'message': '班级名称不能为空'})
    
    success, message = db.delete_class(class_name)
    return jsonify({'success': success, 'message': message})


@teacher_bp.route('/create_groups', methods=['POST'])
def create_groups():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    data = request.get_json()
    class_name = data.get('class_name')
    group_count = data.get('group_count')
    leaders = data.get('leaders')
    
    if not all([class_name, group_count, leaders]):
        return jsonify({'success': False, 'message': '参数不完整'})
    
    success, message = db.create_groups(class_name, group_count, leaders)
    return jsonify({'success': success, 'message': message})

@teacher_bp.route('/create_evaluation', methods=['POST'])
def create_evaluation():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    data = request.get_json()
    task_name = data.get('task_name')
    class_name = data.get('class_name')
    task_type = data.get('task_type')  # 'inter_group' or 'intra_group'
    weight_percentage = data.get('weight_percentage')
    duration = data.get('duration', 30)  # 默认30分钟
    
    success, message = db.create_evaluation_task(task_name, class_name, task_type, weight_percentage, duration)
    return jsonify({'success': success, 'message': message})

@teacher_bp.route('/start_grouping', methods=['POST'])
def start_grouping():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    data = request.get_json()
    class_name = data.get('class_name')
    
    conn = db.get_connection()
    
    # 获取第一个小组（A组）的组长
    first_group = conn.execute('''
        SELECT id, leader_id FROM groups 
        WHERE class_name = ? 
        ORDER BY group_name 
        LIMIT 1
    ''', (class_name,)).fetchone()
    
    if not first_group or not first_group['leader_id']:
        conn.close()
        return jsonify({'success': False, 'message': '没有找到小组或组长'})
    
    # 更新分组状态，设置第一个选择者为A组组长
    conn.execute('''
        INSERT INTO grouping_status (class_name, status, deadline, current_group_id, current_selector_id)
        VALUES (?, 'active', ?, ?, ?)
    ''', (class_name, datetime.now() + timedelta(minutes=1), 
          first_group['id'], first_group['leader_id']))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': '分组已开始，A组组长开始选择'})

@teacher_bp.route('/reset_groups', methods=['POST'])
def reset_groups():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    data = request.get_json()
    class_name = data.get('class_name')
    
    conn = db.get_connection()
    
    try:
        # 先删除小组成员关系
        conn.execute('''
            DELETE FROM group_members 
            WHERE group_id IN (
                SELECT id FROM groups WHERE class_name = ?
            )
        ''', (class_name,))
        
        # 然后删除小组
        conn.execute('DELETE FROM groups WHERE class_name = ?', (class_name,))
        
        # 最后删除分组状态
        conn.execute('DELETE FROM grouping_status WHERE class_name = ?', (class_name,))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': '分组已重置，所有同学状态为待分组'})
        
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'success': False, 'message': f'重置失败: {str(e)}'})

@teacher_bp.route('/get_grouping_info')
def get_grouping_info():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    class_name = request.args.get('class')
    if not class_name:
        return jsonify({'success': False, 'message': '班级参数缺失'})
    
    conn = db.get_connection()
    
    # 获取分组状态
    grouping_status = conn.execute('''
        SELECT * FROM grouping_status 
        WHERE class_name = ? 
        ORDER BY created_at DESC 
        LIMIT 1
    ''', (class_name,)).fetchone()
    
    result = {
        'success': True,
        'status': 'inactive',
        'deadline': None,
        'current_selector_id': None,
        'current_selector_name': None,
        'current_group_name': None
    }
    
    if grouping_status:
        result['status'] = grouping_status['status']
        result['deadline'] = grouping_status['deadline']
        
        # 根据分组状态获取当前选择者信息
        if grouping_status['status'] == 'active':
            # 分组进行中，获取下一个选择者
            next_selector = db.get_next_selector(class_name)
            if next_selector:
                result['current_selector_id'] = next_selector['selector_id']
                result['current_selector_name'] = next_selector['selector_name']
                result['current_group_name'] = next_selector['group_name']
        elif grouping_status['status'] == 'completed':
            # 检查是否真的所有同学都已分组
            total_students = conn.execute('''
                SELECT COUNT(*) as total FROM users 
                WHERE class_name = ? AND role = 'student'
            ''', (class_name,)).fetchone()
            
            grouped_students = conn.execute('''
                SELECT COUNT(DISTINCT gm.user_id) as grouped FROM group_members gm
                JOIN groups g ON gm.group_id = g.id
                JOIN users u ON gm.user_id = u.id
                WHERE g.class_name = ? AND u.role = 'student'
            ''', (class_name,)).fetchone()
            
            if total_students['total'] == grouped_students['grouped'] and total_students['total'] > 0:
                # 所有同学都已分组，显示完成状态
                result['current_selector_name'] = '分组已完成'
                result['current_group_name'] = '所有小组'
            else:
                # 还有同学未分组，应该继续分组
                result['status'] = 'active'  # 重新激活分组状态
                # 获取下一个选择者
                next_selector = db.get_next_selector(class_name)
                if next_selector:
                    result['current_selector_id'] = next_selector['selector_id']
                    result['current_selector_name'] = next_selector['selector_name']
                    result['current_group_name'] = next_selector['group_name']
        else:
            # 其他状态，显示当前选择者（如果有的话）
            if grouping_status['current_selector_id']:
                selector = conn.execute('''
                    SELECT u.name FROM users u WHERE u.id = ?
                ''', (grouping_status['current_selector_id'],)).fetchone()
                
                group = conn.execute('''
                    SELECT group_name FROM groups WHERE id = ?
                ''', (grouping_status['current_group_id'],)).fetchone()
                
                if selector and group:
                    result['current_selector_name'] = selector['name']
                    result['current_group_name'] = group['group_name']
    
    conn.close()
    return jsonify(result)

@teacher_bp.route('/teacher_select_student', methods=['POST'])
def teacher_select_student():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    data = request.get_json()
    class_name = data.get('class_name')
    student_id = data.get('student_id')
    
    if not all([class_name, student_id]):
        return jsonify({'success': False, 'message': '参数不完整'})
    
    conn = db.get_connection()
    
    try:
        # 获取当前分组状态
        grouping_status = conn.execute('''
            SELECT * FROM grouping_status 
            WHERE class_name = ? AND status = 'active'
            ORDER BY created_at DESC 
            LIMIT 1
        ''', (class_name,)).fetchone()
        
        if not grouping_status:
            return jsonify({'success': False, 'message': '没有进行中的分组'})
        
        # 检查学生是否已经分组
        existing_group = conn.execute('''
            SELECT gm.group_id FROM group_members gm
            JOIN groups g ON gm.group_id = g.id
            WHERE gm.user_id = ? AND g.class_name = ?
        ''', (student_id, class_name)).fetchone()
        
        if existing_group:
            return jsonify({'success': False, 'message': '该学生已经分组'})
        
        # 获取当前小组
        current_group_id = grouping_status['current_group_id']
        if not current_group_id:
            return jsonify({'success': False, 'message': '没有当前选择的小组'})
        
        # 将学生加入当前小组
        conn.execute('''
            INSERT INTO group_members (group_id, user_id, member_order)
            VALUES (?, ?, (SELECT COALESCE(MAX(member_order), 0) + 1 FROM group_members WHERE group_id = ?))
        ''', (current_group_id, student_id, current_group_id))
        
        # 更新分组状态到下一个选择者
        next_selector = db.get_next_selector(class_name)
        if next_selector:
            # 重置倒计时：设置新的截止时间（当前时间 + 30秒）
            new_deadline = datetime.now() + timedelta(seconds=30)
            conn.execute('''
                UPDATE grouping_status 
                SET current_group_id = ?, current_selector_id = ?, deadline = ?
                WHERE id = ?
            ''', (next_selector['group_id'], next_selector['selector_id'], new_deadline, grouping_status['id']))
        else:
            # 如果没有下一个选择者，说明分组完成
            conn.execute('''
                UPDATE grouping_status 
                SET status = 'completed'
                WHERE id = ?
            ''', (grouping_status['id'],))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': '替选成功'})
        
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'success': False, 'message': f'替选失败: {str(e)}'})

@teacher_bp.route('/get_group_chain')
def get_group_chain():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    class_name = request.args.get('class')
    if not class_name:
        return jsonify({'success': False, 'message': '班级参数缺失'})
    
    conn = db.get_connection()
    
    # 获取所有小组及其成员信息
    groups = conn.execute('''
        SELECT g.id, g.group_name, g.leader_id
        FROM groups g
        WHERE g.class_name = ?
        ORDER BY g.group_name
    ''', (class_name,)).fetchall()
    
    result_groups = []
    
    for group in groups:
        # 获取小组成员，按加入顺序排列
        members = conn.execute('''
            SELECT u.id, u.name, gm.member_order,
                   CASE WHEN u.id = ? THEN 1 ELSE 0 END as is_leader
            FROM users u
            JOIN group_members gm ON u.id = gm.user_id
            WHERE gm.group_id = ?
            ORDER BY gm.member_order
        ''', (group['leader_id'], group['id'])).fetchall()
        
        # 检查当前选择者
        current_selector_id = conn.execute('''
            SELECT current_selector_id FROM grouping_status 
            WHERE class_name = ? AND status = 'active'
            ORDER BY created_at DESC LIMIT 1
        ''', (class_name,)).fetchone()
        
        members_list = []
        for member in members:
            is_current_selector = (current_selector_id and 
                                  current_selector_id['current_selector_id'] == member['id'])
            members_list.append({
                'id': member['id'],
                'name': member['name'],
                'is_leader': bool(member['is_leader']),
                'is_current_selector': is_current_selector
            })
        
        result_groups.append({
            'group_id': group['id'],
            'group_name': group['group_name'],
            'member_count': len(members_list),
            'members': members_list
        })
    
    conn.close()
    
    return jsonify({
        'success': True,
        'groups': result_groups
    })

@teacher_bp.route('/export_scores')
def export_scores():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    class_name = request.args.get('class')
    if not class_name:
        return jsonify({'success': False, 'message': '班级参数缺失'})
    
    scores = db.get_student_scores(class_name)
    
    # 创建DataFrame
    import pandas as pd
    from datetime import datetime
    
    df = pd.DataFrame([{
        '学号': score['username'],
        '姓名': score['name'],
        '班级': score['class_name'],
        '组间评价得分': round(score['inter_group_score'] or 0, 2),
        '组内评价得分': round(score['intra_group_score'] or 0, 2),
        '总分': round(score['total_score'] or 0, 2)
    } for score in scores])
    
    # 保存为Excel
    filename = f'成绩导出_{class_name}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    df.to_excel(filename, index=False)
    
    return jsonify({'success': True, 'filename': filename})

@teacher_bp.route('/create_evaluation_task', methods=['POST'])
def create_evaluation_task():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    data = request.get_json()
    task_name = data.get('task_name')
    class_name = data.get('class_name')
    task_type = data.get('task_type')
    weight_percentage = data.get('weight_percentage')
    deadline = data.get('deadline')
    
    if not all([task_name, class_name, task_type, weight_percentage]):
        return jsonify({'success': False, 'message': '参数不完整'})
    
    # 验证任务类型
    if task_type not in ['group_evaluation', 'peer_evaluation']:
        return jsonify({'success': False, 'message': '无效的任务类型'})
    
    # 验证权重百分比
    try:
        weight_percentage = float(weight_percentage)
        if weight_percentage <= 0 or weight_percentage > 100:
            return jsonify({'success': False, 'message': '权重百分比必须在0-100之间'})
    except ValueError:
        return jsonify({'success': False, 'message': '权重百分比必须是数字'})
    
    # 处理截止时间（现在deadline是ISO格式的字符串）
    deadline_datetime = None
    if deadline:
        try:
            deadline_datetime = datetime.fromisoformat(deadline.replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'success': False, 'message': '截止时间格式错误'})
    
    success, message = db.create_evaluation_task(
        task_name, class_name, task_type, weight_percentage, deadline_datetime
    )
    
    return jsonify({'success': success, 'message': message})

@teacher_bp.route('/get_evaluation_tasks', methods=['GET'])
def get_evaluation_tasks():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    class_name = request.args.get('class')
    if not class_name:
        return jsonify({'success': False, 'message': '班级参数缺失'})
    
    tasks = db.get_evaluation_tasks(class_name)
    
    return jsonify({
        'success': True,
        'tasks': [dict(task) for task in tasks]
    })

@teacher_bp.route('/delete_evaluation_task', methods=['POST'])
def delete_evaluation_task():
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    data = request.get_json()
    task_id = data.get('task_id')
    
    if not task_id:
        return jsonify({'success': False, 'message': '任务ID缺失'})
    
    conn = db.get_connection()
    
    try:
        # 删除评价结果
        conn.execute('DELETE FROM evaluation_results WHERE task_id = ?', (task_id,))
        
        # 删除评价任务
        conn.execute('DELETE FROM evaluation_tasks WHERE id = ?', (task_id,))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': '评价任务删除成功'})
        
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'success': False, 'message': f'删除失败: {str(e)}'})

@teacher_bp.route('/get_evaluation_task_details/<int:task_id>')
def get_evaluation_task_details(task_id):
    if session.get('role') != 'teacher':
        return jsonify({'success': False, 'message': '权限不足'})
    
    conn = db.get_connection()
    
    try:
        # 获取任务基本信息
        task = conn.execute('''
            SELECT * FROM evaluation_tasks WHERE id = ?
        ''', (task_id,)).fetchone()
        
        if not task:
            conn.close()
            return jsonify({'success': False, 'message': '任务不存在'})
        
        # 获取评价结果详情
        if task['task_type'] == 'group_evaluation':
            # 小组评价：获取所有小组的评价结果
            results = conn.execute('''
                SELECT 
                    u.name as evaluator_name,
                    u.username as evaluator_username,
                    g.group_name,
                    er.score,
                    er.created_at
                FROM evaluation_results er
                JOIN users u ON er.evaluator_id = u.id
                JOIN groups g ON er.evaluated_group_id = g.id
                WHERE er.task_id = ? AND u.role = 'student'
                ORDER BY g.group_name, u.name
            ''', (task_id,)).fetchall()
            
            # 按小组分组统计，按总分排序
            group_stats_raw = conn.execute('''
                SELECT 
                    g.group_name,
                    COUNT(er.id) as evaluation_count,
                    AVG(er.score) as avg_score,
                    SUM(er.score) as total_score
                FROM groups g
                LEFT JOIN evaluation_results er ON g.id = er.evaluated_group_id AND er.task_id = ?
                WHERE g.class_name = ?
                GROUP BY g.id, g.group_name
                ORDER BY total_score DESC, g.group_name
            ''', (task_id, task['class_name'])).fetchall()
            
            # 计算ABCD排名和映射分数
            group_stats = []
            total_groups = len(group_stats_raw)
            
            for i, stat in enumerate(group_stats_raw):
                stat_dict = dict(stat)
                
                # 根据排名计算ABCD等级
                if total_groups == 1:
                    rank_letter = 'A'
                    mapped_score = 100
                elif total_groups == 2:
                    rank_letter = 'A' if i == 0 else 'B'
                    mapped_score = 100 if i == 0 else 80
                elif total_groups == 3:
                    if i == 0:
                        rank_letter = 'A'
                        mapped_score = 100
                    elif i == 1:
                        rank_letter = 'B'
                        mapped_score = 80
                    else:
                        rank_letter = 'C'
                        mapped_score = 60
                else:  # 4个或更多小组
                    if i == 0:
                        rank_letter = 'A'
                        mapped_score = 100
                    elif i == 1:
                        rank_letter = 'B'
                        mapped_score = 80
                    elif i == 2:
                        rank_letter = 'C'
                        mapped_score = 60
                    else:
                        rank_letter = 'D'
                        mapped_score = 40
                
                stat_dict['rank_letter'] = rank_letter
                stat_dict['mapped_score'] = mapped_score
                
                # 计算加权分：权重 × 映射分数
                weight_percentage = task['weight_percentage'] if task['weight_percentage'] else 100
                weighted_score = mapped_score * (weight_percentage / 100)
                stat_dict['weighted_score'] = round(weighted_score, 2)
                
                group_stats.append(stat_dict)
            
        else:  # peer_evaluation
            # 组内互评：获取所有学生的评价结果
            results = conn.execute('''
                SELECT 
                    evaluator.name as evaluator_name,
                    evaluator.username as evaluator_username,
                    evaluated.name as evaluated_name,
                    evaluated.username as evaluated_username,
                    g.group_name,
                    er.score,
                    er.created_at
                FROM evaluation_results er
                JOIN users evaluator ON er.evaluator_id = evaluator.id
                JOIN users evaluated ON er.evaluated_user_id = evaluated.id
                JOIN group_members gm ON evaluated.id = gm.user_id
                JOIN groups g ON gm.group_id = g.id
                WHERE er.task_id = ? AND evaluator.role = 'student'
                ORDER BY g.group_name, evaluator.name, evaluated.name
            ''', (task_id,)).fetchall()
            
            # 按学生分组统计，按小组分组并按总分排序
            student_stats_raw = conn.execute('''
                SELECT 
                    u.name as student_name,
                    u.username as student_username,
                    g.group_name,
                    COUNT(er.id) as received_evaluations,
                    AVG(er.score) as avg_score,
                    SUM(er.score) as total_score
                FROM users u
                JOIN group_members gm ON u.id = gm.user_id
                JOIN groups g ON gm.group_id = g.id
                LEFT JOIN evaluation_results er ON u.id = er.evaluated_user_id AND er.task_id = ?
                WHERE u.class_name = ? AND u.role = 'student'
                GROUP BY u.id, u.name, u.username, g.group_name
                ORDER BY g.group_name, total_score DESC, u.name
            ''', (task_id, task['class_name'])).fetchall()
            
            # 按小组分组并计算百分比排名
            student_stats = []
            grouped_students = {}
            
            # 按小组分组
            for stat in student_stats_raw:
                group_name = stat['group_name']
                if group_name not in grouped_students:
                    grouped_students[group_name] = []
                grouped_students[group_name].append(dict(stat))
            
            # 为每个小组计算百分比排名
            for group_name, students in grouped_students.items():
                total_students = len(students)
                
                for i, student in enumerate(students):
                    # 根据排名位置直接分配等级
                    if total_students == 1:
                        rank_letter = 'A'
                        mapped_score = 100
                    elif total_students == 2:
                        if i == 0:
                            rank_letter = 'A'
                            mapped_score = 100
                        else:
                            rank_letter = 'B'
                            mapped_score = 80
                    elif total_students == 3:
                        if i == 0:
                            rank_letter = 'A'
                            mapped_score = 100
                        elif i == 1:
                            rank_letter = 'B'
                            mapped_score = 80
                        else:
                            rank_letter = 'C'
                            mapped_score = 60
                    elif total_students == 4:
                        if i == 0:
                            rank_letter = 'A'
                            mapped_score = 100
                        elif i == 1:
                            rank_letter = 'B'
                            mapped_score = 80
                        elif i == 2:
                            rank_letter = 'C'
                            mapped_score = 60
                        else:
                            rank_letter = 'D'
                            mapped_score = 40
                    else:  # 5人及以上，按百分比
                        percentage = (i + 1) / total_students
                        if percentage <= 0.2:  # 前20%
                            rank_letter = 'A'
                            mapped_score = 100
                        elif percentage <= 0.5:  # 20%-50%
                            rank_letter = 'B'
                            mapped_score = 80
                        elif percentage <= 0.8:  # 50%-80%
                            rank_letter = 'C'
                            mapped_score = 60
                        else:  # 剩余
                            rank_letter = 'D'
                            mapped_score = 40
                    
                    student['rank_letter'] = rank_letter
                    student['mapped_score'] = mapped_score
                    
                    # 计算加权分：映射分数 × 权重
                    weight_percentage = task['weight_percentage'] if task['weight_percentage'] else 100
                    weighted_score = mapped_score * (weight_percentage / 100)
                    student['weighted_score'] = round(weighted_score, 2)
                    
                    student_stats.append(student)
        
        conn.close()
        
        return jsonify({
            'success': True,
            'task': dict(task),
            'results': [dict(result) for result in results],
            'group_stats': [dict(stat) for stat in group_stats] if task['task_type'] == 'group_evaluation' else None,
            'student_stats': [dict(stat) for stat in student_stats] if task['task_type'] == 'peer_evaluation' else None
        })
        
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'message': f'获取详情失败: {str(e)}'})

@teacher_bp.route('/export_grades')
def export_grades():
    if session.get('role') != 'teacher':
        return redirect(url_for('main.index'))
    
    class_name = request.args.get('class', '')
    if not class_name:
        return jsonify({'success': False, 'message': '请选择班级'})
    
    # 获取班级所有学生
    students = db.get_class_students(class_name)
    if not students:
        return jsonify({'success': False, 'message': '该班级没有学生'})
    
    # 获取所有评价任务
    tasks = db.get_evaluation_tasks(class_name)
    
    # 创建CSV数据
    output = io.StringIO()
    writer = csv.writer(output)
    
    # 写入表头
    headers = ['学生姓名', '学生学号', '学生班级', '学生小组']
    for task in tasks:
        task_type_text = '小组评价' if task['task_type'] == 'group_evaluation' else '组内互评'
        headers.append(f'{task["task_name"]}_{task_type_text}_加权得分')
    writer.writerow(headers)
    
    # 写入学生数据
    for student in students:
        row = [
            student['name'],
            student['username'],
            student['class_name'],
            student['group_name'] if student['group_name'] else '未分组'
        ]
        
        # 为每个任务添加加权得分
        for task in tasks:
            mapped_score = db.get_student_mapped_score(student['id'], task['id'])
            if mapped_score is not None:
                # 计算加权得分：映射分数 × 权重
                weight_percentage = task['weight_percentage'] if task['weight_percentage'] else 100
                weighted_score = mapped_score * (weight_percentage / 100)
                row.append(round(weighted_score, 2))
            else:
                row.append('')
        
        writer.writerow(row)
    
    # 创建响应
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv; charset=utf-8-sig'
    
    # 使用URL编码处理中文文件名
    import urllib.parse
    filename = f"{class_name}_成绩表.csv"
    encoded_filename = urllib.parse.quote(filename.encode('utf-8'))
    response.headers['Content-Disposition'] = f'attachment; filename*=UTF-8\'\'{encoded_filename}'
    
    return response
