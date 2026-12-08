"""Exercise the examples through chezmoi and the real config consumers."""

import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import tomllib
import unittest


REPO = Path(__file__).resolve().parents[1]
CHEZMOI = shutil.which("chezmoi")


class ExamplesTest(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(CHEZMOI, "Install chezmoi before running these checks")
        temporary = tempfile.TemporaryDirectory(prefix="chezmoi-examples-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.source = self.root / "source"
        self.target = self.root / "target"
        self.target.mkdir()
        self.control = self.root / "control"
        self.control.mkdir()
        self.config = self.control / "chezmoi.toml"
        shutil.copytree(
            REPO, self.source,
            ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"),
        )
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
        self.command("git", "init", "--quiet", "--initial-branch=main", self.source)

    def command(self, *args, check=True):
        result = subprocess.run(
            [str(arg) for arg in args], cwd=self.source, env=self.env,
            capture_output=True, text=True, timeout=30,
        )
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def cm(self, *args, check=True):
        return self.command(
            CHEZMOI, "--no-tty", "--use-builtin-age=true",
            "--source", self.source, "--working-tree", self.source,
            "--destination", self.target, "--config", self.config,
            "--cache", self.control / "cache",
            "--persistent-state", self.control / "state.boltdb",
            *args, check=check,
        )

    def initialize(self, *, ssh=False, identity=None, recipient=None):
        strings = ["Git name=Example User", "Git email=you@example.com",
                   "Git editor=nvim", "GitHub SSH identity=~/.ssh/example key"]
        if identity is not None:
            strings += [f"Age identity={identity}", f"Age recipient={recipient}"]
        self.cm(
            "init", "--promptDefaults", "--promptString", ",".join(strings),
            "--promptBool",
            f"Configure GitHub SSH={str(ssh).lower()},"
            f"Enable age encryption={str(identity is not None).lower()}",
        )

    def apply(self, *args, check=True):
        # --force keeps the run non-interactive when a target was created or
        # removed outside chezmoi; each test asserts the resulting contents.
        return self.cm("apply", "--force", *args, check=check)

    def identity(self, name):
        path = self.root / name
        self.cm("age-keygen", "--pq=false", "--output", path)
        path.chmod(0o600)
        recipient = self.cm("age-keygen", "--convert", path).stdout.strip()
        return path, recipient

    def test_templates_without_keys_and_local_settings_survive(self):
        self.initialize()
        self.apply()
        self.cm("verify")
        files = {path.relative_to(self.target).as_posix()
                 for path in self.target.rglob("*") if path.is_file()}
        self.assertEqual(files, {".gitconfig", ".bash_aliases", ".config/git/ignore"})
        config = tomllib.loads(self.config.read_text())
        self.assertFalse(config["data"]["enableAge"])
        self.assertNotIn("encryption", config)
        self.assertEqual(
            self.command("git", "config", "--file", self.target / ".gitconfig",
                         "--get", "core.editor").stdout.strip(), "nvim",
        )
        self.assertEqual(
            self.command("git", "config", "--file", self.target / ".gitconfig",
                         "--get", "alias.st").stdout.strip(), "status --short --branch",
        )
        aliases = self.target / ".bash_aliases"
        self.command("bash", "-n", aliases)
        self.assertIn("ls -G" if platform.system() == "Darwin" else "ls --color=auto",
                      aliases.read_text())
        local = self.target / ".gitconfig.local"
        local.write_text("[credential]\n    helper = example-helper\n")
        self.cm("init")  # prompt*Once must preserve existing local choices.
        self.apply()
        self.cm("verify")
        self.assertEqual(self.cm("diff").stdout, "")
        self.assertIn("example-helper", local.read_text())
        self.assertEqual(tomllib.loads(self.config.read_text())["data"]["gitEditor"],
                         "nvim")

    def test_optional_ssh_template_uses_local_identity_and_private_permissions(self):
        self.initialize(ssh=True)
        self.apply()
        self.cm("verify")
        ssh_dir = self.target / ".ssh"
        ssh_config = ssh_dir / "config"
        self.assertEqual(ssh_dir.stat().st_mode & 0o777, 0o700)
        self.assertEqual(ssh_config.stat().st_mode & 0o777, 0o600)
        self.assertEqual([path.name for path in ssh_dir.iterdir()], ["config"])
        parsed = self.command("ssh", "-G", "-F", ssh_config, "github.com").stdout
        self.assertIn("identityfile ~/.ssh/example key\n", parsed)
        self.assertIn("identitiesonly yes\n", parsed)

    def test_age_roundtrip_rejects_wrong_identity_and_preserves_ciphertext(self):
        identity, recipient = self.identity("age.key")
        self.initialize(identity=identity, recipient=recipient)
        config = tomllib.loads(self.config.read_text())
        self.assertEqual(config["encryption"], "age")
        self.apply()
        secret = self.target / ".config/example/credentials.toml"
        secret.parent.mkdir(parents=True)
        content = (REPO / "examples/credentials.toml.example").read_text()
        secret.write_text(content)
        secret.chmod(0o600)
        self.cm("add", "--encrypt", secret)
        encrypted = Path(self.cm("source-path", secret).stdout.strip())
        self.assertIn("encrypted_", encrypted.name)
        ciphertext = encrypted.read_bytes()
        self.assertNotIn(content.encode(), ciphertext)
        secret.unlink()
        wrong_identity, _ = self.identity("wrong.key")
        original = identity.read_bytes()
        identity.write_bytes(wrong_identity.read_bytes())
        try:
            self.assertNotEqual(self.apply(secret, check=False).returncode, 0)
            self.assertFalse(secret.exists())
            self.assertEqual(encrypted.read_bytes(), ciphertext)
        finally:
            identity.write_bytes(original)
        self.apply(secret)
        self.cm("verify")
        self.assertEqual(secret.read_text(), content)
        self.assertEqual(secret.stat().st_mode & 0o777, 0o600)
        self.cm("init")
        self.cm("verify")
        self.assertEqual(tomllib.loads(self.config.read_text())["age"]["recipient"],
                         recipient)

    def test_private_keys_are_ignored_and_scanner_rejects_a_generated_identity(self):
        names = ["home/private_dot_ssh/private_id_ed25519",
                 "home/private_dot_config/chezmoi/private_age.key",
                 "home/private_dot_config/chezmoi/chezmoi.toml"]
        for name in names:
            with self.subTest(name=name):
                self.assertEqual(
                    self.command("git", "check-ignore", "--quiet", name,
                                 check=False).returncode, 0,
                )
        encrypted = "home/private_dot_config/example/encrypted_private_credentials.toml.age"
        self.assertEqual(self.command("git", "check-ignore", "--quiet", encrypted,
                                      check=False).returncode, 1)
        identity, _ = self.identity("scanner-fixture.key")
        result = self.command(
            "gitleaks", "dir", identity, "--config", REPO / ".gitleaks.toml",
            "--no-banner", "--redact", check=False,
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("leaks found", result.stderr)


if __name__ == "__main__":
    unittest.main()
