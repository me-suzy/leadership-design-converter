<?php
session_start();

// Configurare baza de date - MODIFICAȚI ACESTE VALORI
$host = 'localhost';
$dbname = 'nume_baza_date';
$username = 'root';
$password = '';

try {
    $pdo = new PDO("mysql:host=$host;dbname=$dbname;charset=utf8", $username, $password);
    $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
} catch(PDOException $e) {
    die("Eroare conexiune: " . $e->getMessage());
}

// Procesare export Excel
if (isset($_POST['export_excel'])) {
    $selected_ids_json = isset($_POST['selected_ids']) ? $_POST['selected_ids'] : '[]';
    $selected_ids = json_decode($selected_ids_json, true);
    if (!is_array($selected_ids)) {
        $selected_ids = [];
    }
    
    $date_from = isset($_POST['date_from']) ? $_POST['date_from'] : '';
    $date_to = isset($_POST['date_to']) ? $_POST['date_to'] : '';
    
    // Construire query
    $query = "SELECT * FROM istoric_depozit WHERE 1=1";
    $params = [];
    
    if (!empty($selected_ids) && is_array($selected_ids) && count($selected_ids) > 0) {
        $placeholders = implode(',', array_fill(0, count($selected_ids), '?'));
        $query .= " AND id IN ($placeholders)";
        $params = array_merge($params, $selected_ids);
    } elseif (!empty($date_from) && !empty($date_to)) {
        $query .= " AND data BETWEEN ? AND ?";
        $params[] = $date_from;
        $params[] = $date_to;
    }
    
    $stmt = $pdo->prepare($query);
    $stmt->execute($params);
    $records = $stmt->fetchAll(PDO::FETCH_ASSOC);
    
    // Export Excel simplu (CSV)
    header('Content-Type: text/csv; charset=utf-8');
    header('Content-Disposition: attachment; filename="istoric_depozit_' . date('Y-m-d') . '.csv"');
    
    $output = fopen('php://output', 'w');
    
    // BOM pentru UTF-8
    fprintf($output, chr(0xEF).chr(0xBB).chr(0xBF));
    
    // Header
    if (!empty($records)) {
        fputcsv($output, array_keys($records[0]));
        
        // Date
        foreach ($records as $row) {
            fputcsv($output, $row);
        }
    }
    
    fclose($output);
    exit;
}

// Procesare export PDF
if (isset($_POST['export_pdf'])) {
    $selected_ids_json = isset($_POST['selected_ids']) ? $_POST['selected_ids'] : '[]';
    $selected_ids = json_decode($selected_ids_json, true);
    if (!is_array($selected_ids)) {
        $selected_ids = [];
    }
    
    $date_from = isset($_POST['date_from']) ? $_POST['date_from'] : '';
    $date_to = isset($_POST['date_to']) ? $_POST['date_to'] : '';
    
    // Construire query
    $query = "SELECT * FROM istoric_depozit WHERE 1=1";
    $params = [];
    
    if (!empty($selected_ids) && is_array($selected_ids) && count($selected_ids) > 0) {
        $placeholders = implode(',', array_fill(0, count($selected_ids), '?'));
        $query .= " AND id IN ($placeholders)";
        $params = array_merge($params, $selected_ids);
    } elseif (!empty($date_from) && !empty($date_to)) {
        $query .= " AND data BETWEEN ? AND ?";
        $params[] = $date_from;
        $params[] = $date_to;
    }
    
    $stmt = $pdo->prepare($query);
    $stmt->execute($params);
    $records = $stmt->fetchAll(PDO::FETCH_ASSOC);
    
    // Export PDF simplu (folosind TCPDF sau FPDF)
    // Exemplu cu output HTML simplu ca PDF
    header('Content-Type: application/pdf');
    header('Content-Disposition: attachment; filename="istoric_depozit_' . date('Y-m-d') . '.pdf"');
    
    // Aici ar trebui să folosiți o bibliotecă PDF reală
    // Pentru moment, generăm un HTML simplu
    echo "<html><head><meta charset='UTF-8'></head><body>";
    echo "<h1>Istoric Depozit</h1>";
    echo "<table border='1' cellpadding='5'>";
    
    if (!empty($records)) {
        // Header
        echo "<tr>";
        foreach (array_keys($records[0]) as $header) {
            echo "<th>" . htmlspecialchars($header) . "</th>";
        }
        echo "</tr>";
        
        // Rows
        foreach ($records as $row) {
            echo "<tr>";
            foreach ($row as $cell) {
                echo "<td>" . htmlspecialchars($cell) . "</td>";
            }
            echo "</tr>";
        }
    }
    
    echo "</table></body></html>";
    exit;
}

