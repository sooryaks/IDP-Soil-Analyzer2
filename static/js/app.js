/* ─── GLOBAL STATE VARIABLES ────────────────────────────────────────────────── */
let nutrientChartInstance = null;
let samplesData = [
    { "Sample ID": "S01", "Location Label": "North Field", "N": 45, "P": 25, "K": 120, "ph": 6.2 },
    { "Sample ID": "S02", "Location Label": "South Slope", "N": 35, "P": 15, "K": 90, "ph": 5.8 },
    { "Sample ID": "S03", "Location Label": "East Valley", "N": 60, "P": 30, "K": 150, "ph": 6.8 },
    { "Sample ID": "S04", "Location Label": "West Terrace", "N": 75, "P": 45, "K": 180, "ph": 7.1 },
    { "Sample ID": "S05", "Location Label": "Center Plain", "N": 30, "P": 12, "K": 70, "ph": 5.5 },
    { "Sample ID": "S06", "Location Label": "Gate Entrance", "N": 85, "P": 55, "K": 220, "ph": 7.4 }
];
let selectedImageFile = null;
let selectedReportFile = null;
let parsedReportData = null; 
let lastReportPrediction = null;

/* ─── DOM ELEMENT REFERENCES ────────────────────────────────────────────────── */
let navItems, tabPanels, themeToggleBtn, themeStatusText;
let analyzeSoilBtn, cropResultBlock;
let samplesTableBody, addSampleRowBtn, generateMapBtn, mapResultBlock;
let imageUploader, imageInput, imageFileInfo, analyzeImageBtn, imageResultBlock;
let reportUploader, reportInput, reportFileInfo, reportResultBlock, downloadDocReportBtn;

/* ─── INITIALIZATION ────────────────────────────────────────── */
function initializeApp() {
    // Bind DOM elements
    navItems = document.querySelectorAll('.nav-item');
    tabPanels = document.querySelectorAll('.tab-panel');
    themeToggleBtn = document.getElementById('themeToggleBtn');
    themeStatusText = document.getElementById('theme-status-text');
    analyzeSoilBtn = document.getElementById('analyzeSoilBtn');
    cropResultBlock = document.getElementById('cropResultBlock');
    samplesTableBody = document.querySelector('#samplesTable tbody');
    addSampleRowBtn = document.getElementById('addSampleRowBtn');
    generateMapBtn = document.getElementById('generateMapBtn');
    mapResultBlock = document.getElementById('mapResultBlock');
    imageUploader = document.getElementById('imageUploader');
    imageInput = document.getElementById('imageInput');
    imageFileInfo = document.getElementById('imageFileInfo');
    analyzeImageBtn = document.getElementById('analyzeImageBtn');
    imageResultBlock = document.getElementById('imageResultBlock');
    reportUploader = document.getElementById('reportUploader');
    reportInput = document.getElementById('reportInput');
    reportFileInfo = document.getElementById('reportFileInfo');
    reportResultBlock = document.getElementById('reportResultBlock');
    downloadDocReportBtn = document.getElementById('downloadDocReportBtn');

    // Run setup routines
    safeCreateIcons();
    loadStats();
    setupTabNavigation();
    setupThemeToggler();
    setupCropSliders();
    setupCropAnalyzerButton();
    setupSamplesTableListeners();
    setupZoneMapButton();
    setupSatelliteAnalyzerListeners();
    setupSoilReportAdvisorListeners();

    // Render the initial sample spots table
    renderSamplesTable();
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeApp);
} else {
    initializeApp();
}

/* ─── SAFE LUCIDE WRAPPER ───────────────────────────────────────────────────── */
function safeCreateIcons() {
    if (typeof lucide !== 'undefined' && typeof lucide.createIcons === 'function') {
        try {
            lucide.createIcons();
        } catch (e) {
            console.warn("Lucide icons rendering failed:", e);
        }
    }
}

/* ─── TAB NAVIGATION ────────────────────────────────────────────────────────── */
function setupTabNavigation() {
    if (navItems) {
        navItems.forEach(item => {
            item.addEventListener('click', () => {
                navItems.forEach(n => n.classList.remove('active'));
                tabPanels.forEach(p => p.classList.remove('active'));
                
                item.classList.add('active');
                const tabId = item.dataset.tab;
                const panel = document.getElementById(tabId);
                if (panel) {
                    panel.classList.add('active');
                }
            });
        });
    }
}

