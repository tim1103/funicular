/**
 * 浙江省信息技术学科个人题库与试卷管理系统 - 主应用逻辑
 * V3.0 终极执行版
 */

// ==================== 全局状态管理 ====================
const AppState = {
    currentPage: 'dashboard',
    autoSaveTimer: null,
    draftData: {},
    monacoEditor: null
};

// ==================== 初始化 ====================
document.addEventListener('DOMContentLoaded', function() {
    initNavigation();
    initAutoSave();
    initShortcuts();
    checkDraftRecovery();
    loadDashboard();
});

// 导航初始化
function initNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        item.addEventListener('click', function() {
            const page = this.dataset.page;
            switchPage(page);
            
            // 更新激活状态
            navItems.forEach(i => i.classList.remove('active'));
            this.classList.add('active');
        });
    });
}

// 页面切换
function switchPage(page) {
    AppState.currentPage = page;
    const pageTitle = document.getElementById('page-title');
    
    switch(page) {
        case 'dashboard':
            pageTitle.textContent = '首页概览';
            loadDashboard();
            break;
        case 'questions':
            pageTitle.textContent = '题库管理';
            loadQuestionsPage();
            break;
        case 'papers':
            pageTitle.textContent = '试卷管理';
            loadPapersPage();
            break;
        case 'knowledge':
            pageTitle.textContent = '知识点树';
            loadKnowledgePage();
            break;
        case 'statistics':
            pageTitle.textContent = '统计分析';
            loadStatisticsPage();
            break;
        case 'recycle':
            pageTitle.textContent = '回收站';
            loadRecycleBinPage();
            break;
    }
}

// ==================== 自动保存机制 ====================
function initAutoSave() {
    // 每分钟自动保存到 LocalStorage
    AppState.autoSaveTimer = setInterval(() => {
        saveToLocalStorage();
        updateAutoSaveStatus('已保存', 'success');
    }, 60000);
    
    // 页面关闭前提示
    window.addEventListener('beforeunload', function(e) {
        if (hasUnsavedChanges()) {
            e.preventDefault();
            e.returnValue = '';
        }
    });
}

function saveToLocalStorage() {
    const editorContent = {};
    
    // 保存 Monaco 编辑器内容
    if (AppState.monacoEditor) {
        editorContent.code = AppState.monacoEditor.getValue();
    }
    
    // 保存表单数据
    const formInputs = document.querySelectorAll('input, textarea');
    formInputs.forEach((input, index) => {
        if (input.value) {
            editorContent[`input_${index}`] = input.value;
        }
    });
    
    localStorage.setItem('question_bank_draft', JSON.stringify({
        content: editorContent,
        timestamp: Date.now(),
        page: AppState.currentPage
    }));
}

function checkDraftRecovery() {
    const draft = localStorage.getItem('question_bank_draft');
    if (draft) {
        const data = JSON.parse(draft);
        const age = Date.now() - data.timestamp;
        
        // 30 分钟内的草稿才提示恢复
        if (age < 30 * 60 * 1000 && data.content && Object.keys(data.content).length > 0) {
            document.getElementById('draft-recovery-modal').classList.remove('hidden');
        }
    }
}

function recoverDraft() {
    const draft = localStorage.getItem('question_bank_draft');
    if (draft) {
        const data = JSON.parse(draft);
        // TODO: 根据页面类型恢复草稿
        alert('草稿已恢复！');
    }
    closeModal('draft-recovery-modal');
}

function discardDraft() {
    localStorage.removeItem('question_bank_draft');
    closeModal('draft-recovery-modal');
}

function hasUnsavedChanges() {
    // 检查是否有未保存的更改
    return false; // TODO: 实现详细检查逻辑
}

function updateAutoSaveStatus(text, status) {
    const btn = document.getElementById('auto-save-status');
    if (btn) {
        btn.innerHTML = `<span class="status-dot"></span>${text}`;
    }
}

