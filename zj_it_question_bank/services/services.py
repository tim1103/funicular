"""
浙江省信息技术学科个人题库与试卷管理系统 - 核心业务服务
V3.0 终极执行版
"""
import os
import json
import shutil
from datetime import datetime, timedelta
from PIL import Image
import io
from sqlalchemy import or_, and_

from .models import db, Question, KnowledgePoint, ExamPaper, ExamPaperVersion, QuestionStatistics


# ==================== 知识点服务 ====================
class KnowledgePointService:
    """知识点树管理服务"""
    
    @staticmethod
    def get_tree():
        """获取完整知识点树"""
        root_points = KnowledgePoint.query.filter_by(parent_id=None).all()
        return [KnowledgePointService._build_tree_node(p) for p in root_points]
    
    @staticmethod
    def _build_tree_node(point):
        """递归构建知识点树节点"""
        node = point.to_dict()
        node['children'] = [KnowledgePointService._build_tree_node(c) for c in point.children]
        return node
    
    @staticmethod
    def add_point(name, code, parent_id=None, level=1, category='', is_custom=True):
        """添加知识点"""
        # 检查编码是否已存在
        existing = KnowledgePoint.query.filter_by(code=code).first()
        if existing:
            return None, "知识点编码已存在"
        
        point = KnowledgePoint(
            name=name,
            code=code,
            parent_id=parent_id,
            level=level,
            category=category,
            is_custom=is_custom
        )
        db.session.add(point)
        db.session.commit()
        return point, None
    
    @staticmethod
    def update_point(point_id, name=None, code=None, category=None):
        """更新知识点"""
        point = KnowledgePoint.query.get(point_id)
        if not point:
            return None, "知识点不存在"
        
        if not point.is_custom:
            return None, "系统内置知识点不可修改"
        
        if name:
            point.name = name
        if code:
            # 检查新编码是否冲突
            existing = KnowledgePoint.query.filter_by(code=code).first()
            if existing and existing.id != point_id:
                return None, "知识点编码已存在"
            point.code = code
        if category:
            point.category = category
        
        db.session.commit()
        return point, None
    
    @staticmethod
    def delete_point(point_id):
        """删除知识点（级联检查）"""
        point = KnowledgePoint.query.get(point_id)
        if not point:
            return False, "知识点不存在"
        
        if not point.is_custom:
            return False, "系统内置知识点不可删除"
        
        # 检查是否有子节点
        if point.children:
            return False, "请先删除子知识点"
        
        # 检查是否被试题引用
        questions = Question.query.all()
        for q in questions:
            kp_ids = q.get_knowledge_points()
            if point_id in kp_ids:
                return False, "该知识点已被试题引用，无法删除"
        
        db.session.delete(point)
        db.session.commit()
        return True, None
    
    @staticmethod
    def export_to_json():
        """导出知识点为JSON"""
        tree = KnowledgePointService.get_tree()
        return json.dumps(tree, ensure_ascii=False, indent=2)
    
    @staticmethod
    def import_from_json(json_data, incremental=True):
        """从JSON导入知识点"""
        try:
            data = json.loads(json_data)
            count = 0
            
            def import_node(node, parent_id=None):
                nonlocal count
                # 检查是否已存在
                existing = KnowledgePoint.query.filter_by(code=node['code']).first()
                if existing:
                    if incremental:
                        # 增量更新：跳过已存在的
                        pass
                    else:
                        # 覆盖模式：更新现有节点
                        existing.name = node['name']
                        existing.level = node['level']
                        existing.category = node.get('category', '')
                else:
                    # 新建节点
                    new_point = KnowledgePoint(
                        name=node['name'],
                        code=node['code'],
                        parent_id=parent_id,
                        level=node['level'],
                        category=node.get('category', ''),
                        is_custom=True
                    )
                    db.session.add(new_point)
                    db.session.flush()
                    count += 1
                    existing = new_point
                
                # 递归处理子节点
                for child in node.get('children', []):
                    import_node(child, existing.id)
            
            for root_node in data:
                import_node(root_node)
            
            db.session.commit()
            return count, None
        except Exception as e:
            db.session.rollback()
            return 0, str(e)