/* ─── THEME TOGGLER (LOCALSTORAGE BACKED) ────────────────────────────────────── */
function applyTheme(theme) {
    if (theme === 'dark') {
        document.body.classList.add('dark-mode');
        if (themeStatusText) themeStatusText.textContent = 'Dark Mode';
    } else {
        document.body.classList.remove('dark-mode');
        if (themeStatusText) themeStatusText.textContent = 'Light Mode';
    }
    // Update chart colors dynamically if it's active
    updateChartColors();
}

function setupThemeToggler() {
    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', () => {
            const isDark = document.body.classList.contains('dark-mode');
            const nextTheme = isDark ? 'light' : 'dark';
            localStorage.setItem('theme', nextTheme);
            applyTheme(nextTheme);
        });
    }
    // Load saved theme preference
    const savedTheme = localStorage.getItem('theme') || 'light';
    applyTheme(savedTheme);
}

/* ─── MODEL STATISTICS ──────────────────────────────────────────────────────── */
function loadStats() {
    fetch('/stats')
        .then(res => {
            if (!res.ok) throw new Error("Stats not available");
            return res.json();
        })
        .then(data => {
            const accEl = document.getElementById('stat-test-acc');
            const cvEl = document.getElementById('stat-cv-score');
            const recEl = document.getElementById('stat-records');
            
            if (accEl) accEl.textContent = (data.test_acc * 100).toFixed(1) + '%';
            if (cvEl) cvEl.textContent = (data.cv_mean * 100).toFixed(1) + '%';
            if (recEl) recEl.textContent = data.n_samples.toLocaleString();
        })
        .catch(err => {
            console.error("Error fetching stats:", err);
        });
}

/* ─── CROP ANALYZER: RANGE SLIDERS ───────────────────────────────────────────── */
function setupCropSliders() {
    const sliders = [
        { input: 'N-input', val: 'N-val' },
        { input: 'P-input', val: 'P-val' },
        { input: 'K-input', val: 'K-val' },
        { input: 'ph-input', val: 'ph-val' },
        { input: 'temp-input', val: 'temp-val' },
        { input: 'hum-input', val: 'hum-val' },
        { input: 'rain-input', val: 'rain-val' }
    ];

    sliders.forEach(s => {
        const inputEl = document.getElementById(s.input);
        const valEl = document.getElementById(s.val);
        if (inputEl && valEl) {
            inputEl.addEventListener('input', () => {
                valEl.textContent = inputEl.value;
            });
        }
    });
}

/* ─── CROP ANALYZER: SOIL PREDICTION (CHART.JS) ──────────────────────────────── */
function updateChartColors() {
    if (!nutrientChartInstance || typeof Chart === 'undefined') return;
    const isDark = document.body.classList.contains('dark-mode');
    const gridColor = isDark ? '#242E2B' : '#E5EDE9';
    const textColor = isDark ? '#EAF2EE' : '#3D2B1F';
    
    // Update axes and grid lines
    nutrientChartInstance.options.scales.x.grid.color = gridColor;
    nutrientChartInstance.options.scales.x.ticks.color = textColor;
    nutrientChartInstance.options.scales.y.grid.color = gridColor;
    nutrientChartInstance.options.scales.y.ticks.color = textColor;
    nutrientChartInstance.options.plugins.legend.labels.color = textColor;
    
    // Update dataset colors
    nutrientChartInstance.data.datasets[0].backgroundColor = isDark ? 'rgba(82, 183, 136, 0.8)' : 'rgba(45, 106, 79, 0.8)';
    nutrientChartInstance.data.datasets[0].borderColor = isDark ? '#52B788' : '#2D6A4F';
    
    nutrientChartInstance.update();
}

