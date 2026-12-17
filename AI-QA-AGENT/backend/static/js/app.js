

document.addEventListener("DOMContentLoaded", () => {
    loadProjects();

    // Modal de requerimientos
    const requirementModal = document.getElementById("requirement-modal");

    const openRequirementButton = document.getElementById("new-requirement-btn");
    const closeRequirementButton = document.getElementById("close-requirement-modal");
    const cancelRequirementButton = document.getElementById("cancel-requirement-modal");

    openRequirementButton.addEventListener("click", () => {
        requirementModal.classList.add("show");
    });

    closeRequirementButton.addEventListener("click", () => {
        requirementModal.classList.remove("show");
    });

    cancelRequirementButton.addEventListener("click", () => {
        requirementModal.classList.remove("show");
    });
    const modal = document.getElementById("project-modal");
    const openButton = document.getElementById("new-project-btn");
    const closeButton = document.getElementById("close-modal");
    const cancelButton = document.getElementById("cancel-modal");
    const projectForm = document.getElementById("project-form");

    // Abrir ventana
    openButton.addEventListener("click", () => {
        modal.classList.add("show");
    });

    // Cerrar ventana
    closeButton.addEventListener("click", closeProjectModal);
    cancelButton.addEventListener("click", closeProjectModal);

    // Cerrar al pulsar fuera del formulario
    modal.addEventListener("click", (event) => {
        if (event.target === modal) {
            closeProjectModal();
        }
    });

    // Registrar proyecto
    projectForm.addEventListener("submit", createProject);

    const requirementForm = document.getElementById("requirement-form");

    requirementForm.addEventListener("submit", createRequirement);

    const requirementProjectSelect = document.getElementById(
        "requirement-project-select"
    );

    // Analizar documentos con IA
    const documentUploadForm = document.getElementById(
        "document-upload-form"
    );

    documentUploadForm.addEventListener(
        "submit",
        analyzeDocument
    );
    requirementProjectSelect.addEventListener("change", () => {
        loadRequirements(requirementProjectSelect.value);
    });
    // Cargar casos al seleccionar un requerimiento
    const testCaseRequirementSelect = document.getElementById(
        "test-case-requirement-select"
    );

    testCaseRequirementSelect.addEventListener("change", () => {
        loadTestCases(testCaseRequirementSelect.value);
    });

    // Generar casos con Copilot
    const generateTestCasesButton = document.getElementById(
        "generate-test-cases-btn"
    );

    generateTestCasesButton.addEventListener("click", generateTestCases);

    // Navegación del menú lateral
    const navItems = document.querySelectorAll(".nav-item");

    function showSection(sectionName) {
        document.querySelectorAll("[data-page]").forEach(section => {
            const pages = section.dataset.page.split(" ");
            section.hidden = !pages.includes(sectionName);
        });

        navItems.forEach(item => {
            item.classList.toggle(
                "active",
                item.dataset.section === sectionName
            );
        });


        const titles = {
            dashboard: "Panel principal",
            projects: "Proyectos",
            "test-generator": "Generador de pruebas IA",
            validation: "Validación de pruebas",
            execution: "Ejecución de pruebas",
            assistant: "Asistente IA",
            reports: "Informes"
        };


        document.querySelector(".topbar h1").textContent =
            titles[sectionName];

        document.querySelector(".breadcrumb").textContent =
            `Espacio de trabajo / ${titles[sectionName]}`;
    }

    navItems.forEach(item => {
        item.addEventListener("click", event => {
            event.preventDefault();
            showSection(item.dataset.section);
        });
    });

    showSection("dashboard");

});

function closeProjectModal() {
    document.getElementById("project-modal").classList.remove("show");
}


