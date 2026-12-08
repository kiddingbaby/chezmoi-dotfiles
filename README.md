# chezmoi-dotfiles

一个小型 chezmoi + GitHub 集成样例库，展示模板参数、系统差异、可选文件、私有文件权限、
age 加密和跨设备同步。示例面向 Linux / WSL 与 macOS；Bash 别名需要 Bash。

仓库只包含通用配置：姓名、邮箱、SSH 身份和 age 私钥等都在初始化时由使用者在本机输入或生成，
不进入仓库。

## 示例配置

| 源文件 | 应用到 | 演示内容 |
| --- | --- | --- |
| [`home/.chezmoi.toml.tmpl`](home/.chezmoi.toml.tmpl) | `~/.config/chezmoi/chezmoi.toml` | 初始化时收集本机参数；只有选择启用时才写入 age 配置 |
| [`home/dot_gitconfig.tmpl`](home/dot_gitconfig.tmpl) | `~/.gitconfig` | 姓名、邮箱、编辑器、默认分支和别名；别名来自共享片段 |
| [`home/dot_config/git/ignore`](home/dot_config/git/ignore) | `~/.config/git/ignore` | 全局忽略规则 |
| [`home/dot_bash_aliases.tmpl`](home/dot_bash_aliases.tmpl) | `~/.bash_aliases` | 按 `linux` / `darwin` 选择 `ls` 颜色参数 |
| [`home/private_dot_ssh/private_config.tmpl`](home/private_dot_ssh/private_config.tmpl) | `~/.ssh/config` | 可选 GitHub SSH 身份；启用时限制目录和文件权限 |
| [`home/.chezmoiignore`](home/.chezmoiignore) | — | 未启用 SSH 时不生成 `.ssh` |
| [`home/.chezmoitemplates/git-aliases.tmpl`](home/.chezmoitemplates/git-aliases.tmpl) | — | 被 Git 模板引用的共享片段 |
| [`examples/credentials.toml.example`](examples/credentials.toml.example) | — | age 加密演示用的本地样例输入，真实凭据不要提交 |

`.chezmoiroot` 将源状态限定在 `home/`，README、`docs/` 和测试不会复制进用户家目录。
`dot_` 表示点文件，`.tmpl` 表示模板，`private_` 在 Unix 上移除组和其他用户的访问权限。
SSH 示例只引用本机密钥路径，不创建或携带密钥；age 私钥也只保存在本机。

## 模板、权限与密钥

- **本机参数**：`home/.chezmoi.toml.tmpl` 用 `promptStringOnce` / `promptBoolOnce` 询问
  姓名、邮箱、编辑器和可选项。答案写入本机配置，仓库中的模板只保留变量；再次初始化不会
  覆盖本机已有选择。
- **系统差异**：`.bash_aliases` 用 `.chezmoi.os` 区分 Linux 和 macOS 的 `ls` 参数。
- **共享片段**：Git 别名放在 `.chezmoitemplates/`，由 `dot_gitconfig.tmpl` 调用，避免在多个
  文件里重复。
- **可选文件**：未选择 GitHub SSH 时，`.chezmoiignore` 让 `.ssh` 不进入目标状态。
- **文件权限**：`private_` 目录生成 `700`、文件生成 `600`；`verify` 可检查内容是否一致。
- **密钥加密**：选择启用 age 后，可以用 `chezmoi add --encrypt` 把敏感文件保存为
  `encrypted_*.age`；仓库只保存密文，私钥留在本机。

模板用法见 [模板与可选文件](docs/templates.md)，密钥流程见 [age 加密](docs/encryption.md)。

## 先在临时目录试用

