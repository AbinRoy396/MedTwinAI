#requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('SelfTest','Preflight','Integrity','Eligibility','Quality','Freeze','Evaluate','Aggregate')]
    [string]$Stage,
    [string]$Python='python.exe',
    [string]$DatasetRoot,
    [string]$PrivateOutput,
    [string]$ModelIds='16,25,cnn',
    [string]$Protocol,
    [string]$EligibilityEvidence,
    [switch]$OpenReviewedOutcomes
)
$ErrorActionPreference='Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $params=@('-B','-m','scripts.v34_offline',$Stage)
    if ($Stage -ne 'SelfTest') {
        if (!$DatasetRoot -or !$PrivateOutput -or !$Protocol -or !$EligibilityEvidence) {throw 'Required path missing'}
        $params+=@($DatasetRoot,$PrivateOutput,$ModelIds,$Protocol,$EligibilityEvidence)
    }
    if ($OpenReviewedOutcomes) {$params+='--open-reviewed-outcomes'}
    & $Python @params
    $result=$LASTEXITCODE
} finally { Pop-Location }
exit $result
