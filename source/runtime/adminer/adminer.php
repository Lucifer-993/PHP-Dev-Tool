<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PHP + SQL Live Runtime Inspector</title>
    <style>
        :root {
            --bg: #090d16;
            --glass: rgba(18, 25, 43, 0.7);
            --border: rgba(255, 255, 255, 0.12);
            --accent: #38bdf8;
            --accent-glow: rgba(56, 189, 248, 0.25);
            --text: #f1f5f9;
            --sub: #94a3b8;
            --green: #22c55e;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
        body {
            background: radial-gradient(circle at 50% 10%, #172554, #030712 60%);
            color: var(--text);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 24px;
        }
        .glass-card {
            background: var(--glass);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid var(--border);
            box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.15);
            border-radius: 20px;
            max-width: 680px;
            width: 100%;
            padding: 36px;
        }
        .header {
            display: flex;
            align-items: center;
            gap: 16px;
            margin-bottom: 24px;
            border-bottom: 1px solid var(--border);
            padding-bottom: 20px;
        }
        .badge {
            background: linear-gradient(135deg, #0284c7, #6366f1);
            width: 48px;
            height: 48px;
            border-radius: 14px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 24px;
            box-shadow: 0 0 20px var(--accent-glow);
        }
        h1 { font-size: 22px; font-weight: 700; letter-spacing: -0.5px; }
        .sub { font-size: 13px; color: var(--sub); margin-top: 2px; }
        .grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 14px;
            margin-bottom: 24px;
        }
        .info-box {
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 12px;
            padding: 14px;
        }
        .info-title { font-size: 11px; text-transform: uppercase; color: var(--sub); letter-spacing: 0.5px; }
        .info-value { font-size: 15px; font-weight: 600; margin-top: 4px; color: #e2e8f0; font-family: 'Consolas', monospace; }
        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-size: 12px;
            background: rgba(34, 197, 94, 0.15);
            color: var(--green);
            padding: 4px 10px;
            border-radius: 100px;
            font-weight: 600;
        }
        .dot { width: 8px; height: 8px; background: var(--green); border-radius: 50%; box-shadow: 0 0 8px var(--green); }
        .sql-tester {
            background: rgba(0, 0, 0, 0.3);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 18px;
        }
        .sql-tester h3 { font-size: 14px; margin-bottom: 12px; color: var(--accent); }
        textarea {
            width: 100%;
            height: 90px;
            background: rgba(15, 23, 42, 0.7);
            border: 1px solid var(--border);
            border-radius: 8px;
            color: #f8fafc;
            padding: 10px;
            font-family: Consolas, monospace;
            font-size: 13px;
            resize: none;
            outline: none;
        }
        textarea:focus { border-color: var(--accent); }
        button {
            margin-top: 12px;
            background: linear-gradient(135deg, #0ea5e9, #2563eb);
            border: none;
            color: #fff;
            padding: 9px 20px;
            border-radius: 8px;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
        }
        button:hover { opacity: 0.9; transform: translateY(-1px); }
        .res { margin-top: 12px; padding: 10px; background: rgba(0, 0, 0, 0.5); border-radius: 6px; font-size: 12px; font-family: monospace; max-height: 140px; overflow-y: auto; }
    </style>
</head>
<body>
    <div class="glass-card">
        <div class="header">
            <div class="badge">⚡</div>
            <div>
                <h1>Portable PHP + SQL Runtime</h1>
                <div class="sub">Universal Local Development & DB Engine</div>
            </div>
            <div style="margin-left: auto;">
                <span class="status-pill"><span class="dot"></span> Online</span>
            </div>
        </div>

        <div class="grid">
            <div class="info-box">
                <div class="info-title">PHP Engine</div>
                <div class="info-value"><?php echo 'PHP ' . PHP_VERSION; ?></div>
            </div>
            <div class="info-box">
                <div class="info-title">DB Host & User</div>
                <div class="info-value"><?php echo (getenv('DB_HOST') ?: '127.0.0.1') . ' (root)'; ?></div>
            </div>
            <div class="info-box">
                <div class="info-title">Assigned DB Port</div>
                <div class="info-value"><?php echo getenv('DB_PORT') ?: '3306 (or Standalone)'; ?></div>
            </div>
            <div class="info-box">
                <div class="info-title">Active Server Port</div>
                <div class="info-value"><?php echo $_SERVER['SERVER_PORT']; ?></div>
            </div>
        </div>

        <div class="sql-tester">
            <h3>Quick SQL Query / Health Check</h3>
            <form method="POST">
                <textarea name="sql" placeholder="e.g. SHOW DATABASES; or SELECT 1+1;"><?php echo isset($_POST['sql']) ? htmlspecialchars($_POST['sql']) : 'SHOW DATABASES;'; ?></textarea>
                <button type="submit">Execute Query</button>
            </form>
            <?php
            if (isset($_POST['sql']) && !empty($_POST['sql'])) {
                $host = getenv('DB_HOST') ?: '127.0.0.1';
                $port = (int)(getenv('DB_PORT') ?: 3306);
                $user = getenv('DB_USER') ?: 'root';
                $pass = getenv('DB_PASS') ?: '';

                echo "<div class='res'>";
                try {
                    $pdo = new PDO("mysql:host=$host;port=$port", $user, $pass, [
                        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
                        PDO::ATTR_TIMEOUT => 2
                    ]);
                    $stmt = $pdo->query($_POST['sql']);
                    $rows = $stmt->fetchAll(PDO::FETCH_ASSOC);
                    echo "<span style='color:#4ade80;'>Query successful (" . count($rows) . " rows returned):</span><br>";
                    echo "<pre>" . htmlspecialchars(print_r($rows, true)) . "</pre>";
                } catch (Exception $e) {
                    echo "<span style='color:#f87171;'>Connection/Query Notice: " . htmlspecialchars($e->getMessage()) . "</span>";
                }
                echo "</div>";
            }
            ?>
        </div>
    </div>
</body>
</html>
