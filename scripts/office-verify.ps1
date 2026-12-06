param([switch]$SkipWordAndSlides)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$deliverables = Join-Path $root 'docs/deliverables'
$preview = Join-Path $root '.cache/office'
New-Item -ItemType Directory -Force -Path $preview | Out-Null

$excel = New-Object -ComObject Excel.Application
$excel.DisplayAlerts = $false
$book = $null
try {
    $book = $excel.Workbooks.Open((Join-Path $deliverables 'evaluacion.xlsx'))
    $excel.Calculation = 2
    $excel.Iteration = $true
    $excel.MaxIterations = 100
    $excel.MaxChange = 0.001
    $matrix = $book.Worksheets.Item('Matriz')
    $summary = $book.Worksheets.Item('Resumen')
    $tco = $book.Worksheets.Item('TCO')
    $pivot = $book.Worksheets.Item('Tabla dinamica')
    if ($pivot.PivotTables().Count -eq 0) {
        $cache = $book.PivotCaches().Create(1, 'Matriz!R4C1:R98C10')
        $definition = $cache.CreatePivotTable("'Tabla dinamica'!R4C1", 'CumplimientoPorCaso')
        $definition.PivotFields('Caso').Orientation = 3
        $definition.PivotFields('Equipo').Orientation = 1
        $definition.PivotFields('Estado').Orientation = 2
        $null = $definition.AddDataField($definition.PivotFields('Código'), 'Evaluaciones', -4112)
        $definition.TableStyle2 = 'PivotStyleMedium9'
        $pivot.Range('A1').Value2 = 'Resumen por equipo y estado'
        $pivot.Range('A1').Font.Bold = $true
        $null = $pivot.Columns.Item('A:F').AutoFit()
    }
    $excel.CalculateFullRebuild()
    if ($summary.Range('H7').Text -ne 'OK' -or $summary.Range('H8').Text -ne 'OK') {
        throw 'Excel and Python counts disagree for PMESUT'
    }
    $originalCase = $summary.Range('B4').Value2
    $summary.Range('B4').Value2 = 'IETSI · EB-074'
    $excel.CalculateFullRebuild()
    if ($summary.Range('H7').Text -ne 'OK' -or $summary.Range('H8').Text -ne 'OK') {
        throw 'Excel and Python counts disagree for IETSI'
    }
    $summary.Range('B4').Value2 = $originalCase
    if ($tco.Range('B20').Text -ne 'Pendiente') { throw 'Blank costs must keep TCO pending' }
    foreach ($row in 9..14) { $tco.Range("B$row").Value2 = [double]0 }
    $tco.Range('B9').Value2 = [double]100
    $tco.Range('B12').Value2 = [double]10
    $expected = 100.0
    foreach ($year in 1..5) { $expected += 10 / [math]::Pow(1.08, $year) }
    $excel.CalculateFullRebuild()
    if ([math]::Abs($tco.Range('B20').Value2 - $expected) -gt 0.00001) { throw 'TCO parity failed' }
    $tco.Range('B9:B14').ClearContents()
    $excel.CalculateFullRebuild()
    $summary.Activate()
    $book.Save()
    "Excel validated both cases, a native PivotTable, and TCO (blank and numeric cases)."
} finally {
    if ($book) { $book.Close($false) }
    $excel.Quit()
}
if ($SkipWordAndSlides) { return }
$word = New-Object -ComObject Word.Application
$doc = $null
try {
    $word.DisplayAlerts = 0
    $doc = $word.Documents.Open((Join-Path $deliverables 'propuesta.docx'), $false, $true)
    $doc.ExportAsFixedFormat((Join-Path $preview 'word.pdf'), 17)
} finally {
    if ($doc) { $doc.Close($false) }
    $word.Quit()
}
$powerpoint = New-Object -ComObject PowerPoint.Application
$deck = $null
try {
    $deck = $powerpoint.Presentations.Open((Join-Path $deliverables 'resumen.pptx'), -1, 0, 0)
    $deck.Export($preview, 'PNG', 1280, 720)
} finally {
    if ($deck) { $deck.Close() }
    $powerpoint.Quit()
}