function setupCropAnalyzerButton() {
    if (analyzeSoilBtn) {
        analyzeSoilBtn.addEventListener('click', () => {
            const payload = {
                N: parseFloat(document.getElementById('N-input').value),
                P: parseFloat(document.getElementById('P-input').value),
                K: parseFloat(document.getElementById('K-input').value),
                ph: parseFloat(document.getElementById('ph-input').value),
                temp: parseFloat(document.getElementById('temp-input').value),
                hum: parseFloat(document.getElementById('hum-input').value),
                rain: parseFloat(document.getElementById('rain-input').value)
            };
            
            analyzeSoilBtn.setAttribute('disabled', 'true');
            const spanEl = analyzeSoilBtn.querySelector('span');
            if (spanEl) spanEl.textContent = 'Analyzing Soil...';
            
            fetch('/predict', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            })
            .then(res => {
                analyzeSoilBtn.removeAttribute('disabled');
                if (spanEl) spanEl.textContent = 'Analyze Soil & Get Recommendation';
                if (!res.ok) throw new Error("Prediction failed");
                return res.json();
            })
            .then(data => {
                if (data.error) {
                    alert("Error: " + data.error);
                    return;
                }
                
                if (cropResultBlock) cropResultBlock.classList.remove('hidden');
                
                const cropNameEl = document.getElementById('predictedCropName');
                if (cropNameEl) cropNameEl.textContent = data.crop;
                
                const nValEl = document.getElementById('card-n-val');
                const pValEl = document.getElementById('card-p-val');
                const kValEl = document.getElementById('card-k-val');
                if (nValEl) nValEl.textContent = `${payload.N} kg/ha`;
                if (pValEl) pValEl.textContent = `${payload.P} kg/ha`;
                if (kValEl) kValEl.textContent = `${payload.K} kg/ha`;
                
                const nBadge = document.getElementById('card-n-badge');
                if (nBadge) {
                    nBadge.className = `badge ${data.z_n.toLowerCase()}`;
                    nBadge.textContent = data.z_n;
                }
                
                const pBadge = document.getElementById('card-p-badge');
                if (pBadge) {
                    pBadge.className = `badge ${data.z_p.toLowerCase()}`;
                    pBadge.textContent = data.z_p;
                }
                
                const kBadge = document.getElementById('card-k-badge');
                if (kBadge) {
                    kBadge.className = `badge ${data.z_k.toLowerCase()}`;
                    kBadge.textContent = data.z_k;
                }
                
                const adviceContainer = document.getElementById('fertAdviceList');
                if (adviceContainer) {
                    if (data.all_high) {
                        adviceContainer.innerHTML = `
                            <div class="all-good-box">
                                🟢 Your soil has high levels of all major nutrients (N, P, K). No immediate corrective fertilizers are needed. Keep using organic mulch to maintain structure.
                            </div>
                        `;
                    } else {
                        adviceContainer.innerHTML = `
                            <div class="fert-item">🌿 <strong>Nitrogen (N):</strong> ${data.advice_n}</div>
                            <div class="fert-item">🌾 <strong>Phosphorus (P):</strong> ${data.advice_p}</div>
                            <div class="fert-item">🍂 <strong>Potassium (K):</strong> ${data.advice_k}</div>
                        `;
                    }
                }
                
                // Render Chart.js Chart
                const chartEl = document.getElementById('nutrientChart');
                if (chartEl && typeof Chart !== 'undefined') {
                    const ctx = chartEl.getContext('2d');
                    if (nutrientChartInstance) {
                        nutrientChartInstance.destroy();
                    }
                    
                    const isDark = document.body.classList.contains('dark-mode');
                    const gridColor = isDark ? '#242E2B' : '#E5EDE9';
                    const textColor = isDark ? '#EAF2EE' : '#3D2B1F';
                    
                    nutrientChartInstance = new Chart(ctx, {
                        type: 'bar',
                        data: {
                            labels: ['Nitrogen (N)', 'Phosphorus (P)', 'Potassium (K)'],
                            datasets: [
                                {
                                    label: 'Your Soil Levels',
                                    data: [payload.N, payload.P, payload.K],
                                    backgroundColor: isDark ? 'rgba(82, 183, 136, 0.8)' : 'rgba(45, 106, 79, 0.8)',
                                    borderColor: isDark ? '#52B788' : '#2D6A4F',
                                    borderWidth: 2,
                                    borderRadius: 6
                                },
                                {
                                    label: `Ideal suitability for ${data.crop}`,
                                    data: [data.ideal.N, data.ideal.P, data.ideal.K],
                                    backgroundColor: 'rgba(121, 85, 72, 0.6)',
                                    borderColor: '#795548',
                                    borderWidth: 2,
                                    borderRadius: 6
                                }
                            ]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            scales: {
                                x: {
                                    grid: { color: gridColor },
                                    ticks: { color: textColor }
                                },
                                y: {
                                    beginAtZero: true,
                                    grid: { color: gridColor },
                                    ticks: { color: textColor }
                                }
                            },
                            plugins: {
                                legend: {
                                    labels: { color: textColor }
                                }
                            }
                        }
                    });
                }
                
                // Scroll result into view smoothly
                if (cropResultBlock) {
                    cropResultBlock.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
                }
            })
            .catch(err => {
                console.error(err);
                analyzeSoilBtn.removeAttribute('disabled');
                if (spanEl) spanEl.textContent = 'Analyze Soil & Get Recommendation';
                alert("Could not complete the soil analysis.");
            });
        });
    }
}

