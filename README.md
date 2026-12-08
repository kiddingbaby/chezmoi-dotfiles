# chezmoi-dotfiles

一套可以直接用的 [chezmoi](https://www.chezmoi.io/) 配置示例，包含 Git、Bash、SSH 和 age
加密。姓名、邮箱、密钥都只保存在本机，不进入仓库。

## 1. 安装 chezmoi

macOS：

```bash
brew install chezmoi
```

Linux / macOS 官方脚本：

```bash
sh -c "$(curl -fsLS get.chezmoi.io)" -- -b "$HOME/.local/bin"
```

需要确保 `~/.local/bin` 在 `PATH` 里。

已经用 [mise](https://mise.jdx.dev/) 的话，也可以：

```bash
mise use -g chezmoi@2.74.2
```

装好确认版本（需要 2.74 或更新）：

```bash
chezmoi --version
```

## 2. 初始化

```bash
chezmoi init https://github.com/kiddingbaby/chezmoi-dotfiles.git
```

第一次会问几个问题。答案保存在本机 `~/.config/chezmoi/chezmoi.toml`，仓库里不会出现实际值：

| 问题 | 怎么回答 |
| --- | --- |
| Git name | 提交用的名字 |
| Git email | 提交用的邮箱，可以用 GitHub 的 noreply 地址 |
| Git editor | Git 提交时的编辑器，例如 `nvim`，直接回车为 `vi` |
| Configure GitHub SSH | 需要生成 `~/.ssh/config` 就回答 `y`，不需要就 `n` |
| GitHub SSH identity | 私钥路径，默认 `~/.ssh/id_ed25519_github` |
| Enable age encryption | 需要加密保存敏感文件就回答 `y`，否则 `n` |
| Age identity | age 私钥路径，默认 `~/.config/chezmoi/age.key` |
| Age recipient | age 公钥，由 `chezmoi age-keygen` 打印 |

想启用加密的话，先在另一个终端生成密钥，初始化时把打印出的公钥填给 `Age recipient`：

```bash
mkdir -p ~/.config/chezmoi
chezmoi age-keygen --output ~/.config/chezmoi/age.key
chmod 600 ~/.config/chezmoi/age.key
```

初始化完成后，配置源文件在 `~/.local/share/chezmoi`。如果这台机器已经用 chezmoi 管理了
别的配置，先确认现有源目录，不要重复初始化。

## 3. 检查后应用

```bash
chezmoi diff     # 先看会改哪些文件
chezmoi apply    # 写入家目录
chezmoi verify   # 确认结果一致
```

默认会生成三个文件：

- `~/.gitconfig`
- `~/.bash_aliases`
- `~/.config/git/ignore`

初始化时选了 GitHub SSH，才会额外生成 `~/.ssh/config`（权限 `600`）。

家目录里已有同名文件时，`chezmoi apply` 会提示如何处理，先看 `chezmoi diff` 再确认。

## 4. 让 Bash 读到别名

`.bash_aliases` 不会被自动加载，需要在 `~/.bashrc` 末尾加：

```bash
if [ -f "$HOME/.bash_aliases" ]; then
  . "$HOME/.bash_aliases"
fi
```

macOS 默认用 zsh，不会读取这个文件。

## 5. 修改和同步

改本机参数（姓名、邮箱、编辑器等）：

```bash
chezmoi edit-config
```

改仓库里的配置（Git、别名、SSH）：

```bash
chezmoi edit ~/.gitconfig
chezmoi diff
chezmoi apply
```

改完提交回自己的仓库：

```bash
chezmoi cd
git add -A
git commit -m "Update gitconfig"
git push
```

另一台已经初始化过的设备拉取并应用：

```bash
chezmoi update
```

新设备不要用 `update`，重新从第 2 步 `chezmoi init` 开始。

## 6. 加密保存敏感文件（可选）

```bash
chezmoi add --encrypt ~/.config/myapp/credentials.toml
```

仓库里只会出现 `.age` 密文，私钥留在本机。生成密钥、换机、轮换见
[age 加密](docs/encryption.md)。

## 文件说明

| 仓库里的文件 | 生成到 | 作用 |
| --- | --- | --- |
| `home/dot_gitconfig.tmpl` | `~/.gitconfig` | Git 用户、编辑器、别名 |
| `home/dot_bash_aliases.tmpl` | `~/.bash_aliases` | Bash 别名，按系统选择 |
| `home/dot_config/git/ignore` | `~/.config/git/ignore` | Git 全局忽略 |
| `home/private_dot_ssh/private_config.tmpl` | `~/.ssh/config` | GitHub SSH，可选 |
| `home/.chezmoi.toml.tmpl` | `~/.config/chezmoi/chezmoi.toml` | 初始化时提问 |
| `home/.chezmoiignore` | — | 没启用 SSH 时跳过 `.ssh` |

## 用自己的仓库

在本仓库页面点 **Use this template → Create a new repository**，或：

```bash
gh repo create YOUR_ACCOUNT/dotfiles --private \
  --template kiddingbaby/chezmoi-dotfiles
```

然后对 `YOUR_ACCOUNT/dotfiles` 执行第 2 步。推送、SSH、自动同步等细节见
[GitHub 集成](docs/github.md)。

## 更多文档

- [GitHub 集成](docs/github.md)：创建仓库、推送、SSH 连接、多设备
- [模板与可选文件](docs/templates.md)：本机参数、系统差异、条件文件
- [age 加密](docs/encryption.md)：生成密钥、解密、轮换、安全边界

仓库自带测试：`mise run check`（或安装 chezmoi、gitleaks 后运行
`python3 -m unittest discover -s tests -v`）。

许可：[MIT](LICENSE)。