准备 Git 和 [chezmoi](https://www.chezmoi.io/install/)，clone 仓库后在仓库根目录运行下面的
Bash 命令。公开仓库可以直接 clone；私有仓库或推送的认证见
[GitHub 集成](docs/github.md#连接-github)。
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

example_chezmoi init --promptDefaults \
  --promptString 'Git name=Example User,Git email=you@example.com' \
  --promptBool 'Configure GitHub SSH=false,Enable age encryption=false'
example_chezmoi diff
example_chezmoi apply
example_chezmoi verify
```

`--promptString` / `--promptBool` 按初始化问题的顺序提供答案；这里只填写姓名和邮箱，其余使用
默认值（编辑器 `vi`，不启用 SSH 和 age）。想试用 SSH 或加密时，把对应的布尔值改成 `true`，
并按问题顺序在 `--promptString` 末尾追加 `GitHub SSH identity=...`、`Age identity=...`、
`Age recipient=...`。

查看 `$example_root/home` 中生成的文件（默认三个：`.gitconfig`、`.bash_aliases`、
`.config/git/ignore`）。再次执行 `example_chezmoi diff` 应没有差异。试用结束后，在同一个
shell 中清理：

```bash
rm -rf -- "$example_root"
unset -f example_chezmoi
unset example_root example_source
```

## 用作自己的 dotfiles

按 [GitHub 集成文档](docs/github.md) 创建自己的仓库、初始化和同步。应用到真实家目录前，
先用 `chezmoi diff` 检查目标文件，按现有配置合并需要保留的内容。已由其他工具管理的文件，
先确定唯一管理者。

初始化模板在 [`home/.chezmoi.toml.tmpl`](home/.chezmoi.toml.tmpl)。姓名、邮箱和编辑器写入
本机 `~/.config/chezmoi/chezmoi.toml` 的 `[data]`，仓库中的模板仍保留变量。GitHub 登录
凭据由 GitHub CLI 或 SSH agent 管理，不放入模板。Git 模板还包含 `~/.gitconfig.local`，
用于保留设备专属设置和凭据助手配置；该文件由本机维护。

`.bash_aliases` 需要由交互式 Bash 加载；已有 `.bashrc` 没有对应入口时，加入：

```bash
if [ -f "$HOME/.bash_aliases" ]; then
  . "$HOME/.bash_aliases"
fi
```

macOS 默认使用 Zsh；本示例不修改其启动文件，也不安装软件或启动后台同步服务。

## 验证

`tests/test_examples.py` 把仓库复制到临时目录，直接调用 chezmoi 完成初始化、应用、加密和
扫描，覆盖：

- 不启用密钥时的模板渲染、Git 配置可解析、重复应用无差异、本机设置不被覆盖；
- 可选 SSH 模板的身份路径、`700` / `600` 权限和 `ssh -G` 解析；
- age 加密往返、错误私钥无法解密且不改动密文、恢复后内容与权限正确；
- `.gitignore` 拦截私钥，gitleaks 能识别误放的 age 私钥。

需要 chezmoi 2.74.2 或兼容版本、Python 3.11+（`tomllib`）和 gitleaks：

```bash
python3 -m unittest discover -s tests -v
```

仓库内的 [`mise.toml`](mise.toml) 固定了验证所需工具；使用 [mise](https://mise.jdx.dev/) 时
执行 `mise run check`，会同时运行测试和 gitleaks 扫描。GitHub Actions 在推送到 `main`
和拉取请求时执行同一检查。

Linux 上已验证；macOS 尚未实机验证。`ssh -G` 只在本地展开配置，不连接 GitHub，也不证明
SSH 密钥已经登记。

## 参考

- [chezmoi 初始化与目录模型](https://www.chezmoi.io/user-guide/setup/)
- [chezmoi 日常操作](https://www.chezmoi.io/user-guide/daily-operations/)
- [chezmoi 模板](https://www.chezmoi.io/user-guide/templating/)
- [chezmoi age 加密](https://www.chezmoi.io/user-guide/encryption/age/)
- [自定义源目录](https://www.chezmoi.io/user-guide/advanced/customize-your-source-directory/)

许可：[MIT](LICENSE)。
