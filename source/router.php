<?php
// Universal Front-controller router for PHP built-in server
$uri = urldecode(parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH));
$docRoot = $_SERVER['DOCUMENT_ROOT'];
$filePath = realpath($docRoot . $uri);

// 1. Direct Static Assets or PHP file match
if ($uri !== '/' && $filePath && strpos($filePath, realpath($docRoot)) === 0 && is_file($filePath)) {
    return false;
}

// 2. Directory match with index.php / index.html
if ($filePath && is_dir($filePath)) {
    if (is_file($filePath . DIRECTORY_SEPARATOR . 'index.php')) {
        require $filePath . DIRECTORY_SEPARATOR . 'index.php';
        return true;
    }
    if (is_file($filePath . DIRECTORY_SEPARATOR . 'index.html')) {
        return false;
    }
}

// 3. Fallback to Root index.php for clean/slug/MVC URLs
$rootIndex = $docRoot . DIRECTORY_SEPARATOR . 'index.php';
if (is_file($rootIndex)) {
    require $rootIndex;
    return true;
}

// 4. Fallback to Root index.html if static SPA/site
$rootHtml = $docRoot . DIRECTORY_SEPARATOR . 'index.html';
if (is_file($rootHtml)) {
    readfile($rootHtml);
    return true;
}

// 5. Friendly Directory Indexing / 404
http_response_code(404);
echo "<!DOCTYPE html><html><head><title>404 Not Found</title><style>body{font-family:Segoe UI,sans-serif;margin:40px;background:#0f172a;color:#f8fafc;}a{color:#38bdf8;}pre{background:#1e293b;padding:15px;border-radius:8px;}</style></head><body>";
echo "<h2>⚡ Portable PHP Live Toolbox</h2>";
echo "<p>Resource <code>" . htmlspecialchars($uri) . "</code> was not found in <code>" . htmlspecialchars($docRoot) . "</code>.</p>";
echo "<hr><p>Tip: Place an <code>index.php</code> or <code>index.html</code> in your project or public_html directory.</p>";
echo "</body></html>";
