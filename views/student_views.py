from flask import render_template, request, redirect, url_for, session, flash, jsonify
from . import student_bp
from database import db

@student_bp.route('/')
def dashboard():
    if session.get('role') != 'student':
        return redirect(url_for('main.index'))
    
    # 获取学生的小组信息
    group_info = db.get_user_group_info(session['user_id'])
    
    # 获取小组成员（包含序号）
    members = []
    if group_info:
        members = db.get_group_members(group_info['id'])
    
    # 获取当前班级的分组状态
    conn = db.get_connection()
    grouping_status = conn.execute('''
        SELECT * FROM grouping_status 
        WHERE class_name = ? 
        ORDER BY created_at DESC 
        LIMIT 1
    ''', (session['class_name'],)).fetchone()
    conn.close()
    
    return render_template('student_dashboard.html', 
                         group_info=group_info,
                         members=members,
                         grouping_status=grouping_status)

@student_bp.route('/get_grouping_status')
def get_grouping_status():
    if session.get('role') != 'student':
        return jsonify({'success': False, 'message': '权限不足'})
    
    user_id = session.get('user_id')
    class_name = session.get('class_name')
    if not class_name:
        return jsonify({'success': False, 'message': '班级信息缺失'})
    
    conn = db.get_connection()
    try:
        # 获取分组状态
        status = conn.execute('''
            SELECT * FROM grouping_status 
            WHERE class_name = ? 
            ORDER BY created_at DESC 
            LIMIT 1
        ''', (class_name,)).fetchone()
        
        # 获取学生的小组信息
        group_info = conn.execute('''
            SELECT g.id, g.group_name, g.leader_id, u.name as leader_name
            FROM groups g
            JOIN group_members gm ON g.id = gm.group_id
            LEFT JOIN users u ON g.leader_id = u.id
            WHERE gm.user_id = ?
        ''', (user_id,)).fetchone()
        
        # 获取小组成员
        members = []
        if group_info:
            members = conn.execute('''
                SELECT u.id, u.name, u.username, gm.member_order
                FROM group_members gm
                JOIN users u ON gm.user_id = u.id
                WHERE gm.group_id = ?
                ORDER BY gm.member_order
            ''', (group_info['id'],)).fetchall()
        
        conn.close()
        
        result = {
            'success': True,
            'status': status['status'] if status else 'inactive',
            'group': dict(group_info) if group_info else None,
            'members': [dict(member) for member in members]
        }
        
        if status:
            result.update({
                'current_selector_id': status['current_selector_id'],
                'deadline': status['deadline']
            })
        
        return jsonify(result)
        
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'message': f'获取分组状态失败: {str(e)}'})

@student_bp.route('/submit_evaluation', methods=['POST'])
def submit_evaluation():
    if session.get('role') != 'student':
        return jsonify({'success': False, 'message': '权限不足'})
    
    data = request.get_json()
    task_id = data.get('task_id')
    evaluations = data.get('evaluations')  # [{group_id/user_id: score}, ...]
    
    conn = db.get_connection()
    
    try:
        # 删除之前的评价
        conn.execute('DELETE FROM evaluation_results WHERE task_id = ? AND evaluator_id = ?', 
                    (task_id, session['user_id']))
        
        # 插入新评价
        for eval_data in evaluations:
            for target_id, score in eval_data.items():
                if 'group' in target_id:
                    group_id = target_id.replace('group_', '')
                    conn.execute('''
                        INSERT INTO evaluation_results (task_id, evaluator_id, evaluated_group_id, score)
                        VALUES (?, ?, ?, ?)
                    ''', (task_id, session['user_id'], group_id, score))
                else:
                    user_id = target_id.replace('user_', '')
                    conn.execute('''
                        INSERT INTO evaluation_results (task_id, evaluator_id, evaluated_user_id, score)
                        VALUES (?, ?, ?, ?)
                    ''', (task_id, session['user_id'], user_id, score))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': '评价提交成功'})
        
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'success': False, 'message': f'提交失败: {str(e)}'})

@student_bp.route('/get_active_evaluations')
def get_active_evaluations():
    if session.get('role') != 'student':
        return jsonify({'success': False, 'message': '权限不足'})
    
    class_name = session.get('class_name')
    if not class_name:
        return jsonify({'success': False, 'message': '班级信息缺失'})
    
    conn = db.get_connection()
    
    # 获取进行中的评价任务
    tasks = conn.execute('''
        SELECT * FROM evaluation_tasks 
        WHERE class_name = ? AND status = 'active'
        ORDER BY created_at DESC
    ''', (class_name,)).fetchall()
    
    # 检查学生是否已经完成评价
    tasks_with_status = []
    for task in tasks:
        task_dict = dict(task)
        
        # 检查是否已经评价过
        existing_evaluation = conn.execute('''
            SELECT COUNT(*) as count FROM evaluation_results 
            WHERE task_id = ? AND evaluator_id = ?
        ''', (task_dict['id'], session['user_id'])).fetchone()
        
        task_dict['is_completed'] = existing_evaluation['count'] > 0
        tasks_with_status.append(task_dict)
    
    conn.close()
    
    return jsonify({
        'success': True,
        'tasks': tasks_with_status
    })

