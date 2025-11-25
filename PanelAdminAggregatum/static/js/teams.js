// FUNCION SALIR DE UN TEAM
document.addEventListener('DOMContentLoaded', function() {    
    // Seleccionar TODOS los botones
    const leaveButtons = document.querySelectorAll('.leave-btn');

    leaveButtons.forEach(function(button) {
        button.addEventListener('click', async function(event) {
            const result = await Swal.fire({
                title: "Are you sure?",
                text: "You won't be able to revert this!",
                icon: "warning",
                showCancelButton: true,
                confirmButtonColor: "#d33",
                cancelButtonColor: "#3085d6",
                confirmButtonText: "Yes, leave this team!",
            });

            if (result.isConfirmed) {
                const teamId = this.getAttribute('data-team-id');
                console.log("Team ID:", teamId);

                try {
                    const response = await fetch(`/teams/leave/${teamId}/`, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value,
                            'X-Requested-With': 'XMLHttpRequest'
                        }
                    });

                    if (!response.ok) {
                        throw new Error(`HTTP error! status: ${response.status}`);
                    }

                    await Swal.fire({
                        title: "Success!",
                        text: "You have left the team!",
                        icon: "success",
                    });

                    location.href = "/teams/";

                } catch (error) {
                    console.error("Error:", error);
                    await Swal.fire({
                        title: "Something went wrong!",
                        text: "Please try again later.",
                        icon: "error",
                    });
                }
            }
        });
    });
    // === Referencias al DOM ===
//   const searchInput = document.querySelector(".search-input");
//   const filtersBtn = document.querySelector(".filters-btn");
//   const gridViewBtn = document.querySelector(".grid-view");
//   const listViewBtn = document.querySelector(".list-view");
//   const projectsList = document.querySelector(".teams-list");
//   const projectCards = document.querySelectorAll(".team-card");

//   // Animar tarjetas al cargar
//   projectCards.forEach((card, index) => {
//     card.style.setProperty('--i', index);
//   });

//   // === Estado de filtros activos ===
//   let activeFilters = {
//     status: null,
//     progress: null
//   };

//   // === Función: Buscar equipos ===
//   function searchProjects() {
//     const searchTerm = searchInput.value.toLowerCase().trim();
//     const projectCards = document.querySelectorAll(".team-card");
  
//     projectCards.forEach(card => {
//       const projectTitle = card.querySelector(".team-title").textContent.toLowerCase();
      
//       // Buscar elemento del cliente de forma más segura
//     //   const customerElement = card.querySelector(".detail-item:nth-child(2) span");
//     //   const projectCustomer = customerElement ? customerElement.textContent.toLowerCase() : "";
      
//       const shouldShow = projectTitle.includes(searchTerm) || projectCustomer.includes(searchTerm);
  
//     //   const statusElement = card.querySelector(".project-status");
//     //   const progressElement = card.querySelector(".percentage");
  
//       let matchesStatus = true;
//       let matchesProgress = true;
  
//       if (activeFilters.status) {
//         const projectStatus = statusElement.textContent.toLowerCase().trim();
//         matchesStatus = projectStatus === activeFilters.status;
//       }
  
//       if (activeFilters.progress) {
//         const progressText = progressElement.textContent;
//         const progress = parseInt(progressText);
//         const [min, max] = activeFilters.progress.split("-").map(Number);
//         matchesProgress = progress >= min && progress <= max;
//       }
  
//       card.style.display = (shouldShow && matchesStatus && matchesProgress) ? "" : "none";
//     });
//   }

//   // === Función: Mostrar panel de filtros ===
//   function toggleFiltersPanel() {
//     const existingPanel = document.querySelector(".filters-panel");
//     if (existingPanel) {
//       existingPanel.remove();
//       return;
//     }

//     const filtersPanel = document.createElement("div");
//     filtersPanel.className = "filters-panel";

//     filtersPanel.innerHTML = `
//       <div class="filter-group">
//         <h4>Status</h4>
//         <div class="filter-options">
//           <label><input type="radio" name="name" value="all" checked> All</label>
//         </div>
//       </div>
//       <div class="filter-actions">
//         <button class="apply-filters-btn">Apply</button>
//         <button class="reset-filters-btn">Reset</button>
//       </div>
//     `;