# ==================== 试题服务 ====================
class QuestionService:
    """试题管理服务"""
    
    QUESTION_TYPES = [
        'single_choice', 'python_reading', 'python_fill', 'flowchart',
        'flask_fill', 'pandas_data', 'tree_list',
        '单选题', 'Python阅读题', '代码填空题', '流程图分析题',
        'Flask代码填空题', 'Pandas数据处理题', '二叉树/链表操作题'
    ]
    
    @staticmethod
    def create_question(title, question_type, difficulty=2, score=2.0,
                       code_content=None, fill_blanks=None, table_data=None,
                       images=None, analysis=None, knowledge_point_ids=None):
        """创建试题"""
        if question_type not in QuestionService.QUESTION_TYPES:
            return None, f"不支持的题型：{question_type}"
        
        question = Question(
            title=title,
            question_type=question_type,
            difficulty=difficulty,
            score=score,
            code_content=code_content,
            table_data=json.dumps(table_data, ensure_ascii=False) if table_data else None,
            images=json.dumps(images, ensure_ascii=False) if images else None,
            analysis=analysis,
            knowledge_point_ids=json.dumps(knowledge_point_ids, ensure_ascii=False) if knowledge_point_ids else None
        )
        
        if fill_blanks:
            question.set_fill_blanks(fill_blanks)
        
        db.session.add(question)
        db.session.commit()
        return question, None
    
    @staticmethod
    def update_question(question_id, **kwargs):
        """更新试题"""
        question = Question.query.get(question_id)
        if not question:
            return None, "试题不存在"
        
        if question.is_deleted:
            return None, "试题已在回收站中"
        
        allowed_fields = ['title', 'difficulty', 'score', 'code_content', 
                         'table_data', 'images', 'analysis', 'knowledge_point_ids']
        
        for field, value in kwargs.items():
            if field in allowed_fields:
                if field == 'table_data' and value:
                    setattr(question, field, json.dumps(value, ensure_ascii=False))
                elif field == 'images' and value:
                    setattr(question, field, json.dumps(value, ensure_ascii=False))
                elif field == 'knowledge_point_ids' and value:
                    setattr(question, field, json.dumps(value, ensure_ascii=False))
                else:
                    setattr(question, field, value)
            elif field == 'fill_blanks':
                question.set_fill_blanks(value)
        
        db.session.commit()
        return question, None
    
    @staticmethod
    def delete_question(question_id):
        """删除试题（进入回收站）"""
        question = Question.query.get(question_id)
        if not question:
            return False, "试题不存在"
        
        question.is_deleted = True
        question.deleted_at = datetime.now()
        db.session.commit()
        return True, None
    
    @staticmethod
    def restore_question(question_id):
        """从回收站恢复试题"""
        question = Question.query.get(question_id)
        if not question:
            return False, "试题不存在"
        
        question.is_deleted = False
        question.deleted_at = None
        db.session.commit()
        return True, None
    
    @staticmethod
    def permanently_delete(question_id):
        """彻底物理删除试题"""
        question = Question.query.get(question_id)
        if not question:
            return False, "试题不存在"
        
        db.session.delete(question)
        db.session.commit()
        return True, None
    
    @staticmethod
    def cleanup_recycle_bin():
        """清理回收站（删除超过30天的试题）"""
        cutoff_date = datetime.now() - timedelta(days=30)
        old_questions = Question.query.filter(
            Question.is_deleted == True,
            Question.deleted_at <= cutoff_date
        ).all()
        
        count = len(old_questions)
        for q in old_questions:
            db.session.delete(q)
        
        db.session.commit()
        return count
    
    @staticmethod
    def search(keyword, knowledge_point_id=None, question_type=None, in_recycle_bin=False):
        """全文检索试题"""
        query = Question.query
        
        # 回收站过滤
        if in_recycle_bin:
            query = query.filter(Question.is_deleted == True)
        else:
            query = query.filter(or_(Question.is_deleted == False, Question.is_deleted == None))
        
        # 关键词搜索（题干、代码内容）
        if keyword:
            search_pattern = f"%{keyword}%"
            query = query.filter(
                or_(
                    Question.title.like(search_pattern),
                    Question.code_content.like(search_pattern)
                )
            )
        
        # 知识点过滤
        if knowledge_point_id:
            kp_filter = f'%{knowledge_point_id}%'
            query = query.filter(Question.knowledge_point_ids.like(kp_filter))
        
        # 题型过滤
        if question_type:
            query = query.filter(Question.question_type == question_type)
        
        return query.order_by(Question.created_at.desc()).all()
    
    @staticmethod
    def batch_import(questions_data, conflict_handler='skip'):
        """
        批量导入试题
        conflict_handler: 'skip'跳过, 'overwrite'覆盖, 'manual'手动处理（返回冲突列表）
        """
        results = {'success': 0, 'skipped': 0, 'conflicts': []}
        
        for q_data in questions_data:
            # 查重：基于题干完全匹配
            existing = Question.query.filter_by(title=q_data['title']).first()
            
            if existing:
                if conflict_handler == 'skip':
                    results['skipped'] += 1
                    results['conflicts'].append({
                        'title': q_data['title'][:50],
                        'action': 'skipped',
                        'existing_id': existing.id
                    })
                elif conflict_handler == 'overwrite':
                    QuestionService.update_question(existing.id, **q_data)
                    results['success'] += 1
                    results['conflicts'].append({
                        'title': q_data['title'][:50],
                        'action': 'overwritten',
                        'existing_id': existing.id
                    })
                elif conflict_handler == 'manual':
                    results['conflicts'].append({
                        'title': q_data['title'][:50],
                        'action': 'pending',
                        'existing_id': existing.id,
                        'new_data': q_data
                    })
            else:
                # 创建新试题
                question, error = QuestionService.create_question(**q_data)
                if question:
                    results['success'] += 1
                else:
                    results['conflicts'].append({
                        'title': q_data['title'][:50],
                        'action': 'failed',
                        'error': error
                    })
        
        return results
    
    @staticmethod
    def get_statistics():
        """获取题库统计信息"""
        all_questions = Question.query.filter_by(is_deleted=False).all()
        
        # 技术栈分布
        tech_stack = {'Python': 0, 'Pandas': 0, 'Flask': 0, '硬件网络': 0, '其他': 0}
        algorithm_dist = {'排序': 0, '二分': 0, '递归': 0, '链表': 0, '树': 0, '其他': 0}
        
        for q in all_questions:
            # 简单关键词匹配统计
            title_lower = (q.title + (q.code_content or '')).lower()
            
            if 'pandas' in title_lower or 'dataframe' in title_lower:
                tech_stack['Pandas'] += 1
            elif 'flask' in title_lower:
                tech_stack['Flask'] += 1
            elif 'python' in title_lower or 'def ' in (q.code_content or ''):
                tech_stack['Python'] += 1
            else:
                tech_stack['其他'] += 1
            
            # 算法统计
            if 'sort' in title_lower or '排序' in q.title:
                algorithm_dist['排序'] += 1
            elif 'binary' in title_lower or '二分' in q.title:
                algorithm_dist['二分'] += 1
            elif 'recursive' in title_lower or '递归' in q.title:
                algorithm_dist['递归'] += 1
            elif 'linked' in title_lower or '链表' in q.title:
                algorithm_dist['链表'] += 1
            elif 'tree' in title_lower or '树' in q.title:
                algorithm_dist['树'] += 1
            else:
                algorithm_dist['其他'] += 1
        
        return {
            'total': len(all_questions),
            'tech_stack': tech_stack,
            'algorithm_dist': algorithm_dist
        }


