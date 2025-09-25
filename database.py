import sqlite3
import pandas as pd
import json
import datetime
from datetime import datetime, timedelta
from flask import current_app

class Database:
    def __init__(self, db_path='peer_review.db'):
        self.db_path = db_path
    
    def get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_db(self):
        """初始化数据库表结构"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 用户表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                name TEXT NOT NULL,
                class_name TEXT NOT NULL,
                phone TEXT,
                role TEXT NOT NULL DEFAULT 'student',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 小组表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_name TEXT NOT NULL,
                class_name TEXT NOT NULL,
                leader_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (leader_id) REFERENCES users (id)
            )
        ''')
        
        # 小组成员表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS group_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                member_order INTEGER DEFAULT 0,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (group_id) REFERENCES groups (id),
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(group_id, user_id)
            )
        ''')
        
        # 评价任务表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS evaluation_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_name TEXT NOT NULL,
                class_name TEXT NOT NULL,
                task_type TEXT NOT NULL,
                weight_percentage REAL NOT NULL,
                deadline TIMESTAMP,
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 评价结果表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS evaluation_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                evaluator_id INTEGER NOT NULL,
                evaluated_group_id INTEGER,
                evaluated_user_id INTEGER,
                score INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (task_id) REFERENCES evaluation_tasks (id),
                FOREIGN KEY (evaluator_id) REFERENCES users (id),
                FOREIGN KEY (evaluated_group_id) REFERENCES groups (id),
                FOREIGN KEY (evaluated_user_id) REFERENCES users (id)
            )
        ''')
        
        # 工单表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                content_html TEXT,  -- 富文本HTML内容
                files TEXT,  -- JSON格式存储文件信息 {filename, original_name, file_path, file_size}
                status TEXT DEFAULT 'open',  -- open, closed
                priority TEXT DEFAULT 'medium',  -- low, medium, high
                creator_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (creator_id) REFERENCES users (id)
            )
        ''')
        
        # 工单回复表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ticket_replies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                content_html TEXT,  -- 富文本HTML内容
                files TEXT,  -- JSON格式存储文件信息 {filename, original_name, file_path, file_size}
                author_id INTEGER NOT NULL,
                rating INTEGER,  -- 1-5星评价，只有教师可以评价
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (ticket_id) REFERENCES tickets (id),
                FOREIGN KEY (author_id) REFERENCES users (id)
            )
        ''')
        
        # 黑板报表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bulletins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                content_html TEXT,  -- 富文本HTML内容
                files TEXT,  -- JSON格式存储文件信息 {filename, original_name, file_path, file_size}
                author_id INTEGER NOT NULL,
                is_published BOOLEAN DEFAULT 0,  -- 是否发布
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (author_id) REFERENCES users (id)
            )
        ''')
        
        # 问答活动表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS qa_activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question_content TEXT NOT NULL,  -- 合并后的问题内容（标题+描述+题目）
                question_type TEXT NOT NULL,  -- 'choice' 选择题, 'open' 开放式
                correct_answer TEXT,  -- 选择题的正确答案
                options TEXT,  -- JSON格式存储选择题选项
                reward_stars INTEGER DEFAULT 1,  -- 奖励星星数
                time_limit INTEGER DEFAULT 60,  -- 时间限制（秒）
                class_name TEXT NOT NULL,  -- 面向的班级
                creator_id INTEGER NOT NULL,
                status TEXT DEFAULT 'draft',  -- 'draft' 草稿, 'active' 进行中, 'finished' 已结束
                start_time TIMESTAMP,
                end_time TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (creator_id) REFERENCES users (id)
            )
        ''')
        
        # 问答回答表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS qa_responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                activity_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                answer TEXT NOT NULL,
                is_correct BOOLEAN DEFAULT 0,
                stars_earned INTEGER DEFAULT 0,
                response_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (activity_id) REFERENCES qa_activities (id),
                FOREIGN KEY (student_id) REFERENCES users (id),
                UNIQUE(activity_id, student_id)
            )
        ''')
        
        # 题库表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS question_bank (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                question_content TEXT NOT NULL,
                question_type TEXT NOT NULL CHECK (question_type IN ('choice', 'open')),
                correct_answer TEXT,
                options TEXT,
                reward_stars INTEGER DEFAULT 1,
                time_limit INTEGER DEFAULT 60,
                class_name TEXT,
                creator_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (creator_id) REFERENCES users (id)
            )
        ''')
        
        # 分组状态表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS grouping_status (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                class_name TEXT NOT NULL,
                status TEXT NOT NULL,
                current_group_id INTEGER,
                current_selector_id INTEGER,
                deadline TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        
        # 执行数据库迁移
        self.migrate_database()
        self.migrate_qa_database()
    
    def migrate_database(self):
        """数据库迁移，添加新列"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # 检查tickets表是否有content_html列
            cursor.execute("PRAGMA table_info(tickets)")
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'content_html' not in columns:
                cursor.execute('ALTER TABLE tickets ADD COLUMN content_html TEXT')
                print("已添加tickets表的content_html列")
            
            if 'files' not in columns:
                cursor.execute('ALTER TABLE tickets ADD COLUMN files TEXT')
                print("已添加tickets表的files列")
            
            # 检查ticket_replies表是否有content_html列
            cursor.execute("PRAGMA table_info(ticket_replies)")
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'content_html' not in columns:
                cursor.execute('ALTER TABLE ticket_replies ADD COLUMN content_html TEXT')
                print("已添加ticket_replies表的content_html列")
            
            if 'files' not in columns:
                cursor.execute('ALTER TABLE ticket_replies ADD COLUMN files TEXT')
                print("已添加ticket_replies表的files列")
            
            conn.commit()
            
        except Exception as e:
            print(f"数据库迁移失败: {e}")
        finally:
            conn.close()
    
    def migrate_qa_database(self):
        """问答系统数据库迁移"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # 检查qa_activities表是否存在
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='qa_activities'")
            if cursor.fetchone():
                # 检查是否有title列
                cursor.execute("PRAGMA table_info(qa_activities)")
                columns = [column[1] for column in cursor.fetchall()]
                
                if 'title' in columns:
                    print("检测到旧的qa_activities表结构，开始迁移...")
                    
                    # 创建新表
                    cursor.execute('''
                        CREATE TABLE qa_activities_new (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            question_content TEXT NOT NULL,
                            question_type TEXT NOT NULL,
                            correct_answer TEXT,
                            options TEXT,
                            reward_stars INTEGER DEFAULT 1,
                            time_limit INTEGER DEFAULT 60,
                            class_name TEXT NOT NULL,
                            creator_id INTEGER NOT NULL,
                            status TEXT DEFAULT 'draft',
                            start_time TIMESTAMP,
                            end_time TIMESTAMP,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            FOREIGN KEY (creator_id) REFERENCES users (id)
                        )
                    ''')
                    
                    # 迁移数据：合并title, description, question_content为question_content
                    cursor.execute('''
                        INSERT INTO qa_activities_new 
                        (id, question_content, question_type, correct_answer, options, 
                         reward_stars, time_limit, class_name, creator_id, status, 
                         start_time, end_time, created_at)
                        SELECT 
                            id,
                            CASE 
                                WHEN title IS NOT NULL AND title != '' AND description IS NOT NULL AND description != '' THEN
                                    '【' || title || '】\n\n' || description || '\n\n题目：' || question_content
                                WHEN title IS NOT NULL AND title != '' THEN
                                    '【' || title || '】\n\n题目：' || question_content
                                ELSE
                                    question_content
                            END as question_content,
                            question_type,
                            correct_answer,
                            options,
                            reward_stars,
                            time_limit,
                            class_name,
                            creator_id,
                            status,
                            start_time,
                            end_time,
                            created_at
                        FROM qa_activities
                    ''')
                    
                    # 删除旧表
                    cursor.execute('DROP TABLE qa_activities')
                    
                    # 重命名新表
                    cursor.execute('ALTER TABLE qa_activities_new RENAME TO qa_activities')
                    
                    print("qa_activities表迁移完成")
                    
                    conn.commit()
                else:
                    print("qa_activities表结构已是最新版本")
            else:
                print("qa_activities表不存在，将在首次使用时创建")
                
        except Exception as e:
            print(f"问答系统数据库迁移失败: {e}")
            conn.rollback()
        finally:
            conn.close()
    
    def create_default_admin(self):
        """创建默认管理员账户"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 检查是否已存在管理员
        cursor.execute("SELECT id FROM users WHERE username = 'itmgr'")
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO users (username, password, name, class_name, role)
                VALUES ('itmgr', '123itmgr', '管理员', 'admin', 'teacher')
            ''')
        
        conn.commit()
        conn.close()
    
    def create_ai_robots(self):
        """创建AI机器人用户"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 创建robot0 (qwen3-vl-plus)
        cursor.execute("SELECT id FROM users WHERE username = 'robot0'")
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO users (username, password, name, class_name, role)
                VALUES ('robot0', 'robot0', 'Qwen3-VL-Plus', 'ai', 'robot')
            ''')
        
        # 创建robot1 (deepseek)
        cursor.execute("SELECT id FROM users WHERE username = 'robot1'")
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO users (username, password, name, class_name, role)
                VALUES ('robot1', 'robot1', 'DeepSeek-Chat', 'ai', 'robot')
            ''')
        
        conn.commit()
        conn.close()
    
    def create_robots(self, class_name, group_count=None):
        """为指定班级创建最小数量的机器人，确保学生人数+机器人数能被小组数整除"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 如果没有指定组数，获取当前班级的组数
        if group_count is None:
            group_count = cursor.execute('''
                SELECT COUNT(*) FROM groups WHERE class_name = ?
            ''', (class_name,)).fetchone()[0]
        
        if group_count <= 0:
            conn.close()
            return
        
        # 获取当前班级的学生数量（不包括机器人）
        student_count = cursor.execute('''
            SELECT COUNT(*) FROM users 
            WHERE class_name = ? AND role = 'student'
        ''', (class_name,)).fetchone()[0]
        
        # 计算需要的最小机器人数量
        # 使得 (学生数量 + 机器人数量) % 小组数量 = 0
        # 但机器人数量不超过小组数
        remainder = student_count % group_count
        if remainder == 0:
            robot_count = 0  # 学生数量已经能被小组数整除，不需要机器人
        else:
            robot_count = group_count - remainder  # 需要补充的机器人数量
            robot_count = min(robot_count, group_count)  # 机器人数量不超过小组数
        
        # 创建机器人
        for i in range(1, robot_count + 1):
            robot_username = f'robot{i}'
            robot_name = f'机器人{i}'
            
            # 检查机器人是否已存在
            cursor.execute("SELECT id FROM users WHERE username = ? AND class_name = ?", 
                         (robot_username, class_name))
            if not cursor.fetchone():
                cursor.execute('''
                    INSERT INTO users (username, password, name, class_name, phone, role)
                    VALUES (?, 'robot', ?, ?, '000-0000-0000', 'robot')
                ''', (robot_username, robot_name, class_name))
        
        conn.commit()
        conn.close()
    
    def import_students(self, file, class_name):
        """导入学生数据"""
        try:
            # 读取Excel文件
            df = pd.read_excel(file)
            
            # 检查必要的列
            required_columns = ['学号', '姓名', '班级', '手机号码']
            if not all(col in df.columns for col in required_columns):
                return False, 'Excel文件必须包含：学号、姓名、班级、手机号码列'
            
            conn = self.get_connection()
            
            # 插入学生数据
            success_count = 0
            for _, row in df.iterrows():
                try:
                    # 确定班级名称：优先使用传入的class_name，其次使用Excel中的班级列
                    final_class_name = class_name if class_name else str(row['班级']).strip()
                    
                    conn.execute('''
                        INSERT OR REPLACE INTO users (username, password, name, class_name, phone, role)
                        VALUES (?, ?, ?, ?, ?, 'student')
                    ''', (str(row['学号']), str(row['手机号码']), row['姓名'], 
                          str(row['班级']), str(row['手机号码'])))
                    success_count += 1
                except Exception as e:
                    print(f"插入学生数据失败: {e}")
            
            conn.commit()
            conn.close()
            
            return True, f'成功导入 {success_count} 名学生'
            
        except Exception as e:
            return False, f'导入失败: {str(e)}'
    
    def get_class_students(self, class_name):
        """获取班级学生列表（不包括机器人）"""
        conn = self.get_connection()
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
        ''', (class_name, class_name)).fetchall()
        
        # 计算排名和工单星星数
        students_with_rank = []
        for i, student in enumerate(students):
            student_dict = dict(student)
            student_dict['rank'] = i + 1
            # 获取工单星星数
            student_dict['ticket_stars'] = self.get_student_ticket_stars(student_dict['id'])
            students_with_rank.append(student_dict)
        
        conn.close()
        return students_with_rank
    
    def get_classes(self):
        """获取所有班级列表"""
        conn = self.get_connection()
        classes = conn.execute(
            'SELECT DISTINCT class_name FROM users WHERE role = "student" ORDER BY class_name'
        ).fetchall()
        conn.close()
        return classes
    
    def create_groups(self, class_name, group_count, leaders):
        """创建小组"""
        conn = self.get_connection()
        
        try:
            # 清除现有小组
            conn.execute('DELETE FROM groups WHERE class_name = ?', (class_name,))
            conn.execute('DELETE FROM group_members WHERE group_id IN (SELECT id FROM groups WHERE class_name = ?)', (class_name,))
            
            # 创建新小组
            group_names = [chr(65 + i) for i in range(group_count)]  # A, B, C, ...
            
            for i, group_name in enumerate(group_names):
                leader_id = leaders[i] if i < len(leaders) else None
                cursor = conn.execute('''
                    INSERT INTO groups (group_name, class_name, leader_id)
                    VALUES (?, ?, ?)
                ''', (group_name, class_name, leader_id))
                
                # 将组长加入小组
                if leader_id:
                    conn.execute('''
                        INSERT INTO group_members (group_id, user_id, member_order)
                        VALUES (?, ?, 1)
                    ''', (cursor.lastrowid, leader_id))
            
            conn.commit()
            conn.close()
            
            # 创建小组后，立即创建足够的机器人
            self.create_robots(class_name, group_count)
            
            return True, '小组创建成功'
            
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f'创建失败: {str(e)}'
    
    def get_groups(self, class_name):
        """获取班级小组信息"""
        conn = self.get_connection()
        groups = conn.execute('''
            SELECT g.*, u.name as leader_name,
                   COUNT(gm.user_id) as member_count
            FROM groups g
            LEFT JOIN users u ON g.leader_id = u.id
            LEFT JOIN group_members gm ON g.id = gm.group_id
            WHERE g.class_name = ?
            GROUP BY g.id
            ORDER BY g.group_name
        ''', (class_name,)).fetchall()
        conn.close()
        return groups
    
    def get_group_members(self, group_id):
        """获取小组成员信息（包含序号）"""
        conn = self.get_connection()
        members = conn.execute('''
            SELECT u.id, u.username, u.name, gm.member_order
            FROM users u
            JOIN group_members gm ON u.id = gm.user_id
            WHERE gm.group_id = ?
            ORDER BY gm.member_order
        ''', (group_id,)).fetchall()
        conn.close()
        return members
    
    def get_user_group_info(self, user_id):
        """获取用户的小组信息"""
        conn = self.get_connection()
        group_info = conn.execute('''
            SELECT g.*, u.name as leader_name
            FROM groups g
            JOIN group_members gm ON g.id = gm.group_id
            LEFT JOIN users u ON g.leader_id = u.id
            WHERE gm.user_id = ?
        ''', (user_id,)).fetchone()
        conn.close()
        return group_info
    
    def get_evaluation_tasks(self, class_name):
        """获取评价任务列表"""
        conn = self.get_connection()
        tasks = conn.execute('''
            SELECT et.*, 
                   COUNT(DISTINCT er.evaluator_id) as completed_count,
                   COUNT(DISTINCT u.id) as total_students
            FROM evaluation_tasks et
            LEFT JOIN evaluation_results er ON et.id = er.task_id
            LEFT JOIN users u ON u.class_name = et.class_name AND u.role = 'student'
            WHERE et.class_name = ?
            GROUP BY et.id
            ORDER BY et.created_at DESC
        ''', (class_name,)).fetchall()
        conn.close()
        return tasks
    
    def create_evaluation_task(self, task_name, class_name, task_type, weight_percentage, duration=30):
        """创建评价任务"""
        conn = self.get_connection()
        
        try:
            conn.execute('''
                INSERT INTO evaluation_tasks (task_name, class_name, task_type, weight_percentage, deadline)
                VALUES (?, ?, ?, ?, ?)
            ''', (task_name, class_name, task_type, weight_percentage, 
                  datetime.now() + timedelta(minutes=duration)))
            
            conn.commit()
            conn.close()
            
            return True, '评价任务创建成功'
            
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f'创建失败: {str(e)}'
    
    def get_student_scores(self, class_name):
        """获取学生成绩数据"""
        conn = self.get_connection()
        
        scores = conn.execute('''
            SELECT u.username, u.name, u.class_name,
                   SUM(CASE WHEN et.task_type = 'inter_group' THEN er.score * et.weight_percentage / 100 ELSE 0 END) as inter_group_score,
                   SUM(CASE WHEN et.task_type = 'intra_group' THEN er.score * et.weight_percentage / 100 ELSE 0 END) as intra_group_score,
                   SUM(er.score * et.weight_percentage / 100) as total_score
            FROM users u
            LEFT JOIN evaluation_results er ON u.id = er.evaluated_user_id
            LEFT JOIN evaluation_tasks et ON er.task_id = et.id
            WHERE u.class_name = ? AND u.role = 'student'
            GROUP BY u.id
            ORDER BY total_score DESC
        ''', (class_name,)).fetchall()
        
        conn.close()
        return scores
    
    def get_next_selector(self, class_name):
        """获取下一个应该选择的学生"""
        conn = self.get_connection()
        
        # 首先检查是否还有未分组的学生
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
        
        # 如果所有学生都已分组，返回None
        if total_students['total'] == grouped_students['grouped'] and total_students['total'] > 0:
            conn.close()
            return None
        
        # 获取当前分组状态
        grouping_status = conn.execute('''
            SELECT * FROM grouping_status 
            WHERE class_name = ? AND status = 'active'
            ORDER BY created_at DESC 
            LIMIT 1
        ''', (class_name,)).fetchone()
        
        if not grouping_status:
            conn.close()
            return None
        
        # 获取所有小组，按字母顺序排列
        groups = conn.execute('''
            SELECT id, group_name, leader_id FROM groups 
            WHERE class_name = ? 
            ORDER BY group_name
        ''', (class_name,)).fetchall()
        
        if not groups:
            conn.close()
            return None
        
        # 获取当前选择者信息
        current_selector_id = grouping_status['current_selector_id']
        current_group_id = grouping_status['current_group_id']
        
        # 如果没有当前选择者，从第一个小组的组长开始
        if not current_selector_id:
            first_group = groups[0]
            leader = conn.execute('''
                SELECT u.id, u.name FROM users u
                WHERE u.id = ?
            ''', (first_group['leader_id'],)).fetchone()
            
            if leader:
                # 更新分组状态
                conn.execute('''
                    UPDATE grouping_status 
                    SET current_group_id = ?, current_selector_id = ?
                    WHERE id = ?
                ''', (first_group['id'], leader['id'], grouping_status['id']))
                conn.commit()
                
                conn.close()
                return {
                    'group_id': first_group['id'],
                    'group_name': first_group['group_name'],
                    'selector_id': leader['id'],
                    'selector_name': leader['name']
                }
        
        # 找到当前小组在列表中的位置
        current_group_index = -1
        for i, group in enumerate(groups):
            if group['id'] == current_group_id:
                current_group_index = i
                break
        
        # 确定下一个小组
        next_group_index = (current_group_index + 1) % len(groups)
        next_group = groups[next_group_index]
        
        # 获取A组的成员数量来判断当前轮次
        a_group_members = conn.execute('''
            SELECT COUNT(*) as member_count FROM group_members
            WHERE group_id = ?
        ''', (groups[0]['id'],)).fetchone()
        
        member_count = a_group_members['member_count']
        
        if member_count == 1:
            # 第一轮：所有小组都选择组长
            leader = conn.execute('''
                SELECT u.id, u.name FROM users u
                WHERE u.id = ?
            ''', (next_group['leader_id'],)).fetchone()
            
            if leader:
                conn.close()
                return {
                    'group_id': next_group['id'],
                    'group_name': next_group['group_name'],
                    'selector_id': leader['id'],
                    'selector_name': leader['name']
                }
        else:
            # 第二轮及以后：选择当前小组的最后一个成员（last_member）
            last_member = conn.execute('''
                SELECT u.id, u.name FROM users u
                JOIN group_members gm ON u.id = gm.user_id
                WHERE gm.group_id = ?
                ORDER BY gm.member_order DESC
                LIMIT 1
            ''', (next_group['id'],)).fetchone()
            
            if last_member:
                conn.close()
                return {
                    'group_id': next_group['id'],
                    'group_name': next_group['group_name'],
                    'selector_id': last_member['id'],
                    'selector_name': last_member['name']
                }
        
        conn.close()
        return None
    
    def get_ungrouped_students(self, class_name):
        """获取未分组的学生和机器人列表"""
        conn = self.get_connection()
        
        # 首先确保有足够的机器人
        self.create_robots(class_name)
        
        students = conn.execute('''
            SELECT u.id, u.username, u.name, u.role
            FROM users u
            LEFT JOIN group_members gm ON u.id = gm.user_id
            LEFT JOIN groups g ON gm.group_id = g.id AND g.class_name = ?
            WHERE u.class_name = ? AND (u.role = 'student' OR u.role = 'robot') AND gm.user_id IS NULL
            ORDER BY u.role, u.username
        ''', (class_name, class_name)).fetchall()
        
        conn.close()
        return students
    
    def delete_class(self, class_name):
        """删除班级及其所有相关数据"""
        conn = self.get_connection()
        
        try:
            # 1. 删除评价结果
            conn.execute('''
                DELETE FROM evaluation_results 
                WHERE task_id IN (
                    SELECT id FROM evaluation_tasks WHERE class_name = ?
                )
            ''', (class_name,))
            
            # 2. 删除评价任务
            conn.execute('DELETE FROM evaluation_tasks WHERE class_name = ?', (class_name,))
            
            # 3. 删除小组成员关系
            conn.execute('''
                DELETE FROM group_members 
                WHERE group_id IN (
                    SELECT id FROM groups WHERE class_name = ?
                )
            ''', (class_name,))
            
            # 4. 删除小组
            conn.execute('DELETE FROM groups WHERE class_name = ?', (class_name,))
            
            # 5. 删除分组状态
            conn.execute('DELETE FROM grouping_status WHERE class_name = ?', (class_name,))
            
            # 6. 删除学生用户（保留教师用户）
            conn.execute('''
                DELETE FROM users 
                WHERE class_name = ? AND role = 'student'
            ''', (class_name,))
            
            conn.commit()
            conn.close()
            
            return True, f'班级 {class_name} 及其所有数据已删除'
            
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f'删除失败: {str(e)}'
    
    def create_evaluation_task(self, task_name, class_name, task_type, weight_percentage, deadline=None):
        """创建评价任务"""
        conn = self.get_connection()
        try:
            conn.execute('''
                INSERT INTO evaluation_tasks (task_name, class_name, task_type, weight_percentage, deadline)
                VALUES (?, ?, ?, ?, ?)
            ''', (task_name, class_name, task_type, weight_percentage, deadline))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            conn.close()
            return False, f'创建失败: {str(e)}'
    
    # 工单相关方法
    def create_ticket(self, title, description, content_html, files, creator_id, priority='medium'):
        """创建工单"""
        conn = self.get_connection()
        try:
            cursor = conn.execute('''
                INSERT INTO tickets (title, description, content_html, files, creator_id, priority)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (title, description, content_html, files, creator_id, priority))
            conn.commit()
            ticket_id = cursor.lastrowid
            conn.close()
            return True, ticket_id
        except Exception as e:
            conn.close()
            return False, str(e)
    
    def get_all_tickets(self, status=None):
        """获取所有工单"""
        conn = self.get_connection()
        try:
            if status:
                tickets = conn.execute('''
                    SELECT t.*, u.name as creator_name, u.username as creator_username,
                           COUNT(tr.id) as reply_count
                    FROM tickets t
                    JOIN users u ON t.creator_id = u.id
                    LEFT JOIN ticket_replies tr ON t.id = tr.ticket_id
                    WHERE t.status = ?
                    GROUP BY t.id
                    ORDER BY t.created_at DESC
                ''', (status,)).fetchall()
            else:
                tickets = conn.execute('''
                    SELECT t.*, u.name as creator_name, u.username as creator_username,
                           COUNT(tr.id) as reply_count
                    FROM tickets t
                    JOIN users u ON t.creator_id = u.id
                    LEFT JOIN ticket_replies tr ON t.id = tr.ticket_id
                    GROUP BY t.id
                    ORDER BY t.created_at DESC
                ''').fetchall()
            
            conn.close()
            return [dict(ticket) for ticket in tickets]
        except Exception as e:
            conn.close()
            return []
    
    def get_ticket_by_id(self, ticket_id):
        """根据ID获取工单详情"""
        conn = self.get_connection()
        try:
            ticket = conn.execute('''
                SELECT t.*, u.name as creator_name, u.username as creator_username
                FROM tickets t
                JOIN users u ON t.creator_id = u.id
                WHERE t.id = ?
            ''', (ticket_id,)).fetchone()
            
            if ticket:
                replies = conn.execute('''
                    SELECT tr.*, u.name as author_name, u.username as author_username, tr.author_id
                    FROM ticket_replies tr
                    JOIN users u ON tr.author_id = u.id
                    WHERE tr.ticket_id = ?
                    ORDER BY tr.created_at ASC
                ''', (ticket_id,)).fetchall()
                
                ticket_dict = dict(ticket)
                ticket_dict['replies'] = [dict(reply) for reply in replies]
                conn.close()
                return ticket_dict
            
            conn.close()
            return None
        except Exception as e:
            conn.close()
            return None
    
    def add_ticket_reply(self, ticket_id, content, content_html, files, author_id):
        """添加工单回复"""
        conn = self.get_connection()
        try:
            conn.execute('''
                INSERT INTO ticket_replies (ticket_id, content, content_html, files, author_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (ticket_id, content, content_html, files, author_id))
            
            # 更新工单的更新时间
            conn.execute('''
                UPDATE tickets SET updated_at = CURRENT_TIMESTAMP WHERE id = ?
            ''', (ticket_id,))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            conn.close()
            return False
    
    def rate_ticket_reply(self, reply_id, rating):
        """评价工单回复（1-5星）"""
        conn = self.get_connection()
        try:
            conn.execute('''
                UPDATE ticket_replies SET rating = ? WHERE id = ?
            ''', (rating, reply_id))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            conn.close()
            return False
    
    def close_ticket(self, ticket_id):
        """关闭工单"""
        conn = self.get_connection()
        try:
            conn.execute('''
                UPDATE tickets SET status = 'closed', updated_at = CURRENT_TIMESTAMP WHERE id = ?
            ''', (ticket_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f'创建失败: {str(e)}'
    
    def delete_ticket(self, ticket_id):
        """删除工单（包括所有回复）"""
        conn = self.get_connection()
        try:
            # 先删除所有回复
            conn.execute('DELETE FROM ticket_replies WHERE ticket_id = ?', (ticket_id,))
            # 再删除工单
            conn.execute('DELETE FROM tickets WHERE id = ?', (ticket_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, str(e)
    
    def get_evaluation_tasks(self, class_name):
        """获取班级的评价任务列表及完成状况"""
        conn = self.get_connection()
        
        # 获取学生总数（不包括机器人）
        total_students = conn.execute('''
            SELECT COUNT(*) as count FROM users 
            WHERE class_name = ? AND role = 'student'
        ''', (class_name,)).fetchone()['count']
        
        # 获取评价任务
        tasks = conn.execute('''
            SELECT * FROM evaluation_tasks 
            WHERE class_name = ? 
            ORDER BY created_at DESC
        ''', (class_name,)).fetchall()
        
        # 为每个任务添加完成状况信息
        tasks_with_status = []
        for task in tasks:
            task_dict = dict(task)
            
            # 计算已完成评价的学生数
            if task_dict['task_type'] == 'group_evaluation':
                # 小组评价：所有学生都需要对所有小组评价
                completed_count = conn.execute('''
                    SELECT COUNT(DISTINCT er.evaluator_id) as count
                    FROM evaluation_results er
                    JOIN users u ON er.evaluator_id = u.id
                    WHERE er.task_id = ? AND u.role = 'student'
                ''', (task_dict['id'],)).fetchone()['count']
            else:  # peer_evaluation
                # 组内互评：每个学生需要对本组所有成员评价
                completed_count = conn.execute('''
                    SELECT COUNT(DISTINCT er.evaluator_id) as count
                    FROM evaluation_results er
                    JOIN users u ON er.evaluator_id = u.id
                    WHERE er.task_id = ? AND u.role = 'student'
                ''', (task_dict['id'],)).fetchone()['count']
            
            task_dict['total_students'] = total_students
            task_dict['completed_count'] = completed_count
            tasks_with_status.append(task_dict)
        
        conn.close()
        return tasks_with_status
    
    def get_student_mapped_score(self, student_id, task_id):
        """获取学生在特定任务中的映射得分"""
        conn = self.get_connection()
        try:
            # 获取任务信息
            task = conn.execute('SELECT * FROM evaluation_tasks WHERE id = ?', (task_id,)).fetchone()
            if not task:
                return None
            
            if task['task_type'] == 'group_evaluation':
                # 小组评价：获取学生所在小组的映射得分
                group_info = conn.execute('''
                    SELECT g.id, g.group_name FROM groups g
                    JOIN group_members gm ON g.id = gm.group_id
                    WHERE gm.user_id = ? AND g.class_name = ?
                ''', (student_id, task['class_name'])).fetchone()
                
                if not group_info:
                    return None
                
                # 获取该小组的所有评价结果
                results = conn.execute('''
                    SELECT er.score FROM evaluation_results er
                    WHERE er.task_id = ? AND er.evaluated_group_id = ?
                ''', (task_id, group_info['id'])).fetchall()
                
                if not results:
                    return None
                
                # 计算总分
                total_score = sum(result['score'] for result in results)
                
                # 获取所有小组的总分进行排名
                all_groups = conn.execute('''
                    SELECT g.id, SUM(er.score) as total_score
                    FROM groups g
                    LEFT JOIN evaluation_results er ON g.id = er.evaluated_group_id AND er.task_id = ?
                    WHERE g.class_name = ?
                    GROUP BY g.id
                    ORDER BY total_score DESC
                ''', (task_id, task['class_name'])).fetchall()
                
                # 找到当前小组的排名
                rank = 1
                for i, group in enumerate(all_groups):
                    if group['id'] == group_info['id']:
                        rank = i + 1
                        break
                
                # 根据排名计算映射得分
                total_groups = len(all_groups)
                if total_groups == 1:
                    return 100
                elif total_groups == 2:
                    return 100 if rank == 1 else 80
                elif total_groups == 3:
                    if rank == 1:
                        return 100
                    elif rank == 2:
                        return 80
                    else:
                        return 60
                else:  # 4个或更多小组
                    if rank == 1:
                        return 100
                    elif rank == 2:
                        return 80
                    elif rank == 3:
                        return 60
                    else:
                        return 40
            
            else:  # peer_evaluation
                # 组内互评：获取学生的映射得分
                # 获取学生收到的评价结果
                results = conn.execute('''
                    SELECT er.score FROM evaluation_results er
                    WHERE er.task_id = ? AND er.evaluated_user_id = ?
                ''', (task_id, student_id)).fetchall()
                
                if not results:
                    return None
                
                # 计算总分
                total_score = sum(result['score'] for result in results)
                
                # 获取学生所在小组的所有成员的总分进行排名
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
                ''', (task_id, student_id)).fetchall()
                
                # 找到当前学生的排名
                rank = 1
                for i, member in enumerate(group_members):
                    if member['id'] == student_id:
                        rank = i + 1
                        break
                
                # 根据排名计算映射得分
                total_members = len(group_members)
                if total_members == 1:
                    return 100
                elif total_members == 2:
                    return 100 if rank == 1 else 80
                elif total_members == 3:
                    if rank == 1:
                        return 100
                    elif rank == 2:
                        return 80
                    else:
                        return 60
                else:  # 4个或更多成员
                    if rank == 1:
                        return 100
                    elif rank == 2:
                        return 80
                    elif rank == 3:
                        return 60
                    else:
                        return 40
            
        except Exception as e:
            print(f"获取学生映射得分失败: {e}")
            return None
        finally:
            conn.close()

    def get_student_ticket_stars(self, student_id):
        """获取学生在工单系统和问答系统中获得的星星总数"""
        conn = self.get_connection()
        try:
            # 获取工单星星数
            ticket_cursor = conn.execute('''
                SELECT COALESCE(SUM(tr.rating), 0) as ticket_stars
                FROM ticket_replies tr
                JOIN tickets t ON tr.ticket_id = t.id
                WHERE tr.author_id = ? AND tr.rating IS NOT NULL
            ''', (student_id,))
            
            ticket_result = ticket_cursor.fetchone()
            ticket_stars = ticket_result[0] if ticket_result else 0
            
            # 获取问答星星数
            qa_cursor = conn.execute('''
                SELECT COALESCE(SUM(stars_earned), 0) as qa_stars
                FROM qa_responses
                WHERE student_id = ? AND stars_earned IS NOT NULL
            ''', (student_id,))
            
            qa_result = qa_cursor.fetchone()
            qa_stars = qa_result[0] if qa_result else 0
            
            # 返回总和
            total_stars = ticket_stars + qa_stars
            return total_stars
            
        except Exception as e:
            print(f"获取学生星星数失败: {e}")
            return 0
        finally:
            conn.close()

    def get_top_ticket_stars_students(self, class_name, limit=3):
        """获取星星数前三名的学生（包括工单和问答）"""
        conn = self.get_connection()
        try:
            cursor = conn.execute('''
                SELECT u.id, u.username, u.name, u.class_name, g.group_name,
                       COALESCE((
                           SELECT SUM(tr.rating)
                           FROM ticket_replies tr
                           JOIN tickets t ON tr.ticket_id = t.id
                           WHERE tr.author_id = u.id AND tr.rating IS NOT NULL
                       ), 0) as ticket_stars,
                       COALESCE((
                           SELECT SUM(stars_earned)
                           FROM qa_responses
                           WHERE student_id = u.id AND stars_earned IS NOT NULL
                       ), 0) as qa_stars
                FROM users u
                LEFT JOIN group_members gm ON u.id = gm.user_id
                LEFT JOIN groups g ON gm.group_id = g.id
                WHERE u.class_name = ? AND u.role = 'student'
                ORDER BY (ticket_stars + qa_stars) DESC, u.username
                LIMIT ?
            ''', (class_name, limit))
            
            students = cursor.fetchall()
            # 为每个学生计算总星星数
            result = []
            for student in students:
                student_dict = dict(student)
                student_dict['ticket_stars'] = student_dict['ticket_stars'] + student_dict['qa_stars']
                result.append(student_dict)
            
            return result
            
        except Exception as e:
            print(f"获取星星数前三名失败: {e}")
            return []
        finally:
            conn.close()
    
    # 黑板报相关方法
    def create_bulletin(self, title, content, content_html, files, author_id):
        """创建黑板报"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO bulletins (title, content, content_html, files, author_id, is_published)
                VALUES (?, ?, ?, ?, ?, 0)
            ''', (title, content, content_html, files, author_id))
            
            bulletin_id = cursor.lastrowid
            conn.commit()
            return bulletin_id
            
        except Exception as e:
            print(f"创建黑板报失败: {e}")
            return None
        finally:
            conn.close()
    
    def update_bulletin(self, bulletin_id, title, content, content_html, files, author_id):
        """更新黑板报"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE bulletins 
                SET title = ?, content = ?, content_html = ?, files = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND author_id = ?
            ''', (title, content, content_html, files, bulletin_id, author_id))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except Exception as e:
            print(f"更新黑板报失败: {e}")
            return False
        finally:
            conn.close()
    
    def publish_bulletin(self, bulletin_id, author_id):
        """发布黑板报"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE bulletins 
                SET is_published = 1, updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND author_id = ?
            ''', (bulletin_id, author_id))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except Exception as e:
            print(f"发布黑板报失败: {e}")
            return False
        finally:
            conn.close()
    
    def unpublish_bulletin(self, bulletin_id, author_id):
        """取消发布黑板报"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE bulletins 
                SET is_published = 0, updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND author_id = ?
            ''', (bulletin_id, author_id))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except Exception as e:
            print(f"取消发布黑板报失败: {e}")
            return False
        finally:
            conn.close()
    
    def get_bulletins(self, author_id=None, published_only=False):
        """获取黑板报列表"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            if published_only:
                cursor.execute('''
                    SELECT b.*, u.name as author_name, u.username as author_username
                    FROM bulletins b
                    JOIN users u ON b.author_id = u.id
                    WHERE b.is_published = 1
                    ORDER BY b.updated_at DESC
                ''')
            elif author_id:
                cursor.execute('''
                    SELECT b.*, u.name as author_name, u.username as author_username
                    FROM bulletins b
                    JOIN users u ON b.author_id = u.id
                    WHERE b.author_id = ?
                    ORDER BY b.updated_at DESC
                ''', (author_id,))
            else:
                cursor.execute('''
                    SELECT b.*, u.name as author_name, u.username as author_username
                    FROM bulletins b
                    JOIN users u ON b.author_id = u.id
                    ORDER BY b.updated_at DESC
                ''')
            
            bulletins = cursor.fetchall()
            return [dict(bulletin) for bulletin in bulletins]
            
        except Exception as e:
            print(f"获取黑板报列表失败: {e}")
            return []
        finally:
            conn.close()
    
    def get_bulletin_by_id(self, bulletin_id):
        """根据ID获取黑板报详情"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT b.*, u.name as author_name, u.username as author_username
                FROM bulletins b
                JOIN users u ON b.author_id = u.id
                WHERE b.id = ?
            ''', (bulletin_id,))
            
            bulletin = cursor.fetchone()
            return dict(bulletin) if bulletin else None
            
        except Exception as e:
            print(f"获取黑板报详情失败: {e}")
            return None
        finally:
            conn.close()
    
    def delete_bulletin(self, bulletin_id, author_id):
        """删除黑板报"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                DELETE FROM bulletins 
                WHERE id = ? AND author_id = ?
            ''', (bulletin_id, author_id))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except Exception as e:
            print(f"删除黑板报失败: {e}")
            return False
        finally:
            conn.close()
    
    # 问答系统相关方法
    def create_qa_activity(self, question_content, question_type, correct_answer, 
                          options, reward_stars, time_limit, class_name, creator_id):
        """创建问答活动"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # 验证输入参数
            if not question_content or not question_content.strip():
                raise ValueError("问题内容不能为空")
            
            if not question_type or question_type not in ['choice', 'open']:
                raise ValueError("问题类型必须是'choice'或'open'")
            
            if question_type == 'choice' and not correct_answer:
                raise ValueError("选择题必须指定正确答案")
            
            if not class_name or not class_name.strip():
                raise ValueError("班级名称不能为空")
            
            if not creator_id:
                raise ValueError("创建者ID不能为空")
            
            if reward_stars < 1 or reward_stars > 10:
                raise ValueError("奖励星星数必须在1-10之间")
            
            if time_limit < 10 or time_limit > 300:
                raise ValueError("时间限制必须在10-300秒之间")
            
            # 检查班级是否存在
            cursor.execute('SELECT COUNT(*) FROM users WHERE class_name = ? AND role = "student"', (class_name,))
            student_count = cursor.fetchone()[0]
            if student_count == 0:
                raise ValueError(f"班级'{class_name}'中没有学生")
            
            # 检查创建者是否存在
            cursor.execute('SELECT COUNT(*) FROM users WHERE id = ?', (creator_id,))
            creator_exists = cursor.fetchone()[0]
            if creator_exists == 0:
                raise ValueError("创建者不存在")
            
            cursor.execute('''
                INSERT INTO qa_activities (question_content, question_type, correct_answer, 
                                         options, reward_stars, time_limit, class_name, creator_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (question_content, question_type, correct_answer, options, 
                  reward_stars, time_limit, class_name, creator_id))
            
            activity_id = cursor.lastrowid
            conn.commit()
            return activity_id
            
        except Exception as e:
            print(f"创建问答活动失败: {e}")
            conn.rollback()
            raise e  # 重新抛出异常，让调用者知道具体错误
        finally:
            conn.close()
    
    def update_qa_activity(self, activity_id, question_content, question_type, correct_answer,
                          options, reward_stars, time_limit, class_name, creator_id):
        """更新问答活动"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE qa_activities 
                SET question_content = ?, question_type = ?, correct_answer = ?,
                    options = ?, reward_stars = ?, time_limit = ?, class_name = ?
                WHERE id = ? AND creator_id = ?
            ''', (question_content, question_type, correct_answer, options,
                  reward_stars, time_limit, class_name, activity_id, creator_id))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except Exception as e:
            print(f"更新问答活动失败: {e}")
            return False
        finally:
            conn.close()
    
    def start_qa_activity(self, activity_id, creator_id):
        """开始问答活动"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE qa_activities 
                SET status = 'active', start_time = datetime('now', 'localtime')
                WHERE id = ? AND creator_id = ?
            ''', (activity_id, creator_id))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except Exception as e:
            print(f"开始问答活动失败: {e}")
            return False
        finally:
            conn.close()
    
    def finish_qa_activity(self, activity_id, creator_id):
        """结束问答活动"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE qa_activities 
                SET status = 'finished', end_time = datetime('now', 'localtime')
                WHERE id = ? AND creator_id = ?
            ''', (activity_id, creator_id))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except Exception as e:
            print(f"结束问答活动失败: {e}")
            return False
        finally:
            conn.close()
    
    def auto_finish_expired_activities(self):
        """自动结束已过期的活动"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE qa_activities 
                SET status = 'finished', end_time = datetime('now', 'localtime')
                WHERE status = 'active' 
                AND start_time IS NOT NULL
                AND (julianday('now', 'localtime') - julianday(start_time)) * 86400 >= time_limit
            ''')
            
            updated_count = cursor.rowcount
            conn.commit()
            
            if updated_count > 0:
                print(f"自动结束了 {updated_count} 个过期活动")
            
            return updated_count
            
        except Exception as e:
            print(f"自动结束过期活动失败: {e}")
            conn.rollback()
            return 0
        finally:
            conn.close()
    
    def get_qa_activities(self, creator_id=None, class_name=None, status=None):
        """获取问答活动列表"""
        # 先自动结束过期的活动
        self.auto_finish_expired_activities()
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            query = '''
                SELECT qa.*, u.name as creator_name, u.username as creator_username
                FROM qa_activities qa
                JOIN users u ON qa.creator_id = u.id
                WHERE 1=1
            '''
            params = []
            
            if creator_id:
                query += ' AND qa.creator_id = ?'
                params.append(creator_id)
            
            if class_name:
                query += ' AND qa.class_name = ?'
                params.append(class_name)
            
            if status:
                query += ' AND qa.status = ?'
                params.append(status)
            
            query += ' ORDER BY qa.created_at DESC'
            
            cursor.execute(query, params)
            activities = cursor.fetchall()
            return [dict(activity) for activity in activities]
            
        except Exception as e:
            print(f"获取问答活动列表失败: {e}")
            return []
        finally:
            conn.close()
    
    def get_qa_activity_by_id(self, activity_id):
        """根据ID获取问答活动详情"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT qa.*, u.name as creator_name, u.username as creator_username
                FROM qa_activities qa
                JOIN users u ON qa.creator_id = u.id
                WHERE qa.id = ?
            ''', (activity_id,))
            
            activity = cursor.fetchone()
            return dict(activity) if activity else None
            
        except Exception as e:
            print(f"获取问答活动详情失败: {e}")
            return None
        finally:
            conn.close()
    
    def submit_qa_response(self, activity_id, student_id, answer):
        """提交问答回答"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # 获取活动信息
            activity = self.get_qa_activity_by_id(activity_id)
            if not activity:
                return False
            
            # 判断答案是否正确
            is_correct = False
            stars_earned = 0
            
            if activity['question_type'] == 'choice':
                # 选择题：比较答案（支持多选）
                # 将答案按逗号分割并排序后比较
                student_answers = sorted(answer.split(',')) if answer else []
                correct_answers = sorted(activity['correct_answer'].split(',')) if activity['correct_answer'] else []
                is_correct = (student_answers == correct_answers)
            else:
                # 开放式问题：需要教师手动评分，暂时标记为待评分
                is_correct = False
            
            if is_correct:
                stars_earned = activity['reward_stars']
            
            # 插入或更新回答（记录抢答时间）
            cursor.execute('''
                INSERT OR REPLACE INTO qa_responses 
                (activity_id, student_id, answer, is_correct, stars_earned, response_time)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (activity_id, student_id, answer, is_correct, stars_earned))
            
            conn.commit()
            return True
            
        except Exception as e:
            print(f"提交问答回答失败: {e}")
            return False
        finally:
            conn.close()
    
    def get_qa_responses(self, activity_id):
        """获取问答活动的所有回答"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT qr.*, u.name as student_name, u.username as student_username, u.class_name
                FROM qa_responses qr
                JOIN users u ON qr.student_id = u.id
                WHERE qr.activity_id = ?
                ORDER BY qr.response_time ASC
            ''', (activity_id,))
            
            responses = cursor.fetchall()
            return [dict(response) for response in responses]
            
        except Exception as e:
            print(f"获取问答回答失败: {e}")
            return []
        finally:
            conn.close()
    
    def get_qa_leaderboard(self, class_name, limit=10):
        """获取问答排行榜"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT u.id, u.name, u.username, 
                       COALESCE(SUM(qr.stars_earned), 0) as total_stars,
                       COUNT(qr.id) as total_responses,
                       COUNT(CASE WHEN qr.is_correct = 1 THEN 1 END) as correct_responses
                FROM users u
                LEFT JOIN qa_responses qr ON u.id = qr.student_id
                LEFT JOIN qa_activities qa ON qr.activity_id = qa.id
                WHERE u.class_name = ? AND u.role = 'student'
                GROUP BY u.id, u.name, u.username
                ORDER BY total_stars DESC, correct_responses DESC
                LIMIT ?
            ''', (class_name, limit))
            
            leaderboard = cursor.fetchall()
            return [dict(row) for row in leaderboard]
            
        except Exception as e:
            print(f"获取问答排行榜失败: {e}")
            return []
        finally:
            conn.close()
    
    def delete_qa_activity(self, activity_id, creator_id):
        """删除问答活动"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # 先删除相关回答
            cursor.execute('DELETE FROM qa_responses WHERE activity_id = ?', (activity_id,))
            
            # 删除活动
            cursor.execute('''
                DELETE FROM qa_activities 
                WHERE id = ? AND creator_id = ?
            ''', (activity_id, creator_id))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except Exception as e:
            print(f"删除问答活动失败: {e}")
            return False
        finally:
            conn.close()
    
    def get_all_classes(self):
        """获取所有班级列表"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT DISTINCT class_name 
                FROM users 
                WHERE role = 'student' AND class_name IS NOT NULL AND class_name != ''
                ORDER BY class_name
            ''')
            
            classes = cursor.fetchall()
            return [row[0] for row in classes]
            
        except Exception as e:
            print(f"获取班级列表失败: {e}")
            return []
        finally:
            conn.close()
    
    # ==================== 题库管理 ====================
    
    def create_question(self, title, question_content, question_type, correct_answer='', options='', 
                       reward_stars=1, time_limit=60, class_name='', creator_id=None):
        """创建题库题目"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO question_bank 
                (title, question_content, question_type, correct_answer, options, 
                 reward_stars, time_limit, class_name, creator_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (title, question_content, question_type, correct_answer, options,
                  reward_stars, time_limit, class_name, creator_id))
            
            conn.commit()
            return cursor.lastrowid
            
        except Exception as e:
            print(f"创建题库题目失败: {e}")
            conn.rollback()
            return None
        finally:
            conn.close()
    
    def get_questions(self, creator_id=None, question_type=None, class_name=None):
        """获取题库题目列表"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            query = '''
                SELECT qb.*, u.name as creator_name, u.username as creator_username
                FROM question_bank qb
                JOIN users u ON qb.creator_id = u.id
                WHERE 1=1
            '''
            params = []
            
            if creator_id:
                query += ' AND qb.creator_id = ?'
                params.append(creator_id)
            
            if question_type:
                query += ' AND qb.question_type = ?'
                params.append(question_type)
            
            if class_name:
                query += ' AND qb.class_name = ?'
                params.append(class_name)
            
            query += ' ORDER BY qb.created_at DESC'
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            questions = []
            for row in rows:
                question = {
                    'id': row[0],
                    'title': row[1],
                    'question_content': row[2],
                    'question_type': row[3],
                    'correct_answer': row[4],
                    'options': row[5],
                    'reward_stars': row[6],
                    'time_limit': row[7],
                    'class_name': row[8],
                    'creator_id': row[9],
                    'created_at': row[10],
                    'updated_at': row[11],
                    'creator_name': row[12],
                    'creator_username': row[13]
                }
                questions.append(question)
            
            return questions
            
        except Exception as e:
            print(f"获取题库题目失败: {e}")
            return []
        finally:
            conn.close()
    
    def get_question_by_id(self, question_id):
        """根据ID获取题库题目"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT qb.*, u.name as creator_name, u.username as creator_username
                FROM question_bank qb
                JOIN users u ON qb.creator_id = u.id
                WHERE qb.id = ?
            ''', (question_id,))
            
            row = cursor.fetchone()
            if row:
                return {
                    'id': row[0],
                    'title': row[1],
                    'question_content': row[2],
                    'question_type': row[3],
                    'correct_answer': row[4],
                    'options': row[5],
                    'reward_stars': row[6],
                    'time_limit': row[7],
                    'class_name': row[8],
                    'creator_id': row[9],
                    'created_at': row[10],
                    'updated_at': row[11],
                    'creator_name': row[12],
                    'creator_username': row[13]
                }
            return None
            
        except Exception as e:
            print(f"获取题库题目失败: {e}")
            return None
        finally:
            conn.close()
    
    def update_question(self, question_id, title, question_content, question_type, correct_answer='', 
                       options='', reward_stars=1, time_limit=60, class_name=''):
        """更新题库题目"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE question_bank 
                SET title = ?, question_content = ?, question_type = ?, correct_answer = ?, 
                    options = ?, reward_stars = ?, time_limit = ?, class_name = ?, 
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (title, question_content, question_type, correct_answer, options,
                  reward_stars, time_limit, class_name, question_id))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except Exception as e:
            print(f"更新题库题目失败: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    
    def delete_question(self, question_id, creator_id):
        """删除题库题目"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                DELETE FROM question_bank 
                WHERE id = ? AND creator_id = ?
            ''', (question_id, creator_id))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except Exception as e:
            print(f"删除题库题目失败: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    
    def export_questions_to_json(self, creator_id=None, question_type=None, class_name=None):
        """导出题库题目为JSON格式"""
        questions = self.get_questions(creator_id, question_type, class_name)
        
        export_data = {
            'export_time': datetime.datetime.now().isoformat(),
            'total_questions': len(questions),
            'questions': []
        }
        
        for question in questions:
            question_data = {
                'title': question['title'],
                'question_content': question['question_content'],
                'question_type': question['question_type'],
                'correct_answer': question['correct_answer'],
                'options': question['options'],
                'reward_stars': question['reward_stars'],
                'time_limit': question['time_limit'],
                'class_name': question['class_name']
            }
            export_data['questions'].append(question_data)
        
        return json.dumps(export_data, ensure_ascii=False, indent=2)
    
    def import_questions_from_json(self, json_data, creator_id):
        """从JSON格式导入题库题目"""
        try:
            print(f"开始解析JSON数据...")
            data = json.loads(json_data)
            questions = data.get('questions', [])
            print(f"找到 {len(questions)} 道题目")
            
            imported_count = 0
            for i, question_data in enumerate(questions):
                print(f"处理第 {i+1} 道题目: {question_data.get('title', '无标题')}")
                
                # 验证必要字段
                if not question_data.get('title'):
                    print(f"跳过第 {i+1} 道题目: 缺少标题")
                    continue
                
                if not question_data.get('question_content'):
                    print(f"跳过第 {i+1} 道题目: 缺少题目内容")
                    continue
                
                success = self.create_question(
                    title=question_data.get('title', ''),
                    question_content=question_data.get('question_content', ''),
                    question_type=question_data.get('question_type', 'open'),
                    correct_answer=question_data.get('correct_answer', ''),
                    options=question_data.get('options', ''),
                    reward_stars=question_data.get('reward_stars', 1),
                    time_limit=question_data.get('time_limit', 60),
                    class_name=question_data.get('class_name', ''),
                    creator_id=creator_id
                )
                
                if success:
                    imported_count += 1
                    print(f"第 {i+1} 道题目导入成功")
                else:
                    print(f"第 {i+1} 道题目导入失败")
            
            print(f"导入完成，成功导入 {imported_count} 道题目")
            return imported_count
            
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {e}")
            return 0
        except Exception as e:
            print(f"导入题库题目失败: {e}")
            import traceback
            traceback.print_exc()
            return 0


# 创建全局数据库实例
db = Database()
