# ==========================================
# GitHub关联快速操作脚本
# 使用前请先阅读 GitHub关联操作指南.md
# ==========================================

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  GitHub关联快速操作脚本" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查Git是否安装
Write-Host "[1/7] 检查Git是否安装..." -ForegroundColor Yellow
try {
    $gitVersion = git --version
    Write-Host "✓ Git已安装: $gitVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Git未安装！" -ForegroundColor Red
    Write-Host "请先安装Git: https://git-scm.com/download/win" -ForegroundColor Red
    exit 1
}

Write-Host ""

# 检查是否已初始化Git仓库
Write-Host "[2/7] 检查Git仓库状态..." -ForegroundColor Yellow
if (Test-Path .git) {
    Write-Host "✓ Git仓库已存在" -ForegroundColor Green
} else {
    Write-Host "正在初始化Git仓库..." -ForegroundColor Yellow
    git init
    Write-Host "✓ Git仓库初始化成功" -ForegroundColor Green
}

Write-Host ""

# 配置Git用户信息
Write-Host "[3/7] 配置Git用户信息..." -ForegroundColor Yellow
$currentName = git config user.name
$currentEmail = git config user.email

if (-not $currentName -or -not $currentEmail) {
    Write-Host "请输入您的GitHub用户名:" -ForegroundColor Cyan
    $userName = Read-Host
    Write-Host "请输入您的GitHub邮箱:" -ForegroundColor Cyan
    $userEmail = Read-Host
    
    git config user.name $userName
    git config user.email $userEmail
    Write-Host "✓ Git用户信息配置成功" -ForegroundColor Green
} else {
    Write-Host "✓ Git用户信息已配置" -ForegroundColor Green
    Write-Host "  用户名: $currentName" -ForegroundColor Gray
    Write-Host "  邮箱: $currentEmail" -ForegroundColor Gray
}

Write-Host ""

# 创建.gitignore（如果不存在）
Write-Host "[4/7] 检查.gitignore文件..." -ForegroundColor Yellow
if (Test-Path .gitignore) {
    Write-Host "✓ .gitignore文件已存在" -ForegroundColor Green
} else {
    Write-Host "✗ .gitignore文件不存在，请运行创建脚本" -ForegroundColor Red
}

Write-Host ""

# 查看文件状态
Write-Host "[5/7] 查看文件状态..." -ForegroundColor Yellow
git status

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  下一步操作指南" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "请在GitHub上创建新仓库，然后执行以下命令：" -ForegroundColor Yellow
Write-Host ""
Write-Host "1. 添加所有文件到暂存区:" -ForegroundColor Cyan
Write-Host "   git add ." -ForegroundColor White
Write-Host ""
Write-Host "2. 提交更改:" -ForegroundColor Cyan
Write-Host '   git commit -m "Initial commit: 公司内部知识问答系统"' -ForegroundColor White
Write-Host ""
Write-Host "3. 关联远程仓库（替换为您的仓库URL）:" -ForegroundColor Cyan
Write-Host "   git remote add origin https://github.com/yourusername/repo-name.git" -ForegroundColor White
Write-Host ""
Write-Host "4. 重命名分支并推送:" -ForegroundColor Cyan
Write-Host "   git branch -M main" -ForegroundColor White
Write-Host "   git push -u origin main" -ForegroundColor White
Write-Host ""
Write-Host "详细步骤请参考: GitHub关联操作指南.md" -ForegroundColor Yellow
Write-Host ""