# ==================== 试卷服务 ====================
class ExamPaperService:
    """试卷管理服务"""
    
    PAPER_TEMPLATES = {
        '学考': {
            'total_score': 50,
            'structure': [
                {'major_num': 1, 'title': '一、选择题', 'type': 'single_choice', 'count': 10, 'score_per_q': 2},
                {'major_num': 2, 'title': '二、非选择题', 'type': 'non_choice', 'count': 2, 'total_score': 30}
            ]
        },
        '选考': {
            'total_score': 50,
            'structure': [
                {'major_num': 1, 'title': '一、选择题', 'type': 'single_choice', 'count': 12, 'score_per_q': 2},
                {'major_num': 2, 'title': '二、非选择题', 'type': 'non_choice', 'count': 3, 'total_score': 26}
            ]
        }
    }
    
    @staticmethod
    def create_paper(title, paper_type='学考', structure=None):
        """创建试卷"""
        if paper_type not in ExamPaperService.PAPER_TEMPLATES:
            return None, f"不支持的试卷类型：{paper_type}"
        
        template = ExamPaperService.PAPER_TEMPLATES[paper_type]
        if not structure:
            # 深拷贝模板结构，避免修改原模板
            import copy
            structure = copy.deepcopy(template['structure'])
        
        paper = ExamPaper(
            title=title,
            paper_type=paper_type,
            total_score=template['total_score'],
            structure=json.dumps(structure, ensure_ascii=False)
        )
        
        db.session.add(paper)
        db.session.commit()
        
        # 创建初始版本
        version = ExamPaperVersion(
            paper_id=paper.id,
            version=1,
            structure_snapshot=json.dumps(structure, ensure_ascii=False),
            note='初始版本'
        )
        db.session.add(version)
        db.session.commit()
        
        return paper, None
    
    @staticmethod
    def save_paper_version(paper_id, structure, note=''):
        """保存试卷新版本"""
        paper = ExamPaper.query.get(paper_id)
        if not paper:
            return None, "试卷不存在"
        
        # 增加版本号
        new_version = paper.version + 1
        
        # 创建新版本记录
        version = ExamPaperVersion(
            paper_id=paper_id,
            version=new_version,
            structure_snapshot=json.dumps(structure, ensure_ascii=False),
            note=note
        )
        db.session.add(version)
        
        # 更新试卷
        paper.version = new_version
        paper.set_structure(structure)
        db.session.commit()
        
        return version, None
    
    @staticmethod
    def rollback_to_version(paper_id, target_version):
        """回滚到指定版本"""
        paper = ExamPaper.query.get(paper_id)
        if not paper:
            return False, "试卷不存在"
        
        version_record = ExamPaperVersion.query.filter_by(
            paper_id=paper_id,
            version=target_version
        ).first()
        
        if not version_record:
            return False, f"版本 {target_version} 不存在"
        
        # 恢复结构
        structure = json.loads(version_record.structure_snapshot)
        paper.set_structure(structure)
        
        # 创建新的版本记录（回滚操作本身也是一个版本）
        new_version = paper.version + 1
        new_record = ExamPaperVersion(
            paper_id=paper_id,
            version=new_version,
            structure_snapshot=version_record.structure_snapshot,
            note=f'回滚到版本 {target_version}'
        )
        db.session.add(new_record)
        paper.version = new_version
        db.session.commit()
        
        return True, None
    
    @staticmethod
    def get_version_history(paper_id):
        """获取版本历史"""
        versions = ExamPaperVersion.query.filter_by(paper_id=paper_id).order_by(
            ExamPaperVersion.version.desc()
        ).all()
        
        return [{
            'version': v.version,
            'saved_at': v.saved_at.isoformat(),
            'note': v.note
        } for v in versions]
    
    @staticmethod
    def auto_generate_paper(title, paper_type, knowledge_point_ids=None, difficulty_dist=None):
        """
        智能组卷
        difficulty_dist: 难度分布 {'1': 0.3, '2': 0.5, '3': 0.2}
        """
        template = ExamPaperService.PAPER_TEMPLATES.get(paper_type)
        if not template:
            return None, f"不支持的试卷类型：{paper_type}"
        
        structure = []
        question_pool = Question.query.filter_by(is_deleted=False)
        
        if knowledge_point_ids:
            # 按知识点筛选
            filters = []
            for kp_id in knowledge_point_ids:
                filters.append(Question.knowledge_point_ids.like(f'%{kp_id}%'))
            question_pool = question_pool.filter(or_(*filters))
        
        all_questions = question_pool.all()
        
        # 按难度分组
        by_difficulty = {1: [], 2: [], 3: []}
        for q in all_questions:
            by_difficulty[q.difficulty].append(q)
        
        # 根据难度分布抽取
        def select_questions(count, target_difficulties):
            selected = []
            for diff, ratio in target_difficulties.items():
                num = int(count * ratio)
                available = by_difficulty.get(int(diff), [])
                selected.extend(available[:num])
            return selected[:count]
        
        default_diff_dist = {1: 0.3, 2: 0.5, 3: 0.2}
        diff_dist = difficulty_dist or default_diff_dist
        
        for major in template['structure']:
            major_entry = {
                'major_num': major['major_num'],
                'title': major['title'],
                'type': major['type'],
                'questions': []
            }
            
            if major['type'] == 'single_choice':
                # 选择题
                count = major['count']
                selected = select_questions(count, diff_dist)
                for q in selected:
                    major_entry['questions'].append({
                        'q_id': q.id,
                        'score': major.get('score_per_q', 2)
                    })
            else:
                # 非选择题
                total_score = major['total_score']
                count = major['count']
                score_per_q = total_score / count if count > 0 else 0
                
                selected = select_questions(count, diff_dist)
                for q in selected:
                    major_entry['questions'].append({
                        'q_id': q.id,
                        'score': score_per_q
                    })
            
            structure.append(major_entry)
        
        return ExamPaperService.create_paper(title, paper_type, structure)
    
    @staticmethod
    def replace_question(paper_id, major_num, question_index, new_question_id):
        """替换试卷中的题目"""
        paper = ExamPaper.query.get(paper_id)
        if not paper:
            return False, "试卷不存在"
        
        structure = paper.get_structure()
        
        # 找到对应大题
        target_major = None
        for major in structure:
            if major['major_num'] == major_num:
                target_major = major
                break
        
        if not target_major:
            return False, f"大题 {major_num} 不存在"
        
        if question_index >= len(target_major['questions']):
            return False, f"小题索引 {question_index} 超出范围"
        
        # 替换题目
        old_q_id = target_major['questions'][question_index]['q_id']
        target_major['questions'][question_index]['q_id'] = new_question_id
        
        # 保存新版本
        ExamPaperService.save_paper_version(paper_id, structure, f'替换大题{major_num}第{question_index+1}题')
        
        return True, None
    
    @staticmethod
    def get_similar_questions(question_id, limit=5):
        """获取同类题推荐"""
        question = Question.query.get(question_id)
        if not question:
            return []
        
        # 基于知识点和题型推荐
        kp_ids = question.get_knowledge_points()
        
        similar = Question.query.filter(
            Question.id != question_id,
            Question.question_type == question.question_type,
            Question.is_deleted == False
        )
        
        if kp_ids:
            # 优先推荐同知识点的
            filters = []
            for kp_id in kp_ids:
                filters.append(Question.knowledge_point_ids.like(f'%{kp_id}%'))
            similar = similar.filter(or_(*filters))
        
        results = similar.limit(limit).all()
        return [q.to_dict() for q in results]


