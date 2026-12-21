param([Parameter(Mandatory)][string]$Folder)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$words = [string[]]('zero','one','two','three','four','five','six','seven','eight','nine')
$engine = [System.Speech.Recognition.SpeechRecognitionEngine]::new([cultureinfo]'en-US')
try {
    $choices = [System.Speech.Recognition.Choices]::new($words)
    $builder = [System.Speech.Recognition.GrammarBuilder]::new()
    $builder.Culture = $engine.RecognizerInfo.Culture
    $builder.Append($choices)
    $engine.LoadGrammar([System.Speech.Recognition.Grammar]::new($builder))
    $checksums = @(
        'EEA86018CE1730BAAF7F5DD6EC88C1F727DD90203521A9115B489310A248EA05'
        'B3739400F793620875BB7849BFD8629DC6B2966ED6BDA8276AA14178A612F13A'
        '214BAC0C813B584410E3CB8CACE2673D256B3FD735810BD516B2BFD0C2298620'
        '5152A17FEB7DBA43CFABDB4284262004DA3038D5C02A6A5282E851B7AD2BB2E2'
        'E0FEBD48E7CF7CFDCA949D0D07769E0FC708FB2E8E7648691FA7E6ED7A5B1DED'
        '070AF5213084191C4DE1156125BB792C28CEA2728798043283E3DEF0DADD55B4'
        'FE7705FDFADDC378D72C479664AB8AACD53FA78A99C3D130AD74B1FF40212595'
        'BD4F5FA8DB9A8A8D14A88236DA314CD38FCE2370CC406181B2485E03437D55D3'
        '25172D71C574EE504094D4B704EFA478A253D29EE7DA562CE6EC4800FFDB6EAF'
        '6B25BBF21F65CF5A6C9713ECF05B5D34641BBCFAAC56B9D4D694F65758E12FF0'
    )
    $results = foreach ($i in 0..9) {
        $file = Join-Path $Folder "${i}_jackson_0.wav"
        if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $checksums[$i]) {
            throw "Unexpected FSDD recording: $file"
        }
        $engine.SetInputToWaveFile($file)
        $result = $engine.Recognize()
        $engine.SetInputToNull()
        [pscustomobject]@{expected=$words[$i]; heard=[string]$result.Text}
    }
    Push-Location (Split-Path $PSScriptRoot -Parent)
    try {
        $code = @'
import json, sys
from voicecore.metrics import score
rows = json.load(sys.stdin)
scores = [score(r["expected"], r["heard"]) for r in rows]
print(json.dumps(dict(
    total=len(rows),
    correct=sum(s.wer == 0 for s in scores),
    rejected=sum(not r["heard"] for r in rows),
    wer=sum(s.wer for s in scores)/len(rows),
    predictions=rows,
), indent=2))
'@
        ConvertTo-Json -InputObject $results -Compress | & .\.venv\Scripts\python.exe -B -c $code
        if ($LASTEXITCODE) { throw "VoiceCore scoring failed" }
    } finally {
        Pop-Location
    }
} finally {
    $engine.Dispose()
}
