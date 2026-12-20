#Requires -Version 5.1
<#
.SYNOPSIS
  Build a portable Zed Windows package from an official release installer.

.EXAMPLE
  .\scripts\build-portable.ps1 -Version latest -Arch x86_64
#>
[CmdletBinding()]
param(
    [string]$Version = "latest",
    [ValidateSet("x86_64", "aarch64", "all")]
    [string]$Arch = "x86_64",
    [int]$PortableBuild = -1,
    [string]$Out = "",
    [switch]$DryRun,
    [switch]$KeepWork
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    $python = Get-Command python3 -ErrorAction SilentlyContinue
}
if (-not $python) {
    throw "Python 3 is required to run scripts/build_portable.py"
}

$arguments = @(
    (Join-Path $PSScriptRoot "build_portable.py"),
    "--version", $Version,
    "--arch", $Arch
)
if ($PortableBuild -ge 0) {
    $arguments += @("--portable-build", "$PortableBuild")
}
if ($Out) {
    $arguments += @("--out", $Out)
}
if ($DryRun) {
    $arguments += "--dry-run"
}
if ($KeepWork) {
    $arguments += "--keep-work"
}

& $python.Source @arguments
exit $LASTEXITCODE
