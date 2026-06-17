/* FoodShare AI - Core Application Logic */

const API_BASE = ""; // Relative URL handles proxying cleanly

// Session Management
document.addEventListener("DOMContentLoaded", () => {
    updateNavigation();
    initPageSpecificLogic();
});

function getUserSession() {
    const userStr = localStorage.getItem("foodshare_session");
    if (!userStr) return null;
    try {
        return JSON.parse(userStr);
    } catch (e) {
        return null;
    }
}

function setUserSession(user) {
    localStorage.setItem("foodshare_session", JSON.stringify(user));
    updateNavigation();
}

function clearUserSession() {
    localStorage.removeItem("foodshare_session");
    updateNavigation();
    window.location.href = "index.html";
}

function updateNavigation() {
    const session = getUserSession();
    const userNavDiv = document.getElementById("user-nav-section");
    if (!userNavDiv) return;
    
    if (session) {
        const isDonor = session.role === "donor";
        userNavDiv.innerHTML = `
            <div class="user-badge">
                <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-user"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
                <span>${session.name} (${isDonor ? 'Donor' : 'NGO'})</span>
            </div>
            <a href="${isDonor ? 'donor.html' : 'receiver.html'}" class="btn btn-secondary">Dashboard</a>
            <button onclick="clearUserSession()" class="btn btn-outline">Logout</button>
        `;
    } else {
        userNavDiv.innerHTML = `
            <a href="dashboard.html" class="nav-link">Public Dashboard</a>
            <a href="reports.html" class="nav-link">Reports</a>
            <a href="login.html" class="btn btn-primary">Login / Register</a>
        `;
    }
}

// Route to correct dashboard or redirect guests
function protectRoute(requiredRole = null) {
    const session = getUserSession();
    if (!session) {
        window.location.href = "login.html";
        return false;
    }
    if (requiredRole && session.role !== requiredRole) {
        window.location.href = session.role === "donor" ? "donor.html" : "receiver.html";
        return false;
    }
    return true;
}

// Page Specific Initializers
function initPageSpecificLogic() {
    const path = window.location.pathname;
    const pageName = path.substring(path.lastIndexOf("/") + 1);

    if (pageName === "index.html" || pageName === "") {
        loadPublicStats();
    } else if (pageName === "login.html") {
        initLoginRegisterForms();
    } else if (pageName === "donor.html") {
        if (protectRoute("donor")) {
            loadDonorDashboard();
            initDonationForm();
        }
    } else if (pageName === "receiver.html") {
        if (protectRoute("receiver")) {
            loadReceiverDashboard();
            initFilters();
        }
    } else if (pageName === "dashboard.html") {
        loadPlatformMetrics();
    } else if (pageName === "reports.html") {
        loadReportsPage();
    }
}

// 1. Home / Index Page Stats
async function loadPublicStats() {
    try {
        const res = await fetch(`${API_BASE}/api/reports/stats`);
        const stats = await res.json();
        
        document.getElementById("stat-total-donations").innerText = stats.total_donations || 0;
        document.getElementById("stat-collected-donations").innerText = stats.collected_donations || 0;
        document.getElementById("stat-total-waste").innerText = (stats.total_waste_saved_kg || 0) + " kg";
        document.getElementById("stat-meals-provided").innerText = stats.meals_provided || 0;
    } catch (e) {
        console.error("Failed to load statistics: ", e);
    }
}

