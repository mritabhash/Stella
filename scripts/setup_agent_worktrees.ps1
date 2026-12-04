[CmdletBinding()]
param([string]$WorkspaceRoot, [switch]$SkipNpm)
$ErrorActionPreference='Stop'
$main=(git worktree list --porcelain | Select-Object -First 1).Substring(9)
if(!$WorkspaceRoot){$WorkspaceRoot=Join-Path (Split-Path $main) 'Stella-Development'}
function Link-SharedDirectory($source,$target){
    if(!(Test-Path -LiteralPath $source)){return}
    if(Test-Path -LiteralPath $target){return}
    New-Item -ItemType Directory -Path (Split-Path $target) -Force | Out-Null
    New-Item -ItemType Junction -Path $target -Target $source | Out-Null
}
function Copy-Missing($source,$target){
    if(!(Test-Path -LiteralPath $source)){return}
    foreach($file in Get-ChildItem -LiteralPath $source -File -Recurse){
        $dest=Join-Path $target ($file.FullName.Substring($source.Length+1))
        if(!(Test-Path -LiteralPath $dest)){
            New-Item -ItemType Directory -Path (Split-Path $dest) -Force | Out-Null
            Copy-Item -LiteralPath $file.FullName -Destination $dest
        }
    }
}
foreach($agent in 'astra','claude','luna'){
    $tree=Join-Path $WorkspaceRoot "stella-$agent"
    $branch="codex/$agent-active"
    if(!(Test-Path -LiteralPath $tree)){
        git -C $main show-ref --verify --quiet "refs/heads/$branch"
        if($LASTEXITCODE -eq 0){git -C $main worktree add $tree $branch}
        else{git -C $main worktree add -b $branch $tree main}
        if($LASTEXITCODE){throw "Could not create worktree $tree"}
    }
    $common=git -C $tree rev-parse --path-format=absolute --git-common-dir
    $expected=git -C $main rev-parse --path-format=absolute --git-common-dir
    if(!$common -or $common -ne $expected -or !(Test-Path -LiteralPath (Join-Path $tree '.git') -PathType Leaf)){throw "Unexpected directory at $tree"}
    foreach($dir in '.venv','.ai-venv','models','ai/third_party/palm-line-reader/models'){
        Link-SharedDirectory (Join-Path $main $dir) (Join-Path $tree $dir)
    }
    Copy-Missing (Join-Path $main 'public') (Join-Path $tree 'public')
    Copy-Missing (Join-Path $main 'ai/third_party/palm-line-reader/web') (Join-Path $tree 'ai/third_party/palm-line-reader/web')
    $run=Join-Path $tree '.runtime'
    New-Item -ItemType Directory -Path $run -Force | Out-Null
    # Local API tests own their token and database. Preview proxies use the
    # canonical token through STELLA_PROXY_TOKEN_FILE in the launcher.
    if(!$SkipNpm -and !(Test-Path -LiteralPath (Join-Path $tree 'node_modules/vite/bin/vite.js'))){
        Push-Location $tree
        try {npm.cmd ci --no-audit --no-fund; if($LASTEXITCODE){throw 'npm ci failed'}}
        finally {Pop-Location}
    }
    Write-Output "$agent  $tree"
}
