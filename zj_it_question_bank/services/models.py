"""
浙江省信息技术学科个人题库与试卷管理系统 - 核心数据模型
V3.0 终极执行版
"""
from datetime import datetime, timedelta
from flask_sqlalchemy import SQLAlchemy
import json

db = SQLAlchemy()

# ==================== 知识点标签体系 ====================
class KnowledgePoint(db.Model):
    """知识点树 - 支持自定义修改"""
    __tablename__ = 'knowledge_points'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)  # 知识点名称
    code = db.Column(db.String(50), unique=True, nullable=False)  # 知识点编码（考纲标准）
    parent_id = db.Column(db.Integer, db.ForeignKey('knowledge_points.id'), nullable=True)
    level = db.Column(db.Integer, default=1)  # 层级：1-教材，2-章节，3-知识点
    is_custom = db.Column(db.Boolean, default=False)  # 是否自定义知识点
    category = db.Column(db.String(50))  # 类别：必修1/必修2/选择性必修1/2/3
    
    children = db.relationship('KnowledgePoint', backref=db.backref('parent', remote_side=[id]))
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'parent_id': self.parent_id,
            'level': self.level,
            'is_custom': self.is_custom,
            'category': self.category
        }


# ==================== 试题管理 ====================
class Question(db.Model):
    """试题表 - 支持多种题型"""
    __tablename__ = 'questions'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.Text, nullable=False)  # 题干
    question_type = db.Column(db.String(50), nullable=False)  # 题型
    difficulty = db.Column(db.Integer, default=2)  # 难度：1-易，2-中，3-难
    score = db.Column(db.Float, default=2.0)  # 分值
    
    # 代码填空相关
    code_content = db.Column(db.Text)  # 代码内容
    fill_blanks = db.Column(db.Text)  # JSON存储填空信息：[{"blank_id": 1, "answer": "...", "score": 2}]
    
    # 表格/图片相关
    table_data = db.Column(db.Text)  # JSON存储表格数据
    images = db.Column(db.Text)  # JSON存储图片路径列表
    
    # 解析区（富文本，支持图片、代码块、LaTeX）
    analysis = db.Column(db.Text)
    
    # 标签关联
    knowledge_point_ids = db.Column(db.Text)  # JSON存储关联的知识点ID列表
    
    # 生命周期管理
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    deleted_at = db.Column(db.DateTime, nullable=True)  # 逻辑删除时间
    is_deleted = db.Column(db.Boolean, default=False)
    
    def get_fill_blanks(self):
        """获取填空信息列表"""
        if self.fill_blanks:
            return json.loads(self.fill_blanks)
        return []
    
    def set_fill_blanks(self, blanks):
        """设置填空信息"""
        self.fill_blanks = json.dumps(blanks, ensure_ascii=False)
    
    def get_knowledge_points(self):
        """获取关联的知识点ID列表"""
        if self.knowledge_point_ids:
            return json.loads(self.knowledge_point_ids)
        return []
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'question_type': self.question_type,
            'difficulty': self.difficulty,
            'score': self.score,
            'code_content': self.code_content,
            'fill_blanks': self.get_fill_blanks(),
            'table_data': json.loads(self.table_data) if self.table_data else None,
            'images': json.loads(self.images) if self.images else [],
            'analysis': self.analysis,
            'knowledge_point_ids': self.get_knowledge_points(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'is_deleted': self.is_deleted
        }
    
    def is_in_recycle_bin(self):
        """判断是否在回收站（已删除但未到30天）"""
        if not self.deleted_at:
            return False
        return (datetime.now() - self.deleted_at).days < 30


# ==================== 试卷管理 ====================
class ExamPaper(db.Model):
    """试卷表"""
    __tablename__ = 'exam_papers'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(500), nullable=False)  # 试卷标题
    paper_type = db.Column(db.String(50), nullable=False)  # 试卷类型：学考/选考
    total_score = db.Column(db.Float, default=50.0)  # 总分
    
    # 题目结构（JSON存储大题和小题结构）
    # 结构示例：[{"major_num": 1, "title": "一、选择题", "questions": [{"q_id": 1, "score": 2}, ...]}, ...]
    structure = db.Column(db.Text, nullable=False)
    
    # 版本控制
    version = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 自定义样式
    header_config = db.Column(db.Text)  # 页眉配置
    footer_config = db.Column(db.Text)  # 页脚配置
    seal_line = db.Column(db.Boolean, default=True)  # 是否显示密封线
    
    def get_structure(self):
        """获取试卷结构"""
        return json.loads(self.structure) if self.structure else []
    
    def set_structure(self, structure):
        """设置试卷结构"""
        self.structure = json.dumps(structure, ensure_ascii=False)
    
    def get_header_config(self):
        return json.loads(self.header_config) if self.header_config else {}
    
    def get_footer_config(self):
        return json.loads(self.footer_config) if self.footer_config else {}
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'paper_type': self.paper_type,
            'total_score': self.total_score,
            'structure': self.get_structure(),
            'version': self.version,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'header_config': self.get_header_config(),
            'footer_config': self.get_footer_config(),
            'seal_line': self.seal_line
        }


class ExamPaperVersion(db.Model):
    """试卷版本历史表 - 支持回滚"""
    __tablename__ = 'exam_paper_versions'
    
    id = db.Column(db.Integer, primary_key=True)
    paper_id = db.Column(db.Integer, db.ForeignKey('exam_papers.id'), nullable=False)
    version = db.Column(db.Integer, nullable=False)
    structure_snapshot = db.Column(db.Text, nullable=False)  # 版本快照
    saved_at = db.Column(db.DateTime, default=datetime.now)
    note = db.Column(db.String(500))  # 版本备注
    
    paper = db.relationship('ExamPaper', backref=db.backref('versions', lazy='dynamic'))


# ==================== 统计分析 ====================
class QuestionStatistics(db.Model):
    """题库统计缓存表"""
    __tablename__ = 'question_statistics'
    
    id = db.Column(db.Integer, primary_key=True)
    stat_date = db.Column(db.Date, default=datetime.now().date)
    tech_stack = db.Column(db.Text)  # JSON：{"Python": 100, "Pandas": 50, ...}
    algorithm_dist = db.Column(db.Text)  # JSON：{"排序": 30, "二分": 20, ...}
    coverage_analysis = db.Column(db.Text)  # JSON：知识点覆盖分析
    
    def get_tech_stack(self):
        return json.loads(self.tech_stack) if self.tech_stack else {}
    
    def get_algorithm_dist(self):
        return json.loads(self.algorithm_dist) if self.algorithm_dist else {}
    
    def get_coverage_analysis(self):
        return json.loads(self.coverage_analysis) if self.coverage_analysis else {}
