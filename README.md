# chezmoi-dotfiles

一个小型 chezmoi + GitHub 集成样例库，展示模板参数、文件命名、私有文件权限和跨设备同步。
示例面向 Linux / WSL 与 macOS；Bash 别名需要 Bash。仓库只包含通用配置，姓名和邮箱在
初始化时输入，保存在使用者本机。

## 示例配置

| 源文件 | 应用到 | 演示内容 |
| --- | --- | --- |
| [`home/dot_gitconfig.tmpl`](home/dot_gitconfig.tmpl) | `~/.gitconfig` | 本机姓名、邮箱变量，默认分支和 Git 别名 |
| [`home/dot_config/git/ignore`](home/dot_config/git/ignore) | `~/.config/git/ignore` | 全局忽略规则 |
| [`home/dot_bash_aliases`](home/dot_bash_aliases) | `~/.bash_aliases` | 少量 Bash 别名 |
| [`home/private_dot_ssh/private_config`](home/private_dot_ssh/private_config) | `~/.ssh/config` | GitHub SSH 主机配置及目录、文件权限 |

`.chezmoiroot` 将源状态限定在 `home/`，README 和 `docs/` 不会复制进用户家目录。
`dot_` 表示点文件，`.tmpl` 表示模板，`private_` 在 Unix 上移除组和其他用户的访问权限。
SSH 示例只引用 `~/.ssh/id_ed25519_github`，不创建或携带密钥。

## 先在临时目录试用

准备 Git 和 [chezmoi](https://www.chezmoi.io/install/)，clone 仓库后在仓库根目录运行下面的
Bash 命令。私有仓库的认证见 [GitHub 集成](docs/github.md#连接-github)。
这段示例把目标文件、配置、缓存和状态放进同一个临时目录。

```bash
example_source="$PWD"
example_root=$(mktemp -d)
mkdir -p "$example_root/home"

example_chezmoi() {
  chezmoi --source "$example_source" \
    --destination "$example_root/home" \
    --config "$example_root/chezmoi.toml" \
    --cache "$example_root/cache" \
    --persistent-state "$example_root/state.boltdb" "$@"
}

example_chezmoi init \
  --promptString 'Git name=Example User,Git email=you@example.com'
example_chezmoi diff
example_chezmoi apply
example_chezmoi verify
```

查看 `$example_root/home` 中生成的四个文件。再次执行 `example_chezmoi diff` 应没有差异。
试用结束后，在同一个 shell 清理本次目录：

```bash
rm -rf -- "$example_root"
unset -f example_chezmoi
unset example_root example_source
```

## 用作自己的 dotfiles

按 [GitHub 集成文档](docs/github.md) 创建自己的仓库、初始化和同步。应用到真实家目录前，
先用 `chezmoi diff` 检查四个目标文件，按现有配置合并需要保留的内容。已由其他工具管理的
文件，先确定唯一管理者。

初始化模板在 [`home/.chezmoi.toml.tmpl`](home/.chezmoi.toml.tmpl)。姓名和邮箱写入本机
`~/.config/chezmoi/chezmoi.toml` 的 `[data]`，仓库中的 Git 模板仍保留变量。
GitHub 登录凭据由 GitHub CLI 或 SSH agent 管理，不放入模板。
Git 模板还包含 `~/.gitconfig.local`，用于保留设备专属设置和凭据助手配置；该文件由本机维护。

`.bash_aliases` 需要由交互式 Bash 加载；已有 `.bashrc` 没有对应入口时，加入：

```bash
if [ -f "$HOME/.bash_aliases" ]; then
  . "$HOME/.bash_aliases"
fi
```

macOS 默认使用 Zsh；本示例不修改其启动文件，也不安装软件或启动后台同步服务。

## 验证

上述临时目录流程使用 chezmoi 2.74.2 在 Linux 上验证。`verify` 检查文件内容与目标状态是否
一致；SSH 配置可用 `ssh -G -F "$example_root/home/.ssh/config" github.com` 做本地解析检查。
该检查不会连接 GitHub，也不证明 SSH 密钥已经配置。macOS 尚未实机验证。

## 参考

- [chezmoi 初始化与目录模型](https://www.chezmoi.io/user-guide/setup/)
- [chezmoi 日常操作](https://www.chezmoi.io/user-guide/daily-operations/)
- [自定义源目录](https://www.chezmoi.io/user-guide/advanced/customize-your-source-directory/)

许可：[MIT](LICENSE)。
