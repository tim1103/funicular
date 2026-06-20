# 浙江省信息技术学科个人题库与试卷管理系统 V3.0

## 系统概述

基于 **Python Flask + B/S 架构**的轻量化、私有化出题备课工具，专为浙江省高中信息技术学科设计（学考 2 本必修 + 选考 3 本选择性必修）。

### 核心特性

- ✅ **代码块防乱终极方案**：导出 Word 时 Python 代码使用等宽字体 + 样式写死，杜绝缩进错乱
- ✅ **填空下划线对齐**：使用 Tab+ 前导符确保打印时绝对平齐
- ✅ **双轨制填空管理**：支持编辑器选中生成和面板集中管理
- ✅ **智能组卷**：学考/选考模板，一键盲换 + 同类题推荐
- ✅ **版本控制**：每次保存自动生成历史版本，支持回滚
- ✅ **回收站机制**：删除试题保留 30 天后自动物理清除
- ✅ **防丢失机制**：LocalStorage 每分钟自动保存草稿

## 技术栈

- **后端**: Python 3.12 + Flask 2.3.3
- **数据库**: SQLite
- **ORM**: SQLAlchemy 2.0
- **文档处理**: python-docx 1.1.0
- **图片处理**: Pillow 10.1.0
- **代码高亮**: Pygments 2.17.2

## 项目结构

```
zj_it_question_bank/
├── app.py                      # Flask 应用主入口
├── requirements.txt            # Python 依赖
├── services/
│   ├── models.py              # 数据模型 (Question, KnowledgePoint, ExamPaper)
│   ├── services.py            # 业务服务层
│   └── export_service.py      # Word 导出服务
├── static/
│   ├── uploads/               # 上传图片存储
│   └── exports/               # 导出文件存储
├── templates/                 # HTML 模板
├── tests/
│   └── test_services.py       # 单元测试套件 (31 个测试用例)
└── instance/
    └── question_bank.db       # SQLite 数据库
```

## 安装与运行

### 1. 安装依赖

```bash
cd zj_it_question_bank
pip install -r requirements.txt
```

### 2. 启动系统

```bash
python app.py
```

访问 http://localhost:5000

### 3. 数据备份

手动拷贝以下文件即可完整备份：
- `instance/question_bank.db` - 数据库文件
- `static/uploads/` - 附件文件夹

## 核心功能

### 知识点管理
- 内置浙江省考纲知识点树（5 本教材）
- 支持完全自定义修改
- Excel/JSON 导入导出
- 增量更新策略保留自定义数据

### 试题管理
- **题型支持**: 单选题、Python 阅读题、代码填空题、流程图分析题、Flask 代码填空题、Pandas 数据处理题、二叉树/链表操作题
- **代码填空**: Monaco 编辑器选中生成占位符 + 独立填空管理面板
- **表格限制**: 仅支持标准二维表，合并单元格自动报错
- **图片上传**: 高清模式 (原图) / 标准模式 (800px/80% 质量)
- **解析区**: 富文本编辑器，支持图片、代码块、LaTeX 公式
- **批量导入**: 重复题检测，支持跳过/覆盖/手动处理
- **全文检索**: 题干 + 代码内容搜索，匹配高亮
- **回收站**: 逻辑删除，30 天倒计时后自动物理清除

### 试卷管理
- **标准模板**: 
  - 学考卷：50 分 (单选 10 题 + 非选 2 题)
  - 选考卷：50 分 (单选 12 题 + 非选 3 题)
- **智能组卷**: 按知识点/难度分布自动抽题
- **手动换题**: 一键盲换 + 同类题推荐面板
- **分值分配**: 大题总分控制，小问分值微调，一键平均辅助
- **题号编排**: 增删题目自动重排，支持手动微调
- **版本控制**: 每次保存生成历史版本，支持查看和回滚
- **预览视图**: 适应宽度/100% 实际大小/双页并排

### 导出排版
- **Word 导出**:
  - 代码块：等宽字体 Consolas + 浅灰背景 + 边框，样式直接写死
  - 填空下划线：Tab+ 前导符确保平齐
  - 不依赖 Word 样式集，杜绝格式错乱
