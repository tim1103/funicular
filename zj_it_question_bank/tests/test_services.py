"""
浙江省信息技术学科个人题库与试卷管理系统 - 单元测试套件
V3.0 终极执行版
"""
import unittest
import json
import os
import sys
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.models import db, Question, KnowledgePoint, ExamPaper, ExamPaperVersion
from services.services import (
    KnowledgePointService, QuestionService, ExamPaperService, ImageService
)


class TestKnowledgePointService(unittest.TestCase):
    """知识点服务测试"""
    
    def setUp(self):
        """测试前准备"""
        # 创建内存数据库
        from app import create_app
        self.app = create_app()
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['TESTING'] = True
        
        with self.app.app_context():
            db.create_all()
            # 创建一个测试知识点
            self.test_point = KnowledgePoint(
                name='测试知识点',
                code='TEST-001',
                level=2,
                category='测试分类',
                is_custom=True
            )
            db.session.add(self.test_point)
            db.session.commit()
    
    def tearDown(self):
        """测试后清理"""
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
    
    def test_get_tree_empty(self):
        """测试获取空知识点树"""
        with self.app.app_context():
            tree = KnowledgePointService.get_tree()
            self.assertIsInstance(tree, list)
    
    def test_add_point_success(self):
        """测试成功添加知识点"""
        with self.app.app_context():
            point, error = KnowledgePointService.add_point(
                name='新知识点',
                code='NEW-001',
                level=2,
                category='测试'
            )
            
            self.assertIsNone(error)
            self.assertIsNotNone(point)
            self.assertEqual(point.name, '新知识点')
            self.assertEqual(point.code, 'NEW-001')
            point_id = point.id  # 保存 ID
            
            # 验证可以通过 ID 访问
            saved = KnowledgePoint.query.get(point_id)
            self.assertEqual(saved.name, '新知识点')
    
    def test_add_point_duplicate_code(self):
        """测试添加重复编码的知识点"""
        with self.app.app_context():
            point, error = KnowledgePointService.add_point(
                name='重复知识点',
                code='TEST-001',  # 已存在的编码
                level=2
            )
            
            self.assertIsNotNone(error)
            self.assertIn('已存在', error)
    
    def test_update_point_success(self):
        """测试成功更新知识点"""
        with self.app.app_context():
            # 在同一个上下文中创建并获取 ID
            point = KnowledgePoint.query.filter_by(code='TEST-001').first()
            point_id = point.id if point else None
            
            updated, error = KnowledgePointService.update_point(
                point_id,
                name='更新后的名称'
            )
            
            self.assertIsNone(error)
            self.assertEqual(updated.name, '更新后的名称')
    
    def test_update_system_point(self):
        """测试修改系统内置知识点（应失败）"""
        with self.app.app_context():
            system_point = KnowledgePoint(
                name='系统知识点',
                code='SYS-001',
                is_custom=False
            )
            db.session.add(system_point)
            db.session.commit()
            
            updated, error = KnowledgePointService.update_point(
                system_point.id,
                name='试图修改'
            )
            
            self.assertIsNotNone(error)
            self.assertIn('不可修改', error)
    
    def test_delete_point_with_children(self):
        """测试删除有子节点的知识点（应失败）"""
        with self.app.app_context():
            parent = KnowledgePoint(
                name='父节点',
                code='PARENT-001',
                is_custom=True
            )
            db.session.add(parent)
            db.session.commit()
            
            child = KnowledgePoint(
                name='子节点',
                code='CHILD-001',
                parent_id=parent.id,
                is_custom=True
            )
            db.session.add(child)
            db.session.commit()
            
            success, error = KnowledgePointService.delete_point(parent.id)
            
            self.assertFalse(success)
            self.assertIn('子知识点', error)
    
    def test_export_to_json(self):
        """测试导出知识点为 JSON"""
        with self.app.app_context():
            json_str = KnowledgePointService.export_to_json()
            data = json.loads(json_str)
            self.assertIsInstance(data, list)
    
    def test_import_from_json(self):
        """测试从 JSON 导入知识点"""
        with self.app.app_context():
            test_json = json.dumps([{
                'name': '导入知识点',
                'code': 'IMPORT-001',
                'level': 2,
                'category': '测试',
                'children': []
            }])
            
            count, error = KnowledgePointService.import_from_json(test_json)
            
            self.assertIsNone(error)
            self.assertGreater(count, 0)