// ==================== 快捷键支持 ====================
function initShortcuts() {
    document.addEventListener('keydown', function(e) {
        // Ctrl + Enter: 保存
        if (e.ctrlKey && e.key === 'Enter') {
            e.preventDefault();
            saveCurrentContent();
        }
        
        // Ctrl + S: 快速保存
        if (e.ctrlKey && e.key === 's') {
            e.preventDefault();
            saveToLocalStorage();
            showToast('已保存到本地草稿箱');
        }
        
        // Esc: 关闭弹窗
        if (e.key === 'Escape') {
            const modals = document.querySelectorAll('.modal:not(.hidden)');
            modals.forEach(modal => modal.classList.add('hidden'));
        }
        
        // Ctrl + F: 搜索
        if (e.ctrlKey && e.key === 'f') {
            e.preventDefault();
            if (AppState.currentPage === 'questions') {
                document.querySelector('#search-input')?.focus();
            }
        }
        
        // Ctrl + N: 新建
        if (e.ctrlKey && e.key === 'n') {
            e.preventDefault();
            if (AppState.currentPage === 'questions') {
                showQuestionModal();
            }
        }
    });
    
    // 快捷键帮助按钮
    document.getElementById('global-shortcut-help')?.addEventListener('click', function() {
        document.getElementById('shortcut-help-modal').classList.remove('hidden');
    });
}

function saveCurrentContent() {
    // TODO: 实现保存逻辑
    showToast('保存成功！');
}