//     filtersBtn.parentNode.insertBefore(filtersPanel, filtersBtn.nextSibling);

//     filtersPanel.querySelector(".apply-filters-btn").addEventListener("click", applyFilters);
//     filtersPanel.querySelector(".reset-filters-btn").addEventListener("click", resetFilters);
//   }

//   // === Función: Aplicar filtros ===
//   function applyFilters() {
//     const statusFilter = document.querySelector('input[name="name"]:checked').value;
//     const progressFilter = document.querySelector('input[name="progress"]:checked').value;

//     activeFilters.status = statusFilter !== "all" ? statusFilter : null;
//     // activeFilters.progress = progressFilter !== "all" ? progressFilter : null;

//     searchProjects();

//     const filtersPanel = document.querySelector(".filters-panel");
//     if (filtersPanel) filtersPanel.remove();
//   }

//   // === Función: Resetear filtros ===
//   function resetFilters() {
//     activeFilters.status = null;
//     activeFilters.progress = null;

//     document.querySelectorAll('input[name="status"][value="all"], input[name="progress"][value="all"]').forEach(input => {
//       input.checked = true;
//     });

//     searchProjects();

//     const filtersPanel = document.querySelector(".filters-panel");
//     if (filtersPanel) filtersPanel.remove();
//   }

//   // === Función: Cambiar vista (grid / list) ===
//   function toggleViewMode(viewType) {
//     if (viewType === "grid") {
//       projectsList.classList.remove("list-mode");
//       projectsList.classList.add("grid-mode");
//       gridViewBtn.classList.add("active");
//       listViewBtn.classList.remove("active");

//       // Restaurar animaciones después de cambiar a vista de cuadrícula
//       projectCards.forEach((card, index) => {
//         card.style.animation = 'none';
//         card.offsetHeight; // Forzar reflow
//         card.style.animation = '';
//         card.style.setProperty('--i', index);
//       });
//     } else {
//       projectsList.classList.remove("grid-mode");
//       projectsList.classList.add("list-mode");
//       listViewBtn.classList.add("active");
//       gridViewBtn.classList.remove("active");

//       // Animar los elementos al cambiar a vista de lista
//       projectCards.forEach((card, index) => {
//         card.style.animation = 'none';
//         card.offsetHeight; // Forzar reflow
//         card.style.animation = '';
//         card.style.setProperty('--i', index);
//       });
//     }
//   }

// // === Eventos ===
// if (filtersBtn) filtersBtn.addEventListener("click", toggleFiltersPanel);
// if (gridViewBtn && listViewBtn) {
//   gridViewBtn.addEventListener("click", () => toggleViewMode("grid"));
//   listViewBtn.addEventListener("click", () => toggleViewMode("list"));
// }

// // Evento de busqueda en el input
// if (searchInput) {
//   searchInput.addEventListener("input", function(event){
//     if (event.target.value.trim() !== "") {
//       searchProjects();
//     }else{
//       const projectCards = document.querySelectorAll(".project-card");
//       projectCards.forEach(card => card.style.display = "");
//     }
//   });

  
// }

//   // Cerrar panel de filtros al hacer clic fuera
//   document.addEventListener("click", function (event) {
//     const filtersPanel = document.querySelector(".filters-panel");
//     if (filtersPanel && !filtersPanel.contains(event.target) && event.target !== filtersBtn) {
//       filtersPanel.remove();
//     }
//   });