/* ─── NUTRIENT ZONE MAP TAB ─────────────────────────────────────────────────── */
function renderSamplesTable() {
    const tbody = document.querySelector('#samplesTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    
    samplesData.forEach((sample, index) => {
        const tr = document.createElement('tr');
        tr.dataset.index = index;
        tr.innerHTML = `
            <td><strong>${sample["Sample ID"]}</strong></td>
            <td><input type="text" class="table-input" data-field="Location Label" value="${sample["Location Label"]}"></td>
            <td><input type="number" class="table-input" data-field="N" value="${sample["N"]}" min="0" max="250"></td>
            <td><input type="number" class="table-input" data-field="P" value="${sample["P"]}" min="0" max="250"></td>
            <td><input type="number" class="table-input" data-field="K" value="${sample["K"]}" min="0" max="450"></td>
            <td><input type="number" class="table-input" data-field="ph" value="${sample["ph"]}" min="0" max="14" step="0.1"></td>
            <td class="actions-col">
                <button class="delete-row-btn" data-index="${index}" aria-label="Delete row">
                    <i data-lucide="trash-2"></i>
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
    
    safeCreateIcons();
    
    // Bind Delete Buttons
    tbody.querySelectorAll('.delete-row-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const idx = parseInt(btn.dataset.index);
            samplesData.splice(idx, 1);
            
            // Re-index cleanly
            samplesData.forEach((s, i) => {
                const num = i + 1;
                s["Sample ID"] = `S${num < 10 ? '0' + num : num}`;
            });
            renderSamplesTable();
        });
    });
}

function setupSamplesTableListeners() {
    if (samplesTableBody) {
        samplesTableBody.addEventListener('input', (e) => {
            const tr = e.target.closest('tr');
            if (tr) {
                const idx = parseInt(tr.dataset.index);
                const field = e.target.dataset.field;
                let val = e.target.value;
                if (e.target.type === 'number') {
                    val = parseFloat(val);
                    if (isNaN(val)) val = 0;
                }
                samplesData[idx][field] = val;
            }
        });
    }
    
    if (addSampleRowBtn) {
        addSampleRowBtn.addEventListener('click', () => {
            const num = samplesData.length + 1;
            const id = `S${num < 10 ? '0' + num : num}`;
            const letter = String.fromCharCode(65 + (samplesData.length % 26));
            samplesData.push({
                "Sample ID": id,
                "Location Label": `Zone-${letter}`,
                "N": 45,
                "P": 25,
                "K": 120,
                "ph": 6.5
            });
            renderSamplesTable();
        });
    }
}

function setupZoneMapButton() {
    if (generateMapBtn) {
        generateMapBtn.addEventListener('click', () => {
            if (samplesData.length === 0) {
                alert("No sample points. Please add at least one soil spot sample.");
                return;
            }
            
            generateMapBtn.setAttribute('disabled', 'true');
            const spanEl = generateMapBtn.querySelector('span');
            if (spanEl) spanEl.textContent = 'Analyzing Field Points...';
            
            fetch('/generate-map', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(samplesData)
            })
            .then(res => {
                generateMapBtn.removeAttribute('disabled');
                if (spanEl) spanEl.textContent = 'Generate Nutrient Map';
                if (!res.ok) throw new Error("Could not map field samples");
                return res.json();
            })
            .then(data => {
                if (data.error) {
                    alert("Error: " + data.error);
                    return;
                }
                
                if (mapResultBlock) mapResultBlock.classList.remove('hidden');
                
                const scoreTitle = document.getElementById('fieldScoreTitle');
                if (scoreTitle) scoreTitle.textContent = `🌾 Overall Field Health Score: ${data.health_score.toFixed(1)}%`;
                
                // Render grid visualizer cells
                const nGrid = document.getElementById('nZoneGrid');
                const pGrid = document.getElementById('pZoneGrid');
                const kGrid = document.getElementById('kZoneGrid');
                
                if (nGrid && pGrid && kGrid) {
                    nGrid.innerHTML = '';
                    pGrid.innerHTML = '';
                    kGrid.innerHTML = '';
                    
                    // Adjust grid layout dynamically for clean aesthetics
                    const totalItems = data.zones.length;
                    let cols = 3;
                    if (totalItems <= 2) cols = totalItems;
                    else if (totalItems === 4) cols = 2;
                    else if (totalItems > 6) cols = Math.ceil(totalItems / 2);
                    
                    [nGrid, pGrid, kGrid].forEach(grid => {
                        grid.style.gridTemplateColumns = `repeat(${cols}, 1fr)`;
                    });
                    
                    data.zones.forEach(zone => {
                        // Nitrogen Card
                        const nCell = document.createElement('div');
                        nCell.className = `zone-cell ${zone.N_Zone.toLowerCase()}`;
                        nCell.innerHTML = `
                            <span class="cell-location">${zone.Location}</span>
                            <span class="cell-status">${zone.N_Zone}</span>
                            <span class="cell-val">${zone.N_val} kg/ha</span>
                        `;
                        nGrid.appendChild(nCell);
                        
                        // Phosphorus Card
                        const pCell = document.createElement('div');
                        pCell.className = `zone-cell ${zone.P_Zone.toLowerCase()}`;
                        pCell.innerHTML = `
                            <span class="cell-location">${zone.Location}</span>
                            <span class="cell-status">${zone.P_Zone}</span>
                            <span class="cell-val">${zone.P_val} kg/ha</span>
                        `;
                        pGrid.appendChild(pCell);
                        
                        // Potassium Card
                        const kCell = document.createElement('div');
                        kCell.className = `zone-cell ${zone.K_Zone.toLowerCase()}`;
                        kCell.innerHTML = `
                            <span class="cell-location">${zone.Location}</span>
                            <span class="cell-status">${zone.K_Zone}</span>
                            <span class="cell-val">${zone.K_val} kg/ha</span>
                        `;
                        kGrid.appendChild(kCell);
                    });
                }
                
                // Render Zone Summary Table
                const summaryTbody = document.querySelector('#zoneSummaryTable tbody');
                if (summaryTbody) {
                    summaryTbody.innerHTML = '';
                    
                    data.zones.forEach(zone => {
                        const tr = document.createElement('tr');
                        tr.innerHTML = `
                            <td><strong>${zone.Sample}</strong></td>
                            <td>${zone.Location}</td>
                            <td><span class="badge ${zone.N_Zone.toLowerCase()}">${zone.N_Zone}</span></td>
                            <td><span class="badge ${zone.P_Zone.toLowerCase()}">${zone.P_Zone}</span></td>
                            <td><span class="badge ${zone.K_Zone.toLowerCase()}">${zone.K_Zone}</span></td>
                            <td>${zone.Priority_Action}</td>
                        `;
                        summaryTbody.appendChild(tr);
                    });
                }
                
                if (mapResultBlock) {
                    mapResultBlock.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
                }
            })
            .catch(err => {
                console.error(err);
                generateMapBtn.removeAttribute('disabled');
                if (spanEl) spanEl.textContent = 'Generate Nutrient Map';
                alert("Could not process map generation request.");
            });
        });
    }
}

/* ─── SATELLITE ANALYZER TAB ────────────────────────────────────────────────── */
function setupSatelliteAnalyzerListeners() {
    if (imageUploader && imageInput) {
        // Wrapper click triggers file picker safely
        imageUploader.addEventListener('click', (e) => {
            if (e.target !== imageInput) {
                imageInput.click();
            }
        });
        
        imageInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleImageUpload(e.target.files[0]);
            }
        });
        
        imageUploader.addEventListener('dragover', (e) => {
            e.preventDefault();
            imageUploader.classList.add('dragover');
        });
        
        imageUploader.addEventListener('dragleave', () => {
            imageUploader.classList.remove('dragover');
        });
        
        imageUploader.addEventListener('drop', (e) => {
            e.preventDefault();
            imageUploader.classList.remove('dragover');
            if (e.dataTransfer.files.length > 0) {
                handleImageUpload(e.dataTransfer.files[0]);
            }
        });
    }

    if (analyzeImageBtn) {
        analyzeImageBtn.addEventListener('click', () => {
            if (!selectedImageFile) return;
            
            const formData = new FormData();
            formData.append('image', selectedImageFile);
            
            analyzeImageBtn.setAttribute('disabled', 'true');
            const spanEl = analyzeImageBtn.querySelector('span');
            if (spanEl) spanEl.textContent = 'Running Remote CV Analysis...';
            
            fetch('/analyze-image', {
                method: 'POST',
                body: formData
            })
            .then(res => {
                analyzeImageBtn.removeAttribute('disabled');
                if (spanEl) spanEl.textContent = 'Analyze Field Health';
                if (!res.ok) throw new Error("Image processing failed");
                return res.json();
            })
            .then(data => {
                if (data.error) {
                    alert("Error: " + data.error);
                    return;
                }
                
                if (imageResultBlock) imageResultBlock.classList.remove('hidden');
                
                const origImg = document.getElementById('origImgPreview');
                const classImg = document.getElementById('classifiedImgPreview');
                if (origImg) origImg.src = `data:image/jpeg;base64,${data.original_img}`;
                if (classImg) classImg.src = `data:image/png;base64,${data.classified_img}`;
                
                const banner = document.getElementById('imageScoreBanner');
                const scoreText = document.getElementById('imageScoreText');
                if (banner && scoreText) {
                    banner.className = 'score-banner'; // Reset
                    
                    if (data.health_score > 60) {
                        scoreText.textContent = `🟢 Field Health Score: ${data.health_score.toFixed(1)}% — GOOD`;
                    } else if (data.health_score >= 30) {
                        banner.classList.add('moderate');
                        scoreText.textContent = `🟡 Field Health Score: ${data.health_score.toFixed(1)}% — MODERATE`;
                    } else {
                        banner.classList.add('poor');
                        scoreText.textContent = `🔴 Field Health Score: ${data.health_score.toFixed(1)}% — POOR`;
                    }
                }
                
                const vPct = document.getElementById('pct-veg');
                const sPct = document.getElementById('pct-stress');
                const bPct = document.getElementById('pct-bare');
                if (vPct) vPct.textContent = `${data.vegetated_pct.toFixed(1)}%`;
                if (sPct) sPct.textContent = `${data.stressed_pct.toFixed(1)}%`;
                if (bPct) bPct.textContent = `${data.bare_pct.toFixed(1)}%`;
                
                const nStat = document.getElementById('img-n-status');
                const pStat = document.getElementById('img-p-status');
                const kStat = document.getElementById('img-k-status');
                if (nStat) nStat.textContent = data.N_status;
                if (pStat) pStat.textContent = data.P_status;
                if (kStat) kStat.textContent = data.K_status;
                
                const stepsContainer = document.getElementById('imageStepsList');
                if (stepsContainer) {
                    if (data.health_score > 60) {
                        stepsContainer.innerHTML = `
                            <ul>
                                <li>Vegetation density is high. Continue standard irrigation schedules.</li>
                                <li>Nitrogen levels appear stable. No rescue application needed.</li>
                                <li>Next diagnostic check recommended in 2 weeks.</li>
                            </ul>
                        `;
                    } else if (data.health_score >= 30) {
                        stepsContainer.innerHTML = `
                            <ul>
                                <li>Moderate vegetation stress detected. Check for uniform water distribution.</li>
                                <li>Slight nitrogen deficiency suspected. Consider applying a light foliar spray of Urea (1-2%).</li>
                                <li>Inspect fields for localized pest or fungal infections.</li>
                            </ul>
                        `;
                    } else {
                        stepsContainer.innerHTML = `
                            <ul>
                                <li>⚠️ <strong>Severe stress / Bare soil alert:</strong> Major portions of the field have low biomass or stressed vegetation.</li>
                                <li>Soil nutrients are likely depleted. Immediate soil testing is recommended.</li>
                                <li>Check for severe irrigation failures, salinity buildup, or crop disease.</li>
                            </ul>
                        `;
                    }
                }
                
                if (imageResultBlock) {
                    imageResultBlock.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
                }
            })
            .catch(err => {
                console.error(err);
                analyzeImageBtn.removeAttribute('disabled');
                if (spanEl) spanEl.textContent = 'Analyze Field Health';
                alert("Could not process drone image.");
            });
        });
    }
}

function handleImageUpload(file) {
    const isImage = file.type.startsWith('image/') || /\.(jpe?g|png|webp|gif)$/i.test(file.name);
    if (!isImage) {
        alert('Invalid file format. Please upload an image (PNG, JPG, JPEG).');
        return;
    }
    selectedImageFile = file;
    const sizeStr = (file.size / 1024).toFixed(1) + ' KB';
    if (imageFileInfo) imageFileInfo.textContent = `Selected: ${file.name} (${sizeStr})`;
    if (analyzeImageBtn) analyzeImageBtn.removeAttribute('disabled');
}

/* ─── SOIL REPORT ADVISOR TAB ───────────────────────────────────────────────── */
function setupSoilReportAdvisorListeners() {
    if (reportUploader && reportInput) {
        // Wrapper click triggers file picker safely
        reportUploader.addEventListener('click', (e) => {
            if (e.target !== reportInput) {
                reportInput.click();
            }
        });
        
        reportInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleReportUpload(e.target.files[0]);
            }
        });
        
        reportUploader.addEventListener('dragover', (e) => {
            e.preventDefault();
            reportUploader.classList.add('dragover');
        });
        
        reportUploader.addEventListener('dragleave', () => {
            reportUploader.classList.remove('dragover');
        });
        
        reportUploader.addEventListener('drop', (e) => {
            e.preventDefault();
            reportUploader.classList.remove('dragover');
            if (e.dataTransfer.files.length > 0) {
                handleReportUpload(e.dataTransfer.files[0]);
            }
        });
    }

    // Bind sliders in Report Panel
    const repSliders = [
        { input: 'rep-temp-slider', bubble: 'rep-temp-lbl', isFloat: true },
        { input: 'rep-hum-slider', bubble: 'rep-hum-lbl', isFloat: true },
        { input: 'rep-rain-slider', bubble: 'rep-rain-lbl', isFloat: false },
        { input: 'rep-ph-slider', bubble: 'rep-ph-lbl', isFloat: true }
    ];

    repSliders.forEach(s => {
        const inputEl = document.getElementById(s.input);
        const bubbleEl = document.getElementById(s.bubble);
        if (inputEl && bubbleEl) {
            inputEl.addEventListener('input', () => {
                const val = parseFloat(inputEl.value);
                bubbleEl.textContent = val.toFixed(s.isFloat && s.input !== 'rep-rain-slider' ? 1 : 0);
                updateReportRecommendation();
            });
        }
    });

    // Download Word Advisory report
    if (downloadDocReportBtn) {
        downloadDocReportBtn.addEventListener('click', () => {
            if (!parsedReportData || !lastReportPrediction) return;
            
            let phStatus = "Neutral";
            if (lastReportPrediction.payload.ph < 6.0) phStatus = "Acidic";
            else if (lastReportPrediction.payload.ph > 7.5) phStatus = "Alkaline";
            
            const payload = {
                report_id: parsedReportData.report_id,
                N: lastReportPrediction.payload.N,
                P: lastReportPrediction.payload.P,
                K: lastReportPrediction.payload.K,
                ph: lastReportPrediction.payload.ph,
                temp: lastReportPrediction.payload.temp,
                hum: lastReportPrediction.payload.hum,
                rain: lastReportPrediction.payload.rain,
                predicted_crop: lastReportPrediction.crop,
                n_status: lastReportPrediction.z_n,
                p_status: lastReportPrediction.z_p,
                k_status: lastReportPrediction.z_k,
                ph_status: phStatus
            };
            
            downloadDocReportBtn.setAttribute('disabled', 'true');
            const spanEl = downloadDocReportBtn.querySelector('span');
            if (spanEl) spanEl.textContent = 'Compiling docx report...';
            
            fetch('/download-report', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            })
            .then(res => {
                downloadDocReportBtn.removeAttribute('disabled');
                if (spanEl) spanEl.textContent = 'Download Soil Advisor Summary (MS Word Document)';
                if (!res.ok) throw new Error("Word generation failed");
                return res.blob();
            })
            .then(blob => {
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `Soil_Advisory_Report_${payload.report_id}.docx`;
                document.body.appendChild(a);
                a.click();
                a.remove();
                window.URL.revokeObjectURL(url);
            })
            .catch(err => {
                console.error(err);
                downloadDocReportBtn.removeAttribute('disabled');
                if (spanEl) spanEl.textContent = 'Download Soil Advisor Summary (MS Word Document)';
                alert("Could not generate Word Document.");
            });
        });
    }
}

function handleReportUpload(file) {
    if (!file.name.toLowerCase().endsWith('.txt')) {
        alert('Invalid file format. Please upload a plain text report (.txt).');
        return;
    }
    selectedReportFile = file;
    const sizeStr = (file.size / 1024).toFixed(1) + ' KB';
    if (reportFileInfo) reportFileInfo.textContent = `Selected: ${file.name} (${sizeStr})`;
    
    // Automatically trigger parser on upload
    const formData = new FormData();
    formData.append('report', file);
    
    if (reportFileInfo) reportFileInfo.textContent = 'Parsing Karnataka Soil Card Report...';
    
    fetch('/parse-report', {
        method: 'POST',
        body: formData
    })
    .then(res => {
        if (!res.ok) throw new Error("Parsing failed. Check template tags.");
        return res.json();
    })
    .then(data => {
        if (reportFileInfo) reportFileInfo.textContent = `Selected: ${file.name} (${sizeStr})`;
        if (data.error) {
            alert("Error: " + data.error);
            return;
        }
        
        parsedReportData = data;
        if (reportResultBlock) reportResultBlock.classList.remove('hidden');
        
        const repNValEl = document.getElementById('rep-n-val');
        const repPValEl = document.getElementById('rep-p-val');
        const repKValEl = document.getElementById('rep-k-val');
        const repPhValEl = document.getElementById('rep-ph-val');
        
        if (repNValEl) repNValEl.textContent = `${data.N} kg/ha`;
        if (repPValEl) repPValEl.textContent = `${data.P} kg/ha`;
        if (repKValEl) repKValEl.textContent = `${data.K} kg/ha`;
        if (repPhValEl) repPhValEl.textContent = `${data.ph}`;
        
        // Sync parsed pH to the adjustable slider
        const phSlider = document.getElementById('rep-ph-slider');
        const phLbl = document.getElementById('rep-ph-lbl');
        if (phSlider) phSlider.value = data.ph;
        if (phLbl) phLbl.textContent = data.ph.toFixed(1);
        
        // Fire recommendation update based on sliders
        updateReportRecommendation();
    })
    .catch(err => {
        console.error(err);
        if (reportFileInfo) reportFileInfo.textContent = 'Failed to parse text report.';
        alert("Failed to parse report details. Verify it contains N, P, K, and pH values.");
    });
}

function updateReportRecommendation() {
    if (!parsedReportData) return;
    
    const phVal = parseFloat(document.getElementById('rep-ph-slider').value);
    const tempVal = parseFloat(document.getElementById('rep-temp-slider').value);
    const humVal = parseFloat(document.getElementById('rep-hum-slider').value);
    const rainVal = parseFloat(document.getElementById('rep-rain-slider').value);
    
    const payload = {
        N: parsedReportData.N,
        P: parsedReportData.P,
        K: parsedReportData.K,
        ph: phVal,
        temp: tempVal,
        hum: humVal,
        rain: rainVal
    };
    
    fetch('/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    })
    .then(res => {
        if (!res.ok) throw new Error("Suitability lookup failed");
        return res.json();
    })
    .then(data => {
        if (data.error) {
            console.error(data.error);
            return;
        }
        
        lastReportPrediction = {
            crop: data.crop,
            ideal: data.ideal,
            z_n: data.z_n,
            z_p: data.z_p,
            z_k: data.z_k,
            payload: payload
        };
        
        const recTextEl = document.getElementById('rep-crop-recommendation');
        if (recTextEl) recTextEl.textContent = `🌱 Recommended Crop to Grow: ${data.crop.toUpperCase()}`;
        
        // Classify pH
        let phStatus = "Neutral";
        if (phVal < 6.0) phStatus = "Acidic";
        else if (phVal > 7.5) phStatus = "Alkaline";
        
        // Build Report Interpretation Table
        const tbody = document.querySelector('#interpretationTable tbody');
        if (tbody) {
            tbody.innerHTML = `
                <tr>
                    <td><strong>🌿 Nitrogen (N)</strong></td>
                    <td>${payload.N} kg/ha</td>
                    <td><span class="badge ${data.z_n.toLowerCase()}">${data.z_n}</span></td>
                    <td>${data.ideal.N} kg/ha</td>
                </tr>
                <tr>
                    <td><strong>🌾 Phosphorus (P)</strong></td>
                    <td>${payload.P} kg/ha</td>
                    <td><span class="badge ${data.z_p.toLowerCase()}">${data.z_p}</span></td>
                    <td>${data.ideal.P} kg/ha</td>
                </tr>
                <tr>
                    <td><strong>🍂 Potassium (K)</strong></td>
                    <td>${payload.K} kg/ha</td>
                    <td><span class="badge ${data.z_k.toLowerCase()}">${data.z_k}</span></td>
                    <td>${data.ideal.K} kg/ha</td>
                </tr>
                <tr>
                    <td><strong>⚗️ pH Level</strong></td>
                    <td>${payload.ph.toFixed(1)}</td>
                    <td><span class="badge ${phStatus === 'Neutral' ? 'high' : 'medium'}">${phStatus.toUpperCase()}</span></td>
                    <td>${data.ideal.ph || '6.5'}</td>
                </tr>
            `;
        }
        
        if (reportResultBlock) {
            reportResultBlock.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }
    })
    .catch(err => {
        console.error("Error updating report recommendation:", err);
    });
}