async function loadProjects() {
    const projectsList = document.getElementById("projects-list");
    const totalProjects = document.getElementById("total-projects");

    const requirementSelect = document.getElementById(
        "requirement-project-select"
    );

    const modalProjectSelect = document.getElementById(
        "requirement-project"
    );

    try {
        const response = await fetch("/projects/");

        if (!response.ok) {
            throw new Error("No se pudieron obtener los proyectos");
        }

        const projects = await response.json();

        // Actualizar contador
        totalProjects.textContent = projects.length;

        // Limpiar lista de proyectos
        projectsList.innerHTML = "";

        // Actualizar selectores de proyectos
        [requirementSelect, modalProjectSelect].forEach(select => {
            if (!select) return;

            select.innerHTML = '<option value="">Selecciona un proyecto...</option>';

            projects.forEach(project => {
                const option = document.createElement("option");
                option.value = project.id;
                option.textContent = project.name;
                select.appendChild(option);
            });
        });

        // Mostrar mensaje si no hay proyectos
        if (projects.length === 0) {
            projectsList.textContent =
                "Todavía no tienes proyectos registrados.";
            projectsList.className = "projects-list empty-message";
            return;
        }

        projectsList.className = "projects-list";

        // Mostrar proyectos registrados
        projects.forEach(project => {
            const item = document.createElement("div");
            item.className = "project-item";

            const information = document.createElement("div");

            const name = document.createElement("strong");
            name.textContent = project.name;

            const description = document.createElement("p");
            description.textContent =
                project.description || "Sin descripción";

            const status = document.createElement("span");
            status.className = "project-status";
            status.textContent = project.status;

            information.appendChild(name);
            information.appendChild(description);

            item.appendChild(information);
            item.appendChild(status);

            projectsList.appendChild(item);
        });

    } catch (error) {
        console.error("Error al cargar proyectos:", error);

        projectsList.textContent =
            "No fue posible cargar los proyectos. Verifica la conexión.";
    }
}



async function createProject(event) {
    event.preventDefault();

    const message = document.getElementById("form-message");
    const submitButton = document.querySelector(
        "#project-form button[type='submit']"
    );

    const projectData = {
        name: document.getElementById("project-name").value.trim(),
        description: document.getElementById("project-description").value.trim(),
        api_base_url: document.getElementById("project-api").value.trim() || null
    };

    if (!projectData.name) {
        message.textContent = "El nombre del proyecto es obligatorio.";
        return;
    }

    try {
        submitButton.disabled = true;
        submitButton.textContent = "Creating...";

        const response = await fetch("/projects/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(projectData)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(
                result.detail || "No se pudo crear el proyecto."
            );
        }

        // Limpiar formulario y cerrar ventana
        document.getElementById("project-form").reset();
        message.textContent = "";

        closeProjectModal();

        // Actualizar proyectos y contador
        await loadProjects();

    } catch (error) {
        console.error("Error al crear proyecto:", error);
        message.textContent = error.message;
    } finally {
        submitButton.disabled = false;
        submitButton.textContent = "Create Project";
    }
}



async function createRequirement(event) {
    event.preventDefault();

    const message = document.getElementById(
        "requirement-form-message"
    );

    const submitButton = document.querySelector(
        "#requirement-form button[type='submit']"
    );

    const requirementData = {
        project_id: Number(
            document.getElementById("requirement-project").value
        ),
        title: document.getElementById("requirement-title").value.trim(),
        description: document.getElementById("requirement-description").value.trim(),
        priority: document.getElementById("requirement-priority").value
    };

    if (
        !requirementData.project_id ||
        !requirementData.title ||
        !requirementData.description
    ) {
        message.textContent =
            "Por favor, completa todos los campos obligatorios.";
        return;
    }

    try {
        submitButton.disabled = true;
        submitButton.textContent = "Guardando...";

        const response = await fetch("/requirements/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(requirementData)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(
                result.detail || "No se pudo guardar el requerimiento."
            );
        }

        document.getElementById("requirement-form").reset();
        message.textContent = "";

        document.getElementById(
            "requirement-modal"
        ).classList.remove("show");

        await loadRequirements(requirementData.project_id);

    } catch (error) {
        console.error("Error al crear el requerimiento:", error);
        message.textContent = error.message;
    } finally {
        submitButton.disabled = false;
        submitButton.textContent = "Guardar requerimiento";
    }
}




