# 推送到 GitHub（本地执行）

代码已在本目录备好并通过本地验证。当前环境没有 GitHub token，按你的选择由你在本地 push。

## 前置

1. 确认 GitHub 上有目标仓库：`emboparts/joint-module-selector`（Public）。
   - 若还没有：到 <https://github.com/orgs/emboparts/repositories/new> 新建，**不要**勾选 README / LICENSE / .gitignore（本目录已备好，避免冲突），仓库名填 `joint-module-selector`。
   - 需要该组织写权限；若你只想用个人账号，把下面 remote 的 `emboparts` 换成你的用户名，README 里的仓库链接也一并替换。
2. 确保本机已登录 GitHub（HTTPS 方式，git 会弹窗或用凭据管理器）：
   ```bash
   git config --global user.name  "Jarvis S."
   git config --global user.email "sales@emboparts.com"
   ```

## 推送命令（在本目录执行）

```bash
cd "D:/workbuddy空间/EP/建站/EmboParts/github/joint-module-selector"

git init
git add .
git status                 # 核对：不应有 __pycache__ / .pyc / _tmp_*（.gitignore 已排除）
git commit -m "Initial release: joint-module-selector 1.0.0"

git remote add origin https://github.com/emboparts/joint-module-selector.git
git branch -M main
git push -u origin main
```

若 `git push` 要求认证：HTTPS 会弹登录窗；或改用你已有的方式（GH CLI：`gh auth login` 后 `git push` 会自动用其凭据）。

## 推送后（可选，但建议做）

1. **开 GitHub Pages**（本仓已带 `.github/workflows/pages.yml`，用 Actions 方式）：
   - 仓库 → Settings → Pages → Build and deployment → Source 选 **GitHub Actions**。
   - 首次推送后 workflow 会自动从 CSV 重建 demo 并发布，约 1 分钟上线：<https://emboparts.github.io/joint-module-selector/>。
   - 在 Settings → Actions → General → Workflow permissions 勾选 **Read and write permissions**（deploy-pages 需要 `id-token: write`，workflow 里已声明）。
2. **官网回链**：把 Pages 地址加到 `emboparts.com` 的 `/about/` 或 insights 文章的 sameAs / 外链区，把流量从 GitHub 引回官网选型器 <https://emboparts.com/joint-modules/selector/>。
3. **仓库备注**：README 顶部已声明数据 CC BY 4.0、代码 MIT、EmboParts 署名与官网链接；所有型号链接指向 emboparts.com，无需再改。

## 本地验证（推送前已通过，可复跑）

```bash
python -m unittest discover -s tests -v   # 12 passed
node mcp/selftest.mjs                     # 27 passed
python scripts/build.py                   # 从 CSV 重建 demo 与 MCP 数据
python -m joint_selector.cli size --payload 5 --reach 0.7   # CLI 样例
```

数据一致性：`data/joint-modules.csv` 与 `emboparts-specs` 的 CSV 逐字节一致（142 配置 / 6 品牌 / 8 行排除）。
