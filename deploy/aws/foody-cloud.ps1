#requires -Version 5.1
<#
Manage the Foody EC2 demo from Windows.

  .\deploy\aws\foody-cloud.ps1 create       # once: network, IAM role, instance, Elastic IP (billable)
  .\deploy\aws\foody-cloud.ps1 deploy       # install or update the host (safe to repeat)
  .\deploy\aws\foody-cloud.ps1 start        # before testing or a demo
  .\deploy\aws\foody-cloud.ps1 stop         # afterwards: stops the instance charge
  .\deploy\aws\foody-cloud.ps1 status
  .\deploy\aws\foody-cloud.ps1 credentials  # prints web password and operator token
  .\deploy\aws\foody-cloud.ps1 argocd       # Argo CD UI through an SSH tunnel
  .\deploy\aws\foody-cloud.ps1 monitoring   # Grafana and Prometheus through an SSH tunnel
  .\deploy\aws\foody-cloud.ps1 database     # read-only PostgreSQL through an SSH tunnel, to check answers
  .\deploy\aws\foody-cloud.ps1 sync -Bucket <name> -SnowflakeAccount <org-account>   # enable Snowflake sync
  .\deploy\aws\foody-cloud.ps1 ssh
#>
param([Parameter(Mandatory)][ValidateSet('create','deploy','start','stop','status','credentials','argocd','monitoring','database','sync','ssh')][string]$Action,
      [string]$Bucket,
      [string]$SnowflakeAccount)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Region = 'ap-southeast-1'
$Name = 'foody-mlops'
$InstanceType = 't3.xlarge'
$DiskGb = 100
$KeyPath = Join-Path $HOME ".ssh\$Name.pem"
$KnownHosts = Join-Path $HOME ".ssh\$Name.known_hosts"

function Invoke-Aws {
    $previous = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    try { $output = & aws @args --region $Region --output json 2>&1; $code = $LASTEXITCODE }
    finally { $ErrorActionPreference = $previous }
    if ($code -ne 0) { throw "aws $($args[0]) $($args[1]) failed: $($output -join ' ')" }
    if ($output) { return (($output -join "`n") | ConvertFrom-Json) }
}
function Get-NameFilter { "Name=tag:Name,Values=$Name" }
function Find-Instance {
    $r = Invoke-Aws ec2 describe-instances --filters (Get-NameFilter) 'Name=instance-state-name,Values=pending,running,stopping,stopped'
    $found = @($r.Reservations | ForEach-Object { $_.Instances })
    if ($found.Count -gt 1) { throw "More than one instance is named $Name" }
    if ($found.Count) { return $found[0] }
}
function Get-Instance { $i = Find-Instance; if (-not $i) { throw 'No instance yet. Run: foody-cloud.ps1 create' }; $i }
function Find-Address { @((Invoke-Aws ec2 describe-addresses --filters (Get-NameFilter)).Addresses) | Select-Object -First 1 }
function Get-Tags([string]$Type) { "ResourceType=$Type,Tags=[{Key=Name,Value=$Name},{Key=Project,Value=foody}]" }

