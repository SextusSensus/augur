$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$request = Join-Path $root 'qwen-360-request.json'
$output = Join-Path $root 'qwen-360-generation.log'
$errors = Join-Path $root 'qwen-360-generation.err.log'
$arguments = @(
    '-sS', '-N', '-X', 'POST',
    'https://hy-pano-2-controller-93743171142.asia-southeast1.run.app/api/generate',
    '-H', 'content-type: application/json',
    '--data-binary', "@$request"
)
& curl.exe @arguments 1> $output 2> $errors
