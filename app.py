from flask import Flask
from database import db
from views import main_bp, teacher_bp, student_bp
from views.ticket_views import ticket_bp
from views.bulletin_views import bulletin_bp
from views.qa_views import qa_bp
from views.question_bank_views import question_bank_bp
from config import Config
import json

app = Flask(__name__)
app.secret_key = Config.SECRET_KEY

# 添加自定义过滤器
@app.template_filter('from_json')
def from_json_filter(value):
    try:
        return json.loads(value) if value else []
    except:
        return []

# 注册蓝图
app.register_blueprint(main_bp)
app.register_blueprint(teacher_bp)
app.register_blueprint(student_bp)
app.register_blueprint(ticket_bp)
app.register_blueprint(bulletin_bp)
app.register_blueprint(qa_bp)
app.register_blueprint(question_bank_bp)

if __name__ == '__main__':
    db.init_db()
    db.create_default_admin()
    db.create_ai_robots()
    app.run(debug=True)
