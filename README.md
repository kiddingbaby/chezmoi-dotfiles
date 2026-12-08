# chezmoi-dotfiles

[chezmoi](https://www.chezmoi.io/) 配置样例，提供 Git、Bash 和可选的 GitHub SSH 配置。
姓名、邮箱和密钥路径由初始化时填写，保存在本机，不写入源模板。

| 源文件 | 目标文件 |
| --- | --- |
| [home/dot_gitconfig.tmpl](home/dot_gitconfig.tmpl) | `~/.gitconfig` |
| [home/dot_bash_aliases.tmpl](home/dot_bash_aliases.tmpl) | `~/.bash_aliases` |
| [home/dot_config/git/ignore](home/dot_config/git/ignore) | `~/.config/git/ignore` |
| [home/private_dot_ssh/private_config.tmpl](home/private_dot_ssh/private_config.tmpl) | `~/.ssh/config`，可选，权限 `600` |

## 安装与初始化

安装 Git、[GitHub CLI](https://cli.github.com/) 和 [chezmoi 2.74+](https://www.chezmoi.io/install/)。
macOS 可用 `brew install git gh chezmoi`；使用 mise 时可用 `mise use -g chezmoi@2.74.2`。

先从本仓库创建自己的私有仓库，再初始化。将 `YOUR_ACCOUNT` 换成 GitHub 用户名：

```bash
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git --hostname github.com
gh repo create YOUR_ACCOUNT/dotfiles --private --template kiddingbaby/chezmoi-dotfiles
chezmoi init https://github.com/YOUR_ACCOUNT/dotfiles.git
```

按提示填写 Git 姓名、邮箱和编辑器。初始化配置可选启用 GitHub SSH 和 age 加密；
启用 age 时填写本机私钥路径（identity）与公钥（recipient）。
已有 chezmoi 源仓库时先核对 `chezmoi git -- remote -v`；`init` 不会把已有仓库切换到新 URL。

```bash
chezmoi diff
chezmoi apply
chezmoi verify
GIT_CONFIG_GLOBAL="$HOME/.gitconfig.local" gh auth setup-git --hostname github.com
```

应用前检查已有同名配置并保留需要的内容。最后一步把 GitHub 凭据助手放进模板包含的
`.gitconfig.local`，避免后续应用覆盖它；该文件只留在本机。

源仓库默认在 `~/.local/share/chezmoi`，本机参数在 `~/.config/chezmoi/chezmoi.toml`。
`.chezmoiroot` 将源状态限定在 `home/`，README 和工具配置不会写入家目录。

## Bash 与 SSH

Bash 未加载别名时，在 `~/.bashrc` 加入：

```bash
if [ -f "$HOME/.bash_aliases" ]; then
  . "$HOME/.bash_aliases"
fi
```

macOS 默认的 zsh 不读取这个文件。

SSH 选项只生成配置。每台机器需自行生成密钥并向 GitHub 添加公钥，默认私钥路径为
`~/.ssh/id_ed25519_github`；已有 SSH 配置需先合并。认证就绪后可切换仓库地址：

```bash
chezmoi git remote set-url origin git@github.com:YOUR_ACCOUNT/dotfiles.git
```

## 修改与同步

姓名、邮箱等本机参数用 `chezmoi edit-config` 修改，再执行 `diff` 和 `apply`。
再次 `init` 会重新生成本机配置，手动添加的选项需要事先保留。

修改源模板并推送：

```bash
chezmoi edit ~/.gitconfig
chezmoi diff
chezmoi apply
chezmoi git diff
chezmoi git add home/dot_gitconfig.tmpl
chezmoi git -- commit -m "Update gitconfig"
chezmoi git push
```

普通文件在目标位置修改后用 `chezmoi re-add <文件>` 收录；模板继续用 `chezmoi edit`。
新增文件用 `chezmoi add <文件>`，提交前检查源文件，避免录入明文凭据。

另一台已初始化的设备用 `chezmoi update` 拉取并应用；有本地修改时先用 `chezmoi diff`
检查。新设备从初始化开始，跳过创建仓库这一步，各自填写本机参数。

`mise run check` 与 CI 使用 Gitleaks 扫描 Git 历史中的凭据。

许可：[MIT](LICENSE)。