async function loadRequirements(projectId) {
    const requirementsList = document.getElementById(
        "requirements-list"
    );

    const testCaseRequirementSelect = document.getElementById(
        "test-case-requirement-select"
    );

    if (!projectId) {
        requirementsList.innerHTML = `
            <p class="empty-message">
                Selecciona un proyecto para visualizar sus requerimientos.
            </p>
        `;
        return;
    }

    try {
        requirementsList.textContent = "Cargando requerimientos...";

        const response = await fetch(
            `/requirements/project/${projectId}`
        );

        if (!response.ok) {
            throw new Error("No se pudieron cargar los requerimientos.");
        }

        const requirements = await response.json();

        if (testCaseRequirementSelect) {
            testCaseRequirementSelect.innerHTML =
                '<option value="">Selecciona un requerimiento...</option>';

            requirements.forEach(requirement => {
                const option = document.createElement("option");

                option.value = requirement.id;
                option.textContent = requirement.title;

                testCaseRequirementSelect.appendChild(option);
            });
        }

        requirementsList.innerHTML = "";

        if (requirements.length === 0) {
            requirementsList.textContent =
                "Este proyecto todavía no tiene requerimientos registrados.";
            return;
        }

        requirements.forEach(requirement => {
            const item = document.createElement("div");
            item.className = "project-item";

            const information = document.createElement("div");

            const title = document.createElement("strong");
            title.textContent = requirement.title;

            const description = document.createElement("p");
            description.textContent = requirement.description;

            const priority = document.createElement("span");

            priority.className =
                `requirement-priority priority-${requirement.priority.toLowerCase()}`;

            const priorityTranslations = {
                high: "Alta",
                medium: "Media",
                low: "Baja"
            };

            priority.textContent =
                priorityTranslations[requirement.priority.toLowerCase()] ||
                requirement.priority;

            information.appendChild(title);
            information.appendChild(description);

            item.appendChild(information);
            item.appendChild(priority);

            requirementsList.appendChild(item);
        });

    } catch (error) {
        console.error("Error al cargar los requerimientos:", error);

        requirementsList.textContent =
            "No se pudieron cargar los requerimientos. Verifica la conexión.";
    }
}





