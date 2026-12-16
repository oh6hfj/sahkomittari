# serve.ps1 - jakaa mittarisivun osoitteessa http://localhost:8099/ (Windows, ei asennuksia)
# Käyttö:  powershell -ExecutionPolicy Bypass -File serve.ps1 [-Port 8099]
param([int]$Port = 8099)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$files = @{
  "/"                     = @("index.html", "text/html; charset=utf-8")
  "/index.html"           = @("index.html", "text/html; charset=utf-8")
  "/icon.svg"             = @("icon.svg", "image/svg+xml")
  "/manifest.webmanifest" = @("manifest.webmanifest", "application/manifest+json")
}
$l = New-Object System.Net.HttpListener
$l.Prefixes.Add("http://localhost:$Port/")
$l.Start()
Write-Host "Mittari: http://localhost:$Port/   (Ctrl+C lopettaa)"
while ($l.IsListening) {
  $ctx = $l.GetContext()
  $f = $files[$ctx.Request.Url.AbsolutePath]
  if ($f) {
    $bytes = [IO.File]::ReadAllBytes((Join-Path $root $f[0]))
    $ctx.Response.ContentType = $f[1]
    $ctx.Response.OutputStream.Write($bytes, 0, $bytes.Length)
  } else { $ctx.Response.StatusCode = 404 }
  $ctx.Response.Close()
}
