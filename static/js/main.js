// Global State
let currentTab = 'overview';
let explorerPageState = {
    search: '',
    geography: '',
    gender: '',
    ageGroup: '',
    riskLevel: '',
    page: 1,
    perPage: 10
};
let performanceData = null; // Stored metrics data

// DOM Elements & Event Listeners
document.addEventListener('DOMContentLoaded', () => {
    initApp();
    setupNavigation();
    setupFilters();
    setupPredictor();
});

// App Initialization
function initApp() {
    // Load overview stats initially
    fetchOverview();
}

// Navigation & Tab Switching
function setupNavigation() {
    const menuItems = document.querySelectorAll('.menu-item');
    const pageTitle = document.getElementById('page-title');
    const pageSubtitle = document.getElementById('page-subtitle');
    
    const pageTitles = {
        'overview': { title: 'Executive Overview', subtitle: 'High-level customer metrics and churn summary' },
        'explorer': { title: 'Customer Explorer', subtitle: 'Search, filter, and inspect bank accounts' },
        'analytics': { title: 'Churn Analytics', subtitle: 'Visual analysis of churn factors and distributions' },
        'predictor': { title: 'Risk Prediction Center', subtitle: 'Estimate individual customer churn probability using ML' },
        'insights': { title: 'Business Insights', subtitle: 'Data-driven intelligence findings from the bank accounts' },
        'performance': { title: 'Model Performance', subtitle: 'Evaluation metrics, ROC comparison, and confusion matrices' }
    };

    menuItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const targetTab = item.getAttribute('data-tab');
            
            // Update Active Menu
            menuItems.forEach(mi => mi.classList.remove('active'));
            item.classList.add('active');
            
            // Update Tab Visibility
            document.querySelectorAll('.tab-panel').forEach(panel => panel.classList.remove('active'));
            document.getElementById(`tab-${targetTab}`).classList.add('active');
            
            // Update Headers
            pageTitle.innerText = pageTitles[targetTab].title;
            pageSubtitle.innerText = pageTitles[targetTab].subtitle;
            
            currentTab = targetTab;
            
            // Load Tab Data
            loadTabData(targetTab);
        });
    });
}

function loadTabData(tab) {
    if (tab === 'overview') {
        fetchOverview();
    } else if (tab === 'explorer') {
        fetchExplorer();
    } else if (tab === 'analytics') {
        fetchAnalytics();
    } else if (tab === 'insights') {
        fetchInsights();
    } else if (tab === 'performance') {
        fetchPerformance();
    }
}

// 1. Overview API Loader
function fetchOverview() {
    fetch('/api/overview')
        .then(res => res.json())
        .then(data => {
            if (data.error) return;
            
            // Format balances/numbers
            document.getElementById('kpi-total').innerText = Number(data.total_customers).toLocaleString();
            document.getElementById('kpi-churn-rate').innerText = `${data.churn_rate}%`;
            document.getElementById('kpi-churn-count').innerText = `${Number(data.churn_count).toLocaleString()} total churned`;
            
            document.getElementById('kpi-active').innerText = `${data.active_percentage}%`;
            document.getElementById('kpi-active-count').innerText = `${Number(data.active_count).toLocaleString()} active members`;
            
            document.getElementById('kpi-credit').innerText = data.avg_credit_score.toFixed(1);
            
            // Format currency
            document.getElementById('kpi-balance').innerText = new Intl.NumberFormat('en-US', {
                style: 'currency',
                currency: 'USD'
            }).format(data.avg_balance);
        })
        .catch(err => console.error("Error fetching overview stats:", err));

    // Get active model name
    fetch('/api/performance')
        .then(res => res.json())
        .then(data => {
            if (data.best_model_name) {
                document.getElementById('active-model-name').innerText = data.best_model_name;
            }
        })
        .catch(err => console.log("Best model check skipped:", err));
}