class TestQuestionService(unittest.TestCase):
    """试题服务测试"""
    
    def setUp(self):
        """测试前准备"""
        from app import create_app
        self.app = create_app()
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['TESTING'] = True
        
        with self.app.app_context():
            db.create_all()
            
            # 创建测试知识点
            self.kp = KnowledgePoint(
                name='测试知识点',
                code='KP-TEST',
                is_custom=True
            )
            db.session.add(self.kp)
            db.session.commit()
            
            # 创建测试试题
            self.test_question = Question(
                title='测试题目：关于 Python 循环结构',
                question_type='单选题',
                difficulty=2,
                score=2.0,
                code_content='for i in range(10):\n    print(i)',
                knowledge_point_ids=json.dumps([self.kp.id])
            )
            db.session.add(self.test_question)
            db.session.commit()
    
    def tearDown(self):
        """测试后清理"""
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
    
    def test_create_question_success(self):
        """测试成功创建试题"""
        with self.app.app_context():
            question, error = QuestionService.create_question(
                title='新试题',
                question_type='代码填空题',
                difficulty=2,
                score=3.0,
                code_content='def func():\n    pass'
            )
            
            self.assertIsNone(error)
            self.assertIsNotNone(question)
            self.assertEqual(question.title, '新试题')
            q_id = question.id
            
            # 验证可以通过 ID 访问
            saved = Question.query.get(q_id)
            self.assertEqual(saved.title, '新试题')
    
    def test_create_question_invalid_type(self):
        """测试创建不支持的题型"""
        with self.app.app_context():
            question, error = QuestionService.create_question(
                title='无效题型',
                question_type='不存在的题型'
            )
            
            self.assertIsNotNone(error)
            self.assertIn('不支持', error)
    
    def test_update_question(self):
        """测试更新试题"""
        with self.app.app_context():
            # 在同一个上下文中获取试题
            q = Question.query.filter_by(title='测试题目：关于 Python 循环结构').first()
            q_id = q.id if q else None
            
            updated, error = QuestionService.update_question(
                q_id,
                title='更新后的题目',
                difficulty=3
            )
            
            self.assertIsNone(error)
            self.assertEqual(updated.title, '更新后的题目')
            self.assertEqual(updated.difficulty, 3)
    
    def test_delete_and_restore(self):
        """测试删除和恢复试题"""
        with self.app.app_context():
            # 在同一个上下文中获取试题
            q = Question.query.filter_by(title='测试题目：关于 Python 循环结构').first()
            q_id = q.id if q else None
            
            # 删除
            success, error = QuestionService.delete_question(q_id)
            self.assertTrue(success)
            
            # 验证进入回收站
            question = Question.query.get(q_id)
            self.assertTrue(question.is_deleted)
            self.assertIsNotNone(question.deleted_at)
            
            # 恢复
            success, error = QuestionService.restore_question(q_id)
            self.assertTrue(success)
            
            # 验证恢复成功
            question = Question.query.get(q_id)
            self.assertFalse(question.is_deleted)
            self.assertIsNone(question.deleted_at)
    
    def test_search_by_keyword(self):
        """测试按关键词搜索试题"""
        with self.app.app_context():
            results = QuestionService.search(keyword='Python')
            
            self.assertGreater(len(results), 0)
            found = any('Python' in (q.title or '') for q in results)
            self.assertTrue(found)
    
    def test_search_in_recycle_bin(self):
        """测试在回收站中搜索"""
        with self.app.app_context():
            # 先获取试题并删除
            q = Question.query.filter_by(title='测试题目：关于 Python 循环结构').first()
            if q:
                QuestionService.delete_question(q.id)
            
            # 在回收站搜索
            results = QuestionService.search(
                keyword='测试',
                in_recycle_bin=True
            )
            
            self.assertGreater(len(results), 0)
    
    def test_fill_blanks_management(self):
        """测试填空管理"""
        with self.app.app_context():
            question, _ = QuestionService.create_question(
                title='填空题测试',
                question_type='代码填空题',
                code_content='print(___)'
            )
            
            fill_blanks = [
                {'blank_id': 1, 'answer': 'hello', 'score': 2},
                {'blank_id': 2, 'answer': 'world', 'score': 2}
            ]
            
            QuestionService.update_question(question.id, fill_blanks=fill_blanks)
            
            # 验证保存
            updated = Question.query.get(question.id)
            saved_blanks = updated.get_fill_blanks()
            
            self.assertEqual(len(saved_blanks), 2)
            self.assertEqual(saved_blanks[0]['answer'], 'hello')
    
    def test_batch_import_skip_conflicts(self):
        """测试批量导入跳过冲突"""
        with self.app.app_context():
            # 在同一个上下文中获取已存在的试题标题
            existing_q = Question.query.filter_by(title='测试题目：关于 Python 循环结构').first()
            existing_title = existing_q.title if existing_q else ''
            
            questions_data = [
                {
                    'title': existing_title,  # 重复题目
                    'question_type': '单选题',
                    'difficulty': 2
                },
                {
                    'title': '全新题目',
                    'question_type': '单选题',
                    'difficulty': 1
                }
            ]
            
            results = QuestionService.batch_import(questions_data, conflict_handler='skip')
            
            self.assertEqual(results['skipped'], 1)
            self.assertEqual(results['success'], 1)
    
    def test_recycle_bin_cleanup(self):
        """测试回收站清理（超过 30 天）"""
        with self.app.app_context():
            # 创建一道已删除超过 30 天的试题
            old_deleted = Question(
                title='老旧删除题',
                question_type='单选题',
                is_deleted=True,
                deleted_at=datetime.now() - timedelta(days=31)
            )
            db.session.add(old_deleted)
            db.session.commit()
            
            # 清理回收站
            count = QuestionService.cleanup_recycle_bin()
            
            self.assertEqual(count, 1)
            
            # 验证已被物理删除
            deleted_q = Question.query.filter_by(title='老旧删除题').first()
            self.assertIsNone(deleted_q)
    
    def test_statistics(self):
        """测试题库统计"""
        with self.app.app_context():
            stats = QuestionService.get_statistics()
            
            self.assertIn('total', stats)
            self.assertIn('tech_stack', stats)
            self.assertIn('algorithm_dist', stats)
            self.assertGreaterEqual(stats['total'], 1)


