"""CLI main entry point for Desktop 2FA."""

import os
import sys

import typer
from rich import print as rprint
from rich.text import Text

from desktop_2fa import __version__
from desktop_2fa.constants import ExitCode

from . import commands, helpers
from .errors import command_errors
from .parser import OutputGroup


def is_interactive() -> bool:
    """Check if we're running in interactive mode.

    For tests, this can be overridden with DESKTOP_2FA_FORCE_INTERACTIVE=1
    environment variable. For real usage, it uses TTY detection.
    """
    if os.getenv("DESKTOP_2FA_FORCE_INTERACTIVE") == "1":
        return True
    return sys.stdin.isatty() and sys.stdout.isatty()


app = typer.Typer(
    cls=OutputGroup, help="Desktop‑2FA — secure offline TOTP authenticator"
)


@app.callback(invoke_without_command=True)
@command_errors
def main(
    ctx: typer.Context,
    version: bool = typer.Option(False, "--version", help="Show version and exit"),
    password: str = typer.Option(
        None, "--password", help="Password for vault encryption/decryption"
    ),
    password_file: str = typer.Option(
        None,
        "--password-file",
        help="File containing password for vault encryption/decryption",
    ),
    allow_weak_passwords: bool = typer.Option(
        False, "--allow-weak-passwords", help="Allow weak passwords"
    ),
    vault: str | None = typer.Option(None, "--vault", help="Path to the vault file"),
) -> None:
    """
    Global CLI callback — initializes context and handles --version and no-args case.

    Contract (from tests):
    - `desktop-2fa --version` → prints version, exit 0
    - `desktop-2fa` (no command) → prints version, exit 0
    - any command → ctx.obj must be initialized and no early exit
    """
    # ALWAYS initialize ctx.obj - regardless of command/options
    ctx.obj = {
        "password": password,
        "password_file": password_file,
        "interactive": is_interactive(),
        "allow_weak_passwords": allow_weak_passwords,
        "vault_path": "",
    }

    # If user provided --version OR no command was given,
    # behave like "print version and exit".
    # invoke_without_command=True guarantees callback is called even without a command.
    if version or ctx.invoked_subcommand is None:
        print(f"Desktop-2FA v{__version__}")
        raise typer.Exit()
    # Informational invocations remain available even when defaults are ambiguous.
    ctx.obj["vault_path"] = (
        helpers.resolve_vault_path(vault)
        if vault is not None
        else helpers.get_vault_path()
    )


@app.command("list")
def list_cmd(
    ctx: typer.Context,
    indices: bool = typer.Option(
        False, "--indices", help="Show one-based entry indices for duplicate repair"
    ),
) -> None:
    """List all TOTP entries in the vault."""
    commands.list_entries(ctx, show_indices=indices)


@app.command("add")
def add_cmd(
    ctx: typer.Context,
    name: str = typer.Argument(None, help="Unique name identifier"),
    issuer: str = typer.Argument(None, help="Issuer name or otpauth:// URL"),
    secret: str = typer.Argument(None, help="TOTP secret (Base32)"),
) -> None:
    """Add NAME ISSUER SECRET, or a single quoted otpauth:// TOTP URI.

    Args:
        ctx: Typer context object containing configuration.
        name: Unique name identifier for the entry.
        issuer: Issuer name or otpauth:// URL.
        secret: TOTP secret in Base32 format.
    """
    if name is not None and name.startswith("otpauth://"):
        if issuer is not None or secret is not None:
            helpers.print_error(
                "A single otpauth URL cannot be combined with other add arguments"
            )
            raise typer.Exit(ExitCode.VALIDATION_ERROR)
        commands.add_entry("", name, "", ctx)
        return

    # Interactive mode: prompt for missing arguments
    interactive = ctx.obj.get("interactive", False)
    if interactive and (name is None or issuer is None or secret is None):
        if name is None:
            rprint(Text("Name (unique identifier):", style="cyan"))
            name = typer.prompt("")

        if issuer is None:
            rprint(Text("Issuer:", style="cyan"))
            issuer = typer.prompt("")

        if secret is None and not issuer.startswith("otpauth://"):
            rprint(Text("Secret:", style="cyan"))
            secret = typer.prompt("", hide_input=True)

        commands.add_entry_interactive(name, issuer, secret or "", ctx)
        return

    if issuer is not None and issuer.startswith("otpauth://") and secret is None:
        secret = ""

    if name is None or issuer is None or secret is None:
        helpers.print_error("Missing arguments: NAME, ISSUER and SECRET are required")
        rprint("Usage: d2fa add NAME ISSUER SECRET")
        rprint("Example: d2fa add GitHub GitHub ABCDEFGHIJKL1234")
        raise typer.Exit(ExitCode.VALIDATION_ERROR)

    commands.add_entry(name, issuer, secret, ctx)