# ==================== 图片处理服务 ====================
class ImageService:
    """图片处理服务"""
    
    @staticmethod
    def compress_image(image_path, mode='standard', output_dir=None):
        """
        压缩图片
        mode: 'standard' 宽度800px/质量80%, 'high' 保留原图
        """
        if mode == 'high':
            return image_path
        
        if not output_dir:
            output_dir = os.path.dirname(image_path)
        
        try:
            img = Image.open(image_path)
            
            # 计算新尺寸
            max_width = 800
            if img.width > max_width:
                ratio = max_width / img.width
                new_height = int(img.height * ratio)
                img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)
            
            # 保存压缩后的图片
            filename = os.path.basename(image_path)
            output_path = os.path.join(output_dir, f'compressed_{filename}')
            
            if img.mode in ('RGBA', 'LA', 'P'):
                img = img.convert('RGB')
            
            img.save(output_path, 'JPEG', quality=80, optimize=True)
            
            return output_path
        except Exception as e:
            return image_path  # 失败时返回原图路径
    
    @staticmethod
    def code_to_image(code_content, output_path, theme='light'):
        """
        将代码转换为图片（防乱码终极方案）
        使用 Pygments 进行语法高亮渲染
        """
        from pygments import highlight
        from pygments.lexers import PythonLexer
        from pygments.formatters import HtmlFormatter
        from pygments.styles import get_style_by_name
        
        try:
            # 生成带样式的 HTML
            if theme == 'dark':
                style_name = 'monokai'
            else:
                style_name = 'default'
            
            formatter = HtmlFormatter(style=style_name, font_size=14, line_numbers=True)
            html = highlight(code_content, PythonLexer(), formatter)
            
            # 这里需要使用 selenium 或 playwright 将 HTML 转为图片
            # 简化实现：返回 HTML 内容，由前端处理或使用 wkhtmltoimage
            # 实际生产中应使用 headless Chrome 渲染
            
            # 临时方案：保存为 HTML，后续转换
            html_path = output_path.replace('.png', '.html')
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(f'''
                <!DOCTYPE html>
                <html>
                <head>
                    <meta charset="UTF-8">
                    <style>
                        body {{ font-family: 'Consolas', 'Monaco', monospace; padding: 20px; }}
                        pre {{ line-height: 1.5; }}
                    </style>
                    {formatter.get_style_defs('.highlight')}
                </head>
                <body>
                    {html}
                </body>
                </html>
                ''')
            
            # TODO: 使用 selenium 将 HTML 转为 PNG
            # 这里返回 HTML 路径作为占位
            return html_path
            
        except Exception as e:
            return None