class TestExamPaperService(unittest.TestCase):
    """试卷服务测试"""
    
    def setUp(self):
        """测试前准备"""
        from app import create_app
        self.app = create_app()
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['TESTING'] = True
        
        with self.app.app_context():
            db.create_all()
            
            # 创建测试试题
            for i in range(5):
                q = Question(
                    title=f'测试题目{i+1}',
                    question_type='单选题',
                    difficulty=(i % 3) + 1,
                    score=2.0
                )
                db.session.add(q)
            
            db.session.commit()
    
    def tearDown(self):
        """测试后清理"""
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
    
    def test_create_paper_with_template(self):
        """测试使用模板创建试卷"""
        with self.app.app_context():
            paper, error = ExamPaperService.create_paper(
                title='测试学考卷',
                paper_type='学考'
            )
            
            self.assertIsNone(error)
            self.assertIsNotNone(paper)
            self.assertEqual(paper.paper_type, '学考')
            self.assertEqual(paper.total_score, 50)
    
    def test_create_paper_invalid_type(self):
        """测试创建不支持的试卷类型"""
        with self.app.app_context():
            paper, error = ExamPaperService.create_paper(
                title='无效试卷',
                paper_type='不存在的类型'
            )
            
            self.assertIsNotNone(error)
            self.assertIn('不支持', error)
    
    def test_save_version(self):
        """测试保存试卷版本"""
        with self.app.app_context():
            paper, _ = ExamPaperService.create_paper(
                title='版本测试卷',
                paper_type='学考'
            )
            
            # 修改结构并保存新版本
            structure = paper.get_structure()
            new_version, error = ExamPaperService.save_paper_version(
                paper.id,
                structure,
                note='测试版本'
            )
            
            self.assertIsNone(error)
            self.assertEqual(new_version.version, 2)
    
    def test_rollback_version(self):
        """测试版本回滚"""
        with self.app.app_context():
            paper, _ = ExamPaperService.create_paper(
                title='回滚测试卷',
                paper_type='学考'
            )
            
            # 修改结构
            structure = paper.get_structure()
            structure.append({'major_num': 99, 'title': '临时大题', 'questions': []})
            
            ExamPaperService.save_paper_version(paper.id, structure, '添加临时大题')
            
            # 回滚到版本 1
            success, error = ExamPaperService.rollback_to_version(paper.id, 1)
            
            self.assertTrue(success)
            
            # 验证结构已恢复
            paper = ExamPaper.query.get(paper.id)
            current_structure = paper.get_structure()
            has_temp = any(m['major_num'] == 99 for m in current_structure)
            self.assertFalse(has_temp)
    
    def test_get_version_history(self):
        """测试获取版本历史"""
        with self.app.app_context():
            paper, _ = ExamPaperService.create_paper(
                title='历史测试卷',
                paper_type='学考'
            )
            
            # 保存几个版本
            for i in range(3):
                ExamPaperService.save_paper_version(
                    paper.id,
                    paper.get_structure(),
                    note=f'版本{i+2}'
                )
            
            history = ExamPaperService.get_version_history(paper.id)
            
            self.assertGreater(len(history), 1)
            self.assertEqual(history[0]['version'], paper.version)
    
    def test_auto_generate_paper(self):
        """测试智能组卷"""
        with self.app.app_context():
            paper, error = ExamPaperService.auto_generate_paper(
                title='自动组卷测试',
                paper_type='学考',
                difficulty_dist={1: 0.3, 2: 0.5, 3: 0.2}
            )
            
            self.assertIsNone(error)
            self.assertIsNotNone(paper)
            
            structure = paper.get_structure()
            self.assertGreater(len(structure), 0)
    
    def test_replace_question(self):
        """测试替换试卷中的题目"""
        with self.app.app_context():
            paper, _ = ExamPaperService.create_paper(
                title='换题测试卷',
                paper_type='学考'
            )
            
            # 获取第一道题目
            structure = paper.get_structure()
            # 初始化 questions 数组
            if structure and 'questions' not in structure[0]:
                # 添加一些测试试题到第一大题
                all_questions = Question.query.all()[:10]  # 获取前 10 道题
                structure[0]['questions'] = [{'q_id': q.id, 'score': 2} for q in all_questions]
                
                if len(structure) > 1 and 'questions' not in structure[1]:
                    remaining = Question.query.all()[10:12]
                    structure[1]['questions'] = [{'q_id': q.id, 'score': 15} for q in remaining]
                
                ExamPaperService.save_paper_version(paper.id, structure, '初始化题目')
                paper = ExamPaper.query.get(paper.id)  # 刷新对象
                structure = paper.get_structure()
            
            if structure and structure[0].get('questions'):
                old_q_id = structure[0]['questions'][0]['q_id']
                
                # 找另一道题替换
                all_questions = Question.query.filter(Question.id != old_q_id).all()
                if all_questions:
                    new_q_id = all_questions[0].id
                    
                    success, error = ExamPaperService.replace_question(
                        paper.id,
                        major_num=1,
                        question_index=0,
                        new_question_id=new_q_id
                    )
                    
                    self.assertTrue(success)
                    
                    # 验证已替换
                    paper = ExamPaper.query.get(paper.id)
                    new_structure = paper.get_structure()
                    current_q_id = new_structure[0]['questions'][0]['q_id']
                    self.assertEqual(current_q_id, new_q_id)
    
    def test_get_similar_questions(self):
        """测试获取同类题推荐"""
        with self.app.app_context():
            # 创建一道有知识点的试题
            kp = KnowledgePoint(name='相似题测试点', code='SIM-001', is_custom=True)
            db.session.add(kp)
            db.session.commit()
            
            q1 = Question(
                title='原题',
                question_type='单选题',
                knowledge_point_ids=json.dumps([kp.id])
            )
            db.session.add(q1)
            db.session.commit()
            
            q2 = Question(
                title='相似题',
                question_type='单选题',
                knowledge_point_ids=json.dumps([kp.id])
            )
            db.session.add(q2)
            db.session.commit()
            
            similar = ExamPaperService.get_similar_questions(q1.id, limit=5)
            
            self.assertGreater(len(similar), 0)


