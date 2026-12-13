param([string]$Path)
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
  $doc = $word.Documents.Open($Path, $false, $true)
  $pdf = [System.IO.Path]::ChangeExtension($Path, ".pdf")
  $doc.SaveAs([ref]$pdf, [ref]17)
  $doc.Close(0)
  Write-Output "OK $pdf"
} finally {
  $word.Quit()
  [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}