function showToast(message, duration = 2000) {
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.textContent = message;
    toast.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: #52c41a;
        color: white;
        padding: 12px 24px;
        border-radius: 4px;
        z-index: 2000;
        animation: slideIn 0.3s ease;
    `;
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.remove();
    }, duration);
}

// ==================== 模态框管理 ====================
function showModal(modalId) {
    document.getElementById(modalId).classList.remove('hidden');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.add('hidden');
}

// ==================== API 请求封装 ====================
async function apiRequest(url, options = {}) {
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json'
        }
    };
    
    const response = await fetch(url, { ...defaultOptions, ...options });
    
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || '请求失败');
    }
    
    return response.json();
}

// ==================== 页面加载函数 ====================

// 加载首页概览
function loadDashboard() {
    const container = document.getElementById('page-container');
    container.innerHTML = `
        <div class="card">
            <h3 class="card-title">📊 题库概览</h3>
            <div id="dashboard-stats" class="stats-grid">
                <div class="loading">加载中...</div>
            </div>
        </div>
        
        <div class="card">
            <h3 class="card-title">📈 最近活动</h3>
            <div id="recent-activity">
                <p class="empty-state-text">暂无最近活动</p>
            </div>
        </div>
    `;
    
    loadDashboardStats();
}

async function loadDashboardStats() {
    try {
        const stats = await apiRequest('/api/questions/statistics');
        const container = document.getElementById('dashboard-stats');
        
        container.innerHTML = `
            <div class="stat-card">
                <h4>试题总数</h4>
                <p class="stat-number">${stats.total_questions || 0}</p>
            </div>
            <div class="stat-card">
                <h4>试卷总数</h4>
                <p class="stat-number">${stats.total_papers || 0}</p>
            </div>
            <div class="stat-card">
                <h4>知识点数量</h4>
                <p class="stat-number">${stats.total_knowledge_points || 0}</p>
            </div>
            <div class="stat-card">
                <h4>回收站试题</h4>
                <p class="stat-number">${stats.recycle_bin_count || 0}</p>
            </div>
        `;
    } catch (error) {
        console.error('加载统计失败:', error);
        document.getElementById('dashboard-stats').innerHTML = '<p class="text-danger">加载失败</p>';
    }
}

// 加载题库管理页面
function loadQuestionsPage() {
    const container = document.getElementById('page-container');
    container.innerHTML = `
        <div class="card">
            <div class="toolbar">
                <div class="search-box">
                    <input type="text" id="search-input" class="form-control" placeholder="搜索题干、代码片段..." style="width: 300px;">
                    <button class="btn btn-primary" onclick="searchQuestions()">🔍 搜索</button>
                </div>
                <div class="actions">
                    <button class="btn btn-secondary" onclick="toggleRecycleBinFilter()">♻️ 回收站</button>
                    <button class="btn btn-primary" onclick="showQuestionModal()">➕ 新建试题</button>
                </div>
            </div>
        </div>
        
        <div class="card">
            <table class="data-table">
                <thead>
                    <tr>
                        <th>题号</th>
                        <th>题干摘要</th>
                        <th>题型</th>
                        <th>难度</th>
                        <th>分值</th>
                        <th>知识点</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody id="questions-table-body">
                    <tr><td colspan="7" class="empty-state-text">加载中...</td></tr>
                </tbody>
            </table>
        </div>
        
        <!-- 试题编辑弹窗 -->
        <div id="question-modal" class="modal hidden">
            <div class="modal-content modal-large">
                <h3 id="question-modal-title">新建试题</h3>
                <form id="question-form">
                    <div class="form-group">
                        <label class="form-label">题型 *</label>
                        <select id="question-type" class="form-control" required>
                            <option value="single_choice">单选题</option>
                            <option value="python_reading">Python 阅读题</option>
                            <option value="python_fill">Python 代码填空题</option>
                            <option value="flowchart">流程图分析题</option>
                            <option value="flask_fill">Flask 代码填空题</option>
                            <option value="pandas_data">Pandas 数据处理题</option>
                            <option value="tree_list">二叉树/链表操作题</option>
                        </select>
                    </div>
                    
                    <div class="form-group">
                        <label class="form-label">题干 *</label>
                        <textarea id="question-title" class="form-control" rows="4" required placeholder="请输入题干，支持 LaTeX 公式：$E = mc^2$"></textarea>
                    </div>
                    
                    <div class="form-group">
                        <label class="form-label">代码内容</label>
                        <div class="editor-container">
                            <div id="monaco-editor" class="editor-wrapper"></div>
                        </div>
                        <div class="fill-blank-panel" id="fill-blank-panel" style="display:none;">
                            <h4>填空管理</h4>
                            <div id="fill-blanks-list"></div>
                            <button type="button" class="btn btn-secondary" onclick="addFillBlank()">+ 添加填空</button>
                        </div>
                    </div>
                    
                    <div class="form-group">
                        <label class="form-label">难度</label>
                        <select id="question-difficulty" class="form-control">
                            <option value="1">易</option>
                            <option value="2" selected>中</option>
                            <option value="3">难</option>
                        </select>
                    </div>
                    
                    <div class="form-group">
                        <label class="form-label">分值</label>
                        <input type="number" id="question-score" class="form-control" value="2" step="0.5" min="0.5">
                    </div>
                    
                    <div class="form-group">
                        <label class="form-label">解析</label>
                        <textarea id="question-analysis" class="form-control" rows="4" placeholder="支持图片、代码块和 LaTeX 公式"></textarea>
                    </div>
                    
                    <div class="form-group">
                        <label class="form-label">关联知识点</label>
                        <div id="knowledge-point-selector"></div>
                    </div>
                </form>
                
                <div class="modal-actions">
                    <button type="button" class="btn btn-secondary" onclick="closeModal('question-modal')">取消</button>
                    <button type="button" class="btn btn-primary" onclick="saveQuestion()">保存</button>
                </div>
            </div>
        </div>
    `;
    
    loadQuestionsList();
    initMonacoEditor();
}

// 初始化 Monaco 编辑器
function initMonacoEditor() {
    require.config({ paths: { vs: 'https://cdn.jsdelivr.net/npm/monaco-editor@0.44.0/min/vs' }});
    require(['vs/editor/editor.main'], function() {
        AppState.monacoEditor = monaco.editor.create(document.getElementById('monaco-editor'), {
            value: '',
            language: 'python',
            theme: 'vs-light',
            automaticLayout: true,
            minimap: { enabled: false },
            fontSize: 14,
            lineNumbers: 'on',
            renderWhitespace: 'selection',
            tabSize: 4,
            insertSpaces: true
        });
        
        // Tab 键在填空位跳转
        AppState.monacoEditor.addCommand(monaco.KeyMod.Tab, function() {
            // TODO: 实现填空位跳转逻辑
        });
    });
}

// 加载试题列表
async function loadQuestionsList(filters = {}) {
    try {
        const params = new URLSearchParams(filters);
        const questions = await apiRequest(`/api/questions?${params}`);
        
        const tbody = document.getElementById('questions-table-body');
        if (questions.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="empty-state-text">暂无试题</td></tr>';
            return;
        }
        
        tbody.innerHTML = questions.map(q => `
            <tr>
                <td>${q.id}</td>
                <td>${q.title.substring(0, 50)}${q.title.length > 50 ? '...' : ''}</td>
                <td><span class="tag tag-primary">${translateQuestionType(q.question_type)}</span></td>
                <td>${['', '易', '中', '难'][q.difficulty]}</td>
                <td>${q.score}</td>
                <td>${q.knowledge_point_ids ? q.knowledge_point_ids.length + '个' : '-'}</td>
                <td>
                    <button class="btn btn-secondary" onclick="editQuestion(${q.id})">编辑</button>
                    <button class="btn btn-danger" onclick="deleteQuestion(${q.id})">删除</button>
                </td>
            </tr>
        `).join('');
    } catch (error) {
        console.error('加载试题列表失败:', error);
        document.getElementById('questions-table-body').innerHTML = '<tr><td colspan="7" class="text-danger">加载失败</td></tr>';
    }
}

function translateQuestionType(type) {
    const map = {
        'single_choice': '单选题',
        'python_reading': 'Python 阅读',
        'python_fill': 'Python 填空',
        'flowchart': '流程图',
        'flask_fill': 'Flask 填空',
        'pandas_data': 'Pandas 处理',
        'tree_list': '树/链表'
    };
    return map[type] || type;
}

function searchQuestions() {
    const keyword = document.getElementById('search-input').value;
    loadQuestionsList({ keyword });
}

function toggleRecycleBinFilter() {
    // TODO: 切换回收站过滤
    showToast('回收站功能开发中...');
}

function showQuestionModal(questionId = null) {
    const modal = document.getElementById('question-modal');
    const title = document.getElementById('question-modal-title');
    
    if (questionId) {
        title.textContent = '编辑试题';
        // TODO: 加载试题详情
    } else {
        title.textContent = '新建试题';
        document.getElementById('question-form').reset();
    }
    
    modal.classList.remove('hidden');
}

async function saveQuestion() {
    const formData = {
        title: document.getElementById('question-title').value,
        question_type: document.getElementById('question-type').value,
        difficulty: parseInt(document.getElementById('question-difficulty').value),
        score: parseFloat(document.getElementById('question-score').value),
        code_content: AppState.monacoEditor ? AppState.monacoEditor.getValue() : '',
        analysis: document.getElementById('question-analysis').value
    };
    
    try {
        await apiRequest('/api/questions', {
            method: 'POST',
            body: JSON.stringify(formData)
        });
        
        closeModal('question-modal');
        loadQuestionsList();
        showToast('保存成功！');
    } catch (error) {
        alert('保存失败：' + error.message);
    }
}

async function editQuestion(id) {
    showQuestionModal(id);
    // TODO: 加载详情
}

async function deleteQuestion(id) {
    if (!confirm('确定要删除这道试题吗？（将移至回收站）')) return;
    
    try {
        await apiRequest(`/api/questions/${id}`, { method: 'DELETE' });
        loadQuestionsList();
        showToast('已移至回收站');
    } catch (error) {
        alert('删除失败：' + error.message);
    }
}

// 加载试卷管理页面
function loadPapersPage() {
    const container = document.getElementById('page-container');
    container.innerHTML = `
        <div class="card">
            <div class="toolbar">
                <button class="btn btn-primary" onclick="showPaperTemplateModal()">📋 从模板创建</button>
                <button class="btn btn-success" onclick="showAutoGenerateModal()">🤖 智能组卷</button>
            </div>
        </div>
        
        <div class="card">
            <h3 class="card-title">我的试卷</h3>
            <table class="data-table">
                <thead>
                    <tr>
                        <th>标题</th>
                        <th>类型</th>
                        <th>总分</th>
                        <th>版本</th>
                        <th>创建时间</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody id="papers-table-body">
                    <tr><td colspan="6" class="empty-state-text">加载中...</td></tr>
                </tbody>
            </table>
        </div>
    `;
    
    loadPapersList();
}

async function loadPapersList() {
    try {
        const papers = await apiRequest('/api/papers');
        
        const tbody = document.getElementById('papers-table-body');
        if (papers.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" class="empty-state-text">暂无试卷</td></tr>';
            return;
        }
        
        tbody.innerHTML = papers.map(p => `
            <tr>
                <td>${p.title}</td>
                <td><span class="tag ${p.paper_type === '学考' ? 'tag-success' : 'tag-primary'}">${p.paper_type}</span></td>
                <td>${p.total_score}</td>
                <td>v${p.version}</td>
                <td>${new Date(p.created_at).toLocaleDateString()}</td>
                <td>
                    <button class="btn btn-secondary" onclick="viewPaper(${p.id})">查看</button>
                    <button class="btn btn-primary" onclick="exportPaper(${p.id})">导出 Word</button>
                    <button class="btn btn-success" onclick="exportAnswerSheet(${p.id})">答题卡</button>
                </td>
            </tr>
        `).join('');
    } catch (error) {
        console.error('加载试卷列表失败:', error);
    }
}

function showPaperTemplateModal() {
    showToast('模板选择功能开发中...');
}

async function showAutoGenerateModal() {
    const paperType = prompt('请输入试卷类型 (学考/选考):', '学考');
    if (!paperType || !['学考', '选考'].includes(paperType)) {
        alert('请输入有效的试卷类型：学考 或 选考');
        return;
    }
    
    const title = prompt('请输入试卷标题:', `${paperType}模拟试卷`);
    if (!title) return;
    
    try {
        const response = await fetch('/api/papers/auto-generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, paper_type: paperType })
        });
        
        const result = await response.json();
        
        if (response.ok) {
            showToast(`智能组卷成功！试卷 ID: ${result.paper.id}`);
            // 刷新试卷列表
            loadPapersList();
        } else {
            alert('组卷失败：' + result.error);
        }
    } catch (error) {
        alert('组卷失败：' + error.message);
    }
}

function viewPaper(id) {
    showToast('试卷预览功能开发中...');
}

async function exportPaper(id) {
    try {
        const response = await fetch(`/api/papers/${id}/export-word`, {
            method: 'POST'
        });
        
        if (!response.ok) {
            throw new Error('导出失败');
        }
        
        // 触发下载
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `试卷_${id}.docx`;
        a.click();
        window.URL.revokeObjectURL(url);
        
        showToast('导出成功！');
    } catch (error) {
        alert('导出失败：' + error.message);
    }
}

async function exportAnswerSheet(id) {
    const layout = prompt('请输入答题卡布局 (single/double):', 'single');
    if (!layout) return;
    
    try {
        const response = await fetch(`/api/papers/${id}/export-answer-sheet`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ layout })
        });
        
        if (!response.ok) {
            throw new Error('导出失败');
        }
        
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `答题卡_${id}.docx`;
        a.click();
        window.URL.revokeObjectURL(url);
        
        showToast('导出成功！');
    } catch (error) {
        alert('导出失败：' + error.message);
    }
}

// 加载知识点页面
function loadKnowledgePage() {
    const container = document.getElementById('page-container');
    container.innerHTML = `
        <div class="card">
            <div class="toolbar">
                <button class="btn btn-primary" onclick="addKnowledgePoint()">➕ 添加知识点</button>
                <button class="btn btn-secondary" onclick="exportKnowledgePoints()">📤 导出 JSON</button>
                <button class="btn btn-secondary" onclick="importKnowledgePoints()">📥 导入 JSON</button>
            </div>
        </div>
        
        <div class="card">
            <h3 class="card-title">知识点树</h3>
            <div id="knowledge-tree" class="knowledge-tree">
                <div class="loading">加载中...</div>
            </div>
        </div>
    `;
    
    loadKnowledgeTree();
}

async function loadKnowledgeTree() {
    try {
        const tree = await apiRequest('/api/knowledge-points');
        renderKnowledgeTree(tree, document.getElementById('knowledge-tree'));
    } catch (error) {
        console.error('加载知识点树失败:', error);
    }
}

function renderKnowledgeTree(nodes, container, level = 0) {
    if (!nodes || nodes.length === 0) {
        container.innerHTML = '<p class="empty-state-text">暂无知识点</p>';
        return;
    }
    
    let html = '<div class="tree-root">';
    nodes.forEach(node => {
        html += `
            <div class="tree-node">
                <div class="tree-node-content">
                    <span class="icon">${node.level === 1 ? '📚' : node.level === 2 ? '📖' : '🏷️'}</span>
                    <span>${node.name}</span>
                    <span class="tag tag-primary">${node.code}</span>
                    <button class="btn btn-secondary" onclick="editKnowledgePoint(${node.id})" style="margin-left:auto;">编辑</button>
                </div>
            </div>
        `;
    });
    html += '</div>';
    
    container.innerHTML = html;
}

function addKnowledgePoint() {
    showToast('添加知识点功能开发中...');
}

function editKnowledgePoint(id) {
    showToast('编辑知识点功能开发中...');
}

function exportKnowledgePoints() {
    window.open('/api/knowledge-points/export', '_blank');
}

function importKnowledgePoints() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.json';
    input.onchange = async (e) => {
        const file = e.target.files[0];
        if (!file) return;
        
        const formData = new FormData();
        formData.append('file', file);
        formData.append('incremental', 'true');
        
        try {
            const response = await fetch('/api/knowledge-points/import', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            if (response.ok) {
                showToast(result.message || '导入成功');
                loadKnowledgeTree();
            } else {
                alert('导入失败：' + result.error);
            }
        } catch (error) {
            alert('导入失败：' + error.message);
        }
    };
    input.click();
}

// 加载统计页面
function loadStatisticsPage() {
    const container = document.getElementById('page-container');
    container.innerHTML = `
        <div class="card">
            <h3 class="card-title">📊 题库资源统计</h3>
            <div id="tech-stack-chart" class="chart-container">
                <div class="loading">加载中...</div>
            </div>
        </div>
        
        <div class="card">
            <h3 class="card-title">🎯 知识点覆盖分析</h3>
            <div id="coverage-chart" class="chart-container">
                <div class="loading">加载中...</div>
            </div>
        </div>
    `;
    
    loadStatistics();
}

async function loadStatistics() {
    try {
        const stats = await apiRequest('/api/questions/statistics');
        
        // TODO: 使用 Chart.js 渲染图表
        document.getElementById('tech-stack-chart').innerHTML = `
            <pre>${JSON.stringify(stats, null, 2)}</pre>
        `;
        document.getElementById('coverage-chart').innerHTML = `
            <p>知识点覆盖分析图表开发中...</p>
        `;
    } catch (error) {
        console.error('加载统计失败:', error);
    }
}

// 加载回收站页面
function loadRecycleBinPage() {
    const container = document.getElementById('page-container');
    container.innerHTML = `
        <div class="card">
            <div class="toolbar">
                <button class="btn btn-danger" onclick="cleanupRecycleBin()">🗑️ 清空回收站</button>
            </div>
        </div>
        
        <div class="card">
            <h3 class="card-title">回收站（30 天后自动清除）</h3>
            <table class="data-table">
                <thead>
                    <tr>
                        <th>题号</th>
                        <th>题干摘要</th>
                        <th>删除时间</th>
                        <th>剩余天数</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody id="recycle-bin-body">
                    <tr><td colspan="5" class="empty-state-text">加载中...</td></tr>
                </tbody>
            </table>
        </div>
    `;
    
    loadRecycleBinList();
}

async function loadRecycleBinList() {
    try {
        const questions = await apiRequest('/api/questions?in_recycle_bin=true');
        
        const tbody = document.getElementById('recycle-bin-body');
        if (questions.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state-text">回收站为空</td></tr>';
            return;
        }
        
        tbody.innerHTML = questions.map(q => {
            const deletedAt = new Date(q.deleted_at || Date.now());
            const daysLeft = Math.max(0, 30 - Math.floor((Date.now() - deletedAt) / (1000 * 60 * 60 * 24)));
            
            return `
                <tr>
                    <td>${q.id}</td>
                    <td>${q.title.substring(0, 50)}${q.title.length > 50 ? '...' : ''}</td>
                    <td>${deletedAt.toLocaleDateString()}</td>
                    <td>${daysLeft}天</td>
                    <td>
                        <button class="btn btn-success" onclick="restoreQuestion(${q.id})">恢复</button>
                        <button class="btn btn-danger" onclick="permanentlyDelete(${q.id})">彻底删除</button>
                    </td>
                </tr>
            `;
        }).join('');
    } catch (error) {
        console.error('加载回收站失败:', error);
    }
}

async function restoreQuestion(id) {
    try {
        await apiRequest(`/api/questions/${id}/restore`, { method: 'POST' });
        loadRecycleBinList();
        showToast('恢复成功');
    } catch (error) {
        alert('恢复失败：' + error.message);
    }
}

async function permanentlyDelete(id) {
    if (!confirm('确定要彻底删除这道试题吗？此操作不可恢复！')) return;
    
    try {
        await apiRequest(`/api/questions/${id}/permanent-delete`, { method: 'DELETE' });
        loadRecycleBinList();
        showToast('已彻底删除');
    } catch (error) {
        alert('删除失败：' + error.message);
    }
}

async function cleanupRecycleBin() {
    if (!confirm('确定要清空回收站吗？所有试题将永久删除！')) return;
    
    try {
        await apiRequest('/api/questions/recycle-bin/cleanup', { method: 'POST' });
        loadRecycleBinList();
        showToast('回收站已清空');
    } catch (error) {
        alert('清空失败：' + error.message);
    }
}
