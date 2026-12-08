# age 加密

chezmoi 可以把敏感文件加密后保存到源仓库，应用时在本机解密。本仓库使用 age，并通过
`useBuiltinAge = "true"` 使用 chezmoi 内置实现，不要求额外安装 `age` 命令。

## 生成密钥

私钥只保存在本机，不进入仓库：

```bash
mkdir -p ~/.config/chezmoi
chezmoi age-keygen --output ~/.config/chezmoi/age.key
chmod 600 ~/.config/chezmoi/age.key
```

命令会打印对应的公钥（recipient），也可以从私钥换算：

```bash
chezmoi age-keygen -y ~/.config/chezmoi/age.key
```

公钥可以公开；私钥丢失后无法解密已有密文，也没有恢复途径。

## 配置

初始化本仓库时选择 `Enable age encryption=true`，再按提示填写私钥路径和 recipient。
`chezmoi init` 生成的本机配置文件包含：

```toml
encryption = "age"
useBuiltinAge = "true"

[age]
identity = "/home/you/.config/chezmoi/age.key"
recipient = "age1..."
```

`encryption` 必须写在配置文件的其他节之前。也可以稍后手动修改：

```bash
chezmoi edit-config
```

`useBuiltinAge` 的默认值是 `auto`，只在找不到 `age` 命令时使用内置实现；显式设为 `"true"`
可以让多台设备行为一致。内置 age 不支持口令、对称加密和 SSH 密钥。

## 加密保存文件

把需要加密的目标文件加入源状态：

```bash
chezmoi add --encrypt ~/.config/example/credentials.toml
```

源状态中会出现 `encrypted_private_credentials.toml.age` 之类的密文，目标文件的内容和权限
不受影响。仓库里的 [`examples/credentials.toml.example`](../examples/credentials.toml.example)
只是演示输入，复制到目标位置后自行替换内容：

```bash
mkdir -p ~/.config/example
cp examples/credentials.toml.example ~/.config/example/credentials.toml
chezmoi add --encrypt ~/.config/example/credentials.toml
chezmoi git diff -- home
chezmoi git -- add home/dot_config/example/encrypted_private_credentials.toml.age
chezmoi git -- commit -m "Add encrypted example credentials"
```

`chezmoi source-path <目标文件>` 查看密文位置，`chezmoi cat <目标文件>` 在本机解密查看内容。
密文可以提交，明文和私钥不能。

## 新设备

1. 把私钥放到新设备的同一路径，或用 `chezmoi edit-config` 指向本机路径。
2. `chezmoi init <仓库>` 时填写同一 recipient。
3. `chezmoi diff` 确认变化后执行 `chezmoi apply`。

recipient 是公钥，可以由模板或使用者填写；identity 是私钥路径，只属于本机。

## 轮换或重新加密

修改 recipient（例如更换密钥）后，已有密文仍用旧 recipient 加密，需要重新加密。先用
`chezmoi managed --include encrypted --path-style absolute` 列出已加密文件，再对每个文件执行：

```bash
chezmoi forget ~/.config/example/credentials.toml
chezmoi add --encrypt ~/.config/example/credentials.toml
```

轮换前确认新私钥可用，并保留旧密钥，直到所有设备都完成更新。批量处理可以参考
[官方常见问题](https://www.chezmoi.io/user-guide/frequently-asked-questions/encryption/)。

## 安全边界

- [`.gitignore`](../.gitignore) 拦截常见私钥文件名（`age.txt`、`key.txt`、`id_ed25519*` 等），
  [`.gitleaks.toml`](../.gitleaks.toml) 在本地检查和 CI 中扫描 `AGE-SECRET-KEY-` 前缀。
- age 密文仍会进入 Git 历史；删除文件后旧提交里仍有密文。私钥泄露时按轮换处理。
- 内置 age 不支持 passphrase；需要口令保护时改用外部 `age` 或 `rage`，并在 `[age]` 中配置
  `command` 和 `args`。