// 2. Authentication forms setup
function initLoginRegisterForms() {
    // Tab switching
    const donorTab = document.getElementById("donor-tab-btn");
    const receiverTab = document.getElementById("receiver-tab-btn");
    const donorFormSec = document.getElementById("donor-form-section");
    const receiverFormSec = document.getElementById("receiver-form-section");

    if (donorTab && receiverTab) {
        donorTab.addEventListener("click", () => {
            donorTab.classList.add("active");
            receiverTab.classList.remove("active");
            donorFormSec.style.display = "block";
            receiverFormSec.style.display = "none";
        });
        receiverTab.addEventListener("click", () => {
            receiverTab.classList.add("active");
            donorTab.classList.remove("active");
            receiverFormSec.style.display = "block";
            donorFormSec.style.display = "none";
        });
    }

    // Donor Signup
    const donorRegForm = document.getElementById("donor-reg-form");
    if (donorRegForm) {
        donorRegForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const data = {
                name: document.getElementById("d-reg-name").value,
                email: document.getElementById("d-reg-email").value,
                password: document.getElementById("d-reg-pass").value,
                address: document.getElementById("d-reg-address").value,
                contact: document.getElementById("d-reg-contact").value
            };
            
            try {
                const res = await fetch(`${API_BASE}/api/register/donor`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(data)
                });
                const result = await res.json();
                
                showToast(result.message, result.success);
                if (result.success) {
                    donorRegForm.reset();
                    // Swap to login form
                    document.getElementById("d-login-email").value = data.email;
                }
            } catch (err) {
                showToast("Request failed. Is the server running?", false);
            }
        });
    }

    // Donor Login
    const donorLoginForm = document.getElementById("donor-login-form");
    if (donorLoginForm) {
        donorLoginForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const data = {
                email: document.getElementById("d-login-email").value,
                password: document.getElementById("d-login-pass").value
            };
            
            try {
                const res = await fetch(`${API_BASE}/api/login/donor`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(data)
                });
                const result = await res.json();
                
                showToast(result.success ? "Logged in successfully!" : result.message, result.success);
                if (result.success) {
                    setUserSession(result.user);
                    window.location.href = "donor.html";
                }
            } catch (err) {
                showToast("Login request failed.", false);
            }
        });
    }

    // Receiver Signup
    const recRegForm = document.getElementById("rec-reg-form");
    if (recRegForm) {
        recRegForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const data = {
                name: document.getElementById("r-reg-name").value,
                email: document.getElementById("r-reg-email").value,
                password: document.getElementById("r-reg-pass").value,
                org_type: document.getElementById("r-reg-type").value,
                address: document.getElementById("r-reg-address").value,
                contact: document.getElementById("r-reg-contact").value
            };
            
            try {
                const res = await fetch(`${API_BASE}/api/register/receiver`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(data)
                });
                const result = await res.json();
                
                showToast(result.message, result.success);
                if (result.success) {
                    recRegForm.reset();
                    document.getElementById("r-login-email").value = data.email;
                }
            } catch (err) {
                showToast("NGO Registration request failed.", false);
            }
        });
    }

    // Receiver Login
    const recLoginForm = document.getElementById("rec-login-form");
    if (recLoginForm) {
        recLoginForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const data = {
                email: document.getElementById("r-login-email").value,
                password: document.getElementById("r-login-pass").value
            };
            
            try {
                const res = await fetch(`${API_BASE}/api/login/receiver`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(data)
                });
                const result = await res.json();
                
                showToast(result.success ? "NGO logged in successfully!" : result.message, result.success);
                if (result.success) {
                    setUserSession(result.user);
                    window.location.href = "receiver.html";
                }
            } catch (err) {
                showToast("Login request failed.", false);
            }
        });
    }
}

// 3. Donor Dashboard Actions
async function loadDonorDashboard() {
    const session = getUserSession();
    if (!session) return;
    
    // Set greeting text
    document.getElementById("donor-greeting").innerText = `Welcome back, ${session.name}!`;

    try {
        const res = await fetch(`${API_BASE}/api/donations/donor?id=${session.id}`);
        const list = await res.json();
        
        const tbody = document.getElementById("donor-history-tbody");
        if (!tbody) return;
        
        tbody.innerHTML = "";
        
        if (list.length === 0) {
            tbody.innerHTML = `<tr><td colspan="7" class="text-center" style="text-align: center; color: var(--text-muted); py: 2rem;">No donations registered yet. Use the sidebar to log a new meal rescue!</td></tr>`;
            return;
        }
        
        list.forEach(item => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td style="font-weight: 600;">${item.food_name}</td>
                <td><span class="badge ${item.category === 'Veg' ? 'badge-veg' : 'badge-nonveg'}">${item.category}</span></td>
                <td style="font-weight: 500;">${item.quantity} kg</td>
                <td style="font-family: var(--font-mono); font-size: 0.85rem;">${item.expiry_time}</td>
                <td>${item.pickup_location}</td>
                <td>
                    <span class="badge badge-${item.status.toLowerCase()}">${item.status}</span>
                </td>
                <td style="color: var(--text-muted); font-size: 0.85rem;">${item.created_at}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error(e);
    }
}

function initDonationForm() {
    const form = document.getElementById("donate-food-form");
    if (!form) return;
    
    // Prep default expiry hours standard: tomorrow
    const defaultExp = new Date();
    defaultExp.setHours(defaultExp.getHours() + 12);
    const defaultISO = defaultExp.toISOString().slice(0, 16).replace("T", " ");
    
    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const session = getUserSession();
        
        const expTimeRaw = document.getElementById("food-expiry").value; // YYYY-MM-DDTHH:MM
        const expiryFormatted = expTimeRaw.replace("T", " ");
        
        const data = {
            donor_id: session.id,
            food_name: document.getElementById("food-name").value,
            category: document.getElementById("food-category").value,
            quantity: document.getElementById("food-quantity").value,
            expiry_time: expiryFormatted,
            pickup_location: document.getElementById("food-pickup").value,
            contact_number: document.getElementById("food-phone").value
        };
        
        try {
            const res = await fetch(`${API_BASE}/api/donate`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(data)
            });
            const result = await res.json();
            
            showToast(result.message, result.success);
            if (result.success) {
                form.reset();
                loadDonorDashboard();
            }
        } catch (err) {
            showToast("Failed to submit donation.", false);
        }
    });
}