class TestImageService(unittest.TestCase):
    """图片服务测试"""
    
    def test_compress_image_standard(self):
        """测试标准模式压缩图片"""
        # 创建一个测试图片
        from PIL import Image
        import tempfile
        
        img = Image.new('RGB', (1600, 1200), color='red')
        
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
            img.save(f.name, 'JPEG')
            temp_path = f.name
        
        try:
            compressed_path = ImageService.compress_image(temp_path, mode='standard')
            
            # 验证压缩后的图片存在
            self.assertTrue(os.path.exists(compressed_path))
            
            # 验证尺寸缩小
            compressed_img = Image.open(compressed_path)
            self.assertLessEqual(compressed_img.width, 800)
        finally:
            # 清理临时文件
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            # 清理压缩文件
            if 'compressed_path' in locals() and os.path.exists(compressed_path):
                os.unlink(compressed_path)
    
    def test_compress_image_high_quality(self):
        """测试高清模式保留原图"""
        from PIL import Image
        import tempfile
        
        img = Image.new('RGB', (1600, 1200), color='blue')
        
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
            img.save(f.name, 'JPEG')
            temp_path = f.name
        
        try:
            result_path = ImageService.compress_image(temp_path, mode='high')
            
            # 高清模式应返回原路径
            self.assertEqual(result_path, temp_path)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)