async function analyzeDocument(event) {
    event.preventDefault();

    const projectId = document.getElementById(
        "requirement-project-select"
    ).value;

    const fileInput = document.getElementById("document-file");

    const resultContainer = document.getElementById(
        "document-analysis-result"
    );

    const analyzeButton = document.getElementById(
        "analyze-document-btn"
    );

    if (!projectId) {
        resultContainer.textContent =
            "Primero debes seleccionar un proyecto.";
        return;
    }

    if (!fileInput.files.length) {
        resultContainer.textContent =
            "Por favor, selecciona un documento.";
        return;
    }

    const formData = new FormData();
    formData.append("project_id", projectId);
    formData.append("file", fileInput.files[0]);

    try {
        analyzeButton.disabled = true;
        analyzeButton.textContent = "Analizando documento...";

        resultContainer.textContent =
            "La inteligencia artificial está analizando tu documento. Por favor, espera...";

        const response = await fetch("/documents/analyze", {
            method: "POST",
            body: formData
        });

        const result = await response.json();
        
        alert(JSON.stringify(result, null, 2));
        console.log("TIPO DE DOCUMENTO:", result.document_type);
        console.log("CASOS DE USO:", result.use_cases);
        console.log("TOTAL GUARDADOS:", result.total_use_cases_saved);
        console.log("MODIFICACIONES PROPUESTAS:", result.proposed_changes);
        console.table(
    (result.proposed_changes || []).map(change => ({
        version_id: change.version_id,
        requisito: change.existing_requirement.title,
        id_requisito: change.existing_requirement.id
    }))
);
        
if (!response.ok) {
    throw new Error(
        result.detail || "No se pudo completar el análisis del documento."
    );
}

// NUEVO: mostrar casos de uso extraídos por IA
if (result.document_type === "use_cases") {

    const useCases = result.use_cases || [];

    resultContainer.innerHTML = "";

    const summary = document.createElement("div");
    summary.className = "analysis-summary";

    const summaryTitle = document.createElement("h3");
    summaryTitle.textContent = "Análisis de casos de uso completado";

    const summaryText = document.createElement("p");
    summaryText.textContent =
        `Se identificaron ${useCases.length} casos de uso. ` +
        `${result.total_use_cases_saved ?? useCases.length} fueron guardados para revisión de QA.`;

    summary.appendChild(summaryTitle);
    summary.appendChild(summaryText);
    resultContainer.appendChild(summary);

    const useCasesContainer = document.getElementById("use-cases-list");

    if (useCasesContainer) {
        useCasesContainer.innerHTML = "";
    }

    useCases.forEach(useCase => {

        const card = document.createElement("div");
        card.className = "analysis-requirement-card";

        const title = document.createElement("h4");
        title.textContent = useCase.title || "Caso de uso sin título";

        const objective = document.createElement("p");
        objective.textContent =
            useCase.objective || useCase.description || "Sin objetivo registrado.";

        const actor = document.createElement("p");
        actor.textContent =
            `Actor: ${useCase.actor || useCase.primary_actor || "No especificado"}`;

        const status = document.createElement("span");
        status.className = "proposal-pending-status";
        status.textContent = `Estado: ${useCase.status || "pending"}`;

        const actions = document.createElement("div");
        actions.className = "proposal-actions";

        const approveButton = document.createElement("button");
        approveButton.textContent = "Aprobar caso de uso";
        approveButton.className = "btn-approve";

        const rejectButton = document.createElement("button");
        rejectButton.textContent = "Rechazar caso de uso";
        rejectButton.className = "btn-reject";

        
async function reviewUseCase(action) {
    approveButton.disabled = true;
    rejectButton.disabled = true;

    try {
        const reviewResponse = await fetch(
            `/use-cases/${useCase.id}/${action}`,
            { method: "POST" }
        );

        const reviewResult = await reviewResponse.json();

        if (!reviewResponse.ok) {
            throw new Error(
                reviewResult.detail || "No se pudo revisar el caso de uso."
            );
        }

        approveButton.remove();
        rejectButton.remove();

        if (action === "approve") {
            status.textContent =
                "Estado: Aprobado por QA. Generando escenarios...";

            const scenarioResponse = await fetch(
                `/scenarios/generate/${useCase.id}`,
                { method: "POST" }
            );

            const scenarioResult = await scenarioResponse.json();

            if (!scenarioResponse.ok) {
                throw new Error(
                    scenarioResult.detail ||
                    "El caso fue aprobado, pero no se pudieron generar los escenarios."
                );
            }

            status.textContent =
                `Estado: Aprobado por QA. ${scenarioResult.total_saved} escenarios generados.`;

            await loadScenarios(useCase.id);

        } else {
            status.textContent = "Estado: Rechazado por QA";
        }

    } catch (error) {
        console.error("Error al revisar el caso de uso:", error);
        alert(error.message);

        if (action === "approve") {
            status.textContent =
                "Caso aprobado. Revisa la generación de escenarios.";
        }
    }
}


        approveButton.addEventListener("click", () => {
            reviewUseCase("approve");
        });

        rejectButton.addEventListener("click", () => {
            reviewUseCase("reject");
        });

        actions.appendChild(approveButton);
        actions.appendChild(rejectButton);

        card.appendChild(title);
        card.appendChild(objective);
        card.appendChild(actor);
        card.appendChild(status);
        card.appendChild(actions);

        if (useCasesContainer) {
            useCasesContainer.appendChild(card.cloneNode(true));
        }

        // Los botones funcionales se muestran en el resultado del análisis.
        resultContainer.appendChild(card);
    });

    fileInput.value = "";
    return;
}

resultContainer.innerHTML = "";


        // Resumen del análisis
        const summary = document.createElement("div");
        summary.className = "analysis-summary";

        const summaryTitle = document.createElement("h3");
        summaryTitle.textContent = "Análisis del documento completado";

        const summaryText = document.createElement("p");
        summaryText.textContent =
            `Se detectaron ${result.total_requirements_detected} requerimientos. ` +
            `Se guardaron ${result.total_requirements_saved} requerimientos nuevos. ` +
            `Se encontraron ${result.total_requirements_skipped} posibles duplicados.`;

        summary.appendChild(summaryTitle);
        summary.appendChild(summaryText);

        resultContainer.appendChild(summary);

        // Sección de requerimientos nuevos
        const newSection = document.createElement("section");
        newSection.className = "analysis-section";

        const newTitle = document.createElement("h3");
        newTitle.textContent =
            `Nuevos requerimientos (${result.requirements.length})`;

        newSection.appendChild(newTitle);

        if (result.requirements.length === 0) {
            const empty = document.createElement("p");
            empty.textContent =
                "No se encontraron requerimientos nuevos.";
            newSection.appendChild(empty);
        }

        result.requirements.forEach(requirement => {
            const card = document.createElement("div");
            card.className = "analysis-requirement-card";

            const title = document.createElement("strong");
            title.textContent = requirement.title;

            const description = document.createElement("p");
            description.textContent = requirement.description;

            const priority = document.createElement("span");
            priority.textContent =
                `Prioridad: ${requirement.priority}`;

            card.appendChild(title);
            card.appendChild(description);
            card.appendChild(priority);

            newSection.appendChild(card);
        });

        resultContainer.appendChild(newSection);


        // Sección de modificaciones propuestas
        const changesSection = document.createElement("section");
        changesSection.className = "analysis-section";

        const changesTitle = document.createElement("h3");
        const proposedChanges = result.proposed_changes || [];

        changesTitle.textContent =
            `Modificaciones propuestas (${proposedChanges.length})`;

        changesSection.appendChild(changesTitle);

        if (proposedChanges.length === 0) {
            const empty = document.createElement("p");
            empty.textContent =
                "No se detectaron modificaciones propuestas.";
            changesSection.appendChild(empty);
        }

        proposedChanges.forEach(change => {
            console.log("ENTRÓ AL BLOQUE DE MODIFICACIONES");
            const card = document.createElement("div");
            card.className =
                "analysis-duplicate-card analysis-proposed-change-card";

            // Versión existente
            const existingTitle = document.createElement("h4");
            existingTitle.textContent = "Versión actual";

            const existingDescription = document.createElement("p");
            existingDescription.textContent =
                change.existing_requirement.description || "";

            const existingName = document.createElement("strong");
            existingName.textContent =
                change.existing_requirement.title;

            const existingId = document.createElement("p");
            existingId.textContent =
                `ID del requerimiento: ${change.existing_requirement.id}`;

            // Versión propuesta
            const newTitle = document.createElement("h4");
            newTitle.textContent = "Nueva versión propuesta";

            const newName = document.createElement("strong");
            newName.textContent =
                change.new_requirement.title;

            const newDescription = document.createElement("p");
            newDescription.textContent =
                change.new_requirement.description || "";

            // Motivo de la modificación
            const reason = document.createElement("p");
            reason.textContent =
                `Motivo: ${change.reason || "Se detectaron cambios en el requerimiento."}`;

            // Estado de revisión
            const status = document.createElement("span");
            status.textContent = "Pendiente de revisión por QA";
            status.className = "proposal-pending-status";

            card.appendChild(existingTitle);
            card.appendChild(existingName);
            card.appendChild(existingDescription);
            card.appendChild(existingId);

            card.appendChild(document.createElement("hr"));

            card.appendChild(newTitle);
            card.appendChild(newName);
            card.appendChild(newDescription);
            card.appendChild(reason);
            card.appendChild(status);

            // Botones de revisión de QA
            console.log("ENTRANDO A CREAR LOS BOTONES", change);
            const actions = document.createElement("div");
            console.log("CREANDO BOTONES DE REVISIÓN");
            actions.className = "proposal-actions";

            const approveButton = document.createElement("button");
            approveButton.textContent = "Aprobar modificación";
            approveButton.className = "btn-approve";

            const rejectButton = document.createElement("button");
            rejectButton.textContent = "Rechazar modificación";
            rejectButton.className = "btn-reject";

            // Aprobar propuesta
            approveButton.addEventListener("click", async () => {
                await reviewRequirementVersion(
                    change.version_id,
                    "approve",
                    approveButton,
                    rejectButton,
                    status,
                    projectId
                );
            });

            // Rechazar propuesta
            rejectButton.addEventListener("click", async () => {
                await reviewRequirementVersion(
                    change.version_id,
                    "reject",
                    approveButton,
                    rejectButton,
                    status,
                    projectId
                );
            });

            actions.appendChild(approveButton);
            actions.appendChild(rejectButton);
            card.appendChild(actions);

            if (change.similarity !== null &&
                change.similarity !== undefined) {
                const similarity = document.createElement("p");
                similarity.textContent =
                    `Similitud: ${change.similarity}%`;
                card.appendChild(similarity);
            }

            changesSection.appendChild(card);
        });

        resultContainer.appendChild(changesSection);


        // Sección de posibles duplicados
        const duplicateSection = document.createElement("section");
        duplicateSection.className = "analysis-section";

        const duplicateTitle = document.createElement("h3");
        duplicateTitle.textContent =
            `Posibles duplicados (${result.possible_duplicates.length})`;

        duplicateSection.appendChild(duplicateTitle);

        if (result.possible_duplicates.length === 0) {
            const empty = document.createElement("p");
            empty.textContent =
                "No se encontraron posibles duplicados.";
            duplicateSection.appendChild(empty);
        }

        result.possible_duplicates.forEach(duplicate => {
            const card = document.createElement("div");
            card.className = "analysis-duplicate-card";

            const newRequirement = document.createElement("div");

            const newTitle = document.createElement("strong");
            newTitle.textContent =
                `Nuevo: ${duplicate.new_requirement.title}`;

            const newDescription = document.createElement("p");
            newDescription.textContent =
                duplicate.new_requirement.description;

            newRequirement.appendChild(newTitle);
            newRequirement.appendChild(newDescription);

            const existingRequirement = document.createElement("div");

            const existingTitle = document.createElement("strong");
            existingTitle.textContent =
                `Existente: ${duplicate.existing_requirement.title}`;

            const existingDescription = document.createElement("p");
            existingDescription.textContent =
                duplicate.existing_requirement.description;

            const existingId = document.createElement("p");
            existingId.textContent =
                `ID del requerimiento existente: ${duplicate.existing_requirement.id}`;

            existingRequirement.appendChild(existingTitle);
            existingRequirement.appendChild(existingDescription);
            existingRequirement.appendChild(existingId);

            const reason = document.createElement("p");
            reason.textContent =
                `Tipo de coincidencia: ${duplicate.reason}`;

            card.appendChild(newRequirement);
            card.appendChild(existingRequirement);
            card.appendChild(reason);

            if (
                duplicate.similarity !== null &&
                duplicate.similarity !== undefined
            ) {
                const similarity = document.createElement("span");
                similarity.textContent =
                    `Similitud: ${duplicate.similarity}%`;
                card.appendChild(similarity);
            }

            duplicateSection.appendChild(card);
        });

        resultContainer.appendChild(duplicateSection);

        fileInput.value = "";

        await loadRequirements(projectId);

    } catch (error) {
        console.error("Error al analizar el documento:", error);
        resultContainer.textContent = error.message;

    } finally {
        analyzeButton.disabled = false;
        analyzeButton.textContent = "Analizar documento con IA";
    }
}


