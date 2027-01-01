# NSS emits UTF-8 even when Windows PowerShell starts with an OEM code page.
function Initialize-NssConsole {
    if ($env:OS -eq 'Windows_NT') {
        $codePageTool = Get-Command 'chcp.com' -ErrorAction SilentlyContinue
        if ($codePageTool) {
            & $codePageTool.Source 65001 | Out-Null
        }
    }
    $utf8 = [System.Text.UTF8Encoding]::new($false)
    $script:OutputEncoding = $utf8
    [Console]::InputEncoding = $utf8
    [Console]::OutputEncoding = $utf8
}

function Get-NssLanguage {
    param([string[]]$Values)
    for ($i = 0; $i -lt $Values.Count; $i++) {
        $value = $Values[$i]
        if ($value -ceq '--') { break }
        if ($value -clike '--language=*') { return $value.Substring(11) }
        if ($value -ceq '--language') { return $Values[$i + 1] }
    }
}

# Windows PowerShell treats --language as a positional value. Separate it
# from the optional positional database, port and package directory.
function Get-NssOptions {
    param([string[]]$Values, [int]$MaxPositionals = 0)
    $language = ''
    $positionals = @()
    for ($i = 0; $i -lt $Values.Count; $i++) {
        $argument = $Values[$i]
        if ($argument -ceq '--language' -or $argument -clike '--language=*') {
            if ($language) { throw (Get-NssMessage 'Specify --language only once.' '--language nur einmal angeben.') }
            if ($argument -ceq '--language') {
                $i++
                $language = $Values[$i]
            } else {
                $language = $argument.Substring(11)
            }
            if ($language -cnotin @('german', 'english')) {
                throw 'Expected / erwartet: --language german | english.'
            }
        } elseif ($positionals.Count -lt $MaxPositionals -and !$argument.StartsWith('-')) {
            $positionals += $argument
        } else {
            throw (Get-NssMessage "Unexpected argument: $argument" "Unerwartetes Argument: $argument")
        }
    }
    return @{ Language = $language; Positionals = $positionals }
}

function Get-NssMessage {
    param([string]$English, [string]$German)
    if ($language -eq 'german') { return $German }
    return $English
}