class TestExportService(unittest.TestCase):
    """导出服务测试"""
    
    def setUp(self):
        """测试前准备"""
        from app import create_app
        self.app = create_app()
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['TESTING'] = True
        
        with self.app.app_context():
            db.create_all()
    
    def tearDown(self):
        """测试后清理"""
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
    
    def test_export_word_code_style(self):
        """测试 Word 导出代码块样式写死（不转图片）"""
        from services.export_service import ExportService
        from docx import Document
        
        with self.app.app_context():
            # 创建试卷
            paper, _ = ExamPaperService.create_paper(
                title='代码样式测试卷',
                paper_type='学考'
            )
            
            # 添加带 Python 代码的试题（包含缩进）
            python_code = '''def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n-i-1):
            if arr[j] > arr[j+1]:
                arr[j], arr[j+1] = arr[j+1], arr[j]
    return arr

# 测试
data = [64, 34, 25, 12, 22, 11, 90]
print(bubble_sort(data))'''
            
            q = Question(
                title='阅读以下 Python 代码，回答问题：',
                question_type='python_reading',
                difficulty=3,
                score=8.0,
                code_content=python_code
            )
            db.session.add(q)
            db.session.commit()
            
            # 更新试卷结构包含该题
            structure = paper.get_structure()
            if structure:
                structure[0]['questions'] = [{'q_id': q.id, 'score': 8}]
                if len(structure) > 1:
                    structure[1]['questions'] = []
                ExamPaperService.save_paper_version(paper.id, structure)
            
            # 导出
            filepath = ExportService.export_to_word(paper)
            
            # 验证文件生成
            self.assertTrue(os.path.exists(filepath))
            self.assertTrue(filepath.endswith('.docx'))
            
            # 验证导出的 Word 文档中代码块的 XML 属性
            doc = Document(filepath)
            
            # 查找包含代码的段落（应该有浅灰背景 F5F5F5）
            found_code_block = False
            for para in doc.paragraphs:
                para_xml = para._element.xml
                # 检查是否有 shading (背景色)
                if 'F5F5F5' in para_xml or 'f5f5f5' in para_xml:
                    found_code_block = True
                    # 检查是否有边框定义
                    self.assertIn('w:pBdr', para_xml, "代码块应该有边框定义")
                    # 检查是否有等宽字体 Consolas
                    self.assertIn('Consolas', para_xml, "代码块应该使用 Consolas 字体")
                    break
            
            self.assertTrue(found_code_block, "应该找到带有样式的代码块")
            
            # 清理
            if os.path.exists(filepath):
                os.unlink(filepath)
    
    def test_export_answer_sheet(self):
        """测试答题卡导出"""
        from services.export_service import ExportService
        
        with self.app.app_context():
            paper, _ = ExamPaperService.create_paper(
                title='答题卡测试卷',
                paper_type='选考'
            )
            
            # 初始化 questions 数组
            structure = paper.get_structure()
            if structure:
                all_questions = Question.query.all()[:12]
                structure[0]['questions'] = [{'q_id': q.id, 'score': 2} for q in all_questions]
                if len(structure) > 1:
                    remaining = Question.query.all()[12:15]
                    structure[1]['questions'] = [{'q_id': q.id, 'score': 10} for q in remaining]
                ExamPaperService.save_paper_version(paper.id, structure)
            
            # 导出单页答题卡
            filepath = ExportService.export_answer_sheet(paper, layout='single')
            
            self.assertTrue(os.path.exists(filepath))
            self.assertIn('答题卡', filepath)
            
            # 清理
            if os.path.exists(filepath):
                os.unlink(filepath)


class TestRecycleBinAutoCleanup(unittest.TestCase):
    """回收站自动清理测试"""
    
    def test_is_in_recycle_bin(self):
        """测试判断是否在回收站"""
        from app import create_app
        app = create_app()
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        
        with app.app_context():
            db.create_all()
            
            # 创建未删除试题
            q1 = Question(title='正常试题', question_type='单选题')
            db.session.add(q1)
            
            # 创建刚删除的试题
            q2 = Question(
                title='刚删除试题',
                question_type='单选题',
                is_deleted=True,
                deleted_at=datetime.now()
            )
            db.session.add(q2)
            
            # 创建删除超过 30 天的试题
            q3 = Question(
                title='老旧删除试题',
                question_type='单选题',
                is_deleted=True,
                deleted_at=datetime.now() - timedelta(days=31)
            )
            db.session.add(q3)
            db.session.commit()
            
            # 验证判断逻辑
            self.assertFalse(q1.is_in_recycle_bin())  # 未删除
            self.assertTrue(q2.is_in_recycle_bin())   # 在回收站
            self.assertFalse(q3.is_in_recycle_bin())  # 已超过 30 天
            
            db.session.remove()
            db.drop_all()


if __name__ == '__main__':
    # 运行所有测试
    unittest.main(verbosity=2)
