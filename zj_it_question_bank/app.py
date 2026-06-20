"""
浙江省信息技术学科个人题库与试卷管理系统 - Flask 应用主入口
V3.0 终极执行版
"""
import os
import json
from flask import Flask, request, jsonify, render_template, send_from_directory, make_response
from werkzeug.utils import secure_filename

from services.models import db, Question, KnowledgePoint, ExamPaper, ExamPaperVersion
from services.services import (
    KnowledgePointService, QuestionService, ExamPaperService, ImageService
)


def create_app():
    """应用工厂函数"""
    app = Flask(__name__)
    
    # 配置
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///question_bank.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB 最大上传
    
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'svg'}
    
    # 初始化数据库
    db.init_app(app)
    
    # 确保上传目录存在
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    with app.app_context():
        db.create_all()
        # 初始化默认知识点树（如果为空）
        init_default_knowledge_points()
    
    # ==================== 路由定义 ====================
    
    @app.route('/')
    def index():
        """首页"""
        return render_template('index.html')
    
    @app.route('/questions')
    def questions_page():
        """题库管理页面"""
        return render_template('questions.html')
    
    @app.route('/papers')
    def papers_page():
        """试卷管理页面"""
        return render_template('papers.html')
    
    @app.route('/statistics')
    def statistics_page():
        """统计分析页面"""
        return render_template('statistics.html')
    
    # ========== API: 知识点管理 ==========
    
    @app.route('/api/knowledge-points', methods=['GET'])
    def get_knowledge_points():
        """获取知识点树"""
        tree = KnowledgePointService.get_tree()
        return jsonify(tree)
    
    @app.route('/api/knowledge-points', methods=['POST'])
    def add_knowledge_point():
        """添加知识点"""
        data = request.json
        point, error = KnowledgePointService.add_point(
            name=data.get('name'),
            code=data.get('code'),
            parent_id=data.get('parent_id'),
            level=data.get('level', 1),
            category=data.get('category', '')
        )
        
        if error:
            return jsonify({'error': error}), 400
        
        return jsonify(point.to_dict()), 201
    
    @app.route('/api/knowledge-points/<int:point_id>', methods=['PUT'])
    def update_knowledge_point(point_id):
        """更新知识点"""
        data = request.json
        point, error = KnowledgePointService.update_point(
            point_id,
            name=data.get('name'),
            code=data.get('code'),
            category=data.get('category')
        )
        
        if error:
            return jsonify({'error': error}), 400
        
        return jsonify(point.to_dict())
    
    @app.route('/api/knowledge-points/<int:point_id>', methods=['DELETE'])
    def delete_knowledge_point(point_id):
        """删除知识点"""
        success, error = KnowledgePointService.delete_point(point_id)
        
        if not success:
            return jsonify({'error': error}), 400
        
        return jsonify({'message': '删除成功'})
    
    @app.route('/api/knowledge-points/export', methods=['GET'])
    def export_knowledge_points():
        """导出知识点"""
        json_data = KnowledgePointService.export_to_json()
        response = make_response(json_data)
        response.headers['Content-Type'] = 'application/json'
        response.headers['Content-Disposition'] = 'attachment; filename=knowledge_points.json'
        return response
    
    @app.route('/api/knowledge-points/import', methods=['POST'])
    def import_knowledge_points():
        """导入知识点"""
        if 'file' not in request.files:
            return jsonify({'error': '未找到上传文件'}), 400
        
        file = request.files['file']
        incremental = request.form.get('incremental', 'true').lower() == 'true'
        
        json_data = file.read().decode('utf-8')
        count, error = KnowledgePointService.import_from_json(json_data, incremental)
        
        if error:
            return jsonify({'error': error}), 400
        
        return jsonify({'message': f'成功导入 {count} 个知识点'})
    
    # ========== API: 试题管理 ==========
    
    @app.route('/api/questions', methods=['GET'])
    def get_questions():
        """获取试题列表（支持搜索和过滤）"""
        keyword = request.args.get('keyword', '')
        knowledge_point_id = request.args.get('knowledge_point_id', type=int)
        question_type = request.args.get('question_type', '')
        in_recycle_bin = request.args.get('in_recycle_bin', 'false').lower() == 'true'
        
        questions = QuestionService.search(
            keyword=keyword,
            knowledge_point_id=knowledge_point_id,
            question_type=question_type,
            in_recycle_bin=in_recycle_bin
        )
        
        return jsonify([q.to_dict() for q in questions])
    
    @app.route('/api/questions', methods=['POST'])
    def create_question():
        """创建试题"""
        data = request.json
        
        # 验证必填字段
        if not data.get('title'):
            return jsonify({'error': '题干不能为空'}), 400
        
        question, error = QuestionService.create_question(
            title=data['title'],
            question_type=data['question_type'],
            difficulty=data.get('difficulty', 2),
            score=data.get('score', 2.0),
            code_content=data.get('code_content'),
            fill_blanks=data.get('fill_blanks'),
            table_data=data.get('table_data'),
            images=data.get('images'),
            analysis=data.get('analysis'),
            knowledge_point_ids=data.get('knowledge_point_ids')
        )
        
        if error:
            return jsonify({'error': error}), 400
        
        return jsonify(question.to_dict()), 201
    
    @app.route('/api/questions/<int:question_id>', methods=['GET'])
    def get_question(question_id):
        """获取单个试题详情"""
        question = Question.query.get(question_id)
        if not question:
            return jsonify({'error': '试题不存在'}), 404
        
        return jsonify(question.to_dict())
    
    @app.route('/api/questions/<int:question_id>', methods=['PUT'])
    def update_question(question_id):
        """更新试题"""
        data = request.json
        question, error = QuestionService.update_question(question_id, **data)
        
        if error:
            return jsonify({'error': error}), 400
        
        return jsonify(question.to_dict())
    
    @app.route('/api/questions/<int:question_id>', methods=['DELETE'])
    def delete_question(question_id):
        """删除试题（进入回收站）"""
        success, error = QuestionService.delete_question(question_id)
        
        if not success:
            return jsonify({'error': error}), 400
        
        return jsonify({'message': '已移至回收站'})
    
    @app.route('/api/questions/<int:question_id>/restore', methods=['POST'])
    def restore_question(question_id):
        """从回收站恢复试题"""
        success, error = QuestionService.restore_question(question_id)
        
        if not success:
            return jsonify({'error': error}), 400
        
        return jsonify({'message': '恢复成功'})
    
    @app.route('/api/questions/<int:question_id>/permanent-delete', methods=['DELETE'])
    def permanently_delete_question(question_id):
        """彻底物理删除试题"""
        success, error = QuestionService.permanently_delete(question_id)
        
        if not success:
            return jsonify({'error': error}), 400
        
        return jsonify({'message': '已彻底删除'})
    
    @app.route('/api/questions/batch-import', methods=['POST'])
    def batch_import_questions():
        """批量导入试题"""
        if 'file' not in request.files:
            return jsonify({'error': '未找到上传文件'}), 400
        
        file = request.files['file']
        conflict_handler = request.form.get('conflict_handler', 'manual')
        
        try:
            json_data = file.read().decode('utf-8')
            questions_data = json.loads(json_data)
            
            results = QuestionService.batch_import(questions_data, conflict_handler)
            
            if conflict_handler == 'manual' and results['conflicts']:
                # 返回冲突列表让前端处理
                return jsonify(results), 207  # Multi-Status
            
            return jsonify(results)
        except Exception as e:
            return jsonify({'error': str(e)}), 400
    
    @app.route('/api/questions/recycle-bin/cleanup', methods=['POST'])
    def cleanup_recycle_bin():
        """清理回收站"""
        count = QuestionService.cleanup_recycle_bin()
        return jsonify({'message': f'清理了 {count} 道试题'})
    
    @app.route('/api/questions/statistics', methods=['GET'])
    def get_question_statistics():
        """获取题库统计"""
        stats = QuestionService.get_statistics()
        return jsonify(stats)
    
    # ========== API: 图片上传 ==========
    
    @app.route('/api/upload', methods=['POST'])
    def upload_file():
        """上传图片"""
        if 'file' not in request.files:
            return jsonify({'error': '未找到上传文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': '未选择文件'}), 400
        
        if file and allowed_file(file.filename, {'png', 'jpg', 'jpeg', 'gif', 'svg'}):
            filename = secure_filename(file.filename)
            # 添加时间戳避免重名
            import time
            timestamp = int(time.time())
            filename = f"{timestamp}_{filename}"
            
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # 压缩图片
            mode = request.form.get('mode', 'standard')
            compressed_path = ImageService.compress_image(filepath, mode)
            
            # 返回相对路径
            relative_path = f"/static/uploads/{os.path.basename(compressed_path)}"
            
            return jsonify({'path': relative_path})
        
        return jsonify({'error': '不支持的文件格式'}), 400
    
    def allowed_file(filename, allowed_extensions):
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in allowed_extensions
    
    # ========== API: 试卷管理 ==========
    
    @app.route('/api/papers', methods=['GET'])
    def get_papers():
        """获取试卷列表"""
        papers = ExamPaper.query.order_by(ExamPaper.created_at.desc()).all()
        return jsonify([p.to_dict() for p in papers])
    
    @app.route('/api/papers', methods=['POST'])
    def create_paper():
        """创建试卷"""
        data = request.json
        
        paper, error = ExamPaperService.create_paper(
            title=data.get('title', '未命名试卷'),
            paper_type=data.get('paper_type', '学考'),
            structure=data.get('structure')
        )
        
        if error:
            return jsonify({'error': error}), 400
        
        return jsonify(paper.to_dict()), 201
    
    @app.route('/api/papers/<int:paper_id>', methods=['GET'])
    def get_paper(paper_id):
        """获取试卷详情"""
        paper = ExamPaper.query.get(paper_id)
        if not paper:
            return jsonify({'error': '试卷不存在'}), 404
        
        return jsonify(paper.to_dict())
    
    @app.route('/api/papers/<int:paper_id>', methods=['PUT'])
    def update_paper(paper_id):
        """更新试卷"""
        data = request.json
        paper = ExamPaper.query.get(paper_id)
        
        if not paper:
            return jsonify({'error': '试卷不存在'}), 404
        
        # 保存新版本
        structure = data.get('structure', paper.get_structure())
        note = data.get('version_note', '')
        
        version, error = ExamPaperService.save_paper_version(paper_id, structure, note)
        
        if error:
            return jsonify({'error': error}), 400
        
        # 更新其他字段
        if 'title' in data:
            paper.title = data['title']
        if 'header_config' in data:
            paper.header_config = json.dumps(data['header_config'], ensure_ascii=False)
        if 'footer_config' in data:
            paper.footer_config = json.dumps(data['footer_config'], ensure_ascii=False)
        if 'seal_line' in data:
            paper.seal_line = data['seal_line']
        
        db.session.commit()
        
        return jsonify(paper.to_dict())
    
    @app.route('/api/papers/<int:paper_id>/versions', methods=['GET'])
    def get_paper_versions(paper_id):
        """获取版本历史"""
        history = ExamPaperService.get_version_history(paper_id)
        return jsonify(history)
    
    @app.route('/api/papers/<int:paper_id>/rollback/<int:version>', methods=['POST'])
    def rollback_paper(paper_id, version):
        """回滚到指定版本"""
        success, error = ExamPaperService.rollback_to_version(paper_id, version)
        
        if not success:
            return jsonify({'error': error}), 400
        
        return jsonify({'message': '回滚成功'})
    
    @app.route('/api/papers/auto-generate', methods=['POST'])
    def auto_generate_paper():
        """智能组卷"""
        data = request.json
        
        paper, error = ExamPaperService.auto_generate_paper(
            title=data.get('title', '自动组卷'),
            paper_type=data.get('paper_type', '学考'),
            knowledge_point_ids=data.get('knowledge_point_ids'),
            difficulty_dist=data.get('difficulty_dist')
        )
        
        if error:
            return jsonify({'error': error}), 400
        
        return jsonify(paper.to_dict()), 201
    
    @app.route('/api/papers/<int:paper_id>/replace-question', methods=['POST'])
    def replace_question_in_paper(paper_id):
        """替换试卷中的题目"""
        data = request.json
        
        success, error = ExamPaperService.replace_question(
            paper_id,
            major_num=data['major_num'],
            question_index=data['question_index'],
            new_question_id=data['new_question_id']
        )
        
        if not success:
            return jsonify({'error': error}), 400
        
        paper = ExamPaper.query.get(paper_id)
        return jsonify(paper.to_dict())
    
    @app.route('/api/questions/<int:question_id>/similar', methods=['GET'])
    def get_similar_questions(question_id):
        """获取同类题推荐"""
        limit = request.args.get('limit', 5, type=int)
        similar = ExamPaperService.get_similar_questions(question_id, limit)
        return jsonify(similar)
    
    # ========== API: 导出服务 ==========
    
    @app.route('/api/papers/<int:paper_id>/export-word', methods=['POST'])
    def export_paper_word(paper_id):
        """导出试卷为 Word（代码块转图片防乱）"""
        from services.export_service import ExportService
        
        paper = ExamPaper.query.get(paper_id)
        if not paper:
            return jsonify({'error': '试卷不存在'}), 404
        
        try:
            file_path = ExportService.export_to_word(paper)
            
            # 提供下载
            filename = os.path.basename(file_path)
            directory = os.path.dirname(file_path)
            
            return send_from_directory(directory, filename, as_attachment=True)
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/papers/<int:paper_id>/export-answer-sheet', methods=['POST'])
    def export_answer_sheet(paper_id):
        """导出答题卡"""
        from services.export_service import ExportService
        
        paper = ExamPaper.query.get(paper_id)
        if not paper:
            return jsonify({'error': '试卷不存在'}), 404
        
        layout = request.json.get('layout', 'single')  # single/double
        
        try:
            file_path = ExportService.export_answer_sheet(paper, layout)
            
            filename = os.path.basename(file_path)
            directory = os.path.dirname(file_path)
            
            return send_from_directory(directory, filename, as_attachment=True)
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    # ========== API: 草稿恢复（LocalStorage 备份） ==========
    
    @app.route('/api/draft/save', methods=['POST'])
    def save_draft():
        """保存草稿到服务器备份（可选，主要依赖 LocalStorage）"""
        data = request.json
        # 这里可以实现服务器端草稿备份
        # 前端主要使用 LocalStorage 实现防丢失
        return jsonify({'message': '草稿已保存'})
    
    @app.route('/api/draft/restore', methods=['GET'])
    def restore_draft():
        """恢复草稿"""
        # 主要从 LocalStorage 恢复，这里是备用方案
        return jsonify({'draft': None})
    
    # 错误处理
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': '接口不存在'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'error': '服务器内部错误'}), 500
    
    return app