async function generateScenarios(useCaseId, button) {
    try {
        button.disabled = true;
        button.textContent = "Generando escenarios...";

        const response = await fetch(
            `/scenarios/generate/${useCaseId}`,
            { method: "POST" }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "No se pudieron generar los escenarios.");
        }

        alert(`Se generaron ${result.length ?? result.total_scenarios ?? "los"} escenarios correctamente.`);

        await loadScenarios(useCaseId);

    } catch (error) {
        alert(error.message);
    } finally {
        button.disabled = false;
        button.textContent = "Generar escenarios con IA";
    }
}

async function loadScenarios(useCaseId) {
    const container = document.getElementById("scenarios-list");
    if (!container) return;

    try {
        const response = await fetch(`/scenarios/use-case/${useCaseId}`);
        const scenarios = await response.json();

        if (!response.ok) {
            throw new Error("No se pudieron cargar los escenarios.");
        }

        container.innerHTML = "";

        if (!scenarios.length) {
            container.textContent = "Todavía no hay escenarios para este caso de uso.";
            return;
        }

        scenarios.forEach(scenario => {
            const card = document.createElement("div");
            card.className = "analysis-requirement-card";

            const title = document.createElement("h4");
            title.textContent = scenario.title;

            const description = document.createElement("p");
            description.textContent = scenario.description || "";

            const type = document.createElement("p");
            type.textContent = `Tipo: ${scenario.scenario_type}`;

            const status = document.createElement("p");
            status.textContent = `Estado: ${scenario.status}`;

            card.append(title, description, type, status);

            if (scenario.status === "pending") {
                const approve = document.createElement("button");
                approve.textContent = "Aprobar escenario";
                approve.className = "btn-approve";

                const reject = document.createElement("button");
                reject.textContent = "Rechazar escenario";
                reject.className = "btn-reject";

                approve.onclick = () =>
                    reviewScenario(scenario.id, "approve", useCaseId);

                reject.onclick = () =>
                    reviewScenario(scenario.id, "reject", useCaseId);

                card.append(approve, reject);
            }

            if (scenario.status === "approved") {
                const generate = document.createElement("button");
                generate.textContent = "Generar casos de prueba";
                generate.className = "btn-approve";

                generate.onclick = async () => {
                await generateTestCasesFromScenario(scenario.id, generate);
};

                card.appendChild(generate);
            }

            container.appendChild(card);
        });

    } catch (error) {
        container.textContent = error.message;
    }
}

