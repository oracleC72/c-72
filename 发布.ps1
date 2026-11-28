param(
    [string]$Message = '',
    [string]$Token = $env:GH_TOKEN,
    [switch]$Single,          # 加 -Single 就退回老的「单个 33MB index.html」方式
    [string[]]$ImgArgs = @()  # 透传给拆图脚本，例如 -ImgArgs '--portrait','520','--landscape','640','--q','74','--rebuild','--prune'
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot                       # 这个脚本所在目录 = git 仓库（线上\）
$src  = Join-Path (Split-Path $root) '本机版本'  # 版本文件在仓库隔壁的本机版本\

$latest = Get-ChildItem -LiteralPath $src -Filter 'C-72自助馆_v*.html' |
    Sort-Object { [version]($_.BaseName -replace '^C-72自助馆_v', '') } -Descending |
    Select-Object -First 1
if (-not $latest) { throw "没找到版本文件：$src\C-72自助馆_vX.Y.html" }
Write-Host "源文件：$($latest.FullName)"

if ($Single) {
    # 老办法：所有图焊进一个 index.html，约 33MB。手机首屏得下整包，Firefox 很吃力。
    python (Join-Path $root '压缩上线.py') $latest.FullName (Join-Path $root 'index.html')
    if ($LASTEXITCODE -ne 0) { throw '压缩失败：检查 python 和 Pillow 是否可用' }
    git -C $root add index.html CNAME
} else {
    # 默认：index.html 约 0.7MB，图片拆到 assets/img/，按需加载、可以单独缓存。
    # 拆图默认走增量：库里已有的图直接复用，只有新图/换过参数的图才会重写重传。
    $pyArgs = @((Join-Path $root '拆图上线.py'), $latest.FullName, $root) + $ImgArgs
    python @pyArgs
    if ($LASTEXITCODE -ne 0) { throw '拆图失败：检查 python 和 Pillow 是否可用' }
    git -C $root add -A -- index.html assets CNAME
}

# README 里的「当前版本」跟着版本号走，有变化就一起提交
git -C $root add -A -- README.md
if (-not $Message) { $Message = "发布 $($latest.BaseName)" }
$staged = git -C $root diff --cached --name-only
if (-not $staged) {
    Write-Host 'index.html / assets / README.md 没有变化，不用提交'
} else {
    git -C $root commit -m $Message | Out-Null
    Write-Host "已提交：$Message"
}

if ($Token) {
    # 这个 token 只在本次请求头里用，不落盘
    $b = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("x-access-token:$Token"))
    git -C $root -c "http.extraHeader=Authorization: Basic $b" push
} else {
    git -C $root push
}
Write-Host '已推送，约 3 分钟后线上更新：https://c72.xiaosiworks.top/'