function Update-SshRule {
    # SSH is open only to the address this computer uses right now.
    $mine = (Invoke-RestMethod -Uri 'https://checkip.amazonaws.com' -TimeoutSec 20).Trim() + '/32'
    $group = @((Invoke-Aws ec2 describe-security-groups --filters (Get-NameFilter)).SecurityGroups)[0]
    $current = @($group.IpPermissions | Where-Object { $_.IpProtocol -eq 'tcp' -and $_.FromPort -eq 22 } | ForEach-Object { $_.IpRanges } | ForEach-Object { $_.CidrIp })
    foreach ($cidr in $current) { if ($cidr -ne $mine) { $null = Invoke-Aws ec2 revoke-security-group-ingress --group-id $group.GroupId --protocol tcp --port 22 --cidr $cidr } }
    if ($current -notcontains $mine) { $null = Invoke-Aws ec2 authorize-security-group-ingress --group-id $group.GroupId --protocol tcp --port 22 --cidr $mine }
}
function Get-SshArgs {
    $address = Find-Address
    @('-i', $KeyPath, '-o', 'StrictHostKeyChecking=accept-new', '-o', "UserKnownHostsFile=$KnownHosts", '-o', 'ConnectTimeout=10', "ubuntu@$($address.PublicIp)")
}
function Invoke-Remote([string]$Command) {
    $sshArgs = Get-SshArgs
    & ssh @sshArgs $Command
    if ($LASTEXITCODE -ne 0) { throw "Remote command failed (exit $LASTEXITCODE)" }
}
function Wait-Ssh {
    $sshArgs = Get-SshArgs
    for ($i = 0; $i -lt 40; $i++) {
        $previous = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
        $null = & ssh @sshArgs 'true' 2>&1; $code = $LASTEXITCODE
        $ErrorActionPreference = $previous
        if ($code -eq 0) { return }
        Start-Sleep -Seconds 6
    }
    throw 'SSH did not become available'
}
function Wait-Web {
    # 401 means the proxy answers over valid HTTPS and is asking for the password.
    $dashed = (Find-Address).PublicIp.Replace('.', '-')
    foreach ($site in 'order', 'bi') {
        $code = ''
        for ($i = 0; $i -lt 60 -and $code -ne '401'; $i++) {
            $code = & curl.exe -s -m 10 -o NUL -w '%{http_code}' "https://$site.$dashed.sslip.io/"
            if ($code -ne '401') { Start-Sleep -Seconds 5 }
        }
        if ($code -ne '401') { throw "https://$site.$dashed.sslip.io is not answering yet; run status in a few minutes" }
    }
}
function Show-Urls {
    $address = Find-Address
    if ($address) {
        $dashed = $address.PublicIp.Replace('.', '-')
        Write-Host "Ordering:     https://order.$dashed.sslip.io"
        Write-Host "Intelligence: https://bi.$dashed.sslip.io"
    }
}

function Enable-Sync {
    if (-not $Bucket -or -not $SnowflakeAccount) { throw 'sync needs -Bucket and -SnowflakeAccount' }
    if ($SnowflakeAccount -notmatch '^[A-Za-z0-9_-]+$' -or $Bucket -notmatch '^[a-z0-9.-]+$') { throw 'Unexpected characters in bucket or account' }
    $localKey = Join-Path $HOME '.snowflake\foody_portable.p8'
    if (-not (Test-Path -LiteralPath $localKey)) { throw "Snowflake key not found: $localKey (run deploy/snowflake/prepare-setup.sh)" }
    $instance = Get-Instance; Update-SshRule; Wait-Ssh
    $policy = New-TemporaryFile
    try {
        $template = Join-Path $PSScriptRoot '../../devops/aws/sync-events-policy.json'
        [IO.File]::WriteAllText($policy, (Get-Content -LiteralPath $template -Raw).Replace('REPLACE_BUCKET', $Bucket))
        $null = Invoke-Aws iam put-role-policy --role-name $Name --policy-name sync-events --policy-document "file://$($policy.FullName)"
    } finally { Remove-Item -LiteralPath $policy.FullName }
    # Three network hops: host, kind node, pod. NetworkPolicy limits this to Airflow.
    $null = Invoke-Aws ec2 modify-instance-metadata-options --instance-id $instance.InstanceId --http-put-response-hop-limit 3 --http-tokens required
    $address = (Find-Address).PublicIp
    & scp -q -i $KeyPath -o "UserKnownHostsFile=$KnownHosts" $localKey "ubuntu@${address}:/tmp/foody-snowflake.p8"
    if ($LASTEXITCODE -ne 0) { throw 'Could not copy the key to the instance' }
    Invoke-Remote "sudo FOODY_S3_BUCKET=$Bucket SNOWFLAKE_ACCOUNT=$SnowflakeAccount bash /opt/foody/repo/deploy/host/enable-sync.sh /tmp/foody-snowflake.p8"
}