@app.command("code")
def code_cmd(
    ctx: typer.Context,
    name: str,
    copy: bool = typer.Option(
        False, "--copy", "-c", help="Copy code to clipboard and print"
    ),
    copy_only: bool = typer.Option(
        False, "--copy-only", help="Copy code to clipboard without printing"
    ),
    json_mode: bool = typer.Option(False, "--json", help="Output in JSON format"),
    raw: bool = typer.Option(False, "--raw", help="Output only the TOTP code"),
    quiet: bool = typer.Option(
        False, "--quiet", help="Suppress stdout and stderr; retain exit status"
    ),
) -> None:
    """Generate and display the TOTP code for an entry.

    Args:
        ctx: Typer context object containing configuration.
        name: Name of the entry to generate code for.
        copy: Whether to copy the code to clipboard and print.
        copy_only: Whether to copy the code to clipboard without printing.
        json_mode: Output in JSON format.
        raw: Output only the TOTP code.
        quiet: Suppress normal output.
    """
    commands.generate_code(
        name,
        ctx,
        copy=copy,
        copy_only=copy_only,
        json_mode=json_mode,
        raw=raw,
        quiet=quiet,
    )


@app.command("remove")
def remove_cmd(ctx: typer.Context, name: str) -> None:
    """Remove a TOTP entry from the vault.

    Args:
        ctx: Typer context object containing configuration.
        name: Name of the entry to remove.
    """
    commands.remove_entry(name, ctx)


@app.command("rename")
def rename_cmd(
    ctx: typer.Context,
    old: str,
    new: str,
    index: int | None = typer.Option(
        None, "--index", help="Select an entry using its number from list --indices"
    ),
) -> None:
    """Rename a TOTP entry in the vault.

    Args:
        ctx: Typer context object containing configuration.
        old: Current name of the entry.
        new: New name for the entry.
    """
    commands.rename_entry(old, new, ctx, index=index)


@app.command("export")
def export_cmd(
    ctx: typer.Context,
    path: str,
    force: bool = typer.Option(
        False, "--force", help="Overwrite a distinct existing file"
    ),
) -> None:
    """Export an encrypted D2FA v1 binary vault; existing files require --force.

    Args:
        ctx: Typer context object containing configuration.
        path: File path to export the vault to.
        force: Allow replacement of a distinct existing destination.
    """
    commands.export_vault(path, ctx, force=force)


@app.command("import")
def import_cmd(
    ctx: typer.Context,
    source: str,
    force: bool = typer.Option(False, "--force", help="Overwrite existing vault"),
) -> None:
    """Import an encrypted D2FA vault file.

    Args:
        ctx: Typer context object containing configuration.
        source: Path to an encrypted D2FA vault, not a foreign-provider export.
        force: Whether to overwrite existing vault.
    """
    commands.import_vault(source, force, ctx)


@app.command("backup")
def backup_cmd(ctx: typer.Context) -> None:
    """Create a backup of the vault."""
    commands.backup_vault(ctx)


@app.command("init-vault")
def init_vault_cmd(
    ctx: typer.Context,
    force: bool = typer.Option(False, "--force", help="Overwrite existing vault"),
) -> None:
    """Initialize a new encrypted vault.

    Args:
        ctx: Typer context object containing configuration.
        force: Whether to overwrite existing vault.
    """
    commands.init_vault(force, ctx)


# -----------------------------
# Vault command group
# -----------------------------
vault_app = typer.Typer(help="Vault operations")


@vault_app.command("unlock")
def unlock_cmd(ctx: typer.Context) -> None:
    """Unlock the encrypted vault."""
    commands.unlock_vault(ctx)


@vault_app.command("change-password")
def change_password_cmd(ctx: typer.Context) -> None:
    """Change the vault password."""
    commands.change_password(ctx)


# Optional: alias for init-vault inside the group
@vault_app.command("init")
def init_cmd(ctx: typer.Context, force: bool = typer.Option(False, "--force")) -> None:
    """Initialize a new encrypted vault."""
    commands.init_vault(force, ctx)


@vault_app.command("path")
@command_errors
def vault_path_cmd(ctx: typer.Context) -> None:
    """Show the path to the vault file currently in use."""
    print(repr(ctx.obj.get("vault_path") or helpers.get_vault_path()))


# Register the group
app.add_typer(vault_app, name="vault")


@app.command("ui")
@command_errors
def ui_cmd(ctx: typer.Context) -> None:
    """Run the Textual UI."""
    from desktop_2fa.ui_textual.app import run_textual

    def initial_password() -> str | None:
        # Without supplied credentials, authentication belongs to the UI.
        if ctx.obj.get("password") is None and not ctx.obj.get("password_file"):
            return None
        try:
            return helpers.get_password_for_vault(ctx)
        finally:
            ctx.obj["password"] = None
            ctx.obj["password_file"] = None

    run_textual(
        ctx.obj["vault_path"],
        initial_password(),
        allow_weak_passwords=bool(ctx.obj.get("allow_weak_passwords"))
        or os.getenv("D2FA_ALLOW_WEAK_PASSWORDS") == "1",
    )