// 4. Receiver/NGO Dashboard Logic
async function loadReceiverDashboard(filters = {}) {
    const session = getUserSession();
    if (!session) return;
    
    document.getElementById("receiver-greeting").innerText = `NGO Portal: ${session.name}`;

    try {
        // Fetch recommendations (AI prioritiy score!)
        let recUrl = `${API_BASE}/api/recommendations?receiver_id=${session.id}`;
        const recRes = await fetch(recUrl);
        const aiItems = await recRes.json();
        
        // Render AI Recommended listings (Smart Feed)
        const feedContainer = document.getElementById("ai-recommendations-list");
        if (feedContainer) {
            feedContainer.innerHTML = "";
            
            if (aiItems.length === 0) {
                feedContainer.innerHTML = `
                    <div style="grid-column: span 3; text-align: center; padding: 2rem; color: var(--text-muted);" class="card">
                        No priority AI suggestions. All food matches are claimed or expired!
                    </div>
                `;
            } else {
                // Take top 3 highest priority recommendations for the top banner feed
                aiItems.slice(0, 3).forEach(item => {
                    const score = item.priority_score;
                    const b = item.breakdown;
                    
                    const div = document.createElement("div");
                    div.className = "card card-interactive";
                    div.style.border = "2px solid rgba(16, 185, 129, 0.3)";
                    div.innerHTML = `
                        <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 0.75rem;">
                            <span class="ai-badge">★ AI Match ${score}%</span>
                            <span class="badge ${item.category === 'Veg' ? 'badge-veg' : 'badge-nonveg'}">${item.category}</span>
                        </div>
                        <h3 style="margin-bottom: 0.5rem; font-size: 1.15rem; color: var(--text-main);">${item.food_name}</h3>
                        <p style="font-size: 0.85rem; color: var(--text-muted); margin-bottom: 0.75rem;">
                            <strong>Donor:</strong> ${item.donor_name}<br>
                            <strong>Quantity:</strong> ${item.quantity} kg<br>
                            <strong>Location:</strong> ${item.pickup_location}<br>
                            <span style="color: #b45309; font-weight: 600;"><svg style="display:inline; width:14px; height:14px;" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-hourglass"><path d="M5 2h14"/><path d="M5 22h14"/><path d="M19 2a7 7 0 0 1-14 0"/><path d="M5 22a7 7 0 0 1 14 0"/><path d="M12 12v3"/></svg> Expiring in ${b.hours_left} hrs</span>
                        </p>
                        <div class="priority-meter" style="margin-bottom: 1rem;">
                            <div class="priority-bar-outer">
                                <div class="priority-bar-inner" style="width: ${score}%;"></div>
                            </div>
                            <span style="font-size: 0.8rem; font-weight: 700; color: var(--primary-hover);">${score}/100</span>
                        </div>
                        <button onclick="requestDonation(${item.id})" class="btn btn-primary w-full" style="width: 100%;">
                            Claim Food Rescue
                        </button>
                    `;
                    feedContainer.appendChild(div);
                });
            }
        }
        
        // Load comprehensive listing matching optional search/filters
        let listUrl = `${API_BASE}/api/donations/receiver?`;
        if (filters.search) listUrl += `search=${encodeURIComponent(filters.search)}&`;
        if (filters.category) listUrl += `category=${encodeURIComponent(filters.category)}&`;
        if (filters.quantity) listUrl += `quantity=${encodeURIComponent(filters.quantity)}&`;
        if (filters.location) listUrl += `location=${encodeURIComponent(filters.location)}&`;
        
        const listRes = await fetch(listUrl);
        const searchItems = await listRes.json();
        
        const searchGrid = document.getElementById("search-results-grid");
        if (searchGrid) {
            searchGrid.innerHTML = "";
            if (searchItems.length === 0) {
                searchGrid.innerHTML = `
                    <div style="grid-column: span 3; text-align: center; padding: 3rem; color: var(--text-muted);" class="card">
                        No food listings match your selected search or filter coordinates.
                    </div>
                `;
            } else {
                searchItems.forEach(item => {
                    const isClaimed = item.status === "Requested";
                    
                    const div = document.createElement("div");
                    div.className = "card card-interactive";
                    div.innerHTML = `
                        <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 0.75rem;">
                            <span class="badge ${item.category === 'Veg' ? 'badge-veg' : 'badge-nonveg'}">${item.category}</span>
                            <span class="badge badge-${item.status.toLowerCase()}">${item.status}</span>
                        </div>
                        <h3 style="margin-bottom: 0.5rem; font-size: 1.15rem;">${item.food_name}</h3>
                        <p style="font-size: 0.85rem; color: var(--text-muted); margin-bottom: 1rem;">
                            <strong>Donor:</strong> ${item.donor_name}<br>
                            <strong>Quantity:</strong> ${item.quantity} kg<br>
                            <strong>Expires:</strong> <span style="font-family: var(--font-mono);">${item.expiry_time}</span><br>
                            <strong>Pickup:</strong> ${item.pickup_location}<br>
                            <strong>Phone:</strong> ${item.contact_number}
                        </p>
                        <button onclick="requestDonation(${item.id})" class="btn ${isClaimed ? 'btn-outline' : 'btn-primary'}" style="width: 100%;" ${isClaimed ? 'disabled' : ''}>
                            ${isClaimed ? 'Requested / Pending' : 'Request Food'}
                        </button>
                    `;
                    searchGrid.appendChild(div);
                });
            }
        }
        
        // Load claims lists for the current Receiver
        await loadReceiverClaimsTab(session.id);
        
    } catch (err) {
        console.error("NGO dashboard load error: ", err);
    }
}