async function reviewScenario(scenarioId, action, useCaseId) {
    try {
        const response = await fetch(
            `/scenarios/${scenarioId}/${action}`,
            { method: "POST" }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "No se pudo revisar el escenario.");
        }

        await loadScenarios(useCaseId);

    } catch (error) {
        alert(error.message);
    }
}

async function generateTestCasesFromScenario(scenarioId, button) {
    try {
        button.disabled = true;
        button.textContent = "Generando casos...";

        const response = await fetch(
            `/test-cases/generate-from-scenario/${scenarioId}`,
            { method: "POST" }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "No se pudieron generar los casos de prueba.");
        }

        alert("Casos de prueba generados correctamente.");
        await loadTestCasesFromScenario(scenarioId);

    } catch (error) {
        alert(error.message);
    } finally {
        button.disabled = false;
        button.textContent = "Generar casos de prueba";
    }
}



async function loadTestCases(requirementId) {
    const testCasesList = document.getElementById("test-cases-list");

    if (!requirementId) {
        testCasesList.innerHTML =
            '<p class="empty-message">Selecciona un requerimiento para visualizar sus casos de prueba.</p>';
        return;
    }

    try {
        testCasesList.innerHTML =
            '<p class="empty-message">Cargando casos de prueba...</p>';

        const response = await fetch(
            `/test-cases/requirement/${requirementId}`
        );

        if (!response.ok) {
            throw new Error("No se pudieron cargar los casos de prueba.");
        }

        const testCases = await response.json();

        testCasesList.innerHTML = "";

        if (testCases.length === 0) {
            testCasesList.innerHTML =
                '<p class="empty-message">Todavía no hay casos de prueba registrados para este requerimiento.</p>';
            return;
        }

        testCases.forEach((testCase, index) => {
            const card = document.createElement("article");
            card.className = "test-case-card";

            // Encabezado
            const header = document.createElement("div");
            header.className = "test-case-header";

            const title = document.createElement("h4");
            title.textContent = `${index + 1}. ${testCase.title}`;

            const type = document.createElement("span");
            type.className = "test-case-badge";
            type.textContent = testCase.test_type || "No especificado";

            header.appendChild(title);
            header.appendChild(type);

            // Descripción
            const descriptionSection = document.createElement("div");
            descriptionSection.className = "test-case-section";

            const descriptionLabel = document.createElement("strong");
            descriptionLabel.textContent = "Descripción";

            const description = document.createElement("p");
            description.textContent =
                testCase.description || "Sin descripción disponible.";

            descriptionSection.appendChild(descriptionLabel);
            descriptionSection.appendChild(description);

            // Pasos
            const stepsSection = document.createElement("div");
            stepsSection.className = "test-case-section";

            const stepsLabel = document.createElement("strong");
            stepsLabel.textContent = "Pasos de ejecución";

            const steps = document.createElement("p");
            steps.textContent =
                testCase.steps || "No se especificaron los pasos.";

            stepsSection.appendChild(stepsLabel);
            stepsSection.appendChild(steps);

            // Resultado esperado
            const expectedSection = document.createElement("div");
            expectedSection.className = "test-case-expected";

            const expectedLabel = document.createElement("strong");
            expectedLabel.textContent = "Resultado esperado";

            const expected = document.createElement("p");
            expected.textContent =
                testCase.expected_result || "Sin resultado esperado definido.";

            expectedSection.appendChild(expectedLabel);
            expectedSection.appendChild(expected);

            card.appendChild(header);
            card.appendChild(descriptionSection);
            card.appendChild(stepsSection);
            card.appendChild(expectedSection);

            testCasesList.appendChild(card);
        });

    } catch (error) {
        console.error("Error al cargar casos de prueba:", error);
        testCasesList.textContent = error.message;
    }
}


