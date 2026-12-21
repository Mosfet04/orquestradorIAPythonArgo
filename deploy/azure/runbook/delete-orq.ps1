<#
  Trava de custo do orquestrador: apaga o resource group do app.

  Disparado pelo webhook que o Action Group do budget chama no primeiro centavo
  (ou pelo test-cost-guard.sh). Os parâmetros vêm do webhook. Só REST com a
  identidade gerenciada da Automation Account: não depende dos módulos Az.
#>
param(
    [Parameter(Mandatory = $true)][string] $SubscriptionId,
    [Parameter(Mandatory = $true)][string] $ResourceGroupName,
    [object] $WebhookData
)

$ErrorActionPreference = 'Stop'

$identityHeaders = @{ 'X-IDENTITY-HEADER' = $env:IDENTITY_HEADER; 'Metadata' = 'True' }
$tokenUri = "$($env:IDENTITY_ENDPOINT)?resource=https://management.azure.com/"
$token = (Invoke-RestMethod -Method Get -Uri $tokenUri -Headers $identityHeaders).access_token

$uri = "https://management.azure.com/subscriptions/$SubscriptionId/resourcegroups/${ResourceGroupName}?api-version=2021-04-01"
try {
    Invoke-RestMethod -Method Delete -Uri $uri -Headers @{ Authorization = "Bearer $token" } | Out-Null
    Write-Output "Exclusão do resource group $ResourceGroupName solicitada."
}
catch {
    $status = $null
    if ($_.Exception.Response) { $status = [int]$_.Exception.Response.StatusCode }
    if ($status -eq 404) {
        Write-Output "Resource group $ResourceGroupName já não existe."
        return
    }
    Write-Error "Falha ao apagar $ResourceGroupName (HTTP $status)."
    throw
}