function New-Infrastructure {
    if (-not $Bucket) { throw 'create needs -Bucket <artifact bucket name>' }
    $vpc = @((Invoke-Aws ec2 describe-vpcs --filters (Get-NameFilter)).Vpcs) | Select-Object -First 1
    if (-not $vpc) {
        $vpc = (Invoke-Aws ec2 create-vpc --cidr-block 10.70.0.0/16 --tag-specifications (Get-Tags 'vpc')).Vpc
        $null = Invoke-Aws ec2 modify-vpc-attribute --vpc-id $vpc.VpcId --enable-dns-hostnames
        $gateway = (Invoke-Aws ec2 create-internet-gateway --tag-specifications (Get-Tags 'internet-gateway')).InternetGateway
        $null = Invoke-Aws ec2 attach-internet-gateway --internet-gateway-id $gateway.InternetGatewayId --vpc-id $vpc.VpcId
        $subnet = (Invoke-Aws ec2 create-subnet --vpc-id $vpc.VpcId --cidr-block 10.70.1.0/24 --availability-zone "${Region}a" --tag-specifications (Get-Tags 'subnet')).Subnet
        $table = (Invoke-Aws ec2 create-route-table --vpc-id $vpc.VpcId --tag-specifications (Get-Tags 'route-table')).RouteTable
        $null = Invoke-Aws ec2 create-route --route-table-id $table.RouteTableId --destination-cidr-block 0.0.0.0/0 --gateway-id $gateway.InternetGatewayId
        $null = Invoke-Aws ec2 associate-route-table --route-table-id $table.RouteTableId --subnet-id $subnet.SubnetId
        Write-Host "Network created: $($vpc.VpcId)"
    }
    $subnetId = @((Invoke-Aws ec2 describe-subnets --filters (Get-NameFilter)).Subnets)[0].SubnetId

    $group = @((Invoke-Aws ec2 describe-security-groups --filters (Get-NameFilter)).SecurityGroups) | Select-Object -First 1
    if (-not $group) {
        $groupId = (Invoke-Aws ec2 create-security-group --group-name $Name --description 'Foody demo: web public, SSH from operator only' --vpc-id $vpc.VpcId --tag-specifications (Get-Tags 'security-group')).GroupId
        foreach ($port in 80, 443) { $null = Invoke-Aws ec2 authorize-security-group-ingress --group-id $groupId --protocol tcp --port $port --cidr 0.0.0.0/0 }
        Write-Host "Security group created: $groupId"
    } else { $groupId = $group.GroupId }
    Update-SshRule

    $previous = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    $null = & aws iam get-instance-profile --instance-profile-name $Name 2>&1; $profileMissing = $LASTEXITCODE -ne 0
    $ErrorActionPreference = $previous
    if ($profileMissing) {
        $trust = New-TemporaryFile; $policy = New-TemporaryFile
        try {
            [IO.File]::WriteAllText($trust, '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]}')
            $template = Join-Path $PSScriptRoot '../../devops/aws/artifacts-read-policy.json'
            [IO.File]::WriteAllText($policy, (Get-Content -LiteralPath $template -Raw).Replace('REPLACE_BUCKET', $Bucket))
            $null = Invoke-Aws iam create-role --role-name $Name --assume-role-policy-document "file://$($trust.FullName)" --tags 'Key=Project,Value=foody'
            $null = Invoke-Aws iam put-role-policy --role-name $Name --policy-name read-artifacts --policy-document "file://$($policy.FullName)"
            $null = Invoke-Aws iam create-instance-profile --instance-profile-name $Name
            $null = Invoke-Aws iam add-role-to-instance-profile --instance-profile-name $Name --role-name $Name
            Write-Host 'IAM role created (read-only access to the artifact prefix)'
            Start-Sleep -Seconds 15   # IAM propagation
        } finally { Remove-Item -LiteralPath $trust.FullName, $policy.FullName }
    }

    if (-not (@((Invoke-Aws ec2 describe-key-pairs --filters "Name=key-name,Values=$Name").KeyPairs).Count)) {
        if (Test-Path -LiteralPath $KeyPath) { throw "$KeyPath exists but AWS has no key pair named $Name; move the file first" }
        $null = New-Item -ItemType Directory -Force -Path (Split-Path $KeyPath)
        $key = Invoke-Aws ec2 create-key-pair --key-name $Name --key-type ed25519 --tag-specifications (Get-Tags 'key-pair')
        [IO.File]::WriteAllText($KeyPath, $key.KeyMaterial.Replace("`r`n", "`n").TrimEnd() + "`n")
        $null = & icacls $KeyPath /inheritance:r /grant:r "$($env:USERNAME):(R)"
        Write-Host "Private key saved to $KeyPath (keep it; AWS cannot show it again)"
    }

    $instance = Find-Instance
    if (-not $instance) {
        $ami = (Invoke-Aws ssm get-parameter --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id).Parameter.Value
        $disk = New-TemporaryFile
        try {
            [IO.File]::WriteAllText($disk, "[{""DeviceName"":""/dev/sda1"",""Ebs"":{""VolumeSize"":$DiskGb,""VolumeType"":""gp3"",""Encrypted"":true,""DeleteOnTermination"":true}}]")
            # Hop limit 1: Kubernetes pods cannot reach the instance credentials.
            $instance = (Invoke-Aws ec2 run-instances --image-id $ami --instance-type $InstanceType --key-name $Name --subnet-id $subnetId --security-group-ids $groupId --iam-instance-profile "Name=$Name" --associate-public-ip-address --metadata-options 'HttpTokens=required,HttpPutResponseHopLimit=1,HttpEndpoint=enabled' --block-device-mappings "file://$($disk.FullName)" --credit-specification 'CpuCredits=unlimited' --disable-api-termination --tag-specifications (Get-Tags 'instance') (Get-Tags 'volume')).Instances[0]
        } finally { Remove-Item -LiteralPath $disk.FullName }
        Write-Host "Instance launched: $($instance.InstanceId)"
        $null = Invoke-Aws ec2 wait instance-running --instance-ids $instance.InstanceId
    }
    $address = Find-Address
    if (-not $address) {
        $null = Invoke-Aws ec2 allocate-address --domain vpc --tag-specifications (Get-Tags 'elastic-ip')
        $address = Find-Address
    }
    $null = Invoke-Aws ec2 associate-address --instance-id $instance.InstanceId --allocation-id $address.AllocationId
    Write-Host "Elastic IP: $($address.PublicIp)"
    Show-Urls
}

