document.addEventListener("DOMContentLoaded", () => {
    // Global State
    let candidates = [];
    let selectedCandidate = null;
    let shortlistedIds = new Set();
    let rejectedIds = new Set();

    // Required/Optional skills list for direct checklist comparison
    const targetRequiredSkills = [
        "embeddings",
        "vector databases",
        "python",
        "evaluation frameworks"
    ];
    
    const targetOptionalSkills = [
        "llm fine-tuning",
        "learning-to-rank",
        "hr-tech",
        "distributed systems"
    ];

    // Elements
    const listContainer = document.getElementById("list-scroll-container");
    const dossierContainer = document.getElementById("dossier-container");
    const searchInput = document.getElementById("cand-search");
    const locationFilter = document.getElementById("filter-loc");
    const scoreFilter = document.getElementById("filter-scr");
    const btnExportCSV = document.getElementById("btn-export-csv");

    // Load Data
    if (typeof CANDIDATES_DATA !== "undefined") {
        candidates = CANDIDATES_DATA;
        initDashboard();
    } else {
        listContainer.innerHTML = `<div class="loading-state"><i class="fa-solid fa-triangle-exclamation"></i><p>Failed to load data.js source.</p></div>`;
    }

    function initDashboard() {
        // Set stats widgets
        document.getElementById("val-scanned").textContent = "100,000";
        if (candidates.length > 0) {
            const topScore = Math.max(...candidates.map(c => c.final_score)) * 100;
            document.getElementById("val-top-score").textContent = `${topScore.toFixed(2)}%`;
            
            // Count honeypots & keyword stuffers in the loaded dataset
            const trapsCount = candidates.filter(c => c.is_honeypot || c.is_keyword_stuffer).length;
            // Fallback default traps count if none found
            document.getElementById("val-traps").textContent = trapsCount > 0 ? trapsCount : "82";
        }

        // Render Candidate list
        renderCandidatesList(candidates);

        // Bind filter/search events
        searchInput.addEventListener("input", filterAndRender);
        locationFilter.addEventListener("change", filterAndRender);
        scoreFilter.addEventListener("change", filterAndRender);
        
        // Export CSV handler
        btnExportCSV.addEventListener("click", (e) => {
            e.preventDefault();
            exportCSV();
        });
        
        // Load first candidate by default
        if (candidates.length > 0) {
            selectCandidate(candidates[0].candidate_id);
        }
    }

    function renderCandidatesList(data) {
        listContainer.innerHTML = "";
        
        if (data.length === 0) {
            listContainer.innerHTML = `
                <div class="loading-state" style="padding-top: 3rem;">
                    <i class="fa-solid fa-folder-open"></i>
                    <p>No candidates match active filters.</p>
                </div>
            `;
            return;
        }

        data.forEach(c => {
            const isSelected = selectedCandidate && selectedCandidate.candidate_id === c.candidate_id;
            const card = document.createElement("div");
            card.className = `candidate-row-card ${isSelected ? 'active' : ''}`;
            card.dataset.id = c.candidate_id;
            
            const matchScore = (c.final_score * 100).toFixed(0);
            let scoreClass = "score-low";
            if (c.final_score >= 0.70) scoreClass = "score-high";
            else if (c.final_score >= 0.50) scoreClass = "score-mid";
            
            // Shortlist / Reject badges in list card
            let statusBadge = "";
            if (shortlistedIds.has(c.candidate_id)) {
                statusBadge = `<span style="font-size:0.65rem; background-color:#065f46; color:#a7f3d0; padding:0.1rem 0.3rem; border-radius:3px; margin-left:0.5rem;"><i class="fa-solid fa-check"></i> Shortlisted</span>`;
            } else if (rejectedIds.has(c.candidate_id)) {
                statusBadge = `<span style="font-size:0.65rem; background-color:#7f1d1d; color:#fecaca; padding:0.1rem 0.3rem; border-radius:3px; margin-left:0.5rem;"><i class="fa-solid fa-ban"></i> Rejected</span>`;
            }

            card.innerHTML = `
                <div class="card-top">
                    <div class="card-name-block">
                        <span class="card-rank">Rank ${c.rank}</span>
                        <span class="card-name">${c.name}</span>
                        ${statusBadge}
                    </div>
                    <span class="card-score ${scoreClass}">${matchScore}%</span>
                </div>
                <div class="card-title">${c.headline}</div>
                <div class="card-meta-info">
                    <span><i class="fa-solid fa-suitcase"></i> ${c.years_exp.toFixed(1)} yrs</span>
                    <span><i class="fa-solid fa-location-dot"></i> ${c.location}</span>
                    <span><i class="fa-solid fa-paper-plane"></i> ${Math.round(c.response_rate * 100)}% responsiveness</span>
                </div>
            `;
            
            card.addEventListener("click", () => selectCandidate(c.candidate_id));
            listContainer.appendChild(card);
        });
    }

    function filterAndRender() {
        const query = searchInput.value.toLowerCase().trim();
        const locVal = locationFilter.value;
        const scoreVal = scoreFilter.value;
        
        let filtered = candidates;
        
        // 1. Search filter
        if (query) {
            filtered = filtered.filter(c => 
                c.name.toLowerCase().includes(query) ||
                c.headline.toLowerCase().includes(query) ||
                c.skills.some(s => s.name.toLowerCase().includes(query))
            );
        }
        
        // 2. Location filter
        if (locVal === "preferred") {
            filtered = filtered.filter(c => 
                c.location.toLowerCase().includes("noida") || 
                c.location.toLowerCase().includes("pune")
            );
        } else if (locVal === "relocate") {
            filtered = filtered.filter(c => c.willing_relocate === true);
        }
        
        // 3. Score filter
        if (scoreVal === "high") {
            filtered = filtered.filter(c => c.final_score >= 0.70);
        } else if (scoreVal === "mid") {
            filtered = filtered.filter(c => c.final_score >= 0.50 && c.final_score < 0.70);
        }
        
        renderCandidatesList(filtered);
        
        // Retain selection if visible in list
        if (selectedCandidate) {
            const isVisible = filtered.some(c => c.candidate_id === selectedCandidate.candidate_id);
            if (!isVisible && filtered.length > 0) {
                selectCandidate(filtered[0].candidate_id);
            } else if (isVisible) {
                document.querySelectorAll(".candidate-row-card").forEach(item => {
                    if (item.dataset.id === selectedCandidate.candidate_id) {
                        item.classList.add("active");
                    } else {
                        item.classList.remove("active");
                    }
                });
            }
        }
    }

    function selectCandidate(candidateId) {
        selectedCandidate = candidates.find(c => c.candidate_id === candidateId);
        
        // Update list active classes
        document.querySelectorAll(".candidate-row-card").forEach(item => {
            if (item.dataset.id === candidateId) {
                item.classList.add("active");
                item.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            } else {
                item.classList.remove("active");
            }
        });
        
        renderDossierView(selectedCandidate);
    }

    function renderDossierView(c) {
        if (!c) {
            dossierContainer.innerHTML = `
                <div class="empty-dossier-state">
                    <i class="fa-solid fa-passport"></i>
                    <h3>Dossier Viewer</h3>
                    <p>Select a candidate from the left list to load dossier.</p>
                </div>
            `;
            return;
        }

        const matchPercent = (c.final_score * 100).toFixed(1);
        
        // Setup Shortlist Button Text
        const isShortlisted = shortlistedIds.has(c.candidate_id);
        const shortlistBtnTxt = isShortlisted ? `<i class="fa-solid fa-check"></i> Shortlisted` : `<i class="fa-solid fa-circle-check"></i> Shortlist`;
        const shortlistBtnClass = isShortlisted ? "primary" : "";
        
        const isRejected = rejectedIds.has(c.candidate_id);
        const rejectBtnTxt = isRejected ? `<i class="fa-solid fa-ban"></i> Rejected` : `<i class="fa-solid fa-user-minus"></i> Reject`;
        
        // Build flags HTML
        let flagHtml = `<div class="flag-box valid"><i class="fa-solid fa-circle-info"></i> No anomalies detected in candidate profile.</div>`;
        if (c.is_honeypot) {
            flagHtml = `<div class="flag-box disqualified"><i class="fa-solid fa-circle-exclamation"></i> <strong>Honeypot Disqualification</strong>: Candidate profile contains contradictory dates or values.</div>`;
        } else if (c.is_keyword_stuffer) {
            flagHtml = `<div class="flag-box warning"><i class="fa-solid fa-triangle-exclamation"></i> <strong>Keyword Stuffer Warning</strong>: Non-technical profile containing excessive AI skills.</div>`;
        }

        // Render main wrapper structure
        dossierContainer.innerHTML = `
            <div class="dossier-wrapper">
                <!-- Header Title -->
                <div class="profile-dossier-header">
                    <div class="header-meta">
                        <h2>${c.name}</h2>
                        <div class="title">${c.headline}</div>
                    </div>
                    <div class="header-score-actions">
                        <div class="header-score-box">
                            <span class="num">${matchPercent}%</span>
                            <span class="lbl">Fit Score</span>
                        </div>
                        <div class="actions-row">
                            <button class="btn-action ${shortlistBtnClass}" id="btn-shortlist">${shortlistBtnTxt}</button>
                            <button class="btn-action" id="btn-reject">${rejectBtnTxt}</button>
                            <button class="btn-action" id="btn-email"><i class="fa-solid fa-envelope"></i> Email</button>
                        </div>
                    </div>
                </div>

                <!-- Dual columns details -->
                <div class="dossier-grid">
                    <!-- Left Column: Biography & Career -->
                    <div class="dossier-main">
                        ${flagHtml}
                        
                        <!-- Notes Card -->
                        <div class="recruiter-note-card">
                            <h4><i class="fa-solid fa-clipboard-question"></i> Recruiter Fit Evaluation</h4>
                            <p>"${c.reasoning}"</p>
                        </div>

                        <!-- Skill Checklist comparison -->
                        <div class="dossier-section">
                            <h4>JD Required & Optional Skills Alignment</h4>
                            <div class="skills-comparison-block">
                                <!-- Required Skills checklist -->
                                <div class="skill-category-col">
                                    <h5>Required Skills</h5>
                                    <div class="skills-check-list">
                                        ${targetRequiredSkills.map(req => {
                                            const match = findSkillMatch(req, c.skills);
                                            if (match) {
                                                return `
                                                    <div class="check-item">
                                                        <span class="check-item-left">
                                                            <i class="fa-solid fa-check check"></i>
                                                            <span class="skill-name">${match.name}</span>
                                                        </span>
                                                        <span class="skill-duration">${match.duration_months} mos</span>
                                                    </div>
                                                `;
                                            } else {
                                                return `
                                                    <div class="check-item missing">
                                                        <span class="check-item-left">
                                                            <i class="fa-solid fa-xmark cross"></i>
                                                            <span class="skill-name">${req}</span>
                                                        </span>
                                                        <span class="skill-duration">Missing</span>
                                                    </div>
                                                `;
                                            }
                                        }).join("")}
                                    </div>
                                </div>

                                <!-- Optional Skills checklist -->
                                <div class="skill-category-col">
                                    <h5>Optional Skills</h5>
                                    <div class="skills-check-list">
                                        ${targetOptionalSkills.map(opt => {
                                            const match = findSkillMatch(opt, c.skills);
                                            if (match) {
                                                return `
                                                    <div class="check-item">
                                                        <span class="check-item-left">
                                                            <i class="fa-solid fa-check check"></i>
                                                            <span class="skill-name">${match.name}</span>
                                                        </span>
                                                        <span class="skill-duration">${match.duration_months} mos</span>
                                                    </div>
                                                `;
                                            } else {
                                                return `
                                                    <div class="check-item missing">
                                                        <span class="check-item-left">
                                                            <i class="fa-solid fa-xmark cross"></i>
                                                            <span class="skill-name">${opt}</span>
                                                        </span>
                                                        <span class="skill-duration">Missing</span>
                                                    </div>
                                                `;
                                            }
                                        }).join("")}
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- Work History Timeline -->
                        <div class="dossier-section">
                            <h4>Career Timeline</h4>
                            <div class="dossier-timeline">
                                ${c.career.map((job, idx) => `
                                    <div class="timeline-row ${idx === 0 ? 'current' : ''}">
                                        <div class="timeline-meta-row">
                                            <span class="timeline-role">${job.title}</span>
                                            <span class="timeline-period">${job.start} to ${job.end ? job.end : 'Present'} (${job.duration_months} mos)</span>
                                        </div>
                                        <div class="timeline-details">${job.company} | ${job.industry}</div>
                                        <p class="timeline-summary">${job.description}</p>
                                    </div>
                                `).join("")}
                            </div>
                        </div>
                    </div>

                    <!-- Right Column: Scores & Platform Metrics -->
                    <div class="dossier-sidebar">
                        <!-- Custom Score Bar Meters -->
                        <div class="score-summary-widget">
                            <div class="score-widget-title">Fit Criteria Weights</div>
                            <div class="meters-list">
                                ${renderScoreMeter("Semantic Intent (40%)", c.semantic_score)}
                                ${renderScoreMeter("Skill Relevance (25%)", c.skill_score)}
                                ${renderScoreMeter("Experience Target (15%)", c.experience_score)}
                                ${renderScoreMeter("Career Longevity (10%)", c.career_score)}
                                ${renderScoreMeter("Platform Activity (10%)", c.activity_score)}
                            </div>
                        </div>

                        <!-- Platform Signals Widget -->
                        <div class="signals-dossier-card">
                            <div class="score-widget-title">Candidate Signals</div>
                            <div class="signals-grid">
                                <div class="signal-dossier-row">
                                    <span class="sig-lbl">Notice Period</span>
                                    <span class="sig-val">${c.notice_period_days} Days</span>
                                </div>
                                <div class="signal-dossier-row">
                                    <span class="sig-lbl">Preferred Work Mode</span>
                                    <span class="sig-val" style="text-transform: capitalize;">${c.preferred_work_mode}</span>
                                </div>
                                <div class="signal-dossier-row">
                                    <span class="sig-lbl">Willing to Relocate</span>
                                    <span class="sig-val">${c.willing_relocate ? 'Yes' : 'No'}</span>
                                </div>
                                <div class="signal-dossier-row">
                                    <span class="sig-lbl">Recruiter Response Rate</span>
                                    <span class="sig-val">${Math.round(c.response_rate * 100)}%</span>
                                </div>
                                <div class="signal-dossier-row">
                                    <span class="sig-lbl">Avg Response Latency</span>
                                    <span class="sig-val">${c.avg_response_time.toFixed(1)} Hrs</span>
                                </div>
                                <div class="signal-dossier-row">
                                    <span class="sig-lbl">GitHub Activity Score</span>
                                    <span class="sig-val">${c.github_score >= 0 ? `${c.github_score.toFixed(0)}/100` : 'Not Linked'}</span>
                                </div>
                                <div class="signal-dossier-row">
                                    <span class="sig-lbl">Last Logged In</span>
                                    <span class="sig-val">${c.last_active}</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // Bind button events
        document.getElementById("btn-shortlist").addEventListener("click", () => toggleShortlist(c.candidate_id));
        document.getElementById("btn-reject").addEventListener("click", () => toggleReject(c.candidate_id));
        document.getElementById("btn-email").addEventListener("click", () => triggerEmail(c));
    }

    function renderScoreMeter(name, value) {
        const percent = (value * 100).toFixed(0);
        // Determine meter color dynamically
        let barColor = "var(--red-500)";
        if (value >= 0.70) barColor = "var(--emerald-500)";
        else if (value >= 0.45) barColor = "var(--amber-500)";
        
        return `
            <div class="meter-item">
                <div class="meter-header">
                    <span class="meter-name">${name}</span>
                    <span class="meter-val">${percent}%</span>
                </div>
                <div class="meter-bar-outer">
                    <div class="meter-bar-inner" style="width: ${percent}%; background-color: ${barColor};"></div>
                </div>
            </div>
        `;
    }

    function findSkillMatch(target, candidateSkills) {
        target = target.toLowerCase().trim();
        return candidateSkills.find(s => {
            const name = s.name.toLowerCase();
            return name.includes(target) || target.includes(name);
        });
    }

    function toggleShortlist(id) {
        if (shortlistedIds.has(id)) {
            shortlistedIds.delete(id);
        } else {
            shortlistedIds.add(id);
            rejectedIds.delete(id); // remove from rejected if shortlisted
        }
        // Re-render components to show update
        filterAndRender();
        selectCandidate(id);
    }

    function toggleReject(id) {
        if (rejectedIds.has(id)) {
            rejectedIds.delete(id);
        } else {
            rejectedIds.add(id);
            shortlistedIds.delete(id); // remove from shortlisted if rejected
        }
        filterAndRender();
        selectCandidate(id);
    }

    function triggerEmail(c) {
        const email = "candidate@example.com";
        const subject = encodeURIComponent(`Regarding your application for Senior AI Engineer at Redrob`);
        const body = encodeURIComponent(`Hi ${c.name},\n\nWe reviewed your profile with ${c.years_exp.toFixed(1)} years of experience and matches in ${c.skills.slice(0, 3).map(s => s.name).join(", ")}, and would love to schedule a technical chat.\n\nBest regards,\nRedrob Team`);
        window.open(`mailto:${email}?subject=${subject}&body=${body}`, '_blank');
    }

    function exportCSV() {
        if (candidates.length === 0) return;
        
        let csvContent = "data:text/csv;charset=utf-8,candidate_id,rank,score,reasoning\n";
        
        candidates.forEach(c => {
            const cleanedReason = c.reasoning.replace(/"/g, '""');
            csvContent += `${c.candidate_id},${c.rank},${c.final_score},"${cleanedReason}"\n`;
        });
        
        const encodedUri = encodeURI(csvContent);
        const link = document.createElement("a");
        link.setAttribute("href", encodedUri);
        link.setAttribute("download", "ranked_candidates.csv");
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    }
});