// 2. Customer Explorer API Loader & Filters
function setupFilters() {
    const applyBtn = document.getElementById('btn-apply-filters');
    const resetBtn = document.getElementById('btn-reset-filters');
    
    applyBtn.addEventListener('click', () => {
        explorerPageState.search = document.getElementById('filter-search').value;
        explorerPageState.geography = document.getElementById('filter-geography').value;
        explorerPageState.gender = document.getElementById('filter-gender').value;
        explorerPageState.ageGroup = document.getElementById('filter-age-group').value;
        explorerPageState.riskLevel = document.getElementById('filter-risk-level').value;
        explorerPageState.page = 1; // reset to page 1
        fetchExplorer();
    });
    
    resetBtn.addEventListener('click', () => {
        document.getElementById('filter-search').value = '';
        document.getElementById('filter-geography').value = '';
        document.getElementById('filter-gender').value = '';
        document.getElementById('filter-age-group').value = '';
        document.getElementById('filter-risk-level').value = '';
        
        explorerPageState = {
            search: '',
            geography: '',
            gender: '',
            ageGroup: '',
            riskLevel: '',
            page: 1,
            perPage: 10
        };
        fetchExplorer();
    });
    
    // Pagination event listeners
    document.getElementById('btn-prev-page').addEventListener('click', () => {
        if (explorerPageState.page > 1) {
            explorerPageState.page--;
            fetchExplorer();
        }
    });
    
    document.getElementById('btn-next-page').addEventListener('click', () => {
        explorerPageState.page++;
        fetchExplorer();
    });
}

function fetchExplorer() {
    const params = new URLSearchParams({
        search: explorerPageState.search,
        geography: explorerPageState.geography,
        gender: explorerPageState.gender,
        age_group: explorerPageState.ageGroup,
        risk_level: explorerPageState.riskLevel,
        page: explorerPageState.page,
        per_page: explorerPageState.perPage
    });
    
    const tableBody = document.querySelector('#customer-table tbody');
    tableBody.innerHTML = `<tr><td colspan="13" class="text-center"><i class="fa-solid fa-spinner fa-spin"></i> Querying accounts database...</td></tr>`;
    
    fetch(`/api/explore?${params.toString()}`)
        .then(res => res.json())
        .then(data => {
            tableBody.innerHTML = '';
            
            if (data.customers.length === 0) {
                tableBody.innerHTML = `<tr><td colspan="13" class="text-center text-muted">No customer records match the criteria.</td></tr>`;
                document.getElementById('table-results-count').innerText = "Showing 0 records";
                document.getElementById('page-indicator').innerText = "Page 1 of 1";
                document.getElementById('btn-prev-page').disabled = true;
                document.getElementById('btn-next-page').disabled = true;
                return;
            }
            
            data.customers.forEach(cust => {
                const tr = document.createElement('tr');
                
                // Badges/Formats
                const activeIcon = cust.IsActiveMember === 1 
                    ? `<span class="badge badge-success"><i class="fa-solid fa-circle-check"></i> Active</span>` 
                    : `<span class="badge badge-outline"><i class="fa-solid fa-circle-minus"></i> Inactive</span>`;
                    
                const currencyBalance = new Intl.NumberFormat('en-US', {
                    style: 'currency',
                    currency: 'USD',
                    maximumFractionDigits: 0
                }).format(cust.Balance);
                
                const currencySalary = new Intl.NumberFormat('en-US', {
                    style: 'currency',
                    currency: 'USD',
                    maximumFractionDigits: 0
                }).format(cust.EstimatedSalary);
                
                let riskBadge = '';
                if (cust.RiskLevel === 'Low') {
                    riskBadge = `<span class="badge badge-success">Low</span>`;
                } else if (cust.RiskLevel === 'Medium') {
                    riskBadge = `<span class="badge badge-warning">Medium</span>`;
                } else {
                    riskBadge = `<span class="badge badge-danger">High</span>`;
                }
                
                // Exited status helper
                const exitStyle = cust.Exited === 1 ? 'text-danger bold' : '';
                const exitLabel = cust.Exited === 1 ? 'Yes' : 'No';
                
                tr.innerHTML = `
                    <td>${cust.CustomerId}</td>
                    <td class="${exitStyle}">${cust.Surname}</td>
                    <td>${cust.CreditScore}</td>
                    <td>${cust.Geography}</td>
                    <td>${cust.Gender}</td>
                    <td>${cust.Age}</td>
                    <td>${cust.Tenure}</td>
                    <td>${currencyBalance}</td>
                    <td>${cust.NumOfProducts}</td>
                    <td>${activeIcon}</td>
                    <td>${currencySalary}</td>
                    <td class="bold">${cust.ChurnProbability}%</td>
                    <td>${riskBadge}</td>
                `;
                tableBody.appendChild(tr);
            });
            
            // Pagination controls
            const startRecord = (data.current_page - 1) * data.per_page + 1;
            const endRecord = Math.min(startRecord + data.customers.length - 1, data.total_customers);
            
            document.getElementById('table-results-count').innerText = 
                `Showing ${startRecord}-${endRecord} of ${data.total_customers.toLocaleString()} records`;
            document.getElementById('page-indicator').innerText = 
                `Page ${data.current_page} of ${data.total_pages}`;
                
            document.getElementById('btn-prev-page').disabled = data.current_page === 1;
            document.getElementById('btn-next-page').disabled = data.current_page === data.total_pages;
        })
        .catch(err => {
            console.error("Error loading explorer records:", err);
            tableBody.innerHTML = `<tr><td colspan="13" class="text-center text-danger">Database error occurred. Please refresh.</td></tr>`;
        });
}

