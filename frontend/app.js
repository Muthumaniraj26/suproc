document.addEventListener("DOMContentLoaded", () => {
    // DOM Elements
    const queryInput = document.getElementById("query-input");
    const forceSimulatedChk = document.getElementById("force-simulated-chk");
    const runBtn = document.getElementById("run-btn");
    const systemDate = document.getElementById("system-date");
    const agentStatusBadge = document.getElementById("agent-status-badge");
    const agentStatusText = document.getElementById("agent-status-text");
    
    const planPanel = document.getElementById("plan-panel");
    const planStatus = document.getElementById("plan-status");
    const planList = document.getElementById("plan-list");
    
    const hardConstraintsList = document.getElementById("hard-constraints-list");
    const optionalConstraintsList = document.getElementById("optional-constraints-list");
    const toggleJsonBtn = document.getElementById("toggle-json-btn");
    const jsonViewerBox = document.getElementById("json-viewer-box");
    
    const terminalOutput = document.getElementById("terminal-output");
    
    const correctionTimeline = document.getElementById("correction-timeline");
    const correctionLoopBadge = document.getElementById("correction-loop-badge");
    
    const matchesList = document.getElementById("matches-list");
    const validationStatusBadge = document.getElementById("validation-status-badge");
    
    const outreachTextarea = document.getElementById("outreach-textarea");
    const copyDraftBtn = document.getElementById("copy-draft-btn");
    
    const risksList = document.getElementById("risks-list");
    const approvalBar = document.getElementById("approval-bar");
    const approveBtn = document.getElementById("approve-btn");
    const rejectBtn = document.getElementById("reject-btn");
    const toast = document.getElementById("toast");
    const themeSelector = document.getElementById("theme-selector");
    
    const exampleBtns = document.querySelectorAll(".example-btn");

    // State Variables
    let isRunning = false;

    // Initialize Theme
    const savedTheme = localStorage.getItem("app-theme") || "theme-amber";
    themeSelector.value = savedTheme;
    applyTheme(savedTheme);

    themeSelector.addEventListener("change", (e) => {
        const theme = e.target.value;
        applyTheme(theme);
        localStorage.setItem("app-theme", theme);
        showToast("Theme changed successfully!");
    });

    function applyTheme(theme) {
        document.body.className = "";
        if (theme !== "theme-amber") {
            document.body.classList.add(theme);
        }
    }

    // Toast Toast Utility
    function showToast(message, type = "success") {
        toast.textContent = message;
        toast.style.borderColor = type === "success" ? "var(--success-color)" : "var(--danger-color)";
        toast.classList.add("show");
        setTimeout(() => {
            toast.classList.remove("show");
        }, 3000);
    }

    // Toggle JSON view
    toggleJsonBtn.addEventListener("click", () => {
        if (jsonViewerBox.classList.contains("hidden")) {
            jsonViewerBox.classList.remove("hidden");
            toggleJsonBtn.textContent = "Hide JSON";
        } else {
            jsonViewerBox.classList.add("hidden");
            toggleJsonBtn.textContent = "View JSON";
        }
    });

    // Example click handlers
    exampleBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            queryInput.value = btn.getAttribute("data-query");
            showToast("Example query pre-loaded.");
        });
    });

    // Copy draft to clipboard
    copyDraftBtn.addEventListener("click", () => {
        outreachTextarea.select();
        document.execCommand("copy");
        showToast("Outreach message copied to clipboard!");
    });

    // Update session data in UI
    function updateUI(session) {
        // 1. Status Badge
        agentStatusBadge.className = "status-badge";
        const status = session.status.toLowerCase();
        
        if (status.includes("idle")) {
            agentStatusBadge.classList.add("idle");
            agentStatusText.textContent = "SYSTEM IDLE";
        } else if (status.includes("running")) {
            agentStatusBadge.classList.add("running");
            agentStatusText.textContent = "RUNNING AGENT";
        } else if (status.includes("awaiting user approval")) {
            agentStatusBadge.classList.add("awaiting");
            agentStatusText.textContent = "AWAITING HUMAN APPROVAL";
        } else if (status.includes("approved")) {
            agentStatusBadge.classList.add("approved");
            agentStatusText.textContent = "RECOMMENDATION APPROVED";
        } else if (status.includes("rejected")) {
            agentStatusBadge.classList.add("rejected");
            agentStatusText.textContent = "RECOMMENDATION REJECTED";
        } else if (status.includes("refused")) {
            agentStatusBadge.classList.add("refused");
            agentStatusText.textContent = "REQUEST REFUSED";
        } else {
            agentStatusBadge.classList.add("idle");
            agentStatusText.textContent = session.status.toUpperCase();
        }

        // 2. Plan
        if (session.plan) {
            planStatus.textContent = "Compiled";
            planStatus.style.background = "rgba(16, 185, 129, 0.1)";
            planStatus.style.color = "var(--success-color)";
            
            const steps = session.plan.split("\n");
            planList.innerHTML = "";
            steps.forEach(step => {
                const isRefused = session.status === "Refused";
                const isDone = session.status !== "Running" && session.status !== "Idle";
                const div = document.createElement("div");
                div.className = `plan-step ${isDone ? "completed" : ""}`;
                
                const stepNum = step.match(/^\d+/);
                const stepText = step.replace(/^\d+\.\s*/, "");
                
                div.innerHTML = `
                    <span class="plan-step-num">${stepNum ? stepNum[0] : "•"}</span>
                    <span class="plan-step-text">${stepText}</span>
                `;
                planList.appendChild(div);
            });
        } else {
            planStatus.textContent = "Pending";
            planStatus.style.background = "rgba(255, 255, 255, 0.06)";
            planStatus.style.color = "var(--text-secondary)";
            planList.innerHTML = `<p class="empty-msg">No plan generated yet.</p>`;
        }

        // 3. Constraints
        if (session.constraints && (Object.keys(session.constraints.hard).length > 0 || Object.keys(session.constraints.optional).length > 0)) {
            // Render Hard Constraints
            hardConstraintsList.innerHTML = "";
            const hard = session.constraints.hard;
            if (Object.keys(hard).length === 0) {
                hardConstraintsList.innerHTML = `<span class="empty-badge">None</span>`;
            } else {
                for (const [k, v] of Object.entries(hard)) {
                    const span = document.createElement("span");
                    span.className = "constraint-badge";
                    span.innerHTML = `<span class="key">${k}:</span> <strong>${Array.isArray(v) ? v.join(", ") : v}</strong>`;
                    hardConstraintsList.appendChild(span);
                }
            }

            // Render Optional Preferences
            optionalConstraintsList.innerHTML = "";
            const opt = session.constraints.optional;
            if (Object.keys(opt).length === 0) {
                optionalConstraintsList.innerHTML = `<span class="empty-badge">None</span>`;
            } else {
                for (const [k, v] of Object.entries(opt)) {
                    const span = document.createElement("span");
                    span.className = "constraint-badge";
                    span.innerHTML = `<span class="key">${k}:</span> <strong>${v}</strong>`;
                    optionalConstraintsList.appendChild(span);
                }
            }

            // JSON Viewer
            jsonViewerBox.textContent = JSON.stringify(session.constraints, null, 2);
        } else {
            hardConstraintsList.innerHTML = `<span class="empty-badge">None</span>`;
            optionalConstraintsList.innerHTML = `<span class="empty-badge">None</span>`;
            jsonViewerBox.textContent = "{}";
        }

        // 4. Tool Execution Log
        if (session.tool_calls && session.tool_calls.length > 0) {
            terminalOutput.innerHTML = "";
            session.tool_calls.forEach(call => {
                const lineCall = document.createElement("span");
                lineCall.className = "term-line prompt call";
                lineCall.textContent = `db.search_entities(entity_type='${session.entity_type}', filters=${JSON.stringify(call.args.filters)})`;
                terminalOutput.appendChild(lineCall);

                const lineRes = document.createElement("span");
                lineRes.className = "term-line result";
                lineRes.textContent = `=> Returned ${call.result_count} potential records matching key parameters.`;
                terminalOutput.appendChild(lineRes);
            });
            terminalOutput.scrollTop = terminalOutput.scrollHeight;
        } else {
            if (session.status === "Refused") {
                terminalOutput.innerHTML = `<span class="term-line" style="color: var(--danger-color)">[ABORT] Execution refused. Safety bounds breached.</span>`;
            } else {
                terminalOutput.innerHTML = `<span class="term-line prompt">system idle... waiting for query</span>`;
            }
        }

        // 5. Validation and Correction Timeline
        if (session.validation_history && session.validation_history.length > 0) {
            correctionTimeline.innerHTML = "";
            const history = session.validation_history;
            correctionLoopBadge.textContent = `${history.length - 1} / 3 retries`;
            
            history.forEach((attempt, index) => {
                const step = document.createElement("div");
                const isLast = index === history.length - 1;
                const passed = attempt.validation_errors.length === 0;
                
                step.className = `timeline-step ${passed ? "success" : "failed"}`;
                
                let errHtml = "";
                if (!passed) {
                    errHtml = `
                        <div class="timeline-errors">
                            ${attempt.validation_errors.map(err => `<li class="timeline-error-item">${err}</li>`).join("")}
                        </div>
                    `;
                }

                const proposedStr = attempt.proposed_matches && attempt.proposed_matches.length > 0
                    ? `Proposing: ${attempt.proposed_matches.join(", ")}`
                    : "No records matched search criteria.";

                step.innerHTML = `
                    <h4>
                        <span>Attempt ${attempt.attempt} ${isLast ? " (Final)" : ""}</span>
                        <span class="time">Iteration ${index}</span>
                    </h4>
                    <p>Filters applied: ${JSON.stringify(attempt.db_filters)}</p>
                    <p style="font-family: var(--font-mono); font-size: 11px; margin-top: 2px;">${proposedStr}</p>
                    ${errHtml}
                `;
                correctionTimeline.appendChild(step);
            });
        } else {
            correctionLoopBadge.textContent = "0 / 3 retries";
            if (session.status === "Refused") {
                correctionTimeline.innerHTML = `<p class="empty-msg" style="color: var(--danger-color)">Validator inactive: Request Refused.</p>`;
            } else {
                correctionTimeline.innerHTML = `<p class="empty-msg">Waiting for agent verification...</p>`;
            }
        }

        // 6. Recommended Matches
        validationStatusBadge.textContent = session.validation_status || "N/A";
        if (session.validation_status === "Passed") {
            validationStatusBadge.className = "badge";
            validationStatusBadge.style.background = "rgba(16, 185, 129, 0.15)";
            validationStatusBadge.style.color = "var(--success-color)";
        } else if (session.validation_status === "Failed") {
            validationStatusBadge.className = "badge";
            validationStatusBadge.style.background = "rgba(239, 68, 68, 0.15)";
            validationStatusBadge.style.color = "var(--danger-color)";
        } else {
            validationStatusBadge.className = "badge";
            validationStatusBadge.style.background = "rgba(255, 255, 255, 0.06)";
            validationStatusBadge.style.color = "var(--text-secondary)";
        }

        if (session.matches && session.matches.length > 0) {
            matchesList.innerHTML = "";
            session.matches.forEach(item => {
                const ent = item.entity;
                const score = item.score;
                const breakdown = item.score_breakdown;
                const passed = item.validation ? item.validation.passed : true;
                
                const card = document.createElement("div");
                card.className = "match-card";
                
                const secondMeta = ent.lead_time !== undefined 
                    ? `Lead Time: ${ent.lead_time} days | Cap: ${ent.capacity || 'N/A'}`
                    : `Rate: $${ent.rate}/hr | Exp: ${ent.experience} yrs`;
                
                card.innerHTML = `
                    <div class="match-header">
                        <div class="match-title">
                            <h4>${ent.name || ent.title}</h4>
                            <div class="meta">${ent.id} | ${ent.location}</div>
                        </div>
                        <div class="match-score-badge" style="${passed ? '' : 'background: rgba(239,68,68,0.15); border-color: rgba(239,68,68,0.25); color: var(--danger-color)'}">
                            ${score} pts
                        </div>
                    </div>
                    
                    <p style="font-size: 13px; color: var(--text-secondary); margin-bottom: 10px;">${ent.description || 'Professional consultant profile matching qualifications.'}</p>
                    
                    <div class="match-score-grid">
                        <div class="score-bar-container">
                            <div class="score-label">
                                <span>Relevance</span>
                                <span class="val">${breakdown.relevance}/30</span>
                            </div>
                            <div class="score-bar-bg">
                                <div class="score-bar-fill" style="width: ${(breakdown.relevance/30)*100}%"></div>
                            </div>
                        </div>
                        <div class="score-bar-container">
                            <div class="score-label">
                                <span>Location</span>
                                <span class="val">${breakdown.location}/20</span>
                            </div>
                            <div class="score-bar-bg">
                                <div class="score-bar-fill" style="width: ${(breakdown.location/20)*100}%; background-color: #3b82f6;"></div>
                            </div>
                        </div>
                        <div class="score-bar-container">
                            <div class="score-label">
                                <span>Hard Constraints</span>
                                <span class="val">${breakdown.hard_constraints}/25</span>
                            </div>
                            <div class="score-bar-bg">
                                <div class="score-bar-fill" style="width: ${(breakdown.hard_constraints/25)*100}%; background-color: #10b981;"></div>
                            </div>
                        </div>
                        <div class="score-bar-container">
                            <div class="score-label">
                                <span>Reputation/Exp</span>
                                <span class="val">${breakdown.rating_experience}/25</span>
                            </div>
                            <div class="score-bar-bg">
                                <div class="score-bar-fill" style="width: ${(breakdown.rating_experience/25)*100}%; background-color: #f59e0b;"></div>
                            </div>
                        </div>
                    </div>

                    <div class="match-footer">
                        <div>Certifications: <span style="color: var(--text-secondary)">${Object.keys(ent.certifications || {}).join(", ") || "None"}</span></div>
                        <div>${secondMeta}</div>
                    </div>
                `;
                matchesList.appendChild(card);
            });
        } else {
            matchesList.innerHTML = `<p class="empty-msg">No recommendations found.</p>`;
        }

        // 7. Outreach Draft
        if (session.outreach_draft) {
            outreachTextarea.value = session.outreach_draft;
        } else {
            outreachTextarea.value = "";
        }

        // 8. Risks
        risksList.innerHTML = "";
        if (session.missing_info_risks && session.missing_info_risks.length > 0) {
            session.missing_info_risks.forEach(risk => {
                const li = document.createElement("li");
                li.textContent = risk;
                risksList.appendChild(li);
            });
        } else if (session.status === "Refused") {
            const li = document.createElement("li");
            li.textContent = "Process Refused: Safety constraint violation detected.";
            risksList.appendChild(li);
        } else {
            const li = document.createElement("li");
            li.className = "no-risks";
            li.textContent = "No risks identified. Recommended matches fully pass validations.";
            risksList.appendChild(li);
        }

        // 9. Human-in-the-loop Bar
        if (session.awaiting_approval) {
            approvalBar.classList.remove("hidden");
        } else {
            approvalBar.classList.add("hidden");
        }
    }

    // Call query endpoint
    async function runAgent(query, forceSimulated) {
        if (isRunning) return;
        isRunning = true;
        runBtn.classList.add("running");
        
        // Optimistically update status
        updateUI({
            status: "Running",
            plan: "1. Parsing prompt constraints...\n2. Compiling search queries...",
            constraints: {hard: {}, optional: {}},
            matches: [],
            tool_calls: [],
            validation_history: [],
            missing_info_risks: [],
            outreach_draft: "",
            validation_status: "Pending"
        });

        try {
            const response = await fetch("/api/query", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ query: query, force_simulated: forceSimulated })
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || "API Response Error");
            }

            const data = await response.json();
            updateUI(data.session);
            
            if (data.session.status === "Refused") {
                showToast("Request refused: security constraints violation.", "danger");
            } else if (data.session.validation_status === "Failed" && data.session.matches.length === 0) {
                showToast("Agent completed: Zero matches found matching hard constraints.", "danger");
            } else {
                showToast("Agent finished. Recommendations ready for human review!");
            }
        } catch (e) {
            showToast(`Agent execution failed: ${e.message}`, "danger");
            updateUI({
                status: "Idle",
                plan: "Error in execution.",
                constraints: {hard: {}, optional: {}},
                matches: [],
                tool_calls: [],
                validation_history: [],
                missing_info_risks: [e.message],
                outreach_draft: "",
                validation_status: "Failed"
            });
        } finally {
            isRunning = false;
            runBtn.classList.remove("running");
        }
    }

    // Trigger on Run Button
    runBtn.addEventListener("click", () => {
        const query = queryInput.value.trim();
        const forceSimulated = forceSimulatedChk.checked;
        if (!query) {
            showToast("Please enter a query prompt.", "danger");
            return;
        }
        runAgent(query, forceSimulated);
    });

    // Trigger on Approval
    approveBtn.addEventListener("click", async () => {
        try {
            const response = await fetch("/api/approve", { method: "POST" });
            const data = await response.json();
            if (data.status === "success") {
                showToast("Recommendations approved successfully!");
                // Refresh status
                const statusRes = await fetch("/api/status");
                const session = await statusRes.json();
                updateUI(session);
            }
        } catch (e) {
            showToast("Failed to approve recommendations.", "danger");
        }
    });

    // Trigger on Rejection
    rejectBtn.addEventListener("click", async () => {
        try {
            const response = await fetch("/api/reject", { method: "POST" });
            const data = await response.json();
            if (data.status === "success") {
                showToast("Recommendations rejected and session reset.", "danger");
                // Refresh status
                const statusRes = await fetch("/api/status");
                const session = await statusRes.json();
                updateUI(session);
            }
        } catch (e) {
            showToast("Failed to reject recommendations.", "danger");
        }
    });

    // Initial Status Check on Load
    async function checkCurrentStatus() {
        try {
            const response = await fetch("/api/status");
            const session = await response.json();
            updateUI(session);
        } catch (e) {
            console.error("Status check failed:", e);
        }
    }

    checkCurrentStatus();
});
