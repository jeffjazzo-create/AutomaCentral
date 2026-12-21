function Confirm-AgentRelease($Dir,$PublicKey,$Current) {
 $raw=[IO.File]::ReadAllBytes((Join-Path $Dir 'manifest.json'))
 $sig=[IO.File]::ReadAllBytes((Join-Path $Dir 'manifest.sig'))
 $rsa=New-Object Security.Cryptography.RSACryptoServiceProvider
 try {
  $rsa.FromXmlString([IO.File]::ReadAllText($PublicKey))
  if(!$rsa.VerifyData($raw,[Security.Cryptography.CryptoConfig]::MapNameToOID('SHA256'),$sig)){throw 'Assinatura invalida'}
 } finally {$rsa.Dispose()}
 $m=[Text.Encoding]::UTF8.GetString($raw)|ConvertFrom-Json
 if([version]$m.version -le [version]$Current){throw 'Versao antiga ou igual'}
 $f=Get-Item -LiteralPath (Join-Path $Dir 'release.exe')
 if($f.Length -ne [long]$m.size -or (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash -ne $m.sha256){throw 'Pacote divergente'}
 return $m
}
