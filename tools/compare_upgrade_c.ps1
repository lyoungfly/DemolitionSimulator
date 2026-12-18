[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$saved=Join-Path (Split-Path -Parent $PSScriptRoot) 'Saved'
$before=Join-Path $saved 'Phase5'
$after=Join-Path $saved 'UpgradeC'
$left=@('01_BM_SouthPortico_Excavator','04_WH_SouthPortico_Excavator','05_FC_HallOfSupremeHarmony_Excavator')
$right=@('02_BM_Live_Excavator_1080p','04_WH_Live_Excavator_1080p','06_FC_Live_Collapse_1080p')
$titles=@('大英博物馆    /    南立面柱廊与山花','白宫    /    南门廊','故宫太和殿    /    台基与重檐连锁坍塌')
$canvas=[Drawing.Bitmap]::new(3960,3776,[Drawing.Imaging.PixelFormat]::Format24bppRgb)
$g=[Drawing.Graphics]::FromImage($canvas)
$g.Clear([Drawing.ColorTranslator]::FromHtml('#101920'))
$g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.PixelOffsetMode=[Drawing.Drawing2D.PixelOffsetMode]::Half
function Write-BoardText([string]$Label,[int]$X,[int]$Y,[int]$Size,[string]$Color,[bool]$Bold=$true) {
    $style=if($Bold){[Drawing.FontStyle]::Bold}else{[Drawing.FontStyle]::Regular}
    $font=[Drawing.Font]::new('Microsoft YaHei UI',$Size,$style,[Drawing.GraphicsUnit]::Pixel)
    $brush=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($Color))
    try {$g.DrawString($Label,$font,$brush,$X,$Y)} finally {$font.Dispose();$brush.Dispose()}
}
try {
    Write-BoardText '拆迁模拟器    /    实机画面对照' 39 19 49 '#f3f7f7'
    Write-BoardText '同一地标的两次实机破拆，视角、命中位置和坍塌时刻略有差异。左列等比放大。' 2001 35 33 '#bdcacc' $false
    Write-BoardText 'v1.0     D3D11     /     1600 × 900' 39 96 50 '#b1c2ca'
    Write-BoardText 'v2.0     DX12  +  Lumen     /     1920 × 1080' 1998 96 50 '#60ead8'
    for ($r=0;$r -lt 3;$r++) {
        $y=183+$r*1187
        Write-BoardText ('0'+($r+1)) 43 $y 39 '#ffd16d'
        Write-BoardText $titles[$r] 131 $y 39 '#f3f7f7'
        $y+=69
        $v1=[Drawing.Image]::FromFile((Join-Path $before ($left[$r]+'.png')))
        $v2=[Drawing.Image]::FromFile((Join-Path $after ($right[$r]+'.png')))
        try {
            if ($v1.Width -ne 1600 -or $v1.Height -ne 900 -or $v2.Width -ne 1920 -or $v2.Height -ne 1080) {throw 'Unexpected frame size'}
            $g.DrawImage($v1,48,$y,1920,1080)
            $g.DrawImageUnscaled($v2,1992,$y)
        } finally {$v1.Dispose();$v2.Dispose()}
    }
    $canvas.Save((Join-Path $after 'BeforeAfter_Compare.png'),[Drawing.Imaging.ImageFormat]::Png)
} finally {$g.Dispose();$canvas.Dispose()}