def init_default_knowledge_points():
    """初始化默认知识点树（浙江省信息技术考纲）"""
    existing = KnowledgePoint.query.first()
    if existing:
        return
    
    # 必修 1 数据与计算
    bp1 = KnowledgePoint(name='必修 1 数据与计算', code='BP1', level=1, category='必修 1', is_custom=False)
    db.session.add(bp1)
    db.session.flush()
    
    db.session.add(KnowledgePoint(name='数据编码', code='BP1-1', parent_id=bp1.id, level=2, category='必修 1', is_custom=False))
    db.session.add(KnowledgePoint(name='Python 基础', code='BP1-2', parent_id=bp1.id, level=2, category='必修 1', is_custom=False))
    db.session.add(KnowledgePoint(name='顺序/分支/循环结构', code='BP1-3', parent_id=bp1.id, level=2, category='必修 1', is_custom=False))
    db.session.add(KnowledgePoint(name='算法基础', code='BP1-4', parent_id=bp1.id, level=2, category='必修 1', is_custom=False))
    
    # 必修 2 信息系统与社会
    bp2 = KnowledgePoint(name='必修 2 信息系统与社会', code='BP2', level=1, category='必修 2', is_custom=False)
    db.session.add(bp2)
    db.session.flush()
    
    db.session.add(KnowledgePoint(name='信息系统组成', code='BP2-1', parent_id=bp2.id, level=2, category='必修 2', is_custom=False))
    db.session.add(KnowledgePoint(name='网络基础', code='BP2-2', parent_id=bp2.id, level=2, category='必修 2', is_custom=False))
    db.session.add(KnowledgePoint(name='信息安全', code='BP2-3', parent_id=bp2.id, level=2, category='必修 2', is_custom=False))
    
    # 选择性必修 1 数据结构与算法
    sb1 = KnowledgePoint(name='选择性必修 1 数据结构与算法', code='SB1', level=1, category='选择性必修 1', is_custom=False)
    db.session.add(sb1)
    db.session.flush()
    
    db.session.add(KnowledgePoint(name='线性表', code='SB1-1', parent_id=sb1.id, level=2, category='选择性必修 1', is_custom=False))
    db.session.add(KnowledgePoint(name='栈与队列', code='SB1-2', parent_id=sb1.id, level=2, category='选择性必修 1', is_custom=False))
    db.session.add(KnowledgePoint(name='树与二叉树', code='SB1-3', parent_id=sb1.id, level=2, category='选择性必修 1', is_custom=False))
    db.session.add(KnowledgePoint(name='排序算法', code='SB1-4', parent_id=sb1.id, level=2, category='选择性必修 1', is_custom=False))
    db.session.add(KnowledgePoint(name='查找算法', code='SB1-5', parent_id=sb1.id, level=2, category='选择性必修 1', is_custom=False))
    
    # 选择性必修 2 网络基础
    sb2 = KnowledgePoint(name='选择性必修 2 网络基础', code='SB2', level=1, category='选择性必修 2', is_custom=False)
    db.session.add(sb2)
    db.session.flush()
    
    db.session.add(KnowledgePoint(name='网络设备', code='SB2-1', parent_id=sb2.id, level=2, category='选择性必修 2', is_custom=False))
    db.session.add(KnowledgePoint(name='TCP/IP 协议', code='SB2-2', parent_id=sb2.id, level=2, category='选择性必修 2', is_custom=False))
    
    # 选择性必修 3 数据处理
    sb3 = KnowledgePoint(name='选择性必修 3 数据处理', code='SB3', level=1, category='选择性必修 3', is_custom=False)
    db.session.add(sb3)
    db.session.flush()
    
    db.session.add(KnowledgePoint(name='Pandas 基础', code='SB3-1', parent_id=sb3.id, level=2, category='选择性必修 3', is_custom=False))
    db.session.add(KnowledgePoint(name='DataFrame 操作', code='SB3-2', parent_id=sb3.id, level=2, category='选择性必修 3', is_custom=False))
    db.session.add(KnowledgePoint(name='数据可视化', code='SB3-3', parent_id=sb3.id, level=2, category='选择性必修 3', is_custom=False))
    
    db.session.commit()


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)