// Obținere date pentru afișare
$date_from = isset($_GET['date_from']) ? $_GET['date_from'] : '';
$date_to = isset($_GET['date_to']) ? $_GET['date_to'] : '';

$query = "SELECT * FROM istoric_depozit WHERE 1=1";
$params = [];

if (!empty($date_from) && !empty($date_to)) {
    $query .= " AND data BETWEEN ? AND ?";
    $params[] = $date_from;
    $params[] = $date_to;
}

$query .= " ORDER BY data DESC";

$stmt = $pdo->prepare($query);
$stmt->execute($params);
$records = $stmt->fetchAll(PDO::FETCH_ASSOC);
?>
<!DOCTYPE html>
<html lang="ro">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Istoric Depozit</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: Arial, sans-serif;
            padding: 20px;
            background-color: #f5f5f5;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        
        h1 {
            margin-bottom: 20px;
            color: #333;
        }
        
        .filters {
            background: #f9f9f9;
            padding: 15px;
            border-radius: 5px;
            margin-bottom: 20px;
        }
        
        .filters form {
            display: flex;
            gap: 15px;
            align-items: flex-end;
            flex-wrap: wrap;
        }
        
        .form-group {
            display: flex;
            flex-direction: column;
        }
        
        .form-group label {
            margin-bottom: 5px;
            font-weight: bold;
            color: #555;
        }
        
        .form-group input {
            padding: 8px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 14px;
        }
        
        .btn {
            padding: 10px 20px;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
            font-weight: bold;
            transition: background-color 0.3s;
        }
        
        .btn-primary {
            background-color: #007bff;
            color: white;
        }
        
        .btn-primary:hover {
            background-color: #0056b3;
        }
        
        .btn-success {
            background-color: #28a745;
            color: white;
        }
        
        .btn-success:hover {
            background-color: #218838;
        }
        
        .btn-danger {
            background-color: #dc3545;
            color: white;
        }
        
        .btn-danger:hover {
            background-color: #c82333;
        }
        
        .export-buttons {
            margin-bottom: 20px;
            display: flex;
            gap: 10px;
        }
        
        .table-container {
            overflow-x: auto;
        }
        
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
        }
        
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        
        th {
            background-color: #007bff;
            color: white;
            font-weight: bold;
        }
        
        tr:hover {
            background-color: #f5f5f5;
        }
        
        .checkbox-cell {
            width: 50px;
            text-align: center;
        }
        
        .select-all-container {
            margin-bottom: 10px;
            padding: 10px;
            background: #e9ecef;
            border-radius: 4px;
        }
        
        .select-all-container label {
            font-weight: bold;
            cursor: pointer;
        }
        
        .no-records {
            text-align: center;
            padding: 40px;
            color: #999;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Istoric Depozit</h1>
        
        <!-- Filtru după dată -->
        <div class="filters">
            <form method="GET" action="">
                <div class="form-group">
                    <label for="date_from">Data de la:</label>
                    <input type="date" id="date_from" name="date_from" value="<?php echo htmlspecialchars($date_from); ?>">
                </div>
                <div class="form-group">
                    <label for="date_to">Data până la:</label>
                    <input type="date" id="date_to" name="date_to" value="<?php echo htmlspecialchars($date_to); ?>">
                </div>
                <div class="form-group">
                    <button type="submit" class="btn btn-primary">Caută</button>
                </div>
                <?php if (!empty($date_from) || !empty($date_to)): ?>
                <div class="form-group">
                    <a href="istoric-depozit.php" class="btn" style="background: #6c757d; color: white; text-decoration: none; display: inline-block;">Resetează</a>
                </div>
                <?php endif; ?>
            </form>
        </div>
        
        <!-- Butoane Export -->
        <div class="export-buttons">
            <form method="POST" action="" id="export-excel-form" style="display: inline;">
                <input type="hidden" name="selected_ids" id="selected-ids-excel">
                <input type="hidden" name="date_from" value="<?php echo htmlspecialchars($date_from); ?>">
                <input type="hidden" name="date_to" value="<?php echo htmlspecialchars($date_to); ?>">
                <button type="submit" name="export_excel" class="btn btn-success">Export Excel</button>
            </form>
            
            <form method="POST" action="" id="export-pdf-form" style="display: inline;">
                <input type="hidden" name="selected_ids" id="selected-ids-pdf">
                <input type="hidden" name="date_from" value="<?php echo htmlspecialchars($date_from); ?>">
                <input type="hidden" name="date_to" value="<?php echo htmlspecialchars($date_to); ?>">
                <button type="submit" name="export_pdf" class="btn btn-danger">Export PDF</button>
            </form>
        </div>
        
        <!-- Select All -->
        <?php if (!empty($records)): ?>
        <div class="select-all-container">
            <label>
                <input type="checkbox" id="select-all"> Selectează toate
            </label>
        </div>
        <?php endif; ?>
        
        <!-- Tabel cu înregistrări -->
        <div class="table-container">
            <?php if (empty($records)): ?>
                <div class="no-records">
                    <p>Nu există înregistrări pentru criteriile selectate.</p>
                </div>
            <?php else: ?>
                <form id="records-form">
                    <table>
                        <thead>
                            <tr>
                                <th class="checkbox-cell">Select</th>
                                <?php 
                                // Afișăm header-urile din prima înregistrare
                                if (!empty($records)) {
                                    foreach (array_keys($records[0]) as $header) {
                                        echo "<th>" . htmlspecialchars(ucfirst(str_replace('_', ' ', $header))) . "</th>";
                                    }
                                }
                                ?>
                            </tr>
                        </thead>
                        <tbody>
                            <?php foreach ($records as $record): ?>
                                <tr>
                                    <td class="checkbox-cell">
                                        <input type="checkbox" name="selected_ids[]" value="<?php echo htmlspecialchars($record['id']); ?>" class="record-checkbox">
                                    </td>
                                    <?php foreach ($record as $key => $value): ?>
                                        <td><?php echo htmlspecialchars($value); ?></td>
                                    <?php endforeach; ?>
                                </tr>
                            <?php endforeach; ?>
                        </tbody>
                    </table>
                </form>
            <?php endif; ?>
        </div>
    </div>
    
    <script>
        // Select All functionality
        document.getElementById('select-all')?.addEventListener('change', function() {
            const checkboxes = document.querySelectorAll('.record-checkbox');
            checkboxes.forEach(checkbox => {
                checkbox.checked = this.checked;
            });
            updateSelectedIds();
        });
        
        // Update selected IDs when checkboxes change
        document.querySelectorAll('.record-checkbox').forEach(checkbox => {
            checkbox.addEventListener('change', function() {
                updateSelectedIds();
                updateSelectAll();
            });
        });
        
        function updateSelectedIds() {
            const selected = Array.from(document.querySelectorAll('.record-checkbox:checked'))
                .map(cb => cb.value);
            
            document.getElementById('selected-ids-excel').value = JSON.stringify(selected);
            document.getElementById('selected-ids-pdf').value = JSON.stringify(selected);
        }
        
        function updateSelectAll() {
            const checkboxes = document.querySelectorAll('.record-checkbox');
            const selectAll = document.getElementById('select-all');
            if (selectAll) {
                const allChecked = Array.from(checkboxes).every(cb => cb.checked);
                const someChecked = Array.from(checkboxes).some(cb => cb.checked);
                selectAll.checked = allChecked;
                selectAll.indeterminate = someChecked && !allChecked;
            }
        }
        
        // Handle export forms
        document.getElementById('export-excel-form').addEventListener('submit', function(e) {
            const selected = JSON.parse(document.getElementById('selected-ids-excel').value || '[]');
            const dateFrom = document.querySelector('input[name="date_from"]').value;
            const dateTo = document.querySelector('input[name="date_to"]').value;
            
            if (selected.length === 0 && (!dateFrom || !dateTo)) {
                if (!confirm('Nu ați selectat nicio înregistrare și nu există filtru de dată. Doriți să exportați toate înregistrările?')) {
                    e.preventDefault();
                    return false;
                }
            }
        });
        
        document.getElementById('export-pdf-form').addEventListener('submit', function(e) {
            const selected = JSON.parse(document.getElementById('selected-ids-pdf').value || '[]');
            const dateFrom = document.querySelector('input[name="date_from"]').value;
            const dateTo = document.querySelector('input[name="date_to"]').value;
            
            if (selected.length === 0 && (!dateFrom || !dateTo)) {
                if (!confirm('Nu ați selectat nicio înregistrare și nu există filtru de dată. Doriți să exportați toate înregistrările?')) {
                    e.preventDefault();
                    return false;
                }
            }
        });
    </script>
</body>
</html>