@student_bp.route('/get_evaluation_form/<int:task_id>')
def get_evaluation_form(task_id):
    if session.get('role') != 'student':
        return jsonify({'success': False, 'message': '权限不足'})
    
    conn = db.get_connection()
    
    # 获取任务信息
    task = conn.execute('''
        SELECT * FROM evaluation_tasks WHERE id = ?
    ''', (task_id,)).fetchone()
    
    if not task:
        conn.close()
        return jsonify({'success': False, 'message': '任务不存在'})
    
    # 检查是否已经评价过
    existing_evaluation = conn.execute('''
        SELECT COUNT(*) as count FROM evaluation_results 
        WHERE task_id = ? AND evaluator_id = ?
    ''', (task_id, session['user_id'])).fetchone()
    
    if existing_evaluation['count'] > 0:
        conn.close()
        return jsonify({'success': False, 'message': '您已经完成过此评价，不可修改'})
    
    # 根据任务类型获取评价对象
    if task['task_type'] == 'group_evaluation':
        # 小组评价：获取所有小组及其成员
        groups = conn.execute('''
            SELECT g.id, g.group_name FROM groups g
            WHERE g.class_name = ?
            ORDER BY g.group_name
        ''', (task['class_name'],)).fetchall()
        
        # 为每个小组获取成员信息
        groups_with_members = []
        for group in groups:
            members = conn.execute('''
                SELECT u.id, u.name, u.username, gm.member_order
                FROM users u
                JOIN group_members gm ON u.id = gm.user_id
                WHERE gm.group_id = ? AND u.role = 'student'
                ORDER BY gm.member_order
            ''', (group['id'],)).fetchall()
            
            group_dict = dict(group)
            group_dict['members'] = [dict(member) for member in members]
            groups_with_members.append(group_dict)
        
        conn.close()
        return jsonify({
            'success': True,
            'task': dict(task),
            'type': 'group_evaluation',
            'groups': groups_with_members
        })
    
    elif task['task_type'] == 'peer_evaluation':
        # 组内互评：获取学生所在小组的成员
        user_group = conn.execute('''
            SELECT g.id FROM groups g
            JOIN group_members gm ON g.id = gm.group_id
            WHERE gm.user_id = ? AND g.class_name = ?
        ''', (session['user_id'], task['class_name'])).fetchone()
        
        if not user_group:
            conn.close()
            return jsonify({'success': False, 'message': '您还没有被分配到小组'})
        
        members = conn.execute('''
            SELECT u.id, u.name, u.username FROM users u
            JOIN group_members gm ON u.id = gm.user_id
            WHERE gm.group_id = ? AND u.role = 'student'
            ORDER BY gm.member_order
        ''', (user_group['id'],)).fetchall()
        
        conn.close()
        return jsonify({
            'success': True,
            'task': dict(task),
            'type': 'peer_evaluation',
            'members': [dict(member) for member in members]
        })
    
    conn.close()
    return jsonify({'success': False, 'message': '未知的评价类型'})

@student_bp.route('/get_evaluation_history')
def get_evaluation_history():
    if session.get('role') != 'student':
        return jsonify({'success': False, 'message': '权限不足'})
    
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'success': False, 'message': '用户未登录'})
    
    conn = db.get_connection()
    try:
        # 获取学生参与的所有评价任务
        tasks = conn.execute('''
            SELECT DISTINCT et.* FROM evaluation_tasks et
            JOIN evaluation_results er ON et.id = er.task_id
            WHERE er.evaluator_id = ?
            ORDER BY et.created_at DESC
        ''', (user_id,)).fetchall()
        
        # 为每个任务获取评价记录
        evaluation_history = []
        for task in tasks:
            task_dict = dict(task)
            
            # 获取该任务的所有评价记录
            if task['task_type'] == 'group_evaluation':
                # 小组评价记录
                records = conn.execute('''
                    SELECT 
                        er.score,
                        er.created_at,
                        g.group_name as evaluated_target
                    FROM evaluation_results er
                    JOIN groups g ON er.evaluated_group_id = g.id
                    WHERE er.task_id = ? AND er.evaluator_id = ?
                    ORDER BY er.created_at DESC
                ''', (task['id'], user_id)).fetchall()
            else:
                # 组内互评记录
                records = conn.execute('''
                    SELECT 
                        er.score,
                        er.created_at,
                        u.name as evaluated_target
                    FROM evaluation_results er
                    JOIN users u ON er.evaluated_user_id = u.id
                    WHERE er.task_id = ? AND er.evaluator_id = ?
                    ORDER BY er.created_at DESC
                ''', (task['id'], user_id)).fetchall()
            
            task_dict['records'] = [dict(record) for record in records]
            evaluation_history.append(task_dict)
        
        conn.close()
        return jsonify({
            'success': True,
            'evaluation_history': evaluation_history
        })
        
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'message': f'获取评价记录失败: {str(e)}'})