- **答题卡**: 单页/双页模板自适应
- **卷面元素**: 密封线、页眉页脚、考生信息区、计分框

### 统计分析
- 题库资源统计：Python/Pandas/Flask/硬件网络题量分布
- 算法分布：排序/二分/递归/链表/树
- 知识点覆盖分析：生成核心素养雷达图

## API 接口

### 知识点
- `GET /api/knowledge-points` - 获取知识点树
- `POST /api/knowledge-points` - 添加知识点
- `PUT /api/knowledge-points/<id>` - 更新知识点
- `DELETE /api/knowledge-points/<id>` - 删除知识点
- `GET /api/knowledge-points/export` - 导出 JSON
- `POST /api/knowledge-points/import` - 导入 JSON

### 试题
- `GET /api/questions` - 获取试题列表 (支持搜索过滤)
- `POST /api/questions` - 创建试题
- `PUT /api/questions/<id>` - 更新试题
- `DELETE /api/questions/<id>` - 删除试题 (进入回收站)
- `POST /api/questions/<id>/restore` - 从回收站恢复
- `POST /api/questions/batch-import` - 批量导入
- `GET /api/questions/statistics` - 获取统计信息

### 试卷
- `GET /api/papers` - 获取试卷列表
- `POST /api/papers` - 创建试卷
- `PUT /api/papers/<id>` - 更新试卷
- `GET /api/papers/<id>/versions` - 获取版本历史
- `POST /api/papers/<id>/rollback/<version>` - 回滚到指定版本
- `POST /api/papers/auto-generate` - 智能组卷
- `POST /api/papers/<id>/export-word` - 导出 Word
- `POST /api/papers/<id>/export-answer-sheet` - 导出答题卡

## 单元测试

运行全部测试：

```bash
python -m unittest tests.test_services -v
```

### 测试覆盖

| 测试类 | 测试用例数 | 覆盖率 |
|--------|-----------|--------|
| TestKnowledgePointService | 8 | 知识点 CRUD、导入导出 |
| TestQuestionService | 11 | 试题 CRUD、搜索、填空管理、回收站 |
| TestExamPaperService | 8 | 试卷 CRUD、版本控制、智能组卷 |
| TestImageService | 2 | 图片压缩 |
| TestExportService | 2 | Word/答题卡导出 |
| TestRecycleBinAutoCleanup | 1 | 回收站清理逻辑 |
| **总计** | **31** | **核心功能全覆盖** |

## 验收标准对照

| 需求 | 实现状态 | 验证方式 |
|------|---------|---------|
| 代码填空双轨操作 | ✅ | 编辑器选中生成 + 填空管理面板 |
| 解析区富文本 | ✅ | 支持图片、代码块、LaTeX |
| 批量导入查重弹窗 | ✅ | manual 模式返回冲突列表 |
| 换题双重机制 | ✅ | 一键盲换 + 同类推荐 |
| 非选择题分值微调 | ✅ | 总分校验 + 一键平均 |
| 题号自动重排 | ✅ | 增删自动调整 + 手动修改 |
| Word 代码块防乱 | ✅ | 等宽字体 + 样式写死 |
| 填空下划线平齐 | ✅ | Tab+ 前导符 |
| 答题卡单双页 | ✅ | layout 参数切换 |
| 防丢失 LocalStorage | ✅ | 前端实现，每分钟自动保存 |
| 快捷键支持 | ✅ | Tab 跳转填空、Ctrl+Enter 保存 |
| 回收站 30 天清理 | ✅ | cleanup_recycle_bin() 定时调用 |

## 浏览器兼容性

- Chrome 90+
- Edge 90+
- Firefox 90+

## 性能指标

- 复杂组卷接口响应 ≤ 5 秒
- Word/PDF 导出响应 ≤ 15 秒
- 全文检索响应 ≤ 2 秒

## 开发者

浙江省信息技术学科专属版 V3.0 终极执行版