async function loadReceiverClaimsTab(receiverId) {
    try {
        const res = await fetch(`${API_BASE}/api/requests?receiver_id=${receiverId}`);
        const requests = await res.json();
        
        const claimsTbody = document.getElementById("receiver-claims-tbody");
        if (!claimsTbody) return;
        
        claimsTbody.innerHTML = "";
        if (requests.length === 0) {
            claimsTbody.innerHTML = `<tr><td colspan="7" style="text-align: center; padding: 2rem; color: var(--text-muted);">No rescue claims filed. Use the directory above to request food!</td></tr>`;
            return;
        }
        
        requests.forEach(req => {
            const isPending = req.request_status === "Pending";
            
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td style="font-weight: 600;">${req.food_name}</td>
                <td><span class="badge ${req.category === 'Veg' ? 'badge-veg' : 'badge-nonveg'}">${req.category}</span></td>
                <td style="font-weight: 500;">${req.quantity} kg</td>
                <td>${req.donor_name}</td>
                <td>${req.pickup_location}</td>
                <td>
                    <span class="badge ${isPending ? 'badge-requested' : 'badge-collected'}">${req.request_status}</span>
                </td>
                <td style="text-align: right;">
                    ${isPending ? `
                        <button onclick="markCollectedPrompt(${req.request_id})" class="btn btn-secondary btn-sm" style="padding: 0.35rem 0.75rem; font-size: 0.8rem;">
                            ✔ Mark Collected
                        </button>
                    ` : `<span style="color: var(--primary-hover); font-weight: 600; font-size: 0.85rem;">✔ Rescued</span>`}
                </td>
            `;
            claimsTbody.appendChild(tr);
        });
    } catch (e) {
        console.error(e);
    }
}

// Interactive filter listeners
function initFilters() {
    const searchInp = document.getElementById("search-input");
    const categoryInp = document.getElementById("filter-category");
    const quantityInp = document.getElementById("filter-quantity");
    const locationInp = document.getElementById("filter-location");
    
    const triggerSearch = () => {
        const filters = {
            search: searchInp ? searchInp.value.trim() : "",
            category: categoryInp ? categoryInp.value : "",
            quantity: quantityInp ? quantityInp.value : "",
            location: locationInp ? locationInp.value.trim() : ""
        };
        loadReceiverDashboard(filters);
    };

    if (searchInp) searchInp.addEventListener("input", triggerSearch);
    if (categoryInp) categoryInp.addEventListener("change", triggerSearch);
    if (quantityInp) quantityInp.addEventListener("change", triggerSearch);
    if (locationInp) locationInp.addEventListener("input", triggerSearch);
}

// API Post claim
async function requestDonation(donationId) {
    const session = getUserSession();
    if (!session) return;
    
    try {
        const res = await fetch(`${API_BASE}/api/request`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                donation_id: donationId,
                receiver_id: session.id
            })
        });
        const result = await res.json();
        
        showToast(result.message, result.success);
        if (result.success) {
            loadReceiverDashboard();
        }
    } catch (e) {
        showToast("Claim request failed.", false);
    }
}

// Mark food item collected prompt
function markCollectedPrompt(requestId) {
    const feedback = prompt("Please enter collection feedback or remarks (e.g., 'Helped feed 50 orphans safely!'):");
    if (feedback === null) return; // cancelled
    
    completeMarkCollected(requestId, feedback);
}

async function completeMarkCollected(requestId, remarks) {
    try {
        const res = await fetch(`${API_BASE}/api/collect`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                request_id: requestId,
                remarks: remarks
            })
        });
        const result = await res.json();
        
        showToast(result.message, result.success);
        if (result.success) {
            loadReceiverDashboard();
        }
    } catch (e) {
        showToast("Collection complete action failed.", false);
    }
}


// 5. Public Stats page load
async function loadPlatformMetrics() {
    try {
        // Stats boxes
        const res = await fetch(`${API_BASE}/api/reports/stats`);
        const stats = await res.json();
        
        document.getElementById("dash-total-donations").innerText = stats.total_donations || 0;
        document.getElementById("dash-available-donations").innerText = stats.available_donations || 0;
        document.getElementById("dash-collected-donations").innerText = stats.collected_donations || 0;
        document.getElementById("dash-expired-donations").innerText = stats.expired_donations || 0;
        document.getElementById("dash-success-rate").innerText = (stats.success_rate || 0) + "%";
        document.getElementById("dash-waste").innerText = (stats.total_waste_saved_kg || 0) + " kg";
        document.getElementById("dash-meals").innerText = stats.meals_provided || 0;
        
        // Progress percentage loader
        const rateBar = document.getElementById("dash-success-rate-bar");
        if (rateBar) {
            rateBar.style.width = (stats.success_rate || 0) + "%";
        }
        
        // Load recent donations lists
        await loadRecentDonationsPublic();
    } catch (e) {
        console.error(e);
    }
}

async function loadRecentDonationsPublic() {
    try {
        const res = await fetch(`${API_BASE}/api/donations/receiver?availability=All`);
        const list = await res.json();
        
        const table = document.getElementById("recent-donations-tbody");
        if (!table) return;
        
        table.innerHTML = "";
        if (list.length === 0) {
            table.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-muted); py: 2rem;">No recent listings found. Check back later!</td></tr>`;
            return;
        }
        
        // Take 8 most recent
        list.slice(0, 8).forEach(item => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td style="font-weight: 600;">${item.food_name}</td>
                <td><span class="badge ${item.category === 'Veg' ? 'badge-veg' : 'badge-nonveg'}">${item.category}</span></td>
                <td style="font-weight:500;">${item.quantity} kg</td>
                <td>${item.donor_name}</td>
                <td><span class="badge badge-${item.status.toLowerCase()}">${item.status}</span></td>
                <td style="color:var(--text-muted); font-size: 0.85rem;">${item.created_at}</td>
            `;
            table.appendChild(tr);
        });
    } catch (e) {
        console.error(e);
    }
}


// 6. Reports Page load
async function loadReportsPage() {
    try {
        const statsRes = await fetch(`${API_BASE}/api/reports/stats`);
        const stats = await statsRes.json();
        
        // Core metrics
        document.getElementById("rep-waste-saved").innerText = (stats.total_waste_saved_kg || 0) + " kg";
        document.getElementById("rep-meals-provided").innerText = stats.meals_provided || 0;
        document.getElementById("rep-success-rate").innerText = (stats.success_rate || 0) + "%";
        
        // Running Daily report
        const dailyRes = await fetch(`${API_BASE}/api/reports/daily`);
        const dailyData = await dailyRes.json();
        const dailyTbody = document.getElementById("rep-daily-tbody");
        if (dailyTbody) {
            dailyTbody.innerHTML = "";
            if (dailyData.length === 0) {
                dailyTbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-muted); padding: 1.5rem;">No foods donated today yet.</td></tr>`;
            } else {
                dailyData.forEach(d => {
                    const tr = document.createElement("tr");
                    tr.innerHTML = `
                        <td style="font-weight: 600;">${d.food_name}</td>
                        <td>${d.donor_name}</td>
                        <td><span class="badge ${d.category === 'Veg' ? 'badge-veg' : 'badge-nonveg'}">${d.category}</span></td>
                        <td style="font-weight: 500;">${d.quantity} kg</td>
                        <td><span class="badge badge-${d.status.toLowerCase()}">${d.status}</span></td>
                        <td style="font-family: var(--font-mono); font-size: 0.85rem;">${d.created_at}</td>
                    `;
                    dailyTbody.appendChild(tr);
                });
            }
        }
        
        // Running Collection report
        const colRes = await fetch(`${API_BASE}/api/reports/collected`);
        const colData = await colRes.json();
        const colTbody = document.getElementById("rep-collected-tbody");
        if (colTbody) {
            colTbody.innerHTML = "";
            if (colData.length === 0) {
                colTbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-muted); padding: 1.5rem;">No entries in collection log yet.</td></tr>`;
            } else {
                colData.forEach(c => {
                    const tr = document.createElement("tr");
                    tr.innerHTML = `
                        <td style="font-weight:600;">${c.food_name}</td>
                        <td>${c.donor_name}</td>
                        <td>${c.receiver_name} <span style="font-size:0.75rem; color:var(--text-muted);">(${c.org_type})</span></td>
                        <td style="font-weight:500;">${c.quantity} kg</td>
                        <td style="font-size:0.85rem; color: #0284c7; font-weight:500;">${c.remarks || 'Collected carefully'}</td>
                        <td style="font-family: var(--font-mono); font-size: 0.85rem;">${c.collected_at}</td>
                    `;
                    colTbody.appendChild(tr);
                });
            }
        }
        
        // Running Expired waste report
        const expRes = await fetch(`${API_BASE}/api/reports/expired`);
        const expData = await expRes.json();
        const expTbody = document.getElementById("rep-expired-tbody");
        if (expTbody) {
            expTbody.innerHTML = "";
            if (expData.length === 0) {
                expTbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--primary-hover); padding: 1.5rem; font-weight: 600;">Fantastic! Zero food listings went to waste today. 100% rescue!</td></tr>`;
            } else {
                expData.forEach(e => {
                    const tr = document.createElement("tr");
                    tr.innerHTML = `
                        <td style="font-weight:600; color:#dc2626;">${e.food_name}</td>
                        <td>${e.donor_name}</td>
                        <td><span class="badge ${e.category === 'Veg' ? 'badge-veg' : 'badge-nonveg'}">${e.category}</span></td>
                        <td style="font-weight: 500; color: var(--text-muted);">${e.quantity} kg</td>
                        <td style="font-family: var(--font-mono); font-size: 0.85rem; color: #ef4444;">Expired at ${e.expiry_time}</td>
                    `;
                    expTbody.appendChild(tr);
                });
            }
        }

    } catch (e) {
        console.error("Failed to load reports page: ", e);
    }
}


