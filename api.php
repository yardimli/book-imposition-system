<?php
// Public same-origin gateway. Python enforces password/session/CSRF on protected routes.
ini_set('display_errors', '0');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
header('X-Frame-Options: DENY');
function fail_json($status, $message) {
    http_response_code($status); header('Content-Type: application/json');
    echo json_encode(['detail' => $message]); exit;
}
$path = $_GET['path'] ?? '/api/health';
if (!is_string($path) || !preg_match('~^/api/[a-zA-Z0-9/_-]+$~D', $path)) fail_json(400, 'Invalid API path.');
$method = $_SERVER['REQUEST_METHOD'];
if (!in_array($method, ['GET','HEAD','POST','PUT','DELETE'], true)) fail_json(405, 'Method not allowed.');
$query = [];
foreach (['filename','inline','template_id'] as $key) {
    if (isset($_GET[$key])) {
        if (!is_string($_GET[$key]) || strlen($_GET[$key]) > 1024) fail_json(400, 'Invalid query.');
        $query[$key] = $_GET[$key];
    }
}
$limit = ($path === '/api/projects' && $method === 'POST') ? 200*1024*1024 : 65536;
$length = $_SERVER['CONTENT_LENGTH'] ?? '0';
if (!ctype_digit((string)$length) || (int)$length > $limit) fail_json(413, 'Request is too large.');
if (!function_exists('curl_init')) fail_json(503, 'The API gateway is unavailable.');
// Fixed upstream: user input cannot select another host or protocol.
$url = 'http://127.0.0.1:8765'.$path.(count($query) ? '?'.http_build_query($query) : '');
$headers = ['Content-Type: '.($_SERVER['CONTENT_TYPE'] ?? 'application/json'), 'Expect:',
    'X-Folio-Client-IP: '.($_SERVER['REMOTE_ADDR'] ?? 'unknown')];
foreach (['HTTP_COOKIE'=>'Cookie','HTTP_ORIGIN'=>'Origin','HTTP_X_CSRF_TOKEN'=>'X-CSRF-Token','HTTP_X_FOLIO_REQUEST'=>'X-Folio-Request'] as $key=>$name) {
    if (isset($_SERVER[$key]) && !preg_match('/[\r\n]/', $_SERVER[$key])) $headers[] = $name.': '.$_SERVER[$key];
}
$curl = curl_init($url);
curl_setopt_array($curl, [CURLOPT_CUSTOMREQUEST=>$method, CURLOPT_CONNECTTIMEOUT=>3, CURLOPT_TIMEOUT=>240,
    CURLOPT_FOLLOWLOCATION=>false, CURLOPT_HTTPHEADER=>$headers, CURLOPT_PROTOCOLS=>CURLPROTO_HTTP,
    CURLOPT_HEADERFUNCTION=>function($ch,$line) {
        if (preg_match('~^HTTP/\S+ (\d+)~',$line,$m)) http_response_code((int)$m[1]);
        elseif (preg_match('~^(Content-Type|Content-Disposition|Content-Length|Cache-Control|X-Content-Type-Options|Content-Security-Policy|Referrer-Policy|Retry-After):~i',$line)) header(trim($line));
        elseif (stripos($line,'Set-Cookie:')===0) header(trim($line),false);
        return strlen($line);
    },
    CURLOPT_WRITEFUNCTION=>function($ch,$data) { echo $data; return strlen($data); }
]);
if ($method === 'HEAD') curl_setopt($curl,CURLOPT_NOBODY,true);
if (in_array($method,['POST','PUT','DELETE'],true)) {
    $input=fopen('php://input','rb');
    curl_setopt($curl,CURLOPT_UPLOAD,true);
    curl_setopt($curl,CURLOPT_READFUNCTION,function($ch,$stream,$size) use ($input) {return fread($input,$size);});
    curl_setopt($curl,CURLOPT_INFILESIZE,(int)$length);
    curl_setopt($curl,CURLOPT_CUSTOMREQUEST,$method);
}
if (curl_exec($curl)===false && !headers_sent()) fail_json(503,'The PDF service is unavailable. Please contact the administrator.');
curl_close($curl);
