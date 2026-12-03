param(
    [Parameter(Mandatory)][string]$Image,
    [ValidatePattern('^documind[-a-zA-Z0-9_.]*$')][string]$Name = 'documind-ai',
    [ValidateRange(1024,65535)][int]$Port = 8092,
    [string]$EnvFile
)
$ErrorActionPreference = 'Stop'
function Invoke-Docker {
    & docker @args
    if ($LASTEXITCODE -ne 0) { throw "Docker command failed: $($args[0])" }
}
$imageData = (Invoke-Docker image inspect $Image | Out-String | ConvertFrom-Json)[0]
if ($imageData.Config.Labels.'io.documind.application' -ne 'true') {
    throw 'The selected image does not belong to DocuMind.'
}
$id = Invoke-Docker container ls -aq --filter "name=^/$Name$"
$previousPort = $null
if ($id) {
    $previous = (Invoke-Docker container inspect $id | Out-String | ConvertFrom-Json)[0]
    if ($previous.Config.Labels.'io.documind.application' -ne 'true') {
        throw "Container $Name does not belong to DocuMind."
    }
    $previousPort = $previous.NetworkSettings.Ports.'5000/tcp'.HostPort
}
$listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($listener -and $previousPort -ne [string]$Port) { throw "Port $Port is already in use." }
$volume = "$Name-data"
Invoke-Docker volume create $volume | Out-Null
$flags = @()
if ($EnvFile) {
    if (-not (Test-Path -LiteralPath $EnvFile -PathType Leaf)) { throw 'Deployment environment file not found.' }
    $flags = @('--env-file', $EnvFile)
}
if ($id) { Invoke-Docker container rm -f $id | Out-Null }
Invoke-Docker run -d --pull never --name $Name --restart unless-stopped --label io.documind.application=true -p "127.0.0.1:${Port}:5000" -v "${volume}:/var/lib/documind" @flags $Image
