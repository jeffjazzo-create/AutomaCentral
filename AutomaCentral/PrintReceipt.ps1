param([Parameter(Mandatory=$true)][string]$Job)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$j=Get-Content -LiteralPath $Job -Encoding UTF8 -Raw | ConvertFrom-Json
$d=New-Object Drawing.Printing.PrintDocument
$d.PrinterSettings.PrinterName=[string]$j.printer
if(!$d.PrinterSettings.IsValid){throw 'Impressora indisponivel para a conta do servidor.'}
$d.DocumentName=[string]$j.title
$d.PrintController=New-Object Drawing.Printing.StandardPrintController
$thermal=$j.format -eq '80'
if($thermal){
 $d.DefaultPageSettings.PaperSize=New-Object Drawing.Printing.PaperSize('Cupom 80mm',315,1100)
 $d.DefaultPageSettings.Margins=New-Object Drawing.Printing.Margins(10,10,10,10)
}else{
 $a4=$d.PrinterSettings.PaperSizes | Where-Object {$_.Kind -eq [Drawing.Printing.PaperKind]::A4} | Select-Object -First 1
 if(!$a4){throw 'Driver sem papel A4'}
 $d.DefaultPageSettings.PaperSize=$a4
 $d.DefaultPageSettings.Margins=New-Object Drawing.Printing.Margins(35,35,35,35)
}
$font=New-Object Drawing.Font('Consolas',$(if($thermal){8}else{11}))
$script:i=0
$script:logo=$null
if($j.logo -and (Test-Path -LiteralPath $j.logo)){$script:logo=[Drawing.Image]::FromFile($j.logo)}
$d.add_PrintPage({
 param($sender,$e)
 $b=$e.MarginBounds;$y=[float]$b.Top;$h=$font.GetHeight($e.Graphics)*1.3
 if($script:i -eq 0 -and $script:logo){
  $w=[Math]::Min($b.Width,180);$lh=[Math]::Min(80,$w*$script:logo.Height/$script:logo.Width)
  $e.Graphics.DrawImage($script:logo,[float]($b.Left+($b.Width-$w)/2),$y,[float]$w,[float]$lh);$y+=$lh+6
 }
 while($script:i -lt $j.lines.Count -and $y+$h -lt $b.Bottom){
  $e.Graphics.DrawString([string]$j.lines[$script:i],$font,[Drawing.Brushes]::Black,[float]$b.Left,$y)
  $y+=$h;$script:i++
 }
 $e.HasMorePages=$script:i -lt $j.lines.Count
})
try{$d.Print()}finally{if($script:logo){$script:logo.Dispose()};$font.Dispose();$d.Dispose()}