// 3. Churn Analytics Chart Generators
function fetchAnalytics() {
    fetch('/api/analytics')
        .then(res => res.json())
        .then(data => {
            renderDistributionChart(data.churn_distribution);
            renderRateBarChart('chart-geography', data.churn_by_geography, 'Geography', '#2563EB');
            renderRateBarChart('chart-gender', data.churn_by_gender, 'Gender', '#10B981');
            renderRateBarChart('chart-age', data.churn_by_age, 'Age Group', '#F59E0B');
            renderRateBarChart('chart-products', data.churn_by_products, 'Product Count', '#8B5CF6');
            renderRateBarChart('chart-activity', data.churn_by_activity, 'Activity Status', '#EF4444');
        })
        .catch(err => console.error("Error loading analytics:", err));
}

function renderDistributionChart(dist) {
    const values = Object.values(dist);
    const labels = Object.keys(dist);
    
    const trace = {
        values: values,
        labels: labels,
        type: 'pie',
        hole: 0.4,
        marker: {
            colors: ['#2563EB', '#EF4444']
        },
        textinfo: 'percent+label',
        hoverinfo: 'label+value'
    };
    
    const layout = {
        margin: { t: 20, b: 20, l: 20, r: 20 },
        height: 290,
        showlegend: true,
        legend: { orientation: 'h', y: -0.1 },
        font: { family: 'Inter' }
    };
    
    const config = { responsive: true, displayModeBar: false };
    Plotly.newPlot('chart-distribution', [trace], layout, config);
}

function renderRateBarChart(elementId, dataObj, xAxisTitle, barColor) {
    const trace = {
        x: dataObj.categories,
        y: dataObj.churn_rates,
        type: 'bar',
        text: dataObj.churn_rates.map(rate => `${rate}%`),
        textposition: 'auto',
        marker: {
            color: barColor,
            opacity: 0.85
        },
        hovertemplate: `<b>Category:</b> %{x}<br><b>Churn Rate:</b> %{y}%<extra></extra>`
    };
    
    const layout = {
        margin: { t: 20, b: 40, l: 50, r: 20 },
        height: 290,
        font: { family: 'Inter', size: 11 },
        xaxis: {
            title: xAxisTitle,
            gridcolor: '#F1F5F9'
        },
        yaxis: {
            title: 'Churn Rate (%)',
            ticksuffix: '%',
            gridcolor: '#F1F5F9',
            zeroline: true,
            zerolinecolor: '#E2E8F0'
        },
        plot_bgcolor: 'transparent',
        paper_bgcolor: 'transparent'
    };
    
    const config = { responsive: true, displayModeBar: false };
    Plotly.newPlot(elementId, [trace], layout, config);
}

