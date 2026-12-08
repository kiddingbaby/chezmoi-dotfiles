# chezmoi 与 GitHub 集成

chezmoi 把仓库中的源文件渲染到当前设备，Git 负责版本记录，GitHub 保存远端仓库。
一次典型修改经过 `编辑 → diff → apply → commit → push`；另一台设备获取后再应用。

## 连接 GitHub

安装 [Git](https://git-scm.com/downloads)、[chezmoi](https://www.chezmoi.io/install/) 和
[GitHub CLI](https://cli.github.com/)。推荐先用 HTTPS 完成示例：

```bash
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git --hostname github.com
gh auth status --hostname github.com
```

GitHub CLI 配置 Git 的凭据助手，chezmoi clone/push 时沿用 Git 的认证。公开仓库可以直接
clone；私有仓库需要当前账号已有读取权限。不要把 token 写入仓库 URL 或提交到配置文件。

## 创建自己的仓库

在本仓库页面选择 **Use this template → Create a new repository**，或执行：

```bash
gh repo create YOUR_ACCOUNT/dotfiles --private \
  --template kiddingbaby/chezmoi-dotfiles
```

将 `YOUR_ACCOUNT` 替换为自己的 GitHub 用户名。示例选择私有仓库，避免个人配置被误公开；
创建公开仓库同样可行。仅需学习时直接 clone 本仓库，并使用
[README 的临时目录流程](../README.md#先在临时目录试用)。

下面的命令用于准备由 chezmoi 管理的新设备，省略 `--apply` 以便先检查变化：

```bash
chezmoi init https://github.com/YOUR_ACCOUNT/dotfiles.git
chezmoi diff
chezmoi apply
chezmoi verify
GIT_CONFIG_GLOBAL="$HOME/.gitconfig.local" gh auth setup-git --hostname github.com
```

最后一步把凭据助手写入设备专属的 `.gitconfig.local`。Git 模板包含这个文件，因此之后的
`chezmoi apply` 不会移除助手配置；初始化前写入 `.gitconfig` 的助手只用于首次 clone。
`.gitconfig.local` 不提交到源仓库，其中的可执行文件路径可能因设备而异。

初始化会询问 Git name、Git email 和 Git 编辑器，并可选择启用 GitHub SSH 和 age 加密。
邮箱可填写自己 GitHub 邮箱设置页面提供的 noreply 地址。这些值进入本机配置，`.gitconfig`
在应用时渲染；源模板不存储实际值。模板和提示流程见 [模板与可选文件](templates.md)，密钥
配置见 [age 加密](encryption.md)。

默认源仓库位于 `~/.local/share/chezmoi`，本机参数位于
`~/.config/chezmoi/chezmoi.toml`。已有 chezmoi 源仓库时，应先确认它的 remote 和内容，
不要把另一个仓库初始化到同一个源目录。

## 修改并推送

模板修改从 chezmoi 入口进行：

```bash
chezmoi edit ~/.gitconfig
chezmoi diff
chezmoi apply
chezmoi git status
chezmoi git diff
chezmoi git add home/dot_gitconfig.tmpl
chezmoi git -- diff --cached
chezmoi git -- commit -m "Update Git defaults"
chezmoi git push
```

姓名和邮箱这类本机参数用 `chezmoi edit-config` 修改，再执行 `chezmoi diff`、
`chezmoi apply`。不要为了改邮箱把模板改成实际个人值。

普通文件可以直接在原位置编辑，例如修改全局忽略规则 `~/.config/git/ignore` 后：

```bash
chezmoi re-add ~/.config/git/ignore
chezmoi git diff
chezmoi git add home/dot_config/git/ignore
chezmoi git -- diff --cached
chezmoi git -- commit -m "Update global Git ignores"
chezmoi git push
```

`re-add` 只同步普通文件，不覆盖模板。`.gitconfig`、`.bash_aliases` 和 `.ssh/config` 都是
模板，继续用 `chezmoi edit`，或对已有差异使用 `chezmoi merge ~/.gitconfig` 后检查模板内容。

新增普通配置时，例如 `chezmoi add ~/.editorconfig`，随后检查源文件和暂存差异再提交。
只登记具体需要管理的路径；客户端登录文件、私钥、token 与 `.env` 不属于这些示例。

## 另一台设备获取变化

已初始化的设备可先获取并预览，再应用：

```bash
chezmoi git -- pull --ff-only
chezmoi diff
chezmoi apply
chezmoi verify
```

确认可直接应用时，也可以用 `chezmoi update` 完成获取和应用。它不会安装本机缺少的工具。
如果 Git 提示分支分叉，先在源仓库中解决提交冲突；如果家目录有独立修改，先用
`chezmoi diff` / `chezmoi merge <文件>` 保留需要的内容。

## 可选：自动提交和推送

示例默认关闭自动提交、推送。熟悉变更范围后，可以通过 `chezmoi edit-config` 修改本机配置：

```toml
[git]
autoCommit = true
autoPush = true
```

这是 chezmoi 操作修改源状态后的 Git 自动化。直接编辑家目录文件后，仍需 `chezmoi re-add`
等操作把变化带回源仓库；它本身不是文件监听服务，也不会定时拉取远端。

## 可选：使用 SSH 连接 GitHub

[`private_dot_ssh/private_config.tmpl`](../home/private_dot_ssh/private_config.tmpl) 展示单个
GitHub SSH 身份；初始化时选择不启用时，[`.chezmoiignore`](../home/.chezmoiignore) 会跳过
`.ssh`。每台设备分别生成密钥并向 GitHub 添加公钥，按
[GitHub SSH 文档](https://docs.github.com/en/authentication/connecting-to-github-with-ssh)
完成配置。应用前合并已有 `~/.ssh/config`；示例期望密钥路径为 `~/.ssh/id_ed25519_github`。
`private_` 只控制文件权限，不会加密内容。

认证就绪后，在已初始化设备切换 remote：

```bash
chezmoi git remote set-url origin git@github.com:YOUR_ACCOUNT/dotfiles.git
chezmoi git ls-remote origin
```

新设备可直接执行 `chezmoi init git@github.com:YOUR_ACCOUNT/dotfiles.git`，再检查并应用。
GitHub 托管仓库即可完成这一流程，不需要 GitHub Actions 或额外的同步机器人。

## 官方参考

- [GitHub CLI 认证](https://cli.github.com/manual/gh_auth_login)
- [Git 凭据助手](https://cli.github.com/manual/gh_auth_setup-git)
- [从模板创建仓库](https://cli.github.com/manual/gh_repo_create)
- [chezmoi 初始化](https://www.chezmoi.io/user-guide/setup/)
- [chezmoi 日常操作与自动提交](https://www.chezmoi.io/user-guide/daily-operations/)
- [chezmoi re-add 的模板边界](https://www.chezmoi.io/reference/commands/re-add/)