//   // Inicializar vista y búsqueda si hay valor prellenado
//   toggleViewMode("grid");
//   if (searchInput && searchInput.value.trim() !== "") {
//     searchProjects();
//   }

  /* ============================
       SEARCH — Filtrar por nombre
    ============================ */
    const searchInput = document.querySelector(".search-input");
    const teamCards = document.querySelectorAll(".team-card");

    if (searchInput) {
        searchInput.addEventListener("input", () => {
            const query = searchInput.value.toLowerCase();

            teamCards.forEach(card => {
                const name = card.querySelector(".team-name").innerText.toLowerCase();
                const description = card.querySelector(".detail-item span").innerText.toLowerCase();

                if (name.includes(query) || description.includes(query)) {
                    card.style.display = "flex";
                } else {
                    card.style.display = "none";
                }
            });
        });
    }


    /* ============================
       VIEW MODE — Grid / List
    ============================ */
    const gridIcon = document.querySelector(".grid-view");
    const listIcon = document.querySelector(".list-view");
    const teamsList = document.querySelector(".teams-list");

    if (gridIcon && listIcon && teamsList) {

        gridIcon.addEventListener("click", () => {
            teamsList.classList.remove("list-mode");
            gridIcon.classList.add("active");
            listIcon.classList.remove("active");
        });

        listIcon.addEventListener("click", () => {
            teamsList.classList.add("list-mode");
            listIcon.classList.add("active");
            gridIcon.classList.remove("active");
        });

    }
    /* ============================
      FILTERS — Con botón RESET
    ============================ */
    const filterBtn = document.querySelector(".filters-btn");
    const teamCards2 = document.querySelectorAll(".team-card");

    if (filterBtn) {
        filterBtn.addEventListener("click", () => {

            Swal.fire({
                title: "Filter teams",
                html: `
                    <div style="text-align:left; font-size:14px;">
                        <label>Filter by name:</label>
                        <input id="filter-name" class="swal2-input" placeholder="Team name">

                        <label>Filter by description:</label>
                        <input id="filter-desc" class="swal2-input" placeholder="Team description">

                        <label>Min members:</label>
                        <input id="filter-members" type="number" min="0" class="swal2-input" placeholder="0">
                    </div>
                `,
                showCancelButton: true,
                cancelButtonText: "Cancel",

                showDenyButton: true,
                denyButtonText: "Reset",

                confirmButtonText: "Apply filters",

                preConfirm: () => {
                    return {
                        name: document.getElementById("filter-name").value.toLowerCase(),
                        desc: document.getElementById("filter-desc").value.toLowerCase(),
                        minMembers: document.getElementById("filter-members").value
                    };
                }
            }).then(result => {

                /* ---- RESET BUTTON ---- */
                if (result.isDenied) {
                    teamCards2.forEach(card => card.style.display = "flex");
                    Swal.fire("Filters reset", "", "success");
                    return;
                }

                /* ---- APPLY FILTERS ---- */
                if (result.isConfirmed) {
                    const { name, desc, minMembers } = result.value;

                    teamCards2.forEach(card => {
                        const teamName = card.querySelector(".team-name")?.innerText.toLowerCase();
                        const teamDesc = card.querySelector(".detail-item span")?.innerText.toLowerCase();
                        const memberCount = card.querySelectorAll(".member-row").length;

                        let show = true;

                        if (name && !teamName.includes(name)) show = false;
                        if (desc && !teamDesc.includes(desc)) show = false;
                        if (minMembers && memberCount < minMembers) show = false;

                        card.style.display = show ? "flex" : "none";
                    });
                }
            });

        });
    }


    // /* ============================
    //    FILTERS — Filtro básico (placeholder)
    // ============================ */
    // const filterBtn = document.querySelector(".filters-btn");

    // if (filterBtn) {
    //     filterBtn.addEventListener("click", () => {
    //         Swal.fire({
    //             title: "Filters coming soon",
    //             text: "You can add filters for members, date, etc.",
    //             icon: "info"
    //         });
    //     });
    // }


    /* ============================
       LEAVE TEAM BUTTON (solo usuarios no admin)
    ============================ */
    // const leaveButtons = document.querySelectorAll(".leave-btn");

    // leaveButtons.forEach(btn => {
    //     btn.addEventListener("click", () => {
    //         const teamId = btn.dataset.teamId;

    //         Swal.fire({
    //             title: "Are you sure?",
    //             text: "You will leave this team.",
    //             icon: "warning",
    //             showCancelButton: true,
    //             confirmButtonText: "Yes, leave",
    //         }).then(result => {
    //             if (result.isConfirmed) {
    //                 fetch(`/teams/leave/${teamId}/`, {
    //                     method: "POST",
    //                     headers: {
    //                         "X-CSRFToken": getCSRFToken(),
    //                     }
    //                 })
    //                 .then(response => response.json())
    //                 .then(data => {
    //                     if (data.success) {
    //                         btn.closest(".team-card").remove();
    //                         Swal.fire("Done!", "You have left the team.", "success");
    //                     }
    //                 });
    //             }
    //         });
    //     });
    // });
});
