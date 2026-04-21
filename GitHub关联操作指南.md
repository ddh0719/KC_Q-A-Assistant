# 🚀 将项目关联到GitHub完整指南

## 📋 前置准备

### 1. 安装Git（如果还没安装）

#### Windows系统：
1. 访问 https://git-scm.com/download/win
2. 下载并运行安装程序
3. 使用默认选项安装
4. 安装完成后**重启PowerShell或CMD**

#### 验证安装：
```powershell
git --version
# 应该显示类似：git version 2.xx.x
```

---

### 2. 配置Git用户信息

```powershell
# 设置用户名（建议使用GitHub用户名）
git config --global user.name "YourName"

# 设置邮箱（使用GitHub注册邮箱）
git config --global user.email "your-email@example.com"

# 查看配置
git config --list
```

---

## 🔧 操作步骤

### 步骤1：在GitHub上创建新仓库

1. **登录GitHub**
   - 访问：https://github.com
   - 登录您的账号

2. **创建新仓库**
   - 点击右上角 "+" → "New repository"
   - 填写信息：
     - **Repository name**: `company-knowledge-qa` (或其他名称)
     - **Description**: `公司内部知识问答系统 - 基于Elasticsearch + Qwen3-Embedding + DeepSeek`
     - **Visibility**: 
       - ⚠️ **Private**（推荐，因为包含密码等敏感信息）
       - 或 Public（如果确定要公开）
     - **不要勾选** "Initialize this repository with a README"
   
3. **点击 "Create repository"**

4. **复制仓库URL**
   - 创建后会显示类似：`https://github.com/yourusername/company-knowledge-qa.git`
   - 复制这个URL，后面会用到

---

### 步骤2：初始化本地Git仓库

在项目根目录打开PowerShell，执行：

```powershell
# 进入项目目录
cd C:\Users\10425\Desktop\AI\21\CASE-AI搜索问答

# 初始化Git仓库
git init

# 查看所有文件状态
git status
```

---

### 步骤3：创建 .gitignore 文件

⚠️ **重要**：防止敏感信息和大型文件被上传

在项目根目录创建 `.gitignore` 文件，内容如下：

```gitignore
# ==========================================
# Python
# ==========================================
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# ==========================================
# 虚拟环境
# ==========================================
venv/
env/
ENV/
.venv

# ==========================================
# IDE配置
# ==========================================
.vscode/
.idea/
*.swp
*.swo
*~

# ==========================================
# Jupyter Notebook
# ==========================================
.ipynb_checkpoints

# ==========================================
# 环境变量和密钥（重要！）
# ==========================================
.env
*.env
es的账号和密码.txt

# ==========================================
# Elasticsearch数据和工作空间
# ==========================================
workspace/
data/

# ==========================================
# 日志文件
# ==========================================
*.log
logs/

# ==========================================
# 临时文件
# ==========================================
*.tmp
*.temp
Thumbs.db
.DS_Store

# ==========================================
# 大型文档文件（可选，如果文档太大）
# ==========================================
# docs/*.pdf
# docs/*.docx

# ==========================================
# HTML文档（可选）
# ==========================================
# *.html
# !README.html
```

创建命令：
```powershell
# 在PowerShell中创建.gitignore
@"
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

venv/
env/
ENV/
.venv

.vscode/
.idea/
*.swp
*.swo
*~

.ipynb_checkpoints

.env
*.env
es的账号和密码.txt

workspace/
data/

*.log
logs/

*.tmp
*.temp
Thumbs.db
.DS_Store
"@ | Out-File -FilePath ".gitignore" -Encoding utf8
```

---

### 步骤4：添加文件到暂存区

```powershell
# 添加所有文件（会自动忽略.gitignore中的文件）
git add .

# 或者逐个添加重要文件
git add *.py
git add README.md
git add qwen_agent/
git add docs/

# 查看已添加的文件
git status
```

---

### 步骤5：提交更改

```powershell
# 首次提交
git commit -m "Initial commit: 公司内部知识问答系统

- 基于Elasticsearch + Qwen3-Embedding + DeepSeek-V3
- 支持混合检索（关键词+向量）
- Web界面（Gradio）
- 文档自动解析和索引
- 528个文档块已完成向量化"
```

---

### 步骤6：关联远程GitHub仓库

```powershell
# 添加远程仓库（替换为您的仓库URL）
git remote add origin https://github.com/yourusername/company-knowledge-qa.git

# 验证远程仓库
git remote -v
```

---

### 步骤7：推送到GitHub

```powershell
# 重命名分支为main
git branch -M main

# 推送到GitHub
git push -u origin main
```

首次推送时，可能需要输入GitHub用户名和密码（或使用Personal Access Token）。

---

## 🔐 GitHub认证方式

### 方式1：使用Personal Access Token（推荐）

1. **生成Token**
   - 访问：https://github.com/settings/tokens
   - 点击 "Generate new token (classic)"
   - 选择权限：至少勾选 `repo`
   - 点击 "Generate token"
   - **复制Token**（只显示一次！）