// Toast Alerts helper
function showToast(message, isSuccess = true) {
    const prevToast = document.querySelector(".toast-popup");
    if (prevToast) prevToast.remove();

    const toast = document.createElement("div");
    toast.className = "toast-popup";
    toast.style.position = "fixed";
    toast.style.bottom = "2rem";
    toast.style.right = "2rem";
    toast.style.backgroundColor = isSuccess ? "#065f46" : "#991b1b";
    toast.style.color = "#ffffff";
    toast.style.padding = "0.75rem 1.25rem";
    toast.style.borderRadius = "0.5rem";
    toast.style.boxShadow = "0 10px 15px -3px rgb(0 0 0 / 0.3)";
    toast.style.zIndex = "9999";
    toast.style.display = "flex";
    toast.style.alignItems = "center";
    toast.style.gap = "0.5rem";
    toast.style.fontWeight = "600";
    toast.style.fontSize = "0.9rem";
    toast.style.transition = "all 0.3s ease-in-out";
    
    const icon = isSuccess ? "✔" : "❌";
    toast.innerHTML = `<span>${icon}</span> <span>${message}</span>`;
    
    document.body.appendChild(toast);
    
    // Auto clear
    setTimeout(() => {
        toast.style.opacity = "0";
        setTimeout(() => toast.remove(), 300);
    }, 4500);
}