async function generateTestCases() {
    const requirementId = document.getElementById(
        "test-case-requirement-select"
    ).value;

    const button = document.getElementById(
        "generate-test-cases-btn"
    );

    const testCasesList = document.getElementById("test-cases-list");

    if (!requirementId) {
        alert("Please select a requirement first.");
        return;
    }

    try {
        button.disabled = true;
        button.textContent = "Generating with Copilot...";

        testCasesList.textContent =
            "Copilot está analizando el documento y generando casos de prueba...";

        const response = await fetch(
            `/test-cases/generate/${requirementId}`,
            { method: "POST" }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Generation failed.");
        }

        await loadTestCases(requirementId);

        alert(
            `Successfully generated ${result.total_generated} test cases!`
        );

    } catch (error) {
        console.error("Error generating test cases:", error);
        testCasesList.textContent = error.message;

    } finally {
        button.disabled = false;
        button.textContent = "✨ Generar Casos de Prueba";
    }
}

async function reviewRequirementVersion(
    versionId,
    action,
    approveButton,
    rejectButton,
    statusElement,
    projectId
) {
    if (!versionId) {
        alert("No se encontró el identificador de la propuesta.");
        return;
    }

    const actionText = action === "approve" ? "aprobar" : "rechazar";

    if (!confirm(`¿Estás segura de que deseas ${actionText} esta modificación?`)) {
        return;
    }

    approveButton.disabled = true;
    rejectButton.disabled = true;

    try {
        const response = await fetch(
            `/requirements/versions/${versionId}/${action}`,
            {
                method: "POST"
            }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "No se pudo procesar la revisión.");
        }

        statusElement.textContent =
            action === "approve"
                ? "Modificación aprobada por QA"
                : "Modificación rechazada por QA";

        statusElement.className =
            action === "approve"
                ? "proposal-approved-status"
                : "proposal-rejected-status";

        approveButton.remove();
        rejectButton.remove();

        await loadRequirements(projectId);

        alert(result.message);

    } catch (error) {
        console.error("Error al revisar la modificación:", error);
        alert(error.message);

        approveButton.disabled = false;
        rejectButton.disabled = false;
    }
}


async function loadTestCasesFromScenario(scenarioId) {
    const container = document.getElementById("scenario-test-cases-list");
    if (!container) return;

    try {
        const response = await fetch(`/test-cases/scenario/${scenarioId}`);
        const testCases = await response.json();

        if (!response.ok) {
            throw new Error("No se pudieron cargar los casos de prueba.");
        }

        container.innerHTML = "";

        if (!testCases.length) {
            container.textContent = "Todavía no hay casos de prueba generados.";
            return;
        }

        testCases.forEach(testCase => {
            const card = document.createElement("div");
            card.className = "analysis-requirement-card";

            const title = document.createElement("h4");
            title.textContent = testCase.title;

            const description = document.createElement("p");
            description.textContent = testCase.description;

            const steps = document.createElement("p");
            steps.textContent = `Pasos: ${testCase.steps || "No especificados"}`;

            const expected = document.createElement("p");
            expected.textContent = `Resultado esperado: ${testCase.expected_result}`;

            const status = document.createElement("p");
            status.textContent = `Estado: ${testCase.status}`;

            card.append(title, description, steps, expected, status);
            container.appendChild(card);
        });

    } catch (error) {
        container.textContent = error.message;
    }
}