2. **使用Token推送**
   ```powershell
   # 当提示输入密码时，粘贴Token
   Username: your-github-username
   Password: ghp_xxxxxxxxxxxxxxxxxxxx  # 粘贴Token
   ```

### 方式2：使用SSH密钥

1. **生成SSH密钥**
   ```powershell
   ssh-keygen -t ed25519 -C "your-email@example.com"
   ```

2. **添加公钥到GitHub**
   - 复制公钥内容：`cat ~/.ssh/id_ed25519.pub`
   - 访问：https://github.com/settings/keys
   - 点击 "New SSH key"
   - 粘贴公钥

3. **使用SSH URL**
   ```powershell
   git remote set-url origin git@github.com:yourusername/company-knowledge-qa.git
   ```

---

## ✅ 验证推送成功

1. **刷新GitHub仓库页面**
   - 应该能看到所有文件

2. **检查文件结构**
   ```
   company-knowledge-qa/
   ├── .gitignore
   ├── README.md
   ├── es_document_processor_final_solution.py
   ├── es_agent_vector_gui.py
   ├── add_vector_field_mapping.py
   ├── add_vectors_to_documents.py
   ├── qwen_agent/
   ├── docs/
   └── ...
   ```

---

## 🔄 后续更新流程

### 日常开发后推送代码：

```powershell
# 1. 查看修改的文件
git status

# 2. 添加修改的文件
git add .

# 3. 提交更改
git commit -m "描述本次修改的内容"

# 4. 推送到GitHub
git push
```

### 从GitHub拉取最新代码：

```powershell
# 拉取远程更新
git pull origin main
```

---

## ⚠️ 注意事项

### 1. 敏感信息安全

❌ **不要上传以下文件**：
- `es的账号和密码.txt`
- `.env` 文件（包含API Key）
- 任何包含密码、密钥的文件

✅ **正确做法**：
- 使用 `.gitignore` 排除敏感文件
- 使用环境变量存储密钥
- 在README中说明需要配置哪些环境变量

### 2. 大文件处理

如果 `docs/` 文件夹中的PDF很大（超过100MB）：

**方案A**：不上传文档
```gitignore
# 在.gitignore中添加
docs/*.pdf
```

**方案B**：使用Git LFS（Large File Storage）
```powershell
# 安装Git LFS
git lfs install

# 追踪大文件
git lfs track "*.pdf"

# 添加并提交
git add .gitattributes
git commit -m "Configure Git LFS for PDF files"
```

### 3. 私有仓库 vs 公开仓库

**强烈建议使用私有仓库**，因为：
- 包含ES密码
- 包含DashScope API Key配置示例
- 公司内部文档可能涉及机密

如果必须公开，请：
1. 删除所有敏感信息
2. 使用环境变量替代硬编码密码
3. 提供配置模板而非真实配置

---

## 📝 完善README.md

建议在README中添加：

```markdown
# 公司内部知识问答系统

基于 Elasticsearch + Qwen3-Embedding + DeepSeek-V3 的智能RAG系统

## 快速开始

### 1. 克隆仓库
```bash
git clone https://github.com/yourusername/company-knowledge-qa.git
cd company-knowledge-qa
```

### 2. 安装依赖
```bash
pip install -r requirements.txt
```

### 3. 配置环境变量
```bash
# Windows PowerShell
$env:DASHSCOPE_API_KEY="your-api-key-here"

# Linux/Mac
export DASHSCOPE_API_KEY="your-api-key-here"
```

### 4. 启动Web服务
```bash
python es_agent_vector_gui.py
```

### 5. 访问界面
打开浏览器访问：http://localhost:7860

## 技术栈
- Elasticsearch 9.3.3
- Qwen3-Embedding-v4
- DeepSeek-V3
- Gradio
- Python 3.8+

## 项目结构
（详细说明...）

## 许可证
MIT License
```

---

## 🆘 常见问题

### Q1: 推送失败，提示 "Permission denied"
**A**: 检查认证方式，确保使用了正确的Token或SSH密钥

### Q2: 推送失败，提示 "large file"
**A**: 使用Git LFS或在.gitignore中排除大文件

### Q3: 不小心提交了敏感信息怎么办？
**A**: 
```powershell
# 从Git历史中彻底删除文件
git filter-branch --force --index-filter \
  "git rm --cached --ignore-unmatch es的账号和密码.txt" \
  --prune-empty --tag-name-filter cat -- --all

# 强制推送（谨慎使用）
git push origin --force --all
```

### Q4: 如何查看提交历史？
```powershell
git log --oneline
```

### Q5: 如何撤销某次提交？
```powershell
# 撤销最后一次提交（保留更改）
git reset --soft HEAD~1

# 撤销最后一次提交（丢弃更改）
git reset --hard HEAD~1
```

---

## 📚 参考资源

- Git官方文档：https://git-scm.com/doc
- GitHub Guides：https://guides.github.com/
- Git LFS：https://git-lfs.github.com/
- GitHub CLI：https://cli.github.com/

---

**祝您成功将项目上传到GitHub！** 🎉

如有问题，欢迎随时咨询。
