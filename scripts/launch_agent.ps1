[CmdletBinding()]
param([Parameter(Mandatory)][ValidateSet('astra','claude','luna')][string]$Agent,
      [string]$WorkspaceRoot,[switch]$CheckOnly)
$ErrorActionPreference='Stop'
$main=(git worktree list --porcelain | Select-Object -First 1).Substring(9)
if(!$WorkspaceRoot){$WorkspaceRoot=Join-Path (Split-Path $main) 'Stella-Development'}
$tree=Join-Path $WorkspaceRoot ('stella-'+$Agent.ToLowerInvariant())
if(!(Test-Path -LiteralPath (Join-Path $tree '.git') -PathType Leaf)){throw "Run scripts/setup_agent_worktrees.ps1 first"}
$command=if($Agent -eq 'claude'){'claude'}else{'codex'}
$cli=(Get-Command $command -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
Push-Location $tree
$previousTokenFile=$env:STELLA_PROXY_TOKEN_FILE
try{
    $env:STELLA_PROXY_TOKEN_FILE=Join-Path $main '.runtime/stella-api-token'
    $branch=git branch --show-current
    if(!$branch){throw 'Worktree has no active branch'}
    Write-Host "$Agent | $tree | $branch"
    if($CheckOnly){ & $cli --version; if($LASTEXITCODE){throw 'CLI version check failed'}; return }
    & $cli
}finally{
    $env:STELLA_PROXY_TOKEN_FILE=$previousTokenFile
    Pop-Location
}
