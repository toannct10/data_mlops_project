#requires -Version 5.1
param([switch]$Initialize,[switch]$Build,[switch]$AI,[switch]$Monitoring,[switch]$CloudSync)
. (Join-Path $PSScriptRoot 'portable_common.ps1')
try {
    Assert-PortableDocker
    if(-not (Test-Path -LiteralPath $script:ConfigPath)) {
        $cfg=@{}
        foreach($line in Get-Content (Join-Path $PSScriptRoot '.env.example')) {
            if($line -match '^([A-Z][A-Z0-9_]*)=(.*)$') {$cfg[$matches[1]]=$matches[2]}
        }
        foreach($key in @('PORTABLE_DB_PASSWORD','PORTABLE_AI_PASSWORD','PORTABLE_GRAFANA_PASSWORD','PORTABLE_AIRFLOW_PASSWORD','FOODY_ORDERING_OPERATOR_TOKEN','FOODY_PUBLIC_ORDERING_CODE','FOODY_PUBLIC_TRACKING_KEY')) {
            $cfg[$key]=New-PortableSecret
        }
        Save-PortableConfig $cfg
        Write-Host 'Private settings generated in .env.portable; no secret is printed. Keep this file private.'
    }
    $cfg=Read-PortableConfig
    foreach($key in @('PORTABLE_DB_PASSWORD','PORTABLE_AI_PASSWORD','PORTABLE_GRAFANA_PASSWORD','PORTABLE_AIRFLOW_PASSWORD','FOODY_ORDERING_OPERATOR_TOKEN','FOODY_PUBLIC_ORDERING_CODE','FOODY_PUBLIC_TRACKING_KEY')) {
        if(-not $cfg.ContainsKey($key) -or $cfg[$key].Length -lt 16) {throw ('Missing/short private setting: '+$key)}
    }
    if($cfg['FOODY_PUBLIC_ORDERING_CODE'] -eq $cfg['FOODY_ORDERING_OPERATOR_TOKEN']) {throw 'Invitation and operator tokens must be distinct.'}
    if($CloudSync) {
        if($cfg['PORTABLE_MODE'] -ne 'cloud' -or $cfg['PORTABLE_CLOUD_WRITES'] -ne 'true') {throw 'Cloud requires explicit private PORTABLE_MODE=cloud and PORTABLE_CLOUD_WRITES=true plus isolated resources. Read README first.'}
    } elseif($cfg['PORTABLE_MODE'] -ne 'local' -or $cfg['PORTABLE_CLOUD_WRITES'] -ne 'false') {
        throw 'Use Local settings or explicitly select -CloudSync; refusing implicit cloud execution.'
    }
    $appImageReady=$false
    if($cfg['FOODY_ARTIFACT_BUCKET']) {
        # The downloader runs inside the app image, so build it before checking models.
        $probePreference=$ErrorActionPreference; $ErrorActionPreference='SilentlyContinue'
        $null=& docker image inspect foody-portable-final-app:20261128 2>$null; $probeExit=$LASTEXITCODE
        $ErrorActionPreference=$probePreference
        if($probeExit -ne 0 -or $Build) {Invoke-PortableCompose -DockerArgs @('build','rag-backend')}
        $appImageReady=$true
        $sync=@('run','--rm','--no-deps','-T')
        # Optional workstation credentials, mounted read-only into this one-off container only.
        # Leave empty on EC2 so the instance IAM role is used.
        if($cfg['FOODY_ARTIFACT_AWS_DIR']) {
            $sync+=@('-v',($cfg['FOODY_ARTIFACT_AWS_DIR']+':/aws:ro'),'-e','AWS_SHARED_CREDENTIALS_FILE=/aws/credentials','-e','AWS_CONFIG_FILE=/aws/config')
        }
        Invoke-PortableCompose -DockerArgs ($sync+@('artifacts'))
    }
    Assert-PortableModels
    Assert-PortablePorts
    $dbName=$cfg['COMPOSE_PROJECT_NAME']+'_postgres'
    $probePreference=$ErrorActionPreference; $ErrorActionPreference='SilentlyContinue'
    $null=& docker volume inspect $dbName 2>$null; $probeExit=$LASTEXITCODE
    $ErrorActionPreference=$probePreference
    if($probeExit -ne 0 -and -not $Initialize) {throw 'First install requires -Initialize. This explicitly restores ONLY the bundled sanitized seed into NEW portable volumes.'}
    $probePreference=$ErrorActionPreference; $ErrorActionPreference='SilentlyContinue'
    $null=& docker image inspect foody-portable-final-app:20261128 2>$null; $probeExit=$LASTEXITCODE
    $ErrorActionPreference=$probePreference
    if(-not $appImageReady -and ($probeExit -ne 0 -or $Build)) {Invoke-PortableCompose -DockerArgs @('build','rag-backend')}
    if($CloudSync) {
        Invoke-PortableCompose -DockerArgs @('build','airflow')
        Invoke-PortableCompose -DockerArgs @('run','--rm','--no-deps','-T','airflow','python','-m','src.portable.control','cloud-preflight')
    }
    if($Initialize) {Invoke-PortableCompose -DockerArgs @('up','-d','postgres')}
    else {Invoke-PortableCompose -DockerArgs @('start','postgres')}
    $ready=$false
    for($i=0;$i -lt 150;$i++) {
        $id=(Invoke-PortableCompose -DockerArgs @('ps','-q','postgres') -Capture).Trim()
        if($id) {$state=(& docker inspect --format '{{.State.Health.Status}}' $id); if($state -eq 'healthy') {$ready=$true;break}}
        Start-Sleep -Seconds 2
    }
    if(-not $ready) {throw 'PostgreSQL is not healthy; no migration/seed retry or reset was attempted.'}
    Invoke-PortableCompose -DockerArgs @('run','--rm','--no-deps','-T','rag-backend','python','-m','src.portable.control','bootstrap-ready')
    if($Initialize) {Invoke-PortableCompose -DockerArgs @('up','--no-build','--no-deps','data-init')}
    Invoke-PortableCompose -DockerArgs @('up','-d','--no-build','--no-deps','rag-backend','ordering-web','streamlit')
    if($AI) {Invoke-PortableCompose -DockerArgs @('up','-d','--no-deps','qwen')}
    if($Monitoring) {Invoke-PortableCompose -DockerArgs @('up','-d','--no-deps','prometheus','grafana')}
    if($CloudSync) {
        Invoke-PortableCompose -DockerArgs @('up','-d','--no-deps','--no-build','airflow')
        Invoke-PortableCompose -DockerArgs @('exec','-T','airflow','airflow','dags','unpause','foody_cloud_incremental')
    }
    Write-Host ('Ordering: http://localhost:'+ $cfg['PORTABLE_ORDERING_PORT'])
    Write-Host ('Intelligence: http://localhost:'+ $cfg['PORTABLE_BI_PORT'])
    Write-Host 'API is loopback-only. Qwen starts only with -AI. Cloud/Airflow starts only with -CloudSync. Use CHECK_FOODY.ps1.'
} catch {[Console]::Error.WriteLine($_.Exception.Message); exit 1}