@student_bp.route('/get_my_grades')
def get_my_grades():
    if session.get('role') != 'student':
        return jsonify({'success': False, 'message': '权限不足'})
    
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'success': False, 'message': '用户未登录'})
    
    conn = db.get_connection()
    try:
        # 获取学生收到的所有评价任务
        tasks = conn.execute('''
            SELECT DISTINCT et.* FROM evaluation_tasks et
            JOIN evaluation_results er ON et.id = er.task_id
            WHERE er.evaluated_user_id = ? OR er.evaluated_group_id IN (
                SELECT g.id FROM groups g
                JOIN group_members gm ON g.id = gm.group_id
                WHERE gm.user_id = ?
            )
            ORDER BY et.created_at DESC
        ''', (user_id, user_id)).fetchall()
        
        # 为每个任务计算学生的加权分
        grades = []
        for task in tasks:
            task_dict = dict(task)
            
            # 计算加权分
            mapped_score = db.get_student_mapped_score(user_id, task['id'])
            if mapped_score is not None:
                weight_percentage = task['weight_percentage'] if task['weight_percentage'] else 100
                weighted_score = mapped_score * (weight_percentage / 100)
                
                task_dict['mapped_score'] = mapped_score
                task_dict['weighted_score'] = round(weighted_score, 2)
                task_dict['weight_percentage'] = weight_percentage
                
                # 获取排名信息
                if task['task_type'] == 'group_evaluation':
                    # 小组评价：获取小组排名
                    group_info = conn.execute('''
                        SELECT g.group_name FROM groups g
                        JOIN group_members gm ON g.id = gm.group_id
                        WHERE gm.user_id = ? AND g.class_name = ?
                    ''', (user_id, task['class_name'])).fetchone()
                    
                    if group_info:
                        # 获取所有小组的总分进行排名
                        all_groups = conn.execute('''
                            SELECT g.group_name, SUM(er.score) as total_score
                            FROM groups g
                            LEFT JOIN evaluation_results er ON g.id = er.evaluated_group_id AND er.task_id = ?
                            WHERE g.class_name = ?
                            GROUP BY g.id, g.group_name
                            ORDER BY total_score DESC
                        ''', (task['id'], task['class_name'])).fetchall()
                        
                        # 找到当前小组的排名
                        rank = 1
                        for i, group in enumerate(all_groups):
                            if group['group_name'] == group_info['group_name']:
                                rank = i + 1
                                break
                        
                        task_dict['rank'] = rank
                        task_dict['total_groups'] = len(all_groups)
                        task_dict['group_name'] = group_info['group_name']
                
                else:  # peer_evaluation
                    # 组内互评：获取小组内排名
                    group_members = conn.execute('''
                        SELECT u.id, u.name, SUM(er.score) as total_score
                        FROM users u
                        JOIN group_members gm ON u.id = gm.user_id
                        JOIN groups g ON gm.group_id = g.id
                        LEFT JOIN evaluation_results er ON u.id = er.evaluated_user_id AND er.task_id = ?
                        WHERE g.id = (SELECT g2.id FROM groups g2 JOIN group_members gm2 ON g2.id = gm2.group_id WHERE gm2.user_id = ?)
                        AND u.role = 'student'
                        GROUP BY u.id, u.name
                        ORDER BY total_score DESC
                    ''', (task['id'], user_id)).fetchall()
                    
                    # 找到当前学生的排名
                    rank = 1
                    for i, member in enumerate(group_members):
                        if member['id'] == user_id:
                            rank = i + 1
                            break
                    
                    task_dict['rank'] = rank
                    task_dict['total_members'] = len(group_members)
                
                grades.append(task_dict)
        
        conn.close()
        return jsonify({
            'success': True,
            'grades': grades
        })
        
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'message': f'获取成绩失败: {str(e)}'})