// 4. Risk Prediction Center Handlers
function setupPredictor() {
    const form = document.getElementById('prediction-form');
    
    // Synchronize number inputs and range sliders
    const syncSliders = document.querySelectorAll('.slider-sync');
    syncSliders.forEach(slider => {
        const targetId = slider.id.replace('range-', 'pred-');
        const numInput = document.getElementById(targetId);
        
        slider.addEventListener('input', () => {
            numInput.value = slider.value;
        });
        
        numInput.addEventListener('input', () => {
            slider.value = numInput.value;
        });
    });
    
    form.addEventListener('submit', (e) => {
        e.preventDefault();
        
        // Disable predict button loading status
        const submitBtn = document.getElementById('btn-predict');
        const originalBtnText = submitBtn.innerHTML;
        submitBtn.disabled = true;
        submitBtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Processing...`;
        
        const payload = {
            CreditScore: parseFloat(document.getElementById('pred-credit-score').value),
            Age: parseFloat(document.getElementById('pred-age').value),
            Geography: document.getElementById('pred-geography').value,
            Gender: document.getElementById('pred-gender').value,
            Balance: parseFloat(document.getElementById('pred-balance').value),
            EstimatedSalary: parseFloat(document.getElementById('pred-estimated-salary').value),
            NumOfProducts: parseFloat(document.getElementById('pred-products').value),
            Tenure: parseFloat(document.getElementById('pred-tenure').value),
            HasCrCard: parseInt(document.getElementById('pred-has-card').value),
            IsActiveMember: parseInt(document.getElementById('pred-active-member').value)
        };
        
        fetch('/api/predict', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        })
        .then(res => res.json())
        .then(data => {
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalBtnText;
            
            if (data.error) {
                alert(`Prediction error: ${data.error}`);
                return;
            }
            
            // Render Result
            document.getElementById('result-initial-state').classList.add('hidden');
            const activeState = document.getElementById('result-active-state');
            const resultCard = document.getElementById('prediction-result-card');
            
            activeState.classList.remove('hidden');
            
            // Prob and styling
            const prob = data.churn_probability;
            const probElem = document.getElementById('result-probability');
            probElem.innerText = `${prob.toFixed(1)}%`;
            
            const riskBadge = document.getElementById('result-risk-badge');
            riskBadge.innerText = data.risk_category;
            
            // Reset color themes
            riskBadge.className = 'badge';
            probElem.className = 'risk-probability';
            resultCard.className = 'card grid-2-5 result-card';
            
            if (data.risk_category === 'Low Risk') {
                riskBadge.classList.add('badge-success');
                probElem.style.color = 'var(--success-color)';
            } else if (data.risk_category === 'Medium Risk') {
                riskBadge.classList.add('badge-warning');
                probElem.style.color = 'var(--warning-color)';
            } else {
                riskBadge.classList.add('badge-danger');
                probElem.style.color = 'var(--danger-color)';
                resultCard.classList.add('prediction-result-danger'); // triggers red borders/bg recommendations
            }
            
            document.getElementById('result-confidence').innerText = `${data.confidence_score.toFixed(1)}%`;
            
            // Engineered Segments
            document.getElementById('ef-age').innerText = data.engineered_features.age_group;
            document.getElementById('ef-balance').innerText = data.engineered_features.balance_category;
            document.getElementById('ef-value').innerText = data.engineered_features.value_segment;
            document.getElementById('ef-activity').innerText = data.engineered_features.activity_level;
            
            // Recommendations list
            const recsList = document.getElementById('result-recommendations');
            recsList.innerHTML = '';
            data.recommendations.forEach(rec => {
                const li = document.createElement('li');
                li.innerText = rec;
                recsList.appendChild(li);
            });
        })
        .catch(err => {
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalBtnText;
            console.error("Predictor Error:", err);
            alert("Connection error to predictor server.");
        });
    });
}

// 5. Business Insights API Loader
function fetchInsights() {
    const listContainer = document.getElementById('insights-list');
    
    fetch('/api/insights')
        .then(res => res.json())
        .then(data => {
            listContainer.innerHTML = '';
            
            data.forEach(item => {
                const div = document.createElement('div');
                div.className = 'insight-item';
                
                let iconClass = 'fa-solid ';
                if (item.type === 'danger') {
                    iconClass += 'fa-triangle-exclamation';
                } else if (item.type === 'warning') {
                    iconClass += 'fa-triangle-exclamation';
                } else {
                    iconClass += 'fa-circle-info';
                }
                
                div.innerHTML = `
                    <div class="insight-icon-wrapper ${item.type}">
                        <i class="${iconClass}"></i>
                    </div>
                    <div class="insight-content">
                        <span class="insight-title">${item.title}</span>
                        <p class="insight-desc">${item.observation}</p>
                        <p class="insight-details">${item.details}</p>
                    </div>
                `;
                listContainer.appendChild(div);
            });
        })
        .catch(err => {
            console.error("Error loading insights:", err);
            listContainer.innerHTML = `<div class="card card-body text-center text-danger">Unable to load insights right now.</div>`;
        });
}

// 6. Model Performance Dashboard Loader
function fetchPerformance() {
    if (performanceData) {
        // Already loaded, just render
        renderPerformanceDashboard();
        return;
    }
    
    const tableBody = document.querySelector('#metrics-table tbody');
    tableBody.innerHTML = `<tr><td colspan="7" class="text-center"><i class="fa-solid fa-spinner fa-spin"></i> Retrieving model performance metrics...</td></tr>`;
    
    fetch('/api/performance')
        .then(res => res.json())
        .then(data => {
            performanceData = data;
            renderPerformanceDashboard();
        })
        .catch(err => {
            console.error("Error loading performance:", err);
            tableBody.innerHTML = `<tr><td colspan="7" class="text-center text-danger">Failed to load performance metrics from back-end.</td></tr>`;
        });
}

function renderPerformanceDashboard() {
    const tableBody = document.querySelector('#metrics-table tbody');
    tableBody.innerHTML = '';
    
    const models = ["Logistic Regression", "Random Forest", "Gradient Boosting", "XGBoost"];
    const bestModel = performanceData.best_model_name;
    
    models.forEach(mName => {
        const item = performanceData[mName];
        if (!item) return;
        
        const tr = document.createElement('tr');
        const isBest = mName === bestModel;
        
        const statusBadge = isBest 
            ? `<span class="badge badge-success"><i class="fa-solid fa-star"></i> Loaded Model</span>`
            : `<span class="badge badge-outline">Candidate</span>`;
            
        const isBestStyle = isBest ? 'background-color: #EFF6FF; font-weight: 600;' : '';
        
        tr.style = isBestStyle;
        tr.innerHTML = `
            <td><strong class="text-blue">${mName}</strong></td>
            <td>${(item.metrics.accuracy * 100).toFixed(2)}%</td>
            <td>${(item.metrics.precision * 100).toFixed(2)}%</td>
            <td>${(item.metrics.recall * 100).toFixed(2)}%</td>
            <td>${(item.metrics.f1_score * 100).toFixed(2)}%</td>
            <td>${(item.metrics.roc_auc * 100).toFixed(2)}%</td>
            <td>${statusBadge}</td>
        `;
        tableBody.appendChild(tr);
    });
    
    // Render ROC Curves comparison
    renderRocCurveComparison();
    
    // Render Feature Importances for the best model
    renderFeatureImportance(bestModel);
    
    // Setup confusion matrix tab buttons and render default (best model)
    setupConfusionMatrixTabs(bestModel);
    renderConfusionMatrix(bestModel);
}

function renderRocCurveComparison() {
    const traces = [];
    const models = ["Logistic Regression", "Random Forest", "Gradient Boosting", "XGBoost"];
    const colors = {
        "Logistic Regression": "#94A3B8", // gray
        "Random Forest": "#10B981",       // green
        "Gradient Boosting": "#2563EB",   // primary blue
        "XGBoost": "#EF4444"              // red
    };
    
    models.forEach(mName => {
        const item = performanceData[mName];
        if (!item) return;
        
        traces.push({
            x: item.roc_curve.fpr,
            y: item.roc_curve.tpr,
            mode: 'lines',
            name: mName,
            line: {
                color: colors[mName],
                width: mName === performanceData.best_model_name ? 3 : 1.5
            }
        });
    });
    
    // Add reference line
    traces.push({
        x: [0, 1],
        y: [0, 1],
        mode: 'lines',
        name: 'Random Baseline',
        line: {
            color: '#CBD5E1',
            dash: 'dash',
            width: 1.5
        }
    });
    
    const layout = {
        xaxis: { title: 'False Positive Rate (FPR)', gridcolor: '#F1F5F9' },
        yaxis: { title: 'True Positive Rate (TPR)', gridcolor: '#F1F5F9' },
        margin: { t: 20, b: 40, l: 50, r: 20 },
        height: 330,
        legend: { orientation: 'h', y: -0.2 },
        plot_bgcolor: 'transparent',
        paper_bgcolor: 'transparent',
        font: { family: 'Inter' }
    };
    
    Plotly.newPlot('chart-roc', traces, layout, { responsive: true, displayModeBar: false });
}

function renderFeatureImportance(modelName) {
    const item = performanceData[modelName];
    if (!item || !item.feature_importance) return;
    
    // Extract & Sort feature importances (take top 10)
    const sorted = [...item.feature_importance]
        .sort((a, b) => a.importance - b.importance) // sort ascending for horizontal bar chart
        .slice(-10); // get last 10 (highest)
        
    const xVals = sorted.map(d => d.importance);
    const yVals = sorted.map(d => formatFeatureName(d.feature));
    
    const trace = {
        x: xVals,
        y: yVals,
        type: 'bar',
        orientation: 'h',
        marker: {
            color: '#2563EB',
            opacity: 0.85
        },
        hovertemplate: `<b>Feature:</b> %{y}<br><b>Importance Score:</b> %{x:.4f}<extra></extra>`
    };
    
    const layout = {
        margin: { t: 20, b: 40, l: 150, r: 20 },
        height: 330,
        font: { family: 'Inter', size: 10 },
        xaxis: { title: 'Relative Importance Score', gridcolor: '#F1F5F9' },
        yaxis: { gridcolor: 'transparent' },
        plot_bgcolor: 'transparent',
        paper_bgcolor: 'transparent'
    };
    
    Plotly.newPlot('chart-importance', [trace], layout, { responsive: true, displayModeBar: false });
}

function setupConfusionMatrixTabs(bestModel) {
    const buttons = document.querySelectorAll('.cm-tab-btn');
    buttons.forEach(btn => {
        const mName = btn.getAttribute('data-model');
        
        // Activate best model button by default
        if (mName === bestModel) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
        
        btn.addEventListener('click', () => {
            buttons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            renderConfusionMatrix(mName);
        });
    });
}

function renderConfusionMatrix(modelName) {
    const item = performanceData[modelName];
    if (!item || !item.confusion_matrix) return;
    
    const cm = item.confusion_matrix;
    
    // Animate numbers setting
    animateNumber('cm-tn', cm.tn);
    animateNumber('cm-fp', cm.fp);
    animateNumber('cm-fn', cm.fn);
    animateNumber('cm-tp', cm.tp);
}

// Helpers
function formatFeatureName(name) {
    // Human-friendly representation of raw feature names
    return name
        .replace('Geography_', 'Region: ')
        .replace('Gender_', 'Gender: ')
        .replace('AgeGroup_', 'Age Group: ')
        .replace('BalanceCategory_', 'Balance: ')
        .replace('CustomerValueSegment_', 'Value Segment: ')
        .replace('less_than_', '<')
        .replace('greater_than_', '>')
        .replace('_plus', '+')
        .replace('_to_', '-')
        .replace('_', ' ');
}

function animateNumber(elementId, targetVal) {
    const elem = document.getElementById(elementId);
    let current = 0;
    const increment = Math.ceil(targetVal / 20); // 20 frames
    const interval = setInterval(() => {
        current += increment;
        if (current >= targetVal) {
            elem.innerText = targetVal.toLocaleString();
            clearInterval(interval);
        } else {
            elem.innerText = current.toLocaleString();
        }
    }, 15);
}
