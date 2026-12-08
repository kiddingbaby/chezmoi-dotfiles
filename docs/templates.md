# 模板与可选文件

本仓库的模板都放在 `home/` 下。chezmoi 读取源状态时渲染 `.tmpl` 文件，再把结果写入目标路径。
[`.chezmoiroot`](../.chezmoiroot) 的内容是 `home`，所以仓库根目录的 README、文档和测试不会
进入目标状态。

## 本机参数：promptStringOnce 与 promptBoolOnce

[`home/.chezmoi.toml.tmpl`](../home/.chezmoi.toml.tmpl) 是 init 模板，在 `chezmoi init` 时
运行：

```gotemplate
{{- $gitEditor := promptStringOnce . "gitEditor" "Git editor" "vi" -}}
{{- $githubSSH := promptBoolOnce . "githubSSH" "Configure GitHub SSH" false -}}
```

- 第一次初始化会提问，答案写入本机配置的 `[data]`。
- 再次执行 `chezmoi init`（例如获取模板更新后）会读取已有值，不重复提问，也不覆盖本机选择。
- `chezmoi edit-config` 可以手动修改这些值。
- 非交互环境用 `--promptDefaults` 取默认值，或用 `--promptString` / `--promptBool` 按问题
  顺序提供答案。

模板只在渲染时使用这些值，仓库里不会出现真实的姓名、邮箱或私钥路径。

## 系统差异

[`home/dot_bash_aliases.tmpl`](../home/dot_bash_aliases.tmpl) 按操作系统选择 `ls` 参数：

```gotemplate
{{ if eq .chezmoi.os "darwin" -}}
alias ls='ls -G'
{{ else if eq .chezmoi.os "linux" -}}
alias ls='ls --color=auto'
{{ end -}}
```

`.chezmoi.os` 是 chezmoi 提供的内置变量，常见值有 `linux`、`darwin`、`windows`。其他变量
（`.chezmoi.configFile`、`.chezmoi.hostname` 等）见
[官方变量参考](https://www.chezmoi.io/reference/configuration-file/variables/)。

## 共享片段

[`home/.chezmoitemplates/git-aliases.tmpl`](../home/.chezmoitemplates/git-aliases.tmpl) 保存
Git 别名，由 [`home/dot_gitconfig.tmpl`](../home/dot_gitconfig.tmpl) 引用：

```gotemplate
[alias]
{{ template "git-aliases.tmpl" . }}
```

`template` 默认用 `nil` 作为上下文，需要模板变量时必须显式传入 `.`。共享片段可以放在源状态的
任意 `.chezmoitemplates/` 目录；集中放在根目录便于维护。

## 可选文件

未启用 GitHub SSH 时不需要生成 `~/.ssh/config`：

```text title="home/.chezmoiignore"
{{ if not .githubSSH }}
.ssh
.ssh/**
{{ end }}
```

`.chezmoiignore` 本身按模板解释；其中的模式匹配目标路径，而不是源路径。`!` 前缀可以排除
忽略，所有排除优先于包含。

## 文件权限

文件名前缀 `private_` 让 chezmoi 在 Unix 上生成 `700` 目录和 `600` 文件，例如
`private_dot_ssh/` 与 `private_config.tmpl`。它只控制权限，不加密内容；需要隐藏内容时使用
[age 加密](encryption.md)。

## 检查渲染结果

改动模板后，先预览再应用：

```bash
chezmoi diff
chezmoi apply --dry-run --verbose
chezmoi cat ~/.gitconfig
```

`chezmoi cat` 使用本机参数渲染目标文件并输出，不写入磁盘。`chezmoi verify` 检查目标状态是否与模板结果一致。
[测试](../tests/test_examples.py)覆盖了默认路径以及启用 SSH、age 的情况。
