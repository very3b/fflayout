from flask import Blueprint

# 创建主蓝图
main_bp = Blueprint('main', __name__)

# 创建教师蓝图
teacher_bp = Blueprint('teacher', __name__, url_prefix='/teacher')

# 创建学生蓝图
student_bp = Blueprint('student', __name__, url_prefix='/student')

# 导入路由
from .auth import *
from .teacher_views import *
from .student_views import *