try {
    switch ($Action) {
        'create' { New-Infrastructure }
        'deploy' {
            if (-not $Bucket) { throw 'deploy needs -Bucket <artifact bucket name>' }
            $null = Get-Instance; Update-SshRule; Wait-Ssh
            $ip = (Find-Address).PublicIp
            Invoke-Remote "curl -fsSL https://raw.githubusercontent.com/toannct10/data_mlops_project/main/deploy/host/bootstrap.sh -o /tmp/foody-bootstrap.sh && sudo FOODY_ARTIFACT_BUCKET=$Bucket FOODY_PUBLIC_IP=$ip bash /tmp/foody-bootstrap.sh"
        }
        'start' {
            $i = Get-Instance
            if ($i.State.Name -eq 'stopping') { $null = Invoke-Aws ec2 wait instance-stopped --instance-ids $i.InstanceId }
            $null = Invoke-Aws ec2 start-instances --instance-ids $i.InstanceId
            $null = Invoke-Aws ec2 wait instance-running --instance-ids $i.InstanceId
            Update-SshRule; Wait-Ssh
            Write-Host 'Instance is running. Waiting for the application (usually a few minutes)...'
            # Ask each service directly: right after boot Kubernetes still reports the old status.
            Invoke-Remote "sudo bash -c 'export KUBECONFIG=/root/.kube/config; for i in `$(seq 1 120); do ok=1; for t in rag-backend:8000/proxy/health streamlit:8501/proxy/_stcore/health ordering-web:8502/proxy/_stcore/health qwen:8193/proxy/health; do kubectl get --raw /api/v1/namespaces/foody/services/`$t --request-timeout=10s >/dev/null 2>&1 || ok=0; done; [ `$ok = 1 ] && exit 0; sleep 5; done; exit 1'"
            Wait-Web
            Write-Host 'Application is ready.'; Show-Urls
        }
        'stop' {
            $i = Get-Instance
            $null = Invoke-Aws ec2 stop-instances --instance-ids $i.InstanceId
            $null = Invoke-Aws ec2 wait instance-stopped --instance-ids $i.InstanceId
            Write-Host 'Instance stopped: no compute charge. The disk and Elastic IP are still billed.'
        }
        'status' {
            $i = Get-Instance
            Write-Host "Instance $($i.InstanceId) $($i.InstanceType): $($i.State.Name)"
            Show-Urls
            if ($i.State.Name -eq 'running') { Update-SshRule; Invoke-Remote 'sudo kubectl --kubeconfig /root/.kube/config get pods -n foody; sudo kubectl --kubeconfig /root/.kube/config -n argocd get application foody' }
        }
        'credentials' {
            $null = Get-Instance; Update-SshRule
            Show-Urls
            Invoke-Remote "sudo grep -E '^(WEB_USER|WEB_PASSWORD|OPERATOR_TOKEN)=' /opt/foody/secrets.env"
        }
        'argocd' {
            $null = Get-Instance; Update-SshRule
            Write-Host 'Argo CD admin password:'
            Invoke-Remote "sudo kubectl --kubeconfig /root/.kube/config -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d; echo"
            Write-Host 'Open https://localhost:8443 (user admin). Press Ctrl+C to close the tunnel.'
            $sshArgs = Get-SshArgs
            & ssh -L 8443:127.0.0.1:8443 @sshArgs 'sudo kubectl --kubeconfig /root/.kube/config -n argocd port-forward svc/argocd-server 8443:443'
        }
        'monitoring' {
            $null = Get-Instance; Update-SshRule
            Write-Host 'Grafana admin password:'
            Invoke-Remote "sudo grep '^GRAFANA_PASSWORD=' /opt/foody/secrets.env | cut -d= -f2"
            Write-Host 'Grafana:    http://localhost:3300 (user admin)'
            Write-Host 'Prometheus: http://localhost:9390/alerts'
            Write-Host 'Press Ctrl+C to close the tunnel.'
            $sshArgs = Get-SshArgs
            & ssh -t -L 3300:127.0.0.1:3300 -L 9390:127.0.0.1:9390 @sshArgs "sudo bash -c 'export KUBECONFIG=/root/.kube/config; kubectl -n foody port-forward svc/prometheus 9390:9090 & kubectl -n foody port-forward svc/grafana 3300:3000; kill %1'"
        }
        'database' {
            $null = Get-Instance; Update-SshRule
            Write-Host 'Password of the read-only user foody_ai_readonly:'
            Invoke-Remote "sudo grep '^AI_PASSWORD=' /opt/foody/secrets.env | cut -d= -f2"
            Write-Host 'PostgreSQL: host localhost, port 5434, database foody, user foody_ai_readonly'
            Write-Host 'Keep this window open. Press Ctrl+C to close the tunnel.'
            $sshArgs = Get-SshArgs
            # A forwarder from a dropped session can outlive it and keep the server's port busy.
            & ssh -t -L 5434:127.0.0.1:5434 @sshArgs 'sudo fuser -s -k 5434/tcp; sleep 1; sudo kubectl --kubeconfig /root/.kube/config -n foody port-forward svc/postgres 5434:5432'
        }
        'sync' { Enable-Sync }
        'ssh' { $null = Get-Instance; Update-SshRule; $sshArgs = Get-SshArgs; & ssh @sshArgs }
    }
} catch { [Console]::Error.WriteLine($_.Exception.Message); exit 1 }
