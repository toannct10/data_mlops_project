#requires -Version 5.1
. (Join-Path $PSScriptRoot 'portable_common.ps1')
try {
    Assert-PortableDocker
    Invoke-PortableCompose -DockerArgs @('ps')
    $cfg=Read-PortableConfig
    foreach($entry in @(@('Ordering','PORTABLE_ORDERING_PORT','/_stcore/health'),@('Intelligence','PORTABLE_BI_PORT','/_stcore/health'),@('API','PORTABLE_API_PORT','/health'))) {
        $url='http://127.0.0.1:'+$cfg[$entry[1]]+$entry[2]
        $r=Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 15
        if($r.StatusCode -ne 200) {throw ($entry[0]+' health failed')}
        Write-Host ($entry[0]+' HTTP 200')
    }
    Invoke-PortableCompose -DockerArgs @('exec','-T','rag-backend','python','-m','src.portable.control','bootstrap-ready')
    Write-Host 'Core checks PASS. This does not assert full AI or cloud acceptance.'
} catch {[Console]::Error.WriteLine($_.Exception.Message); exit 1}