@student_bp.route('/get_group_ranking')
def get_group_ranking():
    if session.get('role') != 'student':
        return jsonify({'success': False, 'message': '权限不足'})
    
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'success': False, 'message': '用户未登录'})
    
    conn = db.get_connection()
    try:
        # 获取学生所在的小组信息
        group_info = conn.execute('''
            SELECT g.id, g.group_name, g.class_name FROM groups g
            JOIN group_members gm ON g.id = gm.group_id
            WHERE gm.user_id = ?
        ''', (user_id,)).fetchone()
        
        if not group_info:
            conn.close()
            return jsonify({'success': False, 'message': '您还没有被分配到小组'})
        
        # 获取班级所有小组的基本信息
        all_groups = conn.execute('''
            SELECT g.id, g.group_name, COUNT(gm.user_id) as member_count
            FROM groups g
            LEFT JOIN group_members gm ON g.id = gm.group_id AND gm.user_id IN (
                SELECT id FROM users WHERE role = 'student'
            )
            WHERE g.class_name = ?
            GROUP BY g.id, g.group_name
            ORDER BY g.group_name
        ''', (group_info['class_name'],)).fetchall()
        
        # 获取所有评价任务
        tasks = conn.execute('''
            SELECT * FROM evaluation_tasks 
            WHERE class_name = ? AND task_type = 'group_evaluation'
            ORDER BY created_at DESC
        ''', (group_info['class_name'],)).fetchall()
        
        # 为每个任务计算小组排名
        ranking_data = []
        for task in tasks:
            task_dict = dict(task)
            
            # 获取所有小组在该任务中的总分
            group_scores = []
            for group in all_groups:
                # 计算该小组的总分
                results = conn.execute('''
                    SELECT SUM(er.score) as total_score, COUNT(er.id) as evaluation_count
                    FROM evaluation_results er
                    WHERE er.task_id = ? AND er.evaluated_group_id = ?
                ''', (task['id'], group['id'])).fetchone()
                
                total_score = results['total_score'] if results['total_score'] else 0
                evaluation_count = results['evaluation_count'] if results['evaluation_count'] else 0
                avg_score = total_score / evaluation_count if evaluation_count > 0 else 0
                
                group_scores.append({
                    'group_id': group['id'],
                    'group_name': group['group_name'],
                    'member_count': group['member_count'],
                    'total_score': total_score,
                    'evaluation_count': evaluation_count,
                    'avg_score': round(avg_score, 2)
                })
            
            # 按总分排序
            group_scores.sort(key=lambda x: x['total_score'], reverse=True)
            
            # 添加排名信息
            for i, group in enumerate(group_scores):
                group['rank'] = i + 1
                group['is_my_group'] = group['group_id'] == group_info['id']
            
            task_dict['group_rankings'] = group_scores
            ranking_data.append(task_dict)
        
        conn.close()
        return jsonify({
            'success': True,
            'my_group': dict(group_info),
            'ranking_data': ranking_data
        })
        
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'message': f'获取小组排名失败: {str(e)}'})

@student_bp.route('/get_top_scorers')
def get_top_scorers():
    if session.get('role') != 'student':
        return jsonify({'success': False, 'message': '权限不足'})
    
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'success': False, 'message': '用户未登录'})
    
    conn = db.get_connection()
    try:
        # 获取学生所在班级
        user_info = conn.execute('''
            SELECT class_name FROM users WHERE id = ?
        ''', (user_id,)).fetchone()
        
        if not user_info:
            conn.close()
            return jsonify({'success': False, 'message': '用户信息不存在'})
        
        class_name = user_info['class_name']
        
        # 使用与教师面板相同的查询逻辑，获取按总分排序的学生列表
        students = conn.execute('''
            SELECT u.id, u.username, u.name, u.class_name, u.phone, g.group_name,
                   CASE WHEN gm.user_id IS NOT NULL THEN 1 ELSE 0 END as is_grouped,
                   COALESCE((
                       SELECT SUM(er.score * et.weight_percentage / 100)
                       FROM evaluation_results er
                       JOIN evaluation_tasks et ON er.task_id = et.id
                       WHERE er.evaluated_user_id = u.id AND et.class_name = ?
                   ), 0) as total_score,
                   u.role
            FROM users u
            LEFT JOIN group_members gm ON u.id = gm.user_id
            LEFT JOIN groups g ON gm.group_id = g.id
            WHERE u.class_name = ? AND u.role = 'student'
            ORDER BY total_score DESC, u.username
            LIMIT 3
        ''', (class_name, class_name)).fetchall()
        
        # 转换为前端需要的格式
        top_scorers = []
        for i, student in enumerate(students):
            top_scorers.append({
                'id': student['id'],
                'name': student['name'],
                'username': student['username'],
                'group_name': student['group_name'],
                'total_score': round(student['total_score'], 2),
                'rank': i + 1
            })
        
        # 获取工单星星数前三名
        top_ticket_stars = db.get_top_ticket_stars_students(class_name, 3)
        
        conn.close()
        return jsonify({
            'success': True,
            'top_scorers': top_scorers,
            'top_ticket_stars': top_ticket_stars
        })
        
    except Exception as e:
        conn.close()
        print(f"获取得分王失败: {e}")
        return jsonify({'success': False, 'message': f'获取得分王失败: {str(e)}'})